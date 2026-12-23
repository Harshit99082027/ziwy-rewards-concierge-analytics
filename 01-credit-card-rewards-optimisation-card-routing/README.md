# Credit-Card Rewards Optimisation and Card-Routing Analyser

Simulated data only (fixed seed 20261223); illustrative card earn rates, point
values and monthly bonus caps, not real bank products.

Method: 500 simulated members holding 3-5 cards each, 6 months of transactions
across travel, dining, online, fuel, groceries and other. Members pick the best
category card 45% of the time, a habitual default 30%, else a random held card.
Every transaction is rescored on the best held card with a cap-aware greedy pass
(bonus earn above 2 points per Rs 100 is capped monthly per card), so the
optimal benchmark respects caps rather than assuming unlimited bonus earn.

Outputs: transaction-level simulated CSV with actual vs optimal reward value,
leakage by category and by card used, metrics JSON and findings. Headline:
Rs 25.4 lakh of reward leakage over 6 months (37.6% uplift available on actual
reward value), 59.3% of it in travel. A pre-spend card prompt capturing 70% of
leakage is worth about Rs 7,106 per member per year in scenario.

Limits: point values and caps are assumptions; real routing needs live card
terms, merchant category codes, milestone benefits and member preferences.
