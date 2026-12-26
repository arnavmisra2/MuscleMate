from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.nutrition import FoodItem


# Typical generic foods, with nutrition values per 100 g. Cooking state is part
# of each name because dry and cooked weights have different nutrient density.
DEFAULT_FOODS = (
    ("Banana, raw", 89, 1.1, 22.8, 0.3),
    ("Chicken breast, roasted", 165, 31.0, 0, 3.6),
    ("Egg, whole, raw", 143, 12.6, 0.7, 9.5),
    ("Lentils, cooked", 116, 9.0, 20.1, 0.4),
    ("Oats, rolled, dry", 379, 13.2, 67.7, 6.5),
    ("Rice, brown, cooked", 112, 2.3, 23.5, 0.8),
    ("Rice, white, cooked", 130, 2.7, 28.2, 0.3),
    ("Salmon, cooked", 206, 22.1, 0, 12.4),
    ("Tofu, firm", 144, 17.3, 2.8, 8.7),
    ("Milk, whole", 61, 3.2, 4.8, 3.3),
)


def seed_default_foods(db: Session) -> None:
    for name, calories, protein, carbs, fat in DEFAULT_FOODS:
        existing = db.scalar(select(FoodItem.id).where(FoodItem.is_template.is_(True), FoodItem.name == name))
        if existing is None:
            db.add(FoodItem(
                name=name,
                calories_per_100g=calories,
                protein_per_100g=protein,
                carbs_per_100g=carbs,
                fat_per_100g=fat,
                is_template=True,
                source="USDA FoodData Central; typical generic value per 100 g",
            ))
    db.commit()
