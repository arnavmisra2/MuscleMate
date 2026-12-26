from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.nutrition import FoodItem, FoodLogEntry, NutritionProfile
from app.models.user import Role, User
from app.schemas.nutrition import (
    DailyNutritionLog,
    FoodItemCreate,
    FoodItemSummary,
    FoodLogCreate,
    FoodLogItem,
    FoodQuery,
    NutritionCalculation,
    NutritionProfileInput,
)
from app.services import nutrition as nutrition_service

router = APIRouter(prefix="/client/nutrition", tags=["client: nutrition"])


@router.get("/profile", response_model=NutritionCalculation | None)
def get_profile(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    profile = db.scalar(select(NutritionProfile).where(NutritionProfile.member_id == user.id))
    return nutrition_service.calculate_targets(nutrition_service.profile_input(profile)) if profile else None


@router.put("/profile", response_model=NutritionCalculation)
def save_profile(
    data: NutritionProfileInput,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(NutritionProfile).where(NutritionProfile.member_id == user.id))
    if profile is None:
        profile = NutritionProfile(member_id=user.id, **data.model_dump())
        db.add(profile)
    else:
        for key, value in data.model_dump().items():
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return nutrition_service.calculate_targets(nutrition_service.profile_input(profile))


@router.get("/foods", response_model=list[FoodItemSummary])
def search_foods(
    q: FoodQuery = "",
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    return nutrition_service.foods_for(db, user.id, q)


@router.post("/foods", response_model=FoodItemSummary, status_code=201)
def create_food(
    data: FoodItemCreate,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    food = FoodItem(
        created_by_id=user.id,
        name=data.name,
        calories_per_100g=data.calories_per_100g,
        protein_per_100g=data.protein_per_100g,
        carbs_per_100g=data.carbs_per_100g,
        fat_per_100g=data.fat_per_100g,
        is_template=False,
        source="Member entered",
    )
    db.add(food)
    db.commit()
    db.refresh(food)
    return nutrition_service.food_summary(food)


@router.get("/log", response_model=DailyNutritionLog)
def get_food_log(
    day: date | None = Query(default=None),
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    logged_on = day or clock.gym_today()
    if logged_on > clock.gym_today():
        raise HTTPException(status_code=422, detail="Food log date cannot be in the future.")
    return nutrition_service.daily_log(db, user.id, logged_on)


@router.post("/log", response_model=FoodLogItem, status_code=201)
def add_food_log(
    data: FoodLogCreate,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    if data.logged_on > clock.gym_today():
        raise HTTPException(status_code=422, detail="Food log date cannot be in the future.")
    food = db.scalar(select(FoodItem).where(
        FoodItem.id == data.food_id,
        (FoodItem.is_template.is_(True)) | (FoodItem.created_by_id == user.id),
    ))
    if food is None:
        raise HTTPException(status_code=404, detail="Food not found")
    entry = FoodLogEntry(
        member_id=user.id,
        food_id=food.id,
        logged_on=data.logged_on,
        meal_type=data.meal_type,
        quantity_g=data.quantity_g,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return nutrition_service.log_item(entry, food)


@router.delete("/log/{entry_id}")
def delete_food_log(
    entry_id: int,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    entry = db.scalar(select(FoodLogEntry).where(FoodLogEntry.id == entry_id, FoodLogEntry.member_id == user.id))
    if entry is None:
        raise HTTPException(status_code=404, detail="Food log entry not found")
    db.delete(entry)
    db.commit()
    return {"message": "Food removed from your log."}
