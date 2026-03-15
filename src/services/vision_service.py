import base64
import json
from pathlib import Path

import anthropic


class VisionService:
    ALLOWED_EXTENSIONS: frozenset[str] = frozenset({"png", "jpg", "jpeg", "webp", "gif"})

    def __init__(self, api_key: str | None = None):
        self.client = anthropic.Anthropic(api_key=api_key)

    def allowed_file(self, filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in self.ALLOWED_EXTENSIONS

    def identify_ingredients(self, image_path: str) -> list[dict]:
        """Send an image to Claude Vision and get a list of identified ingredients."""
        path = Path(image_path)
        media_type = self._get_media_type(path.suffix)
        image_data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")

        message = self.client.messages.create(
            model="claude-sonnet-4-5-20250514",
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                "Look at this image of a fridge or food items. "
                                "Identify all visible food ingredients. "
                                "Return a JSON array of objects, each with: "
                                '"name" (string), "quantity" (number, estimate), '
                                '"unit" (string like count/lb/oz/gallon/cup), '
                                '"category" (one of: produce, dairy, meat, seafood, '
                                "grains, condiments, frozen, beverages, other). "
                                "Return ONLY the JSON array, no other text."
                            ),
                        },
                    ],
                }
            ],
        )

        return self._parse_response(message.content[0].text)

    def _get_media_type(self, suffix: str) -> str:
        types = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".gif": "image/gif",
        }
        return types.get(suffix.lower(), "image/jpeg")

    def _parse_response(self, text: str) -> list[dict]:
        """Parse Claude's response, extracting JSON from possible markdown fences."""
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            # Remove first line (```json) and last line (```)
            lines = [line for line in lines[1:] if line.strip() != "```"]
            cleaned = "\n".join(lines)
        try:
            result = json.loads(cleaned)
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass
        return []
