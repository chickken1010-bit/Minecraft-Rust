import io
import json
import zipfile

from fastapi.testclient import TestClient

from app import main


def make_jar_bytes():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
        archive.writestr("fabric.mod.json", json.dumps({
            "id": "api_fixture",
            "name": "API Fixture",
            "version": "1.0.0",
            "depends": {"minecraft": ["1.20.1"]},
        }))
    return buffer.getvalue()


def test_health_endpoint():
    with TestClient(main.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "metadata-only"


def test_upload_creates_analyzed_job_and_report(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "mat.sqlite3")
    monkeypatch.setattr(main, "UPLOADS", tmp_path / "uploads")
    main.UPLOADS.mkdir(parents=True, exist_ok=True)

    with TestClient(main.app) as client:
        response = client.post(
            "/api/upload",
            files={"file": ("fixture.jar", make_jar_bytes(), "application/java-archive")},
        )
        assert response.status_code == 200
        job_id = response.json()["job_id"]

        detail = client.get(f"/api/jobs/{job_id}")
        assert detail.status_code == 200
        assert detail.json()["status"] == "ANALYZED"
        assert detail.json()["analysis"]["mod_id"] == "api_fixture"

        report = client.get(f"/api/jobs/{job_id}/report.json")
        assert report.status_code == 200
        checks = report.json()["checks"]
        assert next(c for c in checks if c["name"] == "Minecraft startup")["status"] == "NOT TESTED"


def test_upload_rejects_non_jar_file():
    with TestClient(main.app) as client:
        response = client.post(
            "/api/upload",
            files={"file": ("not-a-mod.txt", b"hello", "text/plain")},
        )
    assert response.status_code == 400



def test_upload_enforces_streamed_size_limit(monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD", 5)
    with TestClient(main.app) as client:
        response = client.post(
            "/api/upload",
            files={"file": ("large.jar", make_jar_bytes(), "application/java-archive")},
        )
    assert response.status_code == 413


def test_worker_heartbeat_rejects_missing_or_wrong_token(monkeypatch):
    monkeypatch.setenv("WORKER_TOKEN", "expected-secret")
    with TestClient(main.app) as client:
        response = client.post(
            "/api/worker/heartbeat",
            headers={"X-Worker-Token": "wrong-secret"},
        )
    assert response.status_code == 401


def test_html_report_escapes_uploaded_filename():
    with TestClient(main.app) as client:
        response = client.post(
            "/api/upload",
            files={"file": ("<script>alert(1)</script>.jar", make_jar_bytes(), "application/java-archive")},
        )
        assert response.status_code == 200
        job_id = response.json()["job_id"]
        report = client.get(f"/api/jobs/{job_id}/report.html")
    assert report.status_code == 200
    assert "<script>alert(1)</script>" not in report.text
    assert "&lt;script&gt;" in report.text
