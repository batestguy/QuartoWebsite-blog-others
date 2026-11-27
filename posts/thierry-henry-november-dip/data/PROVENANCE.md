# Provenance: November player ratings

The numbers in this post come from one scrape of FotMob's public web API, taken on
2026-11-27. No API key is used, and no data were purchased. The scripts that produced
every file here are in `../scripts/` and are committed.

## Source

- **Provider:** FotMob (<https://www.fotmob.com>), public web API.
- **Base:** `https://www.fotmob.com/api/data`
- **Endpoints:**
  - `/leagues?id=<league_id>&season=<season>` — league table and season squad minutes.
  - `/playerData?id=<player_id>` — player profile and career history, including the
    per-competition match list used here.
  - `/playerMatches?url=<encoded_inner_url>` — paginated match history when the
    profile's first page is not the whole season.
  - `https://data.fotmob.com/stats/<league_id>/season/<tournament_id>/<stat>.json` —
    the season minutes table used to build the sampling frame.
- **Rate:** at least 0.35 s between requests, with retries and an on-disk HTTP cache.
  The full history scrape of 1,853 players took about 2,800 s and made no failed
  requests that survived the retries.

FotMob publishes ratings to one decimal. A rating of `0.0` is the provider's code for
an appearance it did not rate; it is treated as **missing**, never as a zero. The same
applies to a missing rating field.

## Leagues and seasons

Eight leagues, three seasons (2023-24, 2024-25, 2025-26):

| League | FotMob id |
|---|---|
| Premier League | 47 |
| LaLiga | 87 |
| Serie A | 55 |
| Bundesliga | 54 |
| Ligue 1 | 53 |
| Eredivisie | 57 |
| Liga Portugal | 61 |
| First Division A (Belgium) | 40 |

## Sampling

1. `probe_fotmob.py` checked the endpoints and a 20-match Premier League sample:
   440 of 440 starters were rated, mean 0.98 s per match request, no failures.
   A headed-browser check of WhoScored loaded the pages but exposed no scriptable
   player links, so FotMob was selected. That probe was exploratory and is not
   committed; the FotMob probe is.
2. `build_frame.py` built the frame from the season minutes tables: **9,098 eligible
   player-seasons** (at least 450 league minutes), **4,868 distinct players**, no
   unmapped positions.
3. `sample.py` drew 25 players per position per league per season, seeded at
   **20261127**, and wrote `sample.csv` before any rating was scraped. Six goalkeeper
   strata had fewer than 25 eligible players and were taken in full.
4. `scrape.py` fetched each player's match history and kept club competitions in the
   eight countries, UEFA club competitions, and senior competitive internationals.
   Friendlies and age-group football were dropped.
5. `build_ratings.py` compiled the histories into `ratings.csv`, `player_month.csv`
   and `build_summary.json`.

`sample.csv` has **2,391 player-league rows** but **2,378 distinct player-seasons**:
13 players moved between two sampled leagues in the same season and were drawn twice.
The analysis counts each player-season once. **1,853 players** were drawn;
**2,281 player-seasons** have at least one rated match.

## Counts in the committed files

| Quantity | Count |
|---|---|
| Ratings rows | 72,940 |
| Player-months | 20,493 |
| Player-seasons with November ≥ 450 minutes | 264 |
| Model rows (complete covariates) | 67,809 |
| Missing ratings | 5,131 |
| Zero ratings treated as missing | 5,156 |
| Duplicate player-matches | 0 |
| Bad rating or minutes values | 0 |
| Opponent PPG known | 70.77% |

Competition split of the 72,940 rows: league 57,268; international 7,087; cup 4,680;
UEFA 3,905.

Match dates run from 2023-07-02 to 2026-06-30. The 2025-26 season is therefore
complete in the data.

## Files

| File | Contents |
|---|---|
| `frame.csv` | Every eligible player-season, before sampling |
| `sample.csv` | The seeded draw (2,391 rows) |
| `ratings.csv` | One row per player-match, with rating, minutes, competition, opponent PPG |
| `player_month.csv` | Minutes-weighted monthly averages |
| `within_player.csv` | The headline within-player differences |
| `build_summary.json` | Machine-readable counts and integrity checks |
| `results.json` | Model estimates and the figures' inputs |

## Licence and terms

The ratings are FotMob's, not the author's. They are reproduced here for analysis and
criticism, with attribution, and are **not** relicensed by this repository. FotMob's
terms may restrict redistribution; if the provider objects, the data files should be
removed and the post's charts regenerated from a local copy. The scripts are the
author's and are covered by the repository's licence.

The portrait is Thierry Henry in Paris, July 1998, by Philippe Roos, via Wikimedia
Commons, **CC BY-SA 2.0**. It was cropped to head and shoulders and resaved; the
licence carries to the crop. No other alteration.

## Reproduction

From the repository root:

```bash
python posts/thierry-henry-november-dip/scripts/probe_fotmob.py
python posts/thierry-henry-november-dip/scripts/build_frame.py
python posts/thierry-henry-november-dip/scripts/sample.py
python posts/thierry-henry-november-dip/scripts/scrape.py
python posts/thierry-henry-november-dip/scripts/build_ratings.py
Rscript posts/thierry-henry-november-dip/analysis.R
```

Use a Python 3.11+ environment with `pandas`, `numpy` and `requests`, plus R with
`lme4`, `dplyr`, `tidyr`, `jsonlite` and `ggplot2`. This run used the `ds-general`
Python environment and R 4.5.1.

The scrape is resumable: completed player files are cached under `../.cache/`, which is
gitignored. Re-running `scrape.py` skips them. The model fits are cached in
`../cache/fits.rds`, also gitignored; `analysis.R` rewrites `results.json` on each run.
