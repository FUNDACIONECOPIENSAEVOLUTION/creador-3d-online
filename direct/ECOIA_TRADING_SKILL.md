# ECOTrading — experimental skill
Status: design only; no brokerage credentials, connectivity or trades configured.
## Scope
Local financial research, historical simulations, paper trading, read-only market data, performance reporting. No automatic live orders in this phase. Separate synthetic contracts, CFDs, equities and crypto: do not treat them as equivalent.
## Candidates
- https://github.com/deriv-com/deriv-api and https://github.com/deriv-com/python-deriv-api — verify current REST/WebSocket protocol against https://developers.deriv.com/docs/ before selecting SDK.
- https://github.com/nautechsystems/nautilus_trader — Rust-native research/backtest engine, adapter compatibility and license audit pending.
- https://github.com/microsoft/qlib — quantitative ML research; optional due to CPU/RAM constraints.
- https://github.com/stefan-jansen/zipline-reloaded — equity backtesting candidate.
- https://github.com/freqtrade/freqtrade — crypto dry-run reference, not a Deriv adapter.
## Architecture
ECOdot/Nemotron interprets research requests; deterministic Rust calculations and approved data adapters perform analysis. ECO-MEMORY stores methodology and simulation results locally, not secrets. Separate financial memory namespace. No model output is itself an order or evidence of execution.
## Validation
Chronological training/validation/test separation, walk-forward, realistic spreads, fees, slippage, latency and product-specific payouts. Compare passive or no-trade baseline. Report net return, drawdown, sample size, turnover and uncertainty. Avoid martingale and leverage escalation. Reject look-ahead and data leakage. Demo account identity must be verified before any simulated broker interaction. No live endpoint or credentials in prototype. No promised returns.
## Resource budget
One model loaded at a time. Start with offline CSV and lightweight standard-library analysis before installing larger frameworks. User can stop research at any time.
