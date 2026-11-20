"""adiciona forma de pagamento historica Nao Informado

Revision ID: 9f3c2a7b1d4e
Revises: 1bf0350f51f5
Create Date: 2026-11-16

"""

from typing import Sequence, Union

from alembic import op

revision: str = "9f3c2a7b1d4e"
down_revision: Union[str, Sequence[str], None] = "1bf0350f51f5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CONSTRAINT = "ck_pagamentos_forma_pagamento"
VALORES_NOVOS = (
    "forma_pagamento IN ('Pix', 'Dinheiro', 'Cartao de Credito', "
    "'Credito Club', 'Nao Informado')"
)
VALORES_ANTIGOS = (
    "forma_pagamento IN ('Pix', 'Dinheiro', 'Cartao de Credito', "
    "'Credito Club')"
)


def upgrade() -> None:
    with op.batch_alter_table("pagamentos", recreate="always") as batch_op:
        batch_op.drop_constraint(CONSTRAINT, type_="check")
        batch_op.create_check_constraint(CONSTRAINT, VALORES_NOVOS)


def downgrade() -> None:
    with op.batch_alter_table("pagamentos", recreate="always") as batch_op:
        batch_op.drop_constraint(CONSTRAINT, type_="check")
        batch_op.create_check_constraint(CONSTRAINT, VALORES_ANTIGOS)
