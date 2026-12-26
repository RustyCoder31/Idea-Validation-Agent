from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.annotation import Annotation, AnnotationAuthorType
from app.models.customer_signal import CustomerSignal, SignalStrength
from app.models.dispatch_batch import (
    DispatchBatch,
    DispatchBatchStatus,
    DispatchChannel,
)
from app.models.dispatch_record import DispatchRecord
from app.models.email_thread import EmailThread
from app.models.interaction import Interaction, InteractionType
from app.models.outbox_event import OutboxEvent
from app.models.outreach_playbook import OutreachPlaybook
from app.models.recording import Recording
from app.models.transcript import Transcript, TranscriptSource
from app.models.transcript_turn import TranscriptTurn
from app.models.voice_call import VoiceCall


class InteractionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Outreach Playbook & Dispatch Queries ---

    def get_playbook_by_id(
        self, workspace_id: UUID, playbook_id: UUID
    ) -> OutreachPlaybook | None:
        return self.db.scalar(
            select(OutreachPlaybook).where(
                OutreachPlaybook.workspace_id == workspace_id,
                OutreachPlaybook.id == playbook_id,
            )
        )

    def get_latest_playbook_for_run(
        self, workspace_id: UUID, validation_run_id: UUID
    ) -> OutreachPlaybook | None:
        stmt = (
            select(OutreachPlaybook)
            .where(
                OutreachPlaybook.workspace_id == workspace_id,
                OutreachPlaybook.validation_run_id == validation_run_id,
            )
            .order_by(OutreachPlaybook.version.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def create_dispatch_batch(
        self,
        *,
        workspace_id: UUID,
        validation_run_id: UUID,
        outreach_playbook_id: UUID,
        approval_id: UUID,
        channel: DispatchChannel,
        status: DispatchBatchStatus = DispatchBatchStatus.QUEUED,
    ) -> DispatchBatch:
        batch = DispatchBatch(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            outreach_playbook_id=outreach_playbook_id,
            approval_id=approval_id,
            channel=channel,
            status=status,
        )
        self.db.add(batch)
        self.db.flush()
        return batch

    def get_dispatch_record_by_idempotency(
        self, workspace_id: UUID, idempotency_key: str
    ) -> DispatchRecord | None:
        return self.db.scalar(
            select(DispatchRecord).where(
                DispatchRecord.workspace_id == workspace_id,
                DispatchRecord.idempotency_key == idempotency_key,
            )
        )

    def create_dispatch_record(
        self,
        *,
        workspace_id: UUID,
        dispatch_batch_id: UUID,
        lead_id: UUID,
        channel: DispatchChannel,
        idempotency_key: str,
        provider: str | None = None,
    ) -> DispatchRecord:
        record = DispatchRecord(
            workspace_id=workspace_id,
            dispatch_batch_id=dispatch_batch_id,
            lead_id=lead_id,
            channel=channel,
            idempotency_key=idempotency_key,
            provider=provider,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def add_outbox_event(
        self,
        *,
        workspace_id: UUID,
        aggregate_type: str,
        aggregate_id: UUID,
        event_type: str,
        payload: dict[str, Any],
    ) -> OutboxEvent:
        event = OutboxEvent(
            workspace_id=workspace_id,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            event_type=event_type,
            payload=payload,
        )
        self.db.add(event)
        self.db.flush()
        return event

    def get_dispatch_batch_by_id(
        self, workspace_id: UUID, batch_id: UUID
    ) -> DispatchBatch | None:
        stmt = (
            select(DispatchBatch)
            .options(selectinload(DispatchBatch.records))
            .where(
                DispatchBatch.workspace_id == workspace_id,
                DispatchBatch.id == batch_id,
            )
        )
        return self.db.scalar(stmt)

    def list_dispatch_batches(
        self,
        workspace_id: UUID,
        *,
        validation_run_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[DispatchBatch], int]:
        base = select(DispatchBatch).where(DispatchBatch.workspace_id == workspace_id)
        if validation_run_id is not None:
            base = base.where(DispatchBatch.validation_run_id == validation_run_id)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(DispatchBatch.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total

    # --- Interactions, Transcripts & Customer Signals ---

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
        interaction = Interaction(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            interaction_type=interaction_type,
            email_thread_id=email_thread_id,
            voice_call_id=voice_call_id,
            **({"occurred_at": occurred_at} if occurred_at is not None else {}),
        )
        self.db.add(interaction)
        self.db.flush()
        return interaction

    def get_interaction_by_id(
        self, workspace_id: UUID, interaction_id: UUID
    ) -> Interaction | None:
        return self.db.scalar(
            select(Interaction).where(
                Interaction.workspace_id == workspace_id,
                Interaction.id == interaction_id,
            )
        )

    def get_email_thread_with_messages(
        self, workspace_id: UUID, thread_id: UUID
    ) -> EmailThread | None:
        stmt = (
            select(EmailThread)
            .options(selectinload(EmailThread.messages))
            .where(
                EmailThread.workspace_id == workspace_id,
                EmailThread.id == thread_id,
            )
        )
        return self.db.scalar(stmt)

    def get_voice_call_with_recordings(
        self, workspace_id: UUID, call_id: UUID
    ) -> tuple[VoiceCall | None, list[Recording]]:
        call = self.db.scalar(
            select(VoiceCall).where(
                VoiceCall.workspace_id == workspace_id,
                VoiceCall.id == call_id,
            )
        )
        if call is None:
            return None, []
        recordings = list(
            self.db.scalars(
                select(Recording).where(
                    Recording.workspace_id == workspace_id,
                    Recording.voice_call_id == call_id,
                )
            )
        )
        return call, recordings

    def list_interactions(
        self,
        workspace_id: UUID,
        *,
        validation_run_id: UUID | None = None,
        lead_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Interaction], int]:
        base = select(Interaction).where(Interaction.workspace_id == workspace_id)
        if validation_run_id is not None:
            base = base.where(Interaction.validation_run_id == validation_run_id)
        if lead_id is not None:
            base = base.where(Interaction.lead_id == lead_id)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(Interaction.occurred_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total

    def create_transcript(
        self,
        *,
        workspace_id: UUID,
        interaction_id: UUID,
        source: TranscriptSource,
        language: str | None = None,
    ) -> Transcript:
        transcript = Transcript(
            workspace_id=workspace_id,
            interaction_id=interaction_id,
            source=source,
            language=language,
        )
        self.db.add(transcript)
        self.db.flush()
        return transcript

    def add_transcript_turn(
        self,
        *,
        workspace_id: UUID,
        transcript_id: UUID,
        turn_index: int,
        speaker: str,
        text: str,
        start_offset_ms: int | None = None,
        end_offset_ms: int | None = None,
    ) -> TranscriptTurn:
        turn = TranscriptTurn(
            workspace_id=workspace_id,
            transcript_id=transcript_id,
            turn_index=turn_index,
            speaker=speaker,
            text=text,
            start_offset_ms=start_offset_ms,
            end_offset_ms=end_offset_ms,
        )
        self.db.add(turn)
        self.db.flush()
        return turn

    def get_transcript_for_interaction(
        self, workspace_id: UUID, interaction_id: UUID
    ) -> Transcript | None:
        stmt = (
            select(Transcript)
            .options(selectinload(Transcript.turns))
            .where(
                Transcript.workspace_id == workspace_id,
                Transcript.interaction_id == interaction_id,
            )
        )
        return self.db.scalar(stmt)

    def create_annotation(
        self,
        *,
        workspace_id: UUID,
        transcript_turn_id: UUID,
        author_type: AnnotationAuthorType,
        label: str,
        note: str | None = None,
    ) -> Annotation:
        annotation = Annotation(
            workspace_id=workspace_id,
            transcript_turn_id=transcript_turn_id,
            author_type=author_type,
            label=label,
            note=note,
        )
        self.db.add(annotation)
        self.db.flush()
        return annotation

    def create_customer_signal(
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
        signal = CustomerSignal(
            workspace_id=workspace_id,
            validation_run_id=validation_run_id,
            lead_id=lead_id,
            interaction_id=interaction_id,
            transcript_turn_id=transcript_turn_id,
            email_message_id=email_message_id,
            signal_type=signal_type,
            strength=strength,
            quote_text=quote_text,
        )
        self.db.add(signal)
        self.db.flush()
        return signal

    def list_customer_signals(
        self,
        workspace_id: UUID,
        *,
        validation_run_id: UUID | None = None,
        interaction_id: UUID | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[CustomerSignal], int]:
        base = select(CustomerSignal).where(CustomerSignal.workspace_id == workspace_id)
        if validation_run_id is not None:
            base = base.where(CustomerSignal.validation_run_id == validation_run_id)
        if interaction_id is not None:
            base = base.where(CustomerSignal.interaction_id == interaction_id)

        total = self.db.scalar(select(func.count()).select_from(base.subquery())) or 0
        items = list(
            self.db.scalars(
                base.order_by(CustomerSignal.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        return items, total
