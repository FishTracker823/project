"""HTTP API and the single-page house search."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.llm import llm_enabled
from app.prompts import PROMPT_VERSION
from app.session import SearchError, create_session, get_session

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"

app = FastAPI(title="Porchlight")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class PrioritiesIn(BaseModel):
    priorities: list[str] = Field(default_factory=list)


class LocationIn(BaseModel):
    location: str


class DetailIn(BaseModel):
    answers: dict = Field(default_factory=dict)


class ConfirmIn(BaseModel):
    confirmed: bool


class KeepIn(BaseModel):
    keep_ids: list[str] = Field(default_factory=list)


class ChooseIn(BaseModel):
    listing_id: str


def _act(session_id, fn):
    try:
        session = get_session(session_id)
        fn(session)
        return session.view()
    except SearchError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@app.get("/")
def index():
    """Serve the search page."""
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    """Process status, including whether model notes are enabled."""
    return {"ok": True, "llm": llm_enabled(), "prompt_version": PROMPT_VERSION}


@app.post("/api/session")
def post_session():
    """Start a new search."""
    return create_session().view()


@app.get("/api/session/{session_id}")
def read_session(session_id: str):
    """Return the current step for a search."""
    return _act(session_id, lambda _session: None)


@app.post("/api/session/{session_id}/priorities")
def post_priorities(session_id: str, body: PrioritiesIn):
    """Step 1."""
    return _act(session_id, lambda session: session.set_priorities(body.priorities))


@app.post("/api/session/{session_id}/location")
def post_location(session_id: str, body: LocationIn):
    """Step 2."""
    return _act(session_id, lambda session: session.set_location(body.location))


@app.post("/api/session/{session_id}/detail")
def post_detail(session_id: str, body: DetailIn):
    """Step 3 answers for the current priority."""
    return _act(session_id, lambda session: session.submit_detail(body.answers))


@app.post("/api/session/{session_id}/confirm")
def post_confirm(session_id: str, body: ConfirmIn):
    """Confirm or reject a maximum distance."""
    return _act(session_id, lambda session: session.confirm_distance(body.confirmed))


@app.post("/api/session/{session_id}/keep")
def post_keep(session_id: str, body: KeepIn):
    """Keep homes from the current list."""
    return _act(session_id, lambda session: session.keep(body.keep_ids))


@app.post("/api/session/{session_id}/none")
def post_none(session_id: str):
    """Reject the whole list and look nearby."""
    return _act(session_id, lambda session: session.none())


@app.post("/api/session/{session_id}/loosen")
def post_loosen(session_id: str):
    """Drop the priority that was just applied."""
    return _act(session_id, lambda session: session.loosen())


@app.post("/api/session/{session_id}/edit")
def post_edit(session_id: str):
    """Change the answers for the current priority."""
    return _act(session_id, lambda session: session.edit())


@app.post("/api/session/{session_id}/choose")
def post_choose(session_id: str, body: ChooseIn):
    """Step 5. Choose one home."""
    return _act(session_id, lambda session: session.choose(body.listing_id))


@app.post("/api/session/{session_id}/relocate")
def post_relocate(session_id: str, body: LocationIn):
    """Apply the same priorities in another catalog location."""
    return _act(session_id, lambda session: session.relocate(body.location))


@app.post("/api/session/{session_id}/drop-last")
def post_drop_last(session_id: str):
    """Remove the newest limit and search this location again."""
    return _act(session_id, lambda session: session.drop_last())
