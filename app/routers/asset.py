from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user
from app.schemas import AssetUploadResponse
from app.services import asset_service
from app.config import get_settings

router = APIRouter(prefix="/api/asset", tags=["asset"])
settings = get_settings()


@router.post("/upload", response_model=AssetUploadResponse)
async def upload_image(
    type: str = Form(..., description="'human' or 'cloth'"),
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if type not in ("human", "cloth"):
        return AssetUploadResponse(code=400, msg="type must be 'human' or 'cloth'")

    # Check file size
    file_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        return AssetUploadResponse(code=400, msg=f"文件大小超过 {settings.MAX_UPLOAD_SIZE_MB}MB 限制")

    # Check file extension
    if not file.filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        return AssetUploadResponse(code=400, msg="仅支持 JPG/PNG/WEBP 格式")

    asset = asset_service.upload_asset(db, user_id, type, file_bytes, file.filename)
    return AssetUploadResponse(data={"asset_id": asset.id, "url": asset.url})
