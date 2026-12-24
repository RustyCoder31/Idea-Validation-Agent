from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import ActiveMembership, CurrentUser, DBSession, require_roles
from app.models.workspace_member import WorkspaceRole
from app.schemas.common import PaginationParams
from app.schemas.interaction import (
    EmailThreadResponse,
    InteractionDetailResponse,
    InteractionListResponse,
    InteractionResponse,
    RecordingResponse,
    VoiceCallResponse,
)
from app.schemas.transcript import (
    AnnotationCreate,
    AnnotationResponse,
    CustomerSignalListResponse,
    CustomerSignalResponse,
    TranscriptDetailResponse,
)
from app.services.interaction_service import InteractionService

router = APIRouter(prefix="/interactions", tags=["Interactions"])

WRITER_GUARD = [
    Depends(
        require_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.MEMBER,
        )
    ),
]

@router.get("", response_model=InteractionListResponse)
def list_interactions(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    validation_run_id: UUID | None = None,
    lead_id: UUID | None = None,
    pagination: PaginationParams = Depends(),
) -> InteractionListResponse:
    items, total = InteractionService(db).list_interactions(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        lead_id=lead_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return InteractionListResponse(
        items=[InteractionResponse.model_validate(i) for i in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/signals", response_model=CustomerSignalListResponse)
def list_customer_signals(
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
    validation_run_id: UUID | None = None,
    interaction_id: UUID | None = None,
    pagination: PaginationParams = Depends(),
) -> CustomerSignalListResponse:
    items, total = InteractionService(db).list_customer_signals(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        validation_run_id=validation_run_id,
        interaction_id=interaction_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return CustomerSignalListResponse(
        items=[CustomerSignalResponse.model_validate(s) for s in items],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )

@router.get("/{interaction_id}", response_model=InteractionDetailResponse)
def get_interaction(
    interaction_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> InteractionDetailResponse:
    interaction, thread, (call, recordings) = InteractionService(db).get_interaction_detail(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        interaction_id=interaction_id,
    )
    base = InteractionResponse.model_validate(interaction)
    thread_resp = EmailThreadResponse.model_validate(thread) if thread is not None else None
    call_resp: VoiceCallResponse | None = None
    if call is not None:
        call_resp = VoiceCallResponse(
            id=call.id,
            workspace_id=call.workspace_id,
            validation_run_id=call.validation_run_id,
            lead_id=call.lead_id,
            provider_call_id=call.provider_call_id,
            status=call.status,
            started_at=call.started_at,
            duration_seconds=call.duration_seconds,
            created_at=call.created_at,
            updated_at=call.updated_at,
            recordings=[RecordingResponse.model_validate(rec) for rec in recordings],
        )

    return InteractionDetailResponse(
        **base.model_dump(),
        email_thread=thread_resp,
        voice_call=call_resp,
    )

@router.get("/{interaction_id}/transcript", response_model=TranscriptDetailResponse)
def get_interaction_transcript(
    interaction_id: UUID,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> TranscriptDetailResponse:
    transcript = InteractionService(db).get_transcript(
        workspace_id=membership.workspace_id,
        user_id=current_user.id,
        interaction_id=interaction_id,
    )
    return TranscriptDetailResponse.model_validate(transcript)

@router.post(
    "/turns/{transcript_turn_id}/annotations",
    response_model=AnnotationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=WRITER_GUARD,
)
def add_turn_annotation(
    transcript_turn_id: UUID,
    payload: AnnotationCreate,
    db: DBSession,
    current_user: CurrentUser,
    membership: ActiveMembership,
) -> AnnotationResponse:
    annotation = InteractionService(db).add_annotation(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        transcript_turn_id=transcript_turn_id,
        label=payload.label,
        note=payload.note,
    )
    return AnnotationResponse.model_validate(annotation)
