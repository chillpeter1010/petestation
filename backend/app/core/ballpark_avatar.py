"""Versioned, brand-neutral Ballpark avatar appearance."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.mlb_teams import MLB_TEAM_CODE_TO_ID


class BallparkAvatarV1(BaseModel):
    avatar_version: Literal[1] = 1
    body_id: Literal["tone_1", "tone_2", "tone_3", "tone_4"] = "tone_2"
    uniform_id: Literal["neutral_home", "neutral_away"] = "neutral_home"
    palette_id: Literal["orange", "teal", "slate"] = "orange"
    number: int | None = Field(default=None, ge=0, le=99)
    # unknown is retained only for backward compatibility with existing saves.
    bats: Literal["R", "L", "S", "unknown"] = "R"
    throws: Literal["R", "L", "S", "unknown"] = "R"


def default_ballpark_avatar() -> dict[str, object]:
    return BallparkAvatarV1().model_dump()


Feature = Annotated[int, Field(ge=-100, le=100, multiple_of=5)]


class BallparkLookV1(BaseModel):
    """Only the 3D wardrobe selections. Palette colours are resolved at display time."""

    model_config = ConfigDict(extra="forbid", strict=True)
    version: int = Field(ge=1, le=1)
    team: str
    away: bool
    stripes: bool
    cap: bool
    longPants: bool
    shoes: Literal["team", "black", "white"]
    face: int = Field(ge=0, le=4)
    hair: int = Field(ge=0, le=6)
    beard: int = Field(ge=0, le=3)
    hairColor: int = Field(ge=0, le=4)
    tone: int = Field(ge=0, le=5)
    build: int = Field(ge=0, le=4)
    jaw: Feature
    nose: Feature
    eyes: Feature
    mouth: Feature
    brow: Feature
    cheek: Feature

    @field_validator("team")
    @classmethod
    def known_team(cls, value: str) -> str:
        if value and value not in MLB_TEAM_CODE_TO_ID:
            raise ValueError("Unsupported MLB team.")
        return value
