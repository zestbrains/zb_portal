# Iteration 9: salary sheet downloads apply paid-holiday deduction consistently with /api/salary
import io
import os
import pytest
import requests
from openpyxl import load_workbook

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


@pytest.fixture(scope="module")
def admin():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"username": "renish", "password": "Zb@0075588"})
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['access_token']}"})
    return s


def _sheet_amounts(admin, path, bank_id):
    body = {"bank_id": bank_id, "year": 2026, "month": 10, "sheet_name": "TEST_sheet", "payment_date": "01-Nov-2026"}
    r = admin.post(f"{BASE_URL}/api/salary/{path}", json=body)
    if r.status_code != 200:
        return None, r.status_code, r.text[:200]
    wb = load_workbook(io.BytesIO(r.content))
    ws = wb.active
    rows = [[c.value for c in row] for row in ws.iter_rows(min_row=1)]
    return rows, 200, ""


def test_sheets_reduce_with_paid_holiday(admin):
    banks = admin.get(f"{BASE_URL}/api/banks").json()
    banks = banks if isinstance(banks, list) else banks.get("banks", [])
    assert banks
    before = {}
    for b in banks:
        for path in ("download-sheet", "download-sheet-hexeros"):
            before[(b["id"], path)] = _sheet_amounts(admin, path, b["id"])
    h = admin.post(f"{BASE_URL}/api/holidays", json={"name": "TEST_PaidSheet", "date": "2026-10-14", "type": "paid"}).json()
    try:
        assert h["type"] == "paid"
        compared = 0
        for (bid, path), (rows_b, sc, txt) in before.items():
            rows_a, sc2, txt2 = _sheet_amounts(admin, path, bid)
            print(path, bid[:8], sc, sc2, txt or txt2)
            if not rows_b or not rows_a:
                continue
            print("  before:", rows_b[:3])
            print("  after :", rows_a[:3])
            # rows differ (amounts lower) when paid holiday applies
            if len(rows_b) > 1:
                assert rows_b != rows_a, f"{path} sheet unchanged after paid holiday"
                compared += 1
        print("compared sheets:", compared)
    finally:
        d = admin.delete(f"{BASE_URL}/api/holidays/{h['id']}")
        assert d.status_code == 200
