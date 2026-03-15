import json

import anthropic


class RecipeService:
    def __init__(self, api_key: str | None = None):
        self.client = anthropic.Anthropic(api_key=api_key)

    def generate_weekly_recipes(self, ingredients: list[dict], num_recipes: int = 7) -> list[dict]:
        """Generate recipe suggestions based on available ingredients."""
        ingredient_list = "\n".join(
            f"- {ing['name']}: {ing['quantity']} {ing['unit']}" for ing in ingredients
        )

        message = self.client.messages.create(
            model="claude-sonnet-4-5-20250514",
            max_tokens=4096,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"I have these ingredients available:\n{ingredient_list}\n\n"
                        f"Generate {num_recipes} recipe suggestions that use these ingredients. "
                        "Try to use as many of the available ingredients as possible "
                        "across all recipes. "
                        "Return a JSON array of recipe objects, each with:\n"
                        '- "name": string\n'
                        '- "description": string (1-2 sentences)\n'
                        '- "ingredients": array of {"name": string, "amount": string}\n'
                        '- "instructions": string (numbered steps)\n'
                        '- "servings": number\n'
                        '- "prep_time": number (minutes)\n'
                        '- "cook_time": number (minutes)\n\n'
                        "Return ONLY the JSON array, no other text."
                    ),
                }
            ],
        )

        return self._parse_response(message.content[0].text)

    def _parse_response(self, text: str) -> list[dict]:
        """Parse Claude's response, extracting JSON from possible markdown fences."""
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            lines = [line for line in lines[1:] if line.strip() != "```"]
            cleaned = "\n".join(lines)
        try:
            result = json.loads(cleaned)
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass
        return []
