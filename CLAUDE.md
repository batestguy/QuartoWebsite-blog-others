# CLAUDE.md

Guidance for Claude Code (claude.ai/code) working in this repository.

## What this is

A Quarto **website** (not a bare blog) at `C:\Users\TOSHIBA\quarto-blog`, published to GitHub Pages.
Three content streams, flat `posts/` directory, categories drive all filtering. Posts are written in
**either R or Python**, one engine per post.

```
_quarto.yml            site config — theme, navbar, freeze
index.qmd              landing page (hand-written, not a listing)
blog.qmd               every post + category filter sidebar
stats.qmd              hub → posts categorised stats-cases
simulations.qmd        hub → posts categorised prior-sims
books.qmd              hub → posts categorised book-revisions
projects.qmd           hand-written page of external work — NOT a listing, see below
about.qmd              profile page — Quarto `about` doc type, see below
CATEGORIES.md          controlled vocabulary — READ BEFORE ADDING A CATEGORY
.gitattributes         LF normalisation — load-bearing for _freeze, see rule 1
images/
  profile.jpg          400×400 q85 avatar, cropped from a selfie held outside this repo
  photo-full-length.jpg  unused legacy portrait — no page displays it any more
theme/
  light.scss           cosmo base — COLOUR ONLY, everything else is shared
  dark.scss            darkly base — COLOUR ONLY
  _tokens.scss         shared type scale + font stacks, imported into defaults
  _identity.scss       shared visual identity rules, imported into rules
  _category-accents.scss   shared accent rules, imported by both
  category-accents.html    decodes Quarto's base64 category slugs, see below
  post-meta.html           adds engine + frozen chips, see below
  post-tags.lua           frontmatter `tags:` -> hidden div, moved into the meta band by post-meta.html
posts/
  _metadata.yml        defaults applied to every post
  _template/index.qmd  copy-to-start skeleton
  <slug>/index.qmd     one folder per post, assets alongside
_freeze/               COMMITTED execution cache — see below
```

Anything starting with `_` is ignored by Quarto's renderer, which is why `_template/` never publishes.

**Site-wide assets are vendored into `images/`, never hotlinked.** `profile.jpg` is a 400×400
head-and-shoulders crop, resaved at JPEG q85, of a selfie that lives in the local photo archive and is
deliberately NOT committed. Keep that uncropped original outside the repo: the crop has to be redone
whenever the avatar changes. `images/photo-full-length.jpg` is now displayed by no page at all. Referencing
`https://github.com/<user>.png` directly would be one less file and is wrong twice: it puts a
third-party request on every page load — the same objection that rules out a webfont CDN, on a site
whose pitch is that a saved page still works — and it ships the unresized original on a site that
documents a 7.2 MB feed and a 7 MB plotly payload as bugs worth their own sections. `.gitignore`'s
`*_files/` pattern does not touch `images/`, so vendored assets commit normally.

## The three rules that matter

Everything else in this file is detail. These three are the ones that cause silent, hard-to-diagnose
damage when broken.

### 1. `_freeze/` is committed. Never gitignore it.

`execute: freeze: auto` is set project-wide in `_quarto.yml`. Once a post is rendered and its freeze
artifacts are committed, Quarto **replays stored results instead of re-executing** until the `.qmd`
source itself changes. That gives three things:

- A full `quarto render` stays fast no matter how many simulation-heavy posts accumulate.
- Upgrading `ds-general` or an R package cannot retroactively alter a published post's numbers.
- The site rebuilds on a machine that lacks the original packages entirely.

**All three guarantees are void if `_freeze/` is not in git.** `.gitignore` has a comment saying so.
If you ever see `_freeze` proposed for ignoring, that is a bug.

To deliberately re-execute a post: `quarto render posts/<slug>/index.qmd --no-freeze`.

`.gitattributes` (`* text=auto`) is part of this rule, not housekeeping. Freeze artifacts committed from
Windows without it churn on every commit and diff as *wholly rewritten* — the cache whose job is to prove
a post did not change would look like it changed on every touch. The side effect is that git prints
`LF will be replaced by CRLF` on nearly every `git diff`/`git add` here. That warning is expected; it is
not a sign anything is wrong.

### 2. One engine per post, and Python posts name a *kernel*, not an interpreter

Declared in frontmatter. Do not mix R and Python chunks in one document — `reticulate` is installed and
would work, but it doubles the failure surface per post for no benefit here.

| Post type | Frontmatter | Chunks |
|---|---|---|
| R | `engine: knitr` | ` ```{r} ` |
| Python | `engine: jupyter` + `jupyter: ds-general` | ` ```{python} ` |
| Prose only | `engine: markdown` | none |

The `jupyter: ds-general` line names a **registered kernelspec**. That kernelspec carries an `env` block
(`PATH` including `<env>\Library\bin`, plus `CONDA_PREFIX`) which makes it behave as *activated*.

> **Pointing Quarto at a bare `python.exe` instead reproduces `ENVIRONMENTS.md` TRAP #3**: numpy fails to
> link `libblas.dll` and dies with native crash `0xc06d007f`, exit 127, **no traceback**. A Python post
> that fails with no error message is almost always this.

> **Never re-run `ipykernel install` for these envs.** It wipes the `env` block and silently breaks the
> kernel. If a Python post starts crashing with no traceback, check this first.

### 3. Slugs are permanent; categories are free

The folder name under `posts/` **is** the public URL. Renaming `posts/standard-error-plainly/` breaks every
inbound link, bookmark, and RSS GUID. Treat a published slug as immutable — if the title turns out wrong,
change `title:` and leave the folder alone.

Re-categorising costs nothing: it is one line of frontmatter and no URL changes. That asymmetry is the
whole reason `posts/` is flat instead of nested by category.

Post folders are **not** date-prefixed. The `date:` field drives sort order, so a post can be re-dated
without changing its URL.

## Categories

Launch vocabulary: `stats-cases`, `prior-sims`, `book-revisions`.

**Quarto does not validate categories.** A typo silently creates a new one — `prior-sim` instead of
`prior-sims` produces a post that vanishes from the Simulations hub and lands in a one-item category
nobody will find. No error, no warning.

So `CATEGORIES.md` is the controlled vocabulary. Read it before writing a `categories:` block, and add
new slugs there *first*, deliberately. It also documents the four-step process for adding a stream
(hub page + navbar line + accent colour in both themes + accent include).

### How the per-category colours actually work

Verified against Quarto 1.9.38's real output — a category slug reaches the DOM in three different shapes,
two of them **base64-encoded**:

| Surface | Markup | Slug |
|---|---|---|
| listing chip | `onclick="…quartoListingCategory('c3RhdHMtY2FzZXM=')"` | base64 |
| sidebar filter | `data-category="c3RhdHMtY2FzZXM="` | base64 |
| post header | `<div class="quarto-category">stats-cases</div>` | plain text, no attribute |

`theme/category-accents.html` (injected site-wide via `include-after-body`) decodes all three onto a
single `data-category-name` attribute, so `theme/_category-accents.scss` selects on readable slugs
identical to the ones in `CATEGORIES.md`. Base64 literals in a stylesheet would be unreadable and would
stop matching *silently* if Quarto changed its encoding.

If that script does not run, categories render in the plain body colour — nothing breaks and no category
is shown the wrong colour. Same for a typo'd slug: it gets no accent rather than inheriting a
neighbour's, which is what makes the typo visible.

That fallback must stay expressed as `var(--category-accent, #{$body-color})` and never as a separate
`--category-accent: #{$body-color}` declaration. The original code did the latter and **silently disabled
every accent on the site**: `[data-category-name="prior-sims"]` and `.quarto-category` are both
specificity (0,1,0), the fallback block was declared second, so it won every tie and the accent never
applied. Markup, script and custom properties were all correct and categories still rendered plain black.
Fixed 2026-08-15.

## Theme architecture

`light.scss` and `dark.scss` contain **colour and nothing else**. Everything identical between them lives
in a shared partial, for the same reason the accent rules do — the two must not drift apart:

| File | Imported into | Holds |
|---|---|---|
| `_tokens.scss` | `scss:defaults` of both | font stacks, type scale, `$measure` |
| `_identity.scss` | `scss:rules` of both | every layout and type rule |
| `_category-accents.scss` | `scss:rules` of both | per-category colour plumbing |
| `_mobile.scss` | `scss:rules` of both, last | phone-only overrides, all inside max-width queries |

`_identity.scss` never writes a colour literal. It consumes `--rule`, `--muted` and `--surface`, which
each theme defines for its own background. A hex in that file is a bug in one of the two themes by
definition.

The scheme is **sans for furniture, serif for the argument, mono for anything a machine produced** —
headings and navigation sans, body prose serif, dates and engines and code mono. Fonts are system stacks
with no webfont: a CDN link would put a network dependency on a site whose claim is that a saved page
still works, and would hand every reader to a third party for decoration.

> **Overriding Quarto's title block needs deliberate specificity.** Quarto ships
> `#title-block-header.quarto-title-block.default .quarto-title-meta` — that is (1,3,0). The obvious
> override `header#title-block-header .quarto-title-meta` is (1,1,1) and **loses on class count wherever
> you put it in the file**. Matching Quarto's own selector shape and adding the element gives (1,3,1),
> which wins without `!important`. Symptom of getting this wrong: the rule silently does nothing.

### The engine chip

`theme/post-meta.html` adds *which language executed* and *frozen* to a post's metadata line, read from
the rendered DOM rather than from a second copy of `engine:` that would eventually disagree with the
first. Detection is deliberately strict — only `div.cell` (executed chunks) counts, only `python` and
`r` count, and if the result is not exactly one language it prints nothing.

The strictness is load-bearing. `posts/standard-error-plainly` is `engine: markdown` and still contains a
fenced code block; both executable posts contain incidental `powershell` blocks. A looser check labels
all three wrongly. On a site whose whole pitch is rigour, a wrong engine label is worse than none.

### The About page, and the two names

`about.qmd` uses Quarto's built-in `about` document type with **`template: trestles`** — image and
links in a left column, prose right. `jolla` was the alternative and was rejected because it
centre-aligns body text, which fights `main p { max-width: $measure }` and the left-aligned serif
measure the rest of the theme is built on.

**The site deliberately carries two names.** `about.qmd` is the only page that uses the legal name,
Jerry Bannister Zachary, because that is the page doing the credentialing. The footer,
`posts/_metadata.yml` and every post byline stay **"Batesthommie"** — one word, matching the handle
in `batesthommie@gmail.com`. It is not "Thommie Bates" and must not be split into two words; that
spelling was wrong and was corrected on 2026-08-15. This asymmetry between the two names looks like
an inconsistency somebody forgot to tidy — it is not. Do not "fix" it by unifying them.

### The Projects page

`projects.qmd` is **hand-written prose, not a listing** — the entries are external repositories, not
posts, so there is no category, no feed and no `listing:` block. It does not belong in
`CATEGORIES.md` and adding it there would be a category error in both senses.

Two standing rules for editing it:

- **Only link public repositories.** A link to a private repo 404s for every reader while still
  advertising that it exists. As of 2026-08-15 the page links **all eight** repositories on the
  account, so a new entry means a new repo — check its visibility before adding it.
  `messi-vs-ronaldo-r` was private until 2026-08-15 and was made public specifically to be listed.
- **Descriptions are written from each repo's README, not from memory.** Where a project is
  unfinished the page says so — `soccer-eurovsSA` is stage-one only. A projects page that overstates
  is worse than a short one on a site whose pitch is rigour.

Three specificity traps live in the About rules in `_identity.scss`, all of the kind described for the
title block above, and all of which fail *silently*:

- Quarto ships `div.quarto-about-trestles .about-entity .about-link` at (0,3,1). A plain
  `.about-links .about-link` is (0,2,0) and loses. The tell is that the monospace face applies while
  the border and padding do not — Quarto's rule sets no `font-family`, so it never contested that half.
- An about page has no author or date, but Quarto still emits an **empty** `.quarto-title-meta`, which
  the metadata-rule block would wrap in its two hairlines. It is hidden — but the rule hiding it must
  out-specify that block's own (1,3,1), so it carries the full `header#title-block-header…` prefix.
- `:empty` cannot be used for that: the div contains whitespace, which counts as a text node.

Verified against Quarto 1.9.38: the trestles body column is wrapped in `<main class="content">`, so
`main p` already gives the bio the serif face and `$measure` with no extra rule. The contact block
overrides back to mono, and needs `max-width: none` to escape `$measure`.

`  code-tools: false
` is set in the About frontmatter. The site-wide `code-tools: true` otherwise renders
a "Code" button beside the name in the entity column, revealing a page with no code on it.

**The avatar carries the only `!important` in this theme, and the reason is not obvious.**
`image-width: 200px` in the About frontmatter becomes an inline `style="height: 200px; width: 200px"`
on the `img`, which no selector can beat. The mobile rule in `_identity.scss` shrinks it to 130px
below the 991.98px breakpoint — where the stock trestles header otherwise costs a phone reader a full
screen of furniture before the first line of prose — and `!important` is the only thing that can do it.

The trap is that **deleting `image-width` does not remove the inline style.** Reading
`_image.ejs.html` suggests it does: with the key absent, `imageSize()` returns `""`. But Quarto
defaults the option upstream in `quarto.js` *before* the template runs — trestles gets `20em`, jolla
and solana `15em`. So removing the key only changes 200px to ~320px and leaves the override just as
blocked. Verified by rendering on 1.9.38, not by reading. Keep the key, and keep the `!important`
confined to the two declarations that contest the inline style.

`image-alt` is set in the same block: it is the only way to get an `alt` on that image, and Quarto
emits none by default.

## Listings, feeds, and page weight

Every listing page (`blog.qmd` and the three hubs) declares `feed: type: partial`, never `feed: true`.

A **full** feed embeds each post's entire rendered body in the XML — interactive-figure JSON included.
On a simulation-heavy blog that is not a rounding error: it produced a **7.2 MB `blog.xml`**. Partial
feeds emit `description:` only, and the current `_site/blog.xml` is ~2.9 KB. If a feed file is suddenly
megabytes, someone has written `feed: true`.

The same budget applies inside a post. **Bin or summarise before handing data to plotly.** `go.Histogram`
and `go.Violin` ship every raw value to the browser and compute client-side — 60,000 draws × 3 priors ×
2 figures is ~7 MB of JSON embedded in the page. The deleted `posts/weakly-informative-priors/` post
was the worked example: a `density_curve()` helper histograms server-side and sends ~80 points per
curve as a filled `go.Scatter`, drawing the identical picture. Prefer that shape for any new
distribution figure.

Nothing warns you about either. The failure mode is a page that renders correctly and loads slowly.

## Working on a post

```powershell
Copy-Item -Recurse posts\_template posts\<slug>     # start
quarto render posts/<slug>/index.qmd                # inner loop — ONE post
quarto preview                                      # whole site, live reload
quarto render                                       # full build (frozen posts skip execution)
```

Rendering a single file is the normal inner loop. Reach for a full `quarto render` before publishing,
not while writing.

`draft: true` keeps a post out of every listing, the RSS feed, search, and the sitemap. Verified on
Quarto 1.9.38: the default `draft-mode` also emits the page itself as an **empty HTML document** — 90
bytes, no content — in `quarto render` *and* in `quarto preview`. Draft prose and results never leave the
machine, which is the safe default for a public repo.

The practical consequence: **you cannot read a draft in the browser while `draft: true` is set.** So the
normal writing workflow is to leave the flag off and simply not publish; `draft: true` is for parking a
post that must stay unpublishable while it sits in the repo. To read a parked draft, comment the flag out
temporarily. (Setting `draft-mode: unlinked` in `_quarto.yml` would make drafts viewable at their direct
URL — but it also deploys them to the public site, unlinked. Not done, deliberately.)

`posts/bootstrap-small-samples/` is a live draft and exists partly as a standing check that this holds.

Post frontmatter should stay minimal — `title`, `description`, `date`, `categories`, `engine`. Everything
else (author, toc, code folding, figure sizes, reading time) comes from `posts/_metadata.yml`, so a
site-wide reading change is one edit there rather than N edits across posts.

`description:` is not optional. It is what appears on hub listings and in RSS, and for most readers it is
the only thing they will read. Make it the claim, not a teaser.

## Publishing

```powershell
quarto publish gh-pages
```

Renders **locally** and pushes the built site to the `gh-pages` branch. Live at
<https://batestguy.github.io/QuartoWebsite-blog-others/>.

**`quarto publish` rewrites `.gitignore`.** It re-appends `/.quarto/` and `**/*.quarto_ipynb` whenever
they are absent, which is why those two lines sit there duplicating rules already covered by `.quarto/`
and `**/*.quarto_ipynb*` higher up. Deleting them does not clean anything — they return on the next
publish. Leave them. Note the starred pattern is the one that actually works: an interrupted render
leaves `index.quarto_ipynb_1`, `_2`, … which Quarto's own unstarred pattern misses.

**Deliberately not GitHub Actions.** CI would have to reconstruct the R and Python environments on every
push, and with 1065 unpinned R packages that is a build that works until the day it doesn't. Local render
plus committed `_freeze` sidesteps it. Revisit only after `renv` lands.

## Toolchain

Quarto **1.9.38** on `PATH`. It bundles Pandoc, Typst, Deno, and Dart Sass — do not install those
separately.

**R 4.5.2** — invoke as **`Rscript`**. Bare `R` is a PowerShell alias for `Invoke-History` and will not
start R. Used here: `ggiraph`, `plotly`, `ggplot2`, `knitr`, `downlit`. There is **no `IRkernel`**, so R
cannot go through Jupyter — R chunks run via Quarto's knitr engine only.

**Python** — the workhorse env is `ds-general` (3.12, `C:\Users\TOSHIBA\ds-general\`), reached in posts by
kernel name (see rule 2). Bare `python` is `C:\Python314\python.exe` and is the *wrong* interpreter for
this project. For one-off scripts outside Quarto:

```powershell
& C:\Users\TOSHIBA\ds-general\python.exe script.py
```

`conda activate` is a no-op on this box — use full paths or `conda run -n <env> python …`.

Interactivity is **client-side only** — plotly, ggiraph, Vega-Lite. There is no Shiny or Dash server, by
decision. Anything requiring a backend does not belong here.

See `ENVIRONMENTS.md` for the full machine map; read its TRAPS section before running anything unfamiliar.

> `ENVIRONMENTS.md` and `New Text Document.txt` are **local-only and gitignored on purpose** — this repo
> is public, and the machine map is a reconnaissance document to anyone who is not working on this box.
> They exist on disk next to this file. Do not `git add -f` them.

`_quarto.yml` pins `render: ["**/*.qmd"]` for the same reason. Quarto renders every `.md` in a project by
default, so without that line `CLAUDE.md`, `CATEGORIES.md` and `ENVIRONMENTS.md` would all be built into
`_site/` and published as public pages — gitignoring a file keeps it out of the *repo*, not out of the
*rendered site*. Do not widen that glob.

## Where this lives, and why it moved

**The project lives at `C:\Users\TOSHIBA\quarto-blog` (SSD, NTFS).** It was scaffolded on
`D:\QuartoWebsite-blog-others` and moved on 2026-08-12 after measurement, not preference:

| | write 500 small files | delete them |
|---|---|---|
| `C:` Samsung SSD, NTFS | **770 files/sec** | 0.2 s |
| `D:` USB stick, FAT32 | **5 files/sec** | 15.8 s |

A full `quarto render` writes 400+ `site_libs` files plus the whole `_site` tree. At 5 files/sec that is
a multi-minute build dominated entirely by I/O; on `C:` the same cold build is ~90 s and an incremental
`quarto preview` reload is seconds. None of that gap is R or Python — execution is frozen either way.

Consequences of NTFS: symlinks work, no 4 GB file cap, and **`safe.directory` is no longer needed** —
that workaround was a FAT32/removable-drive artifact (`ENVIRONMENTS.md` TRAP #1).

A stale copy may still exist at `D:\QuartoWebsite-blog-others`. It is **not** the working tree — do not
edit it, and do not treat it as the backup. The GitHub remote is the backup; push often.

Still true regardless of drive: **never create a venv or conda env inside the project folder.** A venv at
`D:\ds-ml-env` was lost exactly that way. Reference the existing envs by absolute path.

## Deferred, with a trigger

`renv::init()` and a `requirements.txt` for `ds-general` are **not** done yet. `_freeze` protects
*already-published* posts; it does nothing for a post being actively written when a package changes
underneath it.

Pin when either: (a) a `--no-freeze` re-render produces different numbers than the frozen output, or
(b) the site moves to CI. Note `targets`, `arrow`, `duckdb`, and `RSQLite` are **not** installed for R;
DuckDB and Polars are Python-only on this machine.

## Open threads (as of 2026-11-18)

State at the end of the transition-table session. `main` is at `4ea101f` and in sync with
`origin/main`; `gh-pages` was deployed from it at `ff87916`, and the live site is **current** —
index and all three posts return 200, and the served HTML was spot-checked for this session's content
rather than trusted from `_site`. The working tree is clean apart from an untracked
`New general rules.txt` at the repo root, which is local-only and must stay uncommitted.

### Start here

**There is no outstanding deploy**, which is the reverse of last session's opening line. What the
three posts now look like:

- `posts/how-big-should-the-spoon-be/` — six sections, four figures, tail `.dual` block.
- `posts/nigeria-violence-2015-2025/` — the worked analysis, five tail pairs, VOA photo after `## Claim`.
- `posts/standard-error-plainly/` — **the format for the whole book stream**: photo, `## Claim`,
  `## What it means in English`, one `.transition` table (Code / Maths / English), sources callout.
  The rules for it live in `.claude/rules/posts.md` under "Books posts". Its only chunk is
  `include: false`, so there are no `div.cell`s and the `engine` chip is correctly **absent** — the
  band reads `output frozen` and the tags, not `engine R`. That is the strict-detection rule working,
  not a regression; do not loosen it to bring the chip back.
- **Topic tags** are frontmatter `tags:` only, rendered by `theme/post-tags.lua` (to a hidden div) and
  `theme/post-meta.html` (to chips). All three posts carry three tags each.

Two traps this session lost time to, both now recorded where the next author will hit them:

- **Figure heights, one control per figure.** plotly paints at its own `layout(height = …)` while
  Quarto sizes the widget *box* from `fig.asp`/`fig-height`. When they disagree the SVG spills out and
  paints over the top half of the caption — which is in the DOM at 15px and grey the whole time, so it
  reads as "the caption is missing". Use `#| fig-height:` and no `height=`. The comment above the
  caption rule in `theme/_post-components.scss` carries the measurements.
- **`length(m)` is not `n`.** The first render of the standard-error table took coverage over
  `sqrt(length(m))` — 4,000 draws — instead of `sqrt(n)`, and printed 0.12/0.24/0.46 for three sample
  sizes. It looked like evidence. Numbers in a frozen post now come out of the chunk, so when a table
  reads oddly, read the chunk before believing the table.

Everything below is a decision left open, each deliberate rather than forgotten:

- **Casella & Berger never use the phrase "standard error" in §5.2.** Theorem 5.2.6(b) on p. 214
  derives `Var X̄ = σ²/n` and the book stops at the variance; the name first appears in §10.1.4,
  "Bootstrap Standard Errors", p. 478. `posts/standard-error-plainly` says "reach the standard error
  through variance algebra", which is true in substance and not in their words. A one-line footnote in
  the "Where this comes from" callout was offered and not added — the post overclaims by one
  chapter until it is.
- **The About page is very tall on mobile** — ~11,000px, because "Areas I work in" is 45 dense
  bullets inside the `$measure` prose column. The first-screen behaviour is unaffected (the
  statement and bio are above the fold; verified at 390x844). If it needs shortening, the options
  are a two-column layout for those lists at desktop width, or moving them to their own page.
- **`prp-command-center` is listed on `projects.qmd`** and is an explicitly partisan campaign tool.
  It is already public on GitHub, so listing it exposes nothing new, but it is a positioning choice
  on a page doing professional credentialing. Flagged, not resolved.
- **`messi-vs-ronaldo-r` was made public on 2026-08-15** and now leads "Research and modelling" on
  `projects.qmd`. It carries **no licence** — `licenseInfo` is null and its README says not to assume
  permission to redistribute — so public here means readable, not reusable. Adding a licence is a
  separate decision that has not been made.
- **The two names are still split** — legal name on `about.qmd`, `Batesthommie` everywhere else.
  See the About section above; this is intended.
