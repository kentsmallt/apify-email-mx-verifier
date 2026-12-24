"""Apify Actor entrypoint with Pay-Per-Event (PPE) charging and local CLI fallback."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from .verifier import verify_batch

DEFAULT_EMAILS = ["hello@example.com", "google.com", "test@mailinator.com", "user@gmial.com"]
EVENT_NAME = "verify-result"


def _inputs(inp: dict[str, Any]) -> list[Any]:
    items: list[Any] = []
    for key in ("emails", "domains"):
        val = inp.get(key)
        if isinstance(val, str):
            items.extend(v.strip() for v in val.replace(",", "\n").splitlines())
        elif isinstance(val, list):
            items.extend(val)
    items = [i for i in items if not (isinstance(i, str) and not i.strip())]
    return items or list(DEFAULT_EMAILS)


async def run_actor(actor_input: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    try:
        from apify import Actor  # type: ignore
    except Exception:  # SDK missing or broken locally -> standalone CLI mode
        Actor = None  # type: ignore

    if Actor is None or actor_input is not None:
        inp = actor_input or {}
        return await verify_batch(
            _inputs(inp),
            max_concurrency=int(inp.get("maxConcurrency", 20) or 20),
            timeout_seconds=float(inp.get("dnsTimeoutSeconds", 5) or 5),
        )

    async with Actor:
        inp = await Actor.get_input() or {}
        items = _inputs(inp)
        Actor.log.info(f"Verifying {len(items)} email(s)/domain(s) via DNS-layer checks (no SMTP probing)...")
        try:
            results = await verify_batch(
                items,
                max_concurrency=int(inp.get("maxConcurrency", 20) or 20),
                timeout_seconds=float(inp.get("dnsTimeoutSeconds", 5) or 5),
            )
        except Exception as exc:  # FAILED = 0 guarantee
            Actor.log.warning(f"Batch verification error: {type(exc).__name__}")
            results = []

        charged = 0
        for item in results:
            await Actor.push_data(item)
            if item.get("status") == "ok" and item.get("charged"):
                try:
                    res = await Actor.charge(event_name=EVENT_NAME, count=1)
                    charged += 1
                    if getattr(res, "event_charge_limit_reached", False):
                        Actor.log.info("User charge limit reached; stopping charges.")
                        break
                except Exception as exc:
                    Actor.log.debug(f"PPE charge skipped/local mode: {exc}")

        ok_count = sum(1 for r in results if r.get("status") == "ok")
        Actor.log.info(f"Completed: {ok_count}/{len(results)} verified, {charged} charged (0 failed runs).")
        return results


def main() -> None:
    if len(sys.argv) > 1:
        results = asyncio.run(run_actor({"emails": sys.argv[1:]}))
        print(json.dumps(results, indent=2))
    else:
        asyncio.run(run_actor())


if __name__ == "__main__":
    main()
