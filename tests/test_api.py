"""
Integration tests for the REST API.

Uses FastAPI's TestClient to exercise the endpoints end-to-end against a
temporary in-memory SQLite database. Sample .txt files are created in a temp
directory so the processor has real content to work with.

These tests verify:
- Starting a process returns 202 with a process_id.
- Status endpoint returns correct progress information.
- List endpoint returns all processes.
- Stop request is accepted.
- Results are retrievable after processing completes.
"""

import asyncio
import os
import tempfile
import time
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine

from app.main import app
from app.core import db as db_module


# -------------------------------------------------------------------
# Fixtures
# -------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _setup_test_db(tmp_path) -> Generator[None, None, None]:
    """Replace the app-wide engine with a temporary SQLite database.

    This ensures tests don't pollute the real database and each test run
    starts with a clean slate.
    """
    test_db_path = tmp_path / "test.db"
    test_engine = create_engine(
        f"sqlite:///{test_db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(test_engine)

    # Monkey-patch the engine used by the rest of the application.
    original_engine = db_module.engine
    db_module.engine = test_engine

    # Also patch the engine imported in processor_service.
    from app.services import processor_service
    processor_service.engine = test_engine

    # Also patch the engine imported in lifespan.
    from app.core import lifespan as lifespan_module
    lifespan_module.engine = test_engine

    yield

    db_module.engine = original_engine
    processor_service.engine = original_engine
    lifespan_module.engine = original_engine


@pytest.fixture()
def input_dir() -> Generator[str, None, None]:
    """Create a temporary directory with a few sample .txt files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        for i in range(3):
            filepath = os.path.join(tmpdir, f"sample_{i}.txt")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(
                    f"This is sample file number {i}. "
                    "It contains several words for testing purposes. "
                    "The document processing system should handle this. "
                    "Python programming is used extensively. "
                    "Final sentence of the sample file.\n"
                )
        yield tmpdir


@pytest.fixture()
def client() -> TestClient:
    """Return a synchronous test client for the FastAPI app."""
    return TestClient(app)


# -------------------------------------------------------------------
# Tests
# -------------------------------------------------------------------

class TestStartProcess:

    def test_start_returns_202(self, client: TestClient, input_dir: str) -> None:
        """POST /process/start should return 202 with process metadata."""
        response = client.post(
            "/process/start",
            json={"input_dir": input_dir, "batch_size": 2},
        )
        assert response.status_code == 202
        body = response.json()
        assert "process_id" in body
        assert body["status"] == "PENDING"
        assert "message" in body

    def test_start_invalid_dir_returns_400(self, client: TestClient) -> None:
        """Starting with a non-existent directory should return 400."""
        response = client.post(
            "/process/start",
            json={"input_dir": "/nonexistent/path", "batch_size": 1},
        )
        assert response.status_code == 400

    def test_start_invalid_batch_size(self, client: TestClient, input_dir: str) -> None:
        """Batch size must be > 0."""
        response = client.post(
            "/process/start",
            json={"input_dir": input_dir, "batch_size": 0},
        )
        assert response.status_code == 422


class TestProcessStatus:

    def test_status_after_start(self, client: TestClient, input_dir: str) -> None:
        """GET /process/status/{id} should return process metadata."""
        start = client.post(
            "/process/start",
            json={"input_dir": input_dir, "batch_size": 10},
        )
        process_id = start.json()["process_id"]

        response = client.get(f"/process/status/{process_id}")
        assert response.status_code == 200
        body = response.json()
        assert body["process_id"] == process_id
        assert body["status"] in ("PENDING", "RUNNING", "COMPLETED")

    def test_status_not_found(self, client: TestClient) -> None:
        """Unknown process_id should return 404."""
        response = client.get("/process/status/nonexistent-id")
        assert response.status_code == 404


class TestListProcesses:

    def test_list_empty(self, client: TestClient) -> None:
        """List with no processes should return an empty list."""
        response = client.get("/process/list")
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == 0
        assert body["processes"] == []

    def test_list_after_start(self, client: TestClient, input_dir: str) -> None:
        """List should include a process that was started."""
        client.post("/process/start", json={"input_dir": input_dir, "batch_size": 2})
        response = client.get("/process/list")
        assert response.status_code == 200
        assert response.json()["total"] >= 1


class TestStopProcess:

    def test_stop_request_accepted(self, client: TestClient, input_dir: str) -> None:
        """POST /process/stop/{id} should accept the stop request."""
        start = client.post(
            "/process/start",
            json={"input_dir": input_dir, "batch_size": 1},
        )
        process_id = start.json()["process_id"]

        response = client.post(f"/process/stop/{process_id}")
        # The response might be 200 (stop accepted) or 400 (already completed).
        assert response.status_code in (200, 400)

    def test_stop_nonexistent(self, client: TestClient) -> None:
        """Stopping a nonexistent process should return 400."""
        response = client.post("/process/stop/nonexistent-id")
        assert response.status_code == 400


class TestProcessResults:

    def test_results_after_completion(self, client: TestClient, input_dir: str) -> None:
        """Results should be available after processing completes."""
        start = client.post(
            "/process/start",
            json={"input_dir": input_dir, "batch_size": 10},
        )
        process_id = start.json()["process_id"]

        # Poll until the process finishes (with a reasonable timeout).
        for _ in range(30):
            time.sleep(0.2)
            status = client.get(f"/process/status/{process_id}").json()
            if status["status"] in ("COMPLETED", "STOPPED", "FAILED"):
                break

        response = client.get(f"/process/results/{process_id}")
        assert response.status_code == 200
        body = response.json()
        assert body["total_words"] > 0
        assert body["total_lines"] > 0
        assert body["total_characters"] > 0
        assert isinstance(body["top_words"], list)
        assert isinstance(body["per_file_results"], list)

    def test_results_not_ready(self, client: TestClient) -> None:
        """Requesting results for a nonexistent process returns 400."""
        response = client.get("/process/results/nonexistent-id")
        assert response.status_code == 400
