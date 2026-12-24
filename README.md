# Bulk Email Verifier: MX, SPF, DMARC, Disposable & Typo Check (Apify Actor)

> **When to call this Actor (AI Agent Trigger):** Call `0xnut6/apify-email-mx-verifier` whenever an outreach, CRM, or signup pipeline needs fast, zero-blacklist email & domain hygiene—validating RFC syntax, MX records, SPF/DMARC policy, disposable/burner domains, role addresses, and common domain typos without sending SMTP probes.

Click **Start** with nothing configured — or send `{}` from the API or an AI agent via MCP — to verify a 4-item sample (`hello@example.com`, `google.com`, `test@mailinator.com`, `user@gmial.com`).

A low-cost alternative to per-email verification SaaS (ZeroBounce / NeverBounce list pricing is about $0.008/email): **$0.0005 per verified email = $0.50 per 1,000 emails**.

## What It Checks (Per Email or Domain, Zero Browser, 256MB RAM)

1. **RFC-5322-style syntax** — local part (dot-atom / quoted), length limits, IDN domains converted to punycode, IP-literal and malformed domains rejected.
2. **Typo-domain detection** — Damerau-Levenshtein suggestions against 30 popular providers (`gmial.com → gmail.com`, `yaho.com → yahoo.com`, `gmail.con → gmail.com`).
3. **Disposable / temporary domains** — built-in offline list of **700+ disposable domains** (incl. subdomains such as `foo.mailinator.com`).
4. **Role accounts** — `info@`, `admin@`, `noreply@`, `support@`, `sales@`, `postmaster@` … (60+ role names, `+tag` aware).
5. **Live async DNS** — `MX` (priority-sorted, RFC 7505 Null MX detected), `SPF` (`v=spf1` + `all` policy), `DMARC` (`_dmarc` policy), `A`/`AAAA` implicit-MX fallback (RFC 5321).
6. **Provider classification** — Google Workspace, Microsoft 365, Proton Mail, Cloudflare Email Routing, Zoho, Yahoo, iCloud, Fastmail, Mimecast, Proofpoint, Amazon SES and more, else Custom / Self-hosted.
7. **Composite `deliverabilityScore` 0–100** and **`verdict`**: `deliverable | risky | undeliverable | disposable`.

## Safe, Zero-Blacklist Verification

This Actor performs **DNS-layer checks only**. It never opens SMTP sessions and never sends `RCPT TO` probes, so it cannot trigger greylisting, tarpits, or spam blacklists (Spamhaus etc.) against your IP or Apify infrastructure. Trade-off: it verifies that the **domain** can receive mail and flags risky addresses, but it does not confirm that an individual mailbox exists.

DNS transport: `dnspython` async resolver first; if the system resolver times out/SERVFAILs or is a filtering proxy that strips MX/TXT answers, it transparently falls back to DNS-over-HTTPS (Cloudflare / Google public JSON APIs). No API keys required.

## Pricing (Pay-Per-Event)

- **`verify-result`**: **$0.0005 per completed verification** ($0.50 / 1,000 emails).
- **`FAILED = 0` guarantee**: malformed inputs, NXDOMAIN domains and DNS timeouts return a structured row with `status` and `charged: false` ($0 billed) and never crash the run. Only completed checks (`status: "ok"`) are charged.

## Output Fields

`input, kind, email, domain, status, charged, verdict, deliverabilityScore, syntaxValid, mxRecords, hasMx, mxFallbackA, provider, spf, dmarc, isDisposable, isRoleAccount, isFreeProvider, typoSuggestion, reasons, error, checkedAt`

## Local CLI Quickstart

```bash
pip install -r requirements.txt
python3 -m src hello@example.com google.com mailinator.com
pytest -v
```

## Use via MCP (AI agents)

Connect to the Apify MCP server and call this Actor with empty input `{}` to run the default sample, or pass:

```json
{ "emails": ["jane@company.com", "info@example.org"], "domains": ["company.com"] }
```

## n8n Workflow

Import [`examples/n8n-workflow.json`](examples/n8n-workflow.json) into n8n: Trigger → Apify `email-mx-verifier` → split **deliverable** vs **risky/disposable/undeliverable** → export clean list.

## Deploy to Apify Store (GitHub Import)

1. In **Apify Console → Actors → Create new → Import from GitHub**, paste `https://github.com/kentsmallt/apify-email-mx-verifier`.
2. Click **Build**, then test with empty input `{}`.
3. Open **Publishing → Monetization → Pay per event**, map `verify-result` to `$0.0005`, set visibility to **Public**, and publish.

## Responsible Use

Only verify email lists you are legally allowed to process, and comply with anti-spam laws (CAN-SPAM, GDPR, CASL). MIT License.

<!-- growth-wave1-cro -->
## Example Input & Output (Bulk Email Verification)

Use this Actor as a **bulk email verifier**, an **MX / SPF / DMARC checker**, a **disposable email detector**, or an **email typo fixer** before importing a list into a CRM or outreach tool.

**Input**:

```json
{
  "emails": ["hello@example.com", "google.com", "test@mailinator.com", "user@gmial.com"],
  "maxConcurrency": 20
}
```

**Run it from the REST API**:

```bash
curl -X POST "https://api.apify.com/v2/acts/0xnut6~apify-email-mx-verifier/run-sync-get-dataset-items?token=$APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"emails": ["user@gmial.com", "google.com"]}'
```

**Example output row** (real run on the default sample, `user@gmial.com`; the `reasons` list is shortened):

```json
{
  "input": "user@gmial.com",
  "kind": "email",
  "email": "user@gmial.com",
  "domain": "gmial.com",
  "status": "ok",
  "charged": true,
  "verdict": "risky",
  "deliverabilityScore": 0,
  "syntaxValid": true,
  "mxRecords": [],
  "hasMx": false,
  "mxFallbackA": true,
  "provider": "Implicit MX (A/AAAA)",
  "spf": {
    "present": false,
    "record": null,
    "policy": null
  },
  "dmarc": {
    "present": false,
    "record": null,
    "policy": null
  },
  "isDisposable": false,
  "isRoleAccount": false,
  "isFreeProvider": false,
  "typoSuggestion": "gmail.com",
  "reasons": [
    "No MX; falls back to A/AAAA (implicit MX)",
    "No SPF record",
    "... 2 more"
  ],
  "error": null,
  "checkedAt": "2026-12-24T18:30:48Z"
}
```

Default sample results from the same run: `google.com` -> `deliverable` (100), `test@mailinator.com` -> `disposable` (5), `hello@example.com` -> `undeliverable` (20, Null MX), `user@gmial.com` -> `risky` (0, typo suggestion `gmail.com`).

**How to read the output**

| Field | Meaning |
|---|---|
| `verdict` | `deliverable`, `risky`, `undeliverable` or `disposable` |
| `deliverabilityScore` | Composite 0-100 score |
| `mxRecords`, `hasMx`, `mxFallbackA` | MX answers; `mxFallbackA: true` means no MX but an A/AAAA record exists (implicit MX) |
| `provider` | Detected mail provider (Google Workspace, Microsoft 365, ...) |
| `spf`, `dmarc` | Record presence and policy |
| `isDisposable`, `isRoleAccount`, `isFreeProvider` | Risk flags |
| `typoSuggestion` | Suggested correction for likely domain typos |
| `reasons` | Human-readable explanation of the verdict |
| `charged` | `false` for malformed or failed checks, which are not billed |

**Try it free, then scale**
- Free browser check: [Email Deliverability Checker](https://kentsmallt.github.io/devsecops-kits/tools/email-deliverability-checker.html)
- Enrich company websites with tech stack, pricing and contact links: [Website Tech & Contact Extractor](https://apify.com/0xnut6/apify-website-tech-contact-extractor)

## Claude Desktop & Cursor MCP Integration (`actors-mcp-server`)

Connect Apify's official MCP server in **Claude Desktop** or **Cursor** (`mcp.json`):

```json
{
  "mcpServers": {
    "apify": {
      "command": "npx",
      "args": ["-y", "@apify/actors-mcp-server", "--actors", "0xnut6/apify-email-mx-verifier"],
      "env": { "APIFY_TOKEN": "<YOUR_APIFY_TOKEN>" }
    }
  }
}
```

Then invoke tool `0xnut6/apify-email-mx-verifier` with JSON input:

```json
{ "emails": ["hello@example.com", "test@mailinator.com"], "domains": ["google.com"], "maxConcurrency": 10, "dnsTimeoutSeconds": 5 }
```

## Edge Cases, Timeouts & Rate-Limit Behavior

- **Zero-SMTP / Zero-Blacklist Design**: Performs DNS-only checks (MX, TXT/SPF, DMARC) and local disposable/typo dictionaries—never opens SMTP port 25, so it cannot trigger IP blacklists or catch-all tar-pits.
- **DNS timeouts & NXDOMAIN**: Enforces `dnsTimeoutSeconds` per lookup; transient DNS timeouts return `status: "unknown"` with explicit error detail rather than crashing the batch.
- **Concurrency & deduplication**: Controlled via `maxConcurrency`; duplicate emails/domains in the same run reuse cached domain DNS lookups to minimize upstream resolver load.
