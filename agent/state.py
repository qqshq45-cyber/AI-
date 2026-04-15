from typing import Optional, Annotated
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class TryOnState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    session_id: int
    human_asset_id: Optional[int]
    cloth_asset_id: Optional[int]
    human_image_url: Optional[str]
    cloth_image_url: Optional[str]
    current_task_id: Optional[str]
    task_status: Optional[str]
    result_image_url: Optional[str]
    output_size: str
    category: str
    model_version: str
    style_guidance: Optional[str]
