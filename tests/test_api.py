from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_capabilities_endpoint_returns_readiness_shape():
    response = client.get("/api/capabilities")

    assert response.status_code == 200
    payload = response.json()
    assert "ocr" in payload
    assert "llm" in payload
    assert "tesseract_available" in payload["ocr"]


def test_run_payload_review_state_and_markdown_export():
    response = client.post(
        "/api/runs",
        data={"llm_mode": "none", "language_hint": "fra+eng+por"},
        files={"files": ("weak.txt", b"Amount 23.00 AOA", "text/plain")},
    )

    assert response.status_code == 200
    run_id = response.json()["run_id"]
    run_response = client.get(f"/api/runs/{run_id}")
    assert run_response.status_code == 200
    run_payload = run_response.json()
    assert run_payload["summary"]["document_total"] == 1
    assert run_payload["summary"]["risk_total"] >= 1
    assert run_payload["risk_queue"]

    target_id = run_payload["risk_queue"][0]["id"]
    patch_response = client.patch(
        f"/api/runs/{run_id}/review-state",
        json={"target_id": target_id, "state": "validated"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["review_states"][target_id] == "validated"

    report_response = client.get(f"/api/runs/{run_id}/report.md")
    assert report_response.status_code == 200
    assert "Executive Summary" in report_response.text
    assert "Risk Queue" in report_response.text


def test_run_accepts_evidence_and_source_truth_files():
    response = client.post(
        "/api/runs",
        data={"llm_mode": "none", "language_hint": "fra+eng+por"},
        files=[
            ("evidence_files", ("invoice.txt", b"Amount 23.00 AOA", "text/plain")),
            (
                "source_truth_files",
                ("contract.txt", b"Project period 01/01/2024 to 31/12/2024 Budget 100.00 AOA", "text/plain"),
            ),
        ],
    )

    assert response.status_code == 200
    run_id = response.json()["run_id"]
    run_payload = client.get(f"/api/runs/{run_id}").json()
    assert run_payload["summary"]["evidence_total"] == 1
    assert run_payload["summary"]["source_truth_total"] == 1
    assert run_payload["summary"]["comparison_enabled"] is True
    assert any(risk["type"] == "comparison" for risk in run_payload["risk_queue"])
