"""LR3 step 4: one control request per mutation card (section 8), separate from T0/T1 runs.

Usage (from the root of a working copy with the code under test):
    python scripts/lr3_control.py
Prints the observable behaviour for the M1, M2 and M3 cards on a temporary DB.
"""

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        client = TestClient(create_app(Path(tmp) / "control.db"), raise_server_exceptions=False)

        issue = client.post("/issues", json={"title": "Reopen check"}).json()
        url = f"/issues/{issue['id']}"
        client.patch(f"{url}/status", json={"status": "CLOSED"})
        r = client.patch(f"{url}/status", json={"status": "OPEN"})
        print(f"M1: PATCH status OPEN on CLOSED -> {r.status_code}; "
              f"GET status = {client.get(url).json()['status']} (R0: 409, CLOSED)")

        issue = client.post("/issues", json={"title": "Partial patch", "priority": "medium"}).json()
        url = f"/issues/{issue['id']}"
        client.patch(url, json={"assignee_id": 1})
        before = client.get(url).json()
        r = client.patch(url, json={"priority": "high", "assignee_id": 999})
        after = client.get(url).json()
        print(f"M2: before priority={before['priority']} assignee={before['assignee_id']}; "
              f"PATCH -> {r.status_code}; after priority={after['priority']} "
              f"assignee={after['assignee_id']} (R0: 422, medium, 1)")

        for title in ("Save button", "O'Brien"):
            r = client.post("/issues", json={"title": title})
            if r.status_code == 201:
                got = client.get(f"/issues/{r.json()['id']}").json()["title"]
                print(f"M3: POST {title!r} -> 201; GET title = {got!r} (R0: 201, exact)")
            else:
                print(f"M3: POST {title!r} -> {r.status_code} (R0: 201, exact)")


if __name__ == "__main__":
    main()
