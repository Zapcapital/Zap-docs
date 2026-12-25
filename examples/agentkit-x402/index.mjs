#!/usr/bin/env node
// Zap Capital: autonomous USDC allocation check with x402 v2.
//
// Step 1: poll the free regime trigger (no wallet, no payment).
// Step 2: only when a chain flipped today (or with --before-deposit), pay USDC on
//         Base via x402 for the paid allocation data and print the decision fields.
//
//   node index.mjs --dry-run     free poll + decode the live 402 challenge, never pays
//   node index.mjs               live run (needs EVM_PRIVATE_KEY and npm install)
//   node index.mjs --before-deposit   pay even if no chain flipped today
//
// Requires Node.js 20+. Dry-run uses only built-in modules (zero installs).

import { readFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const BASE_URL = "https://zap-usdc-hurdle.fly.dev";
const REGIME_URL = BASE_URL + "/v1/regime.json";
const ALLOCATE_PATH = "/v1/allocate-check";
const HURDLE_PATH = "/v1/usdc-rwa-hurdle";
const CHAINS = ["base", "ethereum", "arbitrum", "solana"];
const USDC_DECIMALS = 6;

const args = new Set(process.argv.slice(2));
const DRY_RUN = args.has("--dry-run");
const BEFORE_DEPOSIT = args.has("--before-deposit");

function loadDotEnv() {
  const file = join(dirname(fileURLToPath(import.meta.url)), ".env");
  if (!existsSync(file)) return;
  for (const line of readFileSync(file, "utf8").split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && process.env[m[1]] === undefined) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}

function log(label, value) {
  console.log(label.padEnd(22) + (typeof value === "string" ? value : JSON.stringify(value)));
}

function decodePaymentRequired(res, body) {
  const header = res.headers.get("payment-required");
  if (header) {
    try {
      return { source: "PAYMENT-REQUIRED header", challenge: JSON.parse(Buffer.from(header, "base64").toString("utf8")) };
    } catch {
      // fall through to the JSON body
    }
  }
  return { source: "JSON body", challenge: body };
}

function formatAmount(atomic) {
  const n = Number(atomic) / 10 ** USDC_DECIMALS;
  return "$" + n.toFixed(USDC_DECIMALS).replace(/0+$/, "").replace(/\.$/, "") + " USDC";
}

async function getJson(url) {
  const res = await fetch(url, { headers: { Accept: "application/json" } });
  const text = await res.text();
  let body = null;
  try { body = JSON.parse(text); } catch { body = text; }
  return { res, body };
}

// Prefer /v1/allocate-check. If it is not deployed yet (404), use /v1/usdc-rwa-hurdle.
async function probePaidRoute(chain, amountUsd, horizonDays) {
  const allocate = new URL(ALLOCATE_PATH, BASE_URL);
  allocate.searchParams.set("chain", chain);
  allocate.searchParams.set("amount_usd", String(amountUsd));
  if (horizonDays) allocate.searchParams.set("horizon_days", String(horizonDays));

  let target = allocate.toString();
  let probe = await getJson(target);
  let fallback = false;
  if (probe.res.status === 404) {
    fallback = true;
    const hurdle = new URL(HURDLE_PATH, BASE_URL);
    hurdle.searchParams.set("chain", chain);
    target = hurdle.toString();
    probe = await getJson(target);
  }
  return { target, fallback, ...probe };
}

function summarizeDecision(data) {
  if (!data || typeof data !== "object") return data;
  const keys = [
    "chain", "snapshot_date_utc", "regime", "regime_label", "decision", "recommendation",
    "preferred", "hurdle", "spread_pp", "spread_bps", "best_defi", "best_rwa", "summary", "answer",
  ];
  const out = {};
  for (const k of keys) if (k in data) out[k] = data[k];
  return Object.keys(out).length ? out : data;
}

async function main() {
  loadDotEnv();
  const chain = (process.env.CHAIN || "base").toLowerCase();
  const amountUsd = Number(process.env.AMOUNT_USD || 25000);
  const horizonDays = process.env.HORIZON_DAYS ? Number(process.env.HORIZON_DAYS) : 30;
  if (!CHAINS.includes(chain)) throw new Error("CHAIN must be one of: " + CHAINS.join(", "));
  if (!(amountUsd > 0)) throw new Error("AMOUNT_USD must be a positive number");

  console.log("Zap Capital x402 example" + (DRY_RUN ? " (dry run: no payment will be made)" : ""));
  console.log("");

  // Step 1: free regime poll.
  const regime = await getJson(REGIME_URL);
  if (!regime.res.ok || !regime.body || typeof regime.body !== "object") {
    throw new Error("Free regime poll failed: HTTP " + regime.res.status);
  }
  const flipped = Array.isArray(regime.body.chains_flipped_today) ? regime.body.chains_flipped_today : [];
  log("1. Free regime poll", REGIME_URL);
  log("   snapshot (UTC)", String(regime.body.snapshot_date_utc));
  for (const [c, v] of Object.entries(regime.body.chains || {})) {
    log("   " + c, v.regime + (v.flipped_today ? "  (flipped today)" : ""));
  }
  log("   flipped today", flipped.length ? flipped : "none");
  console.log("");

  const chainFlipped = flipped.includes(chain);
  const shouldPay = chainFlipped || flipped.length > 0 || BEFORE_DEPOSIT;

  // Probe the paid route without payment to read the 402 challenge.
  const probe = await probePaidRoute(chain, amountUsd, horizonDays);
  log("2. Paid route", probe.target + (probe.fallback ? "  (fallback: /v1/allocate-check returned 404)" : ""));
  log("   unpaid status", "HTTP " + probe.res.status);

  if (probe.res.status !== 402) {
    if (probe.res.ok) {
      log("   note", "Route answered without payment.");
      console.log(JSON.stringify(probe.body, null, 2));
      return;
    }
    throw new Error("Expected HTTP 402 from paid route, got HTTP " + probe.res.status);
  }

  const { source, challenge } = decodePaymentRequired(probe.res, probe.body);
  const accept = (challenge.accepts || [])[0] || {};
  log("   challenge from", source);
  log("   x402 version", String(challenge.x402Version));
  log("   scheme / network", accept.scheme + " / " + accept.network + (accept.network === "eip155:8453" ? " (Base)" : ""));
  log("   price", formatAmount(accept.amount) + " (" + accept.amount + " atomic units)");
  log("   asset", String(accept.asset) + (accept.extra && accept.extra.name ? " (" + accept.extra.name + ")" : ""));
  log("   payTo", String(accept.payTo));
  if (probe.body && probe.body.zap_help) {
    log("   zap_help", "");
    for (const [k, v] of Object.entries(probe.body.zap_help)) log("     " + k, String(v));
  } else {
    log("   zap_help", "not present in body");
  }
  console.log("");

  if (DRY_RUN) {
    log("Dry run result", "Free poll OK, 402 challenge decoded. No USDC spent.");
    log("Live run would", shouldPay
      ? "pay, because " + (BEFORE_DEPOSIT ? "--before-deposit was set" : "chains flipped today: " + flipped.join(", "))
      : "skip payment, because no chain flipped today (use --before-deposit to pay anyway)");
    return;
  }

  if (!shouldPay) {
    log("Decision", "No chain flipped today and --before-deposit not set. Skipping paid call.");
    return;
  }

  const key = process.env.EVM_PRIVATE_KEY || "";
  if (!/^0x[0-9a-fA-F]{64}$/.test(key)) {
    throw new Error("Set EVM_PRIVATE_KEY in .env to a funded Base wallet key (see .env.example).");
  }

  let mods;
  try {
    mods = await Promise.all([import("@x402/fetch"), import("@x402/evm/exact/client"), import("viem/accounts")]);
  } catch {
    throw new Error("Paid calls need dependencies. Run: npm install");
  }
  const [{ x402Client, wrapFetchWithPayment }, { ExactEvmScheme }, { privateKeyToAccount }] = mods;

  const client = new x402Client()
    .register("eip155:*", new ExactEvmScheme(privateKeyToAccount(key)))
    .setSpendControls({ maxAmountPerPayment: "$0.05" });
  const fetchWithPayment = wrapFetchWithPayment(fetch, client);

  log("3. Paying via x402", probe.target);
  const paid = await fetchWithPayment(probe.target, { headers: { Accept: "application/json" } });
  const paidText = await paid.text();
  let paidBody;
  try { paidBody = JSON.parse(paidText); } catch { paidBody = paidText; }
  log("   paid status", "HTTP " + paid.status);
  const settle = paid.headers.get("payment-response");
  if (settle) {
    try { log("   settlement", JSON.parse(Buffer.from(settle, "base64").toString("utf8"))); } catch { log("   settlement", "received"); }
  }
  if (!paid.ok) {
    console.log(typeof paidBody === "string" ? paidBody : JSON.stringify(paidBody, null, 2));
    throw new Error("Paid call failed: HTTP " + paid.status);
  }
  console.log("");
  log("4. Decision fields", "");
  console.log(JSON.stringify(summarizeDecision(paidBody), null, 2));
  console.log("");
  console.log("Market data only, not financial advice.");
}

main().catch((err) => {
  console.error("Error: " + (err && err.message ? err.message : err));
  process.exit(1);
});
