# Zap Capital: AgentKit / x402 example

An autonomous agent checks where USDC should go (DeFi lending vs RWA / tokenized Treasury) and pays only when it matters.

The pattern has two steps:

1. **Poll the free trigger.** `GET https://zap-usdc-hurdle.fly.dev/v1/regime.json` is free and needs no wallet. It returns today's regime label per chain (`defi_premium`, `rwa_premium`, `parity`) and `chains_flipped_today`.
2. **Pay only on a flip, or before a USDC deposit.** When `chains_flipped_today.length > 0`, or right before an allocation, pay $0.01 USDC on Base via x402 to call
   `GET https://zap-usdc-hurdle.fly.dev/v1/allocate-check?chain=base&amount_usd=25000`
   (or `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle?chain=base`) and act on the returned decision.

If `/v1/allocate-check` is not available, the example falls back to `/v1/usdc-rwa-hurdle?chain=<CHAIN>` automatically and says so.

Market data only, not financial advice.

## Quick start (dry run, zero installs)

Requires Node.js 20+. The dry run uses only built-in Node modules.

```bash
node index.mjs --dry-run
```

It polls the live free regime feed, calls the paid route without payment, and decodes the live `402 Payment Required` response: the base64 `PAYMENT-REQUIRED` header (x402 v2 challenge: scheme, network, price, asset, payTo) and the `zap_help` links in the JSON body. It never signs or spends anything.

## Live run (pays USDC on Base)

```bash
npm install
cp .env.example .env   # set EVM_PRIVATE_KEY to a wallet holding a little USDC on Base
npm start              # pays only if a chain flipped today
npm run before-deposit # pays before a planned USDC allocation, even with no flip
```

Live calls use the x402 v2 client packages:

```js
import { x402Client, wrapFetchWithPayment } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { privateKeyToAccount } from "viem/accounts";

const client = new x402Client()
  .register("eip155:*", new ExactEvmScheme(privateKeyToAccount(process.env.EVM_PRIVATE_KEY)))
  .setSpendControls({ maxAmountPerPayment: "$0.05" });

const fetchWithPayment = wrapFetchWithPayment(fetch, client);
const res = await fetchWithPayment("https://zap-usdc-hurdle.fly.dev/v1/usdc-rwa-hurdle?chain=base");
```

Keep only a small USDC balance in the agent wallet. Never commit `.env`.

## Using it from Coinbase AgentKit

`@coinbase/agentkit` ships an x402 action provider built on the same `@x402/fetch` and `@x402/evm` v2 packages. Add it to your agent and follow the same two steps: read the free regime first, then call the paid route only on a flip or before a deposit.

```js
import { AgentKit, x402ActionProvider } from "@coinbase/agentkit";

const agentKit = await AgentKit.from({
  walletProvider, // an EVM wallet provider holding a little USDC on Base
  actionProviders: [x402ActionProvider()],
});
```

The agent can read the free trigger with `make_http_request` (`GET /v1/regime.json`), and use `make_http_request_with_x402` for the paid route.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `EVM_PRIVATE_KEY` | none | Base wallet key for live paid calls only |
| `CHAIN` | `base` | `base`, `ethereum`, `arbitrum` or `solana` |
| `AMOUNT_USD` | `25000` | Planned USDC allocation size |
| `HORIZON_DAYS` | `30` | Planning horizon in days |

## Links

- Agent Skill: https://docs.zap.capital/skill.md
- Free regime page: https://docs.zap.capital/regime/
- MCP server (free `get_regime` tool): https://zap-usdc-hurdle.fly.dev/mcp
- Docs: https://docs.zap.capital
