"""Shared FotMob access for the November-dip post.

No page lives in this module; index.qmd is an R post and reads committed CSVs.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path

import requests

BASE = "https://www.fotmob.com/api/data"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
CACHE = Path(__file__).resolve().parent.parent / ".cache"
CACHE.mkdir(parents=True, exist_ok=True)

_session = requests.Session()
_session.headers.update(
    {"User-Agent": UA, "Accept": "application/json, text/plain, */*"}
)

_last = 0.0


def get_json(url: str, cache_name: str | None = None, min_gap: float = 0.35,
             attempts: int = 4) -> dict:
    """GET with a polite gap, retry/backoff, and an optional on-disk cache."""
    global _last
    path = CACHE / cache_name if cache_name else None
    if path and path.exists() and path.stat().st_size > 100:
        return json.loads(path.read_text(encoding="utf-8"))

    for attempt in range(1, attempts + 1):
        wait = min_gap - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        try:
            r = _session.get(url, timeout=30)
            _last = time.time()
            if r.status_code == 200 and r.content.strip():
                data = r.json()
                if path:
                    path.write_text(
                        json.dumps(data, ensure_ascii=False), encoding="utf-8"
                    )
                return data
            if r.status_code in (403, 429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
        except (requests.RequestException, json.JSONDecodeError):
            if attempt == attempts:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError(f"gave up on {url}")


def league_season(league_id: int, season: str) -> dict:
    """League payload for one season, with the season's fixture list."""
    tag = f"l{league_id}_{season.replace('/', '_')}"
    return get_json(f"{BASE}/leagues?id={league_id}&season={season.replace('/', '%2F')}", f"{tag}.json")


def season_matches(payload: dict) -> list[dict]:
    """Finished, non-cancelled matches from a league payload."""
    out = []
    for m in payload["fixtures"]["allMatches"]:
        st = m.get("status") or {}
        if not st.get("finished") or st.get("cancelled") or st.get("awarded"):
            continue
        out.append(m)
    return out


def match_details(match_id: str | int, cache_name: str | None = None) -> dict:
    return get_json(f"{BASE}/matchDetails?matchId={match_id}", cache_name)


def season_stat(league_id: int, tournament_id: int, stat: str) -> dict:
    """The full leaderboard for one season stat, from data.fotmob.com."""
    name = f"stat_l{league_id}_t{tournament_id}_{stat}.json"
    return get_json(
        f"https://data.fotmob.com/stats/{league_id}/season/{tournament_id}/{stat}.json",
        name,
    )


def tournament_id(payload: dict, season: str) -> int:
    for link in payload["stats"]["seasonStatLinks"]:
        if link.get("Name") == season:
            return int(link["TournamentId"])
    raise KeyError(f"season {season} not in seasonStatLinks")


# FotMob's detailed role ids, collapsed to the four strata. The provider's own
# coarse field (`usualPlayingPositionId`) counts wingers and attacking
# midfielders as midfielders and only central strikers as forwards, so this
# table follows that grouping rather than a pitch-position intuition.
_POS = {
    0: "GK", 11: "GK",
    1: "DF",
    2: "MF",
    3: "FW",
    # defenders: full-backs, centre-backs, wing-backs
    31: "DF", 32: "DF", 33: "DF", 34: "DF", 35: "DF", 36: "DF",
    37: "DF", 38: "DF", 39: "DF", 40: "DF",
    49: "DF", 51: "DF", 52: "DF", 53: "DF", 55: "DF", 58: "DF",
    59: "DF", 62: "DF", 68: "DF", 76: "DF", 79: "DF",
    # midfielders: holding, central, wide, attacking
    63: "MF", 64: "MF", 65: "MF", 66: "MF", 67: "MF", 71: "MF",
    72: "MF", 73: "MF", 74: "MF", 75: "MF", 77: "MF", 78: "MF",
    81: "MF", 82: "MF", 83: "MF", 84: "MF", 85: "MF", 86: "MF",
    87: "MF", 88: "MF", 91: "MF", 92: "MF", 93: "MF", 94: "MF",
    95: "MF", 96: "MF", 97: "MF", 98: "MF", 99: "MF",
    101: "MF", 102: "MF", 103: "MF", 107: "MF", 108: "MF", 114: "MF",
    # forwards: strikers only
    104: "FW", 105: "FW", 106: "FW", 109: "FW", 110: "FW",
    115: "FW", 116: "FW", 117: "FW", 118: "FW", 119: "FW",
}


def coarse_position(positions) -> str | None:
    """Map FotMob's detailed position ids onto GK/DF/MF/FW."""
    if not positions:
        return None
    for raw in positions:
        try:
            pid = int(raw)
        except (TypeError, ValueError):
            continue
        if pid in _POS:
            return _POS[pid]
    return None


def _stat(player: dict, key: str):
    for section in player.get("stats", []):
        if section.get("key") == "top_stats":
            entry = section.get("stats", {}).get(key)
            if entry:
                return entry.get("stat", {}).get("value")
    return None


def match_rows(detail: dict, fixture: dict | None = None,
               league: str = "", competition_type: str = "league") -> list[dict]:
    """One row per player who appeared, from one matchDetails payload."""
    content = detail.get("content", {})
    ps = content.get("playerStats") or {}
    if not ps:
        return []

    facts = content.get("matchFacts", {})
    info = facts.get("infoBox", {}) or {}
    md = info.get("Match Date") or {}
    date = (md.get("utcTime") or "")[:10]
    if not date and fixture is not None:
        date = ((fixture.get("status") or {}).get("utcTime") or "")[:10]
    if not date:
        raise ValueError(f"no date for match {content.get('matchId')}")

    tour = info.get("Tournament") or {}
    competition = tour.get("leagueName") or league
    competition_id = str(tour.get("parentLeagueId") or tour.get("id") or "")

    lu = content.get("lineup") or {}
    starters = set()
    for side in ("homeTeam", "awayTeam"):
        for p in (lu.get(side) or {}).get("starters", []) or []:
            starters.add(str(p.get("id")))

    rows = []
    for pid, p in ps.items():
        minutes = _stat(p, "Minutes played") or 0
        if not minutes:
            continue
        rating = _stat(p, "FotMob rating")
        rows.append(
            {
                "provider": "fotmob",
                "match_id": str(content.get("matchId", "")),
                "match_date": date,
                "player_id": str(pid),
                "player_name": p.get("name", ""),
                "team": p.get("teamName", ""),
                "team_id": str(p.get("teamId", "")),
                "is_gk": bool(p.get("isGoalkeeper")),
                "position_id": p.get("positionId"),
                "usual_position": p.get("usualPosition"),
                "started": str(pid) in starters,
                "minutes": int(minutes),
                "rating": float(rating) if rating is not None else None,
                "league": league,
                "competition": competition,
                "competition_id": competition_id,
                "competition_type": competition_type,
            }
        )
    return rows


def league_table(payload: dict) -> list[dict]:
    """The season table, used for opponent strength."""
    out = []
    for block in payload.get("table") or []:
        for row in block.get("data", {}).get("table", {}).get("all", []):
            out.append(
                {
                    "team_id": str(row.get("id")),
                    "team": row.get("name"),
                    "points": row.get("pts"),
                    "played": row.get("played"),
                }
            )
    return out


def player_matches_first(player_id: int) -> dict:
    """First page of a player's match history, all competitions."""
    return get_json(f"{BASE}/playerData?id={player_id}", f"player_{player_id}.json")


def player_matches_page(inner_url: str) -> dict:
    """One page behind the public matches cursor, via the site's wrapper."""
    quoted = requests.utils.quote(inner_url, safe="")
    return get_json(f"{BASE}/playerMatches?url={quoted}", None)


def seeded_sample(frame: list[dict], n: int, seed: int) -> list[dict]:
    """n per (league, season, position), without replacement."""
    rng = random.Random(seed)
    groups: dict[tuple, list[dict]] = {}
    for row in frame:
        groups.setdefault(
            (row["league"], row["season"], row["position"]), []
        ).append(row)
    out = []
    for key in sorted(groups):
        players = sorted(groups[key], key=lambda r: r["player_id"])
        take = min(n, len(players))
        out.extend(rng.sample(players, take))
    return out
