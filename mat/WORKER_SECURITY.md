# MAT worker security and execution boundary

## Current implementation status

The hosted dashboard performs static archive inspection only. It does not execute uploaded JARs. The worker heartbeat route is a protocol placeholder, not a connected worker.

## Required architecture before runtime execution

1. The web API stores uploads and metadata; it never starts Java or invokes a game launcher.
2. A scheduler creates a one-job disposable VM per untrusted mod. Do not share a Docker daemon socket or host filesystem with the web service.
3. The VM has no cloud credentials, no dashboard secrets, no access to other jobs, and outbound network disabled by default. Any dependency downloads must happen in a separate trusted image-build stage from an allowlisted source.
4. Apply hard limits for wall-clock time, CPU, RAM, disk, process count and log size. Destroy the VM and its writable disk after each job.
5. The runner reports structured events and artifacts through a short-lived, job-scoped credential. The API validates job ownership, schema, size and allowed artifact types.
6. Screenshots, logs and reports are stored as untrusted artifacts and served with safe content types and download headers.
7. A game result is PASS only after the corresponding test was actually executed and its assertion succeeded. Missing runtime, unsupported loader, timeout and infrastructure errors must be BLOCKED or NOT TESTED, never PASS.

## Why a persistent shared worker is not acceptable

A Minecraft mod is arbitrary Java code. It can read files available to its process, spawn subprocesses, consume resources and attempt network access. A shared long-lived worker with broad credentials or access to other jobs would create a cross-job compromise risk. A container alone is not automatically a strong security boundary.

## Implementation gates

- Gate A: isolated ephemeral execution environment provisioned and security-tested.
- Gate B: supported Minecraft + loader launch matrix and offline dependency cache.
- Gate C: disposable client, world creation, deterministic test fixture and screenshot capture.
- Gate D: watchdog, crash classification, resource telemetry and artifact collection.
- Gate E: end-to-end tests using a purpose-built test mod, with evidence attached to the report.

No gate is considered complete merely because its API or configuration file exists.
