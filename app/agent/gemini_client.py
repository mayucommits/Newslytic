import os
from typing import TypeVar

from google import genai
from google.genai import errors, types
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


MODEL = "gemini-3.8-flash"
ModelT = TypeVar("ModelT", bound=BaseModel)


class GeminiAuthenticationError(RuntimeError):
    pass


def create_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required.")
    return genai.Client(api_key=api_key)


def generate_structured_response(
    client: genai.Client,
    *,
    instructions: str,
    prompt: str,
    response_schema: type[ModelT],
    temperature: float,
) -> ModelT:
    try:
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
