"""Pure-Python student leaderboard ranking for unlimited entries (Top 1..10,000+)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.lessons import get_lessons
from src.user_store import StudentProfile, UserStore

RankScope = Literal["all", "kh", "en"]


@dataclass(frozen=True)
class RankEntry:
    """Computed leaderboard row for one student."""

    rank: int
    user_id: str
    name: str
    avatar_id: str
    stars: int
    kh_done: int
    kh_total: int
    en_done: int
    en_total: int
    best_wpm: float
    avg_accuracy: float

    @property
    def lessons_done(self) -> int:
        return self.kh_done + self.en_done

    @property
    def lessons_total(self) -> int:
        return self.kh_total + self.en_total


def format_rank(rank: int) -> str:
    return f"Top {rank:,}"


def _stats_for_scope(
    profile: StudentProfile,
    user_store: UserStore,
    scope: RankScope,
    kh_ids: tuple[str, ...],
    en_ids: tuple[str, ...],
) -> tuple[int, int, int, float, float]:
    """Return (stars, kh_done, en_done, best_wpm, avg_accuracy) for `scope`."""
    pstore = user_store.progress_store_for(profile.user_id)
    kh_done = 0
    en_done = 0
    stars = 0
    best_wpm = 0.0
    acc_sum = 0.0
    acc_count = 0

    if scope in ("all", "kh"):
        for lid in kh_ids:
            st = pstore.lesson_stats(lid)
            if st:
                kh_done += 1
                stars += int(st.get("stars", 0))
                best_wpm = max(best_wpm, float(st.get("best_wpm", 0.0)))
                acc_sum += float(st.get("best_accuracy", 0.0))
                acc_count += 1

    if scope in ("all", "en"):
        for lid in en_ids:
            st = pstore.lesson_stats(lid)
            if st:
                en_done += 1
                stars += int(st.get("stars", 0))
                best_wpm = max(best_wpm, float(st.get("best_wpm", 0.0)))
                acc_sum += float(st.get("best_accuracy", 0.0))
                acc_count += 1

    avg_acc = (acc_sum / acc_count) if acc_count > 0 else 0.0
    return stars, kh_done, en_done, best_wpm, avg_acc


def sort_entries(entries: list[RankEntry]) -> list[RankEntry]:
    """Sort entries fairly and assign consecutive ranks 1..N (no upper cap)."""
    ordered = sorted(
        entries,
        key=lambda e: (
            -e.stars,
            -e.lessons_done,
            -e.best_wpm,
            -e.avg_accuracy,
            e.name.casefold(),
            e.user_id,
        ),
    )
    return [
        RankEntry(
            rank=idx,
            user_id=e.user_id,
            name=e.name,
            avatar_id=e.avatar_id,
            stars=e.stars,
            kh_done=e.kh_done,
            kh_total=e.kh_total,
            en_done=e.en_done,
            en_total=e.en_total,
            best_wpm=e.best_wpm,
            avg_accuracy=e.avg_accuracy,
        )
        for idx, e in enumerate(ordered, start=1)
    ]


def build_leaderboard(
    user_store: UserStore,
    *,
    scope: RankScope = "all",
    limit: int | None = None,
) -> list[RankEntry]:
    """Build ranked leaderboard entries across every saved student."""
    kh_ids = tuple(l.lesson_id for l in get_lessons("kh"))
    en_ids = tuple(l.lesson_id for l in get_lessons("en"))
    kh_total = len(kh_ids)
    en_total = len(en_ids)

    raw_entries: list[RankEntry] = []
    for profile in user_store.list_users():
        stars, kh_done, en_done, best_wpm, avg_acc = _stats_for_scope(
            profile, user_store, scope, kh_ids, en_ids
        )
        raw_entries.append(
            RankEntry(
                rank=0,
                user_id=profile.user_id,
                name=profile.name,
                avatar_id=profile.avatar_id,
                stars=stars,
                kh_done=kh_done,
                kh_total=kh_total if scope in ("all", "kh") else 0,
                en_done=en_done,
                en_total=en_total if scope in ("all", "en") else 0,
                best_wpm=best_wpm,
                avg_accuracy=avg_acc,
            )
        )

    ranked = sort_entries(raw_entries)
    if limit is not None and limit > 0:
        return ranked[:limit]
    return ranked


def filter_entries(entries: list[RankEntry], query: str) -> list[RankEntry]:
    """Filter entries by student name or exact rank (`500`, `#500`, `Top 500`)."""
    cleaned = query.strip().casefold()
    if not cleaned:
        return entries

    rank_query = cleaned.removeprefix("top").strip().lstrip("#").replace(",", "")
    exact_rank = int(rank_query) if rank_query.isdigit() else None

    result: list[RankEntry] = []
    for entry in entries:
        if exact_rank is not None and entry.rank == exact_rank:
            result.append(entry)
        elif cleaned in entry.name.casefold():
            result.append(entry)
    return result


def rank_of_user(entries: list[RankEntry], user_id: str | None) -> RankEntry | None:
    if not user_id:
        return None
    for entry in entries:
        if entry.user_id == user_id:
            return entry
    return None
