# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initialized changelog for public release process tracking.
- Each promotion to prod attaches an SBOM report and a CycloneDX SBOM of the prod image to its GitHub Release (issue #107).
- Old container images are deleted weekly, keeping the last 5 that reached prod and the last 5 that reached test (issue #109).

### Changed

- CI skips the UI tests and the image build on docs-only PRs (Markdown, `Documentation/`, `LICENSE`), saving about two-thirds of the minutes those PRs used.
- Build and Promote cancels older runs still waiting for prod approval as soon as a newer build reaches test, so stale approval requests (and their emails) no longer pile up.
- The image build adds a daily OS package top-up layer (`OS_TOPUP`, UTC date) on top of the weekly refresh, so a Debian security fix published mid-week reaches the image, and CI's Trivy scan, within a day instead of blocking CI until the next week.
- Faster page loads: the diary, jigsaw images and image library no longer wait for every admin panel to load first, and image-embedding diagnostics compare a stored content hash instead of reading and hashing every stored image on each page load (17 s on the dev database, now a few milliseconds). Adds the `jigsaw_images.content_sha256` column; its migration hashes existing images once, inside MariaDB.
- Opening the image browser straight after sign-in waits for the image library instead of reporting that there are no images, and UI tests use a threaded test server, fixing intermittent CI timeouts.
- The image build takes an optional Hugging Face token as a BuildKit secret (`--secret id=hf_token`) instead of the `HF_TOKEN` build argument, and CI no longer sets up an unused pip cache; both removed build warnings (issue #108).
- Jigsaurium now uses the Lexend typeface instead of GOV.UK's GDS Transport (issue #85).

## [v0.1.0] - 2026-11-06

### Added

- Initial public-release preparation baseline (security/license/docs/quick-start hardening).
