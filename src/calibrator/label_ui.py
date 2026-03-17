"""Local web UI for step-by-step human review and labeling of JSONL datasets."""

from __future__ import annotations

import argparse
import hashlib
import json
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


REVIEW_LABEL_FIELD = "review_label"
REVIEW_REASON_FIELD = "review_reason"
REVIEW_STATUS_FIELD = "review_status"
REVIEW_UPDATED_AT_FIELD = "review_updated_at"
SOURCE_FINGERPRINT_FIELD = "_source_fingerprint"


def load_jsonl(path: str | Path) -> list[dict]:
    rows: list[dict] = []
    with Path(path).open() as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def infer_config(records: list[dict], title: str | None = None) -> dict:
    sample = records[0] if records else {}
    is_pairwise = {"prompt", "response_a", "response_b"}.issubset(sample)

    if is_pairwise:
        sections = [
            {"field": "prompt", "label": "Prompt", "kind": "text"},
            {"field": "reference_answer", "label": "Reference Answer", "kind": "text"},
            {"field": "response_a", "label": "Response A", "kind": "text"},
            {"field": "response_b", "label": "Response B", "kind": "text"},
            {"field": "source", "label": "Source", "kind": "link"},
        ]
        choices = [
            {"value": "A", "label": "A Better", "shortcut": "a"},
            {"value": "B", "label": "B Better", "shortcut": "b"},
            {"value": "tie", "label": "Tie", "shortcut": "t"},
        ]
        return {
            "title": title or "Pairwise Label Review",
            "id_field": "id",
            "suggested_label_field": "human_label",
            "suggested_reason_field": "label_reason",
            "review_label_field": REVIEW_LABEL_FIELD,
            "review_reason_field": REVIEW_REASON_FIELD,
            "sections": sections,
            "choices": choices,
            "metadata_field": "metadata",
        }

    excluded = {
        "id",
        REVIEW_LABEL_FIELD,
        REVIEW_REASON_FIELD,
        REVIEW_STATUS_FIELD,
        REVIEW_UPDATED_AT_FIELD,
    }
    sections = [
        {"field": key, "label": key.replace("_", " ").title(), "kind": "text"}
        for key in sample
        if key not in excluded
    ]
    choices = [
        {"value": "keep", "label": "Keep", "shortcut": "k"},
        {"value": "drop", "label": "Drop", "shortcut": "d"},
    ]
    return {
        "title": title or "JSONL Review",
        "id_field": "id",
        "suggested_label_field": None,
        "suggested_reason_field": None,
        "review_label_field": REVIEW_LABEL_FIELD,
        "review_reason_field": REVIEW_REASON_FIELD,
        "sections": sections,
        "choices": choices,
        "metadata_field": "metadata",
    }


def load_config(
    records: list[dict],
    config_path: str | None = None,
    title: str | None = None,
) -> dict:
    base = infer_config(records, title=title)
    if not config_path:
        return base

    overrides = json.loads(Path(config_path).read_text())
    merged = {**base, **overrides}
    if "sections" not in overrides:
        merged["sections"] = base["sections"]
    if "choices" not in overrides:
        merged["choices"] = base["choices"]
    return merged


class LabelingStore:
    """Persist review decisions as a merged JSONL dataset."""

    def __init__(
        self,
        dataset_path: str,
        output_path: str | None = None,
        config_path: str | None = None,
        title: str | None = None,
    ) -> None:
        self.dataset_path = Path(dataset_path)
        self.output_path = Path(output_path) if output_path else self.dataset_path.with_suffix(".reviewed.jsonl")
        self.records = load_jsonl(self.dataset_path)
        self.config = load_config(self.records, config_path=config_path, title=title)
        self.lock = threading.Lock()
        self.id_field = self.config.get("id_field", "id")
        self.review_label_field = self.config.get("review_label_field", REVIEW_LABEL_FIELD)
        self.review_reason_field = self.config.get("review_reason_field", REVIEW_REASON_FIELD)

        if self.output_path.exists():
            reviewed = load_jsonl(self.output_path)
            reviewed_by_id = {row[self.id_field]: row for row in reviewed}
            self.records = [
                self._merge_review_state(record, reviewed_by_id.get(record[self.id_field], {}))
                for record in self.records
            ]

    def stats(self) -> dict:
        reviewed = sum(
            1 for record in self.records if record.get(self.review_label_field)
        )
        return {
            "total": len(self.records),
            "reviewed": reviewed,
            "remaining": len(self.records) - reviewed,
        }

    def item_summaries(self) -> list[dict]:
        suggested_label_field = self.config.get("suggested_label_field")
        summaries = []
        for index, record in enumerate(self.records):
            prompt = str(record.get("prompt") or record.get("question") or "")
            summaries.append(
                {
                    "index": index,
                    "id": record.get(self.id_field, f"item-{index}"),
                    "review_label": record.get(self.review_label_field),
                    "suggested_label": record.get(suggested_label_field) if suggested_label_field else None,
                    "prompt_preview": prompt[:80],
                }
            )
        return summaries

    def get_item(self, index: int) -> dict:
        record = dict(self.records[index])
        record["_index"] = index
        record["_total"] = len(self.records)
        return record

    def next_unreviewed_index(self, current_index: int = -1) -> int | None:
        for index in range(current_index + 1, len(self.records)):
            if not self.records[index].get(self.review_label_field):
                return index
        return None

    def save_review(
        self,
        record_id: str,
        review_label: str | None,
        review_reason: str | None,
    ) -> dict:
        with self.lock:
            for record in self.records:
                if str(record.get(self.id_field)) != str(record_id):
                    continue
                record[self.review_label_field] = review_label
                record[self.review_reason_field] = review_reason
                record[REVIEW_STATUS_FIELD] = "reviewed" if review_label else "pending"
                record[REVIEW_UPDATED_AT_FIELD] = datetime.now(timezone.utc).isoformat()
                record[SOURCE_FINGERPRINT_FIELD] = self._record_fingerprint(record)
                self._write_output()
                return record
        raise KeyError(f"Unknown record id: {record_id}")

    def clear_review(self, record_id: str) -> dict:
        return self.save_review(record_id, None, None)

    def _write_output(self) -> None:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open("w") as handle:
            for record in self.records:
                handle.write(json.dumps(record) + "\n")

    def _merge_review_state(self, record: dict, reviewed_record: dict) -> dict:
        merged = dict(record)
        if not reviewed_record:
            return merged
        reviewed_fingerprint = reviewed_record.get(SOURCE_FINGERPRINT_FIELD)
        if reviewed_fingerprint:
            if reviewed_fingerprint != self._record_fingerprint(record):
                return merged
        elif not self._compatible_record(record, reviewed_record):
            return merged
        for field in (
            self.review_label_field,
            self.review_reason_field,
            REVIEW_STATUS_FIELD,
            REVIEW_UPDATED_AT_FIELD,
            SOURCE_FINGERPRINT_FIELD,
        ):
            if field in reviewed_record:
                merged[field] = reviewed_record[field]
        return merged

    def _compatible_record(self, current_record: dict, reviewed_record: dict) -> bool:
        comparable_fields = (
            self.id_field,
            "prompt",
            "response_a",
            "response_b",
            "reference_answer",
            "pair_type",
            "source",
        )
        return all(
            current_record.get(field) == reviewed_record.get(field)
            for field in comparable_fields
            if field in current_record or field in reviewed_record
        )

    def _record_fingerprint(self, record: dict) -> str:
        comparable_fields = {
            "id": record.get(self.id_field),
            "prompt": record.get("prompt"),
            "response_a": record.get("response_a"),
            "response_b": record.get("response_b"),
            "reference_answer": record.get("reference_answer"),
            "pair_type": record.get("pair_type"),
            "source": record.get("source"),
        }
        payload = json.dumps(comparable_fields, sort_keys=True, ensure_ascii=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class LabelUIHandler(BaseHTTPRequestHandler):
    """Serve static UI files and a tiny JSON API."""

    store: LabelingStore
    ui_dir: Path

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            return self._serve_static("index.html", "text/html; charset=utf-8")
        if parsed.path == "/app.js":
            return self._serve_static("app.js", "application/javascript; charset=utf-8")
        if parsed.path == "/styles.css":
            return self._serve_static("styles.css", "text/css; charset=utf-8")
        if parsed.path == "/api/project":
            return self._send_json(
                {
                    "config": self.store.config,
                    "stats": self.store.stats(),
                    "output_path": str(self.store.output_path),
                }
            )
        if parsed.path == "/api/items":
            return self._send_json({"items": self.store.item_summaries()})
        if parsed.path == "/api/item":
            params = parse_qs(parsed.query)
            index = int(params.get("index", ["0"])[0])
            return self._send_json({"item": self.store.get_item(index)})
        if parsed.path == "/api/next-unreviewed":
            params = parse_qs(parsed.query)
            current = int(params.get("current", ["-1"])[0])
            return self._send_json({"index": self.store.next_unreviewed_index(current)})

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/review":
            payload = self._read_json_body()
            record = self.store.save_review(
                record_id=payload["id"],
                review_label=payload.get("review_label"),
                review_reason=payload.get("review_reason"),
            )
            return self._send_json({"ok": True, "record": record, "stats": self.store.stats()})
        if self.path == "/api/clear":
            payload = self._read_json_body()
            record = self.store.clear_review(payload["id"])
            return self._send_json({"ok": True, "record": record, "stats": self.store.stats()})

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _serve_static(self, filename: str, content_type: str) -> None:
        content = (self.ui_dir / filename).read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self) -> dict:
        content_length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(content_length)
        return json.loads(raw.decode("utf-8"))

    def _send_json(self, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run_label_ui(
    dataset_path: str,
    output_path: str | None = None,
    config_path: str | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
    title: str | None = None,
) -> None:
    store = LabelingStore(
        dataset_path=dataset_path,
        output_path=output_path,
        config_path=config_path,
        title=title,
    )
    ui_dir = Path(__file__).resolve().parent / "ui"

    class Handler(LabelUIHandler):
        pass

    Handler.store = store
    Handler.ui_dir = ui_dir
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Label UI running at http://{host}:{port}")
    print(f"Dataset: {dataset_path}")
    print(f"Saving reviewed records to: {store.output_path}")
    server.serve_forever()


def cli() -> None:
    parser = argparse.ArgumentParser(
        prog="label-ui",
        description="Run a local step-by-step labeling UI for a JSONL dataset.",
    )
    parser.add_argument("dataset", help="Path to the source JSONL file")
    parser.add_argument("--output", default=None, help="Path to the reviewed JSONL file")
    parser.add_argument("--config", default=None, help="Optional JSON config describing fields and label choices")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--title", default=None, help="Optional project title override")
    args = parser.parse_args()

    run_label_ui(
        dataset_path=args.dataset,
        output_path=args.output,
        config_path=args.config,
        host=args.host,
        port=args.port,
        title=args.title,
    )


if __name__ == "__main__":
    cli()
