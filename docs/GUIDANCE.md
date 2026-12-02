## Project 1 in plain language

A job queue is a to-do list for computers: one program writes down "work to do later", and other programs pick items off the list and do them. You build the list, the programs that pick work off it, and the safety rules that stop work being lost or done twice.

### Why it exists

Some work is too slow or risky to do while a user waits: sending an email, resizing an image, executing a trade. So the web server just records the work and replies "accepted". Separate programs do the work in the background. If one of them crashes, the work is still on the list and someone else picks it up.

### The life of one job

1. A client sends `POST /jobs` with what to do. The API saves it in Postgres with status `queued` and replies with a job id.
2. A worker asks the database for the oldest queued job, locks it so no other worker takes it, and marks it `running`.
3. The worker does the work. On success it marks the job `done`.
4. On failure it marks the job for a retry after a delay that grows each time (1s, 2s, 4s…).
5. After too many failures, the job moves to the dead-letter table, where a human can inspect it.
6. If a worker dies mid-job, its lock expires and another worker picks the job up again.

### The terms, one by one

| Term | What it means | Why it matters here |
| --- | --- | --- |
| Job | One unit of work, stored as a row: what to do, its inputs, its status, attempt count | It is the thing the whole system exists to move safely |
| Worker | A separate program that loops: take a job, run it, record the result | You run several so work happens in parallel |
| Queue | The ordered list of jobs waiting to run. Here, simply a Postgres table | Postgres is enough for this; Redis or Kafka are later options |
| `SELECT … FOR UPDATE SKIP LOCKED` | A Postgres query that locks the row it takes, and makes other workers skip locked rows instead of waiting | This is how 5 workers share one table without two grabbing the same job |
| Retry with backoff | Try again after failure, waiting longer each time | Temporary failures (a network blip) fix themselves without hammering a broken service |
| Dead-letter queue (DLQ) | A separate place for jobs that failed too many times | Bad jobs stop blocking the queue and stay visible for debugging |
| At-least-once delivery | The system guarantees a job runs, but in rare crash cases it might run twice | Running exactly once is very hard; the usual answer is idempotency |
| Idempotency / idempotency key | Doing the same thing twice has the same effect as doing it once. The client sends a unique key, and a repeat with the same key is ignored | Stops duplicate jobs when a client retries a request, or a job re-runs after a crash. Same idea as not double-sending a trade |
| Visibility timeout / lease | A job is locked only for a set time; if the worker does not finish or renew it, the lock expires | How a crashed worker's job gets picked up again |
| Docker Compose | One file that starts Postgres, the API and the workers together with `docker compose up` | Anyone can run your project with one command |
| Integration test | A test that runs against a real database, not a fake one | Proves the locking and retries actually work in Postgres |
| Testcontainers | A library that starts a real Postgres in Docker for each test run | Makes integration tests easy and repeatable |
| CI (GitHub Actions) | GitHub runs your tests automatically on every push | Shows employers a green checkmark and that you test your work |
| Metrics + Prometheus | Your app exposes numbers (jobs done, failed, queue length, time per job); Prometheus collects them every few seconds | The same kind of monitoring you did at Algorio |
| Grafana | Draws dashboards from the Prometheus numbers | A screenshot of it goes in the README |
| Load test (k6) | A tool that sends many requests quickly and measures what happens | Gives you real numbers for the README and CV, e.g. jobs per second |
| Throughput / p99 latency | Throughput = jobs finished per second. p99 = the time 99% of jobs finish within; the slowest 1% are slower | The two numbers infra people always ask about |
| gRPC (later) | A faster, typed alternative to HTTP+JSON for services talking to each other | An optional upgrade once the basics work |
| Autoscaling on Kubernetes (later) | Starting more worker copies automatically when the queue grows | The optional DevOps extension |

### Milestones

Each ends with working code pushed to GitHub and a README update. Stop and get a review after each one.

- [ ] M1 (2–3 days): `POST /jobs` with FastAPI saves a job in Postgres; one worker runs it; `docker compose up` starts everything; one test passes
- [ ] M2 (2 days): retries with backoff and a dead-letter table
- [ ] M3 (2 days): several workers with `SKIP LOCKED`, leases, idempotency keys, and a test that kills a worker mid-job
- [ ] M4 (2 days): GitHub Actions CI, Prometheus metrics and one Grafana dashboard
- [ ] M5 (1 day): a load test, with throughput and p99 in the README
