from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage

from agent.state import TryOnState
from agent.nodes import agent_node
from agent.tools import ALL_TOOLS
from app.models import Asset

import asyncio
import logging

logger = logging.getLogger("agent.graph")


def should_continue(state: TryOnState) -> str:
    """Route: if last message has tool_calls -> tools, else -> END."""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END


# Build the graph
tool_node = ToolNode(ALL_TOOLS)

graph = StateGraph(TryOnState)

# Add nodes
graph.add_node("agent", agent_node)
graph.add_node("tools", tool_node)

# Set entry point
graph.set_entry_point("agent")

# Add conditional edge from agent
graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})

# Add edge from tools back to agent
graph.add_edge("tools", "agent")

# Compile
app_graph = graph.compile()


async def run_agent(
    db, session, user_message: str,
    output_size: str = "1536",
    category: str = "upper_body",
    model_version: str = "1.5",
    style_guidance: str = "",
    history_messages: list = None,
) -> dict:
    """Run the LangGraph agent with current session state."""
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

    # If both images are available, append URL info to help the agent
    if human_image_url and cloth_image_url:
        enhanced_message = (
            f"{user_message}\n\n"
            f"[系统信息] 当前已上传图片：\n"
            f"- 人像图URL: {human_image_url}\n"
            f"- 衣服图URL: {cloth_image_url}\n"
            f"请直接使用以上URL调用submit_tryon工具进行试衣。"
        )
    else:
        enhanced_message = user_message

    # Build message list: history + current
    messages = []

    # tLoad last 10 history messages for multi-turn context
    if history_messages:
        for m in history_messages[-10:]:
            if m.role == "user":
                messages.append(HumanMessage(content=m.content))
            elif m.role == "assistant":
                messages.append(AIMessage(content=m.content))

    # Add current message (with system info enhancement)
    messages.append(HumanMessage(content=enhanced_message))

    initial_state: TryOnState = {
        "messages": messages,
        "session_id": session.id,
        "human_asset_id": session.human_asset_id,
        "cloth_asset_id": session.cloth_asset_id,
        "human_image_url": human_image_url,
        "cloth_image_url": cloth_image_url,
        "current_task_id": None,
        "task_status": None,
        "result_image_url": None,
        "output_size": output_size,
        "category": category,
        "model_version": model_version,
        "style_guidance": style_guidance or None,
    }

    logger.info("Agent启动: category=%s, model=%s, style=%s, history=%d条",
                category, model_version, style_guidance[:30] if style_guidance else "无",
                len(messages) - 1)

    # Run the graph
    result = await app_graph.ainvoke(initial_state)

    # Extract final reply
    last_msg = result["messages"][-1]
    reply = last_msg.content if hasattr(last_msg, "content") else str(last_msg)

    # Extract task_id from tool results
    task_id = None
    result_url = None
    for msg in result["messages"]:
        if hasattr(msg, "content") and "任务ID:" in str(msg.content):
            try:
                task_id = str(msg.content).split("任务ID:")[1].strip().split("\n")[0].strip()
            except (IndexError, ValueError):
                pass
        if hasattr(msg, "content") and "结果图片:" in str(msg.content):
            try:
                result_url = str(msg.content).split("结果图片:")[1].strip().split("\n")[0].strip()
            except (IndexError, ValueError):
                pass

    # Don't block - return immediately with task_id.
    # Frontend will poll /api/task/status for the result.
    if task_id and not result_url:
        reply = f"试衣任务已提交！任务ID: {task_id}\n\n正在生成中，请稍候..."

    return {
        "reply": reply,
        "task_id": task_id,
        "result_url": result_url,
    }
