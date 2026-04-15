"""Kling AI Kolors Virtual Try-On Service

API docs: https://klingai.com/document-api/apiReference/model/virtualTryOn
Domain: https://api-beijing.klingai.com (中国区域)
Note: Domain changed from api.klingai.com to api-beijing.klingai.com
Auth: JWT Bearer token (generated from access_key + secret_key)

Flow:
1. Generate JWT token
2. POST /v1/images/kolors-virtual-try-on - Submit try-on task
3. GET /v1/images/kolors-virtual-try-on/{task_id} - Query result
"""
import time
import jwt
import httpx
import logging
from typing import Optional
from app.config import get_settings

logger = logging.getLogger("kling_service")

settings = get_settings()
KLING_BASE_URL = "https://api-beijing.klingai.com"


def _generate_kling_token() -> str:
    """Generate JWT token for Kling AI API authentication.

    Token format:
    - Header: {"alg": "HS256", "typ": "JWT"}
    - Payload: {"iss": access_key, "exp": timestamp + 1800, "nbf": timestamp}
    - Signature: HMAC-SHA256 with secret_key
    """
    headers = {
        "alg": "HS256",
        "typ": "JWT",
    }
    now = int(time.time())
    payload = {
        "iss": settings.KLING_ACCESS_KEY,
        "exp": now + 1800,  # 30 min expiry
        "nbf": now - 5,     # valid from 5s ago
    }
    token = jwt.encode(payload, settings.KLING_SECRET_KEY, headers=headers)
    return token


class KlingAPIError(Exception):
    """Kling API error with code and message."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Kling API error {code}: {message}")


# Known error codes
_ERROR_MESSAGES = {
    1002: "认证失败，请检查API Key配置",
    1102: "账户余额不足，请前往 https://klingai.com 充值",
    1100: "请求参数错误",
    1000: "服务内部错误，请稍后重试",
}


def _parse_error(resp: httpx.Response) -> KlingAPIError:
    """Parse error from Kling API response."""
    try:
        body = resp.json()
        code = body.get("code", resp.status_code)
        message = body.get("message", resp.text[:200])
    except Exception:
        code = resp.status_code
        message = resp.text[:200]
    friendly = _ERROR_MESSAGES.get(code, message)
    return KlingAPIError(code, friendly)


async def submit_tryon_task(
    human_image: str,
    cloth_image: str,
    category: str = "upper_body",
    model_version: str = "1.5",
) -> dict:
    """Submit a virtual try-on task to Kling AI.

    Args:
        human_image: URL of the person image
        cloth_image: URL of the garment image
        category: "upper_body", "lower_body", or "dress"
        model_version: "1.0" or "1.5"

    Returns:
        API response with task_id

    Raises:
        KlingAPIError: On API error (auth, balance, params, etc.)
    """
    token = _generate_kling_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    payload = {
        "model_version": model_version,
        "human_image": human_image,
        "cloth_image": cloth_image,
        "category": category,
    }

    async with httpx.AsyncClient(timeout=60) as client:
        logger.info("提交Kling试衣任务: human=%s, cloth=%s, category=%s", human_image, cloth_image, category)
        resp = await client.post(
            f"{KLING_BASE_URL}/v1/images/kolors-virtual-try-on",
            json=payload,
            headers=headers,
        )
        if resp.status_code != 200:
            logger.error("Kling提交失败: status=%d, body=%s", resp.status_code, resp.text[:500])
            raise _parse_error(resp)
        result = resp.json()
        if result.get("code") != 0:
            logger.error("Kling提交返回错误: code=%s, message=%s", result.get("code"), result.get("message"))
            raise KlingAPIError(result.get("code", -1), result.get("message", "未知错误"))
        task_id = result.get("data", {}).get("task_id", "")
        logger.info("Kling任务提交成功: task_id=%s", task_id)
        return result


async def query_tryon_task(task_id: str) -> dict:
    """Query the status of a try-on task.

    Returns:
        API response with task status and result images

    Raises:
        KlingAPIError: On API error
    """
    token = _generate_kling_token()
    headers = {
        "Authorization": f"Bearer {token}",
    }

    async with httpx.AsyncClient(timeout=30) as client:
        logger.info("查询Kling任务状态: task_id=%s", task_id)
        resp = await client.get(
            f"{KLING_BASE_URL}/v1/images/kolors-virtual-try-on/{task_id}",
            headers=headers,
        )
        if resp.status_code != 200:
            logger.error("Kling查询失败: task_id=%s, status=%d, body=%s", task_id, resp.status_code, resp.text[:500])
            raise _parse_error(resp)
        result = resp.json()
        task_status = result.get("data", {}).get("task_status", "unknown")
        if task_status == "failed":
            fail_msg = result.get("data", {}).get("task_status_msg", "")
            logger.error("Kling任务失败: task_id=%s, reason=%s", task_id, fail_msg)
        elif task_status == "succeed":
            logger.info("Kling任务成功: task_id=%s", task_id)
        else:
            logger.debug("Kling任务状态: task_id=%s, status=%s", task_id, task_status)
        return result


def extract_tryon_result(data: dict) -> Optional[str]:
    """Extract the result image URL from try-on task response."""
    task_status = data.get("data", {}).get("task_status", "")
    if task_status != "succeed":
        return None

    task_result = data.get("data", {}).get("task_result", {})
    images = task_result.get("images", [])
    if images:
        return images[0].get("url")

    return None
