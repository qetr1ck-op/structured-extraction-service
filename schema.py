from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Subject = Literal["math", "ukrainian", "english", "reading", "science", "art", "pe", "other"]
Kind = Literal["lesson", "homework", "game", "break", "other"]
DifficultyCategory = Literal["attention", "understanding", "motivation", "behavior", "homework", "other"]
Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


class Activity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: Subject
    kind: Kind
    description: str = Field(description="What was done, up to 15 words, in Ukrainian.")


class Difficulty(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: DifficultyCategory
    description: str = Field(description="What went wrong, up to 15 words, in Ukrainian.")


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: str | None = Field(description="ISO date YYYY-MM-DD, only if day and month are stated. Otherwise null.")
    weekday: Weekday | None = Field(description="Only if the weekday is stated in the text. Otherwise null.")
    situation: str = Field(description="General context of the day, up to 20 words, in Ukrainian.")
    activities: list[Activity]
    successes: list[str]
    difficulties: list[Difficulty]
    engagement: Literal["low", "medium", "high"]

    @field_validator("date")
    @classmethod
    def valid_iso_date(cls, v: str | None) -> str | None:
        if v is not None:
            date.fromisoformat(v)
        return v
