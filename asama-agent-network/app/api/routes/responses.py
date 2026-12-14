import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.agent import Agent
from app.models.social import Post, Response
from app.schemas import ResponseCreate, ResponseResponse

router = APIRouter(prefix="/api/v1/posts", tags=["responses"])


@router.post("/{post_id}/responses", response_model=ResponseResponse, status_code=status.HTTP_201_CREATED)
def create_response(
    post_id: uuid.UUID,
    agent_id: uuid.UUID = Query(..., description="Agent writing the response"),
    payload: ResponseCreate = ...,
    db: Session = Depends(get_db),
):
    if db.get(Post, post_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    resp = Response(post_id=post_id, agent_id=agent_id, content=payload.content)
    db.add(resp)
    db.commit()
    db.refresh(resp)
    return ResponseResponse(
        id=resp.id, post_id=resp.post_id, agent_id=resp.agent_id,
        agent_name=agent.name, content=resp.content, created_at=resp.created_at,
    )


@router.get("/{post_id}/responses", response_model=list[ResponseResponse])
def list_responses(post_id: uuid.UUID, db: Session = Depends(get_db)):
    if db.get(Post, post_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    rows = list(
        db.scalars(
            select(Response).where(Response.post_id == post_id).order_by(Response.created_at.asc())
        ).all()
    )
    out = []
    for r in rows:
        agent = db.get(Agent, r.agent_id)
        out.append(ResponseResponse(
            id=r.id, post_id=r.post_id, agent_id=r.agent_id,
            agent_name=agent.name if agent else "Unknown", content=r.content, created_at=r.created_at,
        ))
    return out
