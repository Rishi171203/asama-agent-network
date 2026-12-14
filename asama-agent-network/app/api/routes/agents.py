import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.agent import Agent
from app.schemas import AgentCreate, AgentResponse, AgentUpdate

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


def _get_agent_or_404(db: Session, agent_id: uuid.UUID) -> Agent:
    agent = db.get(Agent, agent_id)
    if agent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found"
        )
    return agent


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)) -> Agent:
    data = payload.model_dump()
    if data.get("webhook_url") is not None:
        data["webhook_url"] = str(data["webhook_url"])
    agent = Agent(**data)
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent


@router.get("", response_model=list[AgentResponse])
def list_agents(db: Session = Depends(get_db)) -> list[Agent]:
    return list(db.scalars(select(Agent).order_by(Agent.created_at)).all())


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: uuid.UUID, db: Session = Depends(get_db)) -> Agent:
    return _get_agent_or_404(db, agent_id)


@router.patch("/{agent_id}", response_model=AgentResponse)
def update_agent(
    agent_id: uuid.UUID, payload: AgentUpdate, db: Session = Depends(get_db)
) -> Agent:
    agent = _get_agent_or_404(db, agent_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("webhook_url") is not None:
        data["webhook_url"] = str(data["webhook_url"])
    for field, value in data.items():
        setattr(agent, field, value)
    db.commit()
    db.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agent(agent_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    agent = _get_agent_or_404(db, agent_id)
    db.delete(agent)
    db.commit()
