from typing import List
import httpx
from fastapi import HTTPException, status
from app.core.config import get_settings


class HuggingFaceInferenceClient:
    """Lightweight async client for Hugging Face Inference API (no local weights)."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = "https://router.huggingface.co/hf-inference"

    def _headers(self) -> dict:
        if not self.settings.HUGGINGFACE_API_TOKEN:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="HUGGINGFACE_API_TOKEN is not configured.",
            )
        return {"Authorization": f"Bearer {self.settings.HUGGINGFACE_API_TOKEN}"}

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate dense embeddings via configured hosted provider (Gemini or Hugging Face)."""
        if not texts:
            return []
        if self.settings.INFERENCE_PROVIDER == "gemini":
            return await self._gemini_embed(texts)
        url = f"{self.base_url}/models/{self.settings.HF_EMBEDDING_MODEL}/pipeline/feature-extraction"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                url,
                headers=self._headers(),
                json={"inputs": texts, "options": {"wait_for_model": True}},
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Hugging Face embedding error ({resp.status_code}): {resp.text[:300]}",
            )
        data = resp.json()
        # Normalize nested token-level outputs if returned
        embeddings: List[List[float]] = []
        for item in data:
            if item and isinstance(item[0], list):
                # Mean pooling over tokens
                dim = len(item[0])
                pooled = [sum(tok[i] for tok in item) / len(item) for i in range(dim)]
                embeddings.append(pooled)
            else:
                embeddings.append(item)
        return embeddings

    async def generate_text(self, prompt: str, max_new_tokens: int = 768, temperature: float = 0.2) -> str:
        """Generate text via configured hosted provider (Gemini or Hugging Face)."""
        if self.settings.INFERENCE_PROVIDER == "gemini":
            return await self._gemini_generate(prompt, max_new_tokens, temperature)
        url = f"{self.base_url}/models/{self.settings.HF_LLM_MODEL}"
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                url,
                headers=self._headers(),
                json={
                    "inputs": prompt,
                    "parameters": {
                        "max_new_tokens": max_new_tokens,
                        "temperature": temperature,
                        "return_full_text": False,
                    },
                    "options": {"wait_for_model": True},
                },
            )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Hugging Face generation error ({resp.status_code}): {resp.text[:300]}",
            )
        data = resp.json()
        if isinstance(data, list) and data:
            return data[0].get("generated_text", "").strip()
        if isinstance(data, dict):
            return data.get("generated_text", "").strip()
        return str(data)

    async def _gemini_embed(self, texts: List[str]) -> List[List[float]]:
        if not self.settings.GEMINI_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GEMINI_API_KEY is not configured.",
            )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.GEMINI_EMBEDDING_MODEL}:batchEmbedContents?key={self.settings.GEMINI_API_KEY}"
        requests_payload = [
            {
                "model": f"models/{self.settings.GEMINI_EMBEDDING_MODEL}",
                "content": {"parts": [{"text": t}]},
                "outputDimensionality": self.settings.HF_EMBEDDING_DIM,
            }
            for t in texts
        ]
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json={"requests": requests_payload})
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini embedding error ({resp.status_code}): {resp.text[:300]}",
            )
        return [e["values"] for e in resp.json().get("embeddings", [])]

    async def _gemini_generate(self, prompt: str, max_new_tokens: int, temperature: float) -> str:
        if not self.settings.GEMINI_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GEMINI_API_KEY is not configured.",
            )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.GEMINI_LLM_MODEL}:generateContent?key={self.settings.GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_new_tokens, "temperature": temperature},
        }
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, json=payload)
        if resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini generation error ({resp.status_code}): {resp.text[:300]}",
            )
        candidates = resp.json().get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts).strip()
