from database import FridgeDatabase


class IngredientService:
    def __init__(self, db: FridgeDatabase):
        self.db = db

    def get_all_active(self) -> list[dict]:
        return self.db.get_ingredients(active_only=True)

    def get_by_id(self, ingredient_id: int) -> dict | None:
        return self.db.get_ingredient(ingredient_id)

    def add(
        self,
        name: str,
        quantity: float = 1,
        unit: str = "",
        category: str = "other",
        date_expires: str | None = None,
    ) -> int:
        return self.db.add_ingredient(
            name=name,
            quantity=quantity,
            unit=unit,
            category=category,
            source="manual",
            date_expires=date_expires,
        )

    def update(self, ingredient_id: int, **kwargs) -> bool:
        return self.db.update_ingredient(ingredient_id, **kwargs)

    def delete(self, ingredient_id: int) -> bool:
        return self.db.delete_ingredient(ingredient_id)

    def get_grouped_by_category(self) -> dict[str, list[dict]]:
        ingredients = self.get_all_active()
        grouped: dict[str, list[dict]] = {}
        for ing in ingredients:
            cat = ing.get("category", "other")
            grouped.setdefault(cat, []).append(ing)
        return grouped

    def subtract_recipe_ingredients(self, recipe_ingredients: list[dict]) -> None:
        """Stub for future ingredient subtraction when a recipe is cooked."""
        raise NotImplementedError("Ingredient subtraction not yet implemented")
