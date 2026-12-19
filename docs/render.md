# NiyamGraph on Render

Use a Free Docker web service with the repository root, `./Dockerfile`, manual deployments and `/healthz`. Leave the Docker command and pre-deploy command empty. Set the following in Render.

| Key | Value |
| --- | --- |
| PORT | 8080 |
| NIYAM_DEMO_PASSWORD | Generate a new random secret of at least 24 printable ASCII characters without spaces |
| NIYAM_LIVE | 0 |
| NIYAM_ADK | 0 |
| OPENBLAS_NUM_THREADS | 1 |

Keep the Docker default NIYAM_DATA=/data. Render supplies RENDER and RENDER_EXTERNAL_HOSTNAME. Only the assigned onrender.com hostname is supported. Do not configure model keys or import personal records.

Use HTTPS with username `demo` and your generated password. Only health checks are anonymous. Anyone with the password can use the same workspace. Saved research and history use browser storage. Use a private browser window and close it after use on a shared machine. Rotate the secret and redeploy to revoke access.

The synthetic corpus initializes automatically. A fresh database should show 204 documents and 386 paragraphs. Free storage can reset on restart. Confirm /healthz returns a healthy status, anonymous requests to /api/catalog require authentication, and a record retention query returns cited evidence after login.
