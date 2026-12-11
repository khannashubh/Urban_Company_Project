"""Load API keys from the project-root .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

FREEMODEL_KEY_VARS = (
    "FREEMODEL_API_KEY",
    "Free_Model_API_Key",
    "FREE_MODEL_API_KEY",
    "FREEMODEL_KEY",
)

MISTRAL_KEY_VARS = (
    "MISTRAL_API_KEY",
    "Misral_API_Key",  # common misspelling - accepted so the key still works
    "Mistral_API_Key",
    "MISRAL_API_KEY",
    "MISTRAL_KEY",
)

GROQ_KEY_VARS = (
    "GROQ_API_KEY",
    "Groq_API_Key",
    "GROQ_KEY",
)


def load_env():
    load_dotenv(ROOT / ".env")


def free_model_key():
    """Return the FreeModel key from any of the supported env var names."""
    for name in FREEMODEL_KEY_VARS:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None


def mistral_key():
    """Return the Mistral key from any of the supported env var names."""
    for name in MISTRAL_KEY_VARS:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None


def groq_key():
    """Return the Groq key from any of the supported env var names."""
    for name in GROQ_KEY_VARS:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None
