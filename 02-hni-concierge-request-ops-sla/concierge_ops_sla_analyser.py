"""HNI concierge request operations and SLA analyser.
All data is SIMULATED with a fixed seed. No real Ziwy, member or vendor data.
Models request mix, priority SLA clocks, first response, resolution, vendor
handoffs, rework and CSAT, then tests a triage-and-owner scenario.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261224
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)

CATS = {  # share, resolution median hours, SLA hours, vendor handoff probability
    "travel":        (0.26, 20, 48, 0.70),
    "dining":        (0.20, 8, 24, 0.55),
    "events_tickets":(0.14, 15, 48, 0.65),
    "gifting":       (0.12, 18, 48, 0.60),
    "home_services": (0.12, 28, 72, 0.75),
    "rewards_help":  (0.16, 10, 24, 0.25),
}
N = 8000
cats = list(CATS)
cat = rng.choice(cats, size=N, p=[CATS[c][0] for c in cats])
tier = rng.choice(["HNI", "NRI", "premium"], size=N, p=[0.45, 0.30, 0.25])
channel = rng.choice(["app", "whatsapp", "call", "email"], size=N, p=[0.40, 0.35, 0.15, 0.10])
priority = rng.choice(["urgent", "standard", "planned"], size=N, p=[0.22, 0.53, 0.25])
sla = np.array([CATS[c][2] for c in cat], dtype=float)
sla = np.where(priority == "urgent", sla * 0.65, np.where(priority == "planned", sla * 1.5, sla))
median = np.array([CATS[c][1] for c in cat], dtype=float)
# NRI requests wait on time-zone/vendor windows; urgent queue-jumping helps less than expected
tz_delay = np.where(tier == "NRI", rng.lognormal(np.log(3.5), 0.7, N), 0)
vendor = rng.random(N) < np.array([CATS[c][3] for c in cat])
vendor_delay = np.where(vendor, rng.lognormal(np.log(6), 0.8, N), 0)
resolution = rng.lognormal(np.log(median), 0.65) * np.where(priority == "urgent", 0.8, 1.0) + tz_delay + vendor_delay
first_response_min = rng.lognormal(np.log(38), 0.9, N) * np.where(channel == "email", 3.2, 1.0) * np.where(priority == "urgent", 0.55, 1.0)
rework = rng.random(N) < np.where(vendor, 0.14, 0.06)
breach = resolution > sla
csat = np.clip(4.75 - breach * 0.85 - rework * 0.55 - np.maximum(first_response_min - 60, 0) / 900
               + rng.normal(0, 0.32, N), 1, 5)

df = pd.DataFrame({"request_id": range(N), "category": cat, "member_tier": tier, "channel": channel,
                   "priority": priority, "sla_hours": sla, "first_response_min": first_response_min.round(1),
                   "resolution_hours": resolution.round(2), "vendor_handoff": vendor,
                   "rework": rework, "sla_breach": breach, "csat": csat.round(2)})
# Scenario: named owner + vendor SLA clock + NRI time-zone triage window cuts
# vendor/NRI delay by 45% and rework by a third, applied only where those apply.
scenario_resolution = resolution - 0.45 * (tz_delay + vendor_delay)
scenario_breach = scenario_resolution > sla
scenario_rework = rework & (rng.random(N) > 1 / 3)

by_cat = df.groupby("category").agg(requests=("request_id", "size"), breach_rate=("sla_breach", "mean"),
    median_resolution_h=("resolution_hours", "median"), median_first_response_min=("first_response_min", "median"),
    rework_rate=("rework", "mean"), csat=("csat", "mean")).round(3).sort_values("breach_rate", ascending=False)
by_tier = df.groupby("member_tier").agg(requests=("request_id", "size"), breach_rate=("sla_breach", "mean"),
    median_resolution_h=("resolution_hours", "median"), csat=("csat", "mean")).round(3)
by_channel = df.groupby("channel").agg(requests=("request_id", "size"),
    median_first_response_min=("first_response_min", "median"), breach_rate=("sla_breach", "mean")).round(3)

metrics = {
    "data": "SIMULATED, fixed seed 20261224", "requests": N,
    "overall_breach_rate_pct": round(float(breach.mean() * 100), 2),
    "scenario_breach_rate_pct": round(float(scenario_breach.mean() * 100), 2),
    "breaches_avoided_scenario": int(breach.sum() - scenario_breach.sum()),
    "worst_category": by_cat.index[0], "worst_category_breach_pct": round(float(by_cat.breach_rate.iloc[0] * 100), 2),
    "nri_breach_pct": round(float(by_tier.loc["NRI", "breach_rate"] * 100), 2),
    "hni_breach_pct": round(float(by_tier.loc["HNI", "breach_rate"] * 100), 2),
    "median_first_response_min": round(float(np.median(first_response_min)), 1),
    "email_median_first_response_min": float(by_channel.loc["email", "median_first_response_min"]),
    "vendor_handoff_share_pct": round(float(vendor.mean() * 100), 2),
    "rework_rate_pct": round(float(rework.mean() * 100), 2),
    "scenario_rework_rate_pct": round(float(scenario_rework.mean() * 100), 2),
    "csat_breached": round(float(df.loc[df.sla_breach, "csat"].mean()), 2),
    "csat_met_sla": round(float(df.loc[~df.sla_breach, "csat"].mean()), 2),
    "urgent_breach_pct": round(float(df.loc[df.priority == "urgent", "sla_breach"].mean() * 100), 2),
}
df.to_csv(OUT / "simulated_requests.csv", index=False)
by_cat.to_csv(OUT / "simulated_sla_by_category.csv")
by_tier.to_csv(OUT / "simulated_sla_by_member_tier.csv")
by_channel.to_csv(OUT / "simulated_first_response_by_channel.csv")
(OUT / "simulated_metrics.json").write_text(json.dumps(metrics, indent=2))
(OUT / "findings.md").write_text(
    "# Findings (simulated data, fixed seed 20261224)\n\n"
    f"- {N:,} simulated concierge requests; overall SLA breach {metrics['overall_breach_rate_pct']}%, "
    f"worst in {metrics['worst_category']} at {metrics['worst_category_breach_pct']}%.\n"
    f"- NRI members breach at {metrics['nri_breach_pct']}% vs HNI {metrics['hni_breach_pct']}%, driven in the model by time-zone and vendor delays.\n"
    f"- Median first response {metrics['median_first_response_min']} minutes overall but "
    f"{metrics['email_median_first_response_min']} minutes on email; vendor handoffs cover {metrics['vendor_handoff_share_pct']}% of requests and rework is {metrics['rework_rate_pct']}%.\n"
    f"- CSAT is {metrics['csat_met_sla']} when SLA is met vs {metrics['csat_breached']} when breached.\n"
    f"- Scenario (named owner, vendor SLA clock, NRI triage window): breach falls to "
    f"{metrics['scenario_breach_rate_pct']}%, avoiding {metrics['breaches_avoided_scenario']:,} breaches per {N:,} requests, "
    f"rework to {metrics['scenario_rework_rate_pct']}%.\n")
print(json.dumps(metrics, indent=2)); print(by_cat); print(by_tier)
