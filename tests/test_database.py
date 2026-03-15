import os
import tempfile

import pytest

from database import FridgeDatabase


@pytest.fixture
def db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database = FridgeDatabase(db_path=path)
    yield database
    os.unlink(path)


class TestIngredients:
    def test_add_and_get(self, db):
        row_id = db.add_ingredient("Milk", quantity=1, unit="gallon", category="dairy")
        assert row_id == 1
        ingredients = db.get_ingredients()
        assert len(ingredients) == 1
        assert ingredients[0]["name"] == "Milk"
        assert ingredients[0]["unit"] == "gallon"
        assert ingredients[0]["source"] == "manual"

    def test_get_single(self, db):
        row_id = db.add_ingredient("Eggs", quantity=12, unit="count")
        ing = db.get_ingredient(row_id)
        assert ing is not None
        assert ing["name"] == "Eggs"
        assert ing["quantity"] == 12

    def test_get_nonexistent(self, db):
        assert db.get_ingredient(999) is None

    def test_update(self, db):
        row_id = db.add_ingredient("Butter", quantity=1, unit="stick")
        db.update_ingredient(row_id, quantity=2, unit="sticks")
        ing = db.get_ingredient(row_id)
        assert ing["quantity"] == 2
        assert ing["unit"] == "sticks"

    def test_update_rejects_unknown_fields(self, db):
        row_id = db.add_ingredient("Cheese")
        result = db.update_ingredient(row_id, hacked="yes")
        assert result is False

    def test_soft_delete(self, db):
        row_id = db.add_ingredient("Old Lettuce")
        db.delete_ingredient(row_id)
        assert db.get_ingredients(active_only=True) == []
        all_items = db.get_ingredients(active_only=False)
        assert len(all_items) == 1
        assert all_items[0]["is_active"] == 0

    def test_bulk_add(self, db):
        items = [
            {"name": "Tomato", "quantity": 3, "unit": "count"},
            {"name": "Onion", "quantity": 2, "unit": "count"},
        ]
        ids = db.add_ingredients_bulk(items, source="vision")
        assert len(ids) == 2
        ingredients = db.get_ingredients()
        assert all(i["source"] == "vision" for i in ingredients)


class TestRecipes:
    def test_add_and_get(self, db):
        recipe_id = db.add_recipe(
            name="Pasta",
            description="Simple pasta dish",
            ingredients_json=[{"name": "Pasta", "amount": "200g"}],
            instructions="1. Boil pasta\n2. Add sauce",
            servings=2,
            prep_time=5,
            cook_time=15,
        )
        assert recipe_id == 1
        recipes = db.get_recipes()
        assert len(recipes) == 1
        assert recipes[0]["name"] == "Pasta"
        assert recipes[0]["ingredients_json"] == [{"name": "Pasta", "amount": "200g"}]

    def test_get_single(self, db):
        recipe_id = db.add_recipe(
            name="Salad",
            description="Fresh salad",
            ingredients_json=[{"name": "Lettuce", "amount": "1 head"}],
            instructions="1. Wash and chop lettuce",
        )
        recipe = db.get_recipe(recipe_id)
        assert recipe is not None
        assert recipe["name"] == "Salad"

    def test_get_nonexistent(self, db):
        assert db.get_recipe(999) is None


class TestMealPlan:
    def test_add_and_get(self, db):
        recipe_id = db.add_recipe(
            name="Tacos",
            description="Tasty tacos",
            ingredients_json=[],
            instructions="Make tacos",
        )
        plan_id = db.add_to_meal_plan(recipe_id, "2026-03-15", "dinner")
        assert plan_id == 1
        plans = db.get_meal_plan()
        assert len(plans) == 1
        assert plans[0]["recipe_name"] == "Tacos"
        assert plans[0]["meal_slot"] == "dinner"

    def test_date_range_filter(self, db):
        recipe_id = db.add_recipe(
            name="Soup",
            description="Warm soup",
            ingredients_json=[],
            instructions="Make soup",
        )
        db.add_to_meal_plan(recipe_id, "2026-03-10", "lunch")
        db.add_to_meal_plan(recipe_id, "2026-03-15", "dinner")
        db.add_to_meal_plan(recipe_id, "2026-03-20", "dinner")

        plans = db.get_meal_plan("2026-03-14", "2026-03-16")
        assert len(plans) == 1

    def test_update_status(self, db):
        recipe_id = db.add_recipe(
            name="Rice",
            description="Plain rice",
            ingredients_json=[],
            instructions="Cook rice",
        )
        plan_id = db.add_to_meal_plan(recipe_id, "2026-03-15")
        db.update_meal_plan_status(plan_id, "cooked")
        plans = db.get_meal_plan()
        assert plans[0]["status"] == "cooked"


class TestPhotoUploads:
    def test_add_upload(self, db):
        upload_id = db.add_photo_upload("fridge.jpg", ["milk", "eggs", "butter"])
        assert upload_id == 1
