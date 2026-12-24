import asyncio
import json
import os
from pathlib import Path

import pytest

from src import main as actor_main
from src.disposable_domains import DISPOSABLE_DOMAINS
from src.verifier import (
    check_syntax,
    classify_provider,
    is_disposable,
    is_role_account,
    suggest_typo_domain,
    verify_batch,
    verify_one,
)

ROOT = Path(__file__).resolve().parents[1]
LIVE = os.environ.get("SKIP_LIVE_DNS") != "1"


class FakeLookup:
    """Deterministic offline DNS double."""

    def __init__(self, table):
        self.table = table

    async def query(self, name, rtype):
        return self.table.get((name, rtype), {"status": "noanswer", "records": []})


def mx(*hosts):
    return {"status": "ok", "records": [{"priority": 10 * (i + 1), "host": h} for i, h in enumerate(hosts)]}


GOOD = {
    ("good.com", "MX"): mx("aspmx.l.google.com", "alt1.aspmx.l.google.com"),
    ("good.com", "TXT"): {"status": "ok", "records": ["v=spf1 include:_spf.google.com ~all"]},
    ("_dmarc.good.com", "TXT"): {"status": "ok", "records": ["v=DMARC1; p=reject;"]},
}


# ---------- syntax ----------
@pytest.mark.parametrize("value", ["jane@example.com", "first.last+tag@sub.example.co.uk", "o'brien@example.com"])
def test_syntax_valid_emails(value):
    r = check_syntax(value)
    assert r["valid"] and r["kind"] == "email"


def test_syntax_accepts_bare_domain():
    r = check_syntax("Example.COM")
    assert r["valid"] and r["kind"] == "domain" and r["domain"] == "example.com"


@pytest.mark.parametrize("value", ["", "   ", "plainaddress", "@missing.local", "two@@at.com", "a b@example.com",
                                   ".leading@example.com", "trailing.@example.com", "user@-bad.com", "user@nodot",
                                   "user@[127.0.0.1]", "user@example.c", None, 42, "x" * 330 + "@a.com"])
def test_syntax_rejects_malformed(value):
    assert not check_syntax(value)["valid"]


# ---------- disposable / role / typo ----------
def test_disposable_list_has_150_plus_and_detects_subdomains():
    assert len(DISPOSABLE_DOMAINS) >= 150
    assert is_disposable("mailinator.com")
    assert is_disposable("foo.bar.mailinator.com")
    assert is_disposable("yopmail.com")
    assert not is_disposable("gmail.com")
    assert not is_disposable("notmailinator.com.example.org")


@pytest.mark.parametrize("local,expected", [("info", True), ("Admin", True), ("noreply", True), ("no-reply", True),
                                            ("support+eu", True), ("jane.doe", False), (None, False)])
def test_role_accounts(local, expected):
    assert is_role_account(local) is expected


@pytest.mark.parametrize("domain,suggestion", [("gmial.com", "gmail.com"), ("gmai.com", "gmail.com"),
                                               ("yaho.com", "yahoo.com"), ("hotmial.com", "hotmail.com"),
                                               ("gmail.con", "gmail.com"), ("outlok.com", "outlook.com"),
                                               ("gmail.com", None), ("example.com", None), ("good.com", None)])
def test_typo_suggestions(domain, suggestion):
    assert suggest_typo_domain(domain) == suggestion


@pytest.mark.parametrize("hosts,provider", [
    (["aspmx.l.google.com"], "Google Workspace"),
    (["company-com.mail.protection.outlook.com"], "Microsoft 365"),
    (["mail.protonmail.ch"], "Proton Mail"),
    (["route1.mx.cloudflare.net"], "Cloudflare Email Routing"),
    (["mx.zoho.com"], "Zoho Mail"),
    (["mail.company.com"], "Custom / Self-hosted"),
    ([], "None"),
])
def test_provider_classification(hosts, provider):
    assert classify_provider(hosts) == provider


# ---------- mocked DNS verdicts ----------
def test_mock_deliverable():
    row = asyncio.run(verify_one("jane@good.com", FakeLookup(GOOD)))
    assert row["status"] == "ok" and row["charged"] is True
    assert row["verdict"] == "deliverable"
    assert row["provider"] == "Google Workspace"
    assert row["spf"]["policy"] == "~all" and row["dmarc"]["policy"] == "reject"
    assert row["deliverabilityScore"] >= 90


def test_mock_role_is_risky_and_disposable_and_typo():
    assert asyncio.run(verify_one("info@good.com", FakeLookup(GOOD)))["verdict"] == "risky"
    disp = dict(GOOD)
    for k in list(GOOD):
        disp[(k[0].replace("good.com", "mailinator.com"), k[1])] = GOOD[k]
    assert asyncio.run(verify_one("x@mailinator.com", FakeLookup(disp)))["verdict"] == "disposable"
    typo = asyncio.run(verify_one("x@gmial.com", FakeLookup({("gmial.com", "MX"): mx("mail.gmial.com")})))
    assert typo["typoSuggestion"] == "gmail.com" and typo["verdict"] == "risky"


def test_mock_null_mx_and_implicit_mx():
    table = {("nomail.com", "MX"): {"status": "null_mx", "records": [{"priority": 0, "host": ""}]}}  # RFC 7505
    assert asyncio.run(verify_one("a@nomail.com", FakeLookup(table)))["verdict"] == "undeliverable"
    table = {("implicit.com", "A"): {"status": "ok", "records": ["1.2.3.4"]}}
    row = asyncio.run(verify_one("a@implicit.com", FakeLookup(table)))
    assert row["mxFallbackA"] is True and row["verdict"] == "risky"


# ---------- FAILED = 0 guarantee ----------
def test_failed_zero_malformed_nxdomain_timeout_never_charged():
    table = {
        ("doesnotexist.invalid", "MX"): {"status": "nxdomain", "records": []},
        ("slow.com", "MX"): {"status": "timeout", "records": []},
    }
    rows = asyncio.run(verify_batch(["not-an-email", "", None, "a@doesnotexist.invalid", "b@slow.com", 7],
                                    lookup=FakeLookup(table)))
    assert len(rows) == 6
    for r in rows:
        assert r["charged"] is False
        json.dumps(r)
    assert rows[3]["status"] == "nxdomain" and rows[3]["verdict"] == "undeliverable"
    assert rows[4]["status"] == "dns_timeout"


def test_exception_inside_lookup_is_contained():
    class Boom:
        async def query(self, name, rtype):
            raise RuntimeError("boom")

    row = asyncio.run(verify_one("a@good.com", Boom()))
    assert row["charged"] is False and row["status"] == "error"


# ---------- actor config ----------
def test_input_schema_zero_config():
    schema = json.loads((ROOT / ".actor" / "input_schema.json").read_text())
    assert schema["required"] == []
    for name, prop in schema["properties"].items():
        assert "prefill" in prop and "default" in prop, name
    ppe = json.loads((ROOT / ".actor" / "pay_per_event.json").read_text())
    assert ppe["verify-result"]["eventPriceUsd"] == 0.0005
    json.loads((ROOT / ".actor" / "dataset_schema.json").read_text())


def test_default_inputs_used_for_empty_input():
    assert actor_main._inputs({}) == actor_main.DEFAULT_EMAILS
    assert actor_main._inputs({"emails": ["a@b.com"], "domains": "c.com, d.com"}) == ["a@b.com", "c.com", "d.com"]


# ---------- live DNS ----------
@pytest.mark.skipif(not LIVE, reason="live DNS disabled")
def test_live_dns_public_domains():
    rows = asyncio.run(verify_batch(["hello@example.com", "google.com", "test@mailinator.com"]))
    by = {r["input"]: r for r in rows}
    ex = by["hello@example.com"]
    assert ex["status"] == "ok"  # example.com publishes an RFC 7505 Null MX -> undeliverable
    assert ex["verdict"] == "undeliverable"
    g = by["google.com"]
    assert g["status"] == "ok" and g["hasMx"] and g["provider"] == "Google Workspace"
    assert by["test@mailinator.com"]["verdict"] == "disposable"
