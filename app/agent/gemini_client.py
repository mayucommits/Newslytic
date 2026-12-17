import os
import time
from typing import TypeVar

from google import genai
from google.genai import errors, types
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


MODEL = "gemini-3.8-flash"
# Gemini free tier permits five requests per minute. Keep a small buffer above
# 12 seconds so a normal daily run remains below that rolling-window limit.
DEFAULT_MIN_REQUEST_INTERVAL_SECONDS = 13.0
ModelT = TypeVar("ModelT", bound=BaseModel)
_last_request_at = 0.0


class GeminiAuthenticationError(RuntimeError):
    pass


def create_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required.")
    return genai.Client(api_key=api_key)


def _wait_for_rate_limit() -> None:
    global _last_request_at
    raw_interval = os.getenv(
        "GEMINI_MIN_REQUEST_INTERVAL_SECONDS",
        str(DEFAULT_MIN_REQUEST_INTERVAL_SECONDS),
    )
    try:
        interval = float(raw_interval)
    except ValueError as error:
        raise RuntimeError("GEMINI_MIN_REQUEST_INTERVAL_SECONDS must be a number") from error
    if interval < 0:
        raise RuntimeError("GEMINI_MIN_REQUEST_INTERVAL_SECONDS must not be negative")

    remaining = interval - (time.monotonic() - _last_request_at)
    if remaining > 0:
        time.sleep(remaining)
    _last_request_at = time.monotonic()


def generate_structured_response(
    client: genai.Client,
    *,
    instructions: str,
    prompt: str,
    response_schema: type[ModelT],
    temperature: float,
) -> ModelT:
    try:
        _wait_for_rate_limit()
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                temperature=temperature,
                response_mime_type="application/json",
                response_schema=response_schema,
            ),
        )
    except errors.ClientError as error:
        message = str(error).lower()
        if error.code in (401, 403) or (
            error.code == 400 and "api key" in message
        ):
            raise GeminiAuthenticationError(
                "Gemini rejected GEMINI_API_KEY; verify the key in .env."
            ) from error
        raise

    if isinstance(response.parsed, response_schema):
        return response.parsed
    if response.parsed is not None:
        return response_schema.model_validate(response.parsed)
    raise ValueError("Gemini returned no structured response.")
