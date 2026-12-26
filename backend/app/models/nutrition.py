from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class NutritionProfile(Base):
    __tablename__ = "nutrition_profiles"
    __table_args__ = (UniqueConstraint("member_id", name="uq_nutrition_profile_member"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    age: Mapped[int] = mapped_column(Integer)
    formula_sex: Mapped[str] = mapped_column(String(12))
    height_cm: Mapped[float] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)
    activity_level: Mapped[str] = mapped_column(String(16))
    goal: Mapped[str] = mapped_column(String(16))
    protein_g_per_kg: Mapped[float] = mapped_column(Float, default=1.6)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, onupdate=_utc_now)


class FoodItem(Base):
    __tablename__ = "food_items"
    __table_args__ = (Index("ix_food_items_visibility_name", "is_template", "created_by_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    calories_per_100g: Mapped[float] = mapped_column(Float)
    protein_per_100g: Mapped[float] = mapped_column(Float)
    carbs_per_100g: Mapped[float] = mapped_column(Float)
    fat_per_100g: Mapped[float] = mapped_column(Float)
    is_template: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    source: Mapped[str] = mapped_column(String(160), default="Member entered")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)


class FoodLogEntry(Base):
    __tablename__ = "food_log_entries"
    __table_args__ = (
        Index("ix_food_log_member_day", "member_id", "logged_on"),
        Index("ix_food_log_member_meal_day", "member_id", "logged_on", "meal_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    food_id: Mapped[int] = mapped_column(ForeignKey("food_items.id"), index=True)
    logged_on: Mapped[date] = mapped_column(Date, index=True)
    meal_type: Mapped[str] = mapped_column(String(16), index=True)
    quantity_g: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)
