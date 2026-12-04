# Catalog Watch for Printify (MVP test)

Goal: answer one go/no-go question — does Printify expose per-variant
`is_available`, and does it change when a provider runs out of stock?

See [PROCESS.md](PROCESS.md) for the gated launch process.

## 1. The critical test (live token, no install)
```bash
export PRINTIFY_TOKEN=...        # https://printify.com/app/account/api
export PRINTIFY_SHOP_ID=123456   # optional; defaults to first shop
node scripts/check-stock.js            # first 10 products
node scripts/check-stock.js <productId>
```
Exit 0 = field on every variant (go). Exit 1 = missing (stop). Exit 2 = setup/API error.

## 2. Does it *change*? (the real proof)
```bash
node scripts/watch.js   # first run saves a baseline
node scripts/watch.js   # later runs print went_out_of_stock / back_in_stock / removed
```
Exit code 3 means changes were found (handy for cron). Run it hourly for a few
days, or against a shop known to have an out-of-stock variant.

## 3. Web UI
```bash
node server.js   # http://localhost:3000
```
Token → shop → product list (flags variants that are unavailable but still enabled) → per-variant table with a Disable button.

## Caveats
- The **Disable** action (partial `PUT` of one variant) is unverified against the live API; try it on a test product first.
- A passing check proves the field exists. Only `watch.js` over time proves it tracks real stock.
- Offline check: `node test/mock-printify.js & PRINTIFY_API_BASE=http://localhost:4010/v1 PRINTIFY_TOKEN=x node scripts/check-stock.js`
