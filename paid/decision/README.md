# USDC Hurdle: Decision route

Public page: [https://docs.zap.capital/paid/decision/](https://docs.zap.capital/paid/decision/)

A paid, machine-readable daily answer to one question per call, never merged into a single score. Market-wide data only. Data only, not financial advice.

## Route

`GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/decision?role=lp_usdc|allocator_aero`

Optional: `top=1..50`. A missing or invalid `role`, or an out-of-range `top`, returns HTTP 400 and is never charged.

## The two roles

| role | Question | Headline field |
|---|---|---|
| `lp_usdc` | Liquidity: LP versus USDC lending, on an estimated gross swap-fee yield on TVL, compared with the best Base USDC supply rate. | `fee_yield_pct_est` |
| `allocator_aero` | Allocation: allocator yield. Allocator fees relative to Allocation Power, valued in AERO, annualised. | `allocator_yield_pct` |

## Price and free calls

- **$0.03 per call**, USDC on Base, via x402.
- Payment options: x402 (USDC on Base), MPP on Base (USDC), or MPP on native Tempo mainnet (chain 4217, OUSD or USDC.e). MCP: https://zap-usdc-hurdle.fly.dev/mcp. payTo on all rails: 0xaa7aFBDeAB4D33949777d834E201E9D44346c862. All routes and prices: https://zap-usdc-hurdle.fly.dev/pricing.md
- The first **3 calls per wallet are free**, for the lifetime of that wallet (no daily reset). Sign the Sign-In-With-X challenge returned with the 402 and send it in the `SIGN-IN-WITH-X` header. Use a normal (externally owned) wallet. Smart-contract wallets aren't supported yet.
- Counted per wallet across both roles, and only on HTTP 200.

The existing USDC Hurdle routes ($0.02 / $0.01) are unchanged. See [USDC Hurdle docs](/paid/usdc-hurdle/).

## Free sample

https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/decision/sample

Schema: https://zap-usdc-hurdle.fly.dev/schema-decision.json

## Alert and filters

Published filters: TVL of at least $100,000, 24h volume of at least $10,000, and a positive headline value. An alert fires when a pool newly reaches at least 1.30× the median of the qualifying pools.

## Privacy

Privacy: the free-call counter stores your wallet address, call count and time only to enforce the free-trial limit. It is not shared.
