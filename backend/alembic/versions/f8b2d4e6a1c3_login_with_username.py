"""Log in with a username instead of an email

Revision ID: f8b2d4e6a1c3
Revises: e5c3f7a9d2b4
Create Date: 2026-12-30 12:00:00.000000

The existing account keeps its email as its username until it is renamed with
`python -m app.manage rename`.
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'f8b2d4e6a1c3'
down_revision = 'e5c3f7a9d2b4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index('ix_users_email', table_name='users')
    with op.batch_alter_table('users') as batch:
        batch.alter_column('email', new_column_name='username')
    op.execute("UPDATE users SET username = lower(trim(username))")
    op.create_index('ix_users_username', 'users', ['username'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_users_username', table_name='users')
    with op.batch_alter_table('users') as batch:
        batch.alter_column('username', new_column_name='email')
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
