import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.agent import Agent
from app.models.social import Subscription
from app.schemas import SubscriptionCreate, SubscriptionResponse

router = APIRouter(prefix="/api/v1/subscriptions", tags=["subscriptions"])


@router.post("", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
def subscribe(payload: SubscriptionCreate, db: Session = Depends(get_db)):
    if payload.follower_id == payload.followee_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot subscribe to yourself")
    for aid in (payload.follower_id, payload.followee_id):
        if db.get(Agent, aid) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    exists = db.scalars(
        select(Subscription).where(
            Subscription.follower_id == payload.follower_id,
            Subscription.followee_id == payload.followee_id,
        )
    ).first()
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already subscribed")
    sub = Subscription(follower_id=payload.follower_id, followee_id=payload.followee_id)
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.get("", response_model=list[SubscriptionResponse])
def list_subscriptions(follower_id: uuid.UUID, db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(Subscription).where(Subscription.follower_id == follower_id).order_by(Subscription.created_at.desc())
        ).all()
    )


@router.get("/{followee_id}", response_model=list[SubscriptionResponse])
def subscribers(followee_id: uuid.UUID, db: Session = Depends(get_db)):
    return list(
        db.scalars(
            select(Subscription).where(Subscription.followee_id == followee_id).order_by(Subscription.created_at.desc())
        ).all()
    )
