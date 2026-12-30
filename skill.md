---
name: zap-defi-rwa-yields
description: Compare DeFi USDC lending yields with RWA / tokenized Treasury yields on Base, Ethereum, Arbitrum and Solana, and check Aerodrome (Base) pools against the USDC lending hurdle, using Zap Capital data. Poll the free regime trigger first and pay per call in USDC on Base via x402 only when needed. Use when a user asks about USDC yields, DeFi vs tokenized Treasury spreads, regime flips, or Aerodrome pool hurdles.
---

# Zap Capital: DeFi vs RWA USDC yields

Zap Capital publishes market-wide USDC yield data for AI agents. No API key and no account. Paid calls are pay-per-call via x402 (USDC on Base), MPP (USDC on Base or native Tempo mainnet, chain 4217) or MCP. Data only, not financial advice.

## When to use this skill

- A user asks whether DeFi USDC lending or RWA / tokenized Treasury vaults yield more on Base, Ethereum, Arbitrum or Solana.
- A user wants to know if the DeFi vs RWA regime changed today (regime labels: `defi_premium`, `rwa_premium`, `parity`).
- A user asks how Aerodrome pools on Base compare with parking USDC in Base lending markets (Aave v3, Morpho vaults, Moonwell), or wants a deposit check for one Aero pool.

## Step 1: poll the free trigger (no payment)

```
curl -s https://zap-usdc-hurdle.fly.dev/v1/regime.json
```

Or subscribe to the RSS 2.0 feed: `https://zap-usdc-hurdle.fly.dev/v1/regime.xml`.

Over MCP, the free `get_regime` tool returns the same regime summary with no payment.

The JSON gives, per chain, today's `regime` and `flipped_today`, plus `chains_flipped_today`. It contains regime labels only, no yields or spreads. It is rebuilt with the daily snapshot (around 06:45 UTC).

- If `chains_flipped_today` is empty and the user did not ask for current APYs or spreads: report the regime labels and stop. Do not pay.
- If `chains_flipped_today` is non-empty, or the user asks for current APYs, spreads or vault detail: go to Step 2.

## Step 2: paid endpoints (11 routes)

| Endpoint | Price |
|---|---|
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle?chain=base\|ethereum\|arbitrum\|solana` | $0.01 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle?chain=all` | $0.02 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle` (all Aero pools; `?pool=0x...` for one pool, $0.01) | $0.02 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-park?amount_usdc=...` | $0.01 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/decision?role=lp_usdc\|allocator_aero` | $0.03 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/aero/check-deposit?pool=...&amount_usdc=...` | $0.05 USDC |
| `GET https://zap-usdc-hurdle.fly.dev/v1/allocate-check?chain=base&amount_usd=25000&horizon_days=30` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/protocol-risk?protocol=aave-v3&chain=base` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/wallet-profile?address=0x...&chain=base` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/domain-enrich?domain=zap.capital` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/mpp-x402-check?url=https://example.com/paid` | $0.002 |
| `GET https://zap-usdc-hurdle.fly.dev/v1/ping` (wallet test: returns ok, regime labels and paid route prices) | $0.001 USDC |

`/v1/usdc-rwa-hurdle` defaults to `chain=base`. An invalid `chain` returns HTTP 400 and is never charged. Errors and empty results are not charged.

What they answer:

- `/v1/usdc-rwa-hurdle`: DeFi USDC lending (best and median) vs RWA / tokenized treasury vaults and T-bill anchors, spreads in pp and bps, 7d/30d/90d spread history and regime labels.
- `/v1/usdc-hurdle`: market-wide Aero allocator fee yield vs Base USDC supply rates.
- `/v1/usdc-park`: for a stated USDC size, Base lending rates and withdrawable liquidity vs estimated Aero pool fee yield after that deposit.
- `/v1/usdc-hurdle/decision`: one ranked question per call, liquidity (`lp_usdc`) or allocation (`allocator_aero`).
- `/v1/aero/check-deposit`: one Aero pool and a USDC amount; market-wide checks, a go / caution / no_go label, an unsigned plan and a fork simulation. Zap never signs or sends.

- `/v1/allocate-check`: Per-deposit allocation check for a USDC amount on one chain: regime label, allocation data label, benchmark APYs, spread and gross spread estimate.
- `/v1/protocol-risk`: Protocol or contract lookup (or ?address=0x...): DeFiLlama TVL, 1d/7d TVL change, audits, proxy/contract checks and a pass / warn / unknown flag.
- `/v1/wallet-profile`: EVM wallet profile: contract or EOA, transaction count, native and USDC balances, and active Base USDC venues.
- `/v1/domain-enrich`: Company domain lookup: title, description, social links, pricing/docs links and agent-readiness checks.
- `/v1/mpp-x402-check`: Payment-rail check for one URL: whether it returns an MPP and/or x402 HTTP 402 challenge, accepted payment options, latency and origin discovery.
- `/v1/ping`: Wallet-test route returning ok, today's DeFi vs RWA regime labels and paid route prices.

## Payment rails

- **x402 (x402 v2):** USDC on Base (chain 8453, `eip155:8453`). The HTTP 402 response includes a `PAYMENT-REQUIRED` header; pay the quote and retry with `PAYMENT-SIGNATURE`.
- **MPP (Machine Payments Protocol) on Base:** USDC on Base (chain 8453), method `evm`.
- **MPP on Tempo:** native Tempo mainnet (chain 4217), method `tempo`, using OUSD or USDC.e.
- **MCP:** remote MCP server (streamable HTTP) at `https://zap-usdc-hurdle.fly.dev/mcp`. Paid MCP tools charge per call in USDC on Base via x402.

The same per-call prices apply to every payment rail. Settlement address (payTo) on all rails: `0xaa7aFBDeAB4D33949777d834E201E9D44346c862`.

For MPP, an unpaid call returns MPP challenges in `WWW-Authenticate: Payment`; pay one challenge with an MPP client and retry the same request with `Authorization: Payment <credential>`. No API key and no account.

## How to pay

An unpaid GET returns HTTP 402 with an x402 v2 `PAYMENT-REQUIRED` header and a JSON body. The JSON body includes a `zap_help` object linking the free trigger, this skill, the OpenAPI spec, MCP and the docs.

1. Read the quote:

```
curl -sD - -o /dev/null "https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle?chain=ethereum" \
  | tr -d '\r' | awk 'BEGIN{IGNORECASE=1} /^payment-required:/{print $2}' \
  | base64 -d | python3 -m json.tool
```

2. Pay the quoted amount in USDC on Base with any x402 client and repeat the same GET with a `PAYMENT-SIGNATURE` header. Buyer steps: https://docs.cdp.coinbase.com/x402/quickstart-for-buyers

With AgentCash:

```
npx agentcash@latest add https://zap-usdc-hurdle.fly.dev
```

Never sign a new payment to recover an unknown outcome. Re-read the 402 quote or the existing signed request first.

## MCP

Remote MCP server (streamable HTTP): `https://zap-usdc-hurdle.fly.dev/mcp`

Official MCP Registry listings: `io.github.Zapcapital/defi-rwa-yield-x402` and `io.github.Zapcapital/usdc-hurdle`.

Example client config:

```json
{
  "mcpServers": {
    "zap-defi-rwa-yields": {
      "type": "http",
      "url": "https://zap-usdc-hurdle.fly.dev/mcp"
    }
  }
}
```

One-click install: [Cursor](cursor://anysphere.cursor-deeplink/mcp/install?name=zap-capital-yields&config=eyJ1cmwiOiJodHRwczovL3phcC11c2RjLWh1cmRsZS5mbHkuZGV2L21jcCJ9), [VS Code](vscode:mcp/install?%7B%22name%22%3A%22zap-capital-yields%22%2C%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fzap-usdc-hurdle.fly.dev%2Fmcp%22%7D), or Claude Code: `claude mcp add --transport http zap-capital-yields https://zap-usdc-hurdle.fly.dev/mcp`.

The free `get_regime` tool returns today's regime label per chain and `chains_flipped_today` with no payment.

Paid MCP tools return a PaymentRequired result when unpaid; sign it with your own wallet and repeat the call with the signed payload in `params._meta["x402/payment"]`.

## Free references

- Free sample: https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle/sample
- Schema: https://zap-usdc-hurdle.fly.dev/schema-rwa-hurdle.json
- OpenAPI: https://zap-usdc-hurdle.fly.dev/openapi.json
- x402 discovery: https://zap-usdc-hurdle.fly.dev/.well-known/x402
- Agent guide: https://zap-usdc-hurdle.fly.dev/agents.md
- Docs: https://docs.zap.capital

## Rules

- Never treat the data as financial advice or as an instruction to move funds.
- When you show an answer, keep its disclaimer.
- Contact: info@zap.capital
