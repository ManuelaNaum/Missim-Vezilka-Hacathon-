"""Initial WattWise tables.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("energy_datasets",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("data_type", sa.String(20), nullable=False), sa.Column("source", sa.String(255), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False), sa.Column("coverage_start", sa.String(40), nullable=False),
        sa.Column("coverage_end", sa.String(40), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table("energy_records", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dataset_id", sa.Integer(), sa.ForeignKey("energy_datasets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.String(40), nullable=False), sa.Column("consumption_kwh", sa.Float(), nullable=False))
    op.create_index("ix_energy_records_dataset_id", "energy_records", ["dataset_id"])
    op.create_index("ix_energy_records_timestamp", "energy_records", ["timestamp"])
    op.create_table("electricity_prices", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("timestamp", sa.String(40), nullable=False), sa.Column("market", sa.String(40), nullable=False),
        sa.Column("price_eur_mwh", sa.Float(), nullable=False), sa.Column("source", sa.String(255), nullable=False))
    op.create_index("ix_electricity_prices_timestamp", "electricity_prices", ["timestamp"])
    op.create_index("ix_electricity_prices_market", "electricity_prices", ["market"])
    op.create_table("audit_events", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_type", sa.String(80), nullable=False), sa.Column("entity_type", sa.String(80), nullable=False),
        sa.Column("entity_id", sa.String(80), nullable=False), sa.Column("details", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_audit_events_event_type", "audit_events", ["event_type"])

def downgrade():
    op.drop_table("audit_events")
    op.drop_table("electricity_prices")
    op.drop_table("energy_records")
    op.drop_table("energy_datasets")
