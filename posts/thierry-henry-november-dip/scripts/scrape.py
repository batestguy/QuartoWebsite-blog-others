"""Scrape every match rating for the sampled players, all competitions.

One player at a time, resumable: a player's extracted rows are cached in
.cache/history/ and skipped on a rerun. The raw pages are not kept.
"""

from __future__ import annotations

import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotmob  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample.csv"
HIST = ROOT / ".cache" / "history"
HIST.mkdir(parents=True, exist_ok=True)
CUTOFF = "2023-07-01"
END = "2026-07-01"
MAX_PAGES = 30
WORKERS = 3

_lock = threading.Lock()
_done = 0


def season_of(date: str) -> str | None:
    y, m = int(date[:4]), int(date[5:7])
    if (y, m) >= (2025, 7):
        return "2025/2026"
    if (y, m) >= (2024, 7):
        return "2024/2025"
    if (y, m) >= (2023, 7):
        return "2023/2024"
    return None


EIGHT_LEAGUES = {
    "premier league", "laliga", "serie a", "bundesliga", "ligue 1",
    "eredivisie", "liga portugal", "first division a",
}


def competition_type(name: str) -> str | None:
    n = name.strip().lower()
    # Friendlies and age-group football are out by interview decision.
    if "friendl" in n or "olympic" in n or "youth" in n:
        return None
    for token in n.replace("-", " ").split():
        if (token.startswith("u") and token[1:].isdigit()) or token in {
            "u17", "u18", "u19", "u20", "u21", "u23"
        }:
            return None
    if any(
        k in n
        for k in (
            "nations league", "world cup", "euro", "copa america", "africa cup",
            "asian cup", "qualif", "concacaf", "gold cup", "confederations",
        )
    ):
        return "international"
    if any(
        k in n
        for k in (
            "champions league", "europa league", "conference league",
            "uefa super cup", "supercup",
        )
    ):
        return "europe"
    if any(
        k in n
        for k in (
            "cup", "copa", "coupe", "pokal", "coppa", "beker", "taça",
            "taca", "shield", "trophy",
        )
    ):
        return "cup"
    if n in EIGHT_LEAGUES:
        return "league"
    # Any other domestic league (second divisions, loans abroad) is out: the
    # comparison stays inside the eight leagues the sample was drawn from.
    return None


def extract(match: dict, player_id: str, player_name: str, sampled_league: str,
            fallback_pos: str) -> dict | None:
    if not match.get("playedInMatch") or match.get("onBench"):
        return None
    minutes = match.get("minutesPlayed") or 0
    if minutes <= 0:
        return None
    date = ((match.get("matchDate") or {}).get("utcTime") or "")[:10]
    if not date or not (CUTOFF <= date < END):
        return None
    season = season_of(date)
    if season is None:
        return None
    name = match.get("leagueName") or ""
    ctype = competition_type(name)
    if ctype is None:
        return None
    rating = (match.get("ratingProps") or {}).get("rating")
    try:
        rating = float(rating) if rating is not None else None
    except (TypeError, ValueError):
        rating = None
    if rating is not None and rating <= 0:
        rating = None  # provider writes 0 for an unrated appearance
    pos = fotmob.coarse_position([match.get("lineupPositionId")]) or fallback_pos
    return {
        "player_id": player_id,
        "player_name": player_name,
        "sampled_league": sampled_league,
        "season": season,
        "match_id": str(match.get("id", "")),
        "match_date": date,
        "competition": name,
        "competition_type": ctype,
        "team": match.get("teamName", ""),
        "opponent": match.get("opponentTeamName", ""),
        "home": bool(match.get("isHomeTeam")),
        "position": pos,
        "minutes": int(minutes),
        "rating": rating,
    }


def one_player(row: dict) -> tuple[str, int, str | None]:
    pid = row["player_id"]
    out = HIST / f"{pid}.json"
    if out.exists():
        try:
            cached = json.loads(out.read_text(encoding="utf-8"))
            return pid, len(cached), None
        except json.JSONDecodeError:
            pass

    name = row["player_name"]
    league = row["league"]
    pos = row["position"]
    rows: list[dict] = []
    try:
        first = fotmob.player_matches_first(pid)
        page = first.get("initialMatchesPage") or {}
        matches = page.get("matches") or []
        nxt = page.get("previous")
        pages = 0
        while True:
            for m in matches:
                r = extract(m, pid, name, league, pos)
                if r is not None:
                    rows.append(r)
            pages += 1
            if not nxt or pages >= MAX_PAGES:
                break
            dates = [
                ((m.get("matchDate") or {}).get("utcTime") or "")[:10]
                for m in matches
            ]
            if dates and min(d for d in dates if d) <= CUTOFF:
                break
            page = fotmob.player_matches_page(nxt)
            matches = page.get("matches") or []
            nxt = page.get("previous")
    except Exception as exc:  # noqa: BLE001
        return pid, 0, f"{type(exc).__name__}: {exc}"

    seen, uniq = set(), []
    for r in rows:
        if r["match_id"] in seen:
            continue
        seen.add(r["match_id"])
        uniq.append(r)
    uniq.sort(key=lambda r: r["match_date"])
    out.write_text(json.dumps(uniq, ensure_ascii=False), encoding="utf-8")
    return pid, len(uniq), None


def main() -> None:
    with SAMPLE.open(encoding="utf-8") as f:
        sample = list(csv.DictReader(f))
    # one task per player, keeping the first sampled row for name/league/position
    players: dict[str, dict] = {}
    for r in sample:
        players.setdefault(r["player_id"], r)

    tasks = list(players.values())
    global _done
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(one_player, r): r for r in tasks}
        for fut in as_completed(futures):
            pid, n, err = fut.result()
            with _lock:
                _done += 1
                if _done % 25 == 0 or err:
                    elapsed = time.time() - t0
                    rate = _done / elapsed if elapsed else 0
                    print(
                        f"[{_done}/{len(tasks)}] {pid} rows={n} "
                        f"{'ERR ' + err if err else ''} {rate:0.1f} players/s",
                        flush=True,
                    )

    ok = sum(1 for f in HIST.glob("*.json"))
    print(f"done: cached player files={ok}, elapsed={time.time() - t0:0.0f}s")


if __name__ == "__main__":
    main()
