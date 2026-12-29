# Minecraft Autonomous Tester (MAT)

Mobile-first Vietnamese dashboard for static Minecraft mod JAR analysis.

## Current scope
- FastAPI dashboard and health endpoint.
- JAR upload (100 MB limit), ZIP signature validation and SHA-256.
- Fabric, Forge, NeoForge and legacy Forge metadata recognition where embedded metadata exists.
- Minecraft version and dependency extraction when metadata declares them.
- SQLite job history, JSON/HTML reports and explicit PASS/FAIL/NOT TESTED statuses.
- Worker authentication/heartbeat protocol stub. Uploaded JARs are not executed by the dashboard.

## Important limits
This is a metadata-analysis MVP, not a complete autonomous Minecraft runtime. It does not launch Minecraft, load the uploaded mod, create a world, control a player, capture game screenshots or run gameplay tests. Those checks remain NOT TESTED. Render Free is not a suitable trusted execution boundary or resource allocation for arbitrary modded Minecraft GUI clients. SQLite and uploads on the free service filesystem are ephemeral. No paid resource is provisioned by this project.

## Run
Python 3.12: install requirements, run uvicorn app.main:app --reload, then pytest -q.

## Deployment
Render service root directory: mat; Docker runtime; Dockerfile ./Dockerfile; health check /health. A future worker must execute each mod in a disposable, network-restricted VM/container with hard CPU/RAM/disk/time limits and no shared secrets.

Test labels: PASS = executed and passed; FAIL = executed and failed; CRASH = game process crashed; BLOCKED = unable to proceed; NOT TESTED = not executed.