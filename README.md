# MediCore — AI-Powered Hospital Assistant

A demonstration AI Engineering portfolio project that combines a React hospital website, a FastAPI agent backend, MySQL-backed appointment data, and a retrieval-augmented generation (RAG) knowledge base. The assistant uses Gemini function calling to answer hospital information questions and safely prepare demo appointment actions.

> **Demonstration only:** MediCore is fictional. Do not enter real patient, medical, financial, or identity information. The project is not for clinical use and does not provide diagnosis or treatment.

## Main Features

- Patient-style hospital website with departments and fictional doctor listings
- AI chat assistant grounded in a local hospital knowledge base
- RAG-style retrieval using `all-MiniLM-L6-v2` embeddings and category-aware ranking
- Gemini function calling with validated tool arguments
- Demo appointment booking, rescheduling, cancellation, availability checks, and authorized retrieval
- Explicit confirmation required before appointment mutations
- Read-only staff dashboard for appointment and doctor records
- Emergency phrasing safety response and grounded fallbacks when the model or API is unavailable
- Backend unit and FastAPI integration tests

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | React 19, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| AI | Google Gemini API, Sentence Transformers, PyTorch |
| Database | MySQL, `mysql-connector-python` |
| Configuration | `python-dotenv` |
| Testing | `unittest`, FastAPI `TestClient` |

## System Architecture

```mermaid
flowchart LR
    U[Patient or staff user] --> F[React frontend]
    F -->|REST API requests over HTTP/JSON| A[FastAPI backend]

    A --> AG[Agent controller]
    AG --> R[RAG retrieval]
    R --> KB[Hospital knowledge base]
    AG -->|Gemini function declarations| G[Gemini API]
    G -->|Function calls or text| AG

    AG -->|Validated SQL operations| DB[(MySQL)]
    AG -->|Grounded or confirmed response| A
    A -->|REST API responses| F

    subgraph Local Application
        F
        A
        AG
        R
        KB
    end

    subgraph External Service
        G
    end

    subgraph Persistent Data
        DB
    end
```

The React patient website and staff dashboard use the same FastAPI REST endpoints. Neither frontend component connects directly to MySQL; all persistent-data operations pass through the backend.

## RAG Pipeline

1. `knowledge_base/hospital_info.txt` is loaded at backend startup.
2. Bullet-point entries are converted into text chunks and tagged with metadata categories: department, doctor, appointment, or limitation.
3. Chunks are embedded with `all-MiniLM-L6-v2`.
4. The user's question is embedded and ranked by cosine similarity.
5. Intent words constrain results to relevant categories, and matches below the similarity threshold are excluded.
6. Retrieved text is passed to Gemini or used directly as a safe fallback when the API is unavailable.

## AI Agent and Function Calling

The agent sends an instruction, conversation input, and Gemini function declarations to the `generateContent` API. Supported tools include hospital-information search, doctor listing, doctor lookup, appointment availability, booking, rescheduling, cancellation, and authorized appointment retrieval.

Before execution, tool names and arguments are allowlisted and validated. Appointment actions are limited to the fixed demo conversation and patient ID. Mutating actions create a pending action and require an explicit confirmation phrase. Database operations verify ownership, check conflicts, use transactions, and confirm that the database change occurred.

## Database Structure

The application expects a MySQL database with the following core tables:

- `patients`: `id`, `name`, and legacy `national_id` fields
- `doctors`: `id`, `name`, and `department`
- `appointments`: `id`, `patient_id`, `department`, `doctor_id`, `appointment_date`, and `appointment_time`

`backend/schema.sql` creates these tables if they do not exist and inserts only fictional seed records:

- Demo patient ID `1`, used by the existing agent authorization logic
- Dr. Ahmed — Dermatology
- Dr. Sara — Cardiology
- Dr. Omar — Pediatrics
- Dr. Lina — Dermatology

The schema script intentionally does not add the unique index. Initialize a local database first, then apply `backend/migrations/add_appointment_unique_index.sql` after confirming there are no duplicate appointments.

## Database Migration

Before applying the unique appointment-slot migration, run:

```sql
SELECT doctor_id, appointment_date, appointment_time, COUNT(*)
FROM appointments
WHERE doctor_id IS NOT NULL
GROUP BY doctor_id, appointment_date, appointment_time
HAVING COUNT(*) > 1;
```

Apply the migration only when no duplicates are returned:

```bash
mysql -h <host> -u <user> -p <database> < backend/migrations/add_appointment_unique_index.sql
```

The migration adds:

```sql
ALTER TABLE appointments
ADD UNIQUE INDEX uq_appointments_doctor_slot
    (doctor_id, appointment_date, appointment_time);
```

## Installation and Setup

### Prerequisites

- Python 3.12 (the current project environment uses Python 3.12)
- Node.js and npm compatible with Vite 8
- A reachable MySQL 8-compatible server
- A Gemini API key only for live Gemini responses
- MySQL command-line tools if initializing the database by terminal

Keep virtual environments and `node_modules` outside iCloud-synchronized folders when possible. Cloud sync can disrupt Python package metadata or produce slow or inconsistent dependency builds.

### 1. Clone the repository

```bash
git clone <repository-url>
cd hospital-ai-assistant
```

### 2. Create the Python environment

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The root requirements file pins FastAPI, Uvicorn, MySQL Connector/Python, `python-dotenv`, Sentence Transformers, PyTorch, Transformers, and related packages. Tensor imports may require a compatible platform and sufficient disk space.

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

The frontend uses React `^19.2.8`, Vite `^8.3.0`, and provides:

- `npm run dev` — start the Vite development server
- `npm run build` — create a production build
- `npm run lint` — run ESLint
- `npm run preview` — preview a completed build locally

### 4. Configure environment variables

```bash
cp .env.example .env
```

Set only local placeholder or test values in the ignored `.env` file:

```dotenv
DB_HOST=<your_mysql_host>
DB_USER=<your_mysql_user>
DB_PASSWORD=<your_mysql_password>
DB_NAME=<your_mysql_database>
GEMINI_API_KEY=<your_gemini_api_key>
GEMINI_MODEL=gemini-flash-lite-latest
```

The backend reads `DB_HOST`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` from `python-dotenv`. Gemini functions read `GEMINI_API_KEY` and `GEMINI_MODEL`; when the API key is missing or unavailable, the agent can use the local knowledge fallback. Never commit `.env` or real credentials.

### 5. Initialize the local demonstration database

Create an empty database corresponding to `DB_NAME`, then run:

```bash
mysql -h <host> -u <user> -p <database> < backend/schema.sql
```

Review `backend/schema.sql` before running it. It creates fictional tables and seed records only. Do not use it with a database containing real patient data. It does not execute the unique-index migration automatically.

## Running the Project

### Backend

```bash
source venv/bin/activate
python -m uvicorn backend.main:app --reload --reload-dir backend
```

API documentation will be available at `http://127.0.0.1:8000/docs`.

### Frontend

```bash
cd frontend
npm run dev
```

Open the Vite URL shown in the terminal, normally `http://localhost:5173`. The staff dashboard is available through the `Staff dashboard` link or `#staff` route.

## Automated Testing

The suite contains 24 automated test cases covering tool validation, confirmation handling, RAG/API fallbacks, booking lifecycles, authorized demo data access, and FastAPI chat integration.

Run the Python tests from the project root:

```bash
source venv/bin/activate
python -m unittest discover -s tests -v
```

Run frontend validation:

```bash
cd frontend
npm run build
npm run lint
```

## Current Limitations

- In-memory Python conversation state is not persistent or production-scalable.
- The demo authorization model uses a fixed conversation and fictional patient; it is not real authentication.
- RAG retrieval depends on a small local text file rather than a vector database or production ingestion pipeline.
- The frontend API host is currently fixed to `http://127.0.0.1:8000`.
- The database schema is assumed to exist and may require manual setup.
- Gemini responses depend on network availability and valid credentials.
- The system does not perform medical triage or clinical diagnosis and must not be used for real care decisions.

## Engineering Highlights

- **Metadata-filtered semantic retrieval:** local knowledge chunks are categorized and combined with cosine-similarity ranking for grounded answers.
- **Gemini function calling:** the model requests allowlisted tools for doctor lookup and appointment actions rather than executing arbitrary database operations.
- **Multi-turn conversation management:** in-memory sessions retain pending booking, rescheduling, and cancellation actions until confirmation or timeout/replacement logic occurs.
- **Backend-enforced confirmation:** mutating actions require explicit confirmation before database writes.
- **Database-level double-booking prevention:** appointment transactions check conflicts and a unique doctor-slot index provides a second enforcement layer.
- **Grounded fallback behavior:** API failures, missing configuration, and unavailable context return safe responses instead of invented hospital information.

## Screenshots

> Add screenshots in a future documentation update using the placeholders below.

### Patient homepage

![Patient homepage placeholder](docs/screenshots/patient-homepage.png)

### AI assistant

![AI assistant placeholder](docs/screenshots/ai-assistant.png)

### Staff dashboard

![Staff dashboard placeholder](docs/screenshots/staff-dashboard.png)
