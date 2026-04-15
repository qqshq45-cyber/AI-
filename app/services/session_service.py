from sqlalchemy.orm import Session
from app.models import Session as SessionModel, Message, Task
from typing import List, Optional


def create_session(db: Session, user_id: int, title: str = "新对话") -> SessionModel:
    session = SessionModel(user_id=user_id, title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_sessions_by_user(db: Session, user_id: int) -> List[SessionModel]:
    return (
        db.query(SessionModel)
        .filter(SessionModel.user_id == user_id)
        .order_by(SessionModel.updated_at.desc())
        .all()
    )


def get_session_by_id(db: Session, session_id: int) -> Optional[SessionModel]:
    return db.query(SessionModel).filter(SessionModel.id == session_id).first()


def update_session_assets(db: Session, session: SessionModel, human_asset_id: int = None, cloth_asset_id: int = None) -> SessionModel:
    if human_asset_id is not None:
        session.human_asset_id = human_asset_id
    if cloth_asset_id is not None:
        session.cloth_asset_id = cloth_asset_id
    db.commit()
    db.refresh(session)
    return session


def delete_session(db: Session, session_id: int) -> bool:
    session = get_session_by_id(db, session_id)
    if session:
        db.delete(session)
        db.commit()
        return True
    return False


def add_message(db: Session, session_id: int, role: str, content: str) -> Message:
    msg = Message(session_id=session_id, role=role, content=content)
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_messages_by_session(db: Session, session_id: int) -> List[Message]:
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def create_task(db: Session, session_id: int, message_id: int = None, params_json: dict = None) -> Task:
    task = Task(session_id=session_id, message_id=message_id, params_json=params_json)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task_status(db: Session, task: Task, status: int, kling_task_id: str = None, result_url: str = None) -> Task:
    task.status = status
    if kling_task_id is not None:
        task.kling_task_id = kling_task_id
    if result_url is not None:
        task.result_url = result_url
    db.commit()
    db.refresh(task)
    return task


def get_task_by_id(db: Session, task_id: int) -> Optional[Task]:
    return db.query(Task).filter(Task.id == task_id).first()
