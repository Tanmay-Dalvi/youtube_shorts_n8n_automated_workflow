# 🎬 Automated YouTube Shorts Generator (100% Free AI Pipeline)

This project is a completely automated, hands-free pipeline that generates, voices, and uploads motivational YouTube Shorts daily using AI. The entire self-hosted stack runs via Docker, combining **n8n** for workflow orchestration and a custom **Python/Flask sidecar** for heavy media processing.

## 🚀 How It Works

The system follows an automated schedule (e.g., daily) and executes the following steps:

1. **Quote Generation:** Uses **Groq API** (Llama 3.3 70B) to generate original motivational quotes.
2. **Background Image:** Generates a cinematic background via **HuggingFace** (`FLUX.1-schnell` model).
3. **Voiceover (TTS):** Generates high-quality human-like speech using **Edge-TTS** (Microsoft Edge Cloud).
4. **Video Assembly:** A custom Flask/Gunicorn processor combines the audio and image using **FFmpeg**, rendering cinematic text overlays.
5. **Publishing:** Automatically uploads the rendered 9:16 short to **YouTube** via the YouTube Data API v3.
6. **Logging:** Records the published Short details and URL to a **Google Sheet**.

---

## 📸 Media Showcase

**(Add your images/videos to the `media/` folder and they will appear here)**

### n8n Automation Workflow

![n8n Workflow Preview](media/workflow_screenshot.png)

### YouTube Output & Dashboard

![YouTube Dashboard](media/dashboard_screenshot.png)

### Example Generated Short

Watch the included example: [Example Video](media/example_video.mp4)

---

## 🛠️ Technology Stack

- **Workflows:** [n8n](https://n8n.io/) (Self-hosted via Docker)
- **LLM (Text):** [Groq API](https://groq.com/) (Llama 3.3 - Free Tier)
- **Image Gen:** [HuggingFace Inference API](https://huggingface.co/) (FLUX.1-schnell - Free Tier)
- **Voice (TTS):** [Edge-TTS](https://github.com/rany2/edge-tts) (Free Python library)
- **Video Rendering:** [FFmpeg](https://ffmpeg.org/) (Executed via Python `subprocess`)
- **Integrations:** YouTube Data API v3, Google Sheets API
- **Infrastructure:** Docker & Docker Compose

---

## ⚙️ How to Setup and Run This Project

Follow these steps exactly to run the automated pipeline on your own system.

### Prerequisites

1. **Docker & Docker Compose** installed on your machine.
2. **API Keys required:**
   - [Groq API Key](https://console.groq.com/keys) (Free)
   - [HuggingFace Access Token](https://huggingface.co/settings/tokens) (Free - _Read_ permissions)
   - [Google Cloud Console project](https://console.cloud.google.com/) configured with **YouTube Data API v3** and **Google Sheets API**, plus OAuth 2.0 Client credentials (downloaded as JSON).

### 1. Clone the Repository

```bash
git clone https://github.com/YourUsername/youtube-shorts-n8n-bot.git
cd youtube-shorts-n8n-bot
```

### 2. Start the Docker Containers

This spins up both the **n8n environment** and the **Flask video-processor sidecar** network.

```bash
docker compose up -d --build
```

### 3. Import the Workflow into n8n

1. Open n8n in your browser: `http://localhost:5678`
2. Create your admin account (first-time setup).
3. In the Workflows tab, click **Add Workflow** -> **Import from File**.
4. Select the `workflow.json` file provided in this repository.

### 4. Configure Your Credentials

Inside the n8n visual editor, you must assign your personal API keys to specific nodes:

- **Generate Quote (Groq):** Open the node and paste `Bearer gsk_YOUR_KEY` into the Authorization Header.
- **Generate Background Image:** Open the JSON Body and replace the placeholder with your actual `hf_...` token.
- **Upload to YouTube:** Create a new "YouTube OAuth2 API" credential. Follow the n8n redirect to log into your Google Account and grant YouTube permissions.
- **Log to Google Sheets:** Create a new "Google Sheets OAuth2 API" credential. Insert your specific Spreadsheet ID into the node settings.

### 5. Run the Automation

1. Click the **Execute Workflow** button at the bottom of the n8n screen.
2. The AI will generate a quote, synthesize audio, call the Python sidecar to render the MP4, and upload it directly to your YouTube channel!
3. Enable the node in the top-right corner to activate the daily schedule trigger.

---

## 🔒 Security Note

- Never commit your API keys or Google OSAuth tokens directly to code.
- The provided `.gitignore` automatically prevents the `n8n_data/` folder (where your credentials live) from being pushed to GitHub.
