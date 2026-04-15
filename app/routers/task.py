from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user
from app.schemas import TaskStatusResponse

router = APIRouter(prefix="/api/task", tags=["task"])


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(
    task_id: str,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Query Kling AI Kolors Virtual Try-On task status."""
    try:
        from app.services.kling_service import query_tryon_task, extract_tryon_result, KlingAPIError

        result = await query_tryon_task(task_id)
    except KlingAPIError as e:
        return TaskStatusResponse(code=e.code, msg=e.message)
    except Exception as e:
        return TaskStatusResponse(code=500, msg=f"查询失败: {str(e)}")

    data = result.get("data", {})
    task_status = data.get("task_status", "unknown")

    # Map Kling status to our standard format
    # Kling: submitted, processing, succeed, failed
    # Ours: 1=等待, 2=执行中, 5=成功, 6=失败
    status_map = {
        "submitted": 1,
        "processing": 2,
        "succeed": 5,
        "failed": 6,
    }
    gen_status = status_map.get(task_status, 0)
    status_text_map = {1: "等待执行", 2: "执行中", 5: "成功", 6: "失败"}

    result_url = None
    percent = 0.5 if task_status == "processing" else (1.0 if task_status == "succeed" else 0.0)

    if task_status == "succeed":
        result_url = extract_tryon_result(result)
        percent = 1.0

    fail_reason = None
    if task_status == "failed":
        fail_reason = data.get("task_status_msg", "") or data.get("message", "Kling AI 处理失败，未知原因")

    images = []
    if result_url:
        images = [{"imageUrl": result_url}]

    return TaskStatusResponse(data={
        "status": gen_status,
        "status_text": status_text_map.get(gen_status, task_status),
        "result_url": result_url,
        "percent": percent,
        "images": images,
        "fail_reason": fail_reason,
    })
