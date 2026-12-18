"""Create the application namespace and expose only revision metadata."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA app")
    op.execute("GRANT USAGE ON SCHEMA app TO runtime")
    op.execute("GRANT SELECT ON public.alembic_version TO runtime")


def downgrade() -> None:
    op.execute("REVOKE SELECT ON public.alembic_version FROM runtime")
    op.execute("DROP SCHEMA app RESTRICT")
