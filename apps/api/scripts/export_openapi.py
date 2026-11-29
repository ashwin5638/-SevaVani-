import json
from app.main import app

if __name__ == "__main__":
    openapi_json = app.openapi()
    print(json.dumps(openapi_json, indent=2))