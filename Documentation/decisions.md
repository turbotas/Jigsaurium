# Architecture Decision Log

## 2026-06-21 - ORM and Migrations

- Decision: Use SQLAlchemy 2.x with direct Alembic CLI.
- Why: explicit migration control and clear multi-developer workflow.

## 2026-06-21 - Database

- Decision: Use MariaDB from day one.
- Why: aligns with existing database service and production direction.

## 2026-06-21 - Connection Standard

- Decision: Use `DATABASE_URL` as the DB connection env var.
- Why: cross-tool convention and easy runtime portability.

## 2026-06-21 - Design System

- Decision: Use GOV.UK Design System as base, with light branding.
- Why: consistent, accessible patterns with strong existing guidance.

## 2026-06-21 - Runtime Targets

- Decision: Support native Windows, native Linux, Docker, and Kubernetes-ready deployments.
- Why: required by operating environment strategy.

## 2026-06-21 - Proxy and Header Strategy

- Decision: Treat all environments as reverse-proxy deployments and process RFC7239 `Forwarded` headers for logging/audit context.
- Why: runtime traffic is proxy-terminated in dev, test, and production.
- Decision: accept `X-Forwarded-*` headers as fallbacks when needed.
- Why: interoperability with existing proxy stacks and ingress defaults.

## 2026-06-22 - GOV.UK Asset Vendoring and Update Workflow

- Decision: Pin `govuk-frontend` in `package.json` and vendor runtime assets into `app/static/vendor/govuk`.
- Why: stable, reproducible frontend assets with no CDN dependency at runtime.
- Decision: Keep custom styles in `app/static/css/styles.css` and never modify vendored GOV.UK files directly.
- Why: preserves clean upgrade boundaries and aligns with design-system policy.
- Decision: Add dev startup warning when vendored GOV.UK version is behind npm latest.
- Why: makes dependency drift visible during normal development flow.

## 2026-06-22 - SPA Authentication Approach

- Decision: Use secure cookie session authentication for the SPA/API flow.
- Why: aligns with Flask runtime defaults and keeps server-side authorization context simple for Milestone 1.
- Decision: Expose `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, and `POST /api/v1/auth/logout` as the initial auth endpoints.
- Why: provides explicit login state bootstrap, identity check, and session teardown.
- Decision: Require `X-CSRF-Token` on authenticated mutating endpoints.
- Why: enforces CSRF protection for cookie-based API calls as required by operations/security rules.
- Decision: Require password verification on login and store only password hashes in the `users` table.
- Why: avoids passwordless impersonation by email and keeps credential storage aligned with basic security expectations.
- Decision: Bootstrap the first admin account through a local script (`scripts/bootstrap_admin.py`) with secure password prompt.
- Why: keeps first-credential setup out of public endpoints and avoids hardcoded bootstrap secrets.

## 2026-06-22 - Initial Lending Policy Scope

- Decision: implement administrative loan checkout first via the existing admin SPA.
- Why: delivers core circulation capability with minimal UI/API surface before borrower self-service flows.
- Decision: set default `due_at` to four weeks (28 days) from checkout time.
- Why: provides consistent due-date behavior without adding configurable policy controls yet.
- Decision: defer max active loan caps, renewal limits, and grace-period enforcement.
- Why: project direction is intentionally low-friction for initial rollout; policy controls can be layered in later.

## 2026-06-22 - Jigsaw Metadata and Image Storage

- Decision: extend jigsaw records with manufacturer, dimensions in cm, artist, description, and last-completed timestamp.
- Why: operational catalog data needs richer descriptive fields for stock management.
- Decision: store jigsaw image binaries in the application database for v1.
- Why: projected media volume is modest and database-backed storage keeps backups and portability simple in early phases.

## 2026-06-22 - Migration Safety Guardrail

- Decision: load `.env` in Alembic env and fail fast if the resolved migration target is in-memory SQLite.
- Why: prevents migrations from "succeeding" against `sqlite+pysqlite:///:memory:` while runtime databases remain out of date.
- Decision: run functional/UI tests against Alembic-migrated databases rather than ORM `create_all`.
- Why: reduces drift between test schema behavior and real application environments.

## 2026-06-22 - Relaxed Jigsaw Create Input

- Decision: allow blank values for all jigsaw create inputs in v1, with default `status=available` when omitted/blank.
- Why: supports planned image-driven creation workflows where structured metadata may be populated later.
- Decision: allow duplicate jigsaw titles.
- Why: title uniqueness is not a current domain requirement and cannot be assumed in manual/image-assisted entry.

## 2026-10-13 - Product Pivot to Inventory and Completion Diary

- Decision: shift product focus from lending-library circulation to personal inventory management and a per-jigsaw completion diary.
- Why: owner direction change; the collection catalog and completion history are the core value, lending is a secondary capability.
- Decision: model the diary as timestamped entries per jigsaw (`completed_at`, optional 1-5 `difficulty`, optional `notes`) in a dedicated table rather than fields on the jigsaw record.
- Why: supports repeat completions of the same jigsaw and preserves full history instead of a single latest value.
- Decision: keep existing loan code paths in place but deprioritize all new lending work.
- Why: lending is implemented and tested; removing it would discard working value with no user benefit, and it can be resumed later.
- Decision: streamline jigsaw creation to a quick-add form (title + piece count) with all other metadata editable afterwards.
- Why: reduces record-entry friction; the API already accepts blank values for all jigsaw fields.
- Decision: maintain `jigsaws.last_completed_at` from diary activity (bump forward on entry create, recompute on entry delete) while still allowing manual override via `PATCH /api/v1/jigsaws/{id}`.
- Why: keeps the existing summary field consistent without requiring duplicate date entry.

## 2026-10-13 - Bulk Image Library Intake

- Decision: allow `jigsaw_images.jigsaw_id` to be nullable so images can exist in a standalone library before puzzle association.
- Why: enables fast intake workflows where image ingestion happens before catalog linking.
- Decision: add admin bulk image ingestion endpoint that accepts multi-file uploads and zip archives, importing image entries and skipping non-images.
- Why: dramatically reduces manual effort for initial image library population and supports upcoming image-first creation workflows.
- Decision: keep legacy jigsaw-scoped image endpoints while adding global image library endpoints.
- Why: preserves current admin tooling and tests while incrementally introducing the new workflow.
- Decision: enforce single-jigsaw assignment for images (`jigsaw_id` remains a single nullable FK); allow assignment from unassigned state but block reassignment to a different jigsaw.
- Why: removes ambiguity for downstream image-first creation flows while preserving data integrity and a clear ownership path per image.
- Decision: add SHA-256 image hashing and duplicate suppression for both single-image and bulk/zip upload paths.
- Why: backfill workflows frequently reintroduce the same image under different filenames; byte-level dedupe avoids redundant storage and noisy libraries.
- Decision: image browser transforms (rotate/crop) overwrite image bytes in-place via admin endpoint instead of creating immutable versions.
- Why: current workflow prioritizes speed of cleanup/backfill; full version history can be added later if operational need emerges.
- Decision: preserve the original upload hash during destructive image edits so dedupe continues to clash against source files.
- Why: backfill workflows rely on detecting re-uploads of originals even after derivatives are cropped/rotated in-place.

## 2026-10-13 - AI-Assisted Create-From-Image

- Decision: implement create-from-image as an admin API action that runs AI metadata extraction and maps the JSON result into jigsaw fields.
- Why: image-first intake needs fast structured creation from box imagery where title/piece count/publisher data is often visible.
- Decision: make AI provider integration endpoint/model/key configurable via environment variables using a chat/completions-compatible request contract.
- Why: keeps provider choice flexible while avoiding hardcoded secrets and preserving deploy-time configuration control.
- Decision: persist per-call AI usage/cost telemetry (`ai_usage_events`) including prompt/completion tokens, provider/final cost, and failure details.
- Why: cost accountability and troubleshooting need durable records beyond ephemeral request logs.
- Decision: enforce configurable daily AI spend guardrail (`AI_DAILY_BUDGET_USD`) that blocks new create-from-image calls once reached.
- Why: prevents uncontrolled spend escalation while keeping behavior explicit and auditable.

## 2026-10-14 - Series Metadata and Non-Destructive AI Enrichment

- Decision: store jigsaw series data in dedicated optional fields (`series_name`, `series_number`) instead of embedding it in `title`.
- Why: preserves canonical puzzle titles, avoids fragile string parsing, and supports cleaner filtering/reporting.
- Decision: update AI extraction contract to return `title`, `series_name`, and `series_number` separately.
- Why: box text often mixes branding and title; explicit fields improve downstream normalization and editing.
- Decision: add admin enrich-from-images flow that analyzes all assigned images and fills only empty fields by default.
- Why: back/side images often contain missing metadata (dimensions, artist, publisher), and non-destructive behavior prevents accidental overwrites.

## 2026-10-14 - Capture-Time Backfill and Completed-Image Diary Automation

- Decision: extract and persist image capture time metadata (`captured_at`) from EXIF on upload/import, and treat timezone-less EXIF datetimes as UTC.
- Why: browser-based crop/rotate rewrites may strip EXIF in image bytes; storing capture time in DB preserves diary-relevant metadata.
- Decision: when duplicate image bytes are re-uploaded, skip creating a new image but backfill missing capture metadata on the existing record.
- Why: enables low-risk metadata backfill in dev/prod without content overwrite.
- Decision: automatically create one diary entry per image when an assigned image is tagged `Completed` or a `Completed` image is assigned.
- Why: removes repetitive manual completion logging and ties diary provenance to source images.

## 2026-10-14 - Stored Image Variants for Admin SPA Performance

- Decision: add persisted image derivatives (`thumbnail` and `preview`) to `jigsaw_images` and backfill existing rows via migration.
- Why: admin inventory/image tables now render many thumbnails at once, and repeatedly loading full-resolution originals caused poor perceived performance.
- Decision: serve variants through existing image-content endpoints via `variant` query parameter (`original`/`thumbnail`/`preview`) and include variant URLs in serialized image payloads.
- Why: keeps authz and endpoint surface stable while enabling the SPA to request fit-for-purpose image sizes.

## 2026-10-15 - Non-Blocking Bulk AI Create-From-Image Jobs

- Decision: add persistent bulk AI create job tracking (`bulk_ai_create_jobs` + `bulk_ai_create_job_items`) with status polling endpoints.
- Why: large image batches were causing synchronous UI stalls and long-running request bottlenecks.
- Decision: run bulk jobs asynchronously via an in-process background worker by default, with inline execution in test mode.
- Why: delivers immediate non-blocking UX without adding external queue infrastructure yet, while keeping functional tests deterministic.

## 2026-10-16 - CLIP Embedding Backfill and Visual Match Suggestions

- Decision: introduce per-image embedding storage keyed by `model_name@revision` and generate vectors for all image-library rows.
- Why: visual matching between historical completed photos and jigsaw references must remain model-consistent and resilient to tag/workflow changes.
- Decision: add admin-triggered asynchronous embedding backfill jobs with status polling.
- Why: initial rollout requires historical backfill without blocking request threads, and model upgrades require controlled recomputation.
- Decision: use visual-match suggestions for unassigned `Completed` images by scoring cosine similarity against reference-tagged jigsaw images.
- Why: historical data lacks reliable filename/time proximity signals, so visual similarity is the primary reconciliation mechanism.

## 2026-10-17 - Mobile Guided Capture Workflow

- Decision: add a mobile-first guided capture interface with four photo slots (`Box front`, `Box side`, `Box back`, `Completed`) and optional title/piece-count seed fields.
- Why: smartphone capture is now the fastest intake path for new jigsaws and should avoid desktop-first multi-step upload friction.
- Decision: require at least one slot image, and branch workflow by slot mix.
- Why: supports both cataloging new boxes and diary-only completed-photo uploads in one entry point.
- Decision: when only `Completed` is provided, store as unassigned `Completed` image and do not create a jigsaw.
- Why: a standalone completed photo often lacks enough metadata to safely identify a jigsaw at capture time.
- Decision: when any box slot is present, create a jigsaw, upload/tag all captured slot images, then run one non-destructive enrich-from-images call.
- Why: this reuses proven APIs while giving users a single, responsive workflow that extracts metadata from all box photos together.

## 2026-10-17 - Upload Comments for User Feedback

- Decision: add optional per-upload `comment` support and persist it as `jigsaw_images.user_comment`.
- Why: mobile capture and image-import workflows need a simple place for user feedback/notes at upload time.
- Decision: when a completed image auto-creates a diary entry, prefer the image `user_comment` as the diary `notes` value.
- Why: user-entered completion context should flow directly into the diary without extra edit steps.

## 2026-10-19 - Dependency Update Promotion Workflow

- Decision: keep version ranges in `requirements/base.txt` and `requirements/dev.txt`, and store tested exact installs in `requirements/known-good-dev.txt` and `requirements/known-good-prod.txt`.
- Why: range files preserve upgrade intent while known-good locks preserve reproducibility and rollback clarity.
- Decision: promote Python updates through `scripts/update_python_dependencies.(bat|sh)` in full-profile mode by default (upgrade resolvable packages, run pytest for dev profile, then sync direct requirement lower bounds and refresh known-good lock).
- Why: a small-team workflow needs one-command batch promotion with a single test gate rather than per-package manual selection.

## 2026-10-19 - Shared-Household Attribution and Diary Capability Relaxation

- Decision: keep jigsaw, image, and diary data globally visible/editable within household scope (no per-user collection ownership model yet).
- Why: the current deployment is family/household based and intentionally shares one collection namespace.
- Decision: add attribution fields to diary/image records (`jigsaw_diary_entries.created_by_user_id`, `jigsaw_diary_entries.updated_by_user_id`, `jigsaw_images.uploaded_by_user_id`).
- Why: shared scope still needs accountability for user-contributed edits and uploads.
- Decision: allow non-admin authenticated users to create diary entries and update only entries they created.
- Why: diary contribution is core user functionality; limiting updates to self-authored entries keeps low-friction collaboration with basic guardrails.
- Decision: include derived `capabilities` in auth payloads for SPA feature-gating.
- Why: capability-driven UI/API evolution is less brittle than hardcoded role-name checks and supports future role changes.
- Decision: seed a `member` role while retaining `borrower` as legacy compatibility.
- Why: normal-user diary capability should be represented by a role name aligned to shared-household usage without breaking existing borrower assignments.

## 2026-10-19 - Application-Layer 404 Streak Ban

- Decision: add an application-layer request shield that temporarily blocks a client IP for 24 hours after 5 consecutive `404` responses.
- Why: production runs behind an appliance proxy with limited configurability, so scanner suppression must be enforced in Flask rather than at the proxy edge.
- Decision: key ban and login-throttle identity on resolved client IP from trusted proxy headers (`Forwarded` preferred, `X-Forwarded-For` fallback) and ignore forwarded headers from untrusted peers.
- Why: request socket addresses reflect local proxy hops in deployment; security controls must use the original caller address while resisting header spoofing.
- Decision: persist blocked-IP entries in a dedicated `blocked_ips` table and expose administrator endpoints/UI for manual add/remove and visibility.
- Why: operators need durable state and manual remediation controls that survive app restarts and support appliance-proxy environments.

## 2026-10-21 - STFD-Backed JIT Authentication and UNI Mapping

- Decision: integrate authentication with STFD JWT assertions using JIT user provisioning/synchronization on each successful login.
- Why: STFD is the cross-environment identity provider; JIT avoids manual pre-provisioning and keeps local identity data current.
- Decision: treat `users.auth_subject` as the canonical external identity key (STFD user UNI) and add role-level UNI mapping via `roles.uni`.
- Why: token `sub` and role UNI claims must map deterministically into local authorization state.
- Decision: emit explicit audit events for `user.provisioned_from_stfd`, `user.synced_from_stfd`, and `auth.login`.
- Why: operators need a clear trail for first-seen identities, subsequent UNI-linked profile updates, and access events.

## 2026-10-21 - SemVer Releases, Environment Pointers, and Runtime Build Metadata

- Decision: use immutable SemVer release tags (`vMAJOR.MINOR.PATCH`) for container releases.
- Why: immutable tags provide reproducible deployments, clear rollback points, and auditable release history.
- Decision: use mutable pointer tags (`dev`, `test`, `prod`) that are promoted to reference a release image without rebuilding.
- Why: promotion by pointer simplifies staged rollout while preserving release immutability.
- Decision: surface runtime build metadata (`APP_ENV`, `APP_VERSION`, `APP_BUILD_SHA`, `APP_BUILD_TIME`) in the UI footer and API health response.
- Why: operators need immediate visibility of deployed environment and version/build identity for diagnostics and change verification.

## 2026-10-24 - Public Catalog Browse for Unauthenticated Users

- Decision: allow unauthenticated users to call `GET /api/v1/jigsaws` and `GET /api/v1/jigsaws/thumbnail-images`.
- Why: visitors need read-only browse access to the collection before signing in.
- Decision: keep all non-browse features authenticated and capability-guarded, and continue filtering retired jigsaws for non-admin/unauthenticated callers.
- Why: this preserves least-privilege defaults while exposing a safe guest catalog surface.

## 2026-10-25 - Deterministic Embedding Runtime with Startup Warm Load

- Decision: pin embedding model revision to a specific commit and support vendored local-path loading (`IMAGE_EMBEDDING_MODEL_LOCAL_PATH`) with local-only mode enabled by default.
- Why: deterministic performance and behavior require eliminating runtime drift and preventing implicit Hub fetches.
- Decision: warm-load the embedding model at app startup when embeddings are enabled, with configurable fail-fast behavior on startup errors.
- Why: first embedding request previously absorbed model load latency and could time out; startup warm-load moves that cost out of user request paths.
- Decision: add admin diagnostics API/UI for embeddings health and performance (`GET /api/v1/image-embeddings/diagnostics`).
- Why: operators need visibility into stale/missing embeddings and observed per-image compute timings to manage backfills and runtime readiness.

## 2026-11-03 - Admin Session Registry and Termination Controls

- Decision: add a server-side `user_sessions` registry and require authenticated app requests to map to an active session row.
- Why: administrators need visibility/control over active app sessions, and API-level enforcement must support forced sign-out.
- Decision: add admin-only endpoints and UI for active-session listing and per-session termination (`GET /api/v1/security/sessions`, `DELETE /api/v1/security/sessions/{id}`).
- Why: operations need direct remediation for suspicious or stale sessions without waiting for user action.
- Decision: enforce inactivity expiry at 120 minutes by default (configurable via `SESSION_IDLE_TIMEOUT_MINUTES`) and record session origin using resolved client IP from trusted forwarded headers.
- Why: this aligns with low-sensitivity app posture while preserving accurate client attribution behind reverse proxies.

## 2026-11-03 - Capability Catalogue Documentation Before Runtime Role-Capability Editing

- Decision: defer runtime role-capability management UI/API (issue #8 scope) and first publish a canonical role capability catalogue in documentation.
- Why: current capability mapping is static and operationally stable; documenting defaults addresses immediate support/troubleshooting needs with lower delivery risk.
- Decision: explicitly include public unauthenticated browse scope in authorization documentation (`GET /api/v1/jigsaws`, `GET /api/v1/jigsaws/thumbnail-images`, and constrained non-retired preview/thumbnail image access).
- Why: the security posture now intentionally includes guest read-only data access and must be clearly documented alongside role capabilities.

## 2026-11-03 - In-App MySQL-Compatible Database Backups

- Decision: add administrator-only in-app backup management endpoints and UI for creating, listing, and downloading database backups.
- Why: operators need a built-in backup path that does not depend on external tools for routine exports.
- Decision: emit backups as MySQL-compatible SQL (`mysql_sql`) even when runtime DB engine differs (for example SQLite dev environments).
- Why: restore/import portability into MySQL tooling (including phpMyAdmin) is required across environments.
- Decision: export binary/blob fields using `UNHEX(...)` SQL literals with chunked variable assembly for large blobs.
- Why: image-heavy rows can exceed practical packet sizes if emitted as single oversized statements; chunked assembly reduces packet-size risk during import.
- Decision: store backup files compressed by default (`gzip`), with optional `bzip2` or uncompressed output via configuration.
- Why: full SQL dumps with image blobs are large; compression reduces storage and download overhead without changing restore compatibility (decompress then import).
- Decision: allow administrators to delete completed/failed backups (file + history row) while blocking deletion of running jobs.
- Why: operators need lifecycle control and disk-space management while preserving integrity of in-flight backup operations.

## 2026-11-03 - Guided Capture Source Choice and HEIF Metadata Support

- Decision: expose both source actions for every guided-capture slot (`Choose file from gallery` and `Capture with camera`) instead of camera-only capture controls.
- Why: camera-intent capture in mobile browsers can skip camera-roll persistence and has inconsistent metadata behavior; explicit source choice is clearer and more flexible across mobile and desktop devices.
- Decision: for `Capture with camera`, first attempt in-browser camera capture (`getUserMedia`) and fall back to file-input capture intent when browser/device support is unavailable.
- Why: desktop browsers often ignore input `capture` hints; direct browser camera access provides clearer and more consistent camera behavior.
- Decision: add a fifth optional guided-capture slot tagged `Reference`.
- Why: users need to upload supporting reference images alongside box/completed photos in the same guided flow.
- Decision: add HEIF/HEIC decoder registration (`pillow-heif`) so EXIF/capture-time extraction can work when supported by source files.
- Why: guided capture and gallery uploads increasingly include HEIF/HEIC assets from modern phones, and metadata extraction quality depends on codec support.

## 2026-11-06 - Open Source License Selection (AGPL-3.0)

- Decision: license Jigsaurium under **GNU Affero General Public License v3.0 (AGPL-3.0)**.
- Why: project direction favors strong copyleft and preserving user freedoms for both redistributed and network-hosted modified versions.
- Why: AGPL aligns with a web-application/API deployment model where SaaS use is a primary distribution path.

## 2026-11-06 - Simple Mode Default Profile (no STFD, AI/embeddings disabled)

- Decision: define a documented Simple Mode profile for quick-start and evaluation with `STFD_ENABLED=0`, `AI_ENABLED=0`, and `IMAGE_EMBEDDINGS_ENABLED=0` by default.
- Why: reduces startup friction and removes external identity/AI dependency requirements for first-run usage.
- Decision: require UI suppression of controls tied to disabled AI/embedding capabilities.
- Why: avoids dead-end controls and improves first-run usability.

## 2026-11-06 - Quick-Start Datastore Strategy (SQLite local + MariaDB primary)

- Decision: adopt SQLite as the recommended datastore for local Simple Mode quick-start.
- Decision: keep MariaDB as the primary test/production datastore baseline.
- Why: SQLite reduces first-run operational overhead without requiring a second persistence model.
- Why: this preserves SQLAlchemy + Alembic migration patterns and avoids NoSQL model divergence.
- Impact: CI and maintainer validation must continue to guard against engine-specific SQL behavior differences.

## 2026-11-06 - Canonical Host Enforcement Policy

- Decision: enforce canonical host at the app layer with `CANONICAL_HOST_ENFORCEMENT=strict`, returning `421 Misdirected Request` for host mismatches.
- Why: runtime traffic is proxy-terminated but proxy controls may be outside direct ownership; app-layer enforcement closes direct-IP/backdoor host gaps.
- Decision: provide `CANONICAL_HOST_ENFORCEMENT=off` as an explicit opt-out for local/dev contributor workflows.
- Why: open-source/local setups may not always have canonical DNS/host routing available.

## 2026-11-08 - In-Frame Jigsaw Detail Overlay

- Decision: add a reusable in-frame "Jigsaw details" overlay panel in the SPA (instead of full-page navigation or browser popup).
- Why: image-library and image-browser workflows need quick context switching to inspect one jigsaw and return immediately without losing filters, scroll state, or current image position.
- Decision: make jigsaw references (for example in image-browser status and jigsaw inventory title cells) open that overlay.
- Why: users can move directly from image cleanup/assignment context to full per-jigsaw detail (metadata, assigned images, diary entries) with fewer clicks and less disorientation.

## 2026-11-12 - Edge and Authentication Hardening After Public Release

- Decision: trust exactly one forwarding header family, chosen by `TRUSTED_PROXY_HEADER` (`x-forwarded` by default, `forwarded` opt-in), and read right-most values only. This replaces "prefer RFC7239 `Forwarded`, fall back to `X-Forwarded-*`".
- Why: most Nginx setups set only `X-Forwarded-*` and pass a client's own `Forwarded` header through, so preferring `Forwarded` let any client choose its IP, host and scheme (bypassing login throttling and IP bans, or getting another IP banned).
- Decision: run the container with gunicorn (one threaded worker, see `gunicorn.conf.py`) instead of `flask run`.
- Why: the Werkzeug development server is not built for hostile traffic; one process keeps the in-process background jobs, embedding model and 404-streak tracker working unchanged.
- Decision: add an email-wide login failure limit across all client IPs (30 per 15 minutes) and run a dummy password-hash check for unknown accounts.
- Why: the per-(IP, email) limit alone did not bound attempts spread across many IPs, and response timing revealed which emails had accounts.
- Decision: verify upload bytes decode as a supported raster image, store the detected MIME type, and never serve original bytes to guests when derivatives are missing.
- Why: the declared multipart/zip type is client-controlled, so members could otherwise host arbitrary files publicly on the app's domain.
- Fix: import `DecompressionBombError` from `PIL.Image`. Under Pillow 13 the old `from PIL import DecompressionBombError` failed, which silently disabled Pillow in the API routes, so derivatives were never generated and guests were served original uploads (including EXIF location data). A regression test now asserts Pillow is loaded and guest previews carry no GPS EXIF.
- Decision: require `SECRET_KEY` of at least 32 characters outside dev.
- Why: the signed session cookie must resist offline guessing; 16 characters was too low a floor.
- Decision: refuse requests whose socket peer is not in `TRUSTED_PROXY_CIDRS` (`REQUIRE_TRUSTED_PROXY`, on by default; only `GET /api/v1/health` exempt, loopback included in the check because every environment is proxied; inactive while no proxy CIDRs are set).
- Why: the published container port is reachable from the LAN, bypassing the reverse proxy. Binding the port to one address does not limit who can connect, and the deployments do not control a host firewall. All environments, including dev, run behind the proxy.
- Decision: regenerate existing image derivatives with a one-off script (`scripts/regenerate_image_derivatives.py`) rather than a migration.
- Why: decoding every stored image can take minutes and should be run, checked and re-run deliberately per environment, not block container start-up.
- Decision: present the proxy check to service managers as a plain-language "Visitor address handling" card with a copyable technical report, run automatically with the other health checks. Client-supplied `X-Forwarded-Host`/`-Proto` do not affect its verdict. The card shows Problem if any of six edge checks fails (proxy-only access, arrival via proxy, trusted visitor address, proxy range excludes visitors, secure cookies, HSTS), so a later change to app settings or to the proxy is visible on the dashboard.
- Why: the Service Health tab is read by service managers; the technical detail is for whoever they pass it to. A faked host or scheme only changes the sender's own response.
- Decision: secure cookies and HSTS are on in every environment, dev included, instead of depending on `APP_ENV`. `ALLOW_INSECURE_HTTP=1` turns both off for running the code locally on plain `http://`; startup refuses it in test/prod.
- Why: dev is reached through the public proxy over HTTPS like test and prod, so leaving its cookies insecure had no benefit. Switching dev to `APP_ENV=test` would also have changed its banner, backup labels, reloader and caching.

## 2026-11-13 - Supply-Chain Hardening of Builds

- Decision: pin every third-party GitHub Action to a full commit SHA, with the release in a trailing comment; Dependabot's weekly `github-actions` PR keeps the pins current.
- Why: a tag such as `@v7` can be moved by whoever controls the action's repository, and the build jobs hold the repository token and can publish container images. Dependency updates still auto-merge and deploy to test by design; prod promotion stays a manual cross-check.
- Decision: `container-release.yml` reads the manual `release_version` input through an environment variable and refuses anything that is not `vX.Y.Z` (optional `-suffix`).
- Why: interpolating `${{ inputs.* }}` straight into a `run:` script lets a crafted value run shell commands in the job.
- Decision: `.dockerignore` is an allowlist (app code, migrations, requirements, runtime config files, the entrypoint and Python maintenance scripts, licences, and the optional local model cache). CI fails if the image holds excluded files or cannot serve the home page.
- Why: `COPY . .` otherwise shipped docs, tests, local agent/session state (`ijfw/`) and any untracked files into images built from a working copy.

## 2026-11-13 - Low-Severity App Fixes From the Security Review

- Decision: the public thumbnail list omits uploader ID, filename, comment and capture time for callers who are not signed in.
- Why: guests only need image links to draw thumbnails; filenames and comments can carry personal details.
- Decision: a password change (own or administrator reset) terminates the user's other active sessions.
- Why: changing a password is how a user locks out someone who has their old one.
- Decision: build `Content-Disposition` with a sanitised ASCII `filename` plus RFC 5987 `filename*`.
- Why: a stored filename containing quotes or line breaks could otherwise alter the response header.
- Decision: when `APP_VERSION` / `APP_BUILD_SHA` are not supplied, read them from git (`git describe --tags --match "v*" --dirty`, `git rev-parse HEAD`).
- Why: dev runs from a checkout with `run.bat` and showed the placeholder `0.0.0-dev`. Container images still get both as build arguments and have no `.git`, so they are unaffected.
- STFD token replay, lifetime and login CSRF are tracked separately in GitHub issue #72, because the fixes need changes in STFD too (done: see "STFD Sign-In Hardening" below).

## 2026-11-14 - AI Image Suggestion Contract (Issue #1)

- Decision: the AI is sent each image at full resolution with EXIF orientation applied, and reports rotation as a quarter-turn `orientation` plus a separate `skew` (`-45..45`). It tags each photo as `Box` (front), `Box back`, `Box side`, `In progress`, `Completed` or `Reference`, matching the app's built-in tags, and returns the corners of the main four-sided subject for every tag except `Reference`, on a fixed `0-1000` grid over the image as sent, before any rotation.
- Rationale: phone photos taken looking down are often saved sideways, and raw bytes with EXIF orientation do not match what the browser shows. Providers also resize images internally, so pixel answers referred to a size the app never knew; the old fallback (dividing by the largest corner value) always stretched the crop to the right and bottom edges. A fixed grid that does not depend on resolution, plus a separate skew, removes those ambiguities while keeping full resolution for text and piece-count extraction.
- Consequences: `ai_suggested_rotation_degrees_raw` is replaced by `ai_suggested_skew_degrees` (the migration converts existing values). The image browser does not yet apply skew (its editor rotates in 90-degree steps only), and a visual review screen for AI suggestions is planned as follow-up work.

## 2026-11-14 - Choose AI Models With a Scored Benchmark (Issue #1)

- Decision: pick the AI model (and image size) for image suggestions with `scripts/ai_benchmark.py`, which sends labelled test photos through the app's own AI request to each candidate model and scores every answer the AI is asked for: tag, orientation, corners (overlap with the right shape) and every jigsaw detail (title, series, manufacturer, artist, pieces, size, tags, description), plus whether a photo was entirely right, cost and time.
- Rationale: judging models by eye on a few photos proved misleading (for example, handwritten labels in demo photos changed what "upright" meant). Scores from photos labelled separately, in a JSON file beside each one, give a repeatable comparison as models and prompts change.
- Consequences: test photos are private and stay out of git (`instance/ai-benchmark/`). Right answers are marked with `scripts/ai_benchmark_labeller.html`, a standalone page needing no server. Each run records its total cost as one `ai_benchmark` row in AI Spend, so benchmark spend is tracked with the rest and counts toward the daily budget. The planned split into a description call and a shape call will add a job option to the benchmark.

## 2026-11-15 - STFD Sign-In Hardening (Issue #72)

- Decision: an STFD sign-in must start at `GET /api/v1/auth/stfd/start`, which keeps a one-use random `state` in the session for 10 minutes and sends it to STFD; the login accepts only a token whose `nonce` matches that state.
- Why: without it, an attacker could send a victim a link carrying the attacker's own valid token and sign the victim into the attacker's account (login CSRF).
- Decision: require `jti` and record each used id in a new `stfd_used_tokens` table (unique `jti`, pruned after expiry). The row is written last, after every other check, and a unique-key clash refuses the sign-in.
- Why: a token could previously sign in repeatedly until it expired. A database table works across all gunicorn workers and needs no extra service.
- Decision: cap token age at 120 seconds from `iat` and the `exp - iat` window at 300 seconds, whatever STFD sets; check `iss` against `STFD_ISSUER` when configured.
- Decision: ask STFD for `response_mode=fragment`, so the token arrives in the URL fragment, which browsers never send to the server or proxy; the SPA clears it from the address bar before posting it.
- Why these values: they match the STFD Python kit (`shut-the-front-door` `stfd-kit/python-jwt`, commit `9764a80`). Jigsaurium keeps its own implementation, not the kit package, because sign-in here provisions users, maps roles and writes audit events through its own database. Each STFD application already has its own key, so the shared-key concern in #72 needs no change here.

## 2026-11-15 - STFD 2FA Hop-Up (Step-Up)

- Decision: follow the STFD Python kit's 2FA hop-up model (`shut-the-front-door` `stfd-kit/python-jwt`, commit `50753b5`). Require the `step_up_roles` claim. Count 2FA-gated roles only while the hop-up (`mfa_exp`) is live, and let each request push it forward by `mfa_idle`. When it lapses, drop the gated roles, or end the session if the application requires 2FA. Admin-only endpoints answer `403` `step_up_required`, and the SPA then sends the user through `GET /api/v1/auth/stfd/start?step_up=1&want_role=…`.
- Why: STFD now holds back gated roles (for example administrator) until the user passes a fresh TOTP check. Jigsaurium copied `roles` into its local role table, so an admin signing in without a hop-up would have lost the administrator role.
- Decision: the local role table records every role the user holds in STFD (`roles` plus `step_up_roles`); the session decides which roles count on each request.
- Why: role changes stay a matter of STFD membership, not of whether the user did a hop-up today, and admin user lists and audit events keep showing who holds which role.
- Decision: a hop-up that comes back without 2FA or without the wanted role fails instead of redirecting again, as in the kit, so it cannot loop. A gated role that arrives without `mfa_exp` is not counted.
- Consequences: STFD sessions created before this change hold no hop-up state, so those users are asked to sign in again once. Jigsaurium still keeps its own implementation rather than the kit package, for the reasons in "STFD Sign-In Hardening" above. The kit's `require_2fa()` for individual sensitive actions is not used yet: gating is per role, set in STFD.

## 2026-11-17 - Lexend Typeface via GOV.UK Frontend Sass (Issue #85)

- Decision: replace GDS Transport with Lexend (SIL Open Font License 1.1), self-hosted from `app/static/fonts/lexend` with its licence text.
- Why: GDS Transport is for GOV.UK services only, and Jigsaurium wants to look distinct from government sites. The prebuilt GOV.UK CSS also loaded it from `/assets/fonts/`, which this app never served, so users actually saw Arial. Lexend was picked from a side-by-side trial of Atkinson Hyperlegible Next, Inter, Source Sans 3 and Lexend.
- Decision: compile `govuk-frontend.min.css` from GOV.UK Frontend's Sass with its documented settings (`$govuk-font-family`, `$govuk-include-default-font-face: false`, `$govuk-assets-path`) instead of copying the prebuilt CSS or overriding font rules in `styles.css`.
- Why: these settings are GOV.UK Frontend's supported way to change the font, so every update (including the weekly automated refresh, which runs the same script) keeps it without touching vendor source. Overriding the 58 font rules in CSS would break whenever GOV.UK adds a component; reusing the name "GDS Transport" for another font would mislead.
- Consequences: `sass` and `@fontsource/lexend` are pinned dev dependencies. `sass` is held at 1.99.0, the last release that runs on Node 20.16 (later ones need Node 20.19+). The compiled CSS matches GOV.UK's prebuilt file apart from minifier formatting and the font settings. GOV.UK's crest image path now resolves under `/static/vendor/govuk/assets/`. Attributions in the app are tracked in issue #89.

## 2026-11-17 - Pin Node.js 26 LTS

- Decision: pin Node.js to the current LTS major (26) in `.nvmrc`, require it with `engines` in `package.json`, and install it in the weekly refresh workflow with `actions/setup-node` reading `.nvmrc`.
- Why: Node was not pinned anywhere. Developers used whatever their installer left behind (Node 20.16, past end of life), and CI used whatever the runner image shipped, so the GOV.UK CSS build could change without warning. That is what held `sass` at 1.99.0 in the Lexend change above.
- Decision: move `sass` to 1.107.1 (the release GOV.UK Frontend itself builds with).
- Consequences: the compiled CSS is unchanged except for GOV.UK's old Internet Explorer hack in the Details component, `@media screen `, which this `sass` writes as `@media screen` followed by U+FFFD instead of the ` ` escape. Modern browsers ignore that block either way. `sass` marks the file with a UTF-8 byte-order mark, so browsers read it correctly. npm 11 holds back the install script of `sass`'s optional file watcher (`@parcel/watcher`), which a one-off compile does not use; leave it unapproved.

## 2026-11-17 - Camera Allowed on the Guided Capture Page Only (Issue #10)

- Decision: send `Permissions-Policy: geolocation=(), camera=(self), microphone=()` on `GET /mobile-capture` only; every other response keeps `camera=()`.
- Why: `camera=()` makes browsers refuse `getUserMedia` without a prompt, so on desktop "Capture with camera" could never open a webcam; the code then silently opened the file picker. The header was added on 2026-10-19, before the in-page camera, which is why changes to the JavaScript alone never fixed it. Phones were unaffected because their camera button uses the `capture` file input, which hands off to the phone's camera app and is not governed by this policy.
- Decision: use the in-page webcam preview only where the main pointer is fine (a computer); touch-first devices keep the `capture` file input and their own camera app. When the camera cannot be used, say why (blocked, none found, busy, unsupported, or not HTTPS) instead of falling back silently; open the file picker automatically only when no camera request was made, since a slow permission prompt can use up the click.
- Consequences: other pages (the Images form's and the diary's "Take photo") still cannot use a webcam on desktop; extending that means allowing the camera on the home page too. A reverse proxy that adds its own `Permissions-Policy` would undo this.

## 2026-11-17 - Image Browser Tracks the Open Image by ID (Issue #7)

- Decision: the image browser remembers the open image by its id (`currentImageId`); its position in the filtered, sorted list is looked up from the id whenever needed, and every move by position goes through one helper that updates the id.
- Why: it used to remember only the position. Saves, tagging and assignment refresh the list in the background, and a refresh that adds or reorders images (Save create adds a Reference image; a tag change moves an image within its jigsaw) left the position pointing at a different image. "Save create" then reloaded the canvas onto that other image, losing edits, and the next save, tag, assign or delete went to the image at that position, not the one on screen. This is the likely cause of reports of images vanishing (overwritten with another image's pixels), getting the wrong crop, or attached to the wrong jigsaw.
- Decision: background refreshes reload the editor only when nothing would be lost (no unsaved edits or crop in progress on the image on screen); finished actions no longer jump back to the image they started on. Each image load is numbered and a load that finishes after a newer one is dropped. Saves are refused unless the pixels in the editor belong to the image being saved, and an accepted AI suggestion's rotation and crop guide are applied only to the image they were suggested for.
- Consequences: covered by browser tests that slow the save and image endpoints (`tests/test_ui_image_browser_saves.py`). If the open image is deleted or filtered out, the image now in its place opens.


## 2026-11-19 - SBOM of the Prod Image on Each Prod Promotion (Issue #107)

- Decision: after every promotion to `prod`, scan the promoted digest with Syft and attach a CycloneDX SBOM and a Markdown report to that version's GitHub Release. Add what no package manager installed (GOV.UK Frontend, Lexend, the CLIP model, Jigsaurium itself) from `scripts/sbom_extra_components.json`.
- Why: the build already attaches a BuildKit SBOM to each image, but it sits inside the private GHCR package where security and legal reviewers cannot easily see it, and it misses the vendored files and the model. Prod is what reviewers care about, so the record is made when an image reaches prod, not for every build.
- Decision: the SBOM job runs after the pointer moves and cannot fail the promotion. It is metadata, not a gate.
- Decision: CycloneDX only (no SPDX) plus a readable report; no signing, since the images are not signed. Unknown licences are reported, not failed on.
- Consequences: a release that never reached prod has no SBOM attached. `build-image.yml` grants its promote jobs `contents: write` because the called workflow's SBOM job uploads release files. The extra components list is kept by hand and checked by tests against `package.json`, the `Dockerfile` and `THIRD_PARTY_NOTICES.md`.

## 2026-11-19 - Keep Only Recently Deployed Images in GHCR (Issue #109)

- Decision: a weekly workflow deletes container images except those of the last 5 successful `prod` and last 5 successful `test` deployments, the current pointer targets, and anything pushed in the last 3 hours.
- Why: every build was kept (120 package versions for 34 images, several GB each), though only 10 of 37 builds were approved for prod. Keeping what was recently live in either environment leaves a rollback window without keeping images nobody ran.
- Decision: use GitHub's own deployment records (made by the promote job's environments) rather than a new record. A deployment counts if any of its statuses is success, because GitHub marks older ones inactive once a newer one succeeds.
- Consequences: a manual promotion is recorded against the workflow's commit, not the image's; its image is kept while a pointer points at it. Releases and tags stay, so some releases describe images that no longer exist. The workflow refuses to delete when the records or pointers look wrong, and deleted versions can be restored for 30 days.

## 2026-11-23 - Streamed Database Backups with a Heartbeat

- Decision: in-app backups stream rows through a server-side cursor, write SQL line by line through the compressor into a `.tmp` file, and hash while writing. Downloads are sent from disk with `send_file`.
- Why: the old job loaded every table with `.all()`, joined the whole dump into one string, encoded it and compressed it, holding several copies of a database whose compressed backup is already ~400 MB in dev. A dev backup stayed `running` for days, most likely because the process was restarted or killed mid-backup.
- Decision: backups still run on a thread in the web process, but record `heartbeat_at` at least every 10 seconds. Any `queued`/`running` backup without a heartbeat for `DB_BACKUP_STALE_AFTER_SECONDS` is marked `failed` ("Interrupted") when backups are listed, created or deleted. A heartbeat beats a fixed timeout because large backups can run for a long time.
- Consequences: a restart still loses the in-flight backup, but the row recovers on its own and can be deleted. The failure path rolls the session back before recording the failure, so a database error no longer leaves the row stuck.

## 2026-12-01 - SPA Load Performance: Parallel Lists, No Blob Reads on Page Load

- Problem: on every environment, opening Collection > Diary after a hard refresh showed an empty diary for about ten seconds. The server was not busy. Two causes combined:
  - `GET /api/v1/image-embeddings/diagnostics` read every image's full bytes from the database and SHA-256 hashed them to tell stale embeddings from current ones. On the dev database (407 images, 309 MB) that took 17 s, almost all of it MariaDB reading blobs, and it ran on every admin page load (and flushed the buffer pool).
  - The SPA loaded in two waves: the diary and image lists only started after all eleven first-wave requests, including those diagnostics, had answered.
- Decision: store `jigsaw_images.content_sha256`, the hash of the bytes stored now, kept current by a model listener on every write of `image_data`. `image_sha256` stays the upload-time de-duplication hash, which is deliberately kept when content is overwritten, so it cannot be used for this. Diagnostics count up-to-date, stale and missing embeddings in one SQL query and fetch only the preview of missing images. The migration backfills the column with `SHA2()` inside MariaDB (about 16 s once on dev; no bytes leave the database) and row by row on SQLite.
- Decision: one SPA loader (`loadSignedInWorkspaceData`) serves start-up and sign-in. It starts every request at once and each list renders on its own answer; only the selected jigsaw's images wait for the jigsaw list. The diary drops responses older than its newest request, and the image browser waits for an image-library load still in flight instead of reporting an empty library.
- Decision: UI test servers are threaded, like real deployments. A single-threaded server can be stalled by a browser's idle pre-opened connection, which explains intermittent 30 s timeouts in CI ("Diary entry deleted.", "Image 1 of").
- Consequences: a rule in `architecture.md`: endpoints that run on every page load must not read image bytes. Image rows written outside the ORM (raw SQL) must set `content_sha256` themselves, or they show as stale until re-embedded. On SQLite (Simple Mode, tests) list queries still pay for walking blob overflow pages, because image bytes sit in the same row; see Pending Decisions.

### Pending Decisions

- Move image bytes (original, preview, thumbnail) out of `jigsaw_images` into a separate table or object storage, so SQLite list queries stop paying for blob overflow pages and backups/queries on image metadata stay small. Not needed for MariaDB, where large blobs are stored off-page.
