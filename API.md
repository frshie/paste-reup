# CodePaste API Reference

Base URL: `https://example.com` (replace with your actual domain)

---

## Endpoints

### `GET /api`
Returns this full API reference as JSON. Useful for AI assistants to self-discover the API.

---

### `POST /api/project`
Create a new project.

**Request body:**
```json
{
  "name": "my-project",
  "files": [
    { "path": "app.py", "content": "print('hello')" },
    { "path": "templates/index.html", "content": "<html>...</html>" }
  ]
}
```

**Response:**
```json
{
  "id": "abc12345",
  "url": "http://localhost:8000/p/abc12345"
}
```

---

### `PUT /api/project/{id}`
Update an existing project. Replaces **all** files — always include every file, not just changed ones.

**Request body:** same as `POST /api/project` (all fields optional)

**Response:** same as `POST /api/project`

---

### `GET /api/project/{id}`
Fetch full project data including all file contents.

**Response:**
```json
{
  "id": "abc12345",
  "name": "my-project",
  "files": [
    { "path": "app.py", "content": "..." }
  ],
  "created_at": "2026-04-08 10:00:00",
  "updated_at": "2026-04-08 10:05:00"
}
```

---

### `GET /api/project/{id}/download`
Download the full project as a `.zip` file.
The ZIP contains all files inside a folder named after the project.

---

### `GET /api/projects`
List all projects. Does not include file contents.

**Response:**
```json
[
  {
    "id": "abc12345",
    "name": "my-project",
    "created_at": "2026-04-08 10:00:00",
    "updated_at": "2026-04-08 10:05:00"
  }
]
```

---

### `GET /p/{id}`
Serves the project viewer UI in the browser.

---

### `GET /`
Serves the homepage listing all projects.

---

## Rules & Limits

| Rule | Detail |
|------|--------|
| Max project size | 10MB total |
| File paths | Relative only — no leading `/` or `../` |
| Folder structure | Inferred from path — `src/utils.py` auto-creates `src/` |
| CORS | Enabled for all origins |
| Storage | SQLite — projects persist across restarts |

---

## Interactive Docs

FastAPI auto-generates interactive docs (Swagger UI) at:
```
https://example.com/docs
```
