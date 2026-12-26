from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator


class NutritionProfileInput(BaseModel):
    age: int = Field(ge=18, le=100)
    formula_sex: Literal["male", "female"]
    height_cm: float = Field(ge=120, le=230)
    weight_kg: float = Field(ge=35, le=300)
    activity_level: Literal["sedentary", "light", "moderate", "high"]
    goal: Literal["maintain", "muscle_gain", "fat_loss"]
    protein_g_per_kg: float = Field(default=1.6, ge=1.4, le=2.0)


class NutritionCalculation(BaseModel):
    age: int
    formula_sex: Literal["male", "female"]
    height_cm: float
    weight_kg: float
    activity_level: Literal["sedentary", "light", "moderate", "high"]
    goal: Literal["maintain", "muscle_gain", "fat_loss"]
    protein_g_per_kg: float
    bmi: float
    bmr_kcal: int
    maintenance_kcal: int
    calorie_target_kcal: int
    protein_target_g: int


class FoodItemCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    calories_per_100g: float = Field(ge=0, le=1000)
    protein_per_100g: float = Field(ge=0, le=100)
    carbs_per_100g: float = Field(ge=0, le=100)
    fat_per_100g: float = Field(ge=0, le=100)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Enter a food name.")
        return value


class FoodItemSummary(BaseModel):
    id: int
    name: str
    calories_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    is_template: bool
    source: str


class FoodLogCreate(BaseModel):
    food_id: int = Field(gt=0)
    logged_on: date
    meal_type: Literal["breakfast", "lunch", "dinner", "snack"]
    quantity_g: float = Field(gt=0, le=5000)


class FoodLogItem(BaseModel):
    id: int
    food_id: int
    food_name: str
    logged_on: date
    meal_type: Literal["breakfast", "lunch", "dinner", "snack"]
    quantity_g: float
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float


class DailyNutritionLog(BaseModel):
    logged_on: date
    total_calories: float
    total_protein_g: float
    total_carbs_g: float
    total_fat_g: float
    entries: list[FoodLogItem]


FoodQuery = Annotated[str, Field(max_length=120)]
