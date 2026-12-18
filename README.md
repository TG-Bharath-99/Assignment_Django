# Healthcare Backend API

WhatBytes backend internship assignment. The API keeps patient records private to their creators while allowing authenticated users to share a doctor directory. A separate assignment resource connects the two.

[**Open Swagger UI**](https://whatbytes-healthcare-backend.onrender.com/api/docs/) | [Health](https://whatbytes-healthcare-backend.onrender.com/health/) | [Database readiness](https://whatbytes-healthcare-backend.onrender.com/ready/)

[![Backend CI](https://github.com/TG-Bharath-99/Assignment_Django/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/TG-Bharath-99/Assignment_Django/actions/workflows/ci.yml)

## Verification

Backend #5 passed on [fe6ba82](https://github.com/TG-Bharath-99/Assignment_Django/commit/fe6ba82). The suite defines **27 pytest cases** including two-user isolation and concurrent doctor assignment. The **20 Postman requests** cover all 16 required operations with 24 assertions. Open the run summary under PostgreSQL verification for execution counts and measured coverage.

## Public demo

Render marked commit 5cde714 live. The free service can take 50 seconds or more to wake up. The [Blueprint](render.yaml) provisions a web service and PostgreSQL. Free databases [expire after 30 days](https://render.com/docs/free). See the [verification checklist](docs/assignment-compliance.md) for verification scope.

The render-demo profile uses the Render hostname, trusts HTTPS forwarding from Render's edge, runs migrations on startup and exposes interactive documentation. Use it only behind that proxy. Debug and demo seeding stay disabled. Use synthetic data exclusively. Registration is public and the doctor directory is shared. Check /ready/ and /api/docs/ on the assigned HTTPS domain before sharing it.

## Start locally

Install Docker with Compose v2 or later and start its engine. From the repository root, create the development configuration once.

```sh
cp .env.example .env
docker compose up --build
```

Windows PowerShell equivalent

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Use synthetic data only. The example credentials are public development placeholders. The API binds to loopback. PostgreSQL has no published port. A migration job must succeed before Gunicorn starts. Check [readiness](http://localhost:8000/ready/) then open [Swagger](http://localhost:8000/api/docs/), [ReDoc](http://localhost:8000/api/redoc/) or the [schema](http://localhost:8000/api/schema/). Documentation routes are enabled in development and render-demo only.

Import both files in [postman/](postman/), select the imported environment, then run the collection in order. It creates a random synthetic login, saves both tokens and IDs locally, verifies expected statuses and deletes its healthcare records. The account remains. Clear local environment values after use.

Optional seed from a second shell after setting DEMO_PASSWORD to a unique local passphrase of at least 12 characters

```sh
docker compose exec -e DEMO_PASSWORD api python manage.py seed_demo
```

The command reuses demo0@example.test and demo1@example.test in development. Repeat with the same password. Use a dedicated demo database.

## Manual setup and quality checks

Use Python 3.13 and a running PostgreSQL 17 database. Create a local database and role matching your .env. The test role needs CREATEDB for pytest's separate database. Keep these privileges out of production. Use the copy command above if .env is absent.

```sh
python -m venv .venv
source .venv/bin/activate
# PowerShell activation instead
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python manage.py migrate
python manage.py runserver
```

From the activated environment with the development database available

```sh
ruff check .
ruff format --check .
python manage.py check
python manage.py makemigrations --check --dry-run
pytest --cov=clinic --cov-report=term-missing
python manage.py spectacular --file schema.yml --validate
pip-audit
docker compose config -q
```

Open [Actions](https://github.com/TG-Bharath-99/Assignment_Django/actions) and select a run for pytest counts, coverage and Postman results. Newman runs the collection against an isolated Django HTTP server backed by PostgreSQL on the runner. The public Render instance is separate.

Pushes and pull requests trigger [CI](.github/workflows/ci.yml) with Python dependency caching, PostgreSQL, Django checks, migration application, pytest coverage, schema validation, Compose and image checks, Ruff and an audit. Aim for 90% meaningful coverage. Set a gate after measuring the baseline.

## Configuration

|Variable|Purpose|
|---|---|
|APP_ENV|Only development enables docs and seed command. Other values select production controls.|
|DEBUG|1 enables debug in development only. Keep 0 for review.|
|SECRET_KEY|Django and JWT signing secret. Generate a unique random production value of at least 50 characters.|
|ALLOWED_HOSTS|Comma-separated hostnames without spaces or ports|
|POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD|Database name and role credentials|
|POSTGRES_HOST, POSTGRES_PORT|Local connection. Compose overrides with db and 5432.|
|ACCESS_MINUTES, REFRESH_DAYS|Access and refresh lifetimes, default 10 minutes and one day|
|AUTH_RATE|Shared registration, login and refresh throttle, default 20/min per IP per process|
|DEMO_PASSWORD|Optional seed command input|

For deployment supply independent secrets and explicit hosts, use APP_ENV=production, serve via HTTPS and run `python manage.py check --deploy`. Review [deployment limitations](docs/security.md) first.

## API reference

Send JSON. Register with `{"name":"Example","email":"review@example.test","password":"<unique passphrase>"}`. A 201 response resembles `{"id":1,"name":"Example","email":"review@example.test"}`. Login with email and password. Use the returned access value as `Authorization: Bearer <access>` or paste the raw access token in Swagger's Authorize dialog. See [worked requests](docs/api-examples.md).

|Path|Methods and success codes|Authorization|
|---|---|---|
|/api/auth/register/|POST 201|Public|
|/api/auth/login/|POST 200|Public|
|/api/auth/token/refresh/|POST 200|Valid refresh token|
|/api/auth/logout/|POST 204|Bearer and own refresh token|
|/api/patients/|POST 201, GET 200|Authenticated, own records|
|/api/patients/{id}/|GET, PUT, PATCH 200, DELETE 204|Owner only|
|/api/doctors/|POST 201, GET 200|All authenticated users|
|/api/doctors/{id}/|GET 200, PUT and PATCH 200, DELETE 204|Authenticated read, creator or superuser write|
|/api/mappings/|POST 201, GET 200|Patient owner|
|/api/mappings/{patient_id}/|GET 200 returns doctors|Patient owner|
|/api/mappings/{id}/|DELETE 204 removes mapping|Patient owner|
|/health/, /ready/|GET 200, readiness may return 503|Public|
|/api/schema/, /api/docs/, /api/redoc/|GET 200|Public in development only|

Collections use descending IDs, `?page=1&page_size=20` (maximum size 100) and `{"count":0,"next":null,"previous":null,"results":[]}`. Search doctors with `?search=cardiology`. PUT requires all mandatory writable fields and resets omitted optional fields. PATCH preserves omitted values. Successful deletes have empty bodies.

## Design

```mermaid
flowchart LR
  Client --> Gunicorn --> Django --> DRF --> ORM --> PostgreSQL
  Migrate --> PostgreSQL
```

```mermaid
erDiagram
  USER ||--o{ PATIENT : owns
  USER ||--o{ DOCTOR : creates
  PATIENT ||--o{ ASSIGNMENT : has
  DOCTOR ||--o{ ASSIGNMENT : receives
```

```mermaid
sequenceDiagram
  Client->>API: Login with email and password
  API-->>Client: Access and refresh JWTs
  Client->>API: Bearer access token
  API-->>Client: Authorized records
  Client->>API: Refresh
  API-->>Client: New pair and old refresh revoked
  Client->>API: Logout with bearer and current refresh
  API-->>Client: 204
```

Existing access tokens can work until expiration after logout. Simple JWT persists outstanding refresh tokens in PostgreSQL.

|Directory|Contents|
|---|---|
|config/|Environment settings, safe logging, URL registration, ASGI and WSGI|
|clinic/|Models, migrations, DRF serializers, permissions, pagination, views, schema and seed command|
|tests/|pytest-django API and concurrency tests|
|postman/|Collection and local environment|
|docs/|[Architecture](docs/architecture.md), [security](docs/security.md), [interview guide](docs/interview-preparation.md)|
|.github/workflows/|GitHub Actions|

One Django app keeps related models and transactions together. The API uses a shared directory and hard deletion for assignment simplicity. Before expanding usage, review retention and consent, add shared rate limiting, measure search performance and introduce audit events with a reviewed privacy policy.
