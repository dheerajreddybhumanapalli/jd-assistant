# Workday integration

Status: **adapter implemented, live verification pending** (no tenant access yet).

## What the code does

`WorkdayAdapter` (`backend/app/services/ats/workday.py`):

1. `POST {WORKDAY_BASE_URL}/ccx/oauth2/{WORKDAY_TENANT}/token`
   with HTTP basic auth (`WORKDAY_CLIENT_ID` / `WORKDAY_CLIENT_SECRET`),
   form body `grant_type=client_credentials&scope=System`, and caches the token.
2. `POST {WORKDAY_JOB_POSTING_URL}` with `Authorization: Bearer *** and an XML body built by
   `build_job_posting_xml`.
3. Reads the external id from a JSON key (`job_posting_id`, `id`, `Job_Requisition_ID`) or from a
   `<Job_Posting_ID>` / `<Job_Requisition_ID>` XML element.

## What you must obtain from Workday before going live

- Tenant host, e.g. `https://wd2-impl-services1.workday.com`.
- An Integration System User (ISU) with the Recruiting integration permissions.
- An API client (client id + secret) registered for that ISU.
- The exact Recruiting web-service URL for the tenant — copy it from the Workday
  "Web Services" / "View URL" screen. It is tenant and version specific (`.../Recruiting/vXX.X`).
- Confirmation of the XML schema: the payload in `build_job_posting_xml` is a minimal envelope.
  Compare it with the tenant's WSDL and extend the element names if Workday rejects it.

## How to switch

```
ATS_PROVIDER=workday
WORKDAY_BASE_URL=https://wd2-impl-services1.workday.com
WORKDAY_TENANT=acme
WORKDAY_CLIENT_ID=...
WORKDAY_CLIENT_SECRET=...
WORKDAY_JOB_POSTING_URL=https://.../ccx/service/acme/Recruiting/v42.0/Job_Posting
```

Until those exist, keep `ATS_PROVIDER=mock`; the export endpoints (JSON/Markdown) are the
manual handoff path and always work.