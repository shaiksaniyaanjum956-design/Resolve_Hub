# ResolveHub — Campus Connect AI

ResolveHub is a workshop prototype for answering campus-support questions using approved sample documents and routing synthetic support complaints to configured departments. It is not an official or confidential grievance channel. Complaint records are local demo data; the application does not notify campus staff or emergency services.

See the [Software Requirements Specification](docs/SRS.md) and its linked PDF.

## Workshop limitations

- Use synthetic or public information only. Do not enter real names, addresses, phone numbers, student IDs, passwords, medical details, or other sensitive personal information.
- When AI is used, user prompts and retrieved excerpts are sent to the configured Gemini service. Review that provider's data-handling terms before use.
- Answers and category suggestions may be incorrect. The approved text files in `data/` are the only campus information sources; unsupported answers should be treated as unconfirmed.
- Emergency detection is limited and may miss indirect descriptions. For immediate danger, contact local emergency services or college authorities directly. ResolveHub does not contact them.
- The API has no authentication or authorization. Do not expose it publicly or use it as an operational campus service.
- The prototype does not provide guaranteed human review, staff notification, production monitoring, or confirmed resolution.

## Architecture

- `app.py` provides the Streamlit chat, complaint, request-history, and department-overview pages.
- `api.py` exposes FastAPI health, complaint submission, and complaint-list endpoints.
- `backend.py` contains business logic shared by the UI and API.
- `ai.py` calls Gemini for grounded answers and category suggestions. `rag.py` retrieves only the approved text files in `data/`.
- `tools.py` validates and dispatches the sole permitted action, `assign_complaint_department`.
- `db.py` initializes and accesses the local SQLite database using parameterized SQL.
- `tests/` contains tests that use temporary databases and mock Gemini calls; tests do not require a live API key.

## Requirements and local setup

Use Python 3.11 or newer. From the project root, create and activate a virtual environment.

**Windows PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Install the application and test dependencies:

```text
python -m pip install -r requirements-dev.txt
```

`requirements-dev.txt` includes `requirements.txt`, so this installs both the app dependencies and the test tools. To install only app dependencies, use `python -m pip install -r requirements.txt`.

## Configure Gemini

For local use, copy `.env.example` to `.env` and replace the placeholder with your own Gemini API key:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**

```sh
cp .env.example .env
```

The local `.env` file should contain values in this format; do not put a real key in this README or commit it:

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

`.env` is ignored by Git. The model setting is optional; the application defaults to `gemini-2.5-flash`. Gemini is needed for AI-generated answers and for complaint category suggestions when no category is supplied.

## Run locally

Start the Streamlit app from the project root:

```text
streamlit run app.py
```

To run the API as well, open a second terminal, activate the same virtual environment, and run:

```text
uvicorn api:app --reload
```

The API listens at `http://127.0.0.1:8000`. Interactive API documentation is available at `http://127.0.0.1:8000/docs`. Keep it local; this API has no authentication.

## API examples

Check API health:

```sh
curl http://127.0.0.1:8000/health
```

Submit a sample complaint. The category must be one of `IT`, `Electrical`, `Plumbing`, `Housekeeping`, `Academic`, or `General`. Providing it explicitly avoids AI category suggestion:

```sh
curl -X POST http://127.0.0.1:8000/complaints/submit \
  -H "Content-Type: application/json" \
  -d '{"complaint_text":"The classroom projector is not turning on.","category":"Electrical"}'
```

List sample complaints, optionally filtered by an exact assigned department:

```sh
curl "http://127.0.0.1:8000/complaints"
curl "http://127.0.0.1:8000/complaints?department=Electrical%20Maintenance"
```

On Windows PowerShell, use `curl.exe` in place of `curl`. Complaint submission returns a sample record and routing status; it is not confirmation of staff acceptance, notification, or resolution. Invalid input returns HTTP 422. AI configuration or availability errors return 503 when AI is needed.

## Database behavior

The application creates `resolvehub.db` in the project root and initializes its schema and configured departments when used. It stores sample complaints and chat messages locally. The database is ignored by Git and is not included in deployments through this README.

To reset local demo records, stop the app and API, then delete `resolvehub.db`. The next run recreates the schema and department entries; deleting the file permanently removes the local sample complaints and chat history.

SQLite here is demo storage, not a production persistence, access-control, or backup solution. Streamlit Community Cloud may discard local SQLite data during a rebuild or redeployment, so do not rely on it for durable records.

## Tests

With the development dependencies installed, run:

```text
python -m pytest -q
```

Tests use temporary SQLite databases and mock Gemini network calls; they do not need a configured key or contact the live Gemini service.

## Deploy the Streamlit app to Community Cloud

1. Push the project to a GitHub repository. Do not include `.env`, `resolvehub.db`, or other secrets.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from the repository, select the branch, and set the main file to `app.py`.
3. In the app's **Settings → Secrets**, add your own key and (optionally) model name in TOML format:

   ```toml
   GEMINI_API_KEY = "your-gemini-api-key"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```

4. Deploy. Community Cloud installs the dependencies from `requirements.txt`. Check the app logs and test with synthetic or public data only.

This deployment runs the Streamlit app; it does not deploy the FastAPI service. Do not publish the unauthenticated API or treat the hosted app as an official complaint channel. Local SQLite records may be lost on redeployment. Use an appropriately secured managed database and add required access controls before any production use.

## MVP and Should/Could status

The original workshop specification classifies features as follows. The listed features are present in this prototype; Should/Could labels describe their priority, not a production-readiness guarantee.

| Priority | Feature | Prototype status |
| --- | --- | --- |
| MVP | Campus Connect Chat with grounded answers and source names | Implemented |
| MVP | Sample complaint submission and department routing | Implemented |
| Should | Request history with department filter | Implemented |
| Could | Department overview with optional sample counts | Implemented |

These features remain workshop demonstrations and inherit the limitations above.
