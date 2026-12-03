-- M1 schema. Columns for later milestones (retry scheduling, leases,
-- idempotency, dead-letter) are deliberately not here yet.

CREATE TABLE jobs (
    id          UUID PRIMARY KEY DEFAULT uuidv7(),   -- time-ordered UUID (Postgres 18+)
    type        TEXT NOT NULL,                       -- handler name, looked up in the worker's registry
    payload     JSONB NOT NULL DEFAULT '{}',         -- inputs; validated per type in the app
    status      TEXT NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued', 'running', 'done', 'failed')),
    attempts    INTEGER NOT NULL DEFAULT 0,
    result      JSONB,                               -- set on success
    last_error  TEXT,                                -- set on failure
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Workers look for the oldest queued job; index only the rows that match.
CREATE INDEX jobs_queued_idx ON jobs (created_at) WHERE status = 'queued';

-- Keep updated_at current on every UPDATE (Postgres has no ON UPDATE column option).
CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER jobs_set_updated_at
    BEFORE UPDATE ON jobs
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
