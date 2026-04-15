import logging
from langchain_core.tools import tool
from app.services import session_service, asset_service

logger = logging.getLogger("agent.tools")


@tool
async def submit_tryon(
    human_image_url: str,
    cloth_image_url: str,
    category: str = "upper_body",
    model_version: str = "1.5",
) -> str:
    """提交虚拟试衣生成任务。
    参数说明：
    - human_image_url: 人像图URL
    - cloth_image_url: 衣服图URL
    - category: 衣服类别，可选 "upper_body"(上装)、"lower_body"(下装)、"dress"(裙装)
    - model_version: 模型版本，可选 "1.0" 或 "1.5"（推荐1.5）
    """
    try:
        from app.services.kling_service import submit_tryon_task, KlingAPIError
        logger.info("Kling试衣提交: human=%s, cloth=%s, category=%s, version=%s",
                     human_image_url, cloth_image_url, category, model_version)
        result = await submit_tryon_task(human_image_url, cloth_image_url, category, model_version)
        code = result.get("code")
        if code == 0:
            task_id = result.get("data", {}).get("task_id", "")
            logger.info("Kling试衣提交成功: task_id=%s", task_id)
            return f"试衣任务已提交，任务ID: {task_id}"
        else:
            msg = result.get('message', result.get('msg', '未知错误'))
            logger.error("Kling试衣提交失败: code=%s, msg=%s", code, msg)
            return f"提交任务失败: {msg}"
    except KlingAPIError as e:
        logger.error("Kling API错误: code=%s, msg=%s", e.code, e.message)
        return f"提交任务失败: {e.message}"
    except Exception as e:
        logger.exception("Kling试衣提交异常")
        return f"提交任务异常: {str(e)}"


@tool
async def check_tryon_status(task_id: str) -> str:
    """查询试衣任务状态。传入任务ID，返回当前状态和结果。"""
    try:
        from app.services.kling_service import query_tryon_task, extract_tryon_result, KlingAPIError
        logger.info("查询Kling任务状态: task_id=%s", task_id)
        result = await query_tryon_task(task_id)
        data = result.get("data", {})
        task_status = data.get("task_status", "unknown")

        if task_status == "succeed":
            image_url = extract_tryon_result(result)
            if image_url:
                logger.info("Kling试衣成功: task_id=%s", task_id)
                return f"试衣完成！结果图片: {image_url}"
            else:
                logger.warning("Kling试衣成功但无图片: task_id=%s", task_id)
                return "试衣完成，但未获取到有效图片"
        elif task_status == "failed":
            fail_msg = data.get("task_status_msg", "")
            logger.error("Kling试衣失败: task_id=%s, reason=%s", task_id, fail_msg)
            return f"试衣生成失败: {fail_msg}，请重试"
        elif task_status == "processing":
            return "当前状态: 处理中，请稍后再查询"
        elif task_status == "submitted":
            return "当前状态: 已提交，等待处理，请稍后再查询"
        else:
            return f"当前状态: {task_status}，请稍后再查询"
    except KlingAPIError as e:
        logger.error("Kling查询API错误: task_id=%s, code=%s, msg=%s", task_id, e.code, e.message)
        return f"查询状态失败: {e.message}"
    except Exception as e:
        logger.exception("Kling查询状态异常: task_id=%s", task_id)
        return f"查询状态异常: {str(e)}"


@tool
def adjust_parameters(
    output_size: str = "1536",
    category: str = "upper_body",
    model_version: str = "1.5",
    style_guidance: str = "",
) -> str:
    """调整试衣参数。调整后需重新提交任务。
    参数说明：
    - output_size: 输出尺寸，可选 1024/1536/2048
    - category: 衣服类别，可选 upper_body(上装)/lower_body(下装)/dress(裙装)
    - model_version: 模型版本，可选 1.0/1.5
    - style_guidance: 风格引导词，描述期望的风格效果（如"优雅知性风格，偏暖色调"）
    """
    valid_sizes = ["1024", "1536", "2048"]
    valid_categories = ["upper_body", "lower_body", "dress"]
    valid_versions = ["1.0", "1.5"]
    errors = []
    if output_size not in valid_sizes:
        errors.append(f"尺寸不支持，可选: {', '.join(valid_sizes)}")
    if category not in valid_categories:
        errors.append(f"类别不支持，可选: {', '.join(valid_categories)}")
    if model_version not in valid_versions:
        errors.append(f"版本不支持，可选: {', '.join(valid_versions)}")
    if errors:
        return "参数错误: " + "; ".join(errors)

    parts = [f"尺寸={output_size}", f"类别={category}", f"模型={model_version}"]
    if style_guidance:
        parts.append(f"风格={style_guidance}")
    return f"参数已调整：{', '.join(parts)}。请重新提交试衣任务以应用新参数。"


@tool
def get_upload_info() -> str:
    """获取图片上传信息，告诉用户如何上传人像图和衣服图。"""
    return (
        "请上传您的照片：\n"
        "1. 人像照片（type=human）：您的个人照片\n"
        "2. 衣服照片（type=cloth）：您想试穿的衣服照片\n"
        "支持 JPG/PNG 格式，最大 10MB。上传后在聊天中告诉我即可开始试衣。"
    )


# All tools list for agent
ALL_TOOLS = [submit_tryon, check_tryon_status, adjust_parameters, get_upload_info]
