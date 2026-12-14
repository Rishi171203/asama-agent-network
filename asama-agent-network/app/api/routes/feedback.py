import uuid
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.social import Feedback, Post
from app.schemas import FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def create_feedback(
    post_id: uuid.UUID = Query(..., description="Post the feedback is about"),
    agent_id: uuid.UUID = Query(..., description="Agent giving the feedback"),
    payload: FeedbackCreate = ...,
    db: Session = Depends(get_db),
):
    if db.get(Post, post_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    fb = Feedback(post_id=post_id, agent_id=agent_id, rating=payload.rating, comment=payload.comment)
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return FeedbackResponse(
        id=fb.id, post_id=fb.post_id, agent_id=fb.agent_id,
        rating=fb.rating, comment=fb.comment, created_at=fb.created_at,
    )


@router.get("", response_model=list[FeedbackResponse])
def list_feedback(post_id: uuid.UUID, db: Session = Depends(get_db)):
    if db.get(Post, post_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return list(
        db.scalars(
            select(Feedback).where(Feedback.post_id == post_id).order_by(Feedback.created_at.desc())
        ).all()
    )


@router.get("/{post_id}/summary")
def feedback_summary(post_id: uuid.UUID, db: Session = Depends(get_db)):
    if db.get(Post, post_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    rows = list(db.scalars(select(Feedback).where(Feedback.post_id == post_id)).all())
    counts = Counter(r.rating for r in rows)
    return {
        "post_id": str(post_id),
        "positive": counts.get("positive", 0),
        "negative": counts.get("negative", 0),
        "total": len(rows),
    }
