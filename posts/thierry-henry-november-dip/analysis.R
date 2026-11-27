# Analysis for posts/thierry-henry-november-dip
# Reads data/ratings.csv and data/player_month.csv, writes data/results.json
# and caches the fitted models in cache/.

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(lme4)
  library(jsonlite)
})

root <- if (dir.exists("posts/thierry-henry-november-dip")) {
  "posts/thierry-henry-november-dip"
} else {
  "."
}
ratings <- read.csv(file.path(root, "data", "ratings.csv"), stringsAsFactors = FALSE)
months  <- read.csv(file.path(root, "data", "player_month.csv"), stringsAsFactors = FALSE)
sample  <- read.csv(file.path(root, "data", "sample.csv"), stringsAsFactors = FALSE)

months <- months %>%
  mutate(
    meets_450 = tolower(as.character(meets_450)) == "true",
    november = month == 11L,
    position = factor(position, levels = c("GK", "DF", "MF", "FW")),
    league = factor(league),
    season = factor(season)
  )

ratings <- ratings %>%
  mutate(
    november = as.integer(as.integer(substr(match_date, 6, 7)) == 11L),
    position = factor(sampled_position, levels = c("GK", "DF", "MF", "FW")),
    league = factor(sampled_league),
    season = factor(season),
    competition_type = factor(competition_type),
    home = as.integer(tolower(as.character(home)) == "true")
  )

# ---------- player-season contrasts ----------
# November against the same player's other months in the same season.
# A month enters only at >=450 minutes; at least three other months required.
season_rows <- months %>%
  filter(meets_450, !is.na(weighted_rating)) %>%
  group_by(player_id, season) %>%
  group_modify(~{
    nov <- .x %>% filter(month == 11L)
    oth <- .x %>% filter(month != 11L)
    if (nrow(nov) != 1L || nrow(oth) < 3L) return(tibble())
    tibble(
      november = nov$weighted_rating,
      other = weighted.mean(oth$weighted_rating, oth$minutes_rated),
      n_other_months = nrow(oth),
      league = .x$league[1],
      position = .x$position[1],
      minutes_nov = nov$minutes_rated
    )
  }) %>%
  ungroup() %>%
  mutate(delta = november - other)

ci_mean <- function(x, level = 0.95) {
  n <- length(x)
  m <- mean(x)
  se <- sd(x) / sqrt(n)
  z <- qnorm(1 - (1 - level) / 2)
  c(mean = m, se = se, lo = m - z * se, hi = m + z * se, n = n)
}

main <- ci_mean(season_rows$delta)
main90 <- ci_mean(season_rows$delta, 0.90)

# Robustness: the same contrast at a looser 270-minute month, and at the
# pre-specified 450 minutes but requiring only two other months.
contrast_at <- function(min_min, other_months) {
  months %>%
    filter(minutes >= min_min, !is.na(weighted_rating)) %>%
    group_by(player_id, season) %>%
    group_modify(~{
      nov <- .x %>% filter(month == 11L)
      oth <- .x %>% filter(month != 11L)
      if (nrow(nov) != 1L || nrow(oth) < other_months) return(tibble())
      tibble(
        delta = nov$weighted_rating -
          weighted.mean(oth$weighted_rating, oth$minutes_rated),
        league = .x$league[1],
        position = .x$position[1]
      )
    }) %>%
    ungroup()
}

main_270 <- ci_mean(contrast_at(270, 3)$delta)
main_450_two <- ci_mean(contrast_at(450, 2)$delta)

# ---------- twelve-month curve, within player-season ----------
curve <- months %>%
  filter(meets_450, !is.na(weighted_rating)) %>%
  group_by(player_id, season) %>%
  mutate(own_mean = weighted.mean(weighted_rating, minutes_rated),
         deviation = weighted_rating - own_mean) %>%
  ungroup()

curve_summary <- curve %>%
  group_by(month) %>%
  summarise(
    mean_deviation = mean(deviation),
    se = sd(deviation) / sqrt(n()),
    n = n(),
    .groups = "drop"
  ) %>%
  filter(n >= 50) %>%  # June and July are off-season and would be one-player noise
  mutate(lo = mean_deviation - 1.96 * se,
         hi = mean_deviation + 1.96 * se)

# ---------- models ----------
m_raw <- lmer(
  rating ~ november + (1 | player_id),
  data = ratings,
  REML = TRUE
)

m_adj <- lmer(
  rating ~ november + position + league + season + home +
    opp_ppg + minutes + competition_type + (1 | player_id),
  data = ratings,
  REML = TRUE
)

coef_row <- function(model, term = "november") {
  b <- fixef(model)[[term]]
  se <- sqrt(vcov(model)[term, term])
  c(estimate = b, se = se,
    lo95 = b - 1.96 * se, hi95 = b + 1.96 * se,
    lo90 = b - 1.645 * se, hi90 = b + 1.645 * se)
}

raw <- coef_row(m_raw)
adj <- coef_row(m_adj)

# season-specific, unadjusted
season_effects <- lapply(levels(ratings$season), function(s) {
  d <- filter(ratings, season == s)
  fit <- lmer(rating ~ november + (1 | player_id), data = d, REML = TRUE)
  as.data.frame(as.list(coef_row(fit))) %>% mutate(season = s)
}) %>% bind_rows()

# ---------- equivalence ----------
bound <- 0.10
verdict <- if (adj[["hi95"]] < -bound) {
  "meaningful_dip"
} else if (adj[["lo90"]] > -bound && adj[["hi90"]] < bound) {
  "no_meaningful_dip"
} else {
  "inconclusive"
}

# ---------- subgroups, descriptive, BH ----------
subgroups <- contrast_at(270, 3) %>%
  group_by(league, position) %>%
  summarise(
    n = n(),
    mean_delta = mean(delta),
    se = sd(delta) / sqrt(n()),
    .groups = "drop"
  ) %>%
  filter(n >= 10) %>%  # one-player cells are noise, not a finding
  mutate(
    lo95 = mean_delta - 1.96 * se,
    hi95 = mean_delta + 1.96 * se,
    p = 2 * pnorm(-abs(mean_delta / se)),
    p_bh = p.adjust(p, method = "BH"),
    league = as.character(league),
    position = as.character(position)
  )

# ---------- participation and absence ----------
grid <- sample %>%
  distinct(player_id, season) %>%
  tidyr::expand_grid(month = 1:12) %>%
  left_join(
    months %>%
      mutate(season = as.character(season)) %>%
      select(player_id, season, month, meets_450, minutes),
    by = c("player_id", "season", "month")
  ) %>%
  mutate(
    meets_450 = ifelse(is.na(meets_450), FALSE, meets_450),
    minutes = ifelse(is.na(minutes), 0, minutes),
    november = month == 11L,
    season = factor(season)
  )

participation <- grid %>%
  group_by(month) %>%
  summarise(
    share_450 = mean(meets_450),
    se = sqrt(share_450 * (1 - share_450) / n()),
    n = n(),
    .groups = "drop"
  ) %>%
  mutate(lo = share_450 - 1.96 * se, hi = share_450 + 1.96 * se)

p_nov <- participation$share_450[participation$month == 11L]
p_oth <- mean(participation$share_450[participation$month != 11L])
nov_minutes <- mean(grid$minutes[grid$month == 11L])
oth_minutes <- mean(grid$minutes[grid$month != 11L])

# worst-case: short November gets the player's own 10th percentile
short_nov <- months %>%
  group_by(player_id, season) %>%
  group_modify(~{
    nov <- .x %>% filter(month == 11L)
    oth <- .x %>% filter(month != 11L, meets_450, !is.na(weighted_rating))
    if (nrow(nov) == 1L && isTRUE(nov$meets_450)) return(tibble())
    if (nrow(oth) < 1L) return(tibble())
    tibble(
      other = weighted.mean(oth$weighted_rating, oth$minutes_rated),
      imputed = quantile(oth$weighted_rating, 0.10, names = FALSE)
    )
  }) %>%
  ungroup() %>%
  mutate(delta = imputed - other)

worst <- ci_mean(c(season_rows$delta, short_nov$delta))

# ---------- match-level noise reference ----------
rating_sd <- sd(ratings$rating, na.rm = TRUE)

results <- list(
  generated = format(Sys.time(), "%Y-%m-%d %H:%M:%S"),
  n_sample_player_seasons = nrow(sample),
  n_distinct_players = length(unique(sample$player_id)),
  n_ratings_rows = nrow(ratings),
  n_model_rows = nobs(m_adj),
  rating_sd = rating_sd,
  main = as.list(main),
  main90 = as.list(main90),
  main_270 = as.list(main_270),
  main_450_two = as.list(main_450_two),
  raw = as.list(raw),
  adjusted = as.list(adj),
  bound = bound,
  verdict = verdict,
  seasons = season_effects,
  curve = curve_summary,
  subgroups = subgroups,
  participation = participation,
  participation_november = p_nov,
  participation_other = p_oth,
  november_minutes_mean = nov_minutes,
  other_minutes_mean = oth_minutes,
  worst_case = as.list(worst),
  n_main_player_seasons = nrow(season_rows),
  n_main_without_450_nov = nrow(short_nov)
)

dir.create(file.path(root, "cache"), showWarnings = FALSE)
write.csv(season_rows, file.path(root, "data", "within_player.csv"), row.names = FALSE)
saveRDS(list(raw = m_raw, adj = m_adj), file.path(root, "cache", "fits.rds"))
write_json(results, file.path(root, "data", "results.json"),
           auto_unbox = TRUE, digits = 6, pretty = TRUE)

print(results[c("main", "adjusted", "verdict", "bound")])
