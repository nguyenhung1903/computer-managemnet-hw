# Computer Management

A lightweight web dashboard and REST API built with **FastAPI** and **SQLite** to monitor local PCs and control power remotely via **ESP32** relay modules.

## Project Structure

```text
.
├── app.py                  # FastAPI entry point
├── api/v1/endpoints/       # REST API routes (auth, devices, logs)
├── configs/                # App settings & version metadata
├── core/                   # SQLite database & JWT security
├── services/               # Business logic (auth, ESP32 scan/control, logs)
├── web/routes.py           # Web UI routes (/login, /register, /dashboard, /logs)
├── templates/              # Jinja2 HTML templates
├── static/css/style.css    # Responsive stylesheet
├── dockerfile
├── flake.nix
└── requirements.txt

```

## Quick Start

### Run Locally (Python 3.12+)

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000 --reload

```

### Run with Nix

```bash
nix develop
uvicorn app:app --host 0.0.0.0 --port 8000 --reload

```

### Run with Docker

```bash
docker build -t computer-management .
docker run -d -p 8000:8000 -v $(pwd)/app.db:/app/app.db computer-management

```

Open `http://localhost:8000` in your browser (API docs at `http://localhost:8000/docs`).

## First-Time Setup

1. On first launch, `app.db` is created automatically.
2. Open `http://localhost:8000` to create the admin account:
* **Username**: 3+ characters, letters and numbers only.
* **Password**: 8+ characters, at least 1 special character.


3. Registration is automatically disabled after the first account is created.
## ESP32 Endpoints

* **`GET /status`**: Returns PC state (`ON` / `OFF`), relay states, and device uptime.
* **`POST /relays/1/press`**: Triggers Relay 1 with JSON body `{"duration": 500}` (or `5000` for force shutdown).
* **`PUT /relays/2`**: Triggers Relay 2 with JSON body `{"state": True / False}` for turn on / turn off FAN.

## API Endpoints (`/api/v1`)

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/auth/register` | Create initial admin account (only when DB is empty) |
| `POST` | `/auth/login` | Sign in and receive JWT |
| `POST` | `/auth/logout` | Sign out |
| `GET` | `/devices` | List saved devices with live status |
| `POST` | `/devices/scan` | Scan LAN and save new ESP32 devices |
| `POST` | `/devices/{id}/power` | Trigger `power_on`, `software_off`, or `force_off` |
| `PUT` | `/devices/{id}/fan` | Trigger `ON` or `OFF`|
| `PATCH` | `/devices/{id}` | Rename a device |
| `DELETE` | `/devices/{id}` | Delete a device |
| `GET` | `/logs` | View activity logs |
| `DELETE` | `/logs` | Clear all logs |