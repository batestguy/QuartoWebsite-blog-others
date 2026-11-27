"""Compile cached player histories into the committed CSVs and run the checks."""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotmob  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample.csv"
HIST = ROOT / ".cache" / "history"
RATINGS = ROOT / "data" / "ratings.csv"
MONTHLY = ROOT / "data" / "player_month.csv"
SUMMARY = ROOT / "data" / "build_summary.json"

LEAGUE_IDS = {
    47: ("Premier League", "2023/2024"),
    87: ("LaLiga", None),
    55: ("Serie A", None),
    54: ("Bundesliga", None),
    53: ("Ligue 1", None),
    57: ("Eredivisie", None),
    61: ("Liga Portugal", None),
    40: ("First Division A", None),
}
SEASONS = ["2023/2024", "2024/2025", "2025/2026"]


def team_ppg() -> dict[tuple[str, str, str], float]:
    """Opponent strength: points per game in the opponent's own league-season."""
    out: dict[tuple[str, str, str], float] = {}
    for lid, (league, _) in LEAGUE_IDS.items():
        for season in SEASONS:
            payload = fotmob.league_season(lid, season)
            for block in payload.get("table") or []:
                table = (block.get("data") or {}).get("table") or {}
                for row in table.get("all") or []:
                    played = row.get("played") or 0
                    pts = row.get("pts")
                    if played and pts is not None:
                        out[(league, season, row.get("name", ""))] = pts / played
    return out


def main() -> None:
    with SAMPLE.open(encoding="utf-8") as f:
        sample = list(csv.DictReader(f))
    wanted = {(r["player_id"], r["season"]) for r in sample}
    meta = {(r["player_id"], r["season"]): r for r in sample}

    ppg = team_ppg()
    ppg_values = sorted(ppg.values())
    median_ppg = ppg_values[len(ppg_values) // 2]

    rows: list[dict] = []
    missing_history: list[str] = []
    zero_ratings = 0
    for r in sample:
        path = HIST / f"{r['player_id']}.json"
        if not path.exists():
            missing_history.append(r["player_id"])
            continue
        hist = json.loads(path.read_text(encoding="utf-8"))
        for m in hist:
            if (m["player_id"], m["season"]) != (r["player_id"], r["season"]):
                continue
            key = (r["league"], m["season"], m["opponent"])
            opp = ppg.get(key)
            out = dict(m)
            if out.get("rating") is not None and float(out["rating"]) <= 0:
                out["rating"] = None
                zero_ratings += 1
            out["sampled_position"] = r["position"]
            out["sampled_team"] = r["team"]
            out["opp_ppg"] = round(opp, 3) if opp is not None else round(median_ppg, 3)
            out["opp_known"] = opp is not None
            rows.append(out)

    # de-duplicate (player, match) across repeated seasons in the sample
    seen, uniq = set(), []
    for r in rows:
        k = (r["player_id"], r["match_id"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    uniq.sort(key=lambda r: (r["player_id"], r["match_date"]))

    RATINGS.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "player_id", "player_name", "sampled_league", "sampled_team",
        "sampled_position", "season", "match_id", "match_date", "competition",
        "competition_type", "team", "opponent", "home", "position", "minutes",
        "rating", "opp_ppg", "opp_known",
    ]
    with RATINGS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in uniq:
            w.writerow({k: r.get(k) for k in fields})

    # player-season-month aggregates
    groups: dict[tuple, dict] = {}
    for r in uniq:
        month = int(r["match_date"][5:7])
        k = (r["player_id"], r["season"], month)
        g = groups.setdefault(
            k,
            {
                "player_id": r["player_id"],
                "player_name": r["player_name"],
                "league": r["sampled_league"],
                "team": r["sampled_team"],
                "position": r["sampled_position"],
                "season": r["season"],
                "month": month,
                "appearances": 0,
                "minutes": 0,
                "minutes_rated": 0,
                "rating_minutes_sum": 0.0,
                "rating_sum": 0.0,
                "ratings": 0,
                "league_matches": 0,
                "cup_matches": 0,
                "europe_matches": 0,
                "international_matches": 0,
            },
        )
        g["appearances"] += 1
        g["minutes"] += r["minutes"]
        g[f"{r['competition_type']}_matches"] += 1
        if r["rating"] is not None:
            g["ratings"] += 1
            g["minutes_rated"] += r["minutes"]
            g["rating_minutes_sum"] += r["rating"] * r["minutes"]
            g["rating_sum"] += r["rating"]

    month_rows = []
    for g in groups.values():
        g["mean_rating"] = (
            g["rating_sum"] / g["ratings"] if g["ratings"] else None
        )
        g["weighted_rating"] = (
            g["rating_minutes_sum"] / g["minutes_rated"]
            if g["minutes_rated"] else None
        )
        g["meets_450"] = g["minutes"] >= 450
        month_rows.append(g)
    month_rows.sort(key=lambda r: (r["player_id"], r["season"], r["month"]))

    mfields = [
        "player_id", "player_name", "league", "team", "position", "season",
        "month", "appearances", "minutes", "minutes_rated", "ratings",
        "mean_rating", "weighted_rating", "meets_450", "league_matches",
        "cup_matches", "europe_matches", "international_matches",
    ]
    with MONTHLY.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=mfields)
        w.writeheader()
        for r in month_rows:
            w.writerow({k: r.get(k) for k in mfields})

    # checks and summary
    dups = len(uniq) - len({(r["player_id"], r["match_id"]) for r in uniq})
    bad_rating = sum(
        1 for r in uniq if r["rating"] is not None and not (1 <= r["rating"] <= 10)
    )
    bad_minutes = sum(1 for r in uniq if not (0 < r["minutes"] <= 120))

    sample_seasons = {(r["player_id"], r["season"]) for r in sample}
    covered = {(r["player_id"], r["season"]) for r in uniq}
    nov450 = {
        (r["player_id"], r["season"])
        for r in month_rows
        if r["month"] == 11 and r["meets_450"]
    }
    summary = {
        "sample_player_seasons": len(sample_seasons),
        "sample_distinct_players": len({r[0] for r in sample_seasons}),
        "player_seasons_with_rows": len(covered),
        "player_seasons_missing": sorted(sample_seasons - covered)[:20],
        "missing_history_players": sorted(set(missing_history))[:20],
        "ratings_rows": len(uniq),
        "duplicate_player_matches": dups,
        "bad_rating_values": bad_rating,
        "bad_minutes_values": bad_minutes,
        "competition_rows": dict(Counter(r["competition_type"] for r in uniq)),
        "leagues": dict(Counter(r["sampled_league"] for r in uniq)),
        "player_months": len(month_rows),
        "player_seasons_with_november_450": len(nov450),
        "match_date_min": min(r["match_date"] for r in uniq),
        "match_date_max": max(r["match_date"] for r in uniq),
        "rating_missing_rows": sum(1 for r in uniq if r["rating"] is None),
        "zero_ratings_treated_missing": zero_ratings,
        "opp_known_share": round(
            sum(1 for r in uniq if r["opp_known"]) / len(uniq), 4
        ),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
