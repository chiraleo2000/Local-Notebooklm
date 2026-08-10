from __future__ import annotations

from typing import Any

import httpx

from app.config import settings
from app.gpu_lock import gpu_lock


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    out: list[list[float]] = []
    with httpx.Client(timeout=120.0) as client:
        for i in range(0, len(texts), settings.embed_batch_size):
            batch = texts[i : i + settings.embed_batch_size]
            r = client.post(
                f"{settings.embed_base_url}/embeddings",
                headers={"Authorization": f"Bearer {settings.embed_api_key}"},
                json={"model": settings.embed_model, "input": batch},
            )
            r.raise_for_status()
            data = r.json()["data"]
            data = sorted(data, key=lambda d: d["index"])
            out.extend([d["embedding"] for d in data])
    return out


def chat_completion_stream(messages: list[dict[str, str]]):
    with gpu_lock():
        with httpx.Client(timeout=None) as client:
            with client.stream(
                "POST",
                f"{settings.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "stream": True,
                    "temperature": 0.3,
                },
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    if line.startswith("data: "):
                        payload = line[6:]
                        if payload.strip() == "[DONE]":
                            break
                        yield payload


def chat_completion(messages: list[dict[str, str]]) -> str:
    with gpu_lock():
        with httpx.Client(timeout=180.0) as client:
            r = client.post(
                f"{settings.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "stream": False,
                    "temperature": 0.3,
                },
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]


def tts_speak(text: str, outfile: str, voice: str = "af_heart") -> str:
    with httpx.Client(timeout=300.0) as client:
        r = client.post(
            f"{settings.speaches_base_url}/audio/speech",
            headers={"Authorization": "Bearer local"},
            json={"model": "speaches-ai/Kokoro-82M-v1.0-ONNX", "input": text, "voice": voice},
        )
        r.raise_for_status()
        with open(outfile, "wb") as f:
            f.write(r.content)
    return outfile


def crawl_url(url: str) -> str:
    with httpx.Client(timeout=180.0) as client:
        # Crawl4AI HTTP API varies; try common endpoint then fallback to fetch
        try:
            r = client.post(
                f"{settings.crawl4ai_url}/crawl",
                json={"urls": [url], "priority": 10},
            )
            if r.status_code < 400:
                data = r.json()
                if isinstance(data, dict):
                    results = data.get("results") or data.get("data") or []
                    if results:
                        item = results[0]
                        return item.get("markdown") or item.get("cleaned_html") or str(item)
        except Exception:
            pass
        r = client.get(url)
        r.raise_for_status()
        return r.text


def searx_search(query: str, limit: int = 5) -> list[dict[str, Any]]:
    with httpx.Client(timeout=60.0) as client:
        r = client.get(
            f"{settings.searxng_url}/search",
            params={"q": query, "format": "json"},
        )
        r.raise_for_status()
        results = r.json().get("results", [])[:limit]
        return results
