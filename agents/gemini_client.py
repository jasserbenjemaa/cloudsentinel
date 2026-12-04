"""Gemini Flash API Client for CloudSentinel agents."""

import asyncio
import itertools
import json
import os
import threading
import urllib.error
import urllib.request
from typing import List, Optional


def _load_env_file():
    """Lightweight built-in .env loader (zero external dependencies)."""
    # Look in project root (parent of agents/) or current working directory
    candidates = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env")),
        os.path.abspath(os.path.join(os.getcwd(), ".env"))
    ]
    for env_path in candidates:
        if os.path.exists(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, val = line.split("=", 1)
                            key = key.strip()
                            val = val.strip().strip('"').strip("'")
                            if key not in os.environ:
                                os.environ[key] = val
                break
            except Exception:
                pass


# Load .env automatically upon module import
_load_env_file()

PREFERRED_MODELS = [
    os.getenv("GEMINI_PRIMARY_MODEL", "gemini-3-flash-preview"),
    os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash"),
    "gemini-3.8-flash"
]

_KEY_ENV_NAMES = [
    "GEMINI_API_KEY_AMIR",
    "GEMINI_API_KEY_YASSIN",
    "GEMINI_API_KEY_JASSER",
    "GEMINI_API_KEY_MANAR",
    "GEMINI_API_KEY",
]
_key_lock = threading.Lock()
_key_counter = itertools.count()


def _get_ordered_api_keys(explicit_key: Optional[str] = None) -> List[str]:
    """Return deduplicated API keys rotated across concurrent callers."""
    if explicit_key:
        return [explicit_key]
    keys = []
    for name in _KEY_ENV_NAMES:
        val = os.getenv(name)
        if val and val not in keys:
            keys.append(val)
    if not keys:
        return []
    with _key_lock:
        offset = next(_key_counter) % len(keys)
    return keys[offset:] + keys[:offset]


def call_gemini_sync(
    prompt: str,
    system_instruction: str = "",
    api_key: Optional[str] = None,
    timeout_s: float = 15.0
) -> str:
    """Synchronous HTTP call to Gemini Flash generateContent endpoint with multi-key rotation."""
    keys = _get_ordered_api_keys(api_key)
    if not keys:
        raise ValueError("GEMINI_API_KEY is missing. Please set it in your .env file or environment.")

    full_prompt = f"{system_instruction}\n\nTask: {prompt}" if system_instruction else prompt
    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}]
    }
    data_bytes = json.dumps(payload).encode("utf-8")

    # Try rotated API keys and preferred models
    for key in keys:
        for model in PREFERRED_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            req = urllib.request.Request(
                url,
                data=data_bytes,
                headers={"Content-Type": "application/json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception:
                continue

    raise RuntimeError("All Gemini Flash endpoints/keys timed out or were unavailable.")


async def call_gemini_async(
    prompt: str,
    system_instruction: str = "",
    api_key: Optional[str] = None,
    timeout_s: float = 15.0
) -> str:
    """Asynchronous non-blocking call wrapping the HTTP request in asyncio.to_thread."""
    return await asyncio.to_thread(
        call_gemini_sync,
        prompt=prompt,
        system_instruction=system_instruction,
        api_key=api_key,
        timeout_s=timeout_s
    )


def embed_texts_sync(
    texts: List[str],
    task_types: Optional[List[str]] = None,
    api_key: Optional[str] = None,
    timeout_s: float = 15.0
) -> List[List[float]]:
    """Generate Gemini text embeddings for a batch of inputs."""
    if not texts:
        return []
    if task_types is None:
        task_types = ["SEMANTIC_SIMILARITY"] * len(texts)
    if len(task_types) != len(texts):
        raise ValueError("task_types must contain one entry for each text.")

    keys = _get_ordered_api_keys(api_key)
    if not keys:
        raise ValueError("GEMINI_API_KEY is missing. Please set it in your .env file or environment.")

    model = "gemini-embedding-001"
    payload = {
        "requests": [
            {
                "model": f"models/{model}",
                "content": {"parts": [{"text": text}]},
                "taskType": task_type
            }
            for text, task_type in zip(texts, task_types)
        ]
    }
    data_bytes = json.dumps(payload).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents"
    last_error = None

    for key in keys:
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (401, 403, 429):
                raise RuntimeError(
                    f"Gemini embedding API returned HTTP {e.code}: {e.reason}"
                ) from e
            last_error = e
            continue
        except urllib.error.URLError as e:
            raise RuntimeError(f"Gemini embedding request failed: {e}") from e
        break
    else:
        raise RuntimeError(
            f"Gemini embedding request failed for {len(keys)} configured API key(s): {last_error}"
        ) from last_error

    embeddings = data.get("embeddings")
    if not isinstance(embeddings, list) or len(embeddings) != len(texts):
        raise RuntimeError("Gemini embedding API returned an unexpected number of embeddings.")

    vectors = []
    for embedding in embeddings:
        values = embedding.get("values") if isinstance(embedding, dict) else None
        if not isinstance(values, list) or not values:
            raise RuntimeError("Gemini embedding API returned an invalid embedding vector.")
        vectors.append([float(value) for value in values])
    return vectors


async def embed_texts_async(
    texts: List[str],
    task_types: Optional[List[str]] = None,
    api_key: Optional[str] = None,
    timeout_s: float = 15.0
) -> List[List[float]]:
    """Generate text embeddings without blocking the asyncio event loop."""
    return await asyncio.to_thread(
        embed_texts_sync,
        texts=texts,
        task_types=task_types,
        api_key=api_key,
        timeout_s=timeout_s
    )
