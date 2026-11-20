"""Inspeção somente leitura do banco legado do Club Girassol.

Uso:
    python backend/scripts/audit_legado.py --audit-dir backend/instance/audit_legado

Nunca abre o banco original em modo de escrita. Todos os bancos analisados
devem estar na cópia isolada informada em --audit-dir.
"""

import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def conectar(caminho: Path) -> sqlite3.Connection:
    conexao = sqlite3.connect(f"file:{caminho.as_posix()}?mode=ro", uri=True)
    conexao.row_factory = sqlite3.Row
    return conexao


def fingerprint(conexao: sqlite3.Connection) -> str:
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


def inventariar(pasta: Path) -> list[dict]:
    itens = []
    for arquivo in sorted(pasta.glob("*.db")):
        conexao = conectar(arquivo)
        try:
            integridade = conexao.execute("PRAGMA integrity_check").fetchone()[0]
            tabelas = [
                linha[0]
                for linha in conexao.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table' AND name != 'sqlite_sequence' ORDER BY name"
                )
            ]
            contagens = {
                tabela: conexao.execute(
                    f'SELECT COUNT(*) FROM "{tabela}"'
                ).fetchone()[0]
                for tabela in tabelas
            }
            itens.append(
                {
                    "arquivo": arquivo.name,
                    "bytes": arquivo.stat().st_size,
                    "modificado": datetime.fromtimestamp(
                        arquivo.stat().st_mtime
                    ).isoformat(timespec="seconds"),
                    "integridade": integridade,
                    "contagens": contagens,
                    "fingerprint": fingerprint(conexao),
                }
            )
        finally:
            conexao.close()
    return itens


def cpf_valido(cpf: str) -> bool:
    digitos = "".join(ch for ch in cpf if ch.isdigit())
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(
            int(digitos[i]) * (tamanho + 1 - i) for i in range(tamanho)
        )
        digito = (soma * 10) % 11
        if digito == 10:
            digito = 0
        if digito != int(digitos[tamanho]):
            return False
    return True


def auditar_principal(caminho: Path, manifest: list[dict], sistema: str) -> dict:
    con = conectar(caminho)
    try:
        def q(sql, params=()):
            return con.execute(sql, params).fetchall()

        clientes = [dict(linha) for linha in q("SELECT * FROM clientes")]
        pecas = [dict(linha) for linha in q("SELECT * FROM pecas")]
        vendas = [dict(linha) for linha in q("SELECT * FROM vendas")]
        grupos = [dict(linha) for linha in q("SELECT * FROM vendas_grupos")]

        cpf_vazios = [
            {"id": c["id"], "nome": c["nome"]}
            for c in clientes
            if not (c["cpf"] or "").strip()
        ]
        cpf_invalidos = [
            {"id": c["id"], "nome": c["nome"], "cpf": c["cpf"]}
            for c in clientes
            if (c["cpf"] or "").strip() and not cpf_valido(c["cpf"])
        ]
        cpf_duplicados = [
            {"cpf": cpf, "total": total}
            for cpf, total in Counter(
                c["cpf"] for c in clientes if (c["cpf"] or "").strip()
            ).items()
            if total > 1
        ]

        codigos = [
            p["codigo"]
            for p in pecas
            if (p["codigo"] or "").startswith("CG-")
            and (p["codigo"] or "")[3:].isdigit()
        ]
        numeros = {int(codigo[3:]) for codigo in codigos}
        gaps = sorted(set(range(1, max(numeros) + 1)) - numeros) if numeros else []

        ids_pecas = {p["id"] for p in pecas}
        vendas_orfas = [
            {
                "venda_id": v["id"],
                "peca_id": v["peca_id"],
                "grupo_id": v["grupo_id"],
                "data": v["data_venda"],
                "valor": v["valor_venda"],
            }
            for v in vendas
            if v["peca_id"] not in ids_pecas
        ]
        duplicadas = []
        contagem = Counter(v["peca_id"] for v in vendas if v["peca_id"] in ids_pecas)
        for peca_id, total in contagem.items():
            if total > 1:
                duplicadas.append(
                    {
                        "peca_id": peca_id,
                        "vendas": [
                            {
                                "id": v["id"],
                                "grupo_id": v["grupo_id"],
                                "data": v["data_venda"],
                                "valor": v["valor_venda"],
                            }
                            for v in vendas
                            if v["peca_id"] == peca_id
                        ],
                    }
                )

        grupos_sem_pagamento = sum(
            1
            for g in grupos
            if not (g["forma_pagamento"] or "").strip()
        )
        pagamentos = [
            g["forma_pagamento"]
            for g in grupos
            if (g["forma_pagamento"] or "").strip()
        ]
        formas = Counter(
            texto.rsplit(":", 1)[0] if ":" in texto else texto
            for texto in pagamentos
        )
        divergencias_pagamento = []
        for grupo in grupos:
            texto = grupo["forma_pagamento"] or ""
            if not texto.strip():
                continue
            total = sum(
                v["valor_venda"] or 0
                for v in vendas
                if v["grupo_id"] == grupo["grupo_id"]
            )
            try:
                valor = Decimal(texto.rsplit(":", 1)[1])
            except (IndexError, ValueError):
                divergencias_pagamento.append(
                    {"grupo_id": grupo["grupo_id"], "texto": texto, "motivo": "parse"}
                )
                continue
            if valor != Decimal(str(round(total, 2))):
                divergencias_pagamento.append(
                    {
                        "grupo_id": grupo["grupo_id"],
                        "texto": texto,
                        "total": total,
                    }
                )

        somas_divergentes = [
            {"id": v["id"]}
            for v in vendas
            if round(
                Decimal(str(v["valor_loja"] or 0))
                + Decimal(str(v["valor_cliente"] or 0)),
                2,
            )
            != round(Decimal(str(v["valor_venda"] or 0)), 2)
        ]
        valores_precisao = []
        for p in pecas:
            if Decimal(str(p["valor"] or 0)).as_tuple().exponent < -2:
                valores_precisao.append({"pecas": p["id"], "valor": p["valor"]})
        for v in vendas:
            for campo in ("valor_venda", "valor_loja", "valor_cliente"):
                if Decimal(str(v[campo] or 0)).as_tuple().exponent < -2:
                    valores_precisao.append(
                        {"vendas": v["id"], campo: v[campo]}
                    )

        efetivas = Counter()
        divergencias_comissao = []
        for v in vendas:
            if not v["valor_venda"]:
                continue
            percentual = round(
                float(v["valor_loja"] or 0) / float(v["valor_venda"]) * 100, 2
            )
            efetivas[percentual] += 1
            if (
                v["percentual_loja"] is not None
                and abs(percentual - v["percentual_loja"]) > 0.01
            ):
                divergencias_comissao.append({"id": v["id"], "efetiva": percentual})

        arquivos_fisicos = {
            item["relativo"]
            for item in manifest
            if item["sistema"] == sistema and not item["relativo"].endswith(".gitkeep")
        }
        referencias = [
            {"peca_id": p["id"], "codigo": p["codigo"], "foto": p["foto"]}
            for p in pecas
            if (p["foto"] or "").strip()
        ]
        fotos_quebradas = [
            ref
            for ref in referencias
            if ref["foto"] not in arquivos_fisicos
            and f"pecas/{ref['foto']}" not in arquivos_fisicos
        ]
        orfas = sorted(
            arquivo
            for arquivo in arquivos_fisicos
            if Path(arquivo).name
            not in {ref["foto"] for ref in referencias}
        )

        datas_invalidas = []
        for tabela, campo in (
            ("clientes", "data_cadastro"),
            ("pecas", "data_entrada"),
            ("vendas", "data_venda"),
        ):
            for linha in q(f"SELECT id, {campo} FROM {tabela}"):
                valor = (linha[campo] or "").strip()
                try:
                    datetime.strptime(valor, "%Y-%m-%d")
                except ValueError:
                    datas_invalidas.append(
                        {"tabela": tabela, "id": linha["id"], "valor": valor}
                    )

        return {
            "clientes": len(clientes),
            "pecas": len(pecas),
            "vendas": len(vendas),
            "grupos": len(grupos),
            "consignantes_sem_cpf": cpf_vazios,
            "cpfs_invalidos": cpf_invalidos,
            "cpfs_duplicados": cpf_duplicados,
            "clientes_sem_pecas": [
                {"id": c["id"], "nome": c["nome"]}
                for c in clientes
                if c["id"] not in {p["cliente_id"] for p in pecas}
            ],
            "codigos_fora_padrao": [
                p["codigo"]
                for p in pecas
                if p["codigo"] not in set(codigos)
            ],
            "codigos_duplicados": [
                codigo
                for codigo, total in Counter(p["codigo"] for p in pecas).items()
                if total > 1
            ],
            "codigo_max": max(codigos) if codigos else None,
            "codigo_gaps": gaps,
            "pecas_consignante_invalido": [
                p["id"]
                for p in pecas
                if p["cliente_id"] not in {c["id"] for c in clientes}
            ],
            "pecas_valor_invalido": [
                p["id"] for p in pecas if p["valor"] is None or p["valor"] <= 0
            ],
            "status_pecas": dict(Counter(p["status"] for p in pecas)),
            "vendas_orfas": vendas_orfas,
            "vendas_peca_duplicada": duplicadas,
            "grupos_sem_pagamento": grupos_sem_pagamento,
            "formas_pagamento": dict(formas),
            "pagamentos_divergentes": divergencias_pagamento,
            "vendas_soma_divergente": somas_divergentes,
            "valores_mais_de_2_casas": valores_precisao,
            "comissoes_efetivas": dict(efetivas),
            "comissoes_divergentes": divergencias_comissao,
            "datas_invalidas": datas_invalidas,
            "fotos_referenciadas": referencias,
            "fotos_quebradas": fotos_quebradas,
            "fotos_orfas": orfas,
            "fotos_fisicas": len(arquivos_fisicos),
        }
    finally:
        con.close()


def contagens_alvo(caminho: Path) -> dict:
    if not caminho.is_file():
        return {"existente": False}
    con = conectar(caminho)
    try:
        tabelas = [
            "users",
            "consignantes",
            "pecas",
            "vendas",
            "venda_itens",
            "pagamentos",
        ]
        return {
            "existente": True,
            "contagens": {
                tabela: con.execute(
                    f"SELECT COUNT(*) FROM {tabela}"
                ).fetchone()[0]
                for tabela in tabelas
            },
        }
    finally:
        con.close()


def main() -> None:
    base_backend = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--audit-dir",
        type=Path,
        default=base_backend / "instance" / "audit_legado",
    )
    parser.add_argument(
        "--target-db",
        type=Path,
        default=base_backend / "instance" / "club_girassol.db",
    )
    args = parser.parse_args()

    bancos = args.audit_dir / "bancos"
    manifest_path = args.audit_dir / "fotos_manifest.json"
    manifest = []
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))

    inventario = inventariar(bancos)
    principal = bancos / "client_database.db"
    if not principal.is_file():
        principal = Path(inventario[-1]["arquivo"])

    resultado = {
        "inventario": inventario,
        "principal": principal.name,
        "auditoria": auditar_principal(principal, manifest, "client"),
        "novo_banco": contagens_alvo(args.target_db),
    }
    print(json.dumps(resultado, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
