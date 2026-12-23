from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from unicodedata import normalize

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from app.api.dependencies.auth import require_user
from app.core.config import settings

router = APIRouter(dependencies=[Depends(require_user)])
CHARTS = {"hot100": 100, "mandarin": 20, "japanese": 20, "korean": 20}


class Track(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    rank: int = Field(strict=True, ge=1)
    title: str = Field(min_length=1, max_length=240)
    artist: str = Field(min_length=1, max_length=240)


class Grant(BaseModel):
    display_rights: StrictBool = False
    license_ref: str = Field(default="", min_length=1)
    valid_until: date = date.min


class Snapshot(Grant):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    version: Literal[1]
    id: str
    source: str
    updated: date
    period: Literal["week", "month"]
    start: date
    end: date
    rows: list[Track] = Field(max_length=100)


def snapshot(root: Path, key: str, month: date, today: date) -> dict:
    path = root / month.strftime("%Y-%m") / f"{key}.json"
    try:
        with path.open("rb") as stream:
            raw = stream.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            return {"status": "invalid"}
        grant = Grant.model_validate_json(raw, strict=True)
    except FileNotFoundError:
        return {"status": "unavailable"}
    except (ValueError, OSError):
        return {"status": "invalid"}
    if not grant.display_rights or not grant.license_ref.strip() or grant.valid_until < today:
        return {"status": "restricted"}
    try:
        item = Snapshot.model_validate_json(raw)
    except ValueError:
        return {"status": "invalid"}
    source = "billboard" if key == "hot100" else "kkbox-tw"
    if item.id != key or item.source != source or item.updated.replace(day=1) != month:
        return {"status": "invalid"}
    if not item.end <= item.updated <= today or (item.updated - item.end).days > 31:
        return {"status": "invalid"}
    if item.period == "week":
        if (item.end - item.start).days != 6:
            return {"status": "invalid"}
    elif item.start != item.end.replace(day=1) or (item.end + timedelta(days=1)).day != 1:
        return {"status": "invalid"}

    def canonical(text: str) -> str:
        return " ".join(normalize("NFKC", text).casefold().split())

    keys = {(canonical(row.artist), canonical(row.title)) for row in item.rows}
    if len(keys) != CHARTS[key] or [row.rank for row in item.rows] != list(range(1, CHARTS[key] + 1)):
        return {"status": "invalid"}
    public = item.model_dump(include={"updated", "period", "start", "end", "rows"}, mode="json")
    return {"status": "current", **public}


def charts_for(root: Path, today: date) -> dict:
    month = today.replace(day=1)
    previous = (month - timedelta(days=1)).replace(day=1)
    charts = []
    for key in CHARTS:
        result = snapshot(root, key, month, today)
        if result["status"] in ("unavailable", "invalid"):
            older = snapshot(root, key, previous, today)
            if older["status"] == "current":
                result = {**older, "status": "stale"}
        charts.append({"id": key, "rows": [], **result})
    return {"version": 1, "as_of": today.isoformat(), "charts": charts}


@router.get("/music-charts")
def music_charts(response: Response) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    today = datetime.now(timezone(timedelta(hours=8))).date()
    return charts_for(settings.data_dir / "ballpark" / "music", today)
