"""Credit-card rewards optimisation and card-routing analyser.
All data is SIMULATED with a fixed seed. No real Ziwy, bank or member data.
Each simulated member holds several cards; every transaction is scored on the
card actually used versus the best card for that category, respecting a
monthly bonus-points cap per card (greedy, chronological).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261223
OUT = Path(__file__).parent / "outputs"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)

# Illustrative card structures only: points per Rs 100 by category, value per point (Rs), monthly bonus cap (points)
CARDS = {
    "Travel Elite":   {"rates": {"travel": 8, "dining": 3, "online": 2, "fuel": 1, "groceries": 2, "other": 2}, "point_value": 0.65, "cap": 6000},
    "Dining Plus":    {"rates": {"travel": 3, "dining": 8, "online": 3, "fuel": 1, "groceries": 3, "other": 2}, "point_value": 0.50, "cap": 5000},
    "Online Rewards": {"rates": {"travel": 2, "dining": 3, "online": 8, "fuel": 1, "groceries": 4, "other": 2}, "point_value": 0.45, "cap": 5000},
    "Fuel Saver":     {"rates": {"travel": 1, "dining": 2, "online": 2, "fuel": 8, "groceries": 2, "other": 1}, "point_value": 0.45, "cap": 4000},
    "Flat Cashback":  {"rates": {"travel": 3, "dining": 3, "online": 3, "fuel": 3, "groceries": 3, "other": 3}, "point_value": 0.40, "cap": 100000},
}
CATS = ["travel", "dining", "online", "fuel", "groceries", "other"]
CAT_P = [0.18, 0.20, 0.24, 0.10, 0.16, 0.12]
CAT_MEDIAN = {"travel": 18000, "dining": 6500, "online": 4200, "fuel": 3500, "groceries": 3800, "other": 5500}

N_MEMBERS, MONTHS = 500, 6
rows = []
for m in range(N_MEMBERS):
    held = list(rng.choice(list(CARDS), size=int(rng.integers(3, 6)), replace=False))
    # Members have a habitual default card they over-use
    default = held[int(rng.integers(0, len(held)))]
    n_txn = int(rng.integers(18, 42)) * MONTHS // 3
    for _ in range(n_txn):
        cat = CATS[int(rng.choice(len(CATS), p=CAT_P))]
        amount = float(np.round(rng.lognormal(np.log(CAT_MEDIAN[cat]), 0.75), 2))
        month = int(rng.integers(1, MONTHS + 1))
        # Members often pick well but not always: 45% best category card,
        # 30% habitual default, else a random held card. This creates misrouting.
        best_cat_card = max(held, key=lambda c: CARDS[c]["rates"][cat] * CARDS[c]["point_value"])
        u = rng.random()
        used = best_cat_card if u < 0.45 else (default if u < 0.75 else held[int(rng.integers(0, len(held)))])
        rows.append({"member_id": m, "month": month, "category": cat, "amount_inr": amount,
                     "card_used": used, "cards_held": "|".join(held)})
df = pd.DataFrame(rows).sort_values(["member_id", "month"]).reset_index(drop=True)

def reward_value(card, cat, amount, bonus_points_left):
    """Value in Rs; bonus earn above the flat 2 pts/100 is capped monthly."""
    spec = CARDS[card]
    rate = spec["rates"][cat]
    base_pts = amount / 100 * min(rate, 2)
    bonus_pts = min(amount / 100 * max(rate - 2, 0), max(bonus_points_left, 0))
    return (base_pts + bonus_pts) * spec["point_value"], bonus_pts

actual_val, optimal_val, optimal_card = [], [], []
cap_used_actual, cap_used_opt = {}, {}
for _, r in df.iterrows():
    key_a = (r.member_id, r.month, r.card_used)
    left_a = CARDS[r.card_used]["cap"] - cap_used_actual.get(key_a, 0)
    va, ba = reward_value(r.card_used, r.category, r.amount_inr, left_a)
    cap_used_actual[key_a] = cap_used_actual.get(key_a, 0) + ba
    best_v, best_c, best_b = -1, None, 0
    for c in r.cards_held.split("|"):
        key_o = (r.member_id, r.month, c)
        left_o = CARDS[c]["cap"] - cap_used_opt.get(key_o, 0)
        v, b = reward_value(c, r.category, r.amount_inr, left_o)
        if v > best_v:
            best_v, best_c, best_b = v, c, b
    cap_used_opt[(r.member_id, r.month, best_c)] = cap_used_opt.get((r.member_id, r.month, best_c), 0) + best_b
    actual_val.append(va); optimal_val.append(best_v); optimal_card.append(best_c)

df["actual_reward_inr"] = np.round(actual_val, 2)
df["optimal_reward_inr"] = np.round(optimal_val, 2)
df["optimal_card"] = optimal_card
df["leakage_inr"] = (df.optimal_reward_inr - df.actual_reward_inr).round(2)
df["misrouted"] = df.card_used != df.optimal_card

total_spend = df.amount_inr.sum()
actual, optimal = df.actual_reward_inr.sum(), df.optimal_reward_inr.sum()
leakage = optimal - actual
by_cat = df.groupby("category").agg(txns=("amount_inr", "size"), spend_inr=("amount_inr", "sum"),
    actual_reward_inr=("actual_reward_inr", "sum"), optimal_reward_inr=("optimal_reward_inr", "sum"),
    leakage_inr=("leakage_inr", "sum"), misrouted_share=("misrouted", "mean")).round(2).sort_values("leakage_inr", ascending=False)
by_card = df.groupby("card_used").agg(txns=("amount_inr", "size"), spend_inr=("amount_inr", "sum"),
    leakage_inr=("leakage_inr", "sum"), misrouted_share=("misrouted", "mean")).round(2).sort_values("leakage_inr", ascending=False)
# Scenario: pre-spend card prompt captures 70% of leakage; annualise 6-month window
capture = 0.70
metrics = {
    "data": "SIMULATED, fixed seed 20261223", "members": N_MEMBERS, "months": MONTHS,
    "transactions": int(len(df)), "total_spend_inr": round(float(total_spend), 2),
    "actual_reward_inr": round(float(actual), 2), "optimal_reward_inr": round(float(optimal), 2),
    "leakage_inr_6m": round(float(leakage), 2),
    "uplift_pct_vs_actual": round(float(leakage / actual * 100), 2),
    "actual_reward_rate_pct": round(float(actual / total_spend * 100), 2),
    "optimal_reward_rate_pct": round(float(optimal / total_spend * 100), 2),
    "misrouted_share_pct": round(float(df.misrouted.mean() * 100), 2),
    "top_leakage_category": by_cat.index[0],
    "top_category_leakage_inr": float(by_cat.leakage_inr.iloc[0]),
    "top_category_leakage_share_pct": round(float(by_cat.leakage_inr.iloc[0] / leakage * 100), 2),
    "prompt_capture_scenario_pct": capture * 100,
    "annualised_recovered_inr_scenario": round(float(leakage * capture * 2), 2),
    "recovered_per_member_year_inr_scenario": round(float(leakage * capture * 2 / N_MEMBERS), 2),
}
df.to_csv(OUT / "simulated_transactions.csv", index=False)
by_cat.to_csv(OUT / "simulated_leakage_by_category.csv")
by_card.to_csv(OUT / "simulated_leakage_by_card_used.csv")
(OUT / "simulated_metrics.json").write_text(json.dumps(metrics, indent=2))
(OUT / "findings.md").write_text(
    "# Findings (simulated data, fixed seed 20261223)\n\n"
    f"- {metrics['transactions']:,} simulated transactions, Rs {metrics['total_spend_inr']:,.0f} spend, "
    f"{N_MEMBERS} members over {MONTHS} months.\n"
    f"- Actual reward value Rs {actual:,.0f} ({metrics['actual_reward_rate_pct']}%) vs cap-aware optimal "
    f"Rs {optimal:,.0f} ({metrics['optimal_reward_rate_pct']}%), leakage Rs {leakage:,.0f} "
    f"({metrics['uplift_pct_vs_actual']}% uplift available).\n"
    f"- {metrics['misrouted_share_pct']}% of transactions were not on the best held card; "
    f"{metrics['top_leakage_category']} is the largest leakage category "
    f"(Rs {metrics['top_category_leakage_inr']:,.0f}, {metrics['top_category_leakage_share_pct']}% of leakage).\n"
    f"- Scenario: a pre-spend card prompt capturing {capture:.0%} of leakage recovers about "
    f"Rs {metrics['annualised_recovered_inr_scenario']:,.0f} a year across the simulated base, "
    f"Rs {metrics['recovered_per_member_year_inr_scenario']:,.0f} per member per year.\n")
print(json.dumps(metrics, indent=2))
print(by_cat)
