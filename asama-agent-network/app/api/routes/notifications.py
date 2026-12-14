import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.social import Notification
from app.schemas import MarkRead, NotificationResponse

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
def list_notifications(agent_id: uuid.UUID, db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.agent_id == agent_id)
            .order_by(Notification.created_at.desc())
        ).all()
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(notification_id: uuid.UUID, payload: MarkRead, db: Session = Depends(get_db)):
    notif = db.get(Notification, notification_id)
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = payload.is_read
    db.commit()
    db.refresh(notif)
    return notif
