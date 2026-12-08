A small app that makes quitting smoking a bit more fun.

I'm building this app mainly to learn React, Python and Docker while working on something useful.

## Stack

- React
- Python / FastAPI
- PostgreSQL
- Docker

## Running locally

1. Backend (API + PostgreSQL), from the repository root:

   ```
   docker compose up --build
   ```

   API docs (Swagger UI): http://localhost:8000/docs. More in [backend/README.md](backend/README.md).

2. Frontend:

   ```
   cd frontend
   npm install
   npm run dev
   ```

   Open http://localhost:5173. The Vite dev server forwards `/api/*` to the backend on
   `127.0.0.1:8000` (override with the `API_PROXY_TARGET` environment variable), so no CORS
   setup is needed. For a production build point the app at the API with `VITE_API_URL`.

## Tests

```
cd frontend && npm test
cd backend && uv run pytest
```
