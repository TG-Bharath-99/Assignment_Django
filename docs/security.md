# Security review

Backend #5 passed the PostgreSQL API tests and pip-audit at fe6ba82. The audit covers known advisories for installed packages at the time of the run. A deployment security review remains separate.

- Patient querysets restrict every action to request.user. Object permissions repeat the check. Private detail misses return 404. Mapping creation restricts patient choices and returns 400 for missing or inaccessible IDs. Mapping reads and deletes filter through the patient owner.
- Doctor contact data is shared across authenticated users by design. Unauthorized edits return 403. Only superusers have the administrative override. Staff status alone grants no override.
- Explicit writable fields exclude privileges and ownership. Passwords pass Django validators and set_password. Token endpoints rely on Simple JWT signature and expiry checks. Logout verifies refresh ownership. Rotated refresh tokens are blacklisted. Schedule flushexpiredtokens regularly. Protect the database and backups as credential stores.
- ORM lookups use bound parameters. Pagination and throttling limit ordinary load. Rate limits are approximate per worker and proxy addresses can be shared. Add upstream controls before public exposure. No cross-origin access is enabled.
- The Django and clinic console handlers retain event name, time and severity only. Error text and traceback are discarded. Keep debug off and avoid request body, header and query logging in proxies, monitoring and database logs.
- Production redirects to HTTPS and requires secure cookies. HSTS covers subdomains for one year. Verify all subdomains support TLS before enabling. Preload is intentionally disabled. Configure trusted proxy scheme handling only behind a proxy that strips spoofed headers. Direct HTTP Compose is for local development.
- Review deletion retention, encryption, dedicated least-privilege credentials, recovery and audit requirements before any use with real patient information. No regulatory certification is asserted.
