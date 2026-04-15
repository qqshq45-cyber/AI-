import os
import uuid
from sqlalchemy.orm import Session
from app.models import Asset
from app.config import get_settings

settings = get_settings()


def upload_asset(db: Session, user_id: int, asset_type: str, file_bytes: bytes, filename: str) -> Asset:
    """Save file to local uploads dir and create asset record."""
    # Ensure upload dir exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Generate unique filename
    ext = os.path.splitext(filename)[1] or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    # Save file
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    # Build public URL
    public_url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}/uploads/{unique_name}"

    # Create DB record
    asset = Asset(user_id=user_id, type=asset_type, url=public_url, file_path=file_path)
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def get_asset_by_id(db: Session, asset_id: int) -> Asset | None:
    return db.query(Asset).filter(Asset.id == asset_id).first()
