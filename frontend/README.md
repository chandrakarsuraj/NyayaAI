# NyayaAI frontend

The Streamlit frontend is an independently deployable service. It calls the FastAPI backend over HTTP and does not import or package backend code.

## Run locally

From this directory, install dependencies and start Streamlit:

```sh
uv sync
API_BASE_URL=http://localhost:8000 uv run streamlit run app.py
```

Configure the Firebase web-app values in the frontend process environment:

- `FIREBASE_API_KEY`
- `FIREBASE_AUTH_DOMAIN`
- `FIREBASE_PROJECT_ID`
- `FIREBASE_APP_ID`
- `FIREBASE_MESSAGING_SENDER_ID` (optional)

These Firebase web settings are public client configuration. Do not put Firebase service-account credentials in the frontend environment; those belong only in the backend service.

## Build and run the frontend container

Build with `frontend/` as the Docker build context:

```sh
docker build -f build/Dockerfile -t nyayaai-frontend .
```

At runtime, set `API_BASE_URL` to the backend's reachable service URL (for example, its internal service DNS name or HTTPS URL), plus the Firebase web settings above. `API_BASE_URL` defaults to `http://localhost:8000` for local development only; inside a separate frontend container, localhost refers to the frontend container itself.

The Streamlit server makes API requests using HTTPX, so the frontend-to-backend calls are server-to-server; browser CORS configuration is not needed for this request path. The backend must still be reachable from the frontend service and validate the forwarded Firebase ID token.
