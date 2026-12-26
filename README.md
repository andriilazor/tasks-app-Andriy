# Tasks app: two small services

A to-do API that calls a tiny stateless function to clean up task titles.

| Service | Folder | Port | What it does |
|---|---|---|---|
| tasks-api | `services/tasks-api` | 5000 | CRUD for tasks. Calls `title-normalizer` when a task is created. |
| title-normalizer | `services/title-normalizer` | 5001 | One function: `POST /invoke` trims a title, collapses spaces, capitalizes the first letter. |

If `title-normalizer` is down, `tasks-api` still creates the task with the raw title and `"normalized": false`.

## Endpoints

tasks-api:

- `GET /health`
- `GET /tasks`
- `POST /tasks` with `{"title": "..."}`: 201, or 400 for an empty title or a non-JSON body
- `GET /tasks/<id>`: 200 or 404
- `DELETE /tasks/<id>`: 204 or 404

title-normalizer:

- `GET /health`
- `POST /invoke` with `{"title": "  buy   milk "}` returns `{"title": "Buy milk"}`; 400 if `title` is not a string

## Run with Docker Compose

```bash
docker compose up --build
```

tasks-api is on `localhost:5050`, title-normalizer on `localhost:5001`. tasks-api starts only after title-normalizer is healthy.

```bash
curl -X POST localhost:5050/tasks -H 'Content-Type: application/json' -d '{"title": "  buy   milk "}'
docker compose down
```

## Run without Docker (two terminals)

Each service has its own `requirements.txt`.

```bash
# terminal 1
cd services/title-normalizer
pip install -r requirements.txt
flask --app app:create_app run --port 5001

# terminal 2
cd services/tasks-api
pip install -r requirements.txt
NORMALIZER_URL=http://localhost:5001 flask --app app:create_app run --port 5000
```

Try it:

```bash
curl -X POST localhost:5000/tasks -H 'Content-Type: application/json' -d '{"title": "  buy   milk "}'
curl localhost:5000/tasks
```

Stop terminal 1 and create another task: it still works, with `"normalized": false`.

## Test

Run in each service folder:

```bash
pytest
```

## CI/CD

`.github/workflows/Andrii.yml` runs on pull requests to `main` and on pushes to `main`.

| Job | What it does |
|---|---|
| `run_tests` | pytest and a Bandit report for each service, on Python 3.10, 3.11 and 3.12 |
| `build_images` | Builds both Docker images |
| `scan_images` | Trivy scan; fails on CRITICAL or HIGH findings that have a fix |
| `publish_images` | Pushes both images to ghcr.io, only on a push and only after the scan passes |
| `tasks_api_container`, `title_normalizer_container` | Start each container alone and call it |
| `containers_talk` | Runs both containers on one Docker network |
| `smoke_test` | Starts the Compose stack, posts a task and expects `"normalized": true` |
| `checks_passed` | Fails unless `run_tests`, `build_images` and `scan_images` all succeeded |
| `deploy` | Publishes the Bandit reports to GitHub Pages |

`main` is protected by a ruleset: a change needs a pull request, one approval and a green `checks_passed`. Repository admins can bypass it.

Images are tagged with the commit SHA:

```bash
docker pull ghcr.io/andriilazor/tasks-api:<commit-sha>
docker pull ghcr.io/andriilazor/title-normalizer:<commit-sha>
```
