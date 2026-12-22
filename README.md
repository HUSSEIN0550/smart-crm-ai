# Smart CRM AI

An Arabic, right-to-left dashboard for triaging support tickets. A support agent can record a request, review the category, sentiment and Arabic draft reply, and close the ticket. Replies stay in the dashboard until a person decides what to send.

**[Quick start](#quick-start) · [Try a ticket](#try-a-ticket) · [API](#api) · [Privacy](#privacy-and-local-data) · [Tests](#tests)**

## How it works

```mermaid
flowchart LR
    A[Arabic dashboard] -->|New ticket| B[FastAPI]
    B -->|Save ticket| C[(SQLite)]
    B -->|Title and description| D{Groq configured?}
    D -->|Yes| E[Llama 3.1]
    D -->|No| F[Arabic keyword rules]
    E -->|Unavailable or invalid response| F
    E --> G[Category, sentiment and draft]
    F --> G
    G -->|Save analysis| C
    G -->|Review| A
```

The dashboard shows total, open, closed and urgent ticket counts. It highlights urgent tickets while they are open. Closing a ticket removes the highlight but keeps its original analysis in the urgent count.

| Component | Implementation |
| --- | --- |
| [Dashboard](frontend/) | HTML, Tailwind CSS and plain JavaScript |
| [API](backend/main.py) | FastAPI, Pydantic and Uvicorn |
| [Storage](backend/models.py) | SQLAlchemy and SQLite, with one analysis per ticket |
| [Analysis](backend/ai_service.py) | Local Arabic rules by default, with optional Groq inference |

## Quick start

Tested with Python 3.10. A fresh checkout starts with an empty database. You can try the full ticket workflow without an API key.

```sh
git clone https://github.com/HUSSEIN0550/smart-crm-ai.git
cd smart-crm-ai
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS and Linux. Then run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Open the **[dashboard](http://127.0.0.1:8000/dashboard/)** or the [interactive API documentation](http://127.0.0.1:8000/docs). FastAPI serves both on the same port. The root URL returns a health check. The dashboard loads Tailwind CSS and an optional alert sound from external hosts.

## Try a ticket

Enter this fictional request in the dashboard with Groq disabled.

| Field | Sample input |
| --- | --- |
| Title | مشكلة في الفاتورة |
| Customer email | `demo@example.com` |
| Description | تم خصم المبلغ مرتين |

The local rules label this ticket **فواتير ودفع** (billing) and **عاجل / غاضب** (urgent or angry). Review the proposed reply, then select **إغلاق التذكرة**. The open count drops by one and the closed count rises by one.

### Optional Groq analysis

Copy [backend/.env.example](backend/.env.example) to `backend/.env`, set `GROQ_API_KEY` locally and restart the server. You can also export the variable in your shell. The app requests `llama-3.1-8b-instant`. If the request fails or the response lacks required fields, local rules take over.

Local rules recognize common Arabic billing and technical terms and use a general support category for other requests. They do not provide the same language understanding as the model.

## API

| Method | Path | Result |
| --- | --- | --- |
| GET | `/` | Service status |
| POST | `/tickets/` | Create and analyze a ticket |
| GET | `/tickets/` | List tickets with their analyses |
| PATCH | `/tickets/{ticket_id}/status?status=Closed` | Change a ticket's status |
| GET | `/tickets/stats` | Return total, open, closed and urgent counts |

Example body for `POST /tickets/`

```json
{
  "title": "مشكلة في الفاتورة",
  "description": "تم خصم المبلغ مرتين",
  "customer_email": "demo@example.com"
}
```

## Privacy and local data

- **Use synthetic tickets for demos.** The app has no authentication. Keep the server bound to localhost. Anyone who can access the API can read tickets and change their status.
- On first startup, SQLAlchemy creates `backend/crm_database.db`. It stores ticket text, email addresses and analysis results in plaintext. Keep the database, its journals and `.env` out of Git.
- When Groq is enabled, the ticket title and description are sent to Groq. The separate email field stays local. Remove personal data from free text before submitting it.
- Suggested replies require human review. The app does not send email, issue refunds or route tickets to external systems.

## Tests

Run from the repository root with the virtual environment active.

```sh
python -m unittest discover -s tests -v
```

The [tests](tests/test_tickets.py) use a temporary database, synthetic tickets and a mock Groq response. They check the dashboard, classification fallback, ticket creation, retrieval, status changes, counters and missing-ticket handling.
