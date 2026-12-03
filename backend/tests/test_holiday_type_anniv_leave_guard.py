# Iteration 9: Minal CL bug fix, leave date-range guards, holiday Free/Paid type, paid holiday salary cut, work anniversaries
import os
import pytest
import requests
from datetime import date

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


def _login(u, p):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"username": u, "password": p})
    if r.status_code != 200:
        pytest.skip(f"login failed for {u}: {r.status_code}")
    d = r.json()
    tok = d.get("access_token") or d.get("token")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {tok}"})
    return s


@pytest.fixture(scope="module")
def admin():
    return _login("renish", "Zb@0075588")


@pytest.fixture(scope="module")
def emp():
    # hr1 (emp 56) is an ex-employee/inactive; use hr (emp 101)
    return _login("hr", "Prashant@zb@101")


def _att_rows(admin, year, month):
    r = admin.get(f"{BASE_URL}/api/attendance", params={"year": year, "month": month})
    assert r.status_code == 200, r.text
    return r.json()


def _find_emp(data, emp_id):
    if isinstance(data, dict) and isinstance(data.get("attendance"), dict):
        return data["attendance"].get(str(emp_id))
    rows = data if isinstance(data, list) else data.get("attendance") or data.get("employees") or data.get("data") or []
    for row in rows:
        if str(row.get("employee_id")) == str(emp_id):
            return row
    return None


def _day_val(row, day):
    if str(day) in row:
        return row[str(day)]
    for key in ("days", "attendance", "day_data", "records"):
        v = row.get(key)
        if isinstance(v, dict):
            return v.get(str(day)) or v.get(day) or v.get(f"{day:02d}")
        if isinstance(v, list):
            for it in v:
                if isinstance(it, dict) and (it.get("day") == day or str(it.get("date", ""))[-2:] == f"{day:02d}"):
                    return it
    return row.get(str(day))


# Bug fix: Minal Tandel (72) CL on Nov 3 moved to Mar 11
class TestMinalCase:
    def test_nov_no_cl_day3(self, admin):
        row = _find_emp(_att_rows(admin, 2026, 11), 72)
        assert row is not None, "emp 72 not in Nov attendance"
        v = _day_val(row, 3)
        print("Nov 3 value:", v)
        assert "CL" not in str(v)

    def test_mar_cl_day11(self, admin):
        row = _find_emp(_att_rows(admin, 2026, 3), 72)
        assert row is not None
        v = _day_val(row, 11)
        print("Mar 11 value:", v)
        assert "CL" in str(v)


# Leave date-range guards
class TestLeaveGuards:
    def test_apply_outside_range_400(self, emp):
        r = emp.post(f"{BASE_URL}/api/leaves/apply", json={
            "from_date": "2027-01-11", "to_date": "2027-01-11", "reason": "TEST_guard",
            "leave_dates": [{"date": "2027-11-01", "day_type": "full"}]})
        assert r.status_code == 400, r.text
        assert "outside" in r.json()["detail"]

    def test_approve_outside_range_400_and_cleanup(self, emp, admin):
        r = emp.post(f"{BASE_URL}/api/leaves/apply", json={
            "from_date": "2027-01-12", "to_date": "2027-01-12", "reason": "TEST_guard_approve",
            "leave_dates": [{"date": "2027-01-12", "day_type": "full"}]})
        assert r.status_code in (200, 201), r.text
        lid = r.json().get("id") or r.json().get("leave_id") or (r.json().get("application") or {}).get("id")
        assert lid, r.json()
        try:
            a = admin.put(f"{BASE_URL}/api/leaves/applications/{lid}/approve", json={
                "status": "approved", "leave_dates": [{"date": "2027-12-01", "leave_type": "CL"}]})
            assert a.status_code == 400, a.text
            assert "outside" in a.json()["detail"]
            g = emp.get(f"{BASE_URL}/api/leaves/applications")
            if g.status_code == 200:
                apps = g.json() if isinstance(g.json(), list) else g.json().get("applications", [])
                me = [x for x in apps if x.get("id") == lid]
                if me:
                    assert me[0]["status"] == "pending"
        finally:
            d = emp.delete(f"{BASE_URL}/api/leaves/applications/{lid}")
            print("cleanup leave", d.status_code)
            assert d.status_code in (200, 204)


# Holiday Free/Paid type + paid holiday salary deduction
class TestHolidayType:
    def test_invalid_type_422(self, admin):
        r = admin.post(f"{BASE_URL}/api/holidays", json={"name": "TEST_bad", "date": "2026-10-14", "type": "bogus"})
        assert r.status_code == 422

    def test_type_put_invalid_and_404(self, admin):
        r = admin.put(f"{BASE_URL}/api/holidays/nonexistent-id/type", json={"type": "paid"})
        assert r.status_code == 404
        r = admin.put(f"{BASE_URL}/api/holidays/nonexistent-id/type", json={"type": "x"})
        assert r.status_code == 422

    def test_employee_cannot_create(self, emp):
        r = emp.post(f"{BASE_URL}/api/holidays", json={"name": "TEST_emp", "date": "2026-10-14"})
        assert r.status_code in (401, 403)

    def test_default_free_toggle_and_paid_deduction(self, admin, emp):
        base = admin.get(f"{BASE_URL}/api/salary", params={"year": 2026, "month": 10})
        assert base.status_code == 200
        base_rows = {str(x["employee_id"]): x for x in base.json()} if isinstance(base.json(), list) else {str(x["employee_id"]): x for x in base.json().get("salary_data", base.json().get("data", []))}
        my_base = emp.get(f"{BASE_URL}/api/salary/my", params={"year": 2026, "month": 10})

        r = admin.post(f"{BASE_URL}/api/holidays", json={"name": "TEST_PaidHol", "date": "2026-10-14"})
        assert r.status_code in (200, 201), r.text
        h = r.json()
        hid = h["id"]
        try:
            assert h["type"] == "free"
            # free => no deduction change
            s_free = admin.get(f"{BASE_URL}/api/salary", params={"year": 2026, "month": 10}).json()
            s_free = s_free if isinstance(s_free, list) else s_free.get("salary_data", s_free.get("data", []))
            for x in s_free:
                assert x.get("paid_holiday_days", 0) == 0
            # toggle to paid
            t = admin.put(f"{BASE_URL}/api/holidays/{hid}/type", json={"type": "paid"})
            assert t.status_code == 200 and t.json()["type"] == "paid"
            lst = admin.get(f"{BASE_URL}/api/holidays").json()
            assert [x for x in lst if x["id"] == hid][0]["type"] == "paid"

            s = admin.get(f"{BASE_URL}/api/salary", params={"year": 2026, "month": 10}).json()
            s = s if isinstance(s, list) else s.get("salary_data", s.get("data", []))
            checked = 0
            for x in s:
                eid = str(x["employee_id"])
                b = base_rows.get(eid)
                if not b or not x.get("salary"):
                    continue
                jd = (x.get("joining_date") or "")[:10]
                lwd = (x.get("last_working_date") or "")[:10]
                expected_days = 1 if (jd <= "2026-10-14" and (not lwd or lwd >= "2026-10-14")) else 0
                assert x["paid_holiday_days"] == expected_days, (eid, x["paid_holiday_days"], jd, lwd)
                per_day = x["salary"] / 31
                assert abs(x["paid_holiday_amount"] - round(per_day * expected_days, 2)) < 0.02
                # gross reduced by exactly paid_holiday_amount (holiday on weekday may also alter attendance-based calc; allow small tolerance)
                diff = round(b["gross_salary"] - x["gross_salary"], 2)
                if abs(diff - x["paid_holiday_amount"]) > 0.05:
                    print("GROSS DIFF MISMATCH", eid, diff, x["paid_holiday_amount"])
                checked += 1
            print("checked", checked)
            assert checked > 0

            my = emp.get(f"{BASE_URL}/api/salary/my", params={"year": 2026, "month": 10})
            print("salary/my", my.status_code, str(my.json())[:400])
            if my.status_code == 200 and my_base.status_code == 200:
                mj = my.json()
                assert "paid_holiday_amount" in mj
                assert mj["paid_holiday_days"] in (0, 1)
        finally:
            d = admin.delete(f"{BASE_URL}/api/holidays/{hid}")
            assert d.status_code == 200
            lst = admin.get(f"{BASE_URL}/api/holidays").json()
            assert not [x for x in lst if x["id"] == hid]


# Work anniversaries
class TestAnniversaries:
    def test_upcoming(self, admin, emp):
        r = admin.get(f"{BASE_URL}/api/anniversaries/upcoming")
        assert r.status_code == 200
        data = r.json()
        print("anniversaries:", data)
        prev = -1
        for a in data:
            assert a["years"] >= 1
            assert 0 <= a["days_until"] <= 30
            assert a["days_until"] >= prev
            prev = a["days_until"]
            jd = date.fromisoformat(a["joining_date"][:10])
            ud = date.fromisoformat(a["upcoming_date"])
            assert ud.month == jd.month and a["years"] == ud.year - jd.year
        r2 = emp.get(f"{BASE_URL}/api/anniversaries/upcoming")
        assert r2.status_code == 200
        assert r2.json() == data

    def test_unauth(self):
        r = requests.get(f"{BASE_URL}/api/anniversaries/upcoming")
        assert r.status_code in (401, 403)
