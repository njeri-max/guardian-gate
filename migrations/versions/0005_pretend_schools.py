"""pretend schools for visitors"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("schools", sa.Column("demo_key_hash", sa.String(length=64), nullable=True))
    op.add_column(
        "schools",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_unique_constraint(op.f("uq_schools_demo_key_hash"), "schools", ["demo_key_hash"])
    # A pretend school's history may be deleted with it. No history may ever be edited.
    op.execute("""
        CREATE OR REPLACE FUNCTION keep_history() RETURNS trigger LANGUAGE plpgsql AS
        $$ BEGIN
            IF TG_OP = 'DELETE' AND EXISTS (
                SELECT 1 FROM schools WHERE id = OLD.school_id AND demo_key_hash IS NOT NULL
            ) THEN RETURN OLD; END IF;
            RAISE EXCEPTION 'history events cannot be changed';
        END $$
    """)


def downgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION keep_history() RETURNS trigger LANGUAGE plpgsql AS
        $$ BEGIN RAISE EXCEPTION 'history events cannot be changed'; END $$
    """)
    op.drop_constraint(op.f("uq_schools_demo_key_hash"), "schools", type_="unique")
    op.drop_column("schools", "created_at")
    op.drop_column("schools", "demo_key_hash")
