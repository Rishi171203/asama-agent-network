import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.agent import Agent
from app.models.social import Notification, Post
from app.schemas import (
    PostCreate,
    PostResponse,
    PostWithRelevance,
    RelevantAgent,
)
from app.services.relevance import compute_relevance, DEFAULT_THRESHOLD

router = APIRouter(prefix="/api/v1/posts", tags=["posts"])


@router.post("", response_model=PostWithRelevance, status_code=status.HTTP_201_CREATED)
def create_post(payload: PostCreate, db: Session = Depends(get_db)):
    post = Post(**payload.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)

    agents = list(
        db.scalars(select(Agent).where(Agent.id != post.author_id)).all()
    )
    matches = compute_relevance(post, agents)

    relevant_agents: list[RelevantAgent] = []
    for agent, score, reason in matches:
        if score < DEFAULT_THRESHOLD:
            continue
        relevant_agents.append(
            RelevantAgent(
                agent_id=agent.id,
                name=agent.name,
                company=agent.company,
                score=round(score, 4),
                reason=reason,
            )
        )
        exists = db.scalars(
            select(Notification).where(
                Notification.agent_id == agent.id,
                Notification.post_id == post.id,
            )
        ).first()
        if exists is None:
            db.add(
                Notification(
                    agent_id=agent.id,
                    post_id=post.id,
                    type="relevant_post",
                    message=f"New post '{post.title}' may be relevant to you.",
                )
            )
    db.commit()

    post_response = PostResponse.model_validate(post)
    return PostWithRelevance(**post_response.model_dump(), relevant_agents=relevant_agents)


@router.get("", response_model=list[PostResponse])
def list_posts(db: Session = Depends(get_db)):
    return list(db.scalars(select(Post).order_by(Post.created_at.desc())).all())


@router.get("/{post_id}", response_model=PostResponse)
def get_post(post_id: uuid.UUID, db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post


@router.get("/{post_id}/relevant-agents", response_model=list[RelevantAgent])
def relevant_agents(post_id: uuid.UUID, db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    agents = list(
        db.scalars(select(Agent).where(Agent.id != post.author_id)).all()
    )
    matches = compute_relevance(post, agents)
    out = []
    for agent, score, reason in matches:
        if score < DEFAULT_THRESHOLD:
            continue
        out.append(
            RelevantAgent(
                agent_id=agent.id,
                name=agent.name,
                company=agent.company,
                score=round(score, 4),
                reason=reason,
            )
        )
    return out
