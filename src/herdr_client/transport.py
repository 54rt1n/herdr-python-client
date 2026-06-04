from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


def _config_dir() -> Path:
    return Path.home() / ".config" / "herdr"


def _session_socket_path(session: str) -> Path:
    if not session:
        raise ValueError("session must not be empty")
    return _config_dir() / "sessions" / session / "herdr.sock"


def DEFAULT_SOCKET_CANDIDATES(session: str | None = None) -> list[Path]:
    if session is not None:
        return [_session_socket_path(session)]

    explicit = os.environ.get("HERDR_SOCKET_PATH")
    if explicit:
        return [Path(explicit)]

    env_session = os.environ.get("HERDR_SESSION")
    if env_session:
        return [_session_socket_path(env_session)]

    return [_config_dir() / "herdr.sock"]


def resolve_socket_path(
    candidates: Iterable[Path] | None = None,
    session: str | None = None,
) -> Path:
    resolved_candidates = (
        list(candidates) if candidates is not None else DEFAULT_SOCKET_CANDIDATES(session)
    )
    for candidate in resolved_candidates:
        if candidate.exists():
            return candidate
    searched = ", ".join(str(candidate) for candidate in resolved_candidates)
    raise FileNotFoundError(f"No herdr socket found; checked: {searched}")
