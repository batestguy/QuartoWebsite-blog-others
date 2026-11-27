"""Build the player-season sampling frame for the eight leagues and three seasons."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotmob  # noqa: E402

LEAGUES = [
    (47, "England", "Premier League"),
    (87, "Spain", "LaLiga"),
    (55, "Italy", "Serie A"),
    (54, "Germany", "Bundesliga"),
    (53, "France", "Ligue 1"),
    (57, "Netherlands", "Eredivisie"),
    (61, "Portugal", "Liga Portugal"),
    (40, "Belgium", "First Division A"),
]
SEASONS = ["2023/2024", "2024/2025", "2025/2026"]
MIN_MINUTES = 450
OUT = Path(__file__).resolve().parent.parent / "data" / "frame.csv"


def main() -> None:
    rows, unknown = [], defaultdict(int)
    for league_id, country, league in LEAGUES:
        for season in SEASONS:
            payload = fotmob.league_season(league_id, season)
            tid = fotmob.tournament_id(payload, season)
            stats = fotmob.season_stat(league_id, tid, "mins_played")
            entries = stats["TopLists"][0]["StatList"]

            merged: dict[str, dict] = {}
            for e in entries:
                pid = str(e.get("ParticiantId"))
                minutes = e.get("MinutesPlayed") or 0
                pos = fotmob.coarse_position(e.get("Positions"))
                if pos is None:
                    unknown[str(e.get("Positions"))] += 1
                cur = merged.setdefault(
                    pid,
                    {
                        "player_id": pid,
                        "player_name": e.get("ParticipantName", ""),
                        "team": e.get("TeamName", ""),
                        "team_id": str(e.get("TeamId", "")),
                        "minutes": 0,
                        "matches": 0,
                        "position": None,
                        "position_ids": "",
                    },
                )
                cur["minutes"] += int(minutes)
                cur["matches"] += int(e.get("MatchesPlayed") or 0)
                if pos and not cur["position"]:
                    cur["position"] = pos
                cur["position_ids"] = str(e.get("Positions"))

            for pid, r in merged.items():
                if r["minutes"] < MIN_MINUTES:
                    continue
                if not r["position"]:
                    unknown["unmapped_eligible"] += 1
                    continue
                rows.append(
                    {
                        "league_id": league_id,
                        "league": league,
                        "country": country,
                        "season": season,
                        "player_id": pid,
                        "player_name": r["player_name"],
                        "team": r["team"],
                        "team_id": r["team_id"],
                        "position": r["position"],
                        "position_ids": r["position_ids"],
                        "league_minutes": r["minutes"],
                        "league_matches": r["matches"],
                    }
                )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    from collections import Counter

    print(f"wrote {OUT} rows={len(rows)}")
    print("by league-season:")
    c = Counter((r["league"], r["season"]) for r in rows)
    for k in sorted(c):
        print("  ", k, c[k])
    print("by position:", Counter(r["position"] for r in rows))
    print("distinct players:", len({r["player_id"] for r in rows}))
    print("unknown positions:", dict(unknown))


if __name__ == "__main__":
    main()
