import os
import json
import requests
from pathlib import Path

def fetch_catalog(url: str, output_path: Path) -> None:
    """Fetch the raw SHL product catalog JSON and write it to *output_path*.
    Handles occasional malformed control characters by using ``json.loads`` with
    ``strict=False`` which tolerates those characters. If parsing still fails, the
    raw response text is saved for manual inspection.
    """
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    # Try tolerant JSON parsing
    try:
        data = json.loads(response.text, strict=False)
    except json.JSONDecodeError as e:
        # Fallback: write raw text for debugging and re‑raise
        output_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path = output_path.with_name(output_path.stem + "_raw.json")
        with open(raw_path, "w", encoding="utf-8") as raw_f:
            raw_f.write(response.text)
        raise RuntimeError(
            f"Failed to parse JSON (error at line {e.lineno}, column {e.colno}). "
            f"Raw response saved to {raw_path}."
        ) from e

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Catalog saved to {output_path}")

if __name__ == "__main__":
    # URL from Phase 2 description
    CATALOG_URL = "https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json"
    OUTPUT_FILE = Path("shl_product_catalog.json")
    fetch_catalog(CATALOG_URL, OUTPUT_FILE)
