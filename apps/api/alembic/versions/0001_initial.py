"""initial

Revision ID: 0001
Revises:
Create Date: 2026-11-29

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    op.create_table(
        'workers',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('phone', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('role', sa.Enum('ASHA', 'ANGANWADI', 'ANM', 'SUPERVISOR', name='workerrole'), nullable=False),
        sa.Column('language', sa.String(length=10), server_default='te', nullable=True),
        sa.Column('phc_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('village', sa.String(length=255), nullable=True),
        sa.Column('district', sa.String(length=255), nullable=True),
        sa.Column('state', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('phone'),
    )
    op.create_index('ix_workers_phone', 'workers', ['phone'], unique=True)

    op.create_table(
        'households',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('worker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ward', sa.String(length=100), nullable=True),
        sa.Column('head_of_household', sa.String(length=255), nullable=True),
        sa.Column('address_note', sa.Text(), nullable=True),
        sa.Column('lat', sa.Double(), nullable=True),
        sa.Column('lng', sa.Double(), nullable=True),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_households_worker_id', 'households', ['worker_id'], unique=False)

    op.create_table(
        'beneficiaries',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('household_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.Enum('PREGNANT_WOMAN', 'LACTATING_MOTHER', 'INFANT', 'CHILD', name='beneficiarytype'), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('dob', sa.Date(), nullable=True),
        sa.Column('lmp_date', sa.Date(), nullable=True),
        sa.Column('edd', sa.Date(), nullable=True),
        sa.Column('mother_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_high_risk', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('consent_given_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['household_id'], ['households.id'], ),
        sa.ForeignKeyConstraint(['mother_id'], ['beneficiaries.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_beneficiaries_household_id', 'beneficiaries', ['household_id'], unique=False)
    op.create_index('ix_beneficiaries_type', 'beneficiaries', ['type'], unique=False)

    op.create_table(
        'voice_notes',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('worker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('audio_url', sa.Text(), nullable=True),
        sa.Column('duration_sec', sa.Integer(), nullable=True),
        sa.Column('language_detected', sa.String(length=10), nullable=True),
        sa.Column('transcript', sa.Text(), nullable=True),
        sa.Column('status', sa.Enum('UPLOADED', 'TRANSCRIBED', 'EXTRACTED', 'CONFIRMED', 'FAILED', name='voicenotestatus'), server_default='UPLOADED', nullable=False),
        sa.Column('extraction_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('confidence', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_voice_notes_worker_status', 'voice_notes', ['worker_id', 'status'], unique=False)

    op.create_table(
        'visits',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('beneficiary_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('worker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('voice_note_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('visit_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('gestation_weeks', sa.Integer(), nullable=True),
        sa.Column('bp_systolic', sa.Integer(), nullable=True),
        sa.Column('bp_diastolic', sa.Integer(), nullable=True),
        sa.Column('hemoglobin', sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column('weight_kg', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('temperature_c', sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column('symptoms', postgresql.ARRAY(sa.Text()), server_default='{}', nullable=True),
        sa.Column('ifa_tablets_given', sa.Integer(), nullable=True),
        sa.Column('counselling', postgresql.ARRAY(sa.Text()), server_default='{}', nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('next_visit_date', sa.Date(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['beneficiary_id'], ['beneficiaries.id'], ),
        sa.ForeignKeyConstraint(['voice_note_id'], ['voice_notes.id'], ),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_visits_beneficiary_date', 'visits', ['beneficiary_id', 'visit_date'], unique=False)
    op.create_index('ix_visits_worker_date', 'visits', ['worker_id', 'visit_date'], unique=False)

    op.create_table(
        'vaccinations',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('beneficiary_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('vaccine', sa.String(length=100), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('given_date', sa.Date(), nullable=True),
        sa.Column('status', sa.Enum('DUE', 'GIVEN', 'MISSED', name='vaccinationstatus'), server_default='DUE', nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['beneficiary_id'], ['beneficiaries.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_vaccinations_status_due_date', 'vaccinations', ['status', 'due_date'], unique=False)
    op.create_index('ix_vaccinations_beneficiary_vaccine', 'vaccinations', ['beneficiary_id', 'vaccine'], unique=False)

    op.create_table(
        'alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('beneficiary_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('visit_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('severity', sa.Enum('INFO', 'WARNING', 'URGENT', name='alertseverity'), nullable=False),
        sa.Column('rule_id', sa.String(length=100), nullable=False),
        sa.Column('rule_version', sa.String(length=50), nullable=False),
        sa.Column('message_key', sa.String(length=200), nullable=False),
        sa.Column('referral_advised', sa.Boolean(), server_default='false', nullable=True),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['beneficiary_id'], ['beneficiaries.id'], ),
        sa.ForeignKeyConstraint(['visit_id'], ['visits.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_alerts_beneficiary_created', 'alerts', ['beneficiary_id', 'created_at'], unique=False)
    op.create_index('ix_alerts_severity_acknowledged', 'alerts', ['severity', 'acknowledged_at'], unique=False)

    op.create_table(
        'device_tokens',
        sa.Column('worker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('token', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('token'),
    )

    op.create_table(
        'shift_summaries',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('worker_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('summary_date', sa.Date(), nullable=False),
        sa.Column('totals', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=True),
        sa.Column('pdf_url', sa.Text(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_shift_summaries_worker_date', 'shift_summaries', ['worker_id', 'summary_date'], unique=True)

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('entity', sa.String(length=100), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['actor_id'], ['workers.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_audit_logs_actor_created', 'audit_logs', ['actor_id', 'created_at'], unique=False)
    op.create_index('ix_audit_logs_entity_entity_id', 'audit_logs', ['entity', 'entity_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_audit_logs_entity_entity_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_actor_created', table_name='audit_logs')
    op.drop_table('audit_logs')
    op.drop_index('ix_shift_summaries_worker_date', table_name='shift_summaries')
    op.drop_table('shift_summaries')
    op.drop_table('device_tokens')
    op.drop_index('ix_alerts_severity_acknowledged', table_name='alerts')
    op.drop_index('ix_alerts_beneficiary_created', table_name='alerts')
    op.drop_table('alerts')
    op.drop_index('ix_vaccinations_beneficiary_vaccine', table_name='vaccinations')
    op.drop_index('ix_vaccinations_status_due_date', table_name='vaccinations')
    op.drop_table('vaccinations')
    op.drop_index('ix_visits_worker_date', table_name='visits')
    op.drop_index('ix_visits_beneficiary_date', table_name='visits')
    op.drop_table('visits')
    op.drop_index('ix_voice_notes_worker_status', table_name='voice_notes')
    op.drop_table('voice_notes')
    op.drop_index('ix_beneficiaries_type', table_name='beneficiaries')
    op.drop_index('ix_beneficiaries_household_id', table_name='beneficiaries')
    op.drop_table('beneficiaries')
    op.drop_index('ix_households_worker_id', table_name='households')
    op.drop_table('households')
    op.drop_index('ix_workers_phone', table_name='workers')
    op.drop_table('workers')
    op.execute('DROP TYPE IF EXISTS workerrole')
    op.execute('DROP TYPE IF EXISTS beneficiarytype')
    op.execute('DROP TYPE IF EXISTS voicenotestatus')
    op.execute('DROP TYPE IF EXISTS vaccinationstatus')
    op.execute('DROP TYPE IF EXISTS alertseverity')