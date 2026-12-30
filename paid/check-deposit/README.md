# Checked Deposit

Public page: [https://docs.zap.capital/paid/check-deposit/](https://docs.zap.capital/paid/check-deposit/)

A paid, machine-readable check for one Aero pool on Base and a USDC amount: market-wide checks, a go / caution / no_go label with reasons, an unsigned approve plus Metarouter execute plan, and a fork simulation of that plan. Market-wide data only. Data and simulation only, not financial advice. Zap Capital never signs or sends.

## Route

`GET https://zap-usdc-hurdle.fly.dev/v1/aero/check-deposit?pool=0x…&amount_usdc=1000` (or `POST` the same fields as a JSON body)

`pool` and `amount_usdc` (min 100, max 5000000) go together. Omit both to check the default AERO/USDC pool `0xF634058dC94e6BF8e828E27621320C423bC8B18E` with 1000 USDC (`defaults_applied: true`). Optional: `wallet`, `slippage_bps` (1 to 500, default 50), `stake`, `range_pct` (0.5 to 90, concentrated-liquidity pools only).

## Price and free calls

- **$0.05 per call**, USDC on Base, via x402 v2.
- Payment options: x402 (USDC on Base), MPP on Base (USDC), or MPP on native Tempo mainnet (chain 4217, OUSD or USDC.e). MCP: https://zap-usdc-hurdle.fly.dev/mcp. payTo on all rails: 0xaa7aFBDeAB4D33949777d834E201E9D44346c862. All routes and prices: https://zap-usdc-hurdle.fly.dev/pricing.md
- Invalid input (HTTP 400) and chain, RPC or simulation failures, timeouts and busy answers (HTTP 502, 504, 503) are never charged.
- The first **3 calls per wallet are free**, for the lifetime of that wallet (no daily reset). These are shared with the [Decision route](/paid/decision/) and [Park Check](/paid/park/). Sign the Sign-In-With-X challenge in the 402 JSON body and send it in the `SIGN-IN-WITH-X` header.

## Schema

No free sample: each answer is computed live.

Schema: https://zap-usdc-hurdle.fly.dev/schema-check-deposit.json

## Privacy

Privacy: the free-call counter stores your wallet address, call count and time only to enforce the free-trial limit. It is not shared.
