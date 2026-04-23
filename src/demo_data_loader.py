# src/demo_data_loader.py

import json
from pathlib import Path


_DEMO_DATASET_TO_FILE = {
    "full": "demo_full_report.json",
    "empty": "demo_empty_report.json",
    "partial": "demo_partial_report.json",
}


def load_demo_check_data(check_id: str, dataset: str = "full") -> dict:
    """
    Loads demo JSON data for a specific check.

    Args:
        check_id: Check identifier such as 'ebs_unattached'.
        dataset: Demo dataset name: 'full', 'empty', or 'partial'.

    Returns:
        Dict containing:
            {
                "findings": [...],
                "notes": [...]
            }

        If the check is missing from the JSON, returns empty defaults.

    Raises:
        FileNotFoundError: if the selected demo JSON file does not exist.
        ValueError: if dataset name is not supported.
        json.JSONDecodeError: if the file contains invalid JSON.
    """
    normalized_dataset = (dataset or "full").strip().lower()

    if normalized_dataset not in _DEMO_DATASET_TO_FILE:
        raise ValueError(
            f"Unsupported demo dataset: {dataset}. "
            f"Expected one of: {', '.join(_DEMO_DATASET_TO_FILE.keys())}"
        )

    project_root = Path(__file__).resolve().parent.parent
    data_file = project_root / "data" / _DEMO_DATASET_TO_FILE[normalized_dataset]

    with data_file.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    check_payload = payload.get(check_id, {})

    return {
        "findings": check_payload.get("findings", []),
        "notes": check_payload.get("notes", []),
    }