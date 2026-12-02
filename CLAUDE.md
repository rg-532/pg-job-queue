# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

pg-job-queue is a durable job queue backed by PostgreSQL. Jobs are submitted via HTTP POST requests, and the system ensures they are completed.

## Status

The repository is at its initial commit: only `README.md` and a standard Python `.gitignore` exist. There is no source code, dependency manifest, build tooling, or test suite yet. The project is intended to be Python (inferred from `.gitignore`).

When code is added, update this file with the actual build/lint/test commands (including how to run a single test) and the high-level architecture (HTTP intake → Postgres persistence → worker execution/retry flow).
