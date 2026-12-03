"""Fix leave dates saved with day/month swapped (e.g. 2026-03-11 stored as 2026-11-03).

Dry run (shows what would change, writes nothing):
    python scripts/fix_swapped_leave_dates.py
Apply the fix:
    python scripts/fix_swapped_leave_dates.py --apply

Reads MONGO_URL and DB_NAME from backend/.env (or the environment).
"""
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(Path(__file__).resolve().parent.parent / "backend" / ".env")


def swap_day_month(date_str):
    y, m, d = date_str.split("-")
    return f"{y}-{d}-{m}" if int(d) <= 12 else None


async def main(apply):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    fixes = 0
    async for app in db.leave_applications.find({}, {"_id": 0}):
        lo, hi = app.get("from_date"), app.get("to_date")
        if not lo or not hi:
            continue
        changes = {}
        for field in ("leave_dates", "leave_dates_input"):
            for i, ld in enumerate(app.get(field) or []):
                wrong = ld.get("date", "")
                if lo <= wrong <= hi:
                    continue
                right = swap_day_month(wrong)
                if right and lo <= right <= hi:
                    changes[f"{field}.{i}.date"] = (wrong, right)
        if not changes:
            continue
        emp = await db.employees.find_one({"employee_id": app["employee_id"]}, {"_id": 0, "name": 1})
        print(f"\nEmployee {app['employee_id']} ({(emp or {}).get('name', '?')}) - application {app['id']} ({lo} to {hi})")
        for path, (wrong, right) in changes.items():
            print(f"  {path}: {wrong} -> {right}")
        wrong_dates = {w: r for w, r in changes.values()}
        records = await db.leave_records.find(
            {"employee_id": app["employee_id"], "date": {"$in": list(wrong_dates)}}, {"_id": 0}
        ).to_list(None)
        for rec in records:
            print(f"  leave_record {rec['id']} ({rec.get('leave_type')}): {rec['date']} -> {wrong_dates[rec['date']]}")
        if apply:
            await db.leave_applications.update_one({"id": app["id"]}, {"$set": {p: r for p, (_, r) in changes.items()}})
            for rec in records:
                await db.leave_records.update_one({"id": rec["id"]}, {"$set": {"date": wrong_dates[rec["date"]]}})
        fixes += 1
    if not fixes:
        print("No swapped leave dates found. Nothing to fix.")
    elif apply:
        print(f"\nFixed {fixes} application(s).")
    else:
        print(f"\nDRY RUN: {fixes} application(s) would be fixed. Re-run with --apply to save.")


if __name__ == "__main__":
    asyncio.run(main("--apply" in sys.argv))
