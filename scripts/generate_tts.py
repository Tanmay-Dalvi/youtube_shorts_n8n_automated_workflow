import asyncio
import sys
import os
import edge_tts

# Male motivational voice - Microsoft Guy Neural (100% free, no API key needed)
VOICE = "en-US-GuyNeural"
OUTPUT_PATH = "/videos/audio.mp3"

async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 generate_tts.py 'Your quote text here'")
        sys.exit(1)

    text = sys.argv[1]
    print(f"Generating TTS for: {text}")
    print(f"Voice: {VOICE}")

    communicate = edge_tts.Communicate(text, VOICE, rate="+5%", volume="+10%")
    await communicate.save(OUTPUT_PATH)

    if os.path.exists(OUTPUT_PATH):
        size = os.path.getsize(OUTPUT_PATH)
        print(f"SUCCESS: Audio saved to {OUTPUT_PATH} ({size} bytes)")
    else:
        print("ERROR: Audio file was not created!")
        sys.exit(1)

asyncio.run(main())
