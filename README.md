# AI Paste

A dpaste-style tool built for AI coding assistants. An AI uploads your entire project
file tree via API — you get a link to browse the code and download it as a ZIP.

---

## Project Structure

```
ai-paste/
├── backend/
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   └── index.html
├── start.bat
├── AI_INSTRUCTIONS.md
└── README.md
```

---

## Requirements

- Python 3.10+
- pip
- A domain added to Cloudflare (free plan is fine)

---

## Setup (do this once)

### 1. Clone / extract the project

Put the project folder somewhere permanent on your machine (e.g. `C:\Users\you\ai-paste`).

---

### 2. Add your domain to Cloudflare

1. Go to https://dash.cloudflare.com → click "Add a site"
2. Enter your domain (e.g. `example.com`) → select the **Free** plan
3. Cloudflare will give you 2 nameservers (e.g. `ava.ns.cloudflare.com`)
4. Go to your domain registrar → replace the existing nameservers with Cloudflare's
5. Wait 5–15 minutes for DNS to propagate

---

### 3. Run start.bat (first time)

Double-click `start.bat`. On first run it will:
- Download `cloudflared.exe` automatically
- Open a browser window for Cloudflare login — sign in and click Authorize
- Create the tunnel automatically
- Pause and ask you to set your domain (see next step)

---

### 4. Route your domain to the tunnel

After the first run completes, open a terminal in your project folder and run:

```bat
cloudflared.exe tunnel route dns ai-paste codepaste.space
```

**Subdomain or root domain — your choice:**
- Root domain: `cloudflared.exe tunnel route dns ai-paste codepaste.space`
- Subdomain:    `cloudflared.exe tunnel route dns ai-paste paste.codepaste.space`

You do NOT need a subdomain. Both work exactly the same way.
Whichever you pick becomes your permanent public API URL.

---

### 5. Done — run it

From now on, just double-click `start.bat`. It will:
- Start the FastAPI backend on `localhost:8000`
- Start the Cloudflare Tunnel, making your server accessible at your domain

---

## Usage

### As a user

1. Double-click `start.bat`
2. Give your AI assistant your public URL (e.g. `https://example.com`)
3. Ask the AI to build something — it will POST the project to the API
4. Open the link the AI gives you (e.g. `http://localhost:8000/p/abc12345`) in your browser
5. Browse the files and click **Download ZIP**

### As an AI assistant

See `AI_INSTRUCTIONS.md` for the full API reference and recommended workflow.

---

## API Quick Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/project` | Create a new project |
| PUT | `/api/project/{id}` | Update an existing project |
| GET | `/api/project/{id}` | Get project data + files |
| GET | `/api/project/{id}/download` | Download project as ZIP |
| GET | `/api/projects` | List all projects |

**Interactive API docs** (for AI assistants or testing):
`https://(your_domain)/docs`

> Note: The docs are also available at `http://localhost:8000/docs` when the server is running,
> but AIs and external tools should use the public URL above since they cannot access localhost.

---

## Notes

- Projects are stored in `backend/projects.db` (SQLite) — they persist across restarts
- Max project size is 10MB
- The server only runs when `start.bat` is active — closing it shuts everything down
- To change your domain later: `cloudflared.exe tunnel route dns ai-paste newdomain.example.com`
