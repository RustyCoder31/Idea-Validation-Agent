from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationRuleError
from app.models.annotation import Annotation, AnnotationAuthorType
from app.models.customer_signal import CustomerSignal, SignalStrength
from app.models.email_thread import EmailThread
from app.models.interaction import Interaction, InteractionType
from app.models.recording import Recording
from app.models.transcript import Transcript, TranscriptSource
from app.models.voice_call import VoiceCall
from app.models.workspace_member import WorkspaceRole
from app.repositories.interaction_repository import InteractionRepository
from app.services.workspace_service import WorkspaceService

WRITE_ROLES = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN, WorkspaceRole.MEMBER}


class InteractionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.interactions = InteractionRepository(db)
        self.workspace_service = WorkspaceService(db)

    def create_interaction(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
        interaction_type: InteractionType,
        email_thread_id: UUID | None = None,
        voice_call_id: UUID | None = None,
        occurred_at: datetime | None = None,
    ) -> Interaction:
        if interaction_type == InteractionType.EMAIL and (
            email_thread_id is None or voice_call_id is not None
        ):
            raise ValidationRuleError(
                "Email interactions require email_thread_id and must omit voice_call_id."
            )
        if interaction_type == InteractionType.VOICE and (
            voice_call_id is None or email_thread_id is not None
        ):
            raise ValidationRuleError(
                "Voice interactions require voice_call_id and must omit email_thread_id."
            )

        interaction = self.interactions.create_interaction(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            interaction_type=interaction_type,
            email_thread_id=email_thread_id,
            voice_call_id=voice_call_id,
            occurred_at=occurred_at,
        )
        self.db.commit()
        return interaction

    def get_interaction_detail(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        interaction_id: UUID,
    ) -> tuple[
        Interaction, EmailThread | None, tuple[VoiceCall | None, list[Recording]]
    ]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        interaction = self.interactions.get_interaction_by_id(
            workspace_id, interaction_id
        )
        if interaction is None:
            raise NotFoundError("Interaction not found.")

        thread: EmailThread | None = None
        call_bundle: tuple[VoiceCall | None, list[Recording]] = (None, [])

        if interaction.email_thread_id is not None:
            thread = self.interactions.get_email_thread_with_messages(
                workspace_id, interaction.email_thread_id
            )
        if interaction.voice_call_id is not None:
            call_bundle = self.interactions.get_voice_call_with_recordings(
                workspace_id, interaction.voice_call_id
            )

        return interaction, thread, call_bundle

    def list_interactions(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID | None = None,
        lead_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Interaction], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.interactions.list_interactions(
            workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            limit=limit,
            offset=offset,
        )

    def store_transcript(
        self,
        *,
        workspace_id: UUID,
        interaction_id: UUID,
        source: TranscriptSource,
        turns: list[dict[str, Any]],
        language: str | None = None,
    ) -> Transcript:
        if (
            self.interactions.get_interaction_by_id(workspace_id, interaction_id)
            is None
        ):
            raise NotFoundError("Interaction not found.")

        transcript = self.interactions.create_transcript(
            workspace_id=workspace_id,
            interaction_id=interaction_id,
            source=source,
            language=language,
        )
        for idx, turn_data in enumerate(turns):
            self.interactions.add_transcript_turn(
                workspace_id=workspace_id,
                transcript_id=transcript.id,
                turn_index=turn_data.get("turn_index", idx),
                speaker=turn_data["speaker"],
                text=turn_data["text"],
                start_offset_ms=turn_data.get("start_offset_ms"),
                end_offset_ms=turn_data.get("end_offset_ms"),
            )

        self.db.commit()
        return (
            self.interactions.get_transcript_for_interaction(
                workspace_id, interaction_id
            )
            or transcript
        )

    def get_transcript(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        interaction_id: UUID,
    ) -> Transcript:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        transcript = self.interactions.get_transcript_for_interaction(
            workspace_id, interaction_id
        )
        if transcript is None:
            raise NotFoundError("Transcript not found for this interaction.")
        return transcript

    def add_annotation(
        self,
        *,
        workspace_id: UUID,
        transcript_turn_id: UUID,
        label: str,
        note: str | None = None,
        actor_user_id: UUID | None = None,
        author_type: AnnotationAuthorType = AnnotationAuthorType.HUMAN,
    ) -> Annotation:
        if author_type == AnnotationAuthorType.HUMAN:
            if actor_user_id is None:
                raise ValidationRuleError("Human annotations require actor_user_id.")
            self.workspace_service.validate_membership(
                workspace_id=workspace_id,
                user_id=actor_user_id,
                allowed_roles=WRITE_ROLES,
            )

        annotation = self.interactions.create_annotation(
            workspace_id=workspace_id,
            transcript_turn_id=transcript_turn_id,
            author_type=author_type,
            label=label,
            note=note,
        )
        self.db.commit()
        return annotation

    def record_customer_signal(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        lead_id: UUID,
        interaction_id: UUID,
        signal_type: str,
        strength: SignalStrength = SignalStrength.MODERATE,
        quote_text: str | None = None,
        transcript_turn_id: UUID | None = None,
        email_message_id: UUID | None = None,
    ) -> CustomerSignal:
        if transcript_turn_id is None and email_message_id is None:
            raise ValidationRuleError(
                "CustomerSignal must reference either transcript_turn_id or email_message_id."
            )

        signal = self.interactions.create_customer_signal(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            interaction_id=interaction_id,
            signal_type=signal_type,
            strength=strength,
            quote_text=quote_text,
            transcript_turn_id=transcript_turn_id,
            email_message_id=email_message_id,
        )
        self.db.commit()
        return signal

    def list_customer_signals(
        self,
        *,
        workspace_id: UUID,
        user_id: UUID,
        validation_run_id: UUID | None = None,
        interaction_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[CustomerSignal], int]:
        self.workspace_service.validate_membership(
            workspace_id=workspace_id,
            user_id=user_id,
        )
        return self.interactions.list_customer_signals(
            workspace_id,
            validation_run_id=validation_run_id,
            interaction_id=interaction_id,
            limit=limit,
            offset=offset,
        )
