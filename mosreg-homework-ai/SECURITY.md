# Security notes

- Never commit `.env`, tokens, cookies, passwords, or captured authorization headers.
- If a credential was pasted into chat, treat it as exposed and revoke the session/token through the official account controls.
- Use HTTPS only. TLS certificate verification is enabled.
- Redirects are disabled for upstream calls.
- The connector exposes only GET routes and never forwards arbitrary user-provided URLs.
- Keep logs free of authorization headers and response bodies containing personal data.
- Add deployment-level authentication, rate limits, and network restrictions before public hosting.
- Use only the student's own authorized account and follow the school's terms and access rules.
