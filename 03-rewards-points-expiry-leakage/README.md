# Rewards Points Expiry and Leakage Monitor

Simulated data only (fixed seed 20261225); illustrative point values and
redemption probabilities, not real member balances.

Method: 4,000 simulated HNI/NRI/premium members with point balances, a share
expiring within 30 and 90 days (higher for dormant members), and a baseline
redemption probability that falls with dormancy and small expiring balances.
Expected breakage is expiring points times one minus redemption probability,
valued in rupees. A scenario adds 60/30/7-day expiry alerts plus assisted
redemption, lifting redemption most for dormant members.

Outputs: member-level simulated CSV, expiry summary by tier, metrics JSON and
findings. Headline: 27.5 million points (13.2% of balances) expire within 90
days, expected breakage Rs 46.3 lakh, about 60% of it from dormant members;
alerts plus assisted redemption cut breakage by 35.3% in scenario, saving
Rs 16.3 lakh of member value in 90 days.

Limits: redemption probabilities are assumptions; real monitoring needs expiry
tranches by card programme, transfer-partner values and observed nudge response.
