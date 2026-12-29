
import secrets
import string

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import SessionLocal
from app.models.room import Room, RoomMember
from app.schemas.room import RoomCreate, RoomResponse, RoomUpdate
from app.models.user import User
from app.utils.security import get_current_user


router = APIRouter(prefix="/rooms", tags=["Rooms"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def generate_room_code():
    characters = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(8))


@router.post("/", response_model=RoomResponse)
def create_room(
    room: RoomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    for attempt in range(5):

        room_code = generate_room_code()

        if db.query(Room).filter(
            Room.room_code == room_code
        ).first():
            continue

        try:
            new_room = Room(
                room_name=room.room_name,
                room_code=room_code,
                host_id=current_user.id
            )

            db.add(new_room)
            db.flush()

            host_member = RoomMember(
                user_id=current_user.id,
                room_id=new_room.id,
                role="Host"
            )

            db.add(host_member)
            db.commit()
            db.refresh(new_room)

            return new_room

        except IntegrityError:
            db.rollback()

            # Retry if another request generated the same room code.
            if db.query(Room).filter(
                Room.room_code == room_code
            ).first():
                continue

            raise HTTPException(
                status_code=500,
                detail="Unable to create room."
            )

        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Database error while creating room."
            )

    raise HTTPException(
        status_code=503,
        detail="Unable to generate a unique room code. Please try again."
    )


@router.post("/join")
def join_room(
    room_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    existing_member = db.query(RoomMember).filter(
        RoomMember.user_id == current_user.id,
        RoomMember.room_id == room.id
    ).first()

    if existing_member:
        raise HTTPException(
            status_code=400,
            detail="You have already joined this room"
        )

    new_member = RoomMember(
        user_id=current_user.id,
        room_id=room.id,
        role="Collaborator"
    )

    db.add(new_member)
    db.commit()
    db.refresh(new_member)

    return {
        "message": "Successfully joined the room",
        "room_name": room.room_name,
        "room_code": room.room_code,
        "role": new_member.role
    }


@router.get("/{room_code}")
def get_room_details(
    room_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    member = db.query(RoomMember).filter(
        RoomMember.room_id == room.id,
        RoomMember.user_id == current_user.id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this room"
        )

    return {
        "room_id": room.id,
        "room_name": room.room_name,
        "room_code": room.room_code,
        "host_id": room.host_id,
        "your_role": member.role
    }


@router.get("/")
def get_my_rooms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rooms = db.query(Room, RoomMember.role).join(
        RoomMember,
        RoomMember.room_id == Room.id
    ).filter(
        RoomMember.user_id == current_user.id
    ).all()

    return [
        {
            "room_id": room.id,
            "room_name": room.room_name,
            "room_code": room.room_code,
            "host_id": room.host_id,
            "your_role": role
        }
        for room, role in rooms
    ]


@router.get("/{room_code}/members")
def get_room_members(
    room_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    member = db.query(RoomMember).filter(
        RoomMember.room_id == room.id,
        RoomMember.user_id == current_user.id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this room"
        )

    members = db.query(RoomMember, User).join(
        User,
        User.id == RoomMember.user_id
    ).filter(
        RoomMember.room_id == room.id
    ).all()

    return [
        {
            "user_id": room_member.user_id,
            "username": user.username,
            "email": user.email,
            "role": room_member.role
        }
        for room_member, user in members
    ]


@router.delete("/{room_code}/leave")
def leave_room(
    room_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    member = db.query(RoomMember).filter(
        RoomMember.room_id == room.id,
        RoomMember.user_id == current_user.id
    ).first()

    if not member:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this room"
        )

    if member.role == "Host":
        raise HTTPException(
            status_code=400,
            detail="Host cannot leave the room. Transfer ownership first."
        )

    db.delete(member)
    db.commit()

    return {
        "message": "Successfully left the room"
    }


@router.delete("/{room_code}")
def delete_room(
    room_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    if room.host_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the host can delete this room"
        )

    db.query(RoomMember).filter(
        RoomMember.room_id == room.id
    ).delete(synchronize_session=False)

    db.delete(room)
    db.commit()

    return {
        "message": "Room deleted successfully"
    }


@router.put("/{room_code}")
def update_room(
    room_code: str,
    room_data: RoomUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    room = db.query(Room).filter(
        Room.room_code == room_code
    ).first()

    if not room:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    if room.host_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the host can update this room"
        )

    room.room_name = room_data.room_name

    db.commit()
    db.refresh(room)

    return {
        "message": "Room updated successfully",
        "room_name": room.room_name,
        "room_code": room.room_code
    }
