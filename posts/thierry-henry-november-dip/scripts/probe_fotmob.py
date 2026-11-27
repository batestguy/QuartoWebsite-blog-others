"""Measured provider probe: 20 Premier League 2025-26 matches on FotMob."""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotmob  # noqa: E402

LEAGUE_ID, SEASON, LEAGUE = 47, "2025/2026", "Premier League"
N = 20
SEED = 20261127
OUT = Path(__file__).resolve().parent.parent / "data" / "probe_fotmob.json"


def main() -> None:
    payload = fotmob.league_season(LEAGUE_ID, SEASON)
    fixture_list = fotmob.season_matches(payload)
    rng = random.Random(SEED)
    sample = rng.sample(fixture_list, N)

    rows, timings, failures = [], [], 0
    for i, fixture in enumerate(sample, 1):
        t0 = time.time()
        try:
            detail = fotmob.match_details(
                fixture["id"], f"probe_m{fixture['id']}.json"
            )
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"[{i}/{N}] {fixture['id']} FAILED {exc}")
            continue
        elapsed = time.time() - t0
        played = [r for r in fotmob.match_rows(detail, fixture) if r["minutes"] > 0]
        rated = [r for r in played if r["rating"] is not None]
        starters = [r for r in played if r["started"]]
        rows.extend(played)
        timings.append(elapsed)
        print(
            f"[{i}/{N}] {fixture['id']} {elapsed:0.2f}s  played={len(played):2d} "
            f"rated={len(rated):2d} starters={len(starters):2d} "
            f"starters rated={sum(1 for r in starters if r['rating'] is not None):2d}"
        )

    starters = [r for r in rows if r["started"]]
    summary = {
        "provider": "fotmob",
        "league": LEAGUE,
        "season": SEASON,
        "matches_sampled": len(sample),
        "matches_ok": len(timings),
        "failures": failures,
        "player_rows": len(rows),
        "starters": len(starters),
        "starters_rated": sum(1 for r in starters if r["rating"] is not None),
        "starter_coverage": (
            sum(1 for r in starters if r["rating"] is not None) / len(starters)
            if starters else None
        ),
        "subs_rated": sum(
            1 for r in rows if not r["started"] and r["rating"] is not None
        ),
        "request_seconds_mean": sum(timings) / len(timings) if timings else None,
        "request_seconds_max": max(timings) if timings else None,
        "rating_min": min(r["rating"] for r in rows if r["rating"]),
        "rating_max": max(r["rating"] for r in rows if r["rating"]),
        "minutes_mean": sum(r["minutes"] for r in rows) / len(rows) if rows else None,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
