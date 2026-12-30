# Zap-docs
Zap Capital brief for AI agents

[![Agent Economy Report rating](https://agenteconomy.report/s/zap-usdc-hurdle.fly.dev.svg)](https://agenteconomy.report/s/zap-usdc-hurdle.fly.dev?via=badge) [![Verified owner](https://agenteconomy.report/s/zap-usdc-hurdle.fly.dev.verified.svg)](https://agenteconomy.report/s/zap-usdc-hurdle.fly.dev?via=badge)

## Paid data

Docs: https://docs.zap.capital/ and https://docs.zap.capital/llms.txt

- **x402 (x402 v2):** USDC on Base (chain 8453, `eip155:8453`). The HTTP 402 response includes a `PAYMENT-REQUIRED` header; pay the quote and retry with `PAYMENT-SIGNATURE`.
- **MPP (Machine Payments Protocol) on Base:** USDC on Base (chain 8453), method `evm`.
- **MPP on Tempo:** native Tempo mainnet (chain 4217), method `tempo`, using OUSD or USDC.e.
- **MCP:** remote MCP server (streamable HTTP) at `https://zap-usdc-hurdle.fly.dev/mcp`. Paid MCP tools charge per call in USDC on Base via x402.

The same per-call prices apply to every payment rail. Settlement address (payTo) on all rails: `0xaa7aFBDeAB4D33949777d834E201E9D44346c862`.

For MPP, an unpaid call returns MPP challenges in `WWW-Authenticate: Payment`; pay one challenge with an MPP client and retry the same request with `Authorization: Payment <credential>`. No API key and no account.

### 11 paid routes

| Route | Price |
|---|---|
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle` | $0.02; $0.01 with ?pool= |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/decision` | $0.03 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-park` | $0.01 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle` | $0.01 for one chain; $0.02 for all chains |
| `GET https://zap-usdc-hurdle.fly.dev/v1/aero/check-deposit` | $0.05 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/allocate-check` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/protocol-risk` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/wallet-profile` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/domain-enrich` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/mpp-x402-check` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/ping` | $0.001 |

Informational only, not financial advice.
