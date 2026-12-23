# HNI Concierge Request Operations and SLA Analyser

Simulated data only (fixed seed 20261224); illustrative SLA clocks by category
and priority, not real Ziwy operations data.

Method: 8,000 simulated requests across travel, dining, events/tickets,
gifting, home services and rewards help, split by HNI/NRI/premium tier,
channel and priority. Resolution time combines category base time, NRI
time-zone delay and vendor-handoff delay; first response, rework and CSAT are
modelled alongside. A scenario applies a named owner, a vendor SLA clock and
an NRI triage window, cutting vendor/NRI delay by 45% and rework by a third.

Outputs: request-level simulated CSV, SLA summaries by category, tier and
channel, metrics JSON and findings. Headline: 14.8% SLA breach overall, 19.8%
for NRI vs 12.8% for HNI members, urgent requests breaching at 28.5%; the
scenario brings breach to 10.1%, avoiding 377 breaches per 8,000 requests.

Limits: delay distributions are assumptions; real triage needs request
timestamps, vendor quotes/confirmations, owner workload and reopen reasons.
