from fastapi import APIRouter, Depends
from app.database import get_db, Base, engine
from app.deps import get_current_user
from app.schemas import ResponseBase

router = APIRouter(tags=["system"])


@router.post("/api/init-db", response_model=ResponseBase)
def init_database(user_id: int = Depends(get_current_user)):
    """Create all tables. Call once after setting up MySQL."""
    Base.metadata.create_all(bind=engine)
    return ResponseBase(msg="数据库表创建成功")
