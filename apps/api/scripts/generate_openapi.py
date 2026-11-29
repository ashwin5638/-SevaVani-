#!/usr/bin/env python
"""Generate OpenAPI spec and TypeScript types for mobile app."""
import json
import subprocess
import sys
from pathlib import Path

# Add the app directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app


def main():
    # Generate OpenAPI JSON
    openapi_json = app.openapi()
    
    # Write to api/openapi.json
    output_path = Path(__file__).parent.parent / "openapi.json"
    with open(output_path, "w") as f:
        json.dump(openapi_json, f, indent=2)
    
    print(f"OpenAPI spec written to {output_path}")
    
    # Generate TypeScript types
    mobile_schema_path = Path(__file__).parent.parent.parent / "mobile" / "src" / "api" / "generated" / "schema.ts"
    try:
        result = subprocess.run([
            "npx", "openapi-typescript", str(output_path), "-o", str(mobile_schema_path)
        ], capture_output=True, text=True, cwd=Path(__file__).parent.parent.parent)
        
        if result.returncode == 0:
            print(f"TypeScript types written to {mobile_schema_path}")
        else:
            print(f"Warning: Failed to generate TypeScript types: {result.stderr}")
            print("Make sure openapi-typescript is installed: npm install -g openapi-typescript")
    except FileNotFoundError:
        print("Warning: npx not found. Skipping TypeScript generation.")


if __name__ == "__main__":
    main()