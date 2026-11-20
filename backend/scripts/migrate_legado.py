"""Migração definitiva (dry-run/apply) do legado para o novo schema.

Uso:
    python scripts/migrate_legado.py [--source CAMINHO] [--dry-run|--apply]

O modo --dry-run (padrão) cria um banco temporário, aplica o Alembic, importa
todos os dados e valida a reconciliação sem tocar no banco atual.
O modo --apply só é permitido depois de todas as validações passarem e cria
um backup de segurança antes da troca atômica.
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import sqlite3
import sys
from datetime import date, datetime, time, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

BASE_BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_BACKEND))

from app.models import Consignante, Pagamento, Peca, User, Venda, VendaItem  # noqa: E402
from app.models.enums import (  # noqa: E402
    FormaPagamento,
    StatusPeca,
    StatusVenda,
)

FINGERPRINT_ESPERADO = "5e6e0c5b65866f0a"
VENDAS_QUARENTENA = {22, 25, 41, 52}
HORA_LEGADO_UTC = time(15, 0)  # 12:00 em UTC-3

MAPA_FORMA = {
    "Pix": FormaPagamento.PIX,
    "Cartão de Crédito": FormaPagamento.CARTAO_CREDITO,
    "Cartao de Credito": FormaPagamento.CARTAO_CREDITO,
    "Dinheiro": FormaPagamento.DINHEIRO,
    "Crédito Club": FormaPagamento.CREDITO_CLUB,
    "Credito Club": FormaPagamento.CREDITO_CLUB,
}


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def _fingerprint(conexao: sqlite3.Connection) -> str:
    digest = hashlib.sha256()
    tabelas = [
        linha[0]
        for linha in conexao.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
    ]
    for tabela in tabelas:
        digest.update(tabela.encode())
        for linha in conexao.execute(f'SELECT * FROM "{tabela}" ORDER BY 1'):
            digest.update(repr(tuple(linha)).encode())
    return digest.hexdigest()[:16]


def _centavos(valor) -> int:
    if valor is None:
        return 0
    return int(
        (Decimal(str(valor)) * Decimal("100")).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


def _data_hora_utc(valor: str) -> datetime:
    """Converte YYYY-MM-DD em 12:00 UTC-3 (15:00 UTC)."""
    data = datetime.strptime((valor or "").strip(), "%Y-%m-%d").date()
    return datetime.combine(data, HORA_LEGADO_UTC)


def _leitura_legado(caminho: Path) -> dict:
    conexao = sqlite3.connect(f"file:{caminho.as_posix()}?mode=ro", uri=True)
    conexao.row_factory = sqlite3.Row
    try:
        integridade = conexao.execute("PRAGMA integrity_check").fetchone()[0]
        if integridade != "ok":
            raise RuntimeError("Banco legado não passou no integrity_check.")

        def linhas(sql: str) -> list[dict]:
            return [dict(linha) for linha in conexao.execute(sql)]

        return {
            "fingerprint": _fingerprint(conexao),
            "clientes": linhas("SELECT * FROM clientes ORDER BY id"),
            "pecas": linhas("SELECT * FROM pecas ORDER BY id"),
            "usuarios": linhas("SELECT * FROM usuarios ORDER BY id"),
            "vendas": linhas("SELECT * FROM vendas ORDER BY id"),
            "grupos": linhas("SELECT * FROM vendas_grupos ORDER BY grupo_id"),
        }
    finally:
        conexao.close()


def _fonte_padrao() -> Path:
    candidatos = [
        os.getenv("LEGACY_DB_PATH"),
        Path.home()
        / "OneDrive"
        / "Área de Trabalho"
        / "ClubGirassol_Cliente"
        / "database"
        / "club_girassol.db",
        Path.home()
        / "OneDrive"
        / "Área de Trabalho"
        / "club_girassol_v0.6.0"
        / "database"
        / "club_girassol.db",
    ]
    for candidato in candidatos:
        if candidato and Path(candidato).is_file():
            return Path(candidato)
    raise SystemExit(
        "Fonte legada não encontrada. Informe --source com o banco canônico."
    )


def _aplicar_alembic(uri: str) -> None:
    config = Config(str(BASE_BACKEND / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", uri.replace("%", "%%"))
    command.upgrade(config, "head")


def _inserir(dados: dict, session: Session) -> dict:
    agora = datetime.now(timezone.utc).replace(tzinfo=None)

    for usuario in dados["usuarios"]:
        session.add(
            User(
                id=usuario["id"],
                username=usuario["usuario"],
                password_hash=usuario["senha"],
                created_at=agora,
            )
        )

    for cliente in dados["clientes"]:
        cpf = (cliente["cpf"] or "").strip()
        session.add(
            Consignante(
                id=cliente["id"],
                nome=(cliente["nome"] or "").strip(),
                cpf=cpf or f"SEM-CPF-{cliente['id']:04d}",
                telefone=cliente["telefone"] or None,
                email=cliente["email"] or None,
                endereco=cliente["endereco"] or None,
                created_at=_data_hora_utc(cliente["data_cadastro"]),
            )
        )

    session.flush()

    comissoes: dict[int, tuple[int, int]] = {}
    foto_referencias = 0
    for peca in dados["pecas"]:
        if peca["tipo_comissao"] == "variavel" and peca["percentual_loja"] is not None:
            loja = int(Decimal(str(peca["percentual_loja"])))
            consignante = int(Decimal(str(peca["percentual_cliente"])))
        else:
            loja, consignante = 65, 35

        if loja + consignante != 100:
            raise RuntimeError(f"Comissão inválida na peça {peca['id']}")

        comissoes[peca["id"]] = (loja, consignante)
        if (peca["foto"] or "").strip():
            foto_referencias += 1

        session.add(
            Peca(
                id=peca["id"],
                codigo=peca["codigo"],
                consignante_id=peca["cliente_id"],
                foto_path=None,  # as 5 referências estão quebradas no legado
                descricao=peca["descricao"] or None,
                categoria=peca["categoria"] or None,
                marca=peca["marca"] or None,
                tamanho=peca["tamanho"] or None,
                cor=peca["cor"] or None,
                valor_venda=_centavos(peca["valor"]),
                status=StatusPeca(peca["status"]),
                comissao_loja=loja,
                comissao_consignante=consignante,
                created_at=_data_hora_utc(peca["data_entrada"]),
            )
        )

    session.flush()

    vendas_validas = [
        venda
        for venda in dados["vendas"]
        if venda["id"] not in VENDAS_QUARENTENA
    ]
    por_grupo: dict[str, list[dict]] = {}
    for venda in vendas_validas:
        por_grupo.setdefault(venda["grupo_id"], []).append(venda)

    grupos = {grupo["grupo_id"]: grupo for grupo in dados["grupos"]}
    resumo_grupos = []
    for grupo_id, itens in sorted(por_grupo.items()):
        grupo = grupos[grupo_id]
        total = sum(_centavos(item["valor_venda"]) for item in itens)
        loja_total = 0
        consignante_total = 0
        objetos_itens = []

        for item in itens:
            valor = _centavos(item["valor_venda"])
            if item["percentual_loja"] is not None:
                pct_loja = int(Decimal(str(item["percentual_loja"])))
                pct_consignante = int(Decimal(str(item["percentual_cliente"])))
            else:
                pct_loja, pct_consignante = comissoes[item["peca_id"]]

            if pct_loja + pct_consignante != 100:
                raise RuntimeError(f"Comissão inválida na venda {item['id']}")

            parte_consignante = (valor * pct_consignante + 50) // 100
            parte_loja = valor - parte_consignante
            if parte_loja != _centavos(item["valor_loja"]):
                raise RuntimeError(f"Split da loja divergente na venda {item['id']}")
            if parte_consignante != _centavos(item["valor_cliente"]):
                raise RuntimeError(
                    f"Split da consignante divergente na venda {item['id']}"
                )

            loja_total += parte_loja
            consignante_total += parte_consignante
            objetos_itens.append(
                (
                    item,
                    valor,
                    pct_loja,
                    pct_consignante,
                )
            )

        if loja_total + consignante_total != total:
            raise RuntimeError(f"Totais divergentes no grupo {grupo_id}")

        venda_nova = Venda(
            identificador_grupo=grupo_id,
            valor_total=total,
            comissao_loja_total=loja_total,
            valor_consignantes_total=consignante_total,
            status_venda=StatusVenda.CONCLUIDA,
            created_at=_data_hora_utc(grupo["data_venda"]),
        )
        session.add(venda_nova)
        session.flush()

        for item, valor, pct_loja, pct_consignante in objetos_itens:
            session.add(
                VendaItem(
                    id=item["id"],
                    venda_id=venda_nova.id,
                    peca_id=item["peca_id"],
                    valor_vendido=valor,
                    comissao_loja=pct_loja,
                    comissao_consignante=pct_consignante,
                )
            )

        texto_pagamento = (grupo["forma_pagamento"] or "").strip()
        if texto_pagamento:
            rotulo, valor_texto = texto_pagamento.rsplit(":", 1)
            forma = MAPA_FORMA.get(rotulo.strip())
            if forma is None:
                raise RuntimeError(
                    f"Forma de pagamento desconhecida: {rotulo!r} no grupo {grupo_id}"
                )
            valor_pago = _centavos(valor_texto)
            if valor_pago != total:
                raise RuntimeError(f"Pagamento não fecha no grupo {grupo_id}")
        else:
            forma = FormaPagamento.NAO_INFORMADO
            valor_pago = total

        session.add(
            Pagamento(
                venda_id=venda_nova.id,
                forma_pagamento=forma,
                valor=valor_pago,
            )
        )

        resumo_grupos.append(
            {
                "grupo_id": grupo_id,
                "data_venda": grupo["data_venda"],
                "forma_pagamento": forma.value,
                "total": total,
                "itens": len(itens),
            }
        )

    return {
        "foto_referencias_quebradas": foto_referencias,
        "grupos": resumo_grupos,
    }


def _quarentena(dados: dict) -> list[dict]:
    pecas = {peca["id"]: peca for peca in dados["pecas"]}
    grupos = {grupo["grupo_id"]: grupo for grupo in dados["grupos"]}
    registros = []
    for venda in dados["vendas"]:
        if venda["id"] not in VENDAS_QUARENTENA:
            continue
        peca = pecas.get(venda["peca_id"])
        grupo = grupos.get(venda["grupo_id"], {})
        motivo = (
            "peca_inexistente"
            if venda["id"] in {25, 41, 52}
            else "venda_duplicada_peca_75"
        )
        registros.append(
            {
                "venda_legado_id": venda["id"],
                "peca_id": venda["peca_id"],
                "codigo": peca["codigo"] if peca else None,
                "grupo_id": venda["grupo_id"],
                "data_venda": venda["data_venda"],
                "valor_venda_centavos": _centavos(venda["valor_venda"]),
                "valor_loja_centavos": _centavos(venda["valor_loja"]),
                "valor_cliente_centavos": _centavos(venda["valor_cliente"]),
                "forma_pagamento": grupo.get("forma_pagamento"),
                "motivo": motivo,
            }
        )
    return registros


def _salvar_quarentena(registros: list[dict], workdir: Path) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "registros_quarentena.json").write_text(
        json.dumps(registros, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    campos = list(registros[0].keys()) if registros else []
    with (workdir / "registros_quarentena.csv").open(
        "w", encoding="utf-8", newline=""
    ) as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(registros)


def _copiar_fotos_orfas(source: Path, workdir: Path, referencia: list[str]) -> dict:
    pasta_legado = source.parent.parent / "uploads" / "pecas"
    destino = workdir / "fotos_orfas"
    destino.mkdir(parents=True, exist_ok=True)
    copiadas = 0
    bytes_total = 0

    if pasta_legado.is_dir():
        for arquivo in sorted(pasta_legado.glob("*.png")):
            if arquivo.name in referencia:
                continue
            alvo = destino / arquivo.name
            if not alvo.exists() or alvo.stat().st_size != arquivo.stat().st_size:
                shutil.copy2(arquivo, alvo)
                copiadas += 1
            bytes_total += arquivo.stat().st_size

    return {"copiadas": copiadas, "bytes_total": bytes_total, "destino": str(destino)}


def _validar_banco(caminho: Path) -> dict:
    conexao = sqlite3.connect(f"file:{caminho.as_posix()}?mode=ro", uri=True)
    try:
        integridade = conexao.execute("PRAGMA integrity_check").fetchone()[0]
        fk = conexao.execute("PRAGMA foreign_key_check").fetchall()
        if integridade != "ok":
            raise RuntimeError("Banco migrado não passou no integrity_check.")
        if fk:
            raise RuntimeError(f"foreign_key_check encontrou violações: {fk}")

        def conta(sql: str) -> int:
            return conexao.execute(sql).fetchone()[0]

        resumo = {
            "integridade": integridade,
            "foreign_key_check": len(fk),
            "consignantes": conta("SELECT COUNT(*) FROM consignantes"),
            "cpfs_provisorios": conta(
                "SELECT COUNT(*) FROM consignantes WHERE cpf LIKE 'SEM-CPF-%'"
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
                "SELECT SUM(valor_venda) FROM pecas WHERE status='Disponivel'"
            ),
            "valor_vendido": conta(
                "SELECT SUM(valor_venda) FROM pecas WHERE status='Vendida'"
            ),
            "users": conta("SELECT COUNT(*) FROM users"),
            "vendas": conta("SELECT COUNT(*) FROM vendas"),
            "venda_itens": conta("SELECT COUNT(*) FROM venda_itens"),
            "pagamentos": conta("SELECT COUNT(*) FROM pagamentos"),
            "nao_informado": conta(
                "SELECT COUNT(*) FROM pagamentos WHERE forma_pagamento='Nao Informado'"
            ),
            "itens_valor": conta("SELECT SUM(valor_vendido) FROM venda_itens"),
            "vendas_valor": conta("SELECT SUM(valor_total) FROM vendas"),
            "pagamentos_valor": conta("SELECT SUM(valor) FROM pagamentos"),
            "codigo_min": conexao.execute("SELECT MIN(codigo) FROM pecas").fetchone()[0],
            "codigo_max": conexao.execute("SELECT MAX(codigo) FROM pecas").fetchone()[0],
            "revisao": conexao.execute("SELECT version_num FROM alembic_version").fetchone()[
                0
            ],
        }

        divergencias = conexao.execute(
            "SELECT v.id FROM vendas v "
            "LEFT JOIN (SELECT venda_id, SUM(valor) total FROM pagamentos GROUP BY venda_id) p "
            "ON p.venda_id=v.id "
            "WHERE COALESCE(p.total,0) != v.valor_total"
        ).fetchall()
        resumo["vendas_pagamento_divergente"] = len(divergencias)

        divergencias = conexao.execute(
            "SELECT v.id FROM vendas v "
            "WHERE v.comissao_loja_total + v.valor_consignantes_total != v.valor_total"
        ).fetchall()
        resumo["vendas_split_divergente"] = len(divergencias)

        divergencias = conexao.execute(
            "SELECT v.id FROM vendas v "
            "LEFT JOIN (SELECT venda_id, SUM(valor_vendido) total FROM venda_itens GROUP BY venda_id) i "
            "ON i.venda_id=v.id WHERE COALESCE(i.total,0) != v.valor_total"
        ).fetchall()
        resumo["vendas_itens_divergente"] = len(divergencias)

        return resumo
    finally:
        conexao.close()


def _gerar_relatorio(
    resumo: dict,
    quarentena: list[dict],
    fotos: dict,
    source: Path,
    source_hash: str,
    workdir: Path,
    destino_relatorio: Path,
) -> None:
    total_quarentena = sum(item["valor_venda_centavos"] for item in quarentena)
    linhas = [
        "# Relatório de migração — legado → Club Girassol",
        "",
        f"**Fonte:** `{source.name}`",
        f"**SHA-256 de origem (sem alteração):** `{source_hash}`",
        f"**Revisão Alembic aplicada:** `{resumo['revisao']}`",
        "",
        "## Reconciliação",
        "",
        "| Item | Resultado |",
        "|---|---:|",
        f"| Consignantes | {resumo['consignantes']} |",
        f"| CPFs provisórios | {resumo['cpfs_provisorios']} |",
        f"| Peças | {resumo['pecas']} |",
        f"| Peças disponíveis | {resumo['pecas_disponiveis']} |",
        f"| Peças vendidas | {resumo['pecas_vendidas']} |",
        f"| Valor total das peças | R$ {resumo['valor_pecas'] / 100:.2f} |",
        f"| Valor disponível | R$ {resumo['valor_disponivel'] / 100:.2f} |",
        f"| Valor vendido | R$ {resumo['valor_vendido'] / 100:.2f} |",
        f"| Vendas migradas | {resumo['vendas']} |",
        f"| Itens vendidos | {resumo['venda_itens']} |",
        f"| Soma dos itens | R$ {resumo['itens_valor'] / 100:.2f} |",
        f"| Pagamentos | {resumo['pagamentos']} |",
        f"| Pagamentos “Nao Informado” | {resumo['nao_informado']} |",
        f"| Soma dos pagamentos | R$ {resumo['pagamentos_valor'] / 100:.2f} |",
        f"| Quarentena (vendas) | {len(quarentena)} |",
        f"| Quarentena (valor) | R$ {total_quarentena / 100:.2f} |",
        "",
        "## Integridade",
        "",
        f"- `PRAGMA integrity_check`: **{resumo['integridade']}**",
        f"- `PRAGMA foreign_key_check`: **{resumo['foreign_key_check']} violações**",
        f"- Vendas com pagamento divergente: **{resumo['vendas_pagamento_divergente']}**",
        f"- Vendas com split divergente: **{resumo['vendas_split_divergente']}**",
        f"- Vendas com itens divergentes: **{resumo['vendas_itens_divergente']}**",
        "",
        "## Regras aplicadas",
        "",
        "- 17 CPFs provisórios `SEM-CPF-XXXX` (detalhes apenas em `instance/quarentena_legado/relatorio_sensivel_migracao.json`).",
        "- 5 fotos ausentes migradas com `foto_path = NULL`.",
        f"- {fotos['copiadas']} fotos órfãs copiadas para quarentena ({fotos['bytes_total']} bytes), sem entrar em `storage/products`.",
        "- 3 vendas órfãs + venda duplicada da peça 75 (4 registros, R$ 286,00) em quarentena, fora do banco.",
        "- 41 grupos sem pagamento migrados com a forma histórica `Nao Informado`; 3 grupos sem pagamento estavam integralmente em quarentena.",
        "- Conferência: os 44 grupos legados sem pagamento = 41 migrados (`Nao Informado`) + 3 grupos em quarentena (g22, g25 e g41).",
        "- Datas convertidas para 12:00 UTC-3 = 15:00 UTC.",
        "- Valores convertidos com `Decimal(ROUND_HALF_UP)` para centavos inteiros.",
        "- Usuário `admin` e hash scrypt preservados; `opcoes_peca` não migrada.",
        "",
        "## Quarentena",
        "",
        "Os registros completos estão em `registros_quarentena.json` e `.csv`; nenhum nome ou CPF real é gravado neste relatório.",
        "",
        "| Venda legado | Peça | Código | Grupo | Data | Valor | Motivo |",
        "|---:|---:|---|---|---|---:|---|",
    ]
    for item in quarentena:
        linhas.append(
            f"| {item['venda_legado_id']} | {item['peca_id']} | "
            f"{item['codigo'] or '—'} | {item['grupo_id']} | {item['data_venda']} | "
            f"R$ {item['valor_venda_centavos'] / 100:.2f} | {item['motivo']} |"
        )
    linhas.append("")
    destino_relatorio.parent.mkdir(parents=True, exist_ok=True)
    destino_relatorio.write_text("\n".join(linhas), encoding="utf-8")


def executar_migracao(
    source: Path,
    workdir: Path,
    nome_temp: str = "migracao_dry_run.db",
    destino_relatorio: Path | None = None,
    aplicar: bool = False,
) -> dict:
    source = source.resolve()
    if not source.is_file():
        raise SystemExit(f"Fonte não encontrada: {source}")

    hash_antes = _sha256(source)
    dados = _leitura_legado(source)
    if dados["fingerprint"] != FINGERPRINT_ESPERADO:
        raise SystemExit(
            f"Fingerprint do legado inesperado: {dados['fingerprint']} "
            f"(esperado {FINGERPRINT_ESPERADO})."
        )

    workdir.mkdir(parents=True, exist_ok=True)
    marker = workdir / "migracao_aplicada.json"
    if aplicar and marker.is_file():
        registro = json.loads(marker.read_text(encoding="utf-8"))
        if registro.get("fingerprint") == FINGERPRINT_ESPERADO:
            return {"status": "ja_aplicado", "marker": registro}

    temp = workdir / nome_temp
    temp.unlink(missing_ok=True)
    uri = f"sqlite:///{temp.as_posix()}"
    _aplicar_alembic(uri)

    engine = create_engine(uri)
    try:
        with Session(engine) as session:
            info = _inserir(dados, session)
            session.commit()

        resumo = _validar_banco(temp)
        resumo["grupos_migrados"] = len(info["grupos"])
        resumo["foto_referencias_quebradas"] = info["foto_referencias_quebradas"]

        if resumo["consignantes"] != 27 or resumo["pecas"] != 186:
            raise RuntimeError("Contagem de consignantes/peças divergente.")
        if (
            resumo["cpfs_provisorios"] != 17
            or resumo["pecas_disponiveis"] != 117
            or resumo["pecas_vendidas"] != 69
        ):
            raise RuntimeError("Divergência de CPFs/status de peças.")
        if (
            resumo["valor_pecas"] != 787100
            or resumo["valor_disponivel"] != 520900
            or resumo["valor_vendido"] != 266200
            or resumo["itens_valor"] != 266200
            or resumo["vendas_valor"] != 266200
            or resumo["pagamentos_valor"] != 266200
        ):
            raise RuntimeError("Divergência financeira na reconciliação.")
        if resumo["venda_itens"] != 69 or resumo["vendas"] != 68:
            raise RuntimeError("Divergência de vendas/itens.")
        if resumo["nao_informado"] != 41:
            raise RuntimeError("Quantidade de pagamentos históricos inesperada.")
        if resumo["codigo_max"] != "CG-0191":
            raise RuntimeError("Código máximo divergente.")
        if resumo["vendas_pagamento_divergente"] or resumo["vendas_split_divergente"]:
            raise RuntimeError("RN-07/splits divergentes.")

        quarentena = _quarentena(dados)
        if (
            len(quarentena) != 4
            or sum(item["valor_venda_centavos"] for item in quarentena) != 28600
        ):
            raise RuntimeError("Quarentena divergente.")
        _salvar_quarentena(quarentena, workdir)

        fotos = _copiar_fotos_orfas(
            source,
            workdir,
            [p["foto"] for p in dados["pecas"] if (p["foto"] or "").strip()],
        )

        sensivel = {
            "observacao": "Arquivo com dados pessoais; nunca versionar.",
            "consignantes_cpf_provisorio": [
                {
                    "id": cliente["id"],
                    "nome": cliente["nome"],
                    "cpf_provisorio": f"SEM-CPF-{cliente['id']:04d}",
                }
                for cliente in dados["clientes"]
                if not (cliente["cpf"] or "").strip()
            ],
            "quarentena": quarentena,
        }
        (workdir / "relatorio_sensivel_migracao.json").write_text(
            json.dumps(sensivel, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        relatorio = destino_relatorio or (
            BASE_BACKEND.parent / "docs" / "relatorio_migracao_legado.md"
        )
        _gerar_relatorio(
            resumo, quarentena, fotos, source, hash_antes, workdir, relatorio
        )

        resultado = {
            "status": "dry_run_ok",
            "temp_db": str(temp),
            "resumo": resumo,
            "quarentena": quarentena,
            "fotos": fotos,
            "relatorio": str(relatorio),
        }

        if aplicar:
            from app import create_app
            from app.extensions import db
            from app.services.backup_service import BackupService

            app = create_app()
            with app.app_context():
                backup = BackupService().criar_backup()
                db.session.remove()
                db.engine.dispose()

            destino = Path(
                app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
            )
            destino.parent.mkdir(parents=True, exist_ok=True)
            engine.dispose()
            for sufixo in ("-wal", "-shm"):
                Path(f"{destino}{sufixo}").unlink(missing_ok=True)
            os.replace(temp, destino)

            marker.write_text(
                json.dumps(
                    {
                        "fingerprint": FINGERPRINT_ESPERADO,
                        "aplicado_em": datetime.now(timezone.utc).isoformat(),
                        "backup_seguranca": backup["nome"],
                        "resumo": resumo,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            resultado["status"] = "aplicado"
            resultado["backup_seguranca"] = backup["nome"]

        if _sha256(source) != hash_antes:
            raise RuntimeError("ALERTA: o arquivo legado foi alterado durante a migração!")

        return resultado
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=None)
    parser.add_argument("--workdir", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--dry-run", action="store_true", default=True)
    modo.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    source = args.source or _fonte_padrao()
    workdir = args.workdir or (BASE_BACKEND / "instance" / "quarentena_legado")
    resultado = executar_migracao(
        source=source,
        workdir=workdir,
        nome_temp="migracao_apply.db" if args.apply else "migracao_dry_run.db",
        destino_relatorio=args.report,
        aplicar=args.apply,
    )
    print(json.dumps(resultado, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
