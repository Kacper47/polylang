"""Write the OpenAPI schema to a file: `python -m app.export_openapi ../frontend/openapi.json`.

The frontend generates its TypeScript types from this file (openapi-typescript);
CI regenerates both and fails if they differ from the committed versions.
"""

import json
import sys
from pathlib import Path

from app.main import app

if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {target}")
