from pathlib import Path

import pytest
from fastapi import HTTPException, Request, Response
from pydantic import TypeAdapter, ValidationError

import app.api.routes.auth as auth_routes
from app.api.schemas.auth import AvatarUpdateRequest, LoginRequest, LookUpdateRequest, RegisterRequest, UserProfileRequest
from app.services.auth_service import AuthStore


def test_wardrobe_contract_and_stale_account(tmp_path: Path, monkeypatch) -> None:
    store = AuthStore(tmp_path / "wardrobe.sqlite3")
    monkeypatch.setattr(auth_routes, "get_auth_store", lambda: store)
    user = store.create_user("data_contract", "a-secure-password")
    contract = TypeAdapter(AvatarUpdateRequest | LookUpdateRequest)
    payload = dict(
        version=1, team="", away=False, stripes=False, cap=True, longPants=False, shoes="team",
        face=0, hair=2, beard=0, hairColor=0, tone=2, build=2,
        jaw=0, nose=0, eyes=0, mouth=0, brow=0, cheek=0,
    )
    with pytest.raises(HTTPException) as error:
        auth_routes.update_avatar(contract.validate_python({"account_id": user.id + 1, "avatar_3d": payload}), user)
    assert error.value.status_code == 409
    assert store.list_users()[0].avatar_3d is None
    with pytest.raises(ValidationError):
        contract.validate_python({"account_id": user.id, "avatar": user.avatar, "avatar_3d": payload})
    saved = auth_routes.update_avatar(contract.validate_python({"account_id": user.id, "avatar_3d": payload}), user)
    assert saved.user.avatar_3d.model_dump() == payload
    pixel = auth_routes.update_avatar(contract.validate_python({"avatar": user.avatar}), user)
    assert pixel.user.avatar_3d == saved.user.avatar_3d == auth_routes.me(store.list_users()[0]).user.avatar_3d


def test_registration_and_profile_bootstrap_round_trip(tmp_path: Path, monkeypatch) -> None:
    store = AuthStore(tmp_path / "auth.sqlite3")
    monkeypatch.setattr(auth_routes, "get_auth_store", lambda: store)

    registration = auth_routes.register(RegisterRequest(
        username="ballpark_user",
        password="a-secure-password",
        favorite_team_id=109,
    ))
    assert registration.user.favorite_team_code == "AZ"
    assert registration.user.avatar_setup_status == "pending"

    active_user = store.set_user_status(registration.user.id, "active", actor_user_id=999)
    response = Response()
    login = auth_routes.login(
        LoginRequest(username="ballpark_user", password="a-secure-password"),
        Request({"type": "http", "method": "POST", "path": "/api/auth/login", "headers": []}),
        response,
    )
    assert login.user.id == active_user.id
    assert "petehub_session=" in response.headers["set-cookie"]

    profile = auth_routes.update_profile(
        UserProfileRequest(favorite_team_id=147, avatar_setup_status="default"),
        active_user,
    )
    assert profile.user.favorite_team_code == "NYY"
    assert profile.user.avatar_setup_status == "default"

    cleared_team = auth_routes.update_profile(
        UserProfileRequest(favorite_team_id=None),
        store.list_users()[0],
    )
    assert cleared_team.user.favorite_team_id is None
    assert cleared_team.user.avatar_setup_status == "default"
    assert auth_routes.me(store.list_users()[0]).user.favorite_team_id is None


def test_registration_rejects_unknown_mlb_team(tmp_path: Path, monkeypatch) -> None:
    store = AuthStore(tmp_path / "auth.sqlite3")
    monkeypatch.setattr(auth_routes, "get_auth_store", lambda: store)

    with pytest.raises(ValidationError, match="Unsupported MLB team"):
        RegisterRequest(
            username="invalid_team_user",
            password="a-secure-password",
            favorite_team_id=999,
        )
