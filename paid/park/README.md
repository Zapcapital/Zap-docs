# USDC Park Check

Public page: [https://docs.zap.capital/paid/park/](https://docs.zap.capital/paid/park/)

A paid, machine-readable daily check for a stated USDC size on Base. Market-wide data only. Data only, not financial advice.

## Route

`GET https://zap-usdc-hurdle.fly.dev/v1/usdc-park?amount_usdc=&pool=&top=`

Optional: `amount_usdc` (default 10000, min 100, max 5000000), `pool=0x…` to size one pool, `top=1..5` (default 3). A bad `amount_usdc` or `top` returns HTTP 400 and is never charged. An unknown pool returns HTTP 404 and is never charged.

## Price and free calls

- **$0.01 per call**, USDC on Base, via x402 v2.
- Payment options: x402 (USDC on Base), MPP on Base (USDC), or MPP on native Tempo mainnet (chain 4217, OUSD or USDC.e). MCP: https://zap-usdc-hurdle.fly.dev/mcp. payTo on all rails: 0xaa7aFBDeAB4D33949777d834E201E9D44346c862. All routes and prices: https://zap-usdc-hurdle.fly.dev/pricing.md
- The first **3 calls per wallet are free**, for the lifetime of that wallet (no daily reset). These are shared with the [Decision route](/paid/decision/). Sign the Sign-In-With-X challenge in the 402 JSON body and send it in the `SIGN-IN-WITH-X` header.

## Free sample

https://zap-usdc-hurdle.fly.dev/v1/usdc-park/sample?amount_usdc=25000&top=3

Schema: https://zap-usdc-hurdle.fly.dev/schema-park.json

## Privacy

Privacy: the free-call counter stores your wallet address, call count and time only to enforce the free-trial limit. It is not shared.
