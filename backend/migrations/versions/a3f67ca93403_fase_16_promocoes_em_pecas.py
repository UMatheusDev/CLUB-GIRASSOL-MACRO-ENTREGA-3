"""fase 16 promocoes em pecas

Revision ID: a3f67ca93403
Revises: 5d1d903fbf88
Create Date: 2026-11-22 13:05:44.421279

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3f67ca93403'
down_revision: Union[str, Sequence[str], None] = '5d1d903fbf88'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Adiciona colunas de promoção na tabela pecas, de forma aditiva."""
    op.add_column(
        "pecas",
        sa.Column("desconto_tipo", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "pecas",
        sa.Column("desconto_percentual", sa.Integer(), nullable=True),
    )
    op.add_column(
        "pecas",
        sa.Column(
            "desconto_centavos",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    """Remove as colunas de promoção da tabela pecas."""
    op.drop_column("pecas", "desconto_centavos")
    op.drop_column("pecas", "desconto_percentual")
    op.drop_column("pecas", "desconto_tipo")
