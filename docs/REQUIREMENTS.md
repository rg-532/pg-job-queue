# Requirements: PostgreSQL Job Queue

This states *what* the system must do and how we'll know it does. *How* to achieve it is deliberately left open: working that out is the point of the project (see `GUIDANCE.md` for the concepts).

## Goal

A service that accepts jobs over HTTP, stores them durably in Postgres, and has a pool of workers run them in the background, such that **an accepted job is never lost and never run by two workers at once**, even when workers crash.

## Functional requirements

| ID | Requirement | Milestone |
| --- | --- | --- |
| FR1 | A client can submit a job (`POST /jobs`) with a job type and an input payload, and receives a job id. | M1 |
| FR2 | Once the API has replied with success, the job survives a restart of the API, the workers and Postgres. | M1 |
| FR3 | A client can look up a job by id and see its status, attempt count and result or last error. | M1 |
| FR4 | A worker process picks up queued jobs and runs them; a job moves through `queued → running → done`. | M1 |
| FR5 | A job that fails is tried again later, waiting longer before each new attempt. The maximum number of attempts is configurable. | M2 |
| FR6 | A job that has used up its attempts stops being retried and is kept somewhere a human can inspect it, with its error history. It no longer blocks other jobs. | M2 |
| FR7 | Several workers can run at the same time, and no job is ever run by two workers at once. | M3 |
| FR8 | If a worker dies in the middle of a job, that job is eventually run again by another worker. No job is left stuck in `running` forever. | M3 |
| FR9 | If a client sends the same submission twice (e.g. it retried after a timeout), only one job is created. | M3 |

**Delivery guarantee:** at-least-once. In rare crash cases a job may run more than once. This is accepted and documented, not hidden.

## Non-functional requirements

| ID | Requirement | Milestone |
| --- | --- | --- |
| NFR1 | `docker compose up` starts Postgres, the API and the workers with no other setup. The number of workers can be changed. | M1 |
| NFR2 | Integration tests run against a real Postgres, not mocks. | M1 |
| NFR3 | Tests run automatically on every push to GitHub, and the README shows the CI status. | M4 |
| NFR4 | The system exposes metrics: jobs submitted, done, failed and dead-lettered; queue length; job duration. Prometheus collects them. | M4 |
| NFR5 | A Grafana dashboard shows those metrics; a screenshot is in the README. | M4 |
| NFR6 | A load test measures throughput (jobs/s) and p99 job latency, and the numbers are recorded in the README with the setup used. | M5 |
| NFR7 | Each milestone ends with code pushed to GitHub. The README is updated whenever it gains real value, and at the latest in M4 (CI badge, dashboard). | All |
| NFR8 | Database credentials are not hardcoded in committed files. Each environment supplies them from outside the repo (e.g. an untracked `.env` or secret files), and the repo documents how. | After M5 |

## Milestones

Each milestone ends with a review before the next one starts. Time spans and dates are tracked in `PROGRESS.md` (local only, not committed).

| Milestone | Scope | Done when |
| --- | --- | --- |
| M1 | FR1–FR4, NFR1–NFR2 | `docker compose up` works; a submitted job reaches `done`; one integration test passes |
| M2 | FR5–FR6 | A test shows a failing job retrying with growing delays and then being dead-lettered |
| M3 | FR7–FR9 | A test runs several workers on many jobs with no double-runs; a test kills a worker mid-job and the job still completes; a duplicate submission creates one job |
| M4 | NFR3–NFR5 | Green CI badge on GitHub; dashboard screenshot in the README |
| M5 | NFR6 | Throughput and p99 in the README |

## Out of scope (for now)

Authentication, job priorities, scheduled or cron jobs, a web UI, gRPC and Kubernetes autoscaling. The last two are optional later extensions.

## Open decisions (decide during M1)

- **What jobs actually do.** The queue needs some job types to run. Fake ones are fine (e.g. "sleep N seconds", "fail with probability p"), but they must make failures and slow jobs easy to trigger in tests.
- **Payload shape:** free-form JSON or validated per job type?
- **Python tooling:** Python version, dependency manager, Postgres driver, test runner.
