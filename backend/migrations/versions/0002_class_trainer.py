"""Assign classes to trainers."""

from alembic import op
import sqlalchemy as sa

revision = "0002_class_trainer"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "gym_classes",
        sa.Column("trainer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index("ix_gym_classes_trainer_id", "gym_classes", ["trainer_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_gym_classes_trainer_id", table_name="gym_classes")
    op.drop_column("gym_classes", "trainer_id")
