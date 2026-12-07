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
        "That is a memory of a warning, not a number he published. To check it we first "
        "have to write it down as one sentence a dataset can answer \u2014 and there are "
        "three ways to read it.",
    ),
    (
        "READING ONE",
        "Everyone plays worse in November.",
        "The month is simply a bad one for footballers, and it is bad for all of them. On "
        "this reading you can name any player at all and his November should sit below his "
        "other months. Nobody is exempt.",
    ),
    (
        "READING TWO",
        "The players at big clubs fade.",
        "This is the version people usually mean. The best clubs play midweek in Europe, "
        "then again at the weekend, and the international break takes the rest. The legs "
        "go first and the ratings follow. If that is the story, the dip should show at "
        "those clubs and hardly anywhere else.",
    ),
    (
        "READING THREE",
        "A player plays worse than he does himself.",
        "Take one player and compare his November with the same player's other months "
        "that season. His own level, his club and his league drop out of the comparison, "
        "because they are the same on both sides. Only the month is left to explain the "
        "gap.",
    ),
    (
        "THE CHOICE",
        "Reading three is the one we tested.",
        "Reading three is the one a dataset can answer without the answer baked in. "
        "Reading one keeps the player's own level in the mix: a winger playing in November "
        "in place of a striker moves the average with nobody's form changing. Reading two "
        "needs the club, and form helps decide the club, so it explains itself. So the "
        "test makes each player his own control \u2014 then adds opponent, minutes, "
        "competition and season on top, and the number barely moves.",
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
        "One row per player-match: date, competition, opponent, minutes, rating. No "
        "November column \u2014 the month is read off the date when the model is fitted, so "
        "a match cannot be November in one file and December in another.",
        "data/ratings.csv \u00b7 first six rows",
        (96, 1965, 628, 2425),
    ),
    (
        "THE MONTH CURVE",
        "November is an ordinary month",
        "Indexed to each player's own year, November sits +0.026 rating points from his "
        "average, interval \u22120.009 to +0.061. August is the high at +0.053; April is the "
        "low at \u22120.053. November is neither.",
        "index.qmd \u00b7 Figure 1",
        (96, 3712, 628, 4000),
    ),
    (
        "EACH PLAYER AGAINST HIMSELF",
        "The bell is centred on zero",
        "November minus the same player's other months: +0.039 points, 95% interval "
        "\u22120.030 to +0.108, across 147 player-seasons. That interval is wide because the "
        "player is the only control. The model uses every match.",
        "index.qmd \u00b7 Figure 2",
        (96, 5612, 628, 5992),
    ),
    (
        "THE MODEL",
        "The schedule is not doing the work",
        "Add opponent strength, minutes, competition type, home advantage, position, league "
        "and season, with a random intercept per player: +0.017 points. Adjustment moves "
        "the estimate by 0.012, so the fixtures explain almost none of it.",
        "index.qmd \u00b7 Table 1",
        (96, 6780, 628, 6900),
    ),
    (
        "THE PESSIMISTIC BOUND",
        "Even the worst case stays inside \u00b10.10",
        "Count every player short of 450 November minutes as though he had scored his own "
        "tenth percentile and the estimate falls to \u22120.070, interval \u22120.087 to "
        "\u22120.054. That is the cost of the players who disappear.",
        "index.qmd \u00b7 Figure 3",
        (96, 7148, 628, 7548),
    ),
    (
        "WHERE A DIP WOULD HIDE",
        "Thirty cells, and none of them survives",
        "Split by league and position: three cells clear zero on their own, and none of "
        "those three survives Benjamini\u2013Hochberg at 5%. Thirty looks is what chance "
        "looks like. The post does not pick a winner.",
        "index.qmd \u00b7 Figure 4",
        (96, 7955, 628, 8448),
    ),
    (
        "WHO DISAPPEARS IN NOVEMBER",
        "November is busier, not emptier",
        "11.1% of player-seasons reach 450 minutes in November, against 7.4% in the average "
        "other month: 211 minutes against 174. The players who drop out of November are not "
        "hiding a dip.",
        "index.qmd \u00b7 Figure 5",
        (96, 8758, 628, 9168),
    ),
    (
        "THE VERDICT",
        "No meaningful dip",
        "The rule was fixed before the estimate: a meaningful dip is 0.10 points or more. "
        "The adjusted 90% interval is +0.001 to +0.034, wholly inside \u00b10.10. A dip the size "
        "a pundit means by \u201cform drops\u201d is not there.",
        "index.qmd \u00b7 The verdict",
        (96, 9230, 628, 9460),
    ),
]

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


def main():
    for i, im in enumerate(slide_images(), start=1):
        im.save(OUT / f"slide_{i}.png")
    for i, im in enumerate(card_images(), start=1):
        im.save(OUT / f"card_{i}.png")
    print(f"wrote {len(SLIDES)} slides and {len(CARDS)} cards to {OUT}")


if __name__ == "__main__":
    main()
