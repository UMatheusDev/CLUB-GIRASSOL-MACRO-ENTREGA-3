import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Peca
from scripts.migrate_legado import FINGERPRINT_ESPERADO, executar_migracao

ORIGEM = (
    Path.home()
    / "OneDrive"
    / "Área de Trabalho"
    / "ClubGirassol_Cliente"
    / "database"
    / "club_girassol.db"
)

pytestmark = pytest.mark.skipif(
    not ORIGEM.is_file(),
    reason="Banco legado canônico não está disponível nesta máquina.",
)


def _sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def migracao(tmp_path_factory):
    trabalho = tmp_path_factory.mktemp("migracao-legado")
    relatorio = trabalho / "relatorio.md"
    hash_antes = _sha256(ORIGEM)

    resultado = executar_migracao(
        source=ORIGEM,
        workdir=trabalho,
        nome_temp="migrado.db",
        destino_relatorio=relatorio,
    )

    assert _sha256(ORIGEM) == hash_antes, "O banco legado original foi alterado!"
    resultado["hash_antes"] = hash_antes
    resultado["hash_depois"] = _sha256(ORIGEM)
    resultado["relatorio_path"] = relatorio
    return resultado


@pytest.fixture()
def app_migrado(tmp_path, migracao):
    origem = Path(migracao["temp_db"])
    banco = tmp_path / "api.db"
    shutil.copy2(origem, banco)
    storage = tmp_path / "storage"
    (storage / "products").mkdir(parents=True)

    application = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{banco.as_posix()}",
            "BACKUP_PATH": str(tmp_path / "backups"),
            "STORAGE_PATH": str(storage),
        },
    )
    with application.app_context():
        yield application
        db.session.remove()


@pytest.fixture()
def client(app_migrado):
    token = create_access_token(identity="qa-migracao")
    return app_migrado.test_client(), {"Authorization": f"Bearer {token}"}


def test_reconciliacao_exata(migracao):
    resumo = migracao["resumo"]

    assert resumo["integridade"] == "ok"
    assert resumo["foreign_key_check"] == 0
    assert resumo["consignantes"] == 27
    assert resumo["cpfs_provisorios"] == 17
    assert resumo["pecas"] == 186
    assert resumo["pecas_disponiveis"] == 117
    assert resumo["pecas_vendidas"] == 69
    assert resumo["valor_pecas"] == 787100
    assert resumo["valor_disponivel"] == 520900
    assert resumo["valor_vendido"] == 266200
    assert resumo["vendas"] == 68
    assert resumo["venda_itens"] == 69
    assert resumo["itens_valor"] == 266200
    assert resumo["pagamentos"] == 68
    assert resumo["nao_informado"] == 41
    assert resumo["pagamentos_valor"] == 266200
    assert resumo["vendas_pagamento_divergente"] == 0
    assert resumo["vendas_split_divergente"] == 0
    assert resumo["vendas_itens_divergente"] == 0
    assert resumo["codigo_min"] == "CG-0001"
    assert resumo["codigo_max"] == "CG-0191"
    assert resumo["revisao"] == "a3f67ca93403"


def test_quarentena_e_fotos(migracao):
    quarentena = migracao["quarentena"]
    assert len(quarentena) == 4
    assert {item["venda_legado_id"] for item in quarentena} == {22, 25, 41, 52}
    assert sum(item["valor_venda_centavos"] for item in quarentena) == 28600
    assert migracao["fotos"]["copiadas"] == 9
    assert migracao["fotos"]["bytes_total"] == 20194806

    pasta_quarentena = Path(migracao["fotos"]["destino"])
    assert len(list(pasta_quarentena.glob("*.png"))) == 9
    assert migracao["resumo"]["foto_referencias_quebradas"] == 5


def test_hash_do_legado_permanece_igual(migracao):
    assert migracao["hash_antes"] == migracao["hash_depois"]


def test_relatorio_publico_nao_tem_dados_pessoais(migracao):
    import re

    texto = Path(migracao["relatorio_path"]).read_text(encoding="utf-8")
    assert "Relatório" in texto
    assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}", texto)
    assert not re.search(r"SEM-CPF-\d{4}", texto)


def test_dados_migrados_no_banco(migracao):
    conexao = sqlite3.connect(
        f"file:{Path(migracao['temp_db']).as_posix()}?mode=ro", uri=True
    )
    try:
        provisorios = conexao.execute(
            "SELECT cpf FROM consignantes WHERE cpf LIKE 'SEM-CPF-%'"
        ).fetchall()
        assert len(provisorios) == 17
        assert len({linha[0] for linha in provisorios}) == 17
        assert all(len(linha[0]) <= 14 for linha in provisorios)

        fotos = conexao.execute(
            "SELECT COUNT(*) FROM pecas WHERE foto_path IS NOT NULL"
        ).fetchone()[0]
        assert fotos == 0

        datas = conexao.execute("SELECT created_at FROM pecas LIMIT 1").fetchone()[0]
        assert datas.endswith("15:00:00.000000")

        vendas = conexao.execute("SELECT created_at FROM vendas LIMIT 1").fetchone()[0]
        assert vendas.endswith("15:00:00.000000")
    finally:
        conexao.close()


def test_api_lista_vendas_e_relatorios_do_legado(client):
    http, headers = client

    vendas = http.get("/api/vendas", headers=headers)
    assert vendas.status_code == 200
    dados = vendas.get_json()["data"]
    assert len(dados) == 68
    assert sum(item["valor_total"] for item in dados) == 266200
    formas = {
        pagamento["forma_pagamento"]
        for venda in dados
        for pagamento in venda["pagamentos"]
    }
    assert "Nao Informado" in formas
    nao_informado = sum(
        1
        for venda in dados
        for pagamento in venda["pagamentos"]
        if pagamento["forma_pagamento"] == "Nao Informado"
    )
    assert nao_informado == 41

    relatorio = http.get(
        "/api/relatorios",
        headers=headers,
        query_string={
            "data_inicio": "2026-07-01",
            "data_fim": "2026-09-30",
        },
    )
    assert relatorio.status_code == 200
    resumo = relatorio.get_json()["data"]["resumo"]
    assert resumo["total_vendas"] == 68
    assert resumo["total_bruto"] == 266200
    assert resumo["comissao_loja"] == 170240
    assert resumo["valor_consignantes"] == 95960


def test_pdv_rejeita_nao_informado(client, app_migrado):
    http, headers = client
    with app_migrado.app_context():
        peca = db.session.scalar(
            select(Peca).where(Peca.status == "Disponivel").limit(1)
        )
        assert peca is not None
        peca_id = peca.id
        valor = peca.valor_venda

    resposta = http.post(
        "/api/vendas",
        headers=headers,
        json={
            "peca_ids": [peca_id],
            "pagamentos": [
                {"forma_pagamento": "Nao Informado", "valor": valor}
            ],
        },
    )

    assert resposta.status_code == 400
    assert "históricos" in resposta.get_json()["message"]
    assert http.get("/api/health").status_code == 200


def test_continuidade_de_codigo_cria_cg_0192(client, app_migrado):
    http, headers = client
    with app_migrado.app_context():
        consignante_id = db.session.scalar(
            select(Peca.consignante_id).limit(1)
        )

    resposta = http.post(
        "/api/pecas",
        headers=headers,
        json={
            "consignante_id": consignante_id,
            "valor_venda": 1000,
            "descricao": "Peça criada após a migração",
            "categoria": "Teste",
            "tamanho": "M",
        },
    )

    assert resposta.status_code == 201
    assert resposta.get_json()["data"]["codigo"] == "CG-0192"

def test_apply_idempotente_nao_toca_banco(tmp_path, migracao):
    workdir = tmp_path / "aplicacao"
    workdir.mkdir()
    (workdir / "migracao_aplicada.json").write_text(
        json.dumps({"fingerprint": FINGERPRINT_ESPERADO}), encoding="utf-8"
    )

    resultado = executar_migracao(
        source=ORIGEM,
        workdir=workdir,
        nome_temp="nao_deve_rodar.db",
        aplicar=True,
    )

    assert resultado["status"] == "ja_aplicado"
    assert not (workdir / "nao_deve_rodar.db").exists()