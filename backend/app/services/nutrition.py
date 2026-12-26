from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.nutrition import FoodItem, FoodLogEntry, NutritionProfile
from app.schemas.nutrition import (
    DailyNutritionLog,
    FoodItemSummary,
    FoodLogItem,
    NutritionCalculation,
    NutritionProfileInput,
)


ACTIVITY_FACTORS = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "high": 1.725}
GOAL_ADJUSTMENTS = {"maintain": 0, "muscle_gain": 200, "fat_loss": -300}


def calculate_targets(profile: NutritionProfileInput) -> NutritionCalculation:
    sex_constant = 5 if profile.formula_sex == "male" else -161
    bmr = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age + sex_constant
    maintenance = bmr * ACTIVITY_FACTORS[profile.activity_level]
    return NutritionCalculation(
        age=profile.age,
        formula_sex=profile.formula_sex,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        activity_level=profile.activity_level,
        goal=profile.goal,
        protein_g_per_kg=profile.protein_g_per_kg,
        bmi=round(profile.weight_kg / ((profile.height_cm / 100) ** 2), 1),
        bmr_kcal=round(bmr),
        maintenance_kcal=round(maintenance),
        calorie_target_kcal=round(maintenance + GOAL_ADJUSTMENTS[profile.goal]),
        protein_target_g=round(profile.weight_kg * profile.protein_g_per_kg),
    )


def profile_input(profile: NutritionProfile) -> NutritionProfileInput:
    return NutritionProfileInput(
        age=profile.age,
        formula_sex=profile.formula_sex,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        activity_level=profile.activity_level,
        goal=profile.goal,
        protein_g_per_kg=profile.protein_g_per_kg,
    )


def food_summary(food: FoodItem) -> FoodItemSummary:
    return FoodItemSummary(
        id=food.id,
        name=food.name,
        calories_per_100g=round(food.calories_per_100g, 1),
        protein_per_100g=round(food.protein_per_100g, 1),
        carbs_per_100g=round(food.carbs_per_100g, 1),
        fat_per_100g=round(food.fat_per_100g, 1),
        is_template=food.is_template,
        source=food.source,
    )


def foods_for(db: Session, member_id: int, query: str = "") -> list[FoodItemSummary]:
    statement = select(FoodItem).where((FoodItem.is_template.is_(True)) | (FoodItem.created_by_id == member_id))
    if query.strip():
        statement = statement.where(FoodItem.name.ilike(f"%{query.strip()}%"))
    foods = db.scalars(statement.order_by(FoodItem.is_template.desc(), FoodItem.name).limit(100)).all()
    return [food_summary(food) for food in foods]


def log_item(entry: FoodLogEntry, food: FoodItem) -> FoodLogItem:
    factor = entry.quantity_g / 100
    return FoodLogItem(
        id=entry.id,
        food_id=food.id,
        food_name=food.name,
        logged_on=entry.logged_on,
        meal_type=entry.meal_type,
        quantity_g=round(entry.quantity_g, 1),
        calories=round(food.calories_per_100g * factor, 1),
        protein_g=round(food.protein_per_100g * factor, 1),
        carbs_g=round(food.carbs_per_100g * factor, 1),
        fat_g=round(food.fat_per_100g * factor, 1),
    )


def daily_log(db: Session, member_id: int, logged_on: date) -> DailyNutritionLog:
    rows = db.execute(
        select(FoodLogEntry, FoodItem)
        .join(FoodItem, FoodItem.id == FoodLogEntry.food_id)
        .where(FoodLogEntry.member_id == member_id, FoodLogEntry.logged_on == logged_on)
        .order_by(FoodLogEntry.created_at, FoodLogEntry.id)
    ).all()
    entries = [log_item(entry, food) for entry, food in rows]
    return DailyNutritionLog(
        logged_on=logged_on,
        total_calories=round(sum(entry.calories for entry in entries), 1),
        total_protein_g=round(sum(entry.protein_g for entry in entries), 1),
        total_carbs_g=round(sum(entry.carbs_g for entry in entries), 1),
        total_fat_g=round(sum(entry.fat_g for entry in entries), 1),
        entries=entries,
    )
