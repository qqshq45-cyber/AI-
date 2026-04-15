from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from agent.state import TryOnState
from agent.prompts import SYSTEM_PROMPT
from agent.tools import ALL_TOOLS
from app.config import get_settings

settings = get_settings()

llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    api_key=settings.LLM_API_KEY,
    base_url=settings.LLM_BASE_URL,
    temperature=0.7,
)

llm_with_tools = llm.bind_tools(ALL_TOOLS)


def agent_node(state: TryOnState) -> dict:
    """Agent decision node: call LLM with current state and decide next action."""
    human_status = state.get("human_image_url") or "未上传"
    cloth_status = state.get("cloth_image_url") or "未上传"
    output_size = state.get("output_size", "1536")
    category = state.get("category", "upper_body")
    model_version = state.get("model_version", "1.5")
    style_guidance = state.get("style_guidance") or "无"

    system_text = SYSTEM_PROMPT.format(
        human_image_status=human_status,
        cloth_image_status=cloth_status,
        output_size=output_size,
        category=category,
        model_version=model_version,
        style_guidance=style_guidance,
    )

    # Remove any existing SystemMessage to avoid duplicates
    # (Zhipu GLM-4 does not allow multiple system messages)
    clean_messages = [m for m in state["messages"] if not isinstance(m, SystemMessage)]
    messages = [SystemMessage(content=system_text)] + clean_messages

    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}
