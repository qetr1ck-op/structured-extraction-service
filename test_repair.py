"""Offline check of the validation and repair path. Run: python test_repair.py"""
import json
from types import SimpleNamespace

from llm import Model

VALID = json.dumps({"date": None, "weekday": None, "situation": "ok", "activities": [], "successes": [],
                    "difficulties": [], "engagement": "medium"})
INVALID = json.dumps({"date": "not-a-date", "weekday": None, "situation": "x", "activities": [],
                      "successes": [], "difficulties": [], "engagement": "medium"})


def fake_model(answers: list[str]) -> Model:
    model = Model({"name": "fake", "base_url": "http://localhost:1/v1", "api_key_env": "", "price_per_1m": [0, 0]}, 1, 0)
    replies = iter(answers)

    def create(**kwargs):
        content = next(replies)
        return SimpleNamespace(usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
                               choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    model.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return model


def run(answers: list[str]) -> dict:
    return fake_model(answers).extract("system", "text", {"temperature": 0})


assert run([VALID])["status"] == "ok"
repaired = run([INVALID, VALID])
assert repaired["status"] == "repaired" and repaired["report"] is not None
failed = run([INVALID, INVALID])
assert failed["status"] == "failed" and failed["report"] is None and "date" in failed["error"]
assert run(["not json at all", VALID])["status"] == "repaired"
print("ok: valid, repaired, failed, non-JSON all handled")
