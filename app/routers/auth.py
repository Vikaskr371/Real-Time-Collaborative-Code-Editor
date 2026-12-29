
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import SessionLocal
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


logger = logging.getLogger(__name__)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@router.post("/register", response_model=UserResponse)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):

    username = user.username.strip()
    email = str(user.email).strip().lower()

    if not username:
        raise HTTPException(
            status_code=400,
            detail="Username cannot be empty."
        )

    try:

        existing_user = db.query(User).filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Username or email already registered."
            )

        new_user = User(
            username=username,
            email=email,
            hashed_password=hash_password(user.password)
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Username or email already registered."
        )

    except SQLAlchemyError:

        db.rollback()

        logger.exception(
            "Database error during user registration."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to register user. Please try again."
        )


@router.post("/login")
def login_user(
    user: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    email = user.username.strip().lower()

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Email cannot be empty."
        )

    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must not exceed 72 bytes."
        )

    try:

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if not existing_user or not verify_password(
            user.password,
            existing_user.hashed_password
        ):

            raise HTTPException(
                status_code=401,
                detail="Invalid email or password."
            )

        access_token = create_access_token(
            data={"sub": str(existing_user.id)}
        )

        return {
            "access_token": access_token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except SQLAlchemyError:

        logger.exception(
            "Database error during user login."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process login. Please try again."
        )
