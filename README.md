# Ziwy Rewards and Concierge Analytics (simulated)

Three operations-analytics projects built for a Management Trainee Operations
application to Ziwy (AI concierge for HNI/NRI members plus credit-card rewards).
All data is simulated with fixed seeds. No real Ziwy, bank, member or vendor
data is used, and card structures, point values and SLA clocks are illustrative.

1. `01-credit-card-rewards-optimisation-card-routing` - which card should each
   transaction have gone on, respecting monthly bonus caps, and what is the
   reward leakage from habitual card use?
2. `02-hni-concierge-request-ops-sla` - where do concierge requests breach SLA,
   how do NRI time-zone and vendor handoffs drive it, and what does a triage
   and named-owner scenario recover?
3. `03-rewards-points-expiry-leakage` - how much member value expires unused,
   who carries the breakage risk, and what do targeted expiry alerts plus
   assisted redemption save?

Each folder has a runnable Python script, simulated CSV outputs, a metrics
JSON and `outputs/findings.md`. Run with `python3 <script>.py` (numpy, pandas).
