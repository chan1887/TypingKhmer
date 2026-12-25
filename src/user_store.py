"""Local JSON persistence for student profiles (name only) on a shared PC.

Each student gets an isolated progress file at `data/students/<user_id>.json`
so many students sharing one PC never overwrite one another's lesson history.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from src.avatars import fallback_avatar_for_name, pick_random_avatar
from src.progress_store import ProgressStore

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).casefold()


@dataclass
class StudentProfile:
    """Metadata for one student account on the shared PC (name only)."""

    user_id: str
    name: str
    avatar_id: str = ""
    created_at: str = ""
    last_active: str = ""

    def display_label(self) -> str:
        return self.name


class UserStore:
    """Manages student profiles stored in `data/users.json`."""

    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR) -> None:
        self.data_dir = data_dir
        self.users_path = data_dir / "users.json"
        self.students_dir = data_dir / "students"
        self._users: list[StudentProfile] = self._load()

    def _load(self) -> list[StudentProfile]:
        if not self.users_path.exists():
            return []
        try:
            raw = json.loads(self.users_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return []
        if not isinstance(raw, list):
            return []
        users: list[StudentProfile] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            uid = str(item.get("user_id", "")).strip()
            name = str(item.get("name", "")).strip()
            if not uid or not name:
                continue
            avatar_id = str(item.get("avatar_id", "")).strip() or fallback_avatar_for_name(name)
            users.append(
                StudentProfile(
                    user_id=uid,
                    name=name,
                    avatar_id=avatar_id,
                    created_at=str(item.get("created_at", "")),
                    last_active=str(item.get("last_active", "")),
                )
            )
        return users

    def _save(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            [asdict(u) for u in self._users],
            indent=2,
            ensure_ascii=False,
        )
        fd, tmp_name = tempfile.mkstemp(
            prefix=".users-", suffix=".tmp", dir=str(self.data_dir)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
            os.replace(tmp_name, self.users_path)
        except OSError:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass

    def list_users(self, query: str = "") -> list[StudentProfile]:
        """Return students sorted by most recently active, optionally filtered."""
        needle = query.strip().casefold()
        items = self._users
        if needle:
            items = [u for u in items if needle in u.name.casefold()]
        return sorted(
            items,
            key=lambda u: (u.last_active or u.created_at, u.name.casefold()),
            reverse=True,
        )

    def get_user(self, user_id: str) -> StudentProfile | None:
        for user in self._users:
            if user.user_id == user_id:
                return user
        return None

    def find_by_name(
        self,
        name: str,
        *,
        exclude_user_id: str | None = None,
    ) -> StudentProfile | None:
        key = _normalize_name(name)
        if not key:
            return None
        for user in self._users:
            if exclude_user_id and user.user_id == exclude_user_id:
                continue
            if _normalize_name(user.name) == key:
                return user
        return None

    def create_user(self, name: str) -> StudentProfile:
        clean_name = re.sub(r"\s+", " ", name.strip())
        if not clean_name:
            raise ValueError("Please enter your name.")
        if self.find_by_name(clean_name) is not None:
            raise ValueError(f"'{clean_name}' already exists.")

        now = _now_iso()
        profile = StudentProfile(
            user_id=uuid.uuid4().hex[:12],
            name=clean_name,
            avatar_id=pick_random_avatar(),
            created_at=now,
            last_active=now,
        )
        self._users.append(profile)
        self._save()
        return profile

    def update_user(self, user_id: str, name: str) -> StudentProfile:
        clean_name = re.sub(r"\s+", " ", name.strip())
        if not clean_name:
            raise ValueError("Please enter a student name.")
        target = self.get_user(user_id)
        if target is None:
            raise ValueError("Student not found.")
        if self.find_by_name(clean_name, exclude_user_id=user_id) is not None:
            raise ValueError(f"Another student is already named '{clean_name}'.")
        target.name = clean_name
        self._save()
        return target

    def delete_user(self, user_id: str) -> bool:
        before = len(self._users)
        self._users = [u for u in self._users if u.user_id != user_id]
        if len(self._users) == before:
            return False
        self._save()
        progress_path = self.progress_path_for(user_id)
        try:
            if progress_path.exists():
                progress_path.unlink()
        except OSError:
            pass
        return True

    def touch_user(self, user_id: str) -> None:
        user = self.get_user(user_id)
        if user is None:
            return
        user.last_active = _now_iso()
        self._save()

    def progress_path_for(self, user_id: str) -> Path:
        safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", user_id)
        return self.students_dir / f"{safe_id}.json"

    def progress_store_for(self, user_id: str) -> ProgressStore:
        return ProgressStore(self.progress_path_for(user_id))
