"""Migra um banco legado do sistema antigo para o schema atual do Club Girassol.

Uso:
    python scripts/migrar_banco_legado.py \\
        --origem backups_arquivo/club_girassol_2026-11-13_231853924494.db

O destino padrão é backend/instance/club_girassol.db. O script:
  1. cria um backup do destino em backups_arquivo/;
  2. monta e valida o banco novo em um arquivo temporário;
  3. só substitui o destino depois de todas as validações passarem.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import unicodedata
from datetime import date, datetime, time, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

BASE_BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BASE_BACKEND.parent
sys.path.insert(0, str(BASE_BACKEND))

from app.models import (  # noqa: E402
    Consignante,
    Pagamento,
    Peca,
    User,
    Venda,
    VendaItem,
)
from app.models.enums import (  # noqa: E402
    FormaPagamento,
    StatusPeca,
    StatusVenda,
)

HORA_LEGADO_UTC = time(15, 0)  # 12:00 em UTC-3
TABELAS_DESTINO = (
    "users",
    "consignantes",
    "pecas",
    "vendas",
    "venda_itens",
    "pagamentos",
)
TABELAS_LEGADO = ("clientes", "pecas", "usuarios", "vendas", "vendas_grupos")
MAPA_FORMA = {
    "pix": FormaPagamento.PIX,
    "dinheiro": FormaPagamento.DINHEIRO,
    "cartao de credito": FormaPagamento.CARTAO_CREDITO,
    "credito club": FormaPagamento.CREDITO_CLUB,
    "credito do club": FormaPagamento.CREDITO_CLUB,
    "nao informado": FormaPagamento.NAO_INFORMADO,
}
MAPA_STATUS = {
    "disponivel": StatusPeca.DISPONIVEL,
    "vendida": StatusPeca.VENDIDA,
    "cancelada": StatusPeca.CANCELADA,
}


def _centavos(valor) -> int:
    if valor is None:
        return 0
    return int(
        (Decimal(str(valor)) * Decimal("100")).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


def _data_hora_utc(valor) -> datetime:
    try:
        data = datetime.strptime((valor or "").strip(), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        data = date(1970, 1, 1)
    return datetime.combine(data, HORA_LEGADO_UTC)


def _normalizar(valor) -> str:
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )
    return re.sub(r"\s+", " ", texto).strip().casefold()


def _forma(valor) -> FormaPagamento:
    return MAPA_FORMA.get(_normalizar(valor), FormaPagamento.NAO_INFORMADO)


def _cpf_unico(cpf, cliente_id: int, usados: set[str]) -> str:
    valor = (cpf or "").strip()
    if not valor or len(valor) > 14 or valor in usados:
        valor = f"SEM-CPF-{cliente_id:04d}"
    if valor in usados:
        raise RuntimeError(
            f"Não foi possível gerar CPF único para o cliente {cliente_id}."
        )
    usados.add(valor)
    return valor


def _codigo_unico(codigo, peca_id: int, usados: set[str]) -> str:
    valor = (codigo or "").strip().upper()
    if not re.match(r"^CG-\d{4}$", valor) or valor in usados:
        numero = peca_id
        while True:
            if numero > 9999:
                raise RuntimeError(
                    f"Limite de códigos CG-#### atingido na peça {peca_id}."
                )
            candidato = f"CG-{numero:04d}"
            if candidato not in usados:
                valor = candidato
                break
            numero += 1
    usados.add(valor)
    return valor


def _identificador_grupo(grupo_id, usados: set[str]) -> str:
    valor = (grupo_id or "").strip() or "sem-grupo"
    if len(valor) > 32:
        valor = hashlib.sha1(valor.encode()).hexdigest()[:32]
    base = valor
    contador = 1
    while valor in usados:
        sufixo = f"-{contador}"
        valor = base[: 32 - len(sufixo)] + sufixo
        contador += 1
    usados.add(valor)
    return valor


def _comissao_peca(peca: dict) -> tuple[int, int]:
    if _normalizar(peca["tipo_comissao"]) == "variavel":
        if (
            peca["percentual_loja"] is None
            or peca["percentual_cliente"] is None
        ):
            raise RuntimeError(
                f"Comissão variável incompleta na peça {peca['id']}."
            )
        loja = int(Decimal(str(peca["percentual_loja"])))
        consignante = int(Decimal(str(peca["percentual_cliente"])))
    else:
        loja, consignante = 65, 35
    if (
        not 0 <= loja <= 100
        or not 0 <= consignante <= 100
        or loja + consignante != 100
    ):
        raise RuntimeError(f"Comissão inválida na peça {peca['id']}.")
    return loja, consignante


def _comissao_item(
    venda: dict, comissoes: dict[int, tuple[int, int]]
) -> tuple[int, int]:
    if (
        venda["percentual_loja"] is not None
        and venda["percentual_cliente"] is not None
    ):
        loja = int(Decimal(str(venda["percentual_loja"])))
        consignante = int(Decimal(str(venda["percentual_cliente"])))
    else:
        loja, consignante = comissoes[venda["peca_id"]]
    if (
        not 0 <= loja <= 100
        or not 0 <= consignante <= 100
        or loja + consignante != 100
    ):
        raise RuntimeError(f"Comissão inválida na venda {venda['id']}.")
    return loja, consignante


def _parse_forma_valor(
    texto, desconhecidas: list[dict]
) -> tuple[FormaPagamento, int | None]:
    texto = (texto or "").strip()
    if not texto:
        return FormaPagamento.NAO_INFORMADO, None
    if ":" in texto:
        rotulo, valor_texto = texto.rsplit(":", 1)
        try:
            valor = _centavos(valor_texto)
        except Exception:
            valor = None
    else:
        rotulo, valor = texto, None
    normalizado = _normalizar(rotulo)
    if normalizado not in MAPA_FORMA:
        desconhecidas.append({"texto": texto, "rotulo": rotulo})
    return MAPA_FORMA.get(normalizado, FormaPagamento.NAO_INFORMADO), valor


def _ler_legado(caminho: Path) -> dict:
    conexao = sqlite3.connect(
        f"file:{caminho.as_posix()}?mode=ro", uri=True
    )
    conexao.row_factory = sqlite3.Row
    try:
        integridade = conexao.execute("PRAGMA integrity_check").fetchone()[0]
        if integridade != "ok":
            raise RuntimeError("Banco legado não passou no integrity_check.")
        tabelas = {
            linha[0]
            for linha in conexao.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        faltando = set(TABELAS_LEGADO) - tabelas
        if faltando:
            raise RuntimeError(
                "Tabelas legadas ausentes: " + ", ".join(sorted(faltando))
            )

        def linhas(sql: str) -> list[dict]:
            return [dict(linha) for linha in conexao.execute(sql)]

        return {
            "clientes": linhas("SELECT * FROM clientes ORDER BY id"),
            "pecas": linhas("SELECT * FROM pecas ORDER BY id"),
            "usuarios": linhas("SELECT * FROM usuarios ORDER BY id"),
            "vendas": linhas("SELECT * FROM vendas ORDER BY id"),
            "grupos": linhas(
                "SELECT * FROM vendas_grupos ORDER BY data_venda, grupo_id"
            ),
            "opcoes": (
                linhas("SELECT * FROM opcoes_peca ORDER BY id")
                if "opcoes_peca" in tabelas
                else []
            ),
        }
    finally:
        conexao.close()


def _backup_destino(destino: Path, backup_dir: Path) -> Path | None:
    if not destino.is_file():
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = backup_dir / f"club_girassol_pre_migracao_{carimbo}.db"
    origem = sqlite3.connect(
        f"file:{destino.as_posix()}?mode=ro", uri=True, timeout=15
    )
    alvo = sqlite3.connect(backup, timeout=15)
    try:
        with alvo:
            origem.backup(alvo)
        if alvo.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup do destino falhou no integrity_check.")
    finally:
        alvo.close()
        origem.close()
    return backup


def _aplicar_alembic(uri: str) -> None:
    config = Config(str(BASE_BACKEND / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", uri.replace("%", "%%"))
    command.upgrade(config, "head")


def _inserir(dados: dict, session: Session) -> dict:
    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    usados_cpf: set[str] = set()
    usados_codigo: set[str] = set()
    comissoes: dict[int, tuple[int, int]] = {}
    fotos: list[dict] = []

    for usuario in dados["usuarios"]:
        username = (usuario["usuario"] or "").strip()
        if not username:
            raise RuntimeError(
                f"Usuário legado sem nome (id={usuario['id']})."
            )
        session.add(
            User(
                id=usuario["id"],
                username=username,
                password_hash=usuario["senha"],
                created_at=agora,
            )
        )
    session.flush()

    for cliente in dados["clientes"]:
        nome = (cliente["nome"] or "").strip() or f"Consignante {cliente['id']}"
        cpf = _cpf_unico(cliente["cpf"], cliente["id"], usados_cpf)
        session.add(
            Consignante(
                id=cliente["id"],
                nome=nome,
                cpf=cpf,
                telefone=(cliente["telefone"] or "").strip() or None,
                email=(cliente["email"] or "").strip() or None,
                endereco=(cliente["endereco"] or "").strip() or None,
                created_at=_data_hora_utc(cliente["data_cadastro"]),
            )
        )
    session.flush()

    for peca in dados["pecas"]:
        loja, consignante = _comissao_peca(peca)
        comissoes[peca["id"]] = (loja, consignante)
        codigo = _codigo_unico(peca["codigo"], peca["id"], usados_codigo)
        valor = _centavos(peca["valor"])
        if valor < 0:
            raise RuntimeError(f"Valor negativo na peça {peca['id']}.")
        status = MAPA_STATUS.get(
            _normalizar(peca["status"]), StatusPeca.DISPONIVEL
        )
        foto = (peca["foto"] or "").strip()
        if foto:
            fotos.append(
                {"peca_id": peca["id"], "codigo": codigo, "foto": foto}
            )
        session.add(
            Peca(
                id=peca["id"],
                codigo=codigo,
                consignante_id=peca["cliente_id"],
                foto_path=None,
                descricao=(peca["descricao"] or "").strip() or None,
                categoria=(peca["categoria"] or "").strip() or None,
                marca=(peca["marca"] or "").strip() or None,
                tamanho=(peca["tamanho"] or "").strip() or None,
                cor=(peca["cor"] or "").strip() or None,
                valor_venda=valor,
                status=status,
                comissao_loja=loja,
                comissao_consignante=consignante,
                created_at=_data_hora_utc(peca["data_entrada"]),
            )
        )
    session.flush()

    grupos = {grupo["grupo_id"]: grupo for grupo in dados["grupos"]}
    quarentena: list[dict] = []
    validas: list[dict] = []
    vistos: set[tuple[str, int]] = set()

    for venda in dados["vendas"]:
        grupo_id = venda["grupo_id"]
        if venda["peca_id"] not in comissoes:
            quarentena.append(
                {
                    "tipo": "venda",
                    "venda_legado_id": venda["id"],
                    "peca_id": venda["peca_id"],
                    "grupo_id": grupo_id,
                    "data_venda": venda["data_venda"],
                    "valor_venda_centavos": _centavos(venda["valor_venda"]),
                    "forma_pagamento": (
                        grupos.get(grupo_id, {}).get("forma_pagamento")
                    ),
                    "motivo": "peca_inexistente",
                }
            )
            continue
        if grupo_id not in grupos:
            quarentena.append(
                {
                    "tipo": "venda",
                    "venda_legado_id": venda["id"],
                    "peca_id": venda["peca_id"],
                    "grupo_id": grupo_id,
                    "data_venda": venda["data_venda"],
                    "valor_venda_centavos": _centavos(venda["valor_venda"]),
                    "forma_pagamento": None,
                    "motivo": "grupo_inexistente",
                }
            )
            continue
        chave = (grupo_id, venda["peca_id"])
        if chave in vistos:
            quarentena.append(
                {
                    "tipo": "venda",
                    "venda_legado_id": venda["id"],
                    "peca_id": venda["peca_id"],
                    "grupo_id": grupo_id,
                    "data_venda": venda["data_venda"],
                    "valor_venda_centavos": _centavos(venda["valor_venda"]),
                    "forma_pagamento": grupos[grupo_id]["forma_pagamento"],
                    "motivo": "duplicado_grupo_peca",
                }
            )
            continue
        vistos.add(chave)
        validas.append(venda)

    por_grupo: dict[str, list[dict]] = {}
    for venda in validas:
        por_grupo.setdefault(venda["grupo_id"], []).append(venda)

    for grupo_id, grupo in grupos.items():
        if grupo_id not in por_grupo:
            quarentena.append(
                {
                    "tipo": "grupo",
                    "grupo_id": grupo_id,
                    "data_venda": grupo["data_venda"],
                    "forma_pagamento": grupo["forma_pagamento"],
                    "motivo": "grupo_sem_itens_validos",
                }
            )

    divergencias_split: list[dict] = []
    divergencias_pagamento: list[dict] = []
    formas_desconhecidas: list[dict] = []
    identificadores: set[str] = set()
    grupos_migrados: list[dict] = []

    for grupo_id, itens in sorted(
        por_grupo.items(),
        key=lambda item: (
            grupos[item[0]]["data_venda"] or "",
            item[0],
        ),
    ):
        grupo = grupos[grupo_id]
        total = sum(_centavos(item["valor_venda"]) for item in itens)
        if total <= 0:
            quarentena.append(
                {
                    "tipo": "grupo",
                    "grupo_id": grupo_id,
                    "data_venda": grupo["data_venda"],
                    "forma_pagamento": grupo["forma_pagamento"],
                    "motivo": "valor_total_nao_positivo",
                }
            )
            continue

        loja_total = 0
        consignante_total = 0
        objetos = []
        for item in itens:
            valor = _centavos(item["valor_venda"])
            pct_loja, pct_consignante = _comissao_item(item, comissoes)
            parte_consignante = (valor * pct_consignante + 50) // 100
            parte_loja = valor - parte_consignante
            legado_loja = _centavos(item["valor_loja"])
            legado_consignante = _centavos(item["valor_cliente"])
            if (
                parte_loja != legado_loja
                or parte_consignante != legado_consignante
            ):
                divergencias_split.append(
                    {
                        "venda_legado_id": item["id"],
                        "grupo_id": grupo_id,
                        "valor_centavos": valor,
                        "percentuais": [pct_loja, pct_consignante],
                        "legado_centavos": [
                            legado_loja,
                            legado_consignante,
                        ],
                        "calculado_centavos": [
                            parte_loja,
                            parte_consignante,
                        ],
                    }
                )
            loja_total += parte_loja
            consignante_total += parte_consignante
            objetos.append((item, valor, pct_loja, pct_consignante))

        if loja_total + consignante_total != total:
            raise RuntimeError(
                f"Split inconsistente no grupo {grupo_id}: "
                f"{loja_total}+{consignante_total} != {total}"
            )

        identificador = _identificador_grupo(grupo_id, identificadores)
        venda_nova = Venda(
            identificador_grupo=identificador,
            valor_total=total,
            comissao_loja_total=loja_total,
            valor_consignantes_total=consignante_total,
            desconto_total_centavos=0,
            status_venda=StatusVenda.CONCLUIDA,
            created_at=_data_hora_utc(grupo["data_venda"]),
        )
        session.add(venda_nova)
        session.flush()

        for item, valor, pct_loja, pct_consignante in objetos:
            session.add(
                VendaItem(
                    id=item["id"],
                    venda_id=venda_nova.id,
                    peca_id=item["peca_id"],
                    valor_vendido=valor,
                    valor_original_centavos=valor,
                    desconto_tipo=None,
                    desconto_percentual=None,
                    desconto_centavos=0,
                    comissao_loja=pct_loja,
                    comissao_consignante=pct_consignante,
                )
            )

        texto = (grupo["forma_pagamento"] or "").strip()
        if texto:
            forma_resumo, valor_pago = _parse_forma_valor(
                texto, formas_desconhecidas
            )
            if valor_pago is None or valor_pago <= 0:
                valor_pago = total
            if valor_pago != total:
                divergencias_pagamento.append(
                    {
                        "grupo_id": grupo_id,
                        "texto": texto,
                        "total_centavos": total,
                        "pago_centavos": valor_pago,
                    }
                )
                valor_pago = total
            session.add(
                Pagamento(
                    venda_id=venda_nova.id,
                    forma_pagamento=forma_resumo,
                    valor=valor_pago,
                )
            )
        else:
            textos_itens = [
                (item["forma_pagamento"] or "").strip()
                for item in itens
                if (item["forma_pagamento"] or "").strip()
            ]
            parsed = [
                _parse_forma_valor(texto_item, formas_desconhecidas)
                for texto_item in textos_itens
            ]
            if (
                parsed
                and all(
                    valor is not None and valor > 0
                    for _, valor in parsed
                )
                and sum(valor for _, valor in parsed) == total
            ):
                for forma_item, valor_item in parsed:
                    session.add(
                        Pagamento(
                            venda_id=venda_nova.id,
                            forma_pagamento=forma_item,
                            valor=valor_item,
                        )
                    )
                forma_resumo = parsed[0][0]
            else:
                session.add(
                    Pagamento(
                        venda_id=venda_nova.id,
                        forma_pagamento=FormaPagamento.NAO_INFORMADO,
                        valor=total,
                    )
                )
                forma_resumo = FormaPagamento.NAO_INFORMADO

        grupos_migrados.append(
            {
                "grupo_id": grupo_id,
                "identificador": identificador,
                "venda_id": venda_nova.id,
                "data_venda": grupo["data_venda"],
                "forma_pagamento": forma_resumo.value,
                "total_centavos": total,
                "itens": len(itens),
            }
        )

    session.flush()
    return {
        "quarentena": quarentena,
        "divergencias_split": divergencias_split,
        "divergencias_pagamento": divergencias_pagamento,
        "formas_desconhecidas": formas_desconhecidas,
        "fotos": fotos,
        "opcoes": dados["opcoes"],
        "grupos_migrados": grupos_migrados,
    }


def _atualizar_sequence(caminho: Path) -> str:
    conexao = sqlite3.connect(caminho)
    try:
        conexao.execute(
            "CREATE TABLE IF NOT EXISTS _seq_seed "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT)"
        )
        conexao.execute("DROP TABLE _seq_seed")
        for tabela in TABELAS_DESTINO:
            maior = conexao.execute(
                f"SELECT COALESCE(MAX(id), 0) FROM {tabela}"
            ).fetchone()[0]
            conexao.execute(
                "DELETE FROM sqlite_sequence WHERE name = ?", (tabela,)
            )
            conexao.execute(
                "INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)",
                (tabela, maior),
            )
        conexao.commit()
        return "atualizado"
    finally:
        conexao.close()


def _validar(caminho: Path) -> dict:
    conexao = sqlite3.connect(
        f"file:{caminho.as_posix()}?mode=ro", uri=True
    )
    try:
        integridade = conexao.execute("PRAGMA integrity_check").fetchone()[0]
        fk = conexao.execute("PRAGMA foreign_key_check").fetchall()

        def conta(sql: str) -> int:
            return conexao.execute(sql).fetchone()[0]

        resumo = {
            "integridade": integridade,
            "foreign_key_check": len(fk),
            "consignantes": conta("SELECT COUNT(*) FROM consignantes"),
            "cpfs_provisorios": conta(
                "SELECT COUNT(*) FROM consignantes "
                "WHERE cpf LIKE 'SEM-CPF-%'"
            ),
            "pecas": conta("SELECT COUNT(*) FROM pecas"),
            "pecas_disponiveis": conta(
                "SELECT COUNT(*) FROM pecas WHERE status='Disponivel'"
            ),
            "pecas_vendidas": conta(
                "SELECT COUNT(*) FROM pecas WHERE status='Vendida'"
            ),
            "valor_pecas": conta("SELECT SUM(valor_venda) FROM pecas"),
            "valor_disponivel": conta(
                "SELECT SUM(valor_venda) FROM pecas "
                "WHERE status='Disponivel'"
            ),
            "valor_vendido": conta(
                "SELECT SUM(valor_venda) FROM pecas "
                "WHERE status='Vendida'"
            ),
            "users": conta("SELECT COUNT(*) FROM users"),
            "vendas": conta("SELECT COUNT(*) FROM vendas"),
            "venda_itens": conta("SELECT COUNT(*) FROM venda_itens"),
            "pagamentos": conta("SELECT COUNT(*) FROM pagamentos"),
            "nao_informado": conta(
                "SELECT COUNT(*) FROM pagamentos "
                "WHERE forma_pagamento='Nao Informado'"
            ),
            "itens_valor": conta(
                "SELECT SUM(valor_vendido) FROM venda_itens"
            ),
            "vendas_valor": conta("SELECT SUM(valor_total) FROM vendas"),
            "pagamentos_valor": conta("SELECT SUM(valor) FROM pagamentos"),
            "codigo_min": conexao.execute(
                "SELECT MIN(codigo) FROM pecas"
            ).fetchone()[0],
            "codigo_max": conexao.execute(
                "SELECT MAX(codigo) FROM pecas"
            ).fetchone()[0],
            "revisao": conexao.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone()[0],
        }

        resumo["vendas_pagamento_divergente"] = len(
            conexao.execute(
                "SELECT v.id FROM vendas v "
                "LEFT JOIN ("
                "SELECT venda_id, SUM(valor) total FROM pagamentos "
                "GROUP BY venda_id"
                ") p ON p.venda_id = v.id "
                "WHERE COALESCE(p.total, 0) != v.valor_total"
            ).fetchall()
        )
        resumo["vendas_split_divergente"] = len(
            conexao.execute(
                "SELECT v.id FROM vendas v "
                "WHERE v.comissao_loja_total + "
                "v.valor_consignantes_total != v.valor_total"
            ).fetchall()
        )
        resumo["vendas_itens_divergente"] = len(
            conexao.execute(
                "SELECT v.id FROM vendas v "
                "LEFT JOIN ("
                "SELECT venda_id, SUM(valor_vendido) total FROM venda_itens "
                "GROUP BY venda_id"
                ") i ON i.venda_id = v.id "
                "WHERE COALESCE(i.total, 0) != v.valor_total"
            ).fetchall()
        )
        return resumo
    finally:
        conexao.close()


def _escrever_relatorios(
    info: dict,
    resumo: dict,
    origem_contagens: dict,
    backup: Path | None,
    origem: Path,
    destino: Path,
    backup_dir: Path,
    sequence_status: str,
) -> dict:
    backup_dir.mkdir(parents=True, exist_ok=True)

    (backup_dir / "quarentena_migracao.json").write_text(
        json.dumps(info["quarentena"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    campos = [
        "tipo",
        "venda_legado_id",
        "peca_id",
        "grupo_id",
        "data_venda",
        "valor_venda_centavos",
        "forma_pagamento",
        "motivo",
    ]
    with (backup_dir / "quarentena_migracao.csv").open(
        "w", encoding="utf-8", newline=""
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo, fieldnames=campos, extrasaction="ignore"
        )
        escritor.writeheader()
        for item in info["quarentena"]:
            escritor.writerow(
                {campo: item.get(campo, "") for campo in campos}
            )

    (backup_dir / "opcoes_peca_legado.json").write_text(
        json.dumps(info["opcoes"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    with (backup_dir / "opcoes_peca_legado.csv").open(
        "w", encoding="utf-8", newline=""
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo, fieldnames=["id", "tipo", "nome"]
        )
        escritor.writeheader()
        for item in info["opcoes"]:
            escritor.writerow(
                {
                    "id": item.get("id", ""),
                    "tipo": item.get("tipo", ""),
                    "nome": item.get("nome", ""),
                }
            )

    (backup_dir / "fotos_legado.json").write_text(
        json.dumps(info["fotos"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (backup_dir / "divergencias_migracao.json").write_text(
        json.dumps(
            {
                "splits": info["divergencias_split"],
                "pagamentos": info["divergencias_pagamento"],
                "formas_desconhecidas": info["formas_desconhecidas"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    resumo_final = {
        "origem": str(origem),
        "destino": str(destino),
        "backup_destino": str(backup) if backup else None,
        "sqlite_sequence": sequence_status,
        "origem_contagens": origem_contagens,
        "destino_contagens": resumo,
        "quarentena": {
            "vendas": sum(
                1
                for item in info["quarentena"]
                if item.get("tipo") == "venda"
            ),
            "grupos": sum(
                1
                for item in info["quarentena"]
                if item.get("tipo") == "grupo"
            ),
        },
        "fotos_legado": len(info["fotos"]),
        "opcoes_peca": len(info["opcoes"]),
        "divergencias": {
            "splits": len(info["divergencias_split"]),
            "pagamentos": len(info["divergencias_pagamento"]),
            "formas_desconhecidas": len(info["formas_desconhecidas"]),
        },
    }
    (backup_dir / "migracao_resumo.json").write_text(
        json.dumps(resumo_final, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return resumo_final


def _imprimir_resumo(
    origem_contagens: dict,
    resumo: dict,
    info: dict,
    backup: Path | None,
    destino: Path,
    sequence_status: str,
) -> None:
    q_vendas = sum(
        1 for item in info["quarentena"] if item.get("tipo") == "venda"
    )
    q_grupos = sum(
        1 for item in info["quarentena"] if item.get("tipo") == "grupo"
    )
    print("\n=== MIGRAÇÃO LEGADA -> SCHEMA ATUAL ===")
    print(f"Destino: {destino}")
    print(f"Backup do destino: {backup if backup else '(destino não existia)'}")
    print(f"sqlite_sequence: {sequence_status}")
    print("\nResumo comparativo (origem -> destino):")
    linhas = [
        ("Clientes / consignantes", origem_contagens["clientes"], resumo["consignantes"]),
        ("Peças", origem_contagens["pecas"], resumo["pecas"]),
        (
            "  Peças disponíveis",
            origem_contagens["pecas_disponiveis"],
            resumo["pecas_disponiveis"],
        ),
        (
            "  Peças vendidas",
            origem_contagens["pecas_vendidas"],
            resumo["pecas_vendidas"],
        ),
        ("Grupos de venda", origem_contagens["grupos"], resumo["vendas"]),
        ("Vendas (itens)", origem_contagens["vendas"], resumo["venda_itens"]),
        (
            "Pagamentos derivados",
            origem_contagens["pagamentos_derivados"],
            resumo["pagamentos"],
        ),
        ("Usuários", origem_contagens["usuarios"], resumo["users"]),
        ("Opções de peça", origem_contagens["opcoes"], "JSON"),
    ]
    for rotulo, origem_valor, destino_valor in linhas:
        print(f"  {rotulo:<28} {origem_valor:>8} -> {destino_valor:>8}")
    print(
        f"\nQuarentena: {q_vendas} venda(s) e {q_grupos} grupo(s) "
        f"preservados em backups_arquivo/quarentena_migracao.json"
    )
    print(
        f"Fotos legadas: {len(info['fotos'])} referência(s) em "
        "backups_arquivo/fotos_legado.json (foto_path = NULL)"
    )
    print(
        f"Opções de peça: {len(info['opcoes'])} registro(s) em "
        "backups_arquivo/opcoes_peca_legado.json "
        "(o schema atual não possui tabela equivalente)"
    )
    print(
        "Integridade: "
        f"{resumo['integridade']} | FK: {resumo['foreign_key_check']} | "
        f"pagamento divergente: {resumo['vendas_pagamento_divergente']} | "
        f"split divergente: {resumo['vendas_split_divergente']} | "
        f"itens divergentes: {resumo['vendas_itens_divergente']}"
    )
    print(
        "Login: o hash scrypt do usuário administrador legado foi preservado; "
        "o backup do banco anterior está em backups_arquivo/."
    )
    print("=== FIM ===\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origem", type=Path, required=True)
    parser.add_argument(
        "--destino",
        type=Path,
        default=BASE_BACKEND / "instance" / "club_girassol.db",
    )
    parser.add_argument(
        "--backup-dir",
        type=Path,
        default=REPO_ROOT / "backups_arquivo",
    )
    args = parser.parse_args()

    origem = args.origem.expanduser().resolve()
    destino = args.destino.expanduser().resolve()
    backup_dir = args.backup_dir.expanduser().resolve()

    if not origem.is_file():
        raise SystemExit(f"Origem não encontrada: {origem}")
    if origem == destino:
        raise SystemExit("Origem e destino não podem ser o mesmo arquivo.")

    hash_antes = hashlib.sha256(origem.read_bytes()).hexdigest()
    dados = _ler_legado(origem)
    origem_contagens = {
        "clientes": len(dados["clientes"]),
        "pecas": len(dados["pecas"]),
        "pecas_disponiveis": sum(
            1
            for peca in dados["pecas"]
            if _normalizar(peca["status"]) == "disponivel"
        ),
        "pecas_vendidas": sum(
            1
            for peca in dados["pecas"]
            if _normalizar(peca["status"]) == "vendida"
        ),
        "grupos": len(dados["grupos"]),
        "vendas": len(dados["vendas"]),
        "pagamentos_derivados": len(dados["grupos"]),
        "usuarios": len(dados["usuarios"]),
        "opcoes": len(dados["opcoes"]),
    }

    backup = _backup_destino(destino, backup_dir)

    with tempfile.TemporaryDirectory(prefix="migracao_legado_") as pasta:
        temp_db = Path(pasta) / "destino_migrado.db"
        uri = f"sqlite:///{temp_db.as_posix()}"
        _aplicar_alembic(uri)

        engine = create_engine(uri)
        try:
            with Session(engine) as session:
                try:
                    info = _inserir(dados, session)
                    session.commit()
                except Exception:
                    session.rollback()
                    raise
        finally:
            engine.dispose()

        sequence_status = _atualizar_sequence(temp_db)
        resumo = _validar(temp_db)

        q_vendas = sum(
            1
            for item in info["quarentena"]
            if item.get("tipo") == "venda"
        )
        q_grupos = sum(
            1
            for item in info["quarentena"]
            if item.get("tipo") == "grupo"
        )
        esperado_grupos = origem_contagens["grupos"] - q_grupos
        esperado_itens = origem_contagens["vendas"] - q_vendas

        if resumo["integridade"] != "ok" or resumo["foreign_key_check"]:
            raise SystemExit("Banco migrado falhou na integridade/FK.")
        if resumo["consignantes"] != origem_contagens["clientes"]:
            raise SystemExit("Contagem de consignantes divergente.")
        if resumo["pecas"] != origem_contagens["pecas"]:
            raise SystemExit("Contagem de peças divergente.")
        if (
            resumo["pecas_disponiveis"]
            != origem_contagens["pecas_disponiveis"]
        ):
            raise SystemExit("Contagem de peças disponíveis divergente.")
        if resumo["pecas_vendidas"] != origem_contagens["pecas_vendidas"]:
            raise SystemExit("Contagem de peças vendidas divergente.")
        if resumo["vendas"] != esperado_grupos:
            raise SystemExit("Contagem de grupos/vendas divergente.")
        if resumo["venda_itens"] != esperado_itens:
            raise SystemExit("Contagem de itens de venda divergente.")
        if resumo["pagamentos"] != esperado_grupos:
            raise SystemExit("Contagem de pagamentos divergente.")
        if resumo["users"] != origem_contagens["usuarios"]:
            raise SystemExit("Contagem de usuários divergente.")
        if (
            resumo["vendas_pagamento_divergente"]
            or resumo["vendas_split_divergente"]
            or resumo["vendas_itens_divergente"]
        ):
            raise SystemExit("Divergências financeiras no banco migrado.")

        resumo_final = _escrever_relatorios(
            info,
            resumo,
            origem_contagens,
            backup,
            origem,
            destino,
            backup_dir,
            sequence_status,
        )

        destino.parent.mkdir(parents=True, exist_ok=True)
        for sufixo in ("-wal", "-shm"):
            Path(f"{destino}{sufixo}").unlink(missing_ok=True)
        try:
            os.replace(temp_db, destino)
        except OSError as exc:
            raise SystemExit(
                "Não foi possível substituir o banco de destino. "
                "Pare o servidor Waitress e tente novamente. "
                "O banco atual e o backup foram preservados."
            ) from exc

        if hashlib.sha256(origem.read_bytes()).hexdigest() != hash_antes:
            raise SystemExit("ALERTA: o arquivo de origem foi alterado.")

    print(json.dumps(resumo_final, ensure_ascii=False, indent=2))
    _imprimir_resumo(
        origem_contagens,
        resumo,
        info,
        backup,
        destino,
        sequence_status,
    )


if __name__ == "__main__":
    main()
