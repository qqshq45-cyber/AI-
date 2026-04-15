"""Parse structured rating JSON from LLM output."""

import json
import re
import logging
from typing import Optional

logger = logging.getLogger("agent.rating_parser")


def _extract_score_from_text(text: str) -> Optional[float]:
    """Try to extract a numeric score from text like '7.5/10' or '评分：7.5'."""
    # Match patterns like "7.5/10", "7.5分", "评分：7.5", "总分：7.5"
    patterns = [
        r'(\d+\.?\d*)\s*/\s*10',
        r'(\d+\.?\d*)\s*分',
        r'[总评]*[分数][:：]\s*(\d+\.?\d*)',
        r'[总评]*[分数].*?(\d+\.?\d*)',
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            try:
                score = float(m.group(1))
                if 1 <= score <= 10:
                    return score
            except (ValueError, TypeError):
                continue
    return None


def _extract_dimensions_from_text(text: str) -> dict:
    """Try to extract dimension scores from text."""
    dims = {}
    # Match patterns like "版型适配度：8" or "色彩和谐度: 6分" or "版型：8.0"
    dim_patterns = re.findall(
        r'([\u4e00-\u9fff]{2,6})[：:]\s*(\d+\.?\d*)\s*分?',
        text
    )
    for name, score_str in dim_patterns:
        try:
            score = float(score_str)
            if 1 <= score <= 10:
                dims[name] = {"score": score, "reason": ""}
        except (ValueError, TypeError):
            continue
    return dims


def _extract_suggestions_from_text(text: str) -> list:
    """Try to extract suggestion items from text."""
    suggestions = []
    # Match numbered items like "1. 建议..." or bullet points like "- 建议..." or "• 建议..."
    items = re.findall(r'(?:\d+[.、)\s]|[-•])\s*([^\n\d\-•]{5,50})', text)
    for item in items[:4]:
        clean = item.strip().rstrip('。，；')
        if clean and len(clean) > 3:
            suggestions.append(clean)
    return suggestions


def _build_fallback_rating(text: str) -> Optional[dict]:
    """Build a rating dict by extracting info from plain text when JSON parsing fails."""
    overall = _extract_score_from_text(text)
    if overall is None:
        # Try to find any number that could be a score (first number 1-10 in text)
        nums = re.findall(r'\b(\d+\.?\d*)\b', text)
        for n in nums:
            try:
                v = float(n)
                if 1 <= v <= 10:
                    overall = v
                    break
            except (ValueError, TypeError):
                continue

    if overall is None:
        logger.warning("Cannot extract any score from rating text")
        return None

    dimensions = _extract_dimensions_from_text(text)
    # Ensure we have 4 dimensions
    default_dims = ["版型适配度", "色彩和谐度", "风格一致性", "整体协调性"]
    for dim_name in default_dims:
        if dim_name not in dimensions:
            dimensions[dim_name] = {"score": round(overall), "reason": ""}

    suggestions = _extract_suggestions_from_text(text)
    if not suggestions:
        suggestions = ["建议尝试不同搭配风格", "可考虑添加配饰提升整体效果"]

    return {
        "overall_score": overall,
        "dimensions": dimensions,
        "suggestions": suggestions,
        "disclaimer": "本评分基于对话文本内容分析，AI未直接查看图片，评分仅供参考",
    }


def parse_rating_json(text: str) -> Optional[dict]:
    """Extract and validate rating JSON from LLM reply text.

    Strategy:
    1. Try to find JSON inside ```json ... ``` fences
    2. If not found, try to find raw { ... } block
    3. Validate the parsed structure
    4. If all JSON parsing fails, try to extract scores from plain text (fallback)
    Returns the dict if valid, else None.
    """
    json_str = None

    # Strategy 1: Extract from ```json ... ``` fence
    fence_match = re.search(r"```json\s*([\s\S]*?)\s*```", text)
    if fence_match:
        json_str = fence_match.group(1).strip()

    # Strategy 2: Find raw { ... } block (only if Strategy 1 failed)
    if not json_str:
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            json_str = text[first_brace : last_brace + 1]

    # Try to parse JSON
    if json_str:
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning("JSON parse error: %s, trying fallback extraction", e)
            data = None

        if data is not None:
            # Validate structure
            if not isinstance(data, dict):
                logger.warning("Rating data is not a dict, trying fallback")
                data = None
            elif "overall_score" not in data:
                logger.warning("Missing overall_score, trying fallback")
                data = None
            else:
                # Validate and fix fields
                try:
                    score = float(data["overall_score"])
                    if not (1 <= score <= 10):
                        logger.warning("overall_score out of range: %s", score)
                        data = None
                    else:
                        data["overall_score"] = score
                except (ValueError, TypeError):
                    logger.warning("Invalid overall_score: %s", data["overall_score"])
                    data = None

                if data is not None:
                    # Fix dimensions
                    if "dimensions" not in data or not isinstance(data["dimensions"], dict):
                        data["dimensions"] = {}
                    for dim_name, dim_data in data["dimensions"].items():
                        if not isinstance(dim_data, dict):
                            continue
                        if "score" in dim_data:
                            try:
                                dim_data["score"] = float(dim_data["score"])
                            except (ValueError, TypeError):
                                dim_data["score"] = 5.0
                        else:
                            dim_data["score"] = 5.0
                        if "reason" not in dim_data or not isinstance(dim_data["reason"], str):
                            dim_data["reason"] = ""

                    # Fix suggestions
                    if "suggestions" not in data or not isinstance(data["suggestions"], list):
                        data["suggestions"] = []

                    # Fix disclaimer
                    if "disclaimer" not in data or not isinstance(data["disclaimer"], str):
                        data["disclaimer"] = "本评分基于对话文本内容分析，AI未直接查看图片，评分仅供参考"

                    return data

    # Strategy 3: Fallback - extract scores from plain text
    logger.info("Attempting fallback text extraction for rating")
    fallback = _build_fallback_rating(text)
    if fallback:
        logger.info("Fallback extraction successful: score=%.1f", fallback["overall_score"])
    else:
        logger.warning("Fallback extraction also failed")
    return fallback


def format_rating_summary(data: dict) -> str:
    """Generate a human-readable summary from structured rating data.

    This is used for the reply field that gets saved to the database.
    """
    overall = data.get("overall_score", "?")
    dims = data.get("dimensions", {})
    dim_scores = " ".join(
        f"{name[:2]}:{d.get('score', '?')}" for name, d in dims.items()
    )
    suggestions = data.get("suggestions", [])
    sug_text = "；".join(suggestions[:3]) if suggestions else "暂无"

    return f"效果评分: {overall}/10 | {dim_scores} | 建议: {sug_text}"
