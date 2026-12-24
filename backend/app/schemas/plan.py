from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_name(value: str) -> str:
    value = " ".join(value.split())
    if len(value) < 2:
        raise ValueError("Name must be at least 2 characters")
    return value


class PlanCreate(BaseModel):
    name: str = Field(max_length=80)
    description: str = Field(default="", max_length=255)
    duration_days: int = Field(ge=1, le=1095)
    price: int = Field(ge=0, le=1_000_000)

    _name = field_validator("name")(_clean_name)


class PlanUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=255)
    duration_days: int | None = Field(default=None, ge=1, le=1095)
    price: int | None = Field(default=None, ge=0, le=1_000_000)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def _name(cls, value):
        return None if value is None else _clean_name(value)


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    duration_days: int
    price: int
    is_active: bool
    created_at: datetime
