"""Run with uvicorn backend.main:app. All services listen on loopback."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from .catalogue import Profile, load_catalogue, localize, recommend
from .index import DIM, MODEL, Index
from .rag import ask

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
RUNTIME = Path(os.environ.get("SCHEME_COMPASS_RUNTIME", ROOT / ".runtime"))
GENERATOR = os.environ.get("SCHEME_COMPASS_GENERATOR", "http://127.0.0.1:8767").rstrip("/")
Language = Literal["en", "hi", "mr"]


@asynccontextmanager
async def setup(app):
    app.state.schemes = load_catalogue(ROOT / "data" / "schemes")
    app.state.by_id = {record["id"]: record for record in app.state.schemes}
    app.state.index = Index(app.state.schemes, RUNTIME)
    yield


app = FastAPI(title="Scheme Compass Maharashtra", lifespan=setup)


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=3, max_length=380)
    language: Language = "mr"
    scheme_id: str | None = Field(default=None, max_length=45)


class Screening(BaseModel):
    answers: list[StrictBool | None] = Field(max_length=12)


def get_scheme(scheme_id):
    if scheme_id not in app.state.by_id:
        raise HTTPException(404, "Scheme not found")
    return app.state.by_id[scheme_id]


@app.get("/api/health")
def health():
    state = sum(item["scope"] == "state" for item in app.state.schemes)
    return {"status": "ready", "app": "scheme-compass-maharashtra",
            "schemes": len(app.state.schemes), "state": state, "central": len(app.state.schemes) - state,
            "languages": ["mr", "hi", "en"], "vector_database": "SQLite + sqlite-vec",
            "embedding_model": MODEL, "dimensions": DIM, "generator": "Qwen2.5-0.5B-Instruct",
            **app.state.index.stats()}


@app.get("/api/schemes")
def schemes(language: Language = "mr"):
    return [localize(item, language) for item in app.state.schemes]


@app.get("/api/schemes/{scheme_id}")
def scheme(scheme_id: str, language: Language = "mr"):
    return localize(get_scheme(scheme_id), language)


@app.post("/api/recommendations")
def recommendations(profile: Profile, language: Language = "mr"):
    try:
        return recommend(app.state.schemes, profile, language)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@app.post("/api/eligibility/{scheme_id}")
def eligibility(scheme_id: str, screening: Screening):
    count = len(get_scheme(scheme_id)["text"]["en"]["criteria"])
    if len(screening.answers) != count:
        raise HTTPException(422, "Provide one response per criterion")
    checks = ["unknown" if answer is None else "met" if answer else "not_met" for answer in screening.answers]
    state = "not_met" if "not_met" in checks else "unknown" if "unknown" in checks else "potential"
    return {"state": state, "checks": checks}


@app.post("/api/ask")
def answer(question: Question):
    if question.scheme_id:
        get_scheme(question.scheme_id)
    return ask(app.state.index, app.state.schemes, GENERATOR, question.question,
               question.language, question.scheme_id)


app.mount("/assets", StaticFiles(directory=FRONTEND), name="assets")


@app.get("/", include_in_schema=False)
@app.get("/schemes", include_in_schema=False)
@app.get("/schemes/{scheme_id}", include_in_schema=False)
@app.get("/profile", include_in_schema=False)
@app.get("/eligibility", include_in_schema=False)
@app.get("/assistant", include_in_schema=False)
def page(scheme_id: str | None = None):
    if scheme_id:
        get_scheme(scheme_id)
    return FileResponse(FRONTEND / "index.html")
