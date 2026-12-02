#!/usr/bin/env node
'use strict';
// THE critical test. Exit 0 = is_available present on every variant (go).
// Exit 1 = field missing (stop). Exit 2 = setup/API error.
const { listShops, listProducts, getProduct, summarize } = require('../lib/printify');

(async () => {
  const token = process.env.PRINTIFY_TOKEN;
  if (!token) { console.error('Set PRINTIFY_TOKEN (https://printify.com/app/account/api)'); process.exit(2); }
  const productId = process.argv[2];
  let shop = process.env.PRINTIFY_SHOP_ID;
  if (!shop) {
    const shops = await listShops(token);
    if (!shops.length) { console.error('No shops on this account'); process.exit(2); }
    shop = shops[0].id;
    console.log(`Shop: ${shops[0].title} (${shop})${shops.length > 1 ? ' — set PRINTIFY_SHOP_ID to pick another' : ''}`);
  }
  const products = productId ? [await getProduct(token, shop, productId)] : await listProducts(token, shop, 10);
  if (!products.length) { console.error('Shop has no products'); process.exit(2); }
  let missing = 0, total = 0, selling = 0;
  for (const p of products) {
    const s = summarize(p); total += s.variants; missing += s.missingField; selling += s.sellingUnavailable.length;
    console.log(`- ${s.title}: ${s.variants} variants, ${s.unavailable.length} unavailable, ${s.sellingUnavailable.length} unavailable-but-still-enabled${s.missingField ? `, ${s.missingField} MISSING is_available` : ''}`);
    for (const v of s.sellingUnavailable) console.log(`    ! ${v.title} (variant ${v.id}) still enabled`);
  }
  console.log(`\nChecked ${products.length} products / ${total} variants.`);
  if (missing) { console.log(`FAIL: is_available missing on ${missing} variants. Stop — do not build further.`); process.exit(1); }
  console.log(`PASS: is_available present on every variant. ${selling} listing variants affected right now.`);
  console.log('To prove it TRACKS stock, run again later (or after a provider changes) with scripts/watch.js.');
})().catch((e) => { console.error(e.message); process.exit(2); });
