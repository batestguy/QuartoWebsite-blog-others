"""Build video/caption-script.html — the editable caption sheet for the video.

Every stage of the video is one block: the screenshot exactly as it will appear,
then the kicker, headline, body and source chip as editable text. The page is
self-contained (images inlined) so it opens anywhere, offline, and the edits can
be saved back out as a copy of the same file.

The text is not a copy: it is read from build_frames.SLIDES / CARDS, and the
screenshots are rendered by the same functions that render the video frames, so
this document and the video cannot drift apart.
"""

import base64
import io
from pathlib import Path

from PIL import Image

import assemble
import build_frames

HERE = Path(__file__).resolve().parent
OUT = HERE / "caption-script.html"

CLAIM_STILL = HERE / "assets" / "chk_5.png"

THUMB_W = 1040
THUMB_H = int(THUMB_W * 9 / 16)


def data_uri(im):
    im = im.convert("RGB").resize((THUMB_W, THUMB_H), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def mmss(t):
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def stage(n, kind, start, dur, img, kicker, head, body, chip=None):
    fields = [("kicker", "Kicker", kicker, "kick"),
              ("headline", "Headline", head, "head"),
              ("body", "Caption body", body, "body")]
    if chip is not None:
        fields.append(("chip", "Source chip", chip, "chip"))

    parts = []
    for key, label, value, cls in fields:
        parts.append(
            f'<label for="s{n}-{key}">{label}</label>'
            f'<div class="{cls}" id="s{n}-{key}" data-field="{key}" '
            f'contenteditable="true" spellcheck="false">{esc(value)}</div>'
        )
    return f"""
<section class="stage" id="stage-{n}" data-stage="{n}" data-kind="{kind}"
         data-duration="{dur:g}">
  <div class="meta">
    <span>Stage {n} &middot; {kind}</span>
    <span>{mmss(start)} &rarr; {mmss(start + dur)} &middot; {dur:g}s on screen</span>
  </div>
  <img class="shot" alt="Screenshot of stage {n}" src="{data_uri(img)}">
  <div class="fields">
    {''.join(parts)}
    <label for="s{n}-notes">Notes for Buffy</label>
    <textarea id="s{n}-notes" data-field="notes"
      placeholder="What should this say instead? Anything you want changed — a word, the whole caption, or &quot;cut this line&quot;."></textarea>
  </div>
</section>"""


def main():
    slides = build_frames.slide_images()
    cards = build_frames.card_images()

    stages = []
    t = 0.0
    n = 0

    n += 1
    stages.append(stage(
        n, "the claim (CBS clip)", t, assemble.CLAIM_SECONDS,
        Image.open(CLAIM_STILL),
        "spoken, no caption",
        "The claim itself, in Henry's own voice",
        "35 seconds of the original clip with its own commentary. Nothing is written "
        "over it: the viewer hears the pundit before the video says a word.",
        chip="CBS Sports Golazo / UCL Today",
    ))
    t += assemble.CLAIM_SECONDS

    for dur, (kicker, head, body), im in zip(assemble.SLIDE_SECONDS,
                                             build_frames.SLIDES, slides):
        n += 1
        stages.append(stage(n, f"white slide {n - 1} of {len(slides)}",
                            t, dur, im, kicker, head, body))
        t += dur

    for (kicker, head, body, chip, _box), im in zip(build_frames.CARDS, cards):
        n += 1
        stages.append(stage(n, "split screen", t, assemble.CARD_SECONDS,
                            im, kicker, head, body, chip=chip))
        t += assemble.CARD_SECONDS

    for im in build_frames.outro_images():
        n += 1
        stages.append(stage(n, "closing card", t, assemble.OUTRO_SECONDS, im,
                            build_frames.OUTRO["kicker"],
                            build_frames.OUTRO["headline"],
                            build_frames.OUTRO["body"],
                            chip=f"{build_frames.OUTRO['site']}  \u00b7  "
                                 f"{build_frames.OUTRO['repo']}"))
        t += assemble.OUTRO_SECONDS

    total = t

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Henry video &mdash; caption script</title>
<style>
  :root {{
    --ink: #24292f; --muted: #57606a; --teal: #0f766e;
    --rule: #e3e7eb; --wash: #f6f8fa; --paper: #fff;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--wash); color: var(--ink);
    font: 16px/1.55 Georgia, Cambria, serif;
  }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 0 20px 80px; }}
  header.top {{ background: var(--paper); border-bottom: 1px solid var(--rule); padding: 34px 0 26px; margin-bottom: 8px; }}
  h1 {{ font: 600 27px/1.25 "Segoe UI", system-ui, sans-serif; margin: 0 0 10px; }}
  h2 {{ font: 600 15px/1 "Segoe UI", sans-serif; letter-spacing: .08em;
        text-transform: uppercase; color: var(--muted); margin: 34px 0 12px; }}
  .sub {{ color: var(--muted); font-size: 15px; margin: 0 0 14px; max-width: 74ch; }}
  .sub b {{ color: var(--ink); }}
  .bar {{
    position: sticky; top: 0; z-index: 9; background: rgba(255,255,255,.97);
    border-bottom: 1px solid var(--rule); padding: 11px 0; margin-bottom: 18px;
  }}
  .bar .wrap {{ padding-bottom: 0; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
  button {{
    font: 600 13px/1 "Segoe UI", sans-serif; padding: 10px 15px; border-radius: 4px;
    border: 1px solid var(--teal); background: var(--teal); color: #fff; cursor: pointer;
  }}
  button.ghost {{ background: #fff; color: var(--teal); }}
  button:active {{ transform: translateY(1px); }}
  #status {{ font: 13px/1 "Segoe UI", sans-serif; color: var(--muted); }}
  .stage {{
    background: var(--paper); border: 1px solid var(--rule); border-radius: 6px;
    margin: 20px 0; overflow: hidden;
  }}
  .meta {{
    display: flex; justify-content: space-between; gap: 12px; padding: 12px 22px;
    font: 12px/1 ui-monospace, Consolas, monospace; letter-spacing: .06em;
    text-transform: uppercase; color: var(--muted);
  }}
  .shot {{ display: block; width: 100%; height: auto; border-top: 1px solid var(--rule);
           border-bottom: 1px solid var(--rule); background: #fff; }}
  .fields {{ padding: 6px 22px 24px; }}
  label {{
    display: block; font: 600 11px/1 "Segoe UI", sans-serif; letter-spacing: .09em;
    text-transform: uppercase; color: var(--muted); margin: 16px 0 6px;
  }}
  [contenteditable], textarea {{
    padding: 9px 12px; border: 1px dashed #c7ced6; border-radius: 4px;
    background: #fcfffe; outline: none; white-space: pre-wrap;
  }}
  [contenteditable]:focus, textarea:focus {{
    border-color: var(--teal); background: #fff;
    box-shadow: 0 0 0 3px rgba(15,118,110,.12); border-style: solid;
  }}
  .kick {{ font: 600 12px/1.4 "Segoe UI", sans-serif; letter-spacing: .08em;
           text-transform: uppercase; color: var(--teal); }}
  .head {{ font: 600 21px/1.3 "Segoe UI", sans-serif; }}
  .body {{ font-size: 17px; }}
  .chip {{ font: 13px/1.4 ui-monospace, Consolas, monospace; color: var(--muted); }}
  textarea {{ width: 100%; min-height: 60px; font: 14px/1.5 Georgia, serif; resize: vertical; }}
  .note {{ font-size: 14px; color: var(--muted); }}
  @media print {{
    .bar, header.top {{ position: static; }}
    button, #status {{ display: none; }}
    .stage {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>

<header class="top"><div class="wrap">
  <h1>Henry video &mdash; caption script</h1>
  <p class="sub">Every stage of the cut, in order. Under each screenshot is the
  text that appears beside it, already editable: click a caption and type over
  it. The <b>Notes for Buffy</b> box at the bottom of a stage is for
  instructions rather than replacement text &mdash; &ldquo;cut this line&rdquo;,
  &ldquo;too long for 7 seconds&rdquo;, &ldquo;say this in plainer words&rdquo;.</p>
  <p class="sub">When you are done, press <b>Save my edits</b>. It downloads a
  copy of this same page with your new captions in it; send that file back.
  <b>Copy all captions</b> gives the plain text if you would rather paste it.
  Nothing here rebuilds the video &mdash; that waits until the words are settled.</p>
  <p class="sub note">Total runtime {mmss(total)} ({total:.1f}s):
  {assemble.CLAIM_SECONDS:g}s of clip, {sum(assemble.SLIDE_SECONDS):.1f}s of white
  slides, {len(build_frames.CARDS) * assemble.CARD_SECONDS:.1f}s of split screen,
  {len(build_frames.outro_images()) * assemble.OUTRO_SECONDS:.1f}s of closing card.
  Each stage shows when it starts and how long it is on screen, so a caption is
  always being judged against the time it has.</p>
</div></header>

<div class="bar"><div class="wrap">
  <button id="save">Save my edits</button>
  <button id="copy" class="ghost">Copy all captions</button>
  <span id="status"></span>
</div></div>

<div class="wrap">
{''.join(stages)}
</div>

<script>
(function () {{
  var status = document.getElementById('status');

  function say(msg) {{
    status.textContent = msg;
    setTimeout(function () {{ status.textContent = ''; }}, 4000);
  }}

  document.getElementById('save').addEventListener('click', function () {{
    var html = '<!doctype html>\\n' + document.documentElement.outerHTML;
    var blob = new Blob([html], {{ type: 'text/html;charset=utf-8' }});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'caption-script-edited.html';
    document.body.appendChild(a);
    a.click();
    a.remove();
    say('Downloaded caption-script-edited.html');
  }});

  document.getElementById('copy').addEventListener('click', function () {{
    var out = [];
    document.querySelectorAll('.stage').forEach(function (st) {{
      var n = st.dataset.stage;
      var meta = st.querySelector('.meta span').textContent;
      var get = function (k) {{
        var el = st.querySelector('[data-field="' + k + '"]');
        return el ? el.textContent.trim() : '';
      }};
      out.push('STAGE ' + n + ' — ' + meta);
      out.push('kicker:   ' + get('kicker'));
      out.push('headline: ' + get('headline'));
      out.push('caption:  ' + get('body'));
      if (get('chip')) out.push('chip:     ' + get('chip'));
      if (get('notes')) out.push('notes:    ' + get('notes'));
      out.push('');
    }});
    navigator.clipboard.writeText(out.join('\\n')).then(function () {{
      say('All captions copied to the clipboard');
    }}, function () {{
      say('Clipboard blocked — use Save my edits instead');
    }});
  }});
}})();
</script>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    size_mb = OUT.stat().st_size / 1e6
    print(f"wrote {OUT} ({size_mb:.1f} MB, {len(stages)} stages, {total:.1f}s)")


if __name__ == "__main__":
    main()
