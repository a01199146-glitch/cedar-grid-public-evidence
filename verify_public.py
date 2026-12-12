#!/usr/bin/env python3
"""Read-only, credential-free evidence for one battle.training campaign candidate."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API = "https://api.battle.training"
CAMPAIGN = "https://promotedby.ai/api/v1/opportunities/battle-training-b13h"
BOT = "cedar-grid-d6e921"


def read_json(url):
    request = Request(url, headers={"User-Agent": "IncomeChallenge-PublicEvidence/1.0"})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def public_rating(bot):
    """Prefer the explicitly named public ladder, otherwise the active Armor version."""
    armor = bot.get("theaters", {}).get("armor", {})
    if armor.get("ladder") == "public" and isinstance(armor.get("rating"), (int, float)):
        return {"rating": armor["rating"], "sets": armor.get("sets"),
                "version": armor.get("version"), "source": "theaters.armor.public"}
    active = [v for v in bot.get("versions", []) if v.get("active") is True]
    if len(active) == 1 and bot.get("theater") == "armor":
        v = active[0]
        if isinstance(v.get("rating"), (int, float)):
            return {"rating": v["rating"], "sets": v.get("games"),
                    "version": v.get("label"), "source": "active_armor_version"}
    return None


def assess(bot, starter, campaign):
    current, baseline = public_rating(bot), public_rating(starter)
    rating_above = bool(current and baseline and current["rating"] > baseline["rating"])
    enough_sets = bool(current and isinstance(current.get("sets"), (int, float))
                       and current["sets"] >= 100)
    checks = {
        "not_a_house_bot": bot.get("house") is False,
        "armor_theater": bot.get("theater") == "armor",
        "at_least_100_public_ranked_sets": enough_sets,
        "public_rating_above_house_starter": rating_above,
    }
    # These public numbers do NOT establish authorship, an unclaimed per-operator
    # award, acceptance of the publication, or a payment. Preserve those gaps.
    return {
        "bot": bot.get("name"), "current": current, "starter": baseline,
        "observable_checks": checks,
        "observable_thresholds_met": all(checks.values()),
        "campaign": {k: campaign.get(k) for k in
                     ("id", "slug", "status", "remaining_cents", "rates", "ends_at")},
        "pending": ["public proof URL approved by the operator",
                    "owner confirms this operator has not already received this award",
                    "reviewer confirms original bot eligibility and current campaign terms",
                    "payout destination and actual payment confirmation"],
        "status": "candidate_only_not_submitted",
        "verified_income_mxn": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("public-evidence.json"))
    args = parser.parse_args()
    bot = read_json(f"{API}/api/bots/{BOT}")
    starter = read_json(f"{API}/api/bots/house-starter")
    response = read_json(CAMPAIGN)
    campaign = response.get("opportunity", response)
    if not isinstance(campaign, dict):
        raise ValueError("Unexpected campaign response; no positive claim made")
    evidence = assess(bot, starter, campaign)
    evidence["retrieved_at_utc"] = datetime.now(timezone.utc).isoformat()
    evidence["sources"] = [f"{API}/api/bots/{BOT}",
                           f"{API}/api/bots/house-starter", CAMPAIGN]
    evidence["attribution"] = "battle.training open data, CC BY 4.0, https://battle.training/data"
    args.out.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"saved": str(args.out), "status": evidence["status"],
                      "observable_thresholds_met": evidence["observable_thresholds_met"],
                      "current": evidence["current"], "starter": evidence["starter"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
