# Text-to-SQL Enterprise BI Tool

Ask questions about business data in plain language. The application uses a local Ollama model to generate PostgreSQL, validates and executes read-only queries, and presents the results as a chart and table. Upload a CSV from the dashboard to add it as a queryable database table.

## Dashboard

![Text-to-SQL BI dashboard](frontend/public/dashboard.png)

## Features

- Natural-language to PostgreSQL query generation with Ollama (`qwen2.5-coder:3b`).
- CSV upload from the dashboard (up to 10 MiB per file).
- Automatic table and column naming from the CSV filename and headers.
- Dataset selector to scope a question to one table; the selected table is used for SQL generation and repair.
- SQL validation, execution against PostgreSQL, and automatic repair attempts.
- Result charts, data tables, and a concise natural-language summary.
- Optional NVIDIA GPU inference through Docker Compose when supported by Docker Desktop.

## Architecture

```mermaid
flowchart LR
	User[User] --> UI[Next.js dashboard]
	UI -->|Question and optional table| API[FastAPI]
	UI -->|CSV upload| API
	API -->|Upload and query data| DB[(PostgreSQL)]
	API -->|Prompt and table schema| LLM[Ollama / Qwen 2.5 Coder]
	LLM -->|Generated SQL| API
	API -->|Validated read-only query| DB
	DB -->|Rows| API
	API --> UI
```

## Requirements

- Windows 10/11 with PowerShell, or an equivalent shell on macOS/Linux.
- Python 3.10 or later.
- Node.js 20.9 or later and npm.
- Docker Desktop with Docker Compose. NVIDIA drivers and GPU support are needed for GPU inference; CPU inference may still work without them.

## Run Locally

Open three terminals at the repository root. Start Docker Desktop before running the services.

### 1. Start PostgreSQL and Ollama

```powershell
docker compose up -d
```

The first run downloads the Docker images. Pull the model used by the backend (skip this if it is already present):

```powershell
docker compose exec ollama ollama pull qwen2.5-coder:3b
```

### 2. Install Python dependencies and start the API

In a second terminal at the repository root:

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

If the virtual environment already exists, activate it and install dependencies instead of recreating it. If PowerShell blocks activation for the current terminal, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

The API health check is at `http://127.0.0.1:8000/health`; interactive API documentation is at `http://127.0.0.1:8000/docs`.

### 3. (Optional) Seed the Northwind sample database

Run once against an empty database if you want the included sample data. This downloads the SQL dump from GitHub and requires an internet connection:

```powershell
python Scripts\seed_northwind.py
```

Skip this step if you only plan to query uploaded CSV data. The seed script is intended for a fresh database and is not an idempotent reset command.

### 4. Install and start the dashboard

In a third terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. The backend CORS configuration allows the dashboard on port 3000, so stop any existing development server using that port if necessary.

## Upload and Query a CSV

1. Select **Add CSV** in the dashboard and choose a `.csv` file no larger than 10 MiB.
2. The filename becomes the PostgreSQL table name. For example, `BigMart Sales Data.csv` becomes `bigmart_sales_data`.
3. Column headers are normalized to lowercase snake case. The uploaded table is selected automatically.
4. Ask a question in the search field. Use **Query dataset** to switch between imported tables or choose **All database tables** to query across the database.

Uploads do not replace existing tables. If a table with the same normalized name already exists, rename the CSV and upload it again. Uploaded tables and Ollama models are stored in Docker volumes and persist when containers stop.

## Services and Ports

| Service | Address | Notes |
| --- | --- | --- |
| Dashboard | `http://localhost:3000` | Next.js development server |
| API | `http://127.0.0.1:8000` | FastAPI; docs at `/docs` |
| PostgreSQL | `127.0.0.1:5433` | Host port mapped to container port 5432 |
| Ollama | `http://127.0.0.1:11434` | Local model API |
| pgAdmin | `http://localhost:5050` | Optional database UI |

For pgAdmin's server connection, use host `db`, port `5432`, database `business_db`, username `admin`, and password `adminpassword`. Applications running on Windows use `127.0.0.1:5433` instead.

## API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check API availability |
| `GET` | `/tables` | List queryable database tables |
| `GET` | `/schema` | Inspect the database schema |
| `POST` | `/upload-csv` | Upload a CSV as a new table (`multipart/form-data`, field `file`) |
| `POST` | `/generate-sql` | Generate and execute SQL; JSON body accepts `question` and optional `table_name` |

## Troubleshooting

- **Dashboard cannot reach the API:** Confirm the backend is running on port 8000 and open `http://127.0.0.1:8000/health`.
- **Database connection fails:** Run `docker compose ps` and wait for `db` to report `Up` before starting the API.
- **Ollama/model error:** Check `docker compose ps`, then run `docker compose exec ollama ollama list`. Pull the model if it is missing.
- **Check GPU placement:** Generate a query, then run `docker compose exec ollama ollama ps`. The `PROCESSOR` column reports CPU/GPU placement while a model is loaded.
- **CSV upload reports an existing table:** Rename the CSV file so it produces a different table name; existing data is not overwritten.

## Stop Services

Stop the containers while preserving the database and model data:

```powershell
docker compose down
```

Avoid `docker compose down -v` unless you intend to delete the persistent PostgreSQL and Ollama volumes.

## Local Development Credentials

The credentials in `docker-compose.yml` are for local development only. Change them and configure appropriate access controls before exposing this project beyond your local machine.
