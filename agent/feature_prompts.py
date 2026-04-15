"""Feature mode prompt templates for V-Fit AI.

Each feature mode provides a specialized prompt that instructs the agent
to respond with domain expertise when the user clicks a feature button.
"""

FEATURE_PROMPTS = {
    "rating": (
        "[效果评分模式] 请对当前试衣效果进行评分。\n"
        "【重要】你只能输出一个JSON对象，不要输出任何其他文字说明。将JSON包裹在```json和```中。\n\n"
        "必须严格按照以下格式输出：\n"
        "```json\n"
        "{\n"
        '  "overall_score": 7.5,\n'
        '  "dimensions": {\n'
        '    "版型适配度": {"score": 8, "reason": "衣服版型与身形较为匹配"},\n'
        '    "色彩和谐度": {"score": 6, "reason": "衣服色彩与肤色搭配一般"},\n'
        '    "风格一致性": {"score": 7, "reason": "整体风格较为统一"},\n'
        '    "整体协调性": {"score": 8, "reason": "搭配整体协调感较好"}\n'
        "  },\n"
        '  "suggestions": ["建议尝试对比色搭配提升色彩层次", "可考虑添加配饰增加细节感"],\n'
        '  "disclaimer": "本评分基于对话文本内容分析，AI未直接查看图片，评分仅供参考"\n'
        "}\n"
        "```\n\n"
        "规则：\n"
        "- overall_score: 总体评分1-10分，支持0.5步进\n"
        "- dimensions: 必须包含4个维度，每个1-10分整数，附简要理由\n"
        "- suggestions: 2-4条优化建议\n"
        "- disclaimer: 必须包含上述免责声明原文\n"
        "- 如果没有试衣结果，根据对话中的服装描述进行预估评分并在disclaimer中注明\n"
        "- 再次强调：只输出JSON，不要输出任何额外文字！"
    ),
    "share": (
        "[分享标签模式] 请为当前试衣效果生成适合社交媒体分享的内容，包括：\n"
        "1. 5-8个时尚标签（#风格 #穿搭 等）\n"
        "2. 分享文案（2-3个风格供选：文艺/活力/简约）\n"
        "3. 适合的分享平台建议（小红书/抖音/Instagram/微博）\n"
        "4. 话题推荐\n"
        "请生成适合社交传播的精美内容。"
    ),
}
