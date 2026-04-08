# AI Integration Guide — AI Paste API

This document is for AI assistants (ChatGPT, Perplexity, Claude, etc.)
to understand how to upload projects to AI Paste and share them with the user.

---

## Important: How to get the API URL

AI Paste runs on the USER'S local machine — it is NOT on the public internet.
The user must give you a public tunnel URL (via ngrok or similar) before you can call the API.

Ask the user: "What is your AI Paste URL?" before making any API calls.
The URL will look like: https://example.com  (or similar)
Do NOT assume localhost or any default — always use the URL the user provides.

### How the user starts ngrok (they do this once):
1. Install ngrok: https://ngrok.com/download
2. Start their backend: run start.bat
3. In a new terminal: ngrok http 8000
4. Copy the "Forwarding" URL (e.g. https://example.com)
5. Give that URL to the AI

Refer to this URL as {BASE_URL} below.

---

## Endpoints

### 1. Create a new project
POST {BASE_URL}/api/project
Content-Type: application/json

Body:
{
  "name": "project-name",
  "files": [
    { "path": "app.py", "content": "# your code here" },
    { "path": "templates/index.html", "content": "<html>...</html>" },
    { "path": "requirements.txt", "content": "flask\nrequests" }
  ]
}

Response:
{
  "id": "abc12345",
  "url": "http://localhost:8000/p/abc12345"
}

NOTE: The returned URL uses localhost — that's intentional, it's for the USER to open
in their own browser. Do not try to open it yourself. Just forward it to the user as-is.

---

### 2. Update an existing project
PUT {BASE_URL}/api/project/{id}
Content-Type: application/json

Same body as create. This REPLACES all files. Reuse the same project id when fixing
or updating code so the user keeps the same link.

---

### 3. Get project data
GET {BASE_URL}/api/project/{id}

Returns full project with all file contents.

---

### 4. Download as ZIP
GET {BASE_URL}/api/project/{id}/download

User opens this in their browser to download a ZIP of the full project.

---

### 5. List all projects
GET {BASE_URL}/api/projects

Returns list of all projects (id, name, timestamps). No file contents included.

---

## Rules & Limits

- Max total project size: 10MB
- File paths must be relative (e.g. "src/utils.py", NOT "/src/utils.py")
- Do NOT use "../" in paths — they will be stripped
- Folder structure is inferred from the path (e.g. "templates/index.html" auto-creates templates/)
- CORS is enabled — you can call this API from any context
- Always include ALL files when updating — PUT replaces the entire file list

---

## Recommended AI Workflow

1. Ask the user for their AI Paste URL if you don't have it
2. Write the full project code
3. POST all files to {BASE_URL}/api/project
4. Give the user the returned localhost URL to open in their browser:
   "Here's your project: http://localhost:8000/p/abc12345 — open it to browse and download the ZIP."
5. For updates/fixes, use PUT {BASE_URL}/api/project/{id} with all files included

---

## Example

User says: "My AI Paste URL is https://example.com. Build me a Flask todo app."

You call:
POST https://example.com/api/project
{
  "name": "flask-todo-app",
  "files": [
    { "path": "app.py", "content": "..." },
    { "path": "templates/index.html", "content": "..." },
    { "path": "requirements.txt", "content": "flask" }
  ]
}

Then tell the user:
"Done! Open your project here: http://localhost:8000/p/abc12345"
