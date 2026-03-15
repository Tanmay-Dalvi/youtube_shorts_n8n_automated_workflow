"""
Video Processor API - Flask/Gunicorn sidecar service
All heavy lifting: HuggingFace image generation, TTS, FFmpeg video assembly.
n8n calls these HTTP endpoints — no binary transfer issues.
"""

import asyncio
import subprocess
import os
import textwrap
import traceback
import requests as req_lib
from flask import Flask, request, jsonify, send_file
import edge_tts

app = Flask(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────
VOICE         = "en-US-GuyNeural"
AUDIO_PATH    = "/videos/audio.mp3"
OUTPUT_PATH   = "/videos/final_short.mp4"
BG_IMG_PATH   = "/videos/background.jpg"
FONT_PATH     = "/assets/fonts/Montserrat-Bold.ttf"
FALLBACK_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
HF_API_URL    = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"


def get_font():
    return FONT_PATH if os.path.exists(FONT_PATH) else FALLBACK_FONT


def sanitize(text: str) -> str:
    """Escape special chars for FFmpeg drawtext filter."""
    text = text.replace("\\", "\\\\")
    text = text.replace("'",  "\u2019")
    text = text.replace(":",  "\\:")
    text = text.replace("%",  "\\%")
    text = text.replace("[",  "\\[")
    text = text.replace("]",  "\\]")
    return text


# ── Health check ──────────────────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "voice": VOICE, "font": get_font()})


# ── Generate Image (calls HuggingFace directly, saves proper binary) ──────────
@app.route("/generate-image", methods=["POST"])
def generate_image():
    """
    POST /generate-image
    Body: { "image_prompt": "...", "hf_token": "hf_..." }
    Downloads PNG from HuggingFace and saves to /videos/background.jpg
    """
    try:
        data         = request.get_json()
        image_prompt = data.get("image_prompt", "").strip()
        hf_token     = data.get("hf_token", "").strip()

        if not image_prompt:
            return jsonify({"success": False, "error": "No image_prompt provided"}), 400
        if not hf_token:
            return jsonify({"success": False, "error": "No hf_token provided"}), 400

        print(f"Calling HuggingFace for prompt: {image_prompt[:80]}...")
        response = req_lib.post(
            HF_API_URL,
            headers={
                "Authorization": f"Bearer {hf_token}",
                "Accept": "image/png",
                "Content-Type": "application/json"
            },
            json={"inputs": image_prompt},
            timeout=120
        )

        if response.status_code != 200:
            return jsonify({
                "success": False,
                "error": f"HuggingFace returned {response.status_code}",
                "details": response.text[:500]
            }), 500

        # Save the actual binary image (not base64!)
        with open(BG_IMG_PATH, "wb") as f:
            f.write(response.content)

        size_kb = len(response.content) / 1024
        print(f"Image saved: {BG_IMG_PATH} ({size_kb:.1f} KB)")
        return jsonify({"success": True, "path": BG_IMG_PATH, "size_kb": round(size_kb, 1)})

    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


# ── TTS endpoint ──────────────────────────────────────────────────────────────
@app.route("/tts", methods=["POST"])
def generate_tts():
    """
    POST /tts
    Body: { "quote": "Your motivational quote here" }
    Returns: { "success": true, "path": "/videos/audio.mp3", "size_bytes": N }
    """
    try:
        data  = request.get_json()
        quote = data.get("quote", "").strip()
        if not quote:
            return jsonify({"success": False, "error": "No quote provided"}), 400

        async def run_tts():
            communicate = edge_tts.Communicate(quote, VOICE, rate="+5%", volume="+10%")
            await communicate.save(AUDIO_PATH)

        asyncio.run(run_tts())

        if not os.path.exists(AUDIO_PATH):
            return jsonify({"success": False, "error": "Audio file not created"}), 500

        size = os.path.getsize(AUDIO_PATH)
        print(f"TTS saved: {AUDIO_PATH} ({size} bytes)")
        return jsonify({"success": True, "path": AUDIO_PATH, "size_bytes": size})

    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


# ── Video build endpoint ───────────────────────────────────────────────────────
@app.route("/build-video", methods=["POST"])
def build_video():
    """
    POST /build-video
    Body: { "quote": "...", "author": "..." }
    Returns: { "success": true, "path": "/videos/final_short.mp4", "size_mb": N }
    """
    try:
        data   = request.get_json()
        quote  = data.get("quote", "").strip()
        author = data.get("author", "Unknown").strip()

        if not quote:
            return jsonify({"success": False, "error": "No quote provided"}), 400

        bg_size = os.path.getsize(BG_IMG_PATH) if os.path.exists(BG_IMG_PATH) else 0
        audio_size = os.path.getsize(AUDIO_PATH) if os.path.exists(AUDIO_PATH) else 0

        if bg_size < 1000:
            return jsonify({"success": False, "error": f"background.jpg missing or corrupted ({bg_size} bytes)"}), 400
        if audio_size < 1000:
            return jsonify({"success": False, "error": f"audio.mp3 missing or corrupted ({audio_size} bytes)"}), 400

        # Sanitize FIRST, then wrap — so the \n separator is not double-escaped
        q_clean = sanitize(quote)
        a_clean = sanitize(f"\u2014 {author}")
        lines   = textwrap.wrap(q_clean, width=22)
        q_text  = "\\n".join(lines)   # FFmpeg drawtext newline
        a_text  = a_clean
        font    = get_font()

        print(f"Building video: '{quote[:40]}' by {author}")
        print(f"  bg={bg_size}B  audio={audio_size}B  font={font}")

        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", BG_IMG_PATH,
            "-i", AUDIO_PATH,
            "-vf", (
                "scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,"
                "eq=contrast=1.1:brightness=-0.04:saturation=0.85,"
                "drawbox=x=40:y=ih/2-280:w=iw-80:h=560:"
                "color=black@0.6:t=fill,"
                f"drawtext=fontfile='{font}'"
                f":text='{q_text}'"
                ":fontcolor=white:fontsize=64"
                ":borderw=3:bordercolor=black@0.9"
                ":x=(w-text_w)/2:y=(h-text_h)/2-60"
                ":line_spacing=20,"
                f"drawtext=fontfile='{font}'"
                f":text='{a_text}'"
                ":fontcolor=white@0.9:fontsize=40"
                ":borderw=2:bordercolor=black@0.7"
                ":x=(w-text_w)/2:y=(h/2)+210"
            ),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-r", "24", "-pix_fmt", "yuv420p",
            OUTPUT_PATH
        ]

        print("Running FFmpeg...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=240)

        if result.returncode != 0:
            print("FFmpeg error:", result.stderr[-2000:])
            return jsonify({
                "success": False,
                "error": "FFmpeg failed",
                "details": result.stderr[-2000:]
            }), 500

        size_mb = os.path.getsize(OUTPUT_PATH) / (1024 * 1024)
        print(f"Video built: {OUTPUT_PATH} ({size_mb:.2f} MB)")
        return jsonify({"success": True, "path": OUTPUT_PATH, "size_mb": round(size_mb, 2)})

    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "error": "FFmpeg timed out after 240 seconds"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "trace": traceback.format_exc()}), 500


# ── Serve final video as binary (for n8n YouTube upload) ──────────────────────
@app.route("/get-video", methods=["GET"])
def get_video():
    """
    GET /get-video
    Returns the final video file as binary (video/mp4) for n8n to download
    and pass directly to the YouTube upload node.
    """
    if not os.path.exists(OUTPUT_PATH):
        return jsonify({"error": "Video not found — run /build-video first"}), 404
    size = os.path.getsize(OUTPUT_PATH)
    if size < 1000:
        return jsonify({"error": f"Video file is too small ({size} bytes) — FFmpeg may have failed"}), 500
    return send_file(OUTPUT_PATH, mimetype="video/mp4", as_attachment=True,
                     download_name="final_short.mp4")


if __name__ == "__main__":
    print("Video Processor API starting on port 8080...")
    app.run(host="0.0.0.0", port=8080, debug=False)
