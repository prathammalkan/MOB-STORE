# Security Policy

## Reporting a Vulnerability

If **Report a vulnerability** is enabled under this repository's **Security** tab (GitHub Private Vulnerability Reporting), please submit your report there first.

Alternatively, contact **Pratham Malkan** privately via the email listed on the [GitHub profile](https://github.com/prathammalkan). **Do not** open a public issue or pull request with credentials, exploits, tokens, PII, or unpatched vulnerability details.

## Scope & Safe Testing Rules

- Only test against your own local development instance (`localhost`) using synthetic test data.
- Never run automated scanners, brute-force attacks, or destructive queries against live deployments (`https://mob-store-seven.vercel.app`) or shared Supabase/PostgreSQL databases.
- Redact all tokens, session cookies, and database connection strings before submitting reports.
- Reports are reviewed for MOB-STORE with best-effort acknowledgment and remediation priority based on severity.
