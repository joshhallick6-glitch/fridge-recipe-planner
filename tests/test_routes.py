import json
from unittest.mock import MagicMock, patch


class TestIndex:
    def test_index_page(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert b"Fridge Recipe Planner" in response.data


class TestIngredientRoutes:
    def test_get_ingredients_page(self, client):
        response = client.get("/ingredients")
        assert response.status_code == 200
        assert b"My Ingredients" in response.data

    def test_add_ingredient(self, client, app):
        response = client.post(
            "/ingredients",
            data={
                "name": "Chicken",
                "quantity": "2",
                "unit": "lb",
                "category": "meat",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Added Chicken" in response.data

        db = app.config["db"]
        ingredients = db.get_ingredients()
        assert len(ingredients) == 1
        assert ingredients[0]["name"] == "Chicken"

    def test_add_ingredient_empty_name(self, client):
        response = client.post(
            "/ingredients",
            data={"name": "", "quantity": "1"},
            follow_redirects=True,
        )
        assert b"Ingredient name is required" in response.data

    def test_delete_ingredient(self, client, app):
        db = app.config["db"]
        row_id = db.add_ingredient("Milk")
        response = client.post(
            f"/ingredients/{row_id}/delete",
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Ingredient removed" in response.data

    def test_edit_ingredient(self, client, app):
        db = app.config["db"]
        row_id = db.add_ingredient("Butter", quantity=1)
        response = client.post(
            f"/ingredients/{row_id}/edit",
            data={"name": "Butter", "quantity": "3", "unit": "sticks", "category": "dairy"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Updated Butter" in response.data

    def test_api_ingredients(self, client, app):
        db = app.config["db"]
        db.add_ingredient("Eggs", quantity=12, unit="count")
        response = client.get("/api/ingredients")
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data) == 1
        assert data[0]["name"] == "Eggs"


class TestUploadRoutes:
    def test_upload_page(self, client):
        response = client.get("/upload")
        assert response.status_code == 200
        assert b"Upload Fridge Photo" in response.data

    def test_upload_no_file(self, client):
        response = client.post("/upload", follow_redirects=True)
        assert b"No file selected" in response.data

    @patch("routes.vision.VisionService")
    def test_upload_with_image(self, mock_service_cls, client, app):
        mock_service = MagicMock()
        mock_service.allowed_file.return_value = True
        mock_service.identify_ingredients.return_value = [
            {"name": "Milk", "quantity": 1, "unit": "gallon", "category": "dairy"},
            {"name": "Eggs", "quantity": 12, "unit": "count", "category": "dairy"},
        ]
        mock_service_cls.return_value = mock_service

        import io

        data = {"photo": (io.BytesIO(b"fake image data"), "fridge.jpg")}
        response = client.post("/upload", data=data, content_type="multipart/form-data")
        assert response.status_code == 200
        assert b"Confirm Identified Ingredients" in response.data
        assert b"Milk" in response.data


class TestRecipeRoutes:
    def test_recipes_page(self, client):
        response = client.get("/recipes")
        assert response.status_code == 200
        assert b"Recipes" in response.data

    def test_generate_no_ingredients(self, client):
        response = client.post("/recipes/generate", follow_redirects=True)
        assert b"Add some ingredients first" in response.data

    @patch("routes.recipes.RecipeService")
    def test_generate_recipes(self, mock_service_cls, client, app):
        db = app.config["db"]
        db.add_ingredient("Pasta", quantity=1, unit="lb")
        db.add_ingredient("Tomato Sauce", quantity=1, unit="jar")

        mock_service = MagicMock()
        mock_service.generate_weekly_recipes.return_value = [
            {
                "name": "Pasta Marinara",
                "description": "Simple pasta with tomato sauce",
                "ingredients": [{"name": "Pasta", "amount": "1 lb"}],
                "instructions": "1. Boil pasta\n2. Add sauce",
                "servings": 4,
                "prep_time": 5,
                "cook_time": 15,
            }
        ]
        mock_service_cls.return_value = mock_service

        response = client.post(
            "/recipes/generate",
            data={"num_recipes": "3"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Generated 1 new recipes" in response.data

    def test_recipe_detail_not_found(self, client):
        response = client.get("/recipes/999", follow_redirects=True)
        assert b"Recipe not found" in response.data

    def test_recipe_detail(self, client, app):
        db = app.config["db"]
        recipe_id = db.add_recipe(
            name="Test Salad",
            description="A test salad",
            ingredients_json=[{"name": "Lettuce", "amount": "1 head"}],
            instructions="1. Wash lettuce",
        )
        response = client.get(f"/recipes/{recipe_id}")
        assert response.status_code == 200
        assert b"Test Salad" in response.data


class TestMealPlanRoutes:
    def test_meal_plan_page(self, client):
        response = client.get("/meal-plan")
        assert response.status_code == 200
        assert b"Weekly Meal Plan" in response.data

    def test_add_to_plan(self, client, app):
        db = app.config["db"]
        recipe_id = db.add_recipe(
            name="Tacos",
            description="Tasty tacos",
            ingredients_json=[],
            instructions="Make tacos",
        )
        response = client.post(
            "/meal-plan/add",
            data={"recipe_id": str(recipe_id), "planned_date": "2026-03-15", "meal_slot": "dinner"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Added to meal plan" in response.data

    def test_update_plan_status(self, client, app):
        db = app.config["db"]
        recipe_id = db.add_recipe(
            name="Rice",
            description="Plain rice",
            ingredients_json=[],
            instructions="Cook rice",
        )
        plan_id = db.add_to_meal_plan(recipe_id, "2026-03-15")
        response = client.post(
            f"/meal-plan/{plan_id}/update",
            data={"status": "cooked"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"cooked" in response.data
