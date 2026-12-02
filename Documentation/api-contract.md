# API Contract Specification (v1)

## Base Rules

- Base path: `/api/v1`.
- Content type: `application/json`.
- All timestamps use UTC ISO 8601 format.
- ID fields are stable, opaque integers in v1.

## Auth and Authorization

- API access requires authenticated user context except for explicitly public endpoints.
- Proxy-only access (`REQUIRE_TRUSTED_PROXY=1`, the default): requests whose socket peer is not a configured trusted proxy (loopback included) receive `403` with error code `forbidden`, before authentication. Pages get a plain-text `403`. `GET /api/v1/health` is exempt.
- Session authentication endpoints:
  - `GET /api/v1/auth/stfd/login-url` (public, returns the URL that starts an STFD sign-in when STFD mode is enabled)
  - `GET /api/v1/auth/stfd/start` (public, records a sign-in `state` in the session and redirects to STFD)
  - `POST /api/v1/auth/login` (public, expects `token` + `state` when STFD mode is enabled; otherwise expects `email` + `password`)
  - `GET /api/v1/auth/me` (authenticated)
  - `POST /api/v1/auth/logout` (authenticated)
- Public catalog endpoints:
  - `GET /api/v1/jigsaws` (public read-only browse; unauthenticated and non-admin callers do not see retired jigsaws)
  - `GET /api/v1/jigsaws/thumbnail-images` (public read-only browse; unauthenticated and non-admin callers do not receive retired-jigsaw thumbnails)
- Role/capability checks are enforced server-side for all protected routes.
- Authorization is capability-driven in v1; route handlers validate required capabilities and return `403` for authenticated callers that lack them.
- Operational health endpoint `GET /api/v1/health` is allowed without authentication.
- Mutating authenticated endpoints (`POST`, `PATCH`, `DELETE`) require an `X-CSRF-Token` header that matches the session CSRF token.
- When canonical-host enforcement is enabled (`CANONICAL_HOST_ENFORCEMENT=strict`), requests received on a non-canonical host are rejected with `421 Misdirected Request` and API error code `misdirected_request`.

## Resource Endpoints (initial)

- `GET /api/v1/jigsaws`
- `GET /api/v1/health`
- `GET /api/v1/system/health`
- `POST /api/v1/system/health/probe`
- `GET /api/v1/system/proxy-diagnostics`
- `GET /api/v1/auth/stfd/login-url`
- `GET /api/v1/auth/stfd/start`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `PATCH /api/v1/auth/me`
- `POST /api/v1/auth/logout`
- `POST /api/v1/jigsaws`
- `GET /api/v1/jigsaws/{id}`
- `GET /api/v1/jigsaws/thumbnail-images`
- `PATCH /api/v1/jigsaws/{id}`
- `DELETE /api/v1/jigsaws/{id}` (retire/archive semantics)
- `DELETE /api/v1/jigsaws/{id}/permanent` (hard-delete semantics)
- `POST /api/v1/jigsaws/{id}/enrich-from-images`
- `GET /api/v1/users`
- `POST /api/v1/users`
- `PATCH /api/v1/users/{id}`
- `DELETE /api/v1/users/{id}`
- `GET /api/v1/roles`
- `GET /api/v1/audit-events`
- `GET /api/v1/audit-events/facets`
- `GET /api/v1/security/blocked-ips`
- `POST /api/v1/security/blocked-ips`
- `DELETE /api/v1/security/blocked-ips/{id}`
- `GET /api/v1/security/sessions`
- `DELETE /api/v1/security/sessions/{id}`
- `GET /api/v1/system/database-backups`
- `POST /api/v1/system/database-backups`
- `GET /api/v1/system/database-backups/{id}/download`
- `DELETE /api/v1/system/database-backups/{id}`
- `GET /api/v1/ai-usage/diagnostics`
- `GET /api/v1/loans`
- `POST /api/v1/loans`
- `POST /api/v1/loans/{id}/return`
- `GET /api/v1/jigsaws/{id}/images`
- `POST /api/v1/jigsaws/{id}/images`
- `GET /api/v1/jigsaws/{id}/images/{image_id}/content`
- `GET /api/v1/image-library/images`
- `POST /api/v1/image-library/uploads`
- `DELETE /api/v1/image-library/images/{image_id}`
- `PATCH /api/v1/image-library/images/{image_id}/assign`
- `PATCH /api/v1/image-library/images/{image_id}/tag`
- `PATCH /api/v1/image-library/images/{image_id}/ai-suggestions`
- `PUT /api/v1/image-library/images/{image_id}/content`
- `POST /api/v1/image-library/images/{image_id}/create-jigsaw`
- `POST /api/v1/image-library/bulk-create-jigsaws`
- `POST /api/v1/image-library/bulk-create-jigsaws/unassigned-box`
- `GET /api/v1/image-library/bulk-create-jigsaws/{job_id}`
- `GET /api/v1/image-library/bulk-create-jigsaws/{job_id}/items`
- `POST /api/v1/image-embeddings/backfill`
- `GET /api/v1/image-embeddings/backfill/{job_id}`
- `GET /api/v1/image-embeddings/diagnostics`
- `GET /api/v1/image-library/images/{image_id}/match-suggestions`
- `GET /api/v1/images/{image_id}/content`
- `GET /api/v1/jigsaws/{id}/diary-entries`
- `GET /api/v1/diary-feed`
- `POST /api/v1/jigsaws/{id}/diary-entries`
- `PATCH /api/v1/diary-entries/{id}`
- `DELETE /api/v1/diary-entries/{id}`

## Health Endpoint Response

- `GET /api/v1/health` (public unauthenticated) returns minimal liveness payload:
  - `status`: static service status (`ok` when reachable)
- `GET /api/v1/system/health` (administrator-only) returns extended runtime diagnostics:
  - `status`: static service status (`ok`)
  - `environment`: current runtime environment (`dev`, `test`, `prod`)
  - `version`: deployed app version (`APP_VERSION`)
  - `build_sha`: source commit SHA (`APP_BUILD_SHA`)
  - `build_time`: UTC build timestamp (`APP_BUILD_TIME`, may be blank for local builds)
  - `image_embeddings`: embedding runtime snapshot (`enabled`, model identity, local-only mode, runtime readiness/error)
- `POST /api/v1/system/health/probe` (administrator-only, CSRF required) runs active service probes and backs the admin **Service Health** tab:
  - Request body (optional JSON object):
    - `force` (boolean, default `false`): bypass the result cache.
    - `probes` (non-empty list, default all): any of `ai`, `image_embeddings`.
  - Probe statuses: `ok`, `degraded`, `down`, `disabled`.
  - `ai` probe: sends a minimal text-only chat-completion request to the configured AI provider (same transport as image inference) and expects `{"ok": true}` back. Each live run is recorded as an `AiUsageEvent` with `operation=health_probe`, so its cost appears in AI Spend. Each run of `scripts/ai_benchmark.py` is likewise recorded as one `AiUsageEvent` with `operation=ai_benchmark`, no user and no image, holding the run's total cost (per-model costs in its payload); it counts toward the daily AI budget. `down` on transport/HTTP failure or incomplete config; `degraded` on an unexpected answer or latency above `AI_HEALTH_PROBE_SLOW_MS` (default 15000). Timeout: `AI_HEALTH_PROBE_TIMEOUT_SECONDS` (default 20).
  - `image_embeddings` probe: embeds a built-in 64x64 reference PNG with the real engine (test fallback never used). `down` if runtime dependencies are missing or inference fails; `degraded` if the vector is not unit-normalised or its dimension differs from stored embeddings for the active model key.
  - Results are cached per probe for `HEALTH_PROBE_CACHE_SECONDS` (default 60).
  - Response `data`:
    - `overall_status`: `down` if any enabled probe is down, else `degraded` if any is degraded, else `ok`.
    - `cache_seconds`
    - `probes.<name>`: `status`, `checked_at`, `latency_ms`, `cached`, `error_code`, `error_message`, `details` (AI: `model`, `endpoint_host`, `http_status`, `total_tokens`, `cost_usd`; embeddings: `model_key`, `model_was_loaded`, `vector_dim`, `vector_norm`, `stored_vector_dims`). Secrets such as the API key are never returned.
- `GET /api/v1/system/proxy-diagnostics` (administrator-only, `Cache-Control: no-store`) reports what the reverse proxy does with forwarding headers; backs the **Visitor address handling** card on the Service Health tab (plain-language status for service managers, plus a copyable technical report for technicians):
  - The caller sends probe headers: `X-Jigsaurium-Proxy-Probe: 1`, `Forwarded: for=192.0.2.1;proto=http;host="<host>:1"`, `X-Forwarded-For: 192.0.2.2`, `X-Forwarded-Host: <host>:1`, `X-Forwarded-Proto: http` (192.0.2.0/24 is a documentation-only range).
  - Query: `probe_host` (optional, up to 255 chars): the host the browser used; defaults to the request host.
  - Response `data`:
    - `probe_sent`, `remote_addr`, `remote_is_trusted_proxy`
    - `config`: `trusted_proxy_header`, `trusted_proxy_cidrs`, `trusted_proxy_hops`
    - `received`: raw `host`, `forwarded`, `x_forwarded_for`, `x_forwarded_proto`, `x_forwarded_host`, `x_real_ip`
    - `findings` (only when the probe was sent): per header (`forwarded`, `x_forwarded_for`, `x_forwarded_proto`, `x_forwarded_host`) one of `passed_through` (client value arrived unchanged), `appended` (proxy added its own value after it), `overwritten` (proxy replaced it), `stripped` (nothing arrived)
    - `recommended_trusted_proxy_header`: `x-forwarded` when the proxy sets `X-Forwarded-For`, else `forwarded` when it sets `Forwarded`, else `null`
    - `checks`: ordered list of `{id, passed, problem, detail}`; `passed` is `true`, `false`, or `null` (not checked). `problem` is a plain-language sentence for service managers; `detail` is technical, for whoever fixes it. Checks:
      - `proxy_only_access`: `REQUIRE_TRUSTED_PROXY` is on and `TRUSTED_PROXY_CIDRS` is non-empty.
      - `arrived_via_proxy`: the probe's socket peer is in `TRUSTED_PROXY_CIDRS`.
      - `visitor_address_trusted`: the proxy sets the client-IP header family that `TRUSTED_PROXY_HEADER` uses.
      - `proxy_range_excludes_visitors`: the resolved visitor address is neither inside `TRUSTED_PROXY_CIDRS` nor one of the probe's fake values (a visitor inside the range is skipped as a proxy, so the fake value wins). `null` unless the two checks above pass.
      - `secure_cookies`: `SESSION_COOKIE_SECURE` is on (it is, unless `ALLOW_INSECURE_HTTP=1`).
      - `hsts`: `ALLOW_INSECURE_HTTP` is off and `HSTS_MAX_AGE_SECONDS` is positive.
    - `verdict`: `ok` (every check passed), `unsafe` (any check failed), or `unknown` (no probe sent)
    - `messages`: the `problem` text of each failed check
    - `X-Forwarded-Host`/`X-Forwarded-Proto` that pass through from the client are reported in `findings` only and do not change the verdict: a faked value only changes that client's own response (canonical-host check, whether HSTS is added).
    - `resolved_client_ip`, `resolved_scheme`, `resolved_host`

## Filtering, Sorting, Pagination

- Pagination query params: `page` (1-based), `page_size`.
- Sorting query params: `sort` and `order` (`asc` or `desc`).
- Filtering uses explicit query params, for example:
  - `status=available`
  - `piece_count_min=500`
  - `piece_count_max=2000`
  - `q=landscape`

## Standard Success Shape

```json
{
  "data": {},
  "meta": {
    "request_id": "req_abc123"
  }
}
```

## Standard List Shape

```json
{
  "data": [],
  "meta": {
    "page": 1,
    "page_size": 25,
    "total_items": 100,
    "total_pages": 4,
    "request_id": "req_abc123"
  }
}
```

## Standard Error Shape

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid request payload.",
    "details": [
      {
        "field": "piece_count",
        "issue": "must be greater than zero"
      }
    ]
  },
  "meta": {
    "request_id": "req_abc123"
  }
}
```

## Authentication Payload Notes

- Login request body (local mode):

```json
{
  "email": "admin@example.com",
  "password": "example-credential"
}
```

- Login success includes user context and a CSRF token:

```json
{
  "data": {
    "user": {
      "id": 1,
      "email": "admin@example.com",
      "display_name": "Administrator",
      "is_active": true,
      "roles": ["administrator"],
      "capabilities": ["audit.read", "diary.create", "diary.update_any"]
    },
    "csrf_token": "generated-token",
    "auth_provider": "local",
    "session_identifier": "opaque-session-id"
  },
  "meta": {
    "request_id": "req_abc123"
  }
}
```

- `GET /api/v1/auth/me` also returns `csrf_token` so SPA clients can recover CSRF state after page reload.
- Auth responses (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`) include `session_identifier` for current app-session identification.
- Auth responses (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`) include `auth_provider` (`local` or `stfd`).
- STFD mode login request body:

```json
{
  "token": "jwt-from-stfd",
  "state": "state-returned-by-stfd"
}
```

- `GET /api/v1/auth/stfd/login-url` returns:
  - `enabled: false`, `allow_local_login: true`, and `login_url: null` when STFD mode is disabled.
  - `enabled: true`, `allow_local_login`, and `login_url` (the app-relative path of `GET /api/v1/auth/stfd/start`) when STFD mode is enabled.
- STFD sign-in flow:
  1. The browser opens `GET /api/v1/auth/stfd/start`. It stores a fresh random `state` in the session (valid 10 minutes, one use) and answers `302` to `<STFD_ASSERT_BASE_URL>/<STFD_APP_UNI>?redirect_uri=…&state=…&response_mode=fragment` (`Cache-Control: no-store`). It returns `404` `not_found` when STFD mode is disabled.
  2. STFD signs `state` into the token as `nonce` and returns to `STFD_REDIRECT_URI` with `#token=…&state=…` in the URL fragment, so the token never reaches server or proxy logs.
  3. The SPA removes both from the address bar and posts them to `POST /api/v1/auth/login`.
- An STFD login is refused with `401` `authentication_failed` unless all of these hold:
  - the session holds an unexpired pending `state` equal to the posted `state` (consumed by any attempt, successful or not), and the token's `nonce` equals it;
  - the token is signed with `STFD_SHARED_KEY` (HS256) and has `sub`, `email`, `app`, `roles`, `step_up_roles` (a list), `iat`, `exp`, `jti` and `nonce`, plus `iss` equal to `STFD_ISSUER` when that is set;
  - `app` equals `STFD_APP_UNI`;
  - `iat` is at most 120 seconds old and `exp - iat` is at most 300 seconds (5 seconds clock leeway);
  - `jti` (16–128 URL-safe characters) has not been used before. Used ids are kept in `stfd_used_tokens` until the token could no longer pass the age check.
- STFD 2FA hop-up (step-up), matching the STFD Python kit. STFD can require a fresh TOTP check for a whole application or for chosen roles. Until the user has one, STFD leaves those roles out of `roles` and lists every gated role the user holds in `step_up_roles`; while the user is verified, the token also carries `2fa_verified: true`, `mfa_exp` (when the check runs out) and `mfa_idle` (seconds of inactivity it allows, default 1800), plus `mfa_required` when the whole application is gated.
  - Local role assignments record every role the user holds in STFD (`roles` plus `step_up_roles`), so signing in without a hop-up never removes a gated role.
  - On each request a gated role counts only while `mfa_exp` is in the future, and each request moves `mfa_exp` forward to now plus `mfa_idle`. Once it passes, gated roles stop counting and the user stays signed in with the rest. If `mfa_required` is true, the session ends instead (session termination reason `mfa_expired`). A gated role that arrives in `roles` without `mfa_exp` is not counted.
  - The user object in auth responses (`POST /api/v1/auth/login`, `GET` and `PATCH /api/v1/auth/me`) includes `roles` (the roles usable now) and `step_up_roles` (roles the user holds but may use only after a hop-up; always `[]` for local sign-in).
  - An endpoint that needs a role the user holds but may not use yet returns `403` with error code `step_up_required` and details `[{"field": "role", "issue": "<role name>"}]`.
  - `GET /api/v1/auth/stfd/start?step_up=1&want_role=<role name>` starts a hop-up: STFD asks for TOTP first (enrolling the user if needed), then returns as for a normal sign-in. An unknown `want_role`, or `want_role` without `step_up=1`, returns `422` `validation_error`. A sign-in started this way fails rather than looping: `401` `authentication_failed` if the token comes back without `2fa_verified`, and `403` `forbidden` if it lacks the wanted role.
  - The SPA shows a "Verify with 2FA" button while `step_up_roles` is not empty. On `step_up_required` it starts the hop-up straight away for reads, and asks the user to select the button for changes, so unsaved work is not lost. After the hop-up it returns to the view the user was on.
  - Right after an STFD sign-in whose `step_up_roles` is not empty, the SPA starts the hop-up before loading any data, so the held-back roles are never tried first.
  - The SPA starts at most one hop-up per page: once the redirect begins, other reads that need it do not start another (each `GET /api/v1/auth/stfd/start` replaces the single pending sign-in state), and the status stays on one "Redirecting to STFD" message. The page that loads on return from a hop-up never starts another one automatically, so a hop-up that did not help cannot loop.
- In STFD mode with `STFD_ALLOW_LOCAL_LOGIN=0`, login requests must include `token` (and `state`).
- In STFD mode with `STFD_ALLOW_LOCAL_LOGIN=1`, login requests may use either STFD token or local email/password.
- In STFD mode, local account edits via `PATCH /api/v1/auth/me` are rejected with `403`; profile/password are managed by STFD.
- Auth payload user objects include a derived `capabilities` array to support SPA feature-gating without hardcoding role names.
- Current role capability defaults are documented in `Documentation/domain-rules.md` under "Role Capability Catalogue (Current Default Mapping)".
- v1 does not yet provide runtime role-capability management endpoints; mapping changes currently require code + deploy.
- `PATCH /api/v1/auth/me` allows users to update their own `display_name` (username) and change password with `current_password` + `new_password`. A password change terminates the user's other active sessions (reason `password_changed`); the session making the change stays signed in.
- `PATCH /api/v1/auth/me` rejects email changes.
- Repeated failed login attempts for the same client/IP + email are rate-limited; blocked attempts return `429` and include `Retry-After`.
- Login throttle counters are persisted in shared database state so rate limits remain consistent across multi-worker/multi-instance app deployments.
- When login rate limiting trips, the resolved client IP is also inserted/extended in `blocked_ips` for the same block window so all routes are temporarily blocked for that client.
- A second, email-wide limit counts failures for one email across all client IPs; when it trips, login for that email returns `429` with `Retry-After` until the block window ends. It does not add `blocked_ips` entries.
- Repeated request probing that yields 5 consecutive `404` responses from the same client IP triggers a 24-hour temporary block; blocked requests return `429` and include `Retry-After`.
- Active blocked IP entries are persisted in the `blocked_ips` table and can be managed by administrators.

- User-field validation baseline:
  - `email` must be valid format and `<= 255` chars.
  - `display_name` must be `<= 255` chars and must not contain control chars or angle brackets.
  - `POST /api/v1/users` requires `password` (12-256 chars, no control chars).
  - `PATCH /api/v1/users/{id}` can reset a user's password via optional `password` field (same constraints). A reset terminates all of that user's active sessions (except the administrator's own, when resetting their own password).
  - Login `password` must be non-empty, `<= 256` chars, and must not contain control chars.
  - Administrators cannot deactivate their own account (`PATCH /api/v1/users/{id}` returns `409` for self-deactivation).
  - `DELETE /api/v1/users/{id}` is administrator-only and permanently deletes one inactive user.
  - Active users cannot be deleted (`409` conflict); deactivate first via `PATCH /api/v1/users/{id}`.
  - Users with an active app session cannot be deleted (`409` conflict).
  - User deletion hard-deletes user-owned rows that cannot safely outlive the account (for example loans, created diary entries, user-role links, user sessions, and actor-linked audit/AI bulk-job history) and nulls nullable attribution references where supported (for example image uploader attribution).

- Audit endpoint notes:
  - `GET /api/v1/audit-events` requires `audit.read` capability.
  - Administrators receive unfiltered audit events; non-admin callers are scoped to events where `actor_user_id` matches the caller. Filters never widen that scope.
  - Optional filters (combined with AND; invalid values return `422` `validation_error`):
    - `action` (exact event, for example `jigsaw.updated`), or `category` (every event whose action starts with `<category>.`, for example `jigsaw`);
    - `actor_user_id` (a user id, or `system` for events with no actor);
    - `entity_type` and `entity_id` (one record's history when both are given);
    - `q` (case-insensitive text, up to 200 characters, matched against the event, record type and id, details, client IP, and the account's name and email; `%` and `_` are taken literally);
    - `from` and `to` (ISO 8601 date-times, inclusive).
  - Each event also includes `actor` (`{id, display_name, email}`, or `null` for system events or deleted accounts), `client_ip`, and `payload` (the parsed details object, or `null`). The original fields, including `payload_json`, are unchanged.
  - Edits record before/after values in `payload.changes` as `{field: {"from": old, "to": new}}` for jigsaw edits (`jigsaw.updated`, `jigsaw.status_changed`), user edits (`user.updated`) and image tag changes (`jigsaw.image_tag_updated`). Passwords are recorded only as `{"password": {"changed": true}}`. Events recorded before this change have no `changes`.
  - `GET /api/v1/audit-events/facets` (also `audit.read`, same scope) returns the values the filters can offer: `actions`, `entity_types`, `actors` (`{id, display_name, email}`) and `has_system_events`.
  - Optional pagination query params:
    - `page` (integer `>= 1`, default `1`)
    - `page_size` (integer `1..200`, default `25`)
  - Legacy query param `limit` is still accepted as an alias for `page_size`.
  - Response uses standard list `meta` fields (`page`, `page_size`, `total_items`, `total_pages`).

- Blocked-IP admin endpoint notes:
  - `GET /api/v1/security/blocked-ips` is administrator-only and returns active blocks by default.
  - Optional query `include_expired=true` includes expired block rows for diagnostics.
  - `POST /api/v1/security/blocked-ips` is administrator-only and accepts:
    - `ip_address` (required IPv4/IPv6)
    - `duration_hours` (optional integer, default `24`, range `1..720`)
    - `reason` (optional string, max `255` chars)
    - `notes` (optional string, max `4000` chars)
  - `DELETE /api/v1/security/blocked-ips/{id}` removes a block row and unblocks that IP immediately.

- Session admin endpoint notes:
  - `GET /api/v1/security/sessions` is administrator-only and lists currently active app sessions.
  - Session rows include:
    - session row id (`id`)
    - app session identifier (`session_identifier`)
    - signed-in user summary (`user.id`, `user.email`, `user.display_name`)
    - origin IP (`origin_ip_address`) resolved from trusted forwarded headers
    - `auth_provider`, `created_at`, and `last_activity_at`
  - `DELETE /api/v1/security/sessions/{id}` is administrator-only and terminates one active app session.
  - After termination, the next authenticated API request made with that terminated session returns `401`.
  - App sessions expire after 120 minutes of inactivity by default; timeout is configurable via `SESSION_IDLE_TIMEOUT_MINUTES`.

- Database backup endpoint notes:
  - `GET /api/v1/system/database-backups` is administrator-only and returns backup history newest-first.
  - `POST /api/v1/system/database-backups` is administrator-only and creates an async backup job.
  - Backup rows include filename, environment label, app version, status (`queued`, `running`, `completed`, `failed`), created/start/heartbeat/completion timestamps (`heartbeat_at` is the last time a running job reported progress), and optional failure message.
  - Listing, creating or deleting backups first marks any `queued`/`running` backup whose heartbeat is older than `DB_BACKUP_STALE_AFTER_SECONDS` as `failed` ("Interrupted"); see `domain-rules.md`.
  - Backups are written as a stream (rows read with a server-side cursor, compressed on the fly to a `.tmp` file, then renamed), so memory use does not grow with database size. Downloads are streamed from disk.
- Backup output format is MySQL-compatible SQL (`file_format = mysql_sql`) and includes schema + data.
- Backup files are compressed (`.sql.gz` by default, `.sql.bz2` when configured) and remain import-compatible after decompression.
- Binary image/blob columns are emitted as `UNHEX(...)` SQL values, with chunked variable assembly for large blobs to reduce per-statement packet size.
- Backup filename format: `jigsaurium-<env>-v<version>-<utc timestamp>.sql.gz` (or `.sql.bz2` / `.sql` depending on compression setting) where `prod` maps to `live` for the environment token. A leading `v` on `APP_VERSION` is dropped so names never read `vv`.
- `GET /api/v1/system/database-backups/{id}/download` is administrator-only and returns the SQL file when status is `completed`; non-completed rows return `409`.
- `DELETE /api/v1/system/database-backups/{id}` is administrator-only, removes the backup row and deletes the stored file, and returns `409` for running backups.

- AI diagnostics endpoint notes:
  - `GET /api/v1/ai-usage/diagnostics` is admin-only.
  - Optional pagination query params for the `recent_calls` list:
    - `page` (integer `>= 1`, default `1`)
    - `page_size` (integer `1..200`, default `25`)
  - Legacy query param `limit` is still accepted as an alias for `page_size`.
  - Response includes:
    - spend/call/token summaries for `today`, `last_7_days`, and `last_30_days`
    - 30-day grouped breakdowns by operation and by model
    - recent call diagnostics including status, token/cost fields, request id, image metadata, provider error hints (for example parsed HTTP status from provider error text), and stored per-call payload details for troubleshooting
    - `recent_calls_pagination` metadata (`page`, `page_size`, `total_items`, `total_pages`)

- Loan endpoint notes:
  - `GET /api/v1/loans` is admin-only in the initial administrative rollout.
  - `POST /api/v1/loans` is admin-only in the initial administrative rollout.
  - `POST /api/v1/loans/{id}/return` is admin-only and closes an active/overdue loan.
  - `POST /api/v1/loans` request body requires:
    - `borrower_user_id` (positive integer)
    - `jigsaw_id` (positive integer)
  - `borrower_user_id` may reference an active user with `member`, `borrower` (legacy), or `administrator` role.
  - Loan checkout sets `checked_out_at` to current UTC time.
  - Loan checkout sets `due_at` to four weeks (28 days) after `checked_out_at`.
  - Loan checkout returns `409` when the target jigsaw is not currently available.
  - Loan checkout updates jigsaw status to `on_loan`.
  - Loan return sets `returned_at` to current UTC time and sets loan status to `returned`.
  - Loan return sets jigsaw status to `available` when the linked jigsaw is currently `on_loan`.
  - Loan return returns `409` when the loan is not active/overdue.

- Image library endpoint notes:
  - `DELETE /api/v1/image-library/images/{image_id}` requires `image.delete` capability.
  - Non-admin callers can delete only unassigned images (`jigsaw_id = null`); assigned-image deletion returns `403`.
  - `PUT /api/v1/image-library/images/{image_id}/content` requires `image.upload` capability.

- Jigsaw metadata notes:
  - `GET /api/v1/jigsaws` supports optional pagination query params `page` and `page_size` (or legacy `limit` alias).
  - `GET /api/v1/jigsaws` is public for browse use; unauthenticated and non-admin callers exclude `retired` records.
  - When pagination params are provided, response includes standard list `meta` fields (`page`, `page_size`, `total_items`, `total_pages`).
  - `GET /api/v1/jigsaws/thumbnail-images` returns one preferred image per jigsaw for fast stock-list thumbnail rendering.
  - `GET /api/v1/jigsaws/thumbnail-images` is public for browse use; unauthenticated and non-admin callers exclude thumbnails linked to retired jigsaws. For unauthenticated callers each entry omits `uploaded_by_user_id`, `filename`, `user_comment`, `captured_at` and `captured_at_source`.
  - Image and backup downloads send `Content-Disposition` with a sanitised quoted `filename` (no quotes, backslashes, slashes or control characters; non-ASCII as `_`) plus the full name as RFC 5987 `filename*`.
  - `GET /api/v1/images/{image_id}/content?variant=thumbnail|preview` is available to unauthenticated callers only for non-retired jigsaw-linked images. Guests receive only generated (re-encoded) derivatives; if a derivative could not be generated they get `404`, never the original bytes.
  - `GET /api/v1/images/{image_id}/content` (`variant=original`) remains authenticated-only.
  - `POST /api/v1/jigsaws` requires `jigsaw.create` capability and allows empty values for all jigsaw fields; omitted/blank `status` defaults to `available`.
  - `PATCH /api/v1/jigsaws/{id}` requires `jigsaw.update` capability.
  - Non-admin callers cannot set jigsaw status to `retired` through `PATCH /api/v1/jigsaws/{id}`.
  - Duplicate `title` values are allowed.
  - Jigsaw payloads now support optional fields: `series_name`, `series_number`, `manufacturer`, `artist`, `dimensions_cm`, `description`, `last_completed_at`.
  - `last_completed_at` uses UTC ISO 8601 format.
  - `DELETE /api/v1/jigsaws/{id}` is administrator-only and retires the jigsaw (soft delete).
  - `DELETE /api/v1/jigsaws/{id}/permanent` is administrator-only and permanently removes the jigsaw and deletes linked images, diary entries, and loans.

- Jigsaw image endpoint notes:
  - `GET /api/v1/jigsaws/{id}/images` requires `image.manage_library` capability.
  - `POST /api/v1/jigsaws/{id}/images` requires `image.upload` capability.
  - Non-admin callers receive `404` for retired jigsaws on these routes.
  - `POST /api/v1/jigsaws/{id}/images` expects multipart form data:
    - `tag` (optional string, defaults to `untagged` when omitted)
    - `comment` (optional string up to 2000 chars; stored as user feedback on the image)
    - `image` (required file, image MIME type)
  - Accepted upload MIME types are raster formats only: `image/jpeg`, `image/png`, `image/webp`, `image/gif`, `image/heic`, `image/heif`.
  - SVG and other active image-document formats are rejected.
  - File content must decode as one of those formats (the declared MIME type is not trusted); otherwise `422` with issue `file content is not a supported raster image`. The stored `mime_type` is the detected format.
  - Uploaded images are stored in the database for v1.
  - Image payloads include derivative URLs:
    - `content_url` (original, versioned with `v=<content_version>`)
    - `thumbnail_url` (`variant=thumbnail`, optimized for inventory/list tables, versioned with `v=<content_version>`)
    - `preview_url` (`variant=preview`, optimized for hover/magnify preview, versioned with `v=<content_version>`)
  - Image payloads include `content_version` (monotonic integer for cache-busting image URLs when bytes/derivatives change).
  - Image content hash (`SHA-256`) is used for duplicate suppression; uploading identical bytes returns the existing image instead of creating a duplicate row.
  - Image payloads include optional capture metadata: `captured_at` (UTC ISO 8601) and `captured_at_source`.
  - Image payloads include optional `user_comment` (caller-uploaded feedback/notes for that image).
  - Image payloads include AI review/cropping fields:
    - `is_cropped` (boolean)
    - `ai_suggested_tag` (nullable string)
    - `ai_suggested_rotation_degrees` (nullable integer `0/90/180/270`, the clockwise quarter turn that makes the image upright)
    - `ai_suggested_skew_degrees` (nullable number in `-45..45`, extra clockwise rotation that levels the subject after the quarter turn)
    - `ai_suggested_corners` (nullable array of 4 normalized `{x,y}` points in `0..1`, measured on the image as stored with EXIF orientation applied and before any rotation; requested for every tag except `Reference`)
    - `ai_suggestions_pending_review` (boolean)
    - `ai_suggested_at` (nullable UTC ISO 8601)
  - `GET /api/v1/jigsaws/{id}/images/{image_id}/content` remains supported for jigsaw-associated images.

- Image library endpoint notes:
  - `GET /api/v1/image-library/images` requires `image.manage_library` capability and returns recent images across the full library.
  - `GET /api/v1/image-library/images` supports optional pagination query params:
    - `page` (integer `>= 1`, default `1`)
    - `page_size` (integer `1..500`, default `25`)
  - Legacy query param `limit` is still accepted as an alias for `page_size`.
  - Response uses standard list `meta` fields (`page`, `page_size`, `total_items`, `total_pages`).
  - `POST /api/v1/image-library/uploads` requires `image.upload` capability and expects multipart form data:
    - `files` (one or more uploads; each may be an image file or a `.zip` archive containing image files)
    - `jigsaw_id` (optional positive integer association)
    - `tag` (optional string, defaults to `untagged`)
    - `comment` (optional string up to 2000 chars; applied to created image rows)
  - Images uploaded through the image-library endpoint may be unassigned (`jigsaw_id = null`).
  - Accepted upload MIME types are raster formats only: `image/jpeg`, `image/png`, `image/webp`, `image/gif`, `image/heic`, `image/heif`.
  - SVG and other active image-document formats are rejected.
  - File content must decode as one of those formats (the declared MIME type is not trusted); otherwise `422` with issue `file content is not a supported raster image`. The stored `mime_type` is the detected format.
  - `POST /api/v1/image-library/uploads` returns a summary: `created_count`, `skipped_count`, `metadata_backfilled_count`, and per-item `created` / `skipped` details.
  - Each skipped item may include a human-readable `reason` string; duplicate-content skips include association context when available (for example: `Image already exists, attached to jigsaw "Library Puzzle".`).
  - Hash duplicate handling applies to bulk imports too: duplicate image bytes are skipped and reported in `skipped`.
  - Duplicate-image skips may still backfill missing capture metadata on the existing image record when newly uploaded bytes include EXIF capture time.
  - `PATCH /api/v1/image-library/images/{image_id}/assign` requires `image.assign` capability and JSON body with `jigsaw_id`:
    - positive integer to assign
    - `null` to unassign
  - `PATCH /api/v1/image-library/images/{image_id}/assign` assigns an image to one jigsaw; reassignment to a different jigsaw returns `409`.
  - `DELETE /api/v1/image-library/images/{image_id}` is administrator-only and permanently deletes the image record.
  - `PATCH /api/v1/image-library/images/{image_id}/tag` requires `image.tag` capability and updates image tag/classification (for example `Box`, `Completed`) even when image is unassigned.
  - `PATCH /api/v1/image-library/images/{image_id}/ai-suggestions` requires `image.tag` capability and accepts JSON body:
    - `action`: `accept` or `reject`
    - `apply_tag` (optional boolean, default `true`)
  - Accept marks suggestions as reviewed (and may apply `ai_suggested_tag` when `apply_tag=true`); reject clears stored AI suggestion fields.
  - Known built-in tag variants are normalized to canonical title-case values: `Box`, `Box front`, `Box side`, `Box back`, `Reference`, `Completed`, `In progress`.
  - `PUT /api/v1/image-library/images/{image_id}/content` is admin-only and overwrites the stored image bytes in-place (used by rotate/crop workflows).
  - `PUT /api/v1/image-library/images/{image_id}/content` accepts optional multipart fields:
    - `mark_cropped` (`1|true|yes|on`) to persist `is_cropped=true`
    - `ai_suggestion_action` (`accepted|rejected`) to mark AI suggestion review outcome during overwrite
  - Overwrite operations preserve the original dedupe hash so future uploads of the original source bytes still clash as duplicates.
  - `POST /api/v1/image-library/images/{image_id}/create-jigsaw` is admin-only and creates a new jigsaw from AI-extracted image metadata.
  - `POST /api/v1/image-library/images/{image_id}/create-jigsaw` only works for unassigned images; assigned images return `409`.
  - `POST /api/v1/image-library/images/{image_id}/create-jigsaw` returns `409` when AI is disabled (`AI_ENABLED=0`) or when AI provider configuration is incomplete.
  - Successful create-from-image stores AI image suggestions (tag, optional orientation and skew, and optional 4-corner crop) for UI review.
  - Create-from-image applies AI-suggested tag when valid; fallback remains `Box`.
  - AI image suggestions are requested for all images unless `is_cropped=true`. An image suggestion is only flagged for review when it has a tag, corners, or a non-zero orientation or skew.
  - AI provider request (create-from-image and enrich-from-images):
    - Images are sent at full resolution; when the stored bytes carry an EXIF orientation other than upright, the image is rotated upright and re-encoded before sending, so the model sees what the browser shows.
    - The prompt defines the tags (`Box` for the front, `Box back`, `Box side` for a narrow edge, `In progress`, `Completed`, `Reference`) and asks for `orientation` (`0/90/180/270` or `null`), `skew` (`-45..45` or `null`) and, for every tag except `Reference`, `corners` (the four-sided subject, which may be tilted or seen at an angle) as 4 `[x, y]` pairs on a `0-1000` grid (plain pairs rather than `{x,y}` objects, which some models closed wrongly; both are accepted) over the image as sent.
    - Corners are stored divided by 1000. A set where every value is at most 1 is read as already normalized. Sets that are not 4 distinct points inside the grid are dropped rather than rescaled.
    - When the app config holds `AI_REASONING` (set only by `scripts/ai_benchmark.py --thinking`, not an environment setting), it is sent as the provider's `reasoning` field.
    - Skew values outside `-45..45` are dropped. A legacy single `rotation_degrees` answer is split into the nearest quarter turn plus the remainder as skew.
  - `POST /api/v1/image-library/bulk-create-jigsaws` is admin-only and queues (or runs inline in test mode) one create-from-image action per provided image id.
  - `POST /api/v1/image-library/bulk-create-jigsaws` requires JSON body with `image_ids` as a non-empty list of positive integers (max 500).
  - `POST /api/v1/image-library/bulk-create-jigsaws` returns `409` when create-from-image AI is disabled or not fully configured.
  - `POST /api/v1/image-library/bulk-create-jigsaws/unassigned-box` is admin-only and queues create-from-image jobs for all currently unassigned images tagged exactly as `Box`.
  - `POST /api/v1/image-library/bulk-create-jigsaws/unassigned-box` returns `409` when create-from-image AI is disabled or not fully configured.
  - `GET /api/v1/image-library/bulk-create-jigsaws/{job_id}` returns aggregate job status and counters (`queued` / `running` / `completed` / `failed`).
  - `GET /api/v1/image-library/bulk-create-jigsaws/{job_id}/items` returns per-image outcomes with list pagination.
  - `POST /api/v1/image-embeddings/backfill` is admin-only and queues an image-embedding backfill job across all stored images.
  - `POST /api/v1/image-embeddings/backfill` accepts optional JSON field `scope`:
    - `all` (default): recompute embeddings for all images
    - `missing`: compute embeddings only for images missing an embedding row for the active model key
  - `POST /api/v1/image-embeddings/backfill` returns `409` when image embeddings are disabled or when embedding runtime dependencies are unavailable (for example incompatible `transformers` install).
  - `GET /api/v1/image-embeddings/backfill/{job_id}` is admin-only and returns backfill job status/counters plus `scope`.
  - `GET /api/v1/image-embeddings/diagnostics` is admin-only and returns:
    - model configuration (`name`, `revision`, `model_key`, `local_path`, `local_files_only`)
    - health counters (`total_images`, `up_to_date_embeddings`, `stale_embeddings`, `missing_embeddings`, `all_images_up_to_date`); an embedding is up to date when its `source_content_sha256` matches the image's stored `content_sha256` (the hash of the bytes stored now, kept current on every write). Diagnostics never read image bytes.
    - `missing_images` preview list with image ids and content/thumbnail URLs
    - performance summary (`samples`, `min_ms`, `avg_ms`, `p95_ms`, `max_ms`)
    - latest backfill job summary for the active model key.
  - `GET /api/v1/image-library/images/{image_id}/match-suggestions` requires `image.assign` capability and returns top visual-match jigsaw candidates for one unassigned `Completed` image.
  - `GET /api/v1/image-library/images/{image_id}/match-suggestions` returns `409` when image embeddings are disabled or when embedding runtime dependencies are unavailable.
  - Each match candidate includes `reference_image` URLs (`content_url`, `thumbnail_url`, `preview_url`) so the admin UI can show side-by-side visual confirmation.
  - Visual-match suggestions require image embeddings to be enabled in server configuration and use cosine similarity against reference-tagged jigsaw images.
  - Embeddings are model-keyed (`model_name@revision`); when model key changes, backfill should be run before relying on suggestions.
  - AI extraction expects these metadata keys: `title`, `series_name`, `series_number`, `manufacturer`/`publisher`, `artist`, `piece_count`, `tags`, `dimensions_cm`, `description`.
  - AI usage is cost-tracked per call (`ai_usage_events`) with token usage and final USD cost.
  - Daily AI spend guardrail: when configured budget is reached, create-from-image requests return `409` and are blocked before provider calls.
  - `POST /api/v1/jigsaws/{id}/enrich-from-images` requires `jigsaw.enrich` capability and uses assigned box-tagged images only (`Box`, `Box front`, `Box side`, `Box back`, and similar `box*` tags) to infer missing metadata.
  - Completed-puzzle images are excluded from enrichment input.
  - Enrichment is non-destructive by default (`overwrite_existing=false`): only empty fields are populated.
  - Enrichment request body optionally accepts `overwrite_existing` (boolean).
  - `GET /api/v1/images/{image_id}/content` returns binary image content for authenticated users, including unassigned library images.
  - `GET /api/v1/images/{image_id}/content` and `GET /api/v1/jigsaws/{id}/images/{image_id}/content` accept optional query param `variant`:
    - `original` (default)
    - `thumbnail`
    - `preview`
  - Bulk uploads write `jigsaw.image_bulk_uploaded` audit events.
  - Image assignment writes `jigsaw.image_assigned` audit events.
  - Image unassignment writes `jigsaw.image_unassigned` audit events.
  - Create-from-image writes `jigsaw.created_from_image` audit events.

- Diary endpoint notes:
  - `GET /api/v1/jigsaws/{id}/diary-entries` requires `diary.read` capability; retired jigsaws return `404` for non-admin callers. Entries are ordered by `completed_at` descending.
  - `GET /api/v1/diary-feed` requires `diary.read` capability and returns a merged, newest-first feed of:
    - formal diary entries (`entry_type = diary_entry`)
    - unassigned completed images (`entry_type = orphan_completed_image`)
  - Each feed row carries `source_image` (the image the entry was logged from, or `null`) and `display_image`, the image clients show as the row's thumbnail. `display_image` is the `source_image` when there is one; otherwise it is the jigsaw's best other image, ranked by tag: `Completed`, `In progress`, `Box front`, `Box`, `Reference`, `Box side`, `Box back`, then any other tag (newest first within a tag). It is `null` only when the jigsaw has no images.
  - `GET /api/v1/diary-feed` supports optional query params:
    - `jigsaw_id` (positive integer): returns entries for one jigsaw; orphan rows are excluded in this mode
    - `limit` (integer `1..500`, default `200`)
  - Non-admin callers do not receive feed rows tied to retired jigsaws.
  - `POST /api/v1/jigsaws/{id}/diary-entries` requires authentication and `diary.create` capability. Non-admin callers cannot create entries on retired jigsaws.
    - Created entries persist attribution in `created_by_user_id`.
    - Request body fields are all optional:
    - `completed_at` (UTC ISO 8601 datetime; defaults to current UTC time)
    - `difficulty` (integer 1-5, or empty)
    - `notes` (string up to 4000 characters, no control characters)
  - Creating an entry moves the parent jigsaw's `last_completed_at` forward when the entry is newer.
  - `PATCH /api/v1/diary-entries/{id}` requires authentication and updates one or more of `completed_at`, `difficulty`, `notes`.
    - Administrators can update any entry.
    - Non-admin callers require `diary.update_own` capability and may update only entries where `created_by_user_id` matches the caller.
    - Updates persist attribution in `updated_by_user_id`.
    - At least one of those fields must be included.
    - `completed_at` must be a valid datetime when provided.
  - Updating an entry recomputes the parent jigsaw `last_completed_at` from the latest remaining diary entry timestamp.
  - Tagging an assigned image as `Completed` auto-creates one diary entry (idempotent per image) using the image `captured_at` when available; fallback is current UTC time.
  - Assigning an already-`Completed` image to a jigsaw triggers the same auto-diary behavior.
  - `DELETE /api/v1/diary-entries/{id}` is admin-only and returns the deleted entry; the parent jigsaw's `last_completed_at` is recomputed from remaining entries.
  - Diary entry create/update/delete write audit events (`jigsaw.diary_entry_created`, `jigsaw.diary_entry_updated`, `jigsaw.diary_entry_deleted`).

## HTTP Status Rules

- `200` for successful reads and updates.
- `201` for successful creates.
- `400` for malformed requests.
- `401` for unauthenticated access.
- `403` for unauthorized access.
- `404` for unknown resources.
- `409` for state conflicts.
- `413` for request payloads above the configured server limit.
- `429` for rate-limited requests (for example repeated failed login attempts).
- `422` for validation failures.
- `500` for unhandled server errors.
