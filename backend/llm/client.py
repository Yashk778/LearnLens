
import os
import time

from dotenv import load_dotenv
from google import genai
from openai import OpenAI

load_dotenv()

GEMINI_API_KEY = os.getenv("LLM_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")

gemini_client = (
    genai.Client(api_key=GEMINI_API_KEY)
    if GEMINI_API_KEY
    else None
)

openrouter_client = (
    OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
    )
    if OPENROUTER_API_KEY
    else None
)


def _validate_response(text: str | None, provider: str) -> str:
    """Reject empty or clearly invalid provider responses."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{provider} returned an empty response.")

    text = text.strip()

    # Reject the invalid sentinel seen in the LearnLens logs.
    if text.casefold() in {
        "user safety: safe",
        "user safety: unsafe",
    }:
        raise ValueError(
            f"{provider} returned a safety sentinel instead of content."
        )

    return text


def generate_text(prompt: str) -> str:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    errors = []

    # PRIMARY: GEMINI
    if gemini_client:
        try:
            response = gemini_client.models.generate_content(
                model="gemini-3.1-flash-lite",
                contents=prompt,
            )

            return _validate_response(
                response.text,
                "Gemini",
            )

        except Exception as error:
            errors.append(f"Gemini: {error}")
            print(f"Gemini failed. Trying OpenRouter: {error}")

    # FALLBACK: OPENROUTER
    if openrouter_client:
        for attempt in range(2):
            try:
                response = openrouter_client.chat.completions.create(
                    model=OPENROUTER_MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    timeout=30,
                )

                content = response.choices[0].message.content

                return _validate_response(
                    content,
                    "OpenRouter",
                )

            except Exception as error:
                errors.append(f"OpenRouter attempt {attempt + 1}: {error}")
                print(
                    f"OpenRouter attempt {attempt + 1} failed: {error}"
                )

                # Retry once for a transient provider failure.
                if attempt == 0:
                    time.sleep(1)

    details = " | ".join(errors)

    raise RuntimeError(
        "All configured LLM providers failed. "
        "Please retry shortly. "
        f"Details: {details}"
    )
