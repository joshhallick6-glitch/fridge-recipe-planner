import json
from unittest.mock import MagicMock, patch

from services.recipe_service import RecipeService
from services.vision_service import VisionService


class TestVisionService:
    def test_allowed_file(self):
        service = VisionService.__new__(VisionService)
        assert service.allowed_file("photo.jpg") is True
        assert service.allowed_file("photo.png") is True
        assert service.allowed_file("photo.webp") is True
        assert service.allowed_file("photo.gif") is True
        assert service.allowed_file("document.pdf") is False
        assert service.allowed_file("noext") is False

    def test_get_media_type(self):
        service = VisionService.__new__(VisionService)
        assert service._get_media_type(".png") == "image/png"
        assert service._get_media_type(".jpg") == "image/jpeg"
        assert service._get_media_type(".jpeg") == "image/jpeg"
        assert service._get_media_type(".webp") == "image/webp"
        assert service._get_media_type(".unknown") == "image/jpeg"

    def test_parse_response_json(self):
        service = VisionService.__new__(VisionService)
        data = [{"name": "Milk", "quantity": 1, "unit": "gallon", "category": "dairy"}]
        result = service._parse_response(json.dumps(data))
        assert result == data

    def test_parse_response_markdown_fenced(self):
        service = VisionService.__new__(VisionService)
        data = [{"name": "Eggs", "quantity": 12, "unit": "count", "category": "dairy"}]
        text = f"```json\n{json.dumps(data)}\n```"
        result = service._parse_response(text)
        assert result == data

    def test_parse_response_invalid(self):
        service = VisionService.__new__(VisionService)
        result = service._parse_response("not json at all")
        assert result == []


class TestRecipeService:
    def test_parse_response_json(self):
        service = RecipeService.__new__(RecipeService)
        data = [{"name": "Pasta", "servings": 4}]
        result = service._parse_response(json.dumps(data))
        assert result == data

    def test_parse_response_markdown_fenced(self):
        service = RecipeService.__new__(RecipeService)
        data = [{"name": "Salad", "servings": 2}]
        text = f"```json\n{json.dumps(data)}\n```"
        result = service._parse_response(text)
        assert result == data

    def test_parse_response_invalid(self):
        service = RecipeService.__new__(RecipeService)
        result = service._parse_response("not json")
        assert result == []

    @patch("services.recipe_service.anthropic")
    def test_generate_weekly_recipes(self, mock_anthropic):
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client

        recipes = [
            {
                "name": "Test Recipe",
                "description": "A test",
                "ingredients": [{"name": "Test", "amount": "1"}],
                "instructions": "1. Test",
                "servings": 4,
                "prep_time": 5,
                "cook_time": 10,
            }
        ]
        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=json.dumps(recipes))]
        mock_client.messages.create.return_value = mock_message

        service = RecipeService()
        result = service.generate_weekly_recipes(
            [{"name": "Test Ingredient", "quantity": 1, "unit": "count"}],
            num_recipes=1,
        )
        assert len(result) == 1
        assert result[0]["name"] == "Test Recipe"
