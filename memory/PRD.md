# Zestbrains HR Portal - PRD

## Project Overview
HR Management Portal for Zestbrains - employees, attendance, leave, payroll, banks, projects, clients, and invoicing.

## Admin Credentials
- Username: renish / Password: Zb@0075588

## URL
https://hr-portal-preview-5--04fmysuq.preview.emergentagent.com

---

## Recent Changes

### May 2026 — Clients & Invoices Modules
- **Clients module** (under Admin > Settings > Clients): CRUD for client master data (name, address, country, city, email, phone, PAN, GST). Supports dynamic extra parameters (key/value pairs) that render on the invoice PDF.
- **Invoices module** (top-level Admin menu): Export & GST tabs. Auto-incrementing invoice number per Indian Financial Year (Apr 1 to Mar 31).
  - Format: `Exp/001/2026-27` or `GST/001/2026-27`
  - Sequence resets per FY per invoice type
- **Invoice fields**: invoice_date, country_of_origin, billed_by (Bank dropdown), billed_to (Client dropdown), items (item, description, qty, amount, currency, SAC, tax_percent for GST), notes, discount, status (draft/sent/paid)
- **GST invoices**: supports `cgst_sgst` (intra-state) or `igst` (inter-state) tax modes; tax auto-calculated from per-item tax_percent or manually overridden
- **PDF generation**: New `/app/backend/invoice_generator.py` uses FPDF + Poppins font + Zestbrains logo. Branded header, side-by-side Billed By / Billed To, items table, totals box, bank details, footer: "For any enquiry, reach out via email at hello@zestbrains.com, call on +91 72260 62508. This is an electronically generated document, no signature is required."

### April 2026
- Ex-employee salary pro-rating with last_working_date; auto left_days & deductions; "L" in attendance
- Project Email: Separate SMTP config + async BackgroundTask on project create
- Projects: POC, Platform fields + Send Mail button
- Bank module: Added 7 fields (PAN, GST, Address, IFSC, Swift, A/c Holder, Bank Name)
- Sandwich Rule rewrite: 2+ leave groups separated by non-working days
- OT: Admin-approved weekend entries bypass 4.5h threshold
- Duplicate email login fix (checks password across all accounts sharing the email)

---

## Backend API Endpoints (new)

### Clients
- `GET /api/clients`
- `POST /api/clients`
- `PUT /api/clients/{id}`
- `DELETE /api/clients/{id}` (blocks if referenced by any invoice)

### Invoices
- `GET /api/invoices?type=export|gst`
- `GET /api/invoices/next-number?type=export|gst&invoice_date=YYYY-MM-DD`
- `GET /api/invoices/{id}`
- `POST /api/invoices`
- `PUT /api/invoices/{id}`
- `DELETE /api/invoices/{id}`
- `GET /api/invoices/{id}/pdf` — returns `application/pdf`

---

## DB Collections (new)
- `clients`: {id, name, address, country, city, pancard, gst, email, phone, extra_params: [{key,value}], is_active, created_at, updated_at}
- `invoices`: {id, invoice_number, type, invoice_date, country_of_origin, bank_id, client_id, items[], notes, discount, tax_mode, cgst_amount, sgst_amount, igst_amount, status, created_at, updated_at, created_by}

---

## Backlog / Roadmap

### P1
- Weekend working hours: investigate reported slowness (awaiting user repro details)

### P2
- Configure dynamic thresholds for Late Coming salary deductions (currently hardcoded)
- Bulk bank assignment for employees
- Refactor `server.py` (>7400 lines) into modular `routes/`, `models/`, `services/` folders
- Suppress non-fatal `bcrypt __about__` warning polluting logs
- Add Send Invoice via Email (using existing SMTP config) directly from Invoices list

---

## Tech Stack
React 18 (CRA) · FastAPI · MongoDB (Motor) · FPDF2 · Poppins font · Tailwind + shadcn/ui · supervisor

## File References
- `/app/backend/server.py` — main monolith (clients & invoices CRUD appended at end)
- `/app/backend/invoice_generator.py` — invoice PDF generator
- `/app/backend/document_generator.py` — HR letter PDF generator
- `/app/backend/zestbrains_logo.png` — logo used in invoice PDFs
- `/app/frontend/src/pages/admin/Clients.js`
- `/app/frontend/src/pages/admin/Invoices.js`
- `/app/frontend/src/components/layout/Layout.js`

## Changelog — Dec 2026
- Fixed Minal Tandel (emp 72) wrong CL on 3 Nov 2026: her 11 Mar 2026 leave had its date stored with day/month swapped. Data corrected; apply, approve and admin-edit now reject leave dates outside the applied range.
- Holidays: Free / Paid type (Paid = one day's salary cut per paid holiday within the employment period). Applied to /salary, /salary/my and both salary sheet downloads; Salary page has a "Paid Hol." column. Type badge on Holidays page can be clicked to switch.
- Dashboard: Work Anniversaries card (next 30 days, from joining_date) on admin and employee dashboards. GET /api/anniversaries/upcoming
- Lint cleanup: bare excepts replaced, unused fastapi `status` import removed.

## Pending
- Sandwich leave rule question (Milan, 13–17 Jul 2026 Mon–Fri leave): current rule only charges weekends BETWEEN two leave blocks. Waiting on user to confirm whether the weekends around a full-week leave should be charged.
- Helpdesk Expense → Google Sheets (Apps Script side) still waiting on user logs.
- Known minor: salary sheet downloads leave out left_amount (Salary page includes it); leave apply looks up employee by email (shared hr@ email).
