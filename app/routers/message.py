from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user
from app.schemas import MessageSendRequest, MessageSendResponse, MessageListResponse, MessageItem, ResponseBase
from app.services import session_service, asset_service

router = APIRouter(prefix="/api/message", tags=["message"])


@router.post("/send", response_model=MessageSendResponse)
async def send_message(
    req: MessageSendRequest,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Validate session
    session = session_service.get_session_by_id(db, req.session_id)
    if not session or session.user_id != user_id:
        return MessageSendResponse(code=404, msg="会话不存在")

    # Save user message
    session_service.add_message(db, req.session_id, "user", req.content)

    # Link asset_ids to session if provided
    if req.asset_ids:
        asset_id_list = [int(aid.strip()) for aid in req.asset_ids.split(",") if aid.strip()]
        for aid in asset_id_list:
            asset = asset_service.get_asset_by_id(db, aid)
            if asset and asset.user_id == user_id:
                if asset.type == "human":
                    session_service.update_session_assets(db, session, human_asset_id=aid)
                elif asset.type == "cloth":
                    session_service.update_session_assets(db, session, cloth_asset_id=aid)
        db.refresh(session)

    # Handle feature mode: inject feature prompt
    user_message = req.content
    if req.feature_mode:
        from agent.feature_prompts import FEATURE_PROMPTS
        feature_prompt = FEATURE_PROMPTS.get(req.feature_mode)
        if feature_prompt:
            # Build context with result image URL if available
            context_parts = [feature_prompt]
            # Check for latest result image in session messages
            messages = session_service.get_messages_by_session(db, req.session_id)
            for m in reversed(messages):
                if "结果图片:" in m.content or "试衣完成" in m.content:
                    context_parts.append(f"\n[上下文] 以下是之前的对话记录供参考：{m.content[:500]}")
                    break
            user_message = "\n".join(context_parts)

    # Call LangGraph Agent
    try:
        # Load history messages for multi-turn context
        history = session_service.get_messages_by_session(db, req.session_id)
        # Exclude the user message we just saved (the last one)
        history_messages = history[:-1] if history else []

        from agent.graph import run_agent
        result = await run_agent(
            db, session, user_message,
            output_size=req.output_size,
            category=req.category,
            model_version=req.model_version,
            style_guidance=req.style_guidance,
            history_messages=history_messages,
        )
        reply = result.get("reply", "抱歉，处理时出现了问题")
        task_id = result.get("task_id")
        result_url = result.get("result_url")
    except Exception as e:
        reply = f"Agent 处理异常: {str(e)}"
        task_id = None
        result_url = None

    # Save assistant message
    session_service.add_message(db, req.session_id, "assistant", reply)

    # Build response
    response_data = {
        "reply": reply,
        "task_id": task_id,
        "result_url": result_url,
        "rating_data": None,
    }

    # Parse structured rating data for rating feature mode
    if req.feature_mode == "rating":
        from agent.rating_parser import parse_rating_json, format_rating_summary
        from agent.vision_rating import rate_with_vision

        # Use vision model for photo-specific rating
        try:
            # Get image URLs from session
            human_img_url = None
            cloth_img_url = None
            result_img_url = None

            if session.human_asset_id:
                h_asset = asset_service.get_asset_by_id(db, session.human_asset_id)
                if h_asset:
                    human_img_url = h_asset.url
            if session.cloth_asset_id:
                c_asset = asset_service.get_asset_by_id(db, session.cloth_asset_id)
                if c_asset:
                    cloth_img_url = c_asset.url

            # Find result image from recent messages
            for m in reversed(messages if 'messages' in dir() else []):
                if "结果图片:" in m.content:
                    try:
                        result_img_url = m.content.split("结果图片:")[1].strip().split("\n")[0].strip()
                    except (IndexError, ValueError):
                        pass
                    break

            # Also check the reply we just got
            if not result_img_url and "结果图片:" in reply:
                try:
                    result_img_url = reply.split("结果图片:")[1].strip().split("\n")[0].strip()
                except (IndexError, ValueError):
                    pass

            vision_reply = await rate_with_vision(human_img_url, cloth_img_url, result_img_url)
            rating_data = parse_rating_json(vision_reply)
        except Exception as e:
            logger_msg = f"Vision rating failed, using agent reply: {e}"
            rating_data = parse_rating_json(reply)

        if not rating_data:
            rating_data = parse_rating_json(reply)

        if rating_data:
            response_data["rating_data"] = rating_data
            summary = format_rating_summary(rating_data)
            response_data["reply"] = summary
            messages = session_service.get_messages_by_session(db, req.session_id)
            if messages:
                last_msg = messages[-1]
                if last_msg.role == "assistant":
                    last_msg.content = summary
                    db.commit()

    return MessageSendResponse(data=response_data)


@router.get("/list/{session_id}", response_model=MessageListResponse)
def list_messages(
    session_id: int,
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = session_service.get_session_by_id(db, session_id)
    if not session or session.user_id != user_id:
        return MessageListResponse(code=404, msg="会话不存在")

    messages = session_service.get_messages_by_session(db, session_id)
    items = [
        MessageItem(id=m.id, role=m.role, content=m.content, created_at=m.created_at)
        for m in messages
    ]
    return MessageListResponse(data=items)
