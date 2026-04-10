# API Documentation

Base URL: `http://127.0.0.1:8000`

Interactive Swagger UI: `http://127.0.0.1:8000/docs`

---

## POST /process/start

**Purpose:** Create a new document-processing process and start it in the background.

### Request Body

-input_dir (optional): path to a directory containing `.txt` files. Defaults to the configured `input_files/` directory.
-batch_size (required): integer greater than 0.

```json
{
  "input_dir": "/path/to/txt/files",
  "batch_size": 5
}
```

### Response (202 Accepted)

```json
{
  "process_id": "a1b2c3d4-e5f6-...",
  "status": "PENDING",
  "message": "Process created and started."
}
```

### Errors

| Status | Condition |
|---|---|
| 400 | Directory does not exist |
| 400 | No `.txt` files in the directory |
| 422 | Invalid request body (e.g. `batch_size <= 0`) |

---

## POST /process/stop/{process_id}

**Purpose:** Request a cooperative stop for a running or pending process.

### Path Parameters

- `process_id` (string, required): UUID of the process.

### Response (200 OK)

```json
{
  "process_id": "a1b2c3d4-e5f6-...",
  "status": "RUNNING",
  "message": "Stop request sent. The process will stop after the current batch."
}
```

### Errors

| Status | Condition |
|---|---|
| 400 | Process not found |
| 400 | Process is not in a stoppable state (COMPLETED, FAILED, STOPPED) |

### Notes

- The response shows the status **at the time of the request**. The process transitions to STOPPED asynchronously.
- The worker saves partial results before stopping.

---

## GET /process/status/{process_id}

**Purpose:** Get current status, progress, and metadata for a process.

### Path Parameters

- `process_id` (string, required): UUID of the process.

### Response (200 OK)

```json
{
  "process_id": "a1b2c3d4-e5f6-...",
  "status": "RUNNING",
  "input_dir": "/path/to/files",
  "batch_size": 5,
  "total_files": 10,
  "processed_files": 3,
  "created_at": "2025-01-15T10:30:00",
  "started_at": "2025-01-15T10:30:01",
  "finished_at": null,
  "error_message": null
}
```

### Errors

| Status | Condition |
|---|---|
| 404 | Process not found |

---

## GET /process/list

**Purpose:** List all processes with key metadata, ordered by creation date (newest first).

### Response (200 OK)

```json
{
  "processes": [
    {
      "process_id": "a1b2c3d4-...",
      "status": "COMPLETED",
      "input_dir": "/path/to/files",
      "total_files": 10,
      "processed_files": 10,
      "created_at": "2025-01-15T10:30:00",
      "finished_at": "2025-01-15T10:31:00"
    }
  ],
  "total": 1
}
```

---

## GET /process/results/{process_id}

**Purpose:** Retrieve computed results (statistics, top words, summary, per-file details).

### Path Parameters

- `process_id` (string, required): UUID of the process.

### Response (200 OK)

```json
{
  "process_id": "a1b2c3d4-...",
  "status": "COMPLETED",
  "total_words": 1500,
  "total_lines": 200,
  "total_characters": 8500,
  "top_words": [
    {"word": "python", "count": 42},
    {"word": "processing", "count": 28}
  ],
  "summary_text": "First sentence of each file:\n- chapter1.txt: The project began in January.\n- chapter2.txt: Key milestones were reached in March.",
  "per_file_results": [
    {
      "filename": "chapter1.txt",
      "words": 500,
      "lines": 60,
      "characters": 2800,
      "top_words": [
        {"word": "introduction", "count": 5}
      ],
      "summary": "The project began in January. Mid-year reviews were positive. The final release shipped on time."
    }
  ]
}
```

### Errors

| Status | Condition |
|---|---|
| 400 | Process not found |
| 400 | Process not in a terminal state (still PENDING or RUNNING) |
| 400 | No results saved for this process |

### Notes

- Results are available for **COMPLETED** and **STOPPED** processes.
- **STOPPED** processes return partial results (only files processed before the stop signal).
- **FAILED** processes may have results if the failure occurred after some batches were saved.
