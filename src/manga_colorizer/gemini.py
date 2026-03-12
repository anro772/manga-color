from __future__ import annotations

import base64
import json
from typing import Any
from urllib import error, request

DEFAULT_MODEL = "gemini-3.1-flash-image-preview"


def build_generate_content_request(
    prompt: str,
    image_bytes: bytes,
    mime_type: str = "image/png",
) -> dict[str, Any]:
    return {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "thinkingConfig": {"thinkingBudget": 4096},
        },
    }


def parse_generated_image(response_json: dict[str, Any]) -> bytes:
    for candidate in response_json.get("candidates", []):
        content = candidate.get("content", {})
        for part in content.get("parts", []):
            inline_data = part.get("inlineData") or part.get("inline_data")
            if not inline_data:
                continue
            mime_type = inline_data.get("mimeType") or inline_data.get("mime_type")
            data = inline_data.get("data")
            if mime_type == "image/png" and data:
                return base64.b64decode(data)
    raise ValueError("Gemini response did not include an image part.")


class GeminiClient:
    def __init__(
        self,
        api_key: str = "",
        model: str = DEFAULT_MODEL,
        timeout_seconds: int = 300,
        urlopen=request.urlopen,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.urlopen = urlopen

    def generate_colored_page(self, image_bytes: bytes, prompt: str, mime_type: str = "image/png") -> bytes:
        payload = build_generate_content_request(prompt=prompt, image_bytes=image_bytes, mime_type=mime_type)
        body = json.dumps(payload).encode("utf-8")

        url = (
            f"https://aiplatform.googleapis.com/v1/publishers/google/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        headers = {"Content-Type": "application/json"}

        api_request = request.Request(
            url, data=body, headers=headers, method="POST",
        )

        try:
            with self.urlopen(api_request, timeout=self.timeout_seconds) as response:
                response_json = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            hint = ""
            if exc.code == 429 and "RESOURCE_EXHAUSTED" in details:
                hint = (
                    " Hint: Image generation has no free tier."
                    " Enable billing or try a different model with --model."
                )
            raise RuntimeError(
                f"Gemini API request failed: {exc.code} {details}{hint}"
            ) from exc
        except error.URLError as exc:
            raise RuntimeError(f"Gemini API request failed: {exc.reason}") from exc

        return parse_generated_image(response_json)
