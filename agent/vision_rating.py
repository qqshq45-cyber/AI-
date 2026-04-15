"""Vision-based rating service using GLM-4V multimodal model.

Unlike the text-only agent, this service sends actual images to a vision LLM
so it can provide truly photo-specific ratings.
"""

import logging
import json
import re
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import get_settings

logger = logging.getLogger("agent.vision_rating")

# Vision model for rating (separate from the text agent)
_vision_llm = None


def _get_vision_llm():
    """Lazy-initialize the vision LLM."""
    global _vision_llm
    if _vision_llm is None:
        settings = get_settings()
        _vision_llm = ChatOpenAI(
            model="glm-4v-flash",
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            temperature=0.5,
            max_tokens=1024,
        )
    return _vision_llm


RATING_SYSTEM_PROMPT = """你是V-Fit AI的专业时尚评分师。你将看到用户上传的人像照片和衣服照片（可能还有试衣结果照片），请根据图片实际内容进行评分。

【重要】你只能输出一个JSON对象，不要输出任何其他文字说明。将JSON包裹在```json和```中。

必须严格按照以下格式输出：
```json
{
  "overall_score": 7.5,
  "dimensions": {
    "版型适配度": {"score": 8, "reason": "根据图片，衣服版型与身形匹配度较高"},
    "色彩和谐度": {"score": 6, "reason": "根据图片，衣服色彩与肤色搭配情况"},
    "风格一致性": {"score": 7, "reason": "根据图片，整体风格统一程度"},
    "整体协调性": {"score": 8, "reason": "根据图片，搭配整体协调感"}
  },
  "suggestions": ["根据图片提出的具体建议1", "根据图片提出的具体建议2"],
  "disclaimer": "本评分基于AI对图片的视觉分析，评分仅供参考"
}
```

规则：
- overall_score: 总体评分1-10分，支持0.5步进
- dimensions: 必须包含4个维度，每个1-10分整数，理由必须基于图片实际内容
- suggestions: 2-4条基于图片的具体优化建议
- disclaimer: 必须包含上述免责声明
- 评分必须基于图片实际看到的内容，不同图片应给出不同评分
- 再次强调：只输出JSON，不要输出任何额外文字！"""


async def rate_with_vision(
    human_image_url: Optional[str],
    cloth_image_url: Optional[str],
    result_image_url: Optional[str],
) -> str:
    """Call vision LLM with images and return the raw text response."""

    llm = _get_vision_llm()

    # Build image content for the vision model
    image_contents = []

    if result_image_url:
        image_contents.append({
            "type": "text",
            "text": "以下是试衣结果图片："
        })
        image_contents.append({
            "type": "image_url",
            "image_url": {"url": result_image_url}
        })

    if human_image_url:
        image_contents.append({
            "type": "text",
            "text": "以下是用户人像照片："
        })
        image_contents.append({
            "type": "image_url",
            "image_url": {"url": human_image_url}
        })

    if cloth_image_url:
        image_contents.append({
            "type": "text",
            "text": "以下是衣服照片："
        })
        image_contents.append({
            "type": "image_url",
            "image_url": {"url": cloth_image_url}
        })

    if not image_contents:
        # No images at all, use text-only fallback
        image_contents = [{"type": "text", "text": "用户未上传图片，请基于对话内容进行预估评分"}]

    # Add the rating instruction
    image_contents.append({
        "type": "text",
        "text": "请对以上图片中的试衣效果进行评分。"
    })

    messages = [
        SystemMessage(content=RATING_SYSTEM_PROMPT),
        HumanMessage(content=image_contents),
    ]

    try:
        response = await llm.ainvoke(messages)
        return response.content
    except Exception as e:
        logger.error("Vision rating call failed: %s", e)
        # Fallback to text-only rating
        fallback_messages = [
            SystemMessage(content=RATING_SYSTEM_PROMPT),
            HumanMessage(content="请对试衣效果进行评分（无图片，基于描述预估）"),
        ]
        response = await llm.ainvoke(fallback_messages)
        return response.content
