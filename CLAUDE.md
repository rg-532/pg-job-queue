# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

pg-job-queue is a durable job queue backed by PostgreSQL: clients submit jobs over HTTP, and separate worker processes pick them up and run them reliably in the background. It is a portfolio/learning project aimed at backend-infrastructure roles, and the first in a series (later ones are in Go).

`docs/GUIDANCE.md` explains the concepts in plain language; `docs/REQUIREMENTS.md` is the spec and milestone scope. Read both before starting work.

### Intended architecture

- **API** (Python, FastAPI): accepts `POST /jobs`, stores the job in Postgres as `queued`, returns a job id.
- **Postgres**: the queue itself is a table. Jobs carry status, inputs and attempt count.
- **Workers** (several containers): loop taking the oldest queued job, running it, recording the result. Failed jobs retry with growing delays, then move to a dead-letter table.
- Everything starts with `docker compose up`. Integration tests run against a real Postgres (Testcontainers). Later: GitHub Actions CI, Prometheus metrics + Grafana, k6 load tests.

### Status

Pre-code: no source, dependency manifest or tests exist yet. When they do, add the real build/lint/test commands here (including how to run a single test).

## How we work

### This is a learning project

The user is learning backend-infrastructure skills by building this. The goal is for them to *discover and understand* the classic job-queue problems (concurrent workers grabbing the same job, workers crashing mid-job, duplicate submissions, retry storms, poison jobs, etc.), not to receive pre-solved answers.

- Do not proactively introduce solutions to textbook queue problems (row locking strategies, leases/visibility timeouts, idempotency keys, backoff, DLQ design) ahead of the milestone that covers them, and don't silently bake them into code written for earlier milestones.
- When the user hits one of these problems, help them see *why* it happens (a failing test, a reproduction, a guiding question) before discussing fixes. Prefer explaining trade-offs over handing down the answer.
- The user may explicitly ask you to just implement something (as in a normal job). When they do, do it, and briefly explain the key decisions.
- Boilerplate (project setup, Docker Compose wiring, config, tooling) is not the learning target. It's fine to help directly with it.

### Deadlines matter

Time management is an explicit improvement goal for the user. `docs/PROGRESS.md` (gitignored, local only) holds each milestone's span in workdays, its start/end dates and a workday log. The user works flexibly (~5–6 days a week, no fixed days off), so lateness is measured in workdays used vs. span, not calendar dates.

- Keep work scoped to the current milestone; flag scope creep and gold-plating.
- When a task looks likely to blow its span, say so early and propose what to cut or defer.
- At the start of a session, read `docs/PROGRESS.md`, mention whether we're on track, and offer to log the day. When a day off has happened, shift the projected dates of the remaining milestones.
