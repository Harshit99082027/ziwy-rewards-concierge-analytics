"""Rewards points expiry and leakage monitor.
All data is SIMULATED with a fixed seed. No real Ziwy, bank or member data.
Models member point balances by expiry bucket and tier, expected breakage
(points expiring unused) and a targeted nudge/redemption-concierge scenario.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261225
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)

N = 4000
tier = rng.choice(["HNI", "NRI", "premium"], size=N, p=[0.42, 0.30, 0.28])
tier_median_pts = {"HNI": 48000, "NRI": 36000, "premium": 20000}
balance = rng.lognormal(np.log([tier_median_pts[t] for t in tier]), 0.85).round(0)
point_value = rng.choice([0.35, 0.50, 0.65, 0.90], size=N, p=[0.25, 0.35, 0.25, 0.15])  # Rs per point, illustrative
# Share of balance expiring within 90 days; dormant members carry more near-expiry points
dormant = rng.random(N) < np.where(tier == "NRI", 0.34, 0.24)
expiry_share_90 = np.clip(rng.beta(1.2, 9.0, N) * np.where(dormant, 1.45, 1.0), 0, 0.95)
expiring_90 = (balance * expiry_share_90).round(0)
expiring_30 = (expiring_90 * rng.beta(3, 4, N)).round(0)
# Baseline redemption probability before expiry: lower for dormant and small balances
p_redeem = np.clip(0.82 - dormant * 0.34 + np.where(balance > 100000, 0.08, 0)
                   - np.where(expiring_90 < 5000, 0.18, 0), 0.05, 0.95)
expected_breakage_pts = expiring_90 * (1 - p_redeem)
# Scenario: expiry alert at 60/30/7 days plus assisted redemption lifts
# redemption probability, most for dormant members with meaningful balances.
p_scenario = np.clip(p_redeem + np.where(dormant, 0.16, 0.06) + np.where(expiring_90 >= 20000, 0.04, 0), 0, 0.97)
scenario_breakage_pts = expiring_90 * (1 - p_scenario)

df = pd.DataFrame({"member_id": range(N), "member_tier": tier, "dormant": dormant,
                   "points_balance": balance, "point_value_inr": point_value,
                   "expiring_30d_pts": expiring_30, "expiring_90d_pts": expiring_90,
                   "p_redeem_baseline": p_redeem.round(3),
                   "expected_breakage_pts": expected_breakage_pts.round(0),
                   "expected_breakage_inr": (expected_breakage_pts * point_value).round(2),
                   "scenario_breakage_inr": (scenario_breakage_pts * point_value).round(2)})
df["saved_inr_scenario"] = (df.expected_breakage_inr - df.scenario_breakage_inr).round(2)

by_tier = df.groupby("member_tier").agg(members=("member_id", "size"), balance_pts=("points_balance", "sum"),
    expiring_90d_pts=("expiring_90d_pts", "sum"), expected_breakage_inr=("expected_breakage_inr", "sum"),
    saved_inr_scenario=("saved_inr_scenario", "sum")).round(2)
at_risk = df[df.expiring_90d_pts >= 20000]
metrics = {
    "data": "SIMULATED, fixed seed 20261225", "members": N,
    "total_balance_pts": int(balance.sum()),
    "expiring_90d_pts": int(expiring_90.sum()),
    "expiring_90d_share_pct": round(float(expiring_90.sum() / balance.sum() * 100), 2),
    "expiring_30d_pts": int(expiring_30.sum()),
    "expected_breakage_inr_90d": round(float(df.expected_breakage_inr.sum()), 2),
    "scenario_breakage_inr_90d": round(float(df.scenario_breakage_inr.sum()), 2),
    "saved_inr_scenario": round(float(df.saved_inr_scenario.sum()), 2),
    "breakage_reduction_pct_scenario": round(float(df.saved_inr_scenario.sum() / df.expected_breakage_inr.sum() * 100), 2),
    "members_at_risk_20k_pts": int(len(at_risk)),
    "at_risk_breakage_share_pct": round(float(at_risk.expected_breakage_inr.sum() / df.expected_breakage_inr.sum() * 100), 2),
    "dormant_breakage_share_pct": round(float(df.loc[df.dormant, "expected_breakage_inr"].sum() / df.expected_breakage_inr.sum() * 100), 2),
    "nri_breakage_inr": float(by_tier.loc["NRI", "expected_breakage_inr"]),
    "saved_per_at_risk_member_inr": round(float(at_risk.saved_inr_scenario.sum() / max(len(at_risk), 1)), 2),
}
df.to_csv(OUT / "simulated_member_points.csv", index=False)
by_tier.to_csv(OUT / "simulated_expiry_by_member_tier.csv")
(OUT / "simulated_metrics.json").write_text(json.dumps(metrics, indent=2))
(OUT / "findings.md").write_text(
    "# Findings (simulated data, fixed seed 20261225)\n\n"
    f"- {N:,} simulated members hold {metrics['total_balance_pts']:,} points; "
    f"{metrics['expiring_90d_pts']:,} ({metrics['expiring_90d_share_pct']}%) expire within 90 days, "
    f"{metrics['expiring_30d_pts']:,} within 30 days.\n"
    f"- Expected breakage value over 90 days is Rs {metrics['expected_breakage_inr_90d']:,.0f}; "
    f"dormant members account for {metrics['dormant_breakage_share_pct']}% of it.\n"
    f"- {metrics['members_at_risk_20k_pts']:,} members have at least 20,000 points expiring within 90 days and carry "
    f"{metrics['at_risk_breakage_share_pct']}% of expected breakage value, so assisted redemption can be targeted, not broadcast.\n"
    f"- Scenario (60/30/7-day alerts plus assisted redemption): breakage falls "
    f"{metrics['breakage_reduction_pct_scenario']}% to Rs {metrics['scenario_breakage_inr_90d']:,.0f}, "
    f"saving Rs {metrics['saved_inr_scenario']:,.0f} of member value in 90 days.\n")
print(json.dumps(metrics, indent=2)); print(by_tier)
