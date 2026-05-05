"""initial schema (multi-tenant: organizations + per-org resources)

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-04
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    ts_cols = [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]
    org_fk = lambda nullable=False: sa.Column(
        "organization_id", sa.Integer,
        sa.ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=nullable,
    )

    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(64), nullable=False, unique=True),
        sa.Column("locale", sa.String(8), nullable=False, server_default="uz"),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("suspended_at", sa.DateTime(timezone=True)),
        sa.Column("suspended_reason", sa.String(512)),
        sa.Column("is_email_verified", sa.Boolean, nullable=False, server_default=sa.text("false")),
        *ts_cols,
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)
    op.create_index("ix_organizations_status", "organizations", ["status"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id", ondelete="CASCADE")),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255)),
        sa.Column("role", sa.String(32), nullable=False, server_default="operator"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("is_email_verified", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("locale", sa.String(8), nullable=False, server_default="uz"),
        sa.Column("email_verify_token", sa.String(128)),
        sa.Column("email_verify_expires", sa.DateTime(timezone=True)),
        sa.Column("password_reset_token", sa.String(128)),
        sa.Column("password_reset_expires", sa.DateTime(timezone=True)),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        *ts_cols,
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_index("ix_users_email_verify_token", "users", ["email_verify_token"])
    op.create_index("ix_users_password_reset_token", "users", ["password_reset_token"])

    op.create_table(
        "sip_trunks",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("host", sa.String(255), nullable=False),
        sa.Column("port", sa.Integer, nullable=False, server_default="5060"),
        sa.Column("username", sa.String(255), nullable=False),
        sa.Column("password_enc", sa.Text, nullable=False),
        sa.Column("transport", sa.String(8), nullable=False, server_default="udp"),
        sa.Column("codec", sa.String(32), nullable=False, server_default="PCMA,PCMU"),
        sa.Column("register_interval", sa.Integer, nullable=False, server_default="300"),
        sa.Column("caller_id", sa.String(64)),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("last_test_at", sa.DateTime(timezone=True)),
        sa.Column("last_test_status", sa.String(16), nullable=False, server_default="unknown"),
        sa.Column("last_test_error", sa.Text),
        *ts_cols,
    )
    op.create_index("ix_sip_trunks_organization_id", "sip_trunks", ["organization_id"])

    op.create_table(
        "knowledge_bases",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("embedding_model", sa.String(128), nullable=False, server_default="gemini-embedding-001"),
        *ts_cols,
    )
    op.create_index("ix_knowledge_bases_organization_id", "knowledge_bases", ["organization_id"])

    op.create_table(
        "flows",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("nodes", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("edges", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("variables", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        *ts_cols,
    )
    op.create_index("ix_flows_organization_id", "flows", ["organization_id"])

    op.create_table(
        "agents",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("system_prompt", sa.Text, nullable=False, server_default=""),
        sa.Column("stt_config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("llm_config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("tts_config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("greeting_text", sa.Text),
        sa.Column("goodbye_keywords", sa.JSON, nullable=False, server_default='["xayr","yaxshi qoling"]'),
        sa.Column("flow_id", sa.Integer, sa.ForeignKey("flows.id", ondelete="SET NULL")),
        sa.Column("knowledge_base_id", sa.Integer, sa.ForeignKey("knowledge_bases.id", ondelete="SET NULL")),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("max_call_duration_sec", sa.Integer, nullable=False, server_default="600"),
        *ts_cols,
    )
    op.create_index("ix_agents_organization_id", "agents", ["organization_id"])

    op.create_table(
        "contacts",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("full_name", sa.String(255)),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("email", sa.String(255)),
        sa.Column("notes", sa.Text),
        sa.Column("custom_data", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("tags", sa.JSON, nullable=False, server_default="[]"),
        *ts_cols,
    )
    op.create_index("ix_contacts_phone", "contacts", ["phone"])
    op.create_index("ix_contacts_organization_id", "contacts", ["organization_id"])

    op.create_table(
        "contact_lists",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        *ts_cols,
    )
    op.create_index("ix_contact_lists_organization_id", "contact_lists", ["organization_id"])

    op.create_table(
        "contact_list_items",
        sa.Column("contact_list_id", sa.Integer, sa.ForeignKey("contact_lists.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("contact_id", sa.Integer, sa.ForeignKey("contacts.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "campaigns",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("agent_id", sa.Integer, sa.ForeignKey("agents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("contact_list_id", sa.Integer, sa.ForeignKey("contact_lists.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("parallel_limit", sa.Integer, nullable=False, server_default="3"),
        sa.Column("retry_max", sa.Integer, nullable=False, server_default="2"),
        sa.Column("retry_delay_min", sa.Integer, nullable=False, server_default="30"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("schedule_window", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("completed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("failed", sa.Integer, nullable=False, server_default="0"),
        *ts_cols,
    )
    op.create_index("ix_campaigns_organization_id", "campaigns", ["organization_id"])

    op.create_table(
        "calls",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("external_id", sa.String(64), nullable=False, unique=True),
        sa.Column("agent_id", sa.Integer, sa.ForeignKey("agents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("contact_id", sa.Integer, sa.ForeignKey("contacts.id", ondelete="SET NULL")),
        sa.Column("campaign_id", sa.Integer, sa.ForeignKey("campaigns.id", ondelete="SET NULL")),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("answered_at", sa.DateTime(timezone=True)),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("duration_sec", sa.Float),
        sa.Column("cost_usd", sa.Float, nullable=False, server_default="0"),
        sa.Column("transcript", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("variables", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("context", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("error", sa.Text),
        sa.Column("audio_url", sa.String(512)),
        *ts_cols,
    )
    op.create_index("ix_calls_external_id", "calls", ["external_id"], unique=True)
    op.create_index("ix_calls_phone", "calls", ["phone"])
    op.create_index("ix_calls_status", "calls", ["status"])
    op.create_index("ix_calls_campaign_id", "calls", ["campaign_id"])
    op.create_index("ix_calls_organization_id", "calls", ["organization_id"])

    op.create_table(
        "call_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("call_id", sa.Integer, sa.ForeignKey("calls.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("duration_ms", sa.Integer),
    )
    op.create_index("ix_call_events_call_id", "call_events", ["call_id"])

    op.create_table(
        "webhooks",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("secret", sa.String(128)),
        sa.Column("events", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("headers", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        *ts_cols,
    )
    op.create_index("ix_webhooks_organization_id", "webhooks", ["organization_id"])

    op.create_table(
        "webhook_deliveries",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("webhook_id", sa.Integer, sa.ForeignKey("webhooks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("status_code", sa.Integer),
        sa.Column("response_body", sa.String(4096)),
        sa.Column("attempt", sa.Integer, nullable=False, server_default="1"),
        sa.Column("success", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_webhook_deliveries_webhook_id", "webhook_deliveries", ["webhook_id"])
    op.create_index("ix_webhook_deliveries_event", "webhook_deliveries", ["event"])

    op.create_table(
        "providers",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("vendor", sa.String(64), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("is_default", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        *ts_cols,
    )
    op.create_index("ix_providers_organization_id", "providers", ["organization_id"])

    op.create_table(
        "api_keys",
        sa.Column("id", sa.Integer, primary_key=True),
        org_fk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("key_hash", sa.String(255), nullable=False, unique=True),
        sa.Column("key_prefix", sa.String(16), nullable=False),
        sa.Column("scopes", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("metadata", sa.JSON, nullable=False, server_default="{}"),
        *ts_cols,
    )
    op.create_index("ix_api_keys_organization_id", "api_keys", ["organization_id"])

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kb_id", sa.Integer, sa.ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("source", sa.String(2048)),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("chunks", sa.JSON, nullable=False, server_default="[]"),
        *ts_cols,
    )
    op.create_index("ix_knowledge_documents_kb_id", "knowledge_documents", ["kb_id"])

    op.create_table(
        "error_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id", ondelete="SET NULL")),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("level", sa.String(16), nullable=False, server_default="error"),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("stack_trace", sa.Text),
        sa.Column("request_id", sa.String(64)),
        sa.Column("request_path", sa.String(1024)),
        sa.Column("request_method", sa.String(8)),
        sa.Column("extra", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_error_logs_organization_id", "error_logs", ["organization_id"])
    op.create_index("ix_error_logs_level", "error_logs", ["level"])
    op.create_index("ix_error_logs_source", "error_logs", ["source"])
    op.create_index("ix_error_logs_request_id", "error_logs", ["request_id"])
    op.create_index("ix_error_logs_created_at", "error_logs", ["created_at"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("organization_id", sa.Integer, sa.ForeignKey("organizations.id", ondelete="SET NULL")),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.Integer),
        sa.Column("ip_address", sa.String(64)),
        sa.Column("user_agent", sa.String(512)),
        sa.Column("meta", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_resource_type", "audit_logs", ["resource_type"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "leads",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(64)),
        sa.Column("company", sa.String(255)),
        sa.Column("size", sa.String(32)),
        sa.Column("message", sa.Text),
        sa.Column("source", sa.String(64)),
        sa.Column("ip_address", sa.String(64)),
        sa.Column("status", sa.String(32), nullable=False, server_default="new"),
        *ts_cols,
    )
    op.create_index("ix_leads_email", "leads", ["email"])
    op.create_index("ix_leads_status", "leads", ["status"])


def downgrade() -> None:
    for t in [
        "leads",
        "audit_logs", "error_logs",
        "knowledge_documents", "api_keys", "providers",
        "webhook_deliveries", "webhooks",
        "call_events", "calls", "campaigns",
        "contact_list_items", "contact_lists", "contacts",
        "agents", "flows", "knowledge_bases",
        "sip_trunks", "users", "organizations",
    ]:
        op.drop_table(t)
