"""The contract: what one valid training log entry looks like.

Pydantic uses this class twice:
  1. It is turned into a JSON schema that tells Claude which fields to fill in.
  2. It checks the reply. The API guarantees the *shape* (field names, types, allowed run types).
     Our own rules below (ranges, pace limits) are checked here, on your computer."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Literal = "must be exactly one of these". Names follow the categories in the coach's plan.
RunType = Literal[
    "easy", "medium_long", "long", "progression", "threshold", "vo2_cv",
    "repetition", "pre_meet", "race", "cross_training", "off", "unknown",
]


class TrainingEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")  # reject fields we didn't ask for

    # "X | None" lets Claude say "the note doesn't tell me" instead of inventing a value.
    distance_mi: float | None = Field(ge=0, le=40, description="Total miles for the day. null if not stated.")
    avg_pace: str | None = Field(description="Average pace per mile as M:SS. null if only splits or a race time are given.")
    splits: list[str] = Field(description="Rep times, segment paces or race finish time, as written. Empty if none.")
    run_type: RunType
    rpe: int | None = Field(ge=0, le=10, description="Effort 0-10, only if a number is stated. Never guess from feelings.")
    recovery: list[str] = Field(description="Recovery done, e.g. Normatec, ice bath, stretching. Empty if none.")
    notes: str = Field(description="Everything else worth keeping: feelings, soreness, sleep, weather. Empty string if none.")
    ambiguities: list[str] = Field(description="Anything unclear or contradictory that a human should check. Empty if none.")

    @field_validator("avg_pace")
    @classmethod
    def pace_must_be_realistic(cls, pace: str | None) -> str | None:
        if pace is None:
            return None
        match = re.fullmatch(r"(\d{1,2}):([0-5]\d)", pace)
        if not match:
            raise ValueError(f"pace must look like 6:50, got {pace!r}")
        seconds = int(match[1]) * 60 + int(match[2])
        # Catches the most likely mix-up: a 1k split (3:03) or a 5k time (14:54) stored as a mile pace.
        if not 4 * 60 <= seconds <= 12 * 60:
            raise ValueError(f"{pace} per mile is not a realistic average pace; is it a split or a race time?")
        return pace

    @model_validator(mode="after")
    def off_day_has_no_miles(self):
        if self.run_type == "off" and self.distance_mi:
            raise ValueError("an off day cannot have miles")
        return self
