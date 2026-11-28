"""Load the curated scheme records and compare a saved profile with their criteria."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, StrictBool

LANGUAGES = ("en", "hi", "mr")
CATEGORIES = {"farming", "education", "health", "women", "pension", "housing", "work", "food", "finance", "energy"}


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    district: str | None = Field(default=None, max_length=45)
    age: int | None = Field(default=None, ge=0, le=120)
    woman: StrictBool | None = None
    income: int | None = Field(default=None, ge=0, le=5)
    interests: list[str] = Field(default_factory=list, max_length=10)


def load_catalogue(directory: Path):
    records = []
    for path in sorted(directory.glob("*.json")):
        for record in json.loads(path.read_text(encoding="utf-8-sig")):
            assert set(record["text"]) == set(LANGUAGES), record["id"]
            assert record["category"] in CATEGORIES, record["id"]
            for details in record["text"].values():
                assert set(details) == {"name", "summary", "benefit", "criteria", "apply"}, record["id"]
            records.append(record)
    if not records or len(records) != len({record["id"] for record in records}):
        raise ValueError("The catalogue must contain unique scheme IDs")
    return records


def localize(record, language):
    return {
        "id": record["id"], "scope": record["scope"], "category": record["category"],
        "source": record["source"], "application": record.get("application", record["source"]),
        "checked": record["checked"], **record["text"][language],
        "search_names": [text["name"] for text in record["text"].values()] + record.get("aliases", []),
    }


def recommend(records, profile, language):
    """Suggest relevant programs. Missing facts stay visible as checks to confirm."""
    results = []
    if not set(profile.interests) <= CATEGORIES:
        raise ValueError("Unknown interest")
    for record in records:
        targeting = record.get("profile", {})
        interest = record["category"] in profile.interests
        older = record["category"] == "pension" and profile.age is not None and profile.age >= 60
        women = record["category"] == "women" and profile.woman is True
        if not (interest or older or women):
            continue
        excluded = (
            profile.age is not None and (profile.age < targeting.get("min_age", 0) or
                                         profile.age > targeting.get("max_age", 120))
            or targeting.get("woman") and profile.woman is False
            or profile.income is not None and profile.income > targeting.get("max_band", 5)
        )
        if excluded:
            continue
        missing = []
        if profile.age is None and ("min_age" in targeting or "max_age" in targeting):
            missing.append("age")
        if profile.woman is None and targeting.get("woman"):
            missing.append("gender")
        if profile.income is None and "max_band" in targeting:
            missing.append("income")
        rank = 3 * interest + (1 if women or older else 0) + (1 if record["scope"] == "state" else 0)
        results.append((rank, localize(record, language), missing))
    results.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [{"scheme": scheme, "missing": missing} for _, scheme, missing in results]
