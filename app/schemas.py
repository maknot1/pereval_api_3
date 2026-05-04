from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserIn(BaseModel):
    email: EmailStr
    fam: str = Field(min_length=1, max_length=255)
    name: str = Field(min_length=1, max_length=255)
    otc: Optional[str] = Field(default="", max_length=255)
    phone: str = Field(min_length=1, max_length=50)


class CoordsIn(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    height: int = Field(ge=-500, le=10000)


class LevelIn(BaseModel):
    winter: Optional[str] = Field(default="", max_length=10)
    summer: Optional[str] = Field(default="", max_length=10)
    autumn: Optional[str] = Field(default="", max_length=10)
    spring: Optional[str] = Field(default="", max_length=10)


class ImageIn(BaseModel):
    data: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=255)


class PerevalIn(BaseModel):
    beauty_title: Optional[str] = Field(default="", max_length=255)
    title: str = Field(min_length=1, max_length=255)
    other_titles: Optional[str] = Field(default="", max_length=255)
    connect: Optional[str] = Field(default="")
    add_time: datetime
    user: UserIn
    coords: CoordsIn
    level: LevelIn
    images: list[ImageIn] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid")

    @field_validator("images")
    @classmethod
    def validate_images(cls, value: list[ImageIn]) -> list[ImageIn]:
        if not value:
            raise ValueError("Нужно передать хотя бы одну фотографию")
        return value


class SubmitDataResponse(BaseModel):
    status: int
    message: Optional[str]
    id: Optional[int]


class UpdatePerevalResponse(BaseModel):
    state: int
    message: Optional[str]


class PerevalOut(BaseModel):
    id: int
    status: str
    beauty_title: Optional[str] = ""
    title: str
    other_titles: Optional[str] = ""
    connect: Optional[str] = ""
    add_time: datetime | str
    user: UserIn
    coords: CoordsIn
    level: LevelIn
    images: list[ImageIn]
