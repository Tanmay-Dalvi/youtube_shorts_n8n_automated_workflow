import subprocess
import sys
import os
import textwrap

# ── Paths ───────────────────────────────────────────────────────────────────
AUDIO_PATH  = "/videos/audio.mp3"
OUTPUT_PATH = "/videos/final_short.mp4"
FONT_PATH   = "/assets/fonts/Montserrat-Bold.ttf"
FALLBACK_FONT = "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"  # always in Docker image

def sanitize_for_ffmpeg(text: str) -> str:
    """Escape special chars that break FFmpeg drawtext filter."""
    text = text.replace("\\", "\\\\")
    text = text.replace("'",  "\u2019")   # replace straight apostrophe with curly
    text = text.replace(":",  "\\:")
    text = text.replace("%",  "\\%")
    text = text.replace("[",  "\\[")
    text = text.replace("]",  "\\]")
    return text

def main():
    if len(sys.argv) < 4:
        print("Usage: python3 build_video.py 'Quote' 'Author' '/path/background.jpg'")
        sys.exit(1)

    quote      = sys.argv[1]
    author     = sys.argv[2]
    bg_image   = sys.argv[3]

    # Word-wrap quote to 22 chars per line (fits 9:16 at fontsize 68)
    wrapped_quote = "\n".join(textwrap.wrap(quote, width=22))

    quote_text  = sanitize_for_ffmpeg(wrapped_quote)
    author_text = sanitize_for_ffmpeg(f"— {author}")

    # Pick font: use Montserrat if available, else DejaVu (always present)
    font = FONT_PATH if os.path.exists(FONT_PATH) else FALLBACK_FONT
    print(f"Using font: {font}")

    # ── FFmpeg command ──────────────────────────────────────────────────────
    # Produces a 1080x1920 (9:16) video from static bg image + audio
    # Cinematic look: slight vignette, warm color grade, text centered
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", bg_image,
        "-i", AUDIO_PATH,

        "-vf", (
            # 1. Scale & crop to exact 1080x1920 (9:16 portrait)
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"

            # 2. Cinematic color grade: slight warm tone + contrast
            "eq=contrast=1.1:brightness=-0.04:saturation=0.85,"

            # 3. Vignette overlay (dark edges, cinematic feel)
            "vignette=PI/4,"

            # 4. Semi-transparent dark box behind text (readability)
            "drawbox=x=60:y=ih/2-260:w=iw-120:h=520:"
            "color=black@0.55:t=fill,"

            # 5. Quote text (large, centered, white with shadow)
            f"drawtext=fontfile='{font}'"
            f":text='{quote_text}'"
            ":fontcolor=white"
            ":fontsize=68"
            ":borderw=2:bordercolor=black@0.8"
            ":x=(w-text_w)/2"
            ":y=(h-text_h)/2-40"
            ":line_spacing=18,"

            # 6. Author text (smaller, below quote, slightly translucent)
            f"drawtext=fontfile='{font}'"
            f":text='{author_text}'"
            ":fontcolor=white@0.85"
            ":fontsize=42"
            ":borderw=1:bordercolor=black@0.6"
            ":x=(w-text_w)/2"
            ":y=(h/2)+220"
        ),

        # Audio + video settings
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",           # video ends when audio ends (15-30s natural)
        "-r", "30",
        "-pix_fmt", "yuv420p",
        OUTPUT_PATH
    ]

    print("Building video with FFmpeg...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        size_mb = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
        print(f"SUCCESS: Video saved to {OUTPUT_PATH} ({size_mb:.1f} MB)")
    else:
        print("ERROR: FFmpeg failed!")
        print(result.stderr[-2000:])  # show last 2000 chars of error
        sys.exit(1)

main()
