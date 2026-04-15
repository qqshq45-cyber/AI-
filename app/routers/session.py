from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user
from app.schemas import SessionCreateRequest, SessionCreateResponse, SessionListResponse, SessionDetailResponse, SessionItem, ResponseBase
from app.services import session_service
from app.models import Asset

router = APIRouter(prefix="/api/session", tags=["session"])


@router.post("/create", response_model=SessionCreateResponse)
def create_session(
    req: SessionCreateRequest,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = session_service.create_session(db, user_id, req.title)
    return SessionCreateResponse(data={"session_id": session.id})


@router.get("/lists", response_model=SessionListResponse)
def list_sessions(
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = session_service.get_sessions_by_user(db, user_id)
    items = [
        SessionItem(
            session_id=s.id,
            title=s.title,
            updated_at=s.updated_at,
            status=s.status,
        )
        for s in sessions
    ]
    return SessionListResponse(data=items)


@router.delete("/{session_id}", response_model=ResponseBase)
def delete_session(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = session_service.get_session_by_id(db, session_id)
    if not session or session.user_id != user_id:
        return ResponseBase(code=404, msg="会话不存在")
    session_service.delete_session(db, session_id)
    return ResponseBase()


@router.get("/detail/{session_id}", response_model=SessionDetailResponse)
def get_session_detail(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = session_service.get_session_by_id(db, session_id)
    if not session or session.user_id != user_id:
        return SessionDetailResponse(code=404, msg="会话不存在")

    human_image_url = None
    cloth_image_url = None
    if session.human_asset_id:
        asset = db.query(Asset).filter(Asset.id == session.human_asset_id).first()
        if asset:
            human_image_url = asset.url
    if session.cloth_asset_id:
        asset = db.query(Asset).filter(Asset.id == session.cloth_asset_id).first()
        if asset:
            cloth_image_url = asset.url

    return SessionDetailResponse(data={
        "session_id": session.id,
        "title": session.title,
        "human_asset_id": session.human_asset_id,
        "human_image_url": human_image_url,
        "cloth_asset_id": session.cloth_asset_id,
        "cloth_image_url": cloth_image_url,
    })
