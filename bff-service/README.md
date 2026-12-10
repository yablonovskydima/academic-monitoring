# BFF Service

The single entry point for the frontend. Users never call `import-service`, `ml-service`, `insights-service` or `auth-service` directly: the BFF verifies who is calling (through `auth-shared`), narrows every answer to what that user may see, composes responses from the other services, writes the audit trail, and keeps the curators' contact log.

## Who sees what

Every request resolves a `Viewer` (`services/scope_service.py`): the caller's verified claims, their **scope** and their token.

| Role | Scope | Can also |
|---|---|---|
| admin | every group | manage users and assignments, run training / inference, read the audit log |
| dean | the groups of their faculties (`faculty_ids` → groups from import-service) | see which groups have no active curator; read-only otherwise |
| curator | their `group_ids` | record contacts with their students |

Every service takes the viewer and narrows by its scope (`Scope.narrow`): a filter for a group outside the scope is dropped, and a student outside it answers `404` - for that viewer the student does not exist.

## Features

- **Students** - `GET /students`: the scope's students, most urgent first - `urgent` (not admitted to exams, high expulsion or debt risk, low index), `watch` (any moderate risk or medium index), `ok`. Each row has the name and group (import-service), the headline and risk levels (insights-service) and the date of the last contact. Filters: `group_ids`, `category`, `risk_type` (that risk is high), `attention`, `worsened_only`, `search` (name), plus `limit` / `offset`. `run` says which inference run the data comes from.
- **Student card** - `GET /students/{id}`: profile with email, the insight (reasons, risks, forecasts, `is_current`), history, changes and contacts.
- **Changes** - `GET /changes?group_ids=&worsened_only=true`: what changed in the latest run, with names.
- **Groups** - `GET /groups`: groups in scope; for deans and admins with their curators and `has_active_curator`. `GET /groups/summaries`: per-group summaries of the latest run.
- **Contact log** - `GET|POST /students/{id}/contacts`, `DELETE /contacts/{id}`: a curator records that they talked to a student (date, channel, summary, optional follow-up date); deans and admins read it; only the author deletes. Stored in the BFF's own database (`student_contacts`), the only data the BFF owns.
- **Admin** - `GET|POST|PATCH|DELETE /admin/auth/{users|curator-assignments|dean-assignments|audit-log}/...` forwarded to auth-service with the admin's token; `POST /ml/{training|inference}/jobs` and their status, `GET /ml/model-versions`.
- **Auth** - `POST /auth/login|refresh|logout`, `GET /auth/me`, passed through to auth-service.
- `GET /health`, `GET /health/services`.

## Audit

Viewing the student list, a card, changes or group summaries, adding or deleting a contact and starting an ml job are written to auth-service's audit log (`POST /audit-log/events`, recorded as the calling user, allowlisted actions only). The audit is written **before** the data is returned: if it cannot be written, the request fails with `503` instead of showing risk data without a trace. A contact whose audit write fails is removed again.

## Layout

- `clients/` - one HTTP client per service on top of `ServiceClient`. A network error or 5xx becomes `ServiceUnavailable` (→ `503`); a 4xx is answered with the downstream status and detail.
- `services/` - the business logic above; `dependencies.py` builds them, so tests replace the clients.
- `models/`, `repositories/` - the contact log.

## Not done yet

- Refresh token in an httpOnly cookie, CORS, rate limiting at the BFF.
- Caching: group / student directories and the verified claims are fetched on every request (claims to be cached from auth-service's RabbitMQ events).
- Student list filtering and ordering happen in the BFF over all of the scope's current insights - fine for a faculty, worth moving into insights-service for very large scopes.
- The insights endpoints exist only once `insights-service` is merged.

## Setup

```bash
docker compose up -d postgres-bff
uv sync --all-packages
uv run bff-service
```

Env vars (see `.env.example`): `DB_*_BFF_SERVICE`, `AUTH_SERVICE_URL`, `IMPORT_SERVICE_URL`, `ML_SERVICE_URL`, `INSIGHTS_SERVICE_URL` (all required), `BFF_SERVICE_PORT` (default `8000`), `DOWNSTREAM_TIMEOUT_SECONDS` (default `10`), and `JWT_SECRET_KEY` for `auth-shared`.

## Tests

```bash
uv run pytest bff-service/tests
```
