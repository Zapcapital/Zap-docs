# USDC Hurdle (paid data)

Published by [Zap Capital](https://zap.capital). A paid, machine-readable daily file that answers one question for an agent: does an Aero pool on Base earn more, on the allocator side, than parking USDC in a Base lending market?

This is market-wide data only. It contains no information about Zap Capital's own positions, fees or returns.

**Status of this file:** draft for `Zapcapital/Zap-docs`. Do not commit until Eugene approves it.

Intended public URL: `https://docs.zap.capital/paid/usdc-hurdle/`

---

## What it is

For each of the 50 pools in Zap's [free Aero daily snapshot](https://docs.zap.capital/data/aero/), USDC Hurdle gives:

- **Main metric:** the market-wide allocator-side fee yield of the gauge — fees the pool paid to all allocators in 24 hours, divided by (its Allocation Power × AERO price), annualised (`allocator_yield_pct`), plus a trailing 7-day figure once enough archive days exist.
- The spread, in percentage points, of that yield against the **best** and the **median** Base USDC supply rate, with streak counters and a flag after 3 archived days below the hurdle.
- **Secondary:** estimated gross swap-fee yield (gross fees ÷ TVL) and its spread versus the best USDC rate.

The lending side is read on-chain at the same Base block as the pool snapshot, from official contracts: Aave v3 USDC, Moonwell USDC, and the main Morpho USDC vaults on Base. Token rewards are excluded. A venue with less than $1M withdrawable USDC is listed but left out of the hurdle.

The allocator yield is a yield on the AERO value of allocation power, so earning it requires staked AERO, not USDC. It is trailing, not a forecast, and it excludes incentives.

Updated daily around **06:45 UTC**, after the free Aero file.

---

## Endpoint and prices

| Route | Price | What you get |
|---|---|---|
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle` | **$0.02** USDC on Base | All pools |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle?pool=0x…` | **$0.01** USDC on Base | One pool |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle?limit=N` | $0.02 | First N pools by spread rank (1–50) |
| `GET https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/sample` | Free | First 3 pools |
| `GET https://zap-usdc-hurdle.fly.dev/health` | Free | Status, network, snapshot date |
| `GET https://zap-usdc-hurdle.fly.dev/schema.json` | Free | JSON Schema (draft 2020-12) |
| `GET https://zap-usdc-hurdle.fly.dev/openapi.json` | Free | OpenAPI 3.1 |

Payment is [x402](https://docs.cdp.coinbase.com/x402): an unpaid call returns HTTP 402. Settlement is USDC on Base (`eip155:8453`) to `0xaa7aFBDeAB4D33949777d834E201E9D44346c862`. No API key and no account.

Payment options: x402 (USDC on Base), MPP on Base (USDC), or MPP on native Tempo mainnet (chain 4217, OUSD or USDC.e). MCP: https://zap-usdc-hurdle.fly.dev/mcp. payTo on all rails: 0xaa7aFBDeAB4D33949777d834E201E9D44346c862. All routes and prices: https://zap-usdc-hurdle.fly.dev/pricing.md

The endpoint is listed in the [CDP x402 Bazaar](https://docs.cdp.coinbase.com/x402/bazaar) (search for `Zap USDC Hurdle`).

A copy of the schema is also at [`schema-0.2.json`](./schema-0.2.json) on this docs path.

---

## How to pay

### In a browser

Open the paid URL in a desktop browser with a wallet extension, switch the wallet to **Base**, and approve the payment when the “Payment Required” page appears.

- All pools ($0.02): [https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle](https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle)
- One-pool example ($0.01): [https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle?pool=0xe6A7317DF4A9a7540663B99A07d1e019CAa8Afa4](https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle?pool=0xe6A7317DF4A9a7540663B99A07d1e019CAa8Afa4)

Use a plain (externally owned) wallet on Base, with a little USDC in it. You do not need ETH for gas; the payment is a signed message. Some smart-account wallets are not accepted by Coinbase's payment checker. A standard MetaMask account on Base is a known-good path.

### From an agent

Any x402-compatible client works. Coinbase's official buyer steps are in the [x402 buyer quickstart](https://docs.cdp.coinbase.com/x402/quickstart-for-buyers). A short Python example, paying from a CDP-managed wallet (no private key in the script):

```python
import asyncio

from cdp import CdpClient
from cdp.evm_local_account import EvmLocalAccount
from x402 import x402Client
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm import EthAccountSigner
from x402.mechanisms.evm.exact import ExactEvmScheme

URL = "https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle"

async def main() -> None:
    async with CdpClient() as cdp:
        account = await cdp.evm.get_or_create_account(name="x402-client-wallet-1")
        signer = EthAccountSigner(EvmLocalAccount(account))
        print(f"Paying from {signer.address}")

        payment_client = x402Client()
        payment_client.register("eip155:8453", ExactEvmScheme(signer))

        async with x402HttpxClient(payment_client) as http:
            response = await http.get(URL)
            await response.aread()
            print(f"HTTP {response.status_code}")
            print(response.text[:2000])

asyncio.run(main())
```

Install with `pip install "cdp-sdk" "x402[evm,httpx]"`. The wallet needs USDC on Base. Set `CDP_API_KEY_ID`, `CDP_API_KEY_SECRET` and `CDP_WALLET_SECRET` as in the official quickstart. An `HTTP 200` means the payment settled and the data came back.

---

## Free sample

[https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/sample](https://zap-usdc-hurdle.fly.dev/v1/usdc-hurdle/sample) returns the first 3 pools, with the same schema as the paid file, at no charge.

---

## Field summary

Top-level objects: `snapshot`, `lending`, `summary`, `method`, `field_sources`, and `pools[]`.

**On each pool (main fields):**

- `allocator_yield_pct` / `allocator_yield_7d_pct` — main metric, as above
- `spread_vs_best_pp` / `spread_vs_median_pp` — allocator yield minus that day's hurdle
- `below_best_streak_days` / `below_median_streak_days` and `flag_below_best_3d` / `flag_below_median_3d`
- `allocation_power`, `allocator_fees_24h_usd`, `usd_per_1k_ap_per_day`
- `fee_yield_pct_est` / `fee_yield_7d_pct_est` — secondary gross swap-fee yield on TVL (all LPs; not what an LP or allocator receives)
- `tvl_usd`, `volume_24h_usd`, `gross_swap_fees_24h_usd_est`
- `pool_name`, `pair`, `pool_type`, `fee_tier`, `pool_address`, `rank_by_spread`, `notes`

**Lending object:** each venue's supply APY and whether it is in the hurdle (`in_hurdle`), plus `best_supply_apy_pct`, `best_venue`, and `median_supply_apy_pct`.

Sources are official contracts and the free Aero daily file. See `field_sources` and `method` in the JSON, and the [schema](./schema-0.2.json).

---

## Disclaimer

Paid data from Zap Capital (zap.capital). Informational only, not financial advice; may be incomplete, delayed or wrong. Yields and fees are not guaranteed. Aero, Aave, Morpho and Moonwell are third-party protocols not affiliated with Zap Capital.

---

## Contact

- Website: https://zap.capital
- Agent brief: https://docs.zap.capital/llms.txt
- Email: info@zap.capital
- X: https://x.com/zap_capital
