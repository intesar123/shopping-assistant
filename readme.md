# Shopping assistant

A FastAPI application with a SQL Server-backed product lookup.

## Setup

Requirements:

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)
- Microsoft ODBC Driver 18 for SQL Server and an accessible SQL Server database

Install the project's Python dependencies:

```powershell
uv sync
```

Copy `.env.sample` to `.env` and set `SQL_SERVER`, `SQL_PORT`, `SQL_DATABASE`,
`SQL_USERNAME`, `SQL_PASSWORD`, and `SQL_DRIVER` for SQL Server authentication.
Keep `.env` private. Configuration is loaded from `.env` in the current working
directory; environment variables take precedence.

Set `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_EMBEDDING_MODEL`,
`OPENAI_TIMEOUT`, and `OPENAI_EMBEDDING_DIMENSIONS` in `.env` for the
embedding client. `OPENAI_BASE_URL` is the OpenAI-compatible API base URL,
for example `https://api.openai.com/v1`. Use a trusted HTTPS endpoint because
the client sends its API key to that endpoint.
Set `OPENAI_CHAT_KEY`, `OPENAI_CHAT_BASE_URL`, and `OPENAI_CHAT_MODEL` for the
OpenAI-compatible chat service. The sample currently names the URL variable
`OPENAI_CHAT_URL`; rename it to `OPENAI_CHAT_BASE_URL` in your `.env`. Use a
trusted HTTPS URL; questions and retrieved product details are sent to that
service.

The asynchronous SQLAlchemy engine uses `aioodbc` and encrypts SQL Server
connections. It currently sets `TrustServerCertificate=yes`, so the server
certificate is not validated. The engine connects lazily: successfully starting
the app or importing it does not verify database connectivity.

## Run

From the project directory:

```powershell
uv run uvicorn main:app --reload
```

Open the API documentation at `http://127.0.0.1:8000/docs`.

## Endpoints

- `GET /` returns a greeting.
- `GET /api/v1/products/search?query=...` searches product names.
- `GET /api/v1/products/get/{product_id}` looks up a product in the database and
  returns `null` if it is not found. The database must contain the `products`
  table, including an optional `embedding` column of SQL Server type
  `VECTOR(1536)`; the model maps embeddings to Python lists of floats.
- `GET /api/v1/products/active` returns active products.
- `GET /api/v1/products/add-embedding` sends product names and descriptions to
  the configured embedding service and saves the returned vectors for products
  without embeddings. Configure the service to return 1536 dimensions. Existing
  non-null embeddings, including previous zero-vector placeholders, are skipped.
- `GET /api/v1/products/search-by-embedding?search_text=...` embeds the query
  and returns products with embeddings ordered by cosine distance. This requires
  SQL Server 2025 or another SQL Server platform supporting `VECTOR_DISTANCE`;
  the query and stored embeddings must have matching dimensions.
- `POST /api/v1/chat` retrieves matching products and generates an answer using
  up to five products. Send a JSON body such as
  `{"question": "What cotton shirts are available?"}`. The question must not
  be empty or whitespace. The previous query parameter is no longer accepted.

### Chat example

After configuring both embedding and chat services, populating product
embeddings with the `add-embedding` endpoint, and starting the app, send:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/chat" `
  -Method Post -ContentType "application/json" `
  -Body '{"question":"What cotton shirts are available?"}'
```

The response is a JSON string containing the generated answer. If no products
have embeddings, the response is `"I couldn't find any products."` Missing,
empty, or whitespace-only questions return HTTP 422.

The app embeds the question, ranks products by cosine distance, and sends up to
five product records to the chat model. The current search has no relevance
threshold, so a returned product is not necessarily relevant to the question.

## Troubleshooting

If startup fails with `The SQLAlchemy asyncio module requires that the Python
'greenlet' library is installed`, sync the dependencies with `uv sync` and run
the app through `uv run` so it uses the project environment. The project
declares `sqlalchemy[asyncio]` and `aioodbc`, both needed for its asynchronous
SQL Server setup.

If a product lookup fails to connect, check the SQL Server settings, ODBC driver,
network access, credentials, and database schema. Startup alone does not test
the database connection.

### Local SQL Server connection refused

During the connection investigation, the configured server resolved to the
local computer and ODBC Driver 18 was installed. The SQL Server service
(`MSSQLSERVER`) was running, but TCP/IP was disabled and nothing was listening
on port 1433. The connection failed with SQLSTATE `08001` and Windows error
`10061` (connection refused), before database authentication could be verified.

For a local default instance intended to use port 1433:

1. Open SQL Server Configuration Manager and enable **TCP/IP** under **SQL
   Server Network Configuration > Protocols for MSSQLSERVER**.
2. In TCP/IP properties, on the **IP Addresses** tab, set the **IPAll** TCP
   port to `1433` and clear its TCP dynamic ports setting.
3. Restart the SQL Server service to apply the changes. Restarting interrupts
   existing connections.
4. Confirm the listener is reachable with `Test-NetConnection -ComputerName
   localhost -Port 1433`, then retry the product lookup. A successful TCP test
   does not verify credentials, database access, or the schema.

Ensure `SQL_PORT` matches the configured SQL Server port. If using a different
instance or a remote server, check that server's TCP settings and firewall
instead.
