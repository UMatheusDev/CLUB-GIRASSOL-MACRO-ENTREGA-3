"""fase 15 promocoes por peca

Revision ID: 5d1d903fbf88
Revises: 9f3c2a7b1d4e
Create Date: 2026-11-22 12:41:46.895445

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5d1d903fbf88'
down_revision: Union[str, Sequence[str], None] = '9f3c2a7b1d4e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Adiciona colunas de promoção, de forma estritamente aditiva."""
    op.add_column(
        "vendas",
        sa.Column(
            "desconto_total_centavos",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "venda_itens",
        sa.Column("valor_original_centavos", sa.Integer(), nullable=True),
    )
    op.add_column(
        "venda_itens",
        sa.Column("desconto_tipo", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "venda_itens",
        sa.Column("desconto_percentual", sa.Integer(), nullable=True),
    )
    op.add_column(
        "venda_itens",
        sa.Column(
            "desconto_centavos",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    """Remove as colunas de promoção."""
    op.drop_column("venda_itens", "desconto_centavos")
    op.drop_column("venda_itens", "desconto_percentual")
    op.drop_column("venda_itens", "desconto_tipo")
    op.drop_column("venda_itens", "valor_original_centavos")
    op.drop_column("vendas", "desconto_total_centavos")
