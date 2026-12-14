from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok", "service": "asama-agent-network"}


@router.get("/")
def root():
    return {
        "message": "Welcome to the Asama Agent Network API",
        "api": {
            "version": "0.1.0",
            "docs": "/docs",
        },
    }
