# 🎬 YouTube Shorts Automation — Setup Guide

## Prerequisites

- Docker Desktop installed and **running**
- Google account (for Gemini API + YouTube)
- Hugging Face account (free)

---

## Step 1 — Start Docker & Build

1. **Open Docker Desktop** (from Start Menu), wait until it says "Engine running"
2. Open PowerShell in this project folder and run:

```powershell
docker compose build
docker compose up -d
```

3. Visit **http://localhost:5678** in your browser
4. Login: username `admin`, password `yourpassword`

---

## Step 2 — Set Up Credentials in n8n

### A. Gemini API (Quote Generation)

1. In n8n → **Credentials** → **Add Credential** → search `HTTP Query Auth`
2. Name: `Gemini API Key`
3. Name field: `key`, Value: your Gemini API key (from ai.google.dev)
4. Save

### B. Hugging Face (Image Generation)

1. **Add Credential** → `HTTP Header Auth`
2. Name: `HuggingFace Token`
3. Name field: `Authorization`, Value: `Bearer YOUR_HF_TOKEN`
4. Save

### C. YouTube OAuth2 (Upload)

1. **Add Credential** → `YouTube OAuth2 API`
2. Client ID + Client Secret from Google Cloud Console
3. Click **Connect my account** → Sign in → Allow
4. ✅ Connected

### D. Google Sheets (optional tracking)

1. **Add Credential** → `Google Sheets OAuth2 API`
2. Same Client ID/Secret → Connect account

---

## Step 3 — Import the Workflow

1. In n8n → **Workflows** → **Import from File**
2. Select `workflow.json` from this folder
3. Open the "Upload to YouTube" node → assign your YouTube credential
4. Open the "Log to Google Sheets" node → set your Google Sheet ID
   - Sheet ID is in the URL: `docs.google.com/spreadsheets/d/[THIS_PART]/edit`

---

## Step 4 — Test It!

1. Click **"Test Workflow"** (manual run, bypasses the daily schedule)
2. Watch each node turn green ✅
3. Check your YouTube Studio for the uploaded Short!

---

## Daily Schedule

The workflow runs automatically **once per day** (every 24 hours from when you first activate it).

To change the time: edit the **Daily Trigger** node → set exact time.

---

## Troubleshooting

| Error                     | Fix                                                             |
| ------------------------- | --------------------------------------------------------------- |
| Docker won't start        | Open Docker Desktop first, wait 60s                             |
| HuggingFace timeout       | Add a Wait node (30s) after the image node — cold start         |
| YouTube quota exceeded    | Free = ~6 uploads/day. Wait 24h for quota reset                 |
| "This app isn't verified" | Click Advanced → "Go to app (unsafe)" — safe, it's your own app |
| Font not found            | DejaVu font (built into Docker image) will be used as fallback  |
