
from pydantic import BaseModel, Field, ConfigDict, field_validator


class RoomCreate(BaseModel):

    room_name: str = Field(
        min_length=3,
        max_length=100
    )

    @field_validator("room_name")
    @classmethod
    def validate_room_name(cls, value):
        value = value.strip()

        if len(value) < 3:
            raise ValueError(
                "Room name must contain at least 3 characters."
            )

        return value


class RoomResponse(BaseModel):

    id: int
    room_name: str
    room_code: str
    host_id: int

    model_config = ConfigDict(from_attributes=True)


class RoomUpdate(BaseModel):

    room_name: str = Field(
        min_length=3,
        max_length=100
    )

    @field_validator("room_name")
    @classmethod
    def validate_room_name(cls, value):
        value = value.strip()

        if len(value) < 3:
            raise ValueError(
                "Room name must contain at least 3 characters."
            )

        return value
