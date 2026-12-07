"""Render the 1920x1080 frames for the Henry-claim video from the published post.

Left column of every split screen is a caption; the right column is a crop of the
real rendered page (video/assets/post-2x-full.png, captured at device pixel ratio 2
from _site/posts/thierry-henry-november-dip/index.html). Nothing is redrawn by hand.

Everything is laid out at 2x and downsampled once, so type is antialiased properly.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "frames"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
S = 2  # supersample factor

FONTS = Path("C:/Windows/Fonts")
SERIF = FONTS / "georgia.ttf"
SERIF_B = FONTS / "georgiab.ttf"
SERIF_I = FONTS / "georgiai.ttf"
MONO = FONTS / "consola.ttf"
MONO_B = FONTS / "consolab.ttf"
SANS_B = FONTS / "segoeuib.ttf"
SANS = FONTS / "segoeui.ttf"

INK = "#24292f"
MUTED = "#57606a"
TEAL = "#0f766e"
RULE = "#e3e7eb"
PAPER = "#ffffff"
PANEL = "#e9edf0"

_PAGE = None


def page():
    """The DPR-2 capture of the rendered post, opened on first use only."""
    global _PAGE
    if _PAGE is None:
        _PAGE = Image.open(ASSETS / "post-2x-full.png")
    return _PAGE


def font(path, size):
    return ImageFont.truetype(str(path), size * S)


def wrap(draw, text, f, width):
    words = text.split()
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if draw.textlength(trial, font=f) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def draw_para(draw, text, f, x, y, width, fill, leading):
    for line in wrap(draw, text, f, width):
        draw.text((x, y), line, font=f, fill=fill)
        y += leading
    return y


def crop_css(box):
    """Crop a CSS-pixel box out of the 2x page capture."""
    x0, y0, x1, y1 = box
    return page().crop((int(x0 * 2), int(y0 * 2), int(x1 * 2), int(y1 * 2)))


# ---------------------------------------------------------------- white slides

SLIDES = [
    (
        "THE CLAIM",
        "So what did Henry mean exactly?",
        "Henry remembers his national-team coaches warning him about a dip in November. "
        "There are three ways to read it.",
    ),
    (
        "READING ONE",
        "Everyone plays worse in November.",
        "The month is simply a bad one for footballers, and it is bad for all of them. So "
        "you can name any player at all and his November should sit below his other "
        "months.",
    ),
    (
        "READING TWO",
        "The players at big clubs fade.",
        "This is the version people usually mean. The best clubs play midweek in Europe, "
        "then again at the weekend, and the international break takes the rest. The legs "
        "go and the ratings follow.",
    ),
    (
        "READING THREE",
        "A player plays worse than he does himself.",
        "Take one player and compare his November with the same player's other months "
        "that season. His own level, his club and his league drop out of the comparison.",
    ),
    (
        "THE CHOICE",
        "Reading three is the one we tested.",
        "Reading one is about the month and about everyone, so the average moves whenever "
        "the lineup changes \u2014 a winger starting for a rested striker looks like a drop "
        "in form. Reading two picks players by their club, and form is part of how a club "
        "gets picked, so half the answer is already in the question. Reading three compares "
        "a player with himself, so his level, club and position are the same on both sides, "
        "and only the month can explain a gap.",
    ),
]


def render_slide(idx, total, kicker, head, body):
    im = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(im)

    x = 220 * S
    label = f"{kicker}  \u00b7  {idx} / {total}"
    d.text((x, 250 * S), label, font=font(MONO, 19), fill=TEAL)
    d.line([(x, 300 * S), (x + 72 * S, 300 * S)], fill=TEAL, width=3 * S)

    fh = font(SANS_B, 62)
    y = 360 * S
    for line in wrap(d, head, fh, 1450 * S):
        d.text((x, y), line, font=fh, fill=INK)
        y += 78 * S

    y += 34 * S
    draw_para(d, body, font(SERIF, 36), x, y, 1440 * S, INK, 56 * S)

    # thin footer rule and the site as the source
    d.line([(x, 980 * S), ((W - 220) * S, 980 * S)], fill=RULE, width=2 * S)
    d.text((x, 1000 * S), "batestguy.github.io/QuartoWebsite-blog-others",
           font=font(MONO, 15), fill=MUTED)

    return im.resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- split screen

# (kicker, title, body, source chip, css crop box)
CARDS = [
    (
        "THE DRAW",
        "Chosen by seed, not by reputation",
        "25 players per league, per position, per season. Eight leagues, three seasons, "
        "96 strata. Sorted by player id before sampling, so the draw depends on the seed "
        "and the frame \u2014 never on the order a request came back.",
        "scripts/sample.py \u00b7 the seeded draw",
        (96, 2835, 628, 3078),
    ),
    (
        "THE DATA",
        "72,940 rated matches",
        "One row per player-match: date, competition, opponent, minutes, rating. The "
        "month is never stored on its own \u2014 it is read off the date, so it cannot "
        "contradict itself. The first six rows are on the right.",
        "data/ratings.csv \u00b7 first six rows",
        (96, 1965, 628, 2425),
    ),
    (
        "THE MONTH CURVE",
        "November is an ordinary month",
        "Give every player-season a zero at his own average, and November sits 0.026 "
        "points above it. The plausible range runs from \u22120.009 to +0.061, and that "
        "includes zero. August is the best month and April the worst. November is neither.",
        "index.qmd \u00b7 Figure 1",
        (96, 3712, 628, 4000),
    ),
    (
        "EACH PLAYER AGAINST HIMSELF",
        "The bell is centred on zero",
        "147 player-seasons, each one November against that same player's other months. "
        "The average gap is +0.039 points and the plausible range runs from \u22120.030 to "
        "+0.108. Wide, because a player compared with himself is the only control here.",
        "index.qmd \u00b7 Figure 2",
        (96, 5612, 628, 5992),
    ),
    (
        "THE MODEL",
        "The schedule is not doing the work",
        "Now compare like with like: same opponent strength, same minutes, same "
        "competition, same home or away, same position, league and season. November is "
        "still +0.017. All of that matching moved the number by 0.012 \u2014 the fixtures "
        "were never doing the work.",
        "index.qmd \u00b7 Table 1",
        (96, 6780, 628, 6900),
    ),
    (
        "THE PESSIMISTIC BOUND",
        "Even the worst case stays inside \u00b10.10",
        "Now the unfair version. Treat every player short of 450 November minutes as though "
        "he had played his own worst tenth of matches. The estimate falls to \u22120.070, "
        "range \u22120.087 to \u22120.054. Even then it stays inside \u00b10.10.",
        "index.qmd \u00b7 Figure 3",
        (96, 7148, 628, 7548),
    ),
    (
        "WHERE A DIP WOULD HIDE",
        "Thirty cells, and none of them survives",
        "Thirty comparisons, league by position. Three of them clear zero on their own, "
        "and none of those three survives the correction you need when you look thirty "
        "times. That is what chance looks like. The post does not pick a winner.",
        "index.qmd \u00b7 Figure 4",
        (96, 7955, 628, 8448),
    ),
    (
        "WHO DISAPPEARS IN NOVEMBER",
        "November is busier, not emptier",
        "More player-seasons reach 450 minutes in November than in an ordinary month \u2014 "
        "11.1% against 7.4% \u2014 and a November month averages 211 minutes of football, "
        "an ordinary month 174. November is the month the regulars play, so the players it "
        "loses are not hiding a bad one.",
        "index.qmd \u00b7 Figure 5",
        (96, 8758, 628, 9168),
    ),
    (
        "THE VERDICT",
        "No meaningful dip",
        "The rule was fixed before the numbers arrived: a dip means 0.10 points or more. "
        "Fully adjusted, the range is +0.001 to +0.034, all of it inside that. The dip a "
        "pundit means by \u201cform drops\u201d is not in this data.",
        "index.qmd \u00b7 The verdict",
        (96, 9230, 628, 9460),
    ),
]

# ---------------------------------------------------------------- the outro

POSTS = ROOT.parent / "posts"

OUTRO_BG = "#161a1e"
OUTRO_INK = "#f1f4f6"
OUTRO_MUTED = "#9aa4ae"
OUTRO_TEAL = "#5eead4"

# The closing card is the only frame that is not white, which is what makes it
# read as an ending rather than as another beat of the argument.
OUTRO = {
    "kicker": "MORE LIKE THIS",
    "headline": "There is more where this came from.",
    "body": "Every post on the site is worked out the same way: the data, the code, "
            "the figures, and the reasoning in plain words. Henry's November is one "
            "post. These are three others.",
    "site": "batestguy.github.io/QuartoWebsite-blog-others",
    "repo": "github.com/batestguy",
    # (still, category, title, vertical focus: 0 keeps the top, 0.5 the centre)
    "cards": [
        (POSTS / "how-big-should-the-spoon-be" / "thumbnail.png",
         "PRIOR SIMULATIONS", "How big should the spoon be?", 0.5),
        (POSTS / "nigeria-violence-2015-2025" / "thumbnail.png",
         "STATS CASES",
         "Which Nigerian states got worse, and their deadliest months", 0.5),
        (POSTS / "standard-error-plainly" / "gauss-1840.jpg",
         "BOOK REVISIONS", "The standard error, derived in bands", 0.10),
    ],
}


def fit_crop(im, w, h, focus):
    """Cover a w x h box with the image, keeping the horizontal centre."""
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - w) // 2
    top = int((im.height - h) * focus)
    return im.crop((left, top, left + w, top + h))


def render_outro():
    im = Image.new("RGB", (W * S, H * S), OUTRO_BG)
    d = ImageDraw.Draw(im)

    x = 160 * S
    d.text((x, 104 * S), OUTRO["kicker"], font=font(MONO, 19), fill=OUTRO_TEAL)
    d.line([(x, 146 * S), (x + 72 * S, 146 * S)], fill=OUTRO_TEAL, width=3 * S)

    d.text((x, 186 * S), OUTRO["headline"], font=font(SANS_B, 58), fill=OUTRO_INK)
    draw_para(d, OUTRO["body"], font(SERIF, 29), x, 288 * S, 1250 * S,
              OUTRO_MUTED, 44 * S)

    d.text((x, 436 * S), OUTRO["site"], font=font(MONO_B, 27), fill=OUTRO_TEAL)
    d.text((x + d.textlength(OUTRO["site"], font=font(MONO_B, 27)) + 30 * S, 436 * S),
           OUTRO["repo"], font=font(MONO, 27), fill=OUTRO_MUTED)

    # ---- three covers, each a still from a real post
    card_w, card_h = 506, 300
    gap = int((W - 2 * 160 - 3 * card_w) / 2)
    top = 546
    for i, (still, category, title, focus) in enumerate(OUTRO["cards"]):
        cx = 160 + i * (card_w + gap)
        shot = fit_crop(Image.open(still).convert("RGB"), card_w * S, card_h * S, focus)
        im.paste(shot, (cx * S, top * S))
        d.rectangle([cx * S, top * S, (cx + card_w) * S - 1, (top + card_h) * S - 1],
                    outline="#2b3238", width=2 * S)

        d.text((cx * S, (top + card_h + 28) * S), category,
               font=font(MONO, 15), fill=OUTRO_TEAL)
        y = (top + card_h + 54) * S
        for line in wrap(d, title, font(SANS_B, 23), card_w * S):
            d.text((cx * S, y), line, font=font(SANS_B, 23), fill=OUTRO_INK)
            y += 31 * S

    d.line([(x, 1002 * S), ((W - 160) * S, 1002 * S)], fill="#2b3238", width=2 * S)
    d.text((x, 1022 * S), "Batesthommie  \u00b7  data, code and the reasoning in between",
           font=font(MONO, 15), fill=OUTRO_MUTED)

    return im.resize((W, H), Image.LANCZOS)


LEFT_W = 760
PAD = 62
PANEL_X = LEFT_W + 34
PANEL_R = W - 34
PANEL_T, PANEL_B = 70, 1000

# The post's content column, measured off the 1440-wide capture.
CONTENT_L, CONTENT_R = 200, 1240
CONTENT_W = CONTENT_R - CONTENT_L

INSET = 16
SHOT_W = PANEL_R - PANEL_X - 2 * INSET          # CSS px
SHOT_H = PANEL_B - PANEL_T - 2 * INSET
# Window height so the page crop exactly fills the panel at 1:1 CSS scale.
WIN_H = CONTENT_W * SHOT_H / SHOT_W


def render_card(i, total, kicker, title, body, chip, box):
    im = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(im)

    # ---- left: the caption
    x = PAD * S
    d.text((x, 96 * S), "OUR RESULTS", font=font(MONO, 17), fill=MUTED)
    idx_txt = f"{i + 1:02d} / {total:02d}"
    d.text((LEFT_W * S - PAD * S - d.textlength(idx_txt, font=font(MONO, 17)), 96 * S),
           idx_txt, font=font(MONO, 17), fill=MUTED)
    d.line([(x, 136 * S), (x + 56 * S, 136 * S)], fill=TEAL, width=3 * S)

    y = 176 * S
    d.text((x, y), kicker, font=font(SANS_B, 17), fill=TEAL)
    y += 40 * S

    ft = font(SANS_B, 38)
    for line in wrap(d, title, ft, (LEFT_W - 2 * PAD) * S):
        d.text((x, y), line, font=ft, fill=INK)
        y += 50 * S

    y += 26 * S
    draw_para(d, body, font(SERIF, 26), x, y, (LEFT_W - 2 * PAD) * S, INK, 40 * S)

    # ---- right: a window onto the real page, centred on the element
    d.rectangle([PANEL_X * S, PANEL_T * S, PANEL_R * S, PANEL_B * S], fill=PANEL)

    _, y0, _, y1 = box
    centre = (y0 + y1) / 2
    top = centre - WIN_H / 2
    top = max(0, min(top, 16000 - WIN_H))

    shot = crop_css((CONTENT_L, top, CONTENT_R, top + WIN_H))
    shot = shot.resize((SHOT_W * S, SHOT_H * S), Image.LANCZOS)
    im.paste(shot, ((PANEL_X + INSET) * S, (PANEL_T + INSET) * S))

    d.text((PANEL_X * S + INSET * S, (PANEL_B + 26) * S), chip,
           font=font(MONO, 15), fill=MUTED)

    return im.resize((W, H), Image.LANCZOS)


def slide_images():
    return [render_slide(i + 1, len(SLIDES), *s) for i, s in enumerate(SLIDES)]


def card_images():
    return [render_card(i, len(CARDS), *c) for i, c in enumerate(CARDS)]


_OUTRO = None


def outro_images():
    """Rendered once and reused: assemble.py asks for this twice."""
    global _OUTRO
    if _OUTRO is None:
        _OUTRO = [render_outro()]
    return _OUTRO


def main():
    for i, im in enumerate(slide_images(), start=1):
        im.save(OUT / f"slide_{i}.png")
    for i, im in enumerate(card_images(), start=1):
        im.save(OUT / f"card_{i}.png")
    outro = outro_images()
    for i, im in enumerate(outro, start=1):
        im.save(OUT / f"outro_{i}.png")
    print(f"wrote {len(SLIDES)} slides, {len(CARDS)} cards and {len(outro)} outro "
          f"to {OUT}")


if __name__ == "__main__":
    main()
