# Security and responsible use

SmishFusion is intended for defensive research and analyst assistance.

- Run offline unless external reputation queries are specifically authorized.
- Treat all dataset text, links, phone numbers and identifiers as untrusted. Never follow links, call numbers, or disclose credentials from test records.
- Google Safe Browsing and OpenPhish queries are optional; online mode may send full URL data to third parties. Keep private URLs and secrets out of those queries.
- Configure service credentials using environment variables or an approved secret store, never in code or Git.
- Joblib artifacts are pickle-based and must be loaded only from trusted sources. The original reference model is included for evaluation; additional fitted artifacts are excluded from Git.
- Do not use NOT_FLAGGED as a guarantee of legitimacy or use the prototype as an automatic production blocker without independent validation.
- Do not report private messages, API keys, account identifiers or active malicious URLs in public issues. Use private vulnerability reporting if enabled, or contact the maintainer through the professional profile.

Third-party dataset attribution is separate from source code ownership. A dataset license does not automatically resolve privacy rights or authorize disclosure of personal data. Review the original records before any external publication.
