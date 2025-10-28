"""Initial core tables for Numerologist voice platform."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# Revision identifiers, used by Alembic.
revision: str = "0001_core_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


provider_enum = sa.Enum("google", name="provider_enum")
session_status_enum = sa.Enum("ACTIVE", "COMPLETED", "CANCELLED", "TIMEOUT", name="session_status_enum")
emotion_enum = sa.Enum("NEUTRAL", "CALM", "ANXIOUS", "EXCITED", "SAD", "CUSTOM", name="emotion_enum")
language_enum = sa.Enum("VI", "EN", name="language_enum")
speech_speed_enum = sa.Enum("SLOW", "NORMAL", "FAST", name="speech_speed_enum")
speaker_enum = sa.Enum("USER", "ASSISTANT", "SYSTEM", name="speaker_enum")


def upgrade() -> None:
    provider_enum.create(op.get_bind(), checkfirst=True)
    session_status_enum.create(op.get_bind(), checkfirst=True)
    emotion_enum.create(op.get_bind(), checkfirst=True)
    language_enum.create(op.get_bind(), checkfirst=True)
    speech_speed_enum.create(op.get_bind(), checkfirst=True)
    speaker_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "user_profile",
        sa.Column("user_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("provider", provider_enum, nullable=False),
        sa.Column("provider_sub", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("birthdate", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), server_onupdate=sa.func.now()),
        sa.UniqueConstraint("provider", "provider_sub", name="uq_user_provider_sub"),
    )

    op.create_table(
        "voice_persona",
        sa.Column("persona_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("elevenlabs_voice_id", sa.String(length=128), nullable=False),
        sa.Column("speech_rate", sa.Float(), nullable=False, server_default="190"),
        sa.Column("pitch", sa.Float(), nullable=False, server_default="1"),
        sa.Column("vocal_style", sa.String(length=64), nullable=False),
        sa.Column("language", language_enum, nullable=False, server_default="VI"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), server_onupdate=sa.func.now()),
    )

    op.create_table(
        "conversation_session",
        sa.Column("session_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("user_profile.user_id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", session_status_enum, nullable=False, server_default="ACTIVE"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active_persona_id", UUID(as_uuid=True), sa.ForeignKey("voice_persona.persona_id"), nullable=False),
        sa.Column("transport_room_url", sa.String(length=512), nullable=False),
        sa.Column("transport_token", sa.String(length=512), nullable=False),
        sa.Column("last_active_turn_id", UUID(as_uuid=True), nullable=True),
        sa.Column("emotion_signal", emotion_enum, nullable=False, server_default="NEUTRAL"),
        sa.Column("language", language_enum, nullable=False, server_default="VI"),
        sa.Column("created_by_version", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), server_onupdate=sa.func.now()),
    )

    op.create_table(
        "conversation_turn",
        sa.Column("turn_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("session_id", UUID(as_uuid=True), sa.ForeignKey("conversation_session.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("speaker", speaker_enum, nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False),
        sa.Column("audio_url", sa.String(length=512), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("barge_in_triggered", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("stt_confidence", sa.Float(), nullable=True),
        sa.Column("emotion", emotion_enum, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("session_id", "sequence", name="uq_turn_sequence"),
    )

    op.create_table(
        "session_summary",
        sa.Column("session_id", UUID(as_uuid=True), sa.ForeignKey("conversation_session.session_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("primary_numbers", JSONB, nullable=True),
        sa.Column("themes", ARRAY(sa.Text()), nullable=True),
        sa.Column("emotion_trend", JSONB, nullable=True),
        sa.Column("insight_markers", JSONB, nullable=True),
        sa.Column("retained_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "persona_preference",
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("user_profile.user_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("persona_id", UUID(as_uuid=True), sa.ForeignKey("voice_persona.persona_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("preferred", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("speech_speed_setting", speech_speed_enum, nullable=False, server_default="NORMAL"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "oauth_token",
        sa.Column("token_id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("user_profile.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", provider_enum, nullable=False),
        sa.Column("access_token", sa.Text(), nullable=False),
        sa.Column("refresh_token", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("oauth_token")
    op.drop_table("persona_preference")
    op.drop_table("session_summary")
    op.drop_table("conversation_turn")
    op.drop_table("conversation_session")
    op.drop_table("voice_persona")
    op.drop_table("user_profile")

    speaker_enum.drop(op.get_bind(), checkfirst=True)
    speech_speed_enum.drop(op.get_bind(), checkfirst=True)
    language_enum.drop(op.get_bind(), checkfirst=True)
    emotion_enum.drop(op.get_bind(), checkfirst=True)
    session_status_enum.drop(op.get_bind(), checkfirst=True)
    provider_enum.drop(op.get_bind(), checkfirst=True)
