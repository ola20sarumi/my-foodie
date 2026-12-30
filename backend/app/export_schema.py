"""Write the API's schema, which the frontend's types are generated from."""

import json
from pathlib import Path

from app.main import app

SCHEMA_FILE = Path(__file__).parents[2] / "frontend" / "openapi.json"


def schema_text() -> str:
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    SCHEMA_FILE.write_text(schema_text(), encoding="utf-8", newline="\n")
