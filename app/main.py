from app.database import engine, Base
from app.models.user import User
from app.models.room import Room, RoomMember
from app.models.code import Code
from fastapi import FastAPI, Depends
from app.routers.auth import router as auth_router
from app.utils.security import get_current_user
from app.routers.rooms import router as rooms_router
from app.routers.websocket import router as websocket_router
from app.routers.code import router as code_router

app = FastAPI(
    title="Real-Time Collaborative Code Editor",
    description="A backend application for real-time collaborative coding",
    version="1.0.0"
)
Base.metadata.create_all(bind=engine)
app.include_router(auth_router)
app.include_router(rooms_router)
app.include_router(websocket_router)
app.include_router(code_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Real-Time Collaborative Code Editor API",
        "status": "Running"
    }

@app.get("/users/me")
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email
    }