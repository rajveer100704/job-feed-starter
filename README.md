# job-feed-starter

A small job feed for freshers. `data/jobs.json` holds 325 fictional job posts with messy data:
mixed-case cities and aliases (`bangalore`, `Gurgaon`), reposts with `?utm_source=feed` tracking links,
and free-text experience ranges (`0-2 yrs`, `1-3 years`, `5+ years`). This repo turns them into a clean,
de-duplicated, fresher-only feed (206 posts open to 0–1 years of experience) and serves it three ways:

| Piece | Where | What it does |
|---|---|---|
| Library | `jobfeed/feed.py` | `load`, `normalize_city`, `normalize_url`, `min_years`, `is_fresher`, `dedupe`, `fresher_feed`, `search` |
| API | `jobfeed/api.py` | Flask app: `GET /jobs?city=Pune&q=analyst`, `GET /health` |
| Frontend | `web/` | Static, mobile-first page with a city filter and search box |

```
data/jobs.json ──► jobfeed/feed.py ──┬──► jobfeed/api.py        (GET /jobs, Render)
                                     └──► scripts/build_site.py ──► _site/feed.json + web/  (GitHub Pages)
```

The frontend reads a `feed.json` that `scripts/build_site.py` generates from `data/jobs.json` with the same
`search()` function the API uses, so the cleaning rules exist in one tested place.

## Requirements

- Python 3.10+ (CI runs 3.10, 3.12 and 3.13)
- Node.js is optional, used only for `node --check web/app.js`

## Installation

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt   # Flask, gunicorn, pytest
```

## Running tests

```bash
pytest -q
```

`tests/test_feed.py` contains the original tests (unchanged). `tests/test_search.py`, `tests/test_api.py` and
`tests/test_build_site.py` cover search, fresher edge cases, city and URL normalization, dedupe, the HTTP API and
the site build.

## Library usage

```python
from jobfeed.feed import load, search

jobs = load("data/jobs.json")
search(jobs, city="bangalore", role_contains="analyst")   # fresher-only, newest first
search(jobs, city="Pune", fresher_only=False)             # include experienced roles
```

- **City** is matched case-insensitively after alias resolution (`bangalore` → `Bengaluru`, `Gurgaon` → `Gurugram`,
  `Delhi` → `New Delhi`, `Navi Mumbai` → `Mumbai`).
- **role_contains** is a case-insensitive substring of the job title. Blank values mean "no filter".
- **Fresher** means the lowest number of years a post accepts is 0 or 1 (`Fresher`, `Internship`, `0-2 yrs`,
  `1-3 years` qualify; `2+ years` does not).
- **Duplicates** share company, title, city and link, compared case-insensitively, with city aliases resolved and
  tracking parameters (`utm_*`, `gclid`, `fbclid`, …) stripped from the URL. The first copy is kept.
- Results keep the dataset schema (`id, title, company, city, experience, posted_on, url`), with the city
  normalized, sorted by `posted_on` newest first (ties broken by `id`).

## Starting the API

```bash
flask --app jobfeed.api run            # http://127.0.0.1:5000  (development)
gunicorn jobfeed.api:app               # production (Linux/macOS; gunicorn does not run on Windows)
```

| Request | Response |
|---|---|
| `GET /jobs` | JSON array of fresher jobs, newest first. `X-Total-Count` header carries the count. |
| `GET /jobs?city=Pune&q=analyst` | Filtered by city (case-insensitive, alias-aware) and title keyword |
| `GET /jobs?fresher_only=false` | Include experienced roles (`true`/`false`/`1`/`0`; anything else is `400`) |
| `GET /health` | `{"status": "ok", "jobs_loaded": 325}` |

```bash
curl "http://127.0.0.1:5000/jobs?city=Pune&q=analyst"
```

Environment variables (all optional):

| Variable | Default | Purpose |
|---|---|---|
| `JOBS_DATA_PATH` | `data/jobs.json` in the repo | Dataset to serve |
| `CORS_ALLOW_ORIGIN` | `*` | `Access-Control-Allow-Origin` value |
| `PORT` | set by Render | Port gunicorn binds to |

## Running the frontend

```bash
python scripts/build_site.py              # writes _site/ (page + feed.json)
python -m http.server 8000 -d _site       # open http://localhost:8000
```

The page needs to be served over HTTP (not opened as a `file://` URL) because it fetches `feed.json`.
It supports deep links such as `/?city=Pune&q=analyst`, has loading, empty and error (with retry) states,
follows the system light/dark theme, and switches from one column on phones to two or three on wider screens.

## Deployment

### Frontend: GitHub Pages

`.github/workflows/pages.yml` runs the tests, builds `_site/` and deploys it on every push to `main`.
One-time setup: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
The site is published at `https://<github-user>.github.io/job-feed-starter/`. No secrets are required.

### Backend: Render

`render.yaml` is a Render Blueprint for a free Python web service. Build: `pip install -r requirements.txt`. Start:
`gunicorn jobfeed.api:app --bind 0.0.0.0:$PORT`. Health check: `/health`. Python: `PYTHON_VERSION=3.12.8`.

1. In the Render dashboard choose **New → Blueprint** and connect this GitHub repository.
2. Accept the `job-feed-api` service. Render builds and deploys, then redeploys on each push to `main`.
3. Optionally set `CORS_ALLOW_ORIGIN` to your Pages origin (e.g. `https://<github-user>.github.io`).

Free Render instances sleep when idle, so the first request after a pause can take up to about a minute.

### Continuous integration

`.github/workflows/ci.yml` runs `pytest -q` on Python 3.10, 3.12 and 3.13 and syntax-checks `web/app.js` on every
push and pull request.
