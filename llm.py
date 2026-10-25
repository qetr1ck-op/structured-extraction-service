import os
import time

from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from schema import Report

RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {"name": "report", "schema": Report.model_json_schema(), "strict": True},
}


class Model:
    """One interface for any OpenAI-compatible endpoint (OpenRouter, Ollama)."""

    def __init__(self, cfg: dict, timeout: float, max_retries: int):
        self.name = cfg["name"]
        self.price_in, self.price_out = cfg["price_per_1m"]
        key = os.getenv(cfg["api_key_env"]) if cfg["api_key_env"] else "ollama"
        self.available = bool(key)
        self.client = OpenAI(base_url=cfg["base_url"], api_key=key or "missing", timeout=timeout, max_retries=max_retries)

    def extract(self, system: str, text: str, sampling: dict) -> dict:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": text}]
        out = {"status": "failed", "report": None, "error": None, "raw": "", "seconds": 0.0,
               "input_tokens": 0, "output_tokens": 0}
        # first try, then one repair attempt with the validation error
        for attempt in range(2):
            start = time.perf_counter()
            try:
                r = self.client.chat.completions.create(
                    model=self.name, messages=messages, response_format=RESPONSE_FORMAT, **sampling)
            except OpenAIError as e:
                out["seconds"] += time.perf_counter() - start
                out["error"] = f"{type(e).__name__}: {e}"
                return out
            out["seconds"] += time.perf_counter() - start
            if r.usage:
                out["input_tokens"] += r.usage.prompt_tokens
                out["output_tokens"] += r.usage.completion_tokens
            raw = r.choices[0].message.content or ""
            out["raw"] = raw
            try:
                out["report"] = Report.model_validate_json(raw).model_dump()
                out["status"] = "ok" if attempt == 0 else "repaired"
                out["error"] = None
                return out
            except ValidationError as e:
                out["error"] = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
                messages += [
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": f"The JSON is invalid ({out['error']}). Return the corrected JSON only."},
                ]
        return out

    def cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.price_in + output_tokens * self.price_out) / 1_000_000
