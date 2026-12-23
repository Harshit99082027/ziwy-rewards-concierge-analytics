# Findings (simulated data, fixed seed 20261224)

- 8,000 simulated concierge requests; overall SLA breach 14.8%, worst in rewards_help at 17.8%.
- NRI members breach at 19.8% vs HNI 12.8%, driven in the model by time-zone and vendor delays.
- Median first response 36.3 minutes overall but 105.5 minutes on email; vendor handoffs cover 58.01% of requests and rework is 10.39%.
- CSAT is 4.63 when SLA is met vs 3.81 when breached.
- Scenario (named owner, vendor SLA clock, NRI triage window): breach falls to 10.09%, avoiding 377 breaches per 8,000 requests, rework to 6.99%.
