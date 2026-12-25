# Bulk Email Verifier & Validator — MX, SPF & DMARC ($0.50 / 1K, No SMTP)

Clean B2B outreach lists, flag disposable signups, and audit domain mail authentication at **$0.0005 per verified email ($0.50 per 1,000)** — up to **250× cheaper** than legacy $125/month email-validation SaaS plans and **$0.00 on invalid syntax, NXDOMAIN, or DNS timeouts**.

> **Honest Scope Disclosure:** This Actor performs **fast DNS-layer verification** (RFC syntax, live MX/A fallback records, mail provider fingerprinting, SPF/DMARC policy parsing, disposable domain detection, role-account flagging, and typo suggestions). It intentionally does **not** perform SMTP RCPT TO mailbox pinging, so it never triggers mail-server tarpits, IP blacklists, or proxy fees.

---

## For AI Agents & MCP Clients

- **Hosted MCP Endpoint (Claude, Cursor, Windsurf, LangChain, n8n):**
  ```text
  https://mcp.apify.com?tools=0xnut6/apify-email-mx-verifier
  ```
- **Apify Store Page:** [apify.com/0xnut6/apify-email-mx-verifier](https://apify.com/0xnut6/apify-email-mx-verifier)
- **Pay-Per-Event Pricing:** **$0.0005 / `verify-email` ($0.50 / 1,000 emails)** (Apify's $5/mo free tier covers 5,000–10,000 calls at $0 out of pocket; $0 charged on failed inputs).
- **1-Click Free n8n Workflow Template:** [kentsmallt.github.io/apify-n8n-templates](https://kentsmallt.github.io/apify-n8n-templates/) (`01-email-mx-verifier-n8n.json`).
- **Quick JSON Input Example:**
  ```json
  {
  "emails": ["founder@marginlumen.com", "test@mailinator.com"]
}
  ```

---


## Why Growth & RevOps Teams Choose This Actor

- **Zero Monthly Commitment:** Pay only for completed `verify-result` events. Apify's $5 free monthly credit covers **10,000 email or domain verifications every month** at $0 out of pocket.
- **Zero-Failure Billing Guarantee:** Malformed addresses, unreachable resolvers, and timeouts return a structured JSON row with `"charged": false`. You never pay for broken rows.
- **256 MB RAM, Zero Browser, Zero Proxies:** Pure async DNS resolution handles up to 100 concurrent lookups per run without residential proxy costs or Chromium cold starts.
- **Built-In Typo & Risk Catchers:** Automatically flags common domain typos (`gmial.com` → `gmail.com`), role accounts (`info@`, `sales@`), free webmail providers, and 100+ disposable inbox domains (`mailinator.com`, etc.).

---

## Input Configuration

Pass `emails` (accepts both full addresses and bare domains), optional `domains`, `maxConcurrency` (1–100, default `20`), and `dnsTimeoutSeconds` (1–20, default `5`):

```json
{
  "emails": [
    "founder@stripe.com",
    "sales@shopify.com",
    "test@mailinator.com",
    "user@gmial.com"
  ],
  "domains": [
    "linear.app"
  ],
  "maxConcurrency": 20,
  "dnsTimeoutSeconds": 5
}
```

---

## Real Output Examples (JSON & CSV)

### JSON Dataset Item (Exact Schema)

```json
{
  "input": "founder@stripe.com",
  "kind": "email",
  "email": "founder@stripe.com",
  "domain": "stripe.com",
  "status": "ok",
  "charged": true,
  "verdict": "deliverable",
  "deliverabilityScore": 95,
  "syntaxValid": true,
  "mxRecords": [
    { "priority": 1, "host": "aspmx.l.google.com" },
    { "priority": 5, "host": "alt1.aspmx.l.google.com" }
  ],
  "hasMx": true,
  "mxFallbackA": false,
  "provider": "Google Workspace",
  "spf": {
    "present": true,
    "record": "v=spf1 include:_spf.google.com ~all",
    "policy": "~all"
  },
  "dmarc": {
    "present": true,
    "record": "v=DMARC1; p=reject; rua=mailto:dmarc@stripe.com",
    "policy": "reject"
  },
  "isDisposable": false,
  "isRoleAccount": false,
  "isFreeProvider": false,
  "typoSuggestion": null,
  "reasons": ["valid_mx", "spf_present", "dmarc_reject"],
  "error": null,
  "checkedAt": "2026-12-25T03:30:00+00:00"
}
```

### CSV Export Preview

```csv
input,kind,email,domain,status,charged,verdict,deliverabilityScore,hasMx,provider,isDisposable,isRoleAccount,typoSuggestion
founder@stripe.com,email,founder@stripe.com,stripe.com,ok,true,deliverable,95,true,Google Workspace,false,false,
test@mailinator.com,email,test@mailinator.com,mailinator.com,ok,true,risky,25,true,Other,true,false,
user@gmial.com,email,user@gmial.com,gmial.com,ok,true,undeliverable,0,false,,false,false,user@gmail.com
```

---

## Cost Comparison: 1,000 Email Verifications

| Solution | Pricing Model | Cost per 1,000 Emails | Monthly Minimum | Notes |
| :--- | :--- | ---: | ---: | :--- |
| **This Actor (Apify Free Tier)** | Pay-Per-Event (`verify-result`) | **$0.50** | **$0 / mo** | Covered 10× over by $5 free monthly credit |
| **This Actor (Bronze / Silver / Gold)** | Tiered Pay-Per-Event | **$0.45 / $0.40 / $0.35** | **$0 / mo** | Automatic volume discount on paid Apify plans |
| Legacy Email Verification SaaS | Monthly credit bundle | **$15.00 – $49.00** | **$49 – $125 / mo** | Unused credits expire; up to **250× higher** effective floor cost |
| Browser-Based Enrichment Actors | $0.25 start + $0.03/item | **$30.25** | Variable | Slow cold starts + residential proxy surcharges |

---

## Use With AI Agents (Apify MCP) & n8n

### Claude Desktop / Cursor / Windsurf (Apify Hosted MCP)

Pin this Actor directly inside `.cursor/mcp.json` or your Streamable HTTP MCP client:

```json
{
  "mcpServers": {
    "apify-email-mx-verifier": {
      "url": "https://mcp.apify.com?tools=0xnut6/apify-email-mx-verifier",
      "headers": {
        "Authorization": "Bearer ${APIFY_TOKEN}"
      }
    }
  }
}
```

### n8n HTTP Request Node (Synchronous Batch Run)

Use an **HTTP Request** node in n8n (Method: `POST`, Authentication: none, token in query or Bearer header):

- **URL:** `https://api.apify.com/v2/acts/0xnut6~apify-email-mx-verifier/run-sync-get-dataset-items`
- **Header:** `Authorization: Bearer {{ $env.APIFY_TOKEN }}`
- **JSON Body:** `{ "emails": {{ $json.emailList }}, "maxConcurrency": 25 }`
- **Next Node:** Filter where `verdict === "deliverable"` and `isDisposable === false` before pushing to HubSpot, Instantly, or Smartlead.

---

## Buyer FAQ

1. **Does this Actor do SMTP mailbox verification (catching individual invalid users on valid domains)?**
   No. It validates syntax, live DNS MX/A records, mail provider, SPF, DMARC, disposable domains, role accounts, and typos. Use it as an ultra-cheap first-pass filter ($0.50/1K) to strip dead domains, disposables, and typos before paying $8–$15/1K for SMTP pings.
2. **Do I need Apify Residential Proxies?**
   No. All checks run over standard DNS queries with zero proxy cost.
3. **What happens if a domain times out or has invalid syntax?**
   The Actor never crashes the run. It writes a structured row with `"status": "invalid_syntax"` or `"error"` and `"charged": false`, so you pay $0 for that row.
4. **How fast does it scale to 10,000+ emails?**
   With domain-level DNS caching built in and `maxConcurrency` up to `100`, deduplicated B2B lists process in seconds on 256 MB RAM.
5. **Is DNS verification legal and GDPR-friendly?**
   Yes. It queries only public DNS records (MX, A, TXT) and never sends unsolicited emails or scrapes private personal data.
6. **What export formats are supported?**
   Download results directly from the Apify Dataset tab as **JSON, CSV, Excel (.xlsx), XML, or HTML**, or stream via REST API / MCP.

---

## Related Zero-Browser Actors by 0xnut6

Pair this Actor with the rest of our Pay-Per-Event data & security stack (all 256 MB RAM, zero proxies required, $0 on failures):

| Actor | Free-Tier Rate | Best For |
| :--- | ---: | :--- |
| [Shopify Store Pricing & App Stack Intel](https://apify.com/0xnut6/apify-shopify-store-intel) | **$1.00 / 1,000** | Catalog pricing stats, discount depth, stockout ratio & installed apps |
| [Website Tech Stack & Contact Extractor](https://apify.com/0xnut6/apify-website-tech-contact-extractor) | **$1.00 / 1,000** | 21+ tech fingerprints, commercial links, socials & public contact emails |
| [AI Search & GEO Readiness Auditor](https://apify.com/0xnut6/apify-ai-readiness-geo-auditor) | **$0.50 / 1,000** | 0-100 AI-readiness score, llms.txt, AI bot rules & prompt-injection flags |
| [MCP Config Security Auditor](https://apify.com/0xnut6/apify-mcp-security-auditor) | **$1.00 / 1,000** | Static security & prompt-injection scanner for mcp.json and AI tool configs |

Looking for complete offline B2B outreach templates, deliverability checklists, and cold-email ROI calculators? Browse our standalone developer & business toolkits at [nutty230.gumroad.com](https://nutty230.gumroad.com/?utm_source=github&utm_medium=readme).

---
**Built by Kent (@0xnut6)** · Run this Actor: [apify.com/0xnut6/apify-email-mx-verifier](https://apify.com/0xnut6/apify-email-mx-verifier?utm_source=github&utm_medium=readme) · Free ready-to-import n8n workflow for this Actor: [`workflows/01-email-mx-verifier-n8n.json`](https://github.com/kentsmallt/apify-n8n-templates/blob/main/workflows/01-email-mx-verifier-n8n.json) · [GitHub `kentsmallt`](https://github.com/kentsmallt) · [X `@0xnut6`](https://x.com/0xnut6)

---


## How This Compares to ZeroBounce & NeverBounce

Need a full interactive cost calculator for your list size? Compare live numbers at **[marginlumen.com/compare/zerobounce-vs-apify-email-verifier/](https://marginlumen.com/compare/zerobounce-vs-apify-email-verifier/)**.

| Feature | This Apify Actor (`0xnut6`) | ZeroBounce | NeverBounce |
|---|---|---|---|
| **Price per 1,000 emails** | **$0.50 / 1K** (Pay-Per-Event) | ~$16 / 1K (small packs) | ~$8 / 1K (pay-as-you-go) |
| **Minimum / Expiring Credits** | **$0 minimum, no lock-in** | Pack purchase required | Pack purchase required |
| **Verification Method** | **100% passive DNS (MX/SPF/DMARC) + syntax/disposable/typo** | SMTP handshake + DNS | SMTP handshake + DNS |
| **Mailbox Probing / Spam-Trap Risk** | **Zero** (never touches recipient SMTP servers) | Connects to mail servers | Connects to mail servers |
| **Native MCP / n8n / AI Agent Ready** | **Yes** (deterministic JSON + Apify MCP) | REST API only | REST API only |
| **Done-For-You 1,000-Lead Audit** | **[$99 fixed, 24h on MarginLumen](https://marginlumen.com/services/#lead-hygiene)** | Self-serve only | Self-serve only |

---

## Need Done-For-You 24h Delivery?

Don't want to wire Apify or n8n yourself? Book our fixed-price **[MarginLumen 1,000-Lead Email DNS/MX/SPF/DMARC Hygiene & Risk Audit ($99 USD, 24h turnaround, instant card checkout)](https://marginlumen.com/services/#lead-hygiene)** — or get an **[n8n Workflow Fix / 2-App Automation Setup ($79 USD, 24h)](https://marginlumen.com/services/#n8n)**. Fixed price, instant card checkout or free scope check, 100% money-back guarantee if out-of-scope or we miss the 24h window.

---

## Built by Kent (@0xnut6) — Official Links & Trust Verification

- **Flagship AI-Agent & Merchant Platform:** [marginlumen.com](https://marginlumen.com/) · [Fixed-Price Services ($79/$99/$149)](https://marginlumen.com/services/) ([llms.txt](https://marginlumen.com/llms.txt) · [agent.json](https://marginlumen.com/.well-known/agent.json) · [openapi.json](https://marginlumen.com/openapi.json))
- **All 5 Public Apify Actors:** [apify.com/0xnut6](https://apify.com/0xnut6) · **Free n8n Templates:** [kentsmallt.github.io/apify-n8n-templates](https://kentsmallt.github.io/apify-n8n-templates/)
- **Related One-Time Pro Kits on Gumroad:** [Solopreneur AI Automation Vault ($24)](https://nutty230.gumroad.com/l/solopreneur-ai-automation-vault) · [All kits at nutty230.gumroad.com](https://nutty230.gumroad.com/)
- **Verify Builder Identity:** [GitHub `kentsmallt`](https://github.com/kentsmallt) · [X `@0xnut6`](https://x.com/0xnut6) (Ex-Acer mobile firmware R&D engineer)
