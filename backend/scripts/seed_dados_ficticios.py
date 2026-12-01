"""Popula um banco SQLite de demonstração com dados 100% fictícios.

Uso:
    python scripts/seed_dados_ficticios.py --db-path ../club_girassol_demo.db

O caminho do banco é obrigatório. O script recusa qualquer caminho dentro de
backend/instance/, protegendo o banco de produção. O arquivo informado pode não
existir: o schema atual é criado automaticamente. Se já existir, apenas as
tabelas de dados são limpas e repopuladas.

Login de demonstração:
    usuário: professor
    senha:   professor123
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

BASE_BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BASE_BACKEND.parent
sys.path.insert(0, str(BASE_BACKEND))

from app.models import (  # noqa: E402
    Base,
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
from app.utils.money import dividir_valor  # noqa: E402

BANCO_PRODUCAO = (BASE_BACKEND / "instance" / "club_girassol.db").resolve()
DIRETORIO_INSTANCE = (BASE_BACKEND / "instance").resolve()
TABELAS_DADOS = (
    "pagamentos",
    "venda_itens",
    "vendas",
    "pecas",
    "consignantes",
    "users",
)

CONSIGNANTES = [
    (
        "Ana Clara Demo",
        "000.000.000-01",
        "(11) 90000-0001",
        "ana.demo@example.com",
        "Rua das Flores, 101 - São Paulo/SP",
    ),
    (
        "Beatriz Teste",
        "000.000.000-02",
        "(11) 90000-0002",
        "beatriz.teste@example.com",
        "Avenida Central, 202 - São Paulo/SP",
    ),
    (
        "Carla Exemplo",
        "000.000.000-03",
        "(11) 90000-0003",
        "carla.exemplo@example.com",
        "Rua do Sol, 303 - São Paulo/SP",
    ),
    (
        "Débora Mock",
        "000.000.000-04",
        "(11) 90000-0004",
        "debora.mock@example.com",
        "Alameda Verde, 404 - São Paulo/SP",
    ),
    (
        "Elisa Seed",
        "000.000.000-05",
        "(11) 90000-0005",
        "elisa.seed@example.com",
        "Rua das Acácias, 505 - São Paulo/SP",
    ),
    (
        "Fernanda Fake",
        "000.000.000-06",
        "(11) 90000-0006",
        "fernanda.fake@example.com",
        "Travessa do Girassol, 606 - São Paulo/SP",
    ),
]

# consignante, descrição, categoria, marca, tamanho, cor, valor, comissões,
# status, dias desde a entrada.
PECAS = [
    (0, "Vestido floral midi", "Vestidos", "Marca Demo", "M", "Amarelo", 12900, 65, 35, StatusPeca.DISPONIVEL, 95),
    (0, "Blazer oversized", "Blazers", "Ateliê Fictício", "M", "Marrom", 14900, 60, 40, StatusPeca.DISPONIVEL, 30),
    (0, "Jaqueta jeans clássica", "Jaquetas", "Estilo Teste", "G", "Azul", 13900, 65, 35, StatusPeca.VENDIDA, 75),
    (0, "Blusa cropped canelada", "Blusas", "Marca Demo", "P", "Rosa", 4500, 65, 35, StatusPeca.VENDIDA, 60),
    (1, "Blusa de seda", "Blusas", "Ateliê Fictício", "P", "Creme", 6900, 65, 35, StatusPeca.DISPONIVEL, 72),
    (1, "Camisa branca básica", "Camisas", "Estilo Teste", "P", "Branco", 5900, 65, 35, StatusPeca.DISPONIVEL, 15),
    (1, "Regata canelada", "Blusas", "Marca Demo", "P", "Off white", 3500, 50, 50, StatusPeca.DISPONIVEL, 10),
    (1, "Saia midi plissada", "Saias", "Ateliê Fictício", "G", "Verde", 6900, 60, 40, StatusPeca.DISPONIVEL, 33),
    (2, "Calça jeans reta", "Calças", "Estilo Teste", "38", "Azul", 8900, 50, 50, StatusPeca.DISPONIVEL, 40),
    (2, "Short jeans", "Shorts", "Marca Demo", "40", "Azul", 4900, 50, 50, StatusPeca.CANCELADA, 85),
    (2, "Mochila pequena", "Bolsas", "Ateliê Fictício", "Único", "Bege", 8900, 60, 40, StatusPeca.DISPONIVEL, 45),
    (2, "Bolsa estruturada", "Bolsas", "Marca Demo", "Único", "Preto", 12900, 65, 35, StatusPeca.DISPONIVEL, 78),
    (3, "Bolsa trançada", "Bolsas", "Marca Demo", "Único", "Caramelo", 15900, 60, 40, StatusPeca.DISPONIVEL, 120),
    (3, "Vestido festa vinho", "Vestidos", "Ateliê Fictício", "P", "Vinho", 21900, 65, 35, StatusPeca.VENDIDA, 110),
    (3, "Calça alfaiataria", "Calças", "Estilo Teste", "38", "Preto", 10900, 65, 35, StatusPeca.VENDIDA, 100),
    (3, "Casaco de lã", "Casacos", "Marca Demo", "M", "Cinza", 18900, 65, 35, StatusPeca.DISPONIVEL, 130),
    (4, "Saia plissada dourada", "Saias", "Ateliê Fictício", "M", "Dourado", 7900, 65, 35, StatusPeca.VENDIDA, 80),
    (4, "Vestido preto básico", "Vestidos", "Estilo Teste", "G", "Preto", 9900, 65, 35, StatusPeca.VENDIDA, 65),
    (4, "Tênis casual", "Calçados", "Marca Demo", "37", "Branco", 11900, 60, 40, StatusPeca.DISPONIVEL, 20),
    (4, "Sandália salto dourada", "Calçados", "Estilo Teste", "36", "Dourado", 7900, 50, 50, StatusPeca.CANCELADA, 90),
    (5, "Vestido xadrez", "Vestidos", "Ateliê Fictício", "M", "Vermelho", 8900, 65, 35, StatusPeca.DISPONIVEL, 68),
    (5, "Cinto de couro", "Acessórios", "Marca Demo", "M", "Preto", 3900, 65, 35, StatusPeca.DISPONIVEL, 55),
    (5, "Lenço estampado", "Acessórios", "Estilo Teste", "Único", "Amarelo", 2900, 50, 50, StatusPeca.DISPONIVEL, 5),
    (5, "Camiseta básica", "Camisas", "Ateliê Fictício", "G", "Branco", 3200, 65, 35, StatusPeca.DISPONIVEL, 12),
]

VENDAS = [
    {
        "indices": [2, 3],
        "dias_atras": 0,
        "horas_atras": 1,
        "pagamentos": [(FormaPagamento.PIX, None)],
        "desconto_bps": {},
    },
    {
        "indices": [13],
        "dias_atras": 0,
        "horas_atras": 3,
        "pagamentos": [
            (FormaPagamento.PIX, 12000),
            (FormaPagamento.DINHEIRO, None),
        ],
        "desconto_bps": {},
    },
    {
        "indices": [16],
        "dias_atras": 1,
        "horas_atras": 0,
        "pagamentos": [(FormaPagamento.CARTAO_CREDITO, None)],
        "desconto_bps": {},
    },
    {
        "indices": [14],
        "dias_atras": 3,
        "horas_atras": 0,
        "pagamentos": [(FormaPagamento.PIX, None)],
        "desconto_bps": {14: 1000},
    },
    {
        "indices": [17],
        "dias_atras": 40,
        "horas_atras": 0,
        "pagamentos": [(FormaPagamento.PIX, None)],
        "desconto_bps": {},
    },
]


def _validar_caminho(db_path: str) -> Path:
    caminho = Path(db_path).expanduser().resolve()
    if caminho == BANCO_PRODUCAO or caminho.is_relative_to(DIRETORIO_INSTANCE):
        raise SystemExit(
            "Recusado: o caminho informado aponta para o banco de produção "
            "ou para backend/instance/. Use um arquivo de demonstração fora "
            "dessa pasta."
        )
    if caminho.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}:
        raise SystemExit(
            "Recusado: informe um arquivo SQLite com extensão .db, .sqlite ou .sqlite3."
        )
    if caminho.exists() and not caminho.is_file():
        raise SystemExit(f"Recusado: o caminho não é um arquivo: {caminho}")
    return caminho


def _limpar_dados(session: Session) -> None:
    for modelo in (Pagamento, VendaItem, Venda, Peca, Consignante, User):
        session.execute(delete(modelo))

    conexao = session.connection()
    conexao.exec_driver_sql(
        "CREATE TABLE IF NOT EXISTS _seed_sequence "
        "(id INTEGER PRIMARY KEY AUTOINCREMENT)"
    )
    conexao.exec_driver_sql("DROP TABLE _seed_sequence")
    for tabela in TABELAS_DADOS:
        conexao.exec_driver_sql(
            "DELETE FROM sqlite_sequence WHERE name = ?", (tabela,)
        )


def _criar_venda(
    session: Session,
    indices: list[int],
    pecas: list[Peca],
    descontos_bps: dict[int, int],
    data_venda: datetime,
    formas: list[tuple[FormaPagamento, int | None]],
) -> Venda:
    itens: list[VendaItem] = []
    total = 0
    total_loja = 0
    total_consignante = 0
    total_desconto = 0

    for indice in indices:
        peca = pecas[indice]
        valor_original = peca.valor_venda
        basis_points = descontos_bps.get(indice, 0)
        desconto = (valor_original * basis_points + 5000) // 10000
        valor_final = valor_original - desconto
        loja, consignante = dividir_valor(
            valor_final, peca.comissao_consignante
        )

        itens.append(
            VendaItem(
                peca=peca,
                valor_vendido=valor_final,
                valor_original_centavos=valor_original,
                desconto_tipo="percentual" if basis_points else None,
                desconto_percentual=basis_points or None,
                desconto_centavos=desconto,
                comissao_loja=peca.comissao_loja,
                comissao_consignante=peca.comissao_consignante,
            )
        )
        total += valor_final
        total_loja += loja
        total_consignante += consignante
        total_desconto += desconto
        peca.status = StatusPeca.VENDIDA

    pagamentos: list[Pagamento] = []
    valores_informados = [valor for _, valor in formas if valor is not None]
    soma_informada = sum(valores_informados)
    for forma, valor in formas:
        if valor is None:
            valor = total - soma_informada
        pagamentos.append(Pagamento(forma_pagamento=forma, valor=valor))

    venda = Venda(
        valor_total=total,
        comissao_loja_total=total_loja,
        valor_consignantes_total=total_consignante,
        desconto_total_centavos=total_desconto,
        status_venda=StatusVenda.CONCLUIDA,
        created_at=data_venda,
        itens=itens,
        pagamentos=pagamentos,
    )
    session.add(venda)
    return venda


def _validar_seed(session: Session) -> dict:
    total_vendas = session.query(Venda).count()
    total_itens = session.query(VendaItem).count()
    total_pagamentos = session.query(Pagamento).count()

    for venda in session.query(Venda).all():
        itens = sum(item.valor_vendido for item in venda.itens)
        pagamentos = sum(pagamento.valor for pagamento in venda.pagamentos)
        if itens != venda.valor_total or pagamentos != venda.valor_total:
            raise RuntimeError(
                f"Venda inconsistente: itens={itens}, pagamentos={pagamentos}, "
                f"total={venda.valor_total}"
            )
        if (
            venda.comissao_loja_total + venda.valor_consignantes_total
            != venda.valor_total
        ):
            raise RuntimeError(
                f"Split inconsistente na venda {venda.id}."
            )

    return {
        "consignantes": session.query(Consignante).count(),
        "pecas": session.query(Peca).count(),
        "vendas": total_vendas,
        "itens": total_itens,
        "pagamentos": total_pagamentos,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db-path",
        required=True,
        help="Caminho do banco SQLite de demonstração (fora de backend/instance/).",
    )
    args = parser.parse_args()

    caminho = _validar_caminho(args.db_path)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{caminho.as_posix()}"
    engine = create_engine(url)

    print(f"Banco de demonstração: {caminho}")
    print("Criando/verificando schema atual...")
    Base.metadata.create_all(engine)

    agora = datetime.now(timezone.utc).replace(tzinfo=None)

    with Session(engine) as session:
        print("Limpando apenas as tabelas de dados do arquivo informado...")
        _limpar_dados(session)

        session.add(
            User(
                username="professor",
                password_hash=generate_password_hash("professor123"),
                created_at=agora,
            )
        )

        consignantes = [
            Consignante(
                nome=nome,
                cpf=cpf,
                telefone=telefone,
                email=email,
                endereco=endereco,
                created_at=agora - timedelta(days=180 - indice * 15),
            )
            for indice, (nome, cpf, telefone, email, endereco) in enumerate(
                CONSIGNANTES
            )
        ]
        session.add_all(consignantes)
        session.flush()

        pecas: list[Peca] = []
        for indice, (
            consignante_id,
            descricao,
            categoria,
            marca,
            tamanho,
            cor,
            valor,
            comissao_loja,
            comissao_consignante,
            status,
            dias_entrada,
        ) in enumerate(PECAS, start=1):
            pecas.append(
                Peca(
                    codigo=f"CG-{indice:04d}",
                    consignante=consignantes[consignante_id],
                    foto_path=None,
                    descricao=descricao,
                    categoria=categoria,
                    marca=marca,
                    tamanho=tamanho,
                    cor=cor,
                    valor_venda=valor,
                    status=status,
                    comissao_loja=comissao_loja,
                    comissao_consignante=comissao_consignante,
                    created_at=agora - timedelta(days=dias_entrada),
                )
            )
        session.add_all(pecas)
        session.flush()

        for especificacao in VENDAS:
            data_venda = (
                agora
                - timedelta(days=especificacao["dias_atras"])
                - timedelta(hours=especificacao["horas_atras"])
            )
            _criar_venda(
                session,
                especificacao["indices"],
                pecas,
                especificacao["desconto_bps"],
                data_venda,
                especificacao["pagamentos"],
            )

        session.commit()
        resumo = _validar_seed(session)

    engine.dispose()
    print("Banco de demonstração criado e validado com sucesso.")
    print(
        "Registros: "
        f"{resumo['consignantes']} consignantes, "
        f"{resumo['pecas']} peças, "
        f"{resumo['vendas']} vendas, "
        f"{resumo['itens']} itens e "
        f"{resumo['pagamentos']} pagamentos."
    )
    print("Login de demonstração: professor / professor123")


if __name__ == "__main__":
    main()
