"""Create the Veriflow baseline schema."""

from alembic import op
import sqlalchemy as sa

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('dataset_batch_rows',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('batch_id', sa.String(length=64), nullable=False),
    sa.Column('row_index', sa.Integer(), nullable=False),
    sa.Column('row_identifier', sa.String(length=128), nullable=False),
    sa.Column('amount_value', sa.Float(), nullable=True),
    sa.Column('risk_score', sa.Float(), nullable=False),
    sa.Column('decision', sa.String(length=32), nullable=False),
    sa.Column('risk_tier', sa.String(length=16), nullable=False),
    sa.Column('row_payload_json', sa.JSON(), nullable=False),
    sa.Column('shap_drivers_json', sa.JSON(), nullable=False),
    sa.Column('plain_english_explanation', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_dataset_batch_rows_batch_id'), 'dataset_batch_rows', ['batch_id'], unique=False)
    op.create_index(op.f('ix_dataset_batch_rows_risk_score'), 'dataset_batch_rows', ['risk_score'], unique=False)
    op.create_index(op.f('ix_dataset_batch_rows_risk_tier'), 'dataset_batch_rows', ['risk_tier'], unique=False)
    op.create_table('drift_reports',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('checked_at', sa.DateTime(), nullable=False),
    sa.Column('sample_size', sa.Integer(), nullable=False),
    sa.Column('overall_psi', sa.Float(), nullable=False),
    sa.Column('max_psi', sa.Float(), nullable=False),
    sa.Column('max_psi_feature', sa.String(length=64), nullable=False),
    sa.Column('drift_detected', sa.Boolean(), nullable=False),
    sa.Column('status_level', sa.String(length=24), nullable=False),
    sa.Column('feature_metrics_json', sa.JSON(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_drift_reports_checked_at'), 'drift_reports', ['checked_at'], unique=False)
    op.create_table('model_versions',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('version', sa.String(length=32), nullable=False),
    sa.Column('model_key', sa.String(length=64), nullable=False),
    sa.Column('display_name', sa.String(length=64), nullable=False),
    sa.Column('mlflow_run_id', sa.String(length=64), nullable=False),
    sa.Column('roc_auc', sa.Float(), nullable=False),
    sa.Column('pr_auc', sa.Float(), nullable=False),
    sa.Column('f1', sa.Float(), nullable=False),
    sa.Column('precision_score', sa.Float(), nullable=False),
    sa.Column('recall_score', sa.Float(), nullable=False),
    sa.Column('trigger_reason', sa.String(length=128), nullable=False),
    sa.Column('promoted_by', sa.String(length=120), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_model_versions_created_at'), 'model_versions', ['created_at'], unique=False)
    op.create_table('system_settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('medium_threshold', sa.Float(), nullable=False),
    sa.Column('high_threshold', sa.Float(), nullable=False),
    sa.Column('psi_moderate_threshold', sa.Float(), nullable=False),
    sa.Column('psi_critical_threshold', sa.Float(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('users',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('full_name', sa.String(length=120), nullable=False),
    sa.Column('email', sa.String(length=160), nullable=False),
    sa.Column('hashed_password', sa.String(length=255), nullable=False),
    sa.Column('role', sa.String(length=32), nullable=False),
    sa.Column('api_key', sa.String(length=64), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_table('audit_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('actor_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.String(length=48), nullable=False),
    sa.Column('resource', sa.String(length=48), nullable=False),
    sa.Column('resource_id', sa.String(length=128), nullable=False),
    sa.Column('details', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_events_action'), 'audit_events', ['action'], unique=False)
    op.create_index(op.f('ix_audit_events_actor_id'), 'audit_events', ['actor_id'], unique=False)
    op.create_index(op.f('ix_audit_events_created_at'), 'audit_events', ['created_at'], unique=False)
    op.create_index(op.f('ix_audit_events_resource_id'), 'audit_events', ['resource_id'], unique=False)
    op.create_table('dataset_batches',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('batch_id', sa.String(length=64), nullable=False),
    sa.Column('filename', sa.String(length=255), nullable=False),
    sa.Column('execution_mode', sa.String(length=32), nullable=False),
    sa.Column('row_count', sa.Integer(), nullable=False),
    sa.Column('flagged_count', sa.Integer(), nullable=False),
    sa.Column('avg_risk_score', sa.Float(), nullable=False),
    sa.Column('max_risk_score', sa.Float(), nullable=False),
    sa.Column('max_risk_amount', sa.Float(), nullable=False),
    sa.Column('model_used', sa.String(length=128), nullable=False),
    sa.Column('target_column', sa.String(length=64), nullable=True),
    sa.Column('schema_profile_json', sa.JSON(), nullable=False),
    sa.Column('metrics_json', sa.JSON(), nullable=True),
    sa.Column('global_shap_json', sa.JSON(), nullable=False),
    sa.Column('histogram_json', sa.JSON(), nullable=False),
    sa.Column('scored_csv_path', sa.String(length=512), nullable=False),
    sa.Column('analyst_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['analyst_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_dataset_batches_batch_id'), 'dataset_batches', ['batch_id'], unique=True)
    op.create_index(op.f('ix_dataset_batches_created_at'), 'dataset_batches', ['created_at'], unique=False)
    op.create_table('transactions',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('transaction_id', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('amount', sa.Float(), nullable=False),
    sa.Column('merchant_category', sa.String(length=64), nullable=False),
    sa.Column('device_type', sa.String(length=64), nullable=False),
    sa.Column('card_present', sa.Boolean(), nullable=False),
    sa.Column('country_mismatch', sa.Boolean(), nullable=False),
    sa.Column('hour_of_day', sa.Integer(), nullable=False),
    sa.Column('tx_count_1h', sa.Integer(), nullable=False),
    sa.Column('tx_count_24h', sa.Integer(), nullable=False),
    sa.Column('distance_from_home_km', sa.Float(), nullable=False),
    sa.Column('account_age_days', sa.Integer(), nullable=False),
    sa.Column('payload_json', sa.JSON(), nullable=False),
    sa.Column('fraud_probability', sa.Float(), nullable=False),
    sa.Column('risk_score', sa.Float(), nullable=False),
    sa.Column('decision', sa.String(length=16), nullable=False),
    sa.Column('risk_tier', sa.String(length=16), nullable=False),
    sa.Column('model_key', sa.String(length=64), nullable=False),
    sa.Column('model_version', sa.String(length=32), nullable=False),
    sa.Column('shap_drivers_json', sa.JSON(), nullable=False),
    sa.Column('plain_english_explanation', sa.Text(), nullable=False),
    sa.Column('analyst_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['analyst_id'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_transactions_created_at'), 'transactions', ['created_at'], unique=False)
    op.create_index(op.f('ix_transactions_decision'), 'transactions', ['decision'], unique=False)
    op.create_index(op.f('ix_transactions_risk_score'), 'transactions', ['risk_score'], unique=False)
    op.create_index(op.f('ix_transactions_risk_tier'), 'transactions', ['risk_tier'], unique=False)
    op.create_index(op.f('ix_transactions_transaction_id'), 'transactions', ['transaction_id'], unique=False)
    op.create_table('investigation_cases',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('transaction_row_id', sa.Integer(), nullable=False),
    sa.Column('assignee_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=24), nullable=False),
    sa.Column('priority', sa.String(length=16), nullable=False),
    sa.Column('outcome', sa.String(length=24), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['assignee_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['transaction_row_id'], ['transactions.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('transaction_row_id')
    )
    op.create_index(op.f('ix_investigation_cases_assignee_id'), 'investigation_cases', ['assignee_id'], unique=False)


def downgrade() -> None:
    raise RuntimeError("Baseline downgrade requires an explicit data migration.")
