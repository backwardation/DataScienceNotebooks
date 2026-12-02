#!/usr/bin/env node
'use strict';
// Snapshot every product's variant availability and diff against the last run.
// Run on a schedule (cron). First run just stores a baseline.
const fs = require('fs'); const path = require('path');
const { listShops, listProducts, snapshot, diff } = require('../lib/printify');

(async () => {
  const token = process.env.PRINTIFY_TOKEN;
  if (!token) { console.error('Set PRINTIFY_TOKEN'); process.exit(2); }
  const shop = process.env.PRINTIFY_SHOP_ID || (await listShops(token))[0].id;
  const file = process.env.SNAPSHOT_FILE || path.join(__dirname, '..', `.snapshot-${shop}.json`);
  const next = snapshot(await listProducts(token, shop));
  const prev = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;
  fs.writeFileSync(file, JSON.stringify(next, null, 1));
  if (!prev) return console.log(`Baseline saved: ${Object.keys(next).length} variants. Run again later to see changes.`);
  const changes = diff(prev, next);
  if (!changes.length) return console.log('No availability changes.');
  for (const c of changes)
    console.log(`${c.type.toUpperCase().padEnd(17)} ${c.product} / ${c.variant}${c.type === 'went_out_of_stock' && c.enabled ? '  <-- still enabled for sale' : ''}`);
  process.exitCode = 3; // non-zero so cron/CI can alert on changes
})().catch((e) => { console.error(e.message); process.exit(2); });
