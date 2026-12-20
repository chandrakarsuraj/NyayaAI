# NyayaAI frontend

The frontend is a React + TypeScript + Vite single-page application. It talks to the existing FastAPI API using browser `fetch`; Firebase Authentication is handled in the browser with the Firebase JavaScript SDK.

## Local development

1. Copy `.env.example` to `.env.local` and fill in the Firebase **web** configuration values. These values are public client configuration; never put service-account credentials, database credentials, or LLM keys in a `VITE_*` variable.
2. Install dependencies and start Vite:

   ```sh
   npm install
   npm run dev
   ```

3. Start the local FastAPI service on port 8000. When `VITE_API_BASE_URL` is empty, Vite proxies `/api` to `http://127.0.0.1:8000`; set `VITE_DEV_API_PROXY` if the local API is elsewhere.

The local Compose frontend service runs Vite on port 5173 and proxies requests to the Compose `backend` service. It is a development convenience, not the production hosting setup.

## API configuration and authentication

`VITE_API_BASE_URL` is the FastAPI **origin**, without a trailing slash. Each authenticated request obtains a current Firebase ID token and sends it as `Authorization: Bearer <token>`. Firebase uses browser-local persistence so a refresh restores the signed-in session. First-time Google sign-in creates the Firebase user; backend identity provisioning remains unchanged.

Vite embeds `VITE_*` values into the browser bundle at build time. They are public. Never define backend-only secrets in this namespace.

## Checks and production build

```sh
npm run typecheck
npm run test:sse
npm run build
```

The static site is written to `dist/`. No deployment is performed by these commands.

For S3 + CloudFront hosting:

- Upload the contents of `dist/` to the S3 origin and configure `index.html` as the CloudFront default root object.
- Configure CloudFront SPA error responses so 403 and 404 requests for client-side routes return `/index.html` with status 200. The current UI is a single route, but this keeps deep links working if routing is added later.
- Build with `VITE_API_BASE_URL` set to the production API Gateway HTTPS origin.
- Add the CloudFront distribution/custom domain to Firebase Authentication's authorized domains.
- The browser calls the API directly in production. The API Gateway/Lambda edge must allow the CloudFront origin, `GET`, `POST`, `OPTIONS`, and the `Authorization` and `Content-Type` headers. The current FastAPI source has no CORS middleware; configure CORS at the existing API boundary without changing API contracts.

## Backend contracts used

The frontend preserves the existing routes and payload shapes:

- `GET /api/v1/home`
- `POST /api/v1/conversations` with `{}`
- `GET /api/v1/conversations?limit=100&offset=…`
- `GET /api/v1/conversations/{thread_id}`
- `POST /api/v1/chat` with `{message, thread_id}` and an `text/event-stream` response

The chat client consumes `data:` chunks incrementally, joins multiline SSE data fields, recognizes `event: error`, and aborts the request when the user stops generation or switches conversations.
