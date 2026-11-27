"""Draw the 25-per-stratum sample and freeze it before any rating is scraped."""

from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fotmob  # noqa: E402

N_PER_STRATUM = 25
SEED = 20261127
ROOT = Path(__file__).resolve().parent.parent
FRAME = ROOT / "data" / "frame.csv"
OUT = ROOT / "data" / "sample.csv"


def main() -> None:
    with FRAME.open(encoding="utf-8") as f:
        frame = list(csv.DictReader(f))

    chosen = fotmob.seeded_sample(frame, N_PER_STRATUM, SEED)
    chosen.sort(key=lambda r: (r["league"], r["season"], r["position"], r["player_id"]))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(chosen[0].keys()))
        w.writeheader()
        w.writerows(chosen)

    counts = Counter((r["league"], r["season"], r["position"]) for r in chosen)
    short = []
    for league in sorted({r["league"] for r in frame}):
        for season in sorted({r["season"] for r in frame}):
            for pos in ("GK", "DF", "MF", "FW"):
                n = counts[(league, season, pos)]
                if n < N_PER_STRATUM:
                    short.append((league, season, pos, n))

    print(f"wrote {OUT}")
    print(f"rows={len(chosen)} distinct_players={len({r['player_id'] for r in chosen})}")
    print("by position:", Counter(r["position"] for r in chosen))
    print("by league:", Counter(r["league"] for r in chosen))
    print("short strata (<25):")
    for row in short:
        print("  ", row)


if __name__ == "__main__":
    main()
