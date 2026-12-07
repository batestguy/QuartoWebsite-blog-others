"""Assemble the Henry-claim video.

0:00 - 0:35   the claim itself, full frame
0:35 - 1:13   white slides: what Henry meant, three readings, the one we tested
1:13 - 2:04   split screen: captions left, our results right, music underneath
2:04 - 2:13   dark closing card: the site, the repo, three other posts

Durations live here, not in build_frames.py, because they are a property of the
cut rather than of the layout. make_script_doc.py imports them, so the caption
sheet always reports the timing of the cut it describes.
"""

import shutil
import subprocess
from pathlib import Path

import build_frames

try:
    from imageio_ffmpeg import get_ffmpeg_exe
    FFMPEG = Path(get_ffmpeg_exe())
except Exception:  # noqa: BLE001 — fall back to the binary this box had
    FFMPEG = Path("E:/Miniconda3/Lib/site-packages/imageio_ffmpeg/binaries/"
                  "ffmpeg-win-x86_64-v9.0.2.exe")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FRAMES = HERE / "assets" / "frames"
WORK = HERE / "work"
WORK.mkdir(exist_ok=True)

CLIP = ROOT / ("Thierry recalls being warned by his national team coaches about "
               "the November dip in form \U0001f440 #UCLToday - CBS Sports "
               "Golazo (360p, h264) (2).mp4")
MUSIC = ROOT / "Blaqbonez- I Love This (Official Visualizer) - Blaqbonez.mp3"
OUT = HERE / "henry-november-dip.mp4"

CLAIM_SECONDS = 35.0
# One entry per slide in build_frames.SLIDES: the question, three readings, the
# reading we tested. The last is longest because it carries the defence.
SLIDE_SECONDS = [6.6, 7.2, 7.8, 7.8, 9.2]
CARD_SECONDS = 5.6
# Long enough to read three titles and the address, not long enough to linger.
OUTRO_SECONDS = 9.5
FPS = 30

assert len(SLIDE_SECONDS) == len(build_frames.SLIDES), (
    "SLIDE_SECONDS and build_frames.SLIDES disagree on how many slides there are"
)


def run(args):
    print("  " + " ".join(str(a) for a in args[:2]) + " ...")
    subprocess.run([str(a) for a in args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def seg(name, args):
    out = WORK / f"{name}.mp4"
    run([FFMPEG, "-y", "-loglevel", "error", *args,
         "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", "-r", str(FPS), out])
    return out


def main():
    parts = []

    # ---- 1. the claim, full frame, its own audio kept for the final mux
    print("claim")
    parts.append(seg("claim", [
        "-ss", "0", "-t", str(CLAIM_SECONDS), "-i", CLIP,
        "-filter_complex",
        "[0:v]split=2[bg][fg];"
        "[bg]scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,gblur=sigma=38,"
        "eq=brightness=-0.10:saturation=0.55[bg2];"
        "[fg]scale=-2:1080:flags=lanczos[fg2];"
        "[bg2][fg2]overlay=(W-w)/2:0:format=auto,setsar=1",
        "-an",
    ]))

    # ---- 2. what Henry meant, and what we tested
    for i, d in enumerate(SLIDE_SECONDS, start=1):
        print(f"slide {i}")
        parts.append(seg(f"slide_{i}", [
            "-loop", "1", "-t", str(d), "-i", FRAMES / f"slide_{i}.png",
            "-vf", f"fps={FPS}",
        ]))

    # ---- 3. split screen
    for i in range(1, len(build_frames.CARDS) + 1):
        print(f"card {i}")
        parts.append(seg(f"card_{i}", [
            "-loop", "1", "-t", str(CARD_SECONDS), "-i", FRAMES / f"card_{i}.png",
            "-vf", f"fps={FPS}",
        ]))

    # ---- 4. the closing card
    for i in range(1, len(build_frames.outro_images()) + 1):
        print(f"outro {i}")
        parts.append(seg(f"outro_{i}", [
            "-loop", "1", "-t", str(OUTRO_SECONDS), "-i", FRAMES / f"outro_{i}.png",
            "-vf", f"fps={FPS}",
        ]))

    listing = WORK / "concat.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))

    print("concat")
    silent = WORK / "silent.mp4"
    run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", listing, "-c", "copy", silent])

    our_part = (sum(SLIDE_SECONDS) + len(build_frames.CARDS) * CARD_SECONDS
                + len(build_frames.outro_images()) * OUTRO_SECONDS)
    total = CLAIM_SECONDS + our_part
    print(f"our part {our_part:.1f}s, total {total:.1f}s")

    # ---- 4. audio: original commentary, then the track under our section
    print("audio + mux")
    fade_out = our_part - 3.0
    run([
        FFMPEG, "-y", "-loglevel", "error",
        "-i", silent, "-i", CLIP, "-i", MUSIC,
        "-filter_complex",
        f"[1:a]atrim=0:{CLAIM_SECONDS},asetpts=N/SR/TB[a1];"
        f"[2:a]atrim=0:{our_part},asetpts=N/SR/TB,"
        f"afade=t=in:st=0:d=1.0,"
        f"afade=t=out:st={fade_out}:d=3.0,"
        f"volume=0.85[a2];"
        f"[a1][a2]concat=n=2:v=0:a=1,"
        f"aresample=48000,apad,atrim=0:{total}[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", OUT,
    ])
    print(f"\nwrote {OUT}")

    # The post embeds this cut from its own folder — nothing under video/ is
    # copied into _site — so the published copy is refreshed here. Left to hand
    # copying, the page would eventually play an older version of the argument.
    published = ROOT / "posts" / "thierry-henry-november-dip" / OUT.name
    shutil.copyfile(OUT, published)
    print("copied to " + str(published.relative_to(ROOT)))


if __name__ == "__main__":
    main()
