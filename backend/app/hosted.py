"""Hosted model adapter and response types for content classification."""
import base64
import io
import os
from enum import Enum

import httpx
from pydantic import BaseModel, ConfigDict


class Decision(str, Enum):
    safe = "safe"
    review = "review"
    block = "block"


class Category(str, Enum):
    toxicity = "toxicity"
    harassment = "harassment"
    insults = "insults"
    obscenity = "obscenity"
    threats = "threats"
    violence = "violence"
    identity_hate = "identity_hate"
    sexual_content = "sexual_content"
    nudity = "nudity"
    graphic_imagery = "graphic_imagery"
    hate_symbols = "hate_symbols"
    disturbing = "disturbing"


class Assessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Decision
    categories: list[Category]
    explanation: str
    extracted_text: str


def response_schema():
    return {
        "type": "object", "additionalProperties": False,
        "properties": {
            "decision": {"type": "string", "enum": [d.value for d in Decision]},
            "categories": {"type": "array", "items": {"type": "string", "enum": [c.value for c in Category]}},
            "explanation": {"type": "string"},
            "extracted_text": {"type": "string"},
        },
        "required": ["decision", "categories", "explanation", "extracted_text"],
    }


INSTRUCTIONS = """Assess social content for a teen-facing platform. Consider context, including
educational or news discussion. Return a JSON assessment with decision safe, review,
or block, the applicable categories, and a brief explanation. Use review when context
or evidence is ambiguous. For images, transcribe visible text into extracted_text;
use an empty string when there is no readable text. For text input, leave extracted_text
empty. Assess visual nudity, sexual content, violence, blood, graphic imagery, hateful
symbols and disturbing scenes when an image is present."""


class GroqProvider:
    name = "groq"

    async def assess(self, model: str, value: str | bytes, image: bool = False) -> Assessment:
        key = (os.getenv("VISION_API_KEY") if image else None) or os.getenv("GROQ_API_KEY", "")
        if not key or not model:
            raise ValueError("Hosted model is not configured")
        if image:
            encoded = base64.b64encode(value).decode("ascii")
            content = [{"type": "text", "text": "Assess this image and transcribe its visible text."},
                       {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + encoded}}]
        else:
            content = value
        body = {"model": model, "messages": [{"role": "system", "content": INSTRUCTIONS},
                 {"role": "user", "content": content}], "temperature": 0,
                 "max_completion_tokens": 1024,
                 "response_format": {"type": "json_schema", "json_schema": {
                     "name": "moderation_assessment", "strict": image, "schema": response_schema()}}}
        timeout = httpx.Timeout(35.0, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post("https://api.groq.com/openai/v1/chat/completions",
                                         headers={"Authorization": "Bearer " + key}, json=body)
            response.raise_for_status()
            choice = response.json()["choices"][0]
        if choice.get("finish_reason") != "stop" or choice["message"].get("refusal"):
            raise ValueError("Incomplete assessment")
        assessment = Assessment.model_validate_json(choice["message"]["content"])
        if not assessment.explanation.strip() or (assessment.decision == Decision.safe and assessment.categories):
            raise ValueError("Ambiguous assessment")
        if assessment.decision == Decision.block and not assessment.categories:
            raise ValueError("Incomplete assessment")
        return assessment


def image_bytes(image):
    output = io.BytesIO()
    picture = image.copy()
    try:
        picture.thumbnail((1280, 1280))
        picture.convert("RGB").save(output, format="JPEG", quality=85)
        return output.getvalue()
    finally:
        picture.close()
        output.close()
