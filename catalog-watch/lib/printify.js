'use strict';
// Minimal Printify API client (zero dependencies, Node 18+).
const BASE = process.env.PRINTIFY_API_BASE || 'https://api.printify.com/v1';

async function api(token, path, opts = {}) {
  const res = await fetch(BASE + path, {
    method: opts.method || 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
      'User-Agent': 'catalog-watch-mvp',
    },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const text = await res.text();
  let data; try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    const e = new Error(`Printify ${res.status} on ${path}: ${typeof data === 'string' ? data : JSON.stringify(data)}`);
    e.status = res.status; throw e;
  }
  return data;
}

const listShops = (t) => api(t, '/shops.json');

// Pages through all products (Printify max limit is 50).
async function listProducts(t, shop, max = Infinity) {
  const out = []; let page = 1;
  while (out.length < max) {
    const r = await api(t, `/shops/${shop}/products.json?limit=50&page=${page}`);
    out.push(...(r.data || []));
    if (!r.next_page_url && page >= (r.last_page || 1)) break;
    if (!(r.data || []).length) break;
    page++;
  }
  return out.slice(0, max);
}

const getProduct = (t, shop, id) => api(t, `/shops/${shop}/products/${id}.json`);

// Turns "is_available" presence into the go/no-go verdict.
function summarize(product) {
  const variants = product.variants || [];
  const missing = variants.filter((v) => typeof v.is_available !== 'boolean').length;
  return {
    id: product.id, title: product.title, published: !!product.visible,
    variants: variants.length, missingField: missing,
    unavailable: variants.filter((v) => v.is_available === false),
    // The money case: provider can't make it, but seller still sells it.
    sellingUnavailable: variants.filter((v) => v.is_available === false && v.is_enabled),
  };
}

// Disable one variant so the storefront stops selling it.
// NOTE: partial variant update is unverified against the live API.
const disableVariant = (t, shop, productId, variantId) =>
  api(t, `/shops/${shop}/products/${productId}.json`, {
    method: 'PUT', body: { variants: [{ id: variantId, is_enabled: false }] },
  });

// Snapshot = { "<productId>:<variantId>": {available, enabled, title} }
function snapshot(products) {
  const s = {};
  for (const p of products) for (const v of p.variants || [])
    s[`${p.id}:${v.id}`] = { product: p.title, productId: p.id, variantId: v.id,
      variant: v.title, available: v.is_available, enabled: v.is_enabled };
  return s;
}

function diff(prev, next) {
  const changes = [];
  for (const [k, n] of Object.entries(next)) {
    const p = prev[k];
    if (!p) continue; // new variant: not an availability change
    if (p.available !== n.available) changes.push({ type: n.available ? 'back_in_stock' : 'went_out_of_stock', ...n });
  }
  for (const [k, p] of Object.entries(prev))
    if (!next[k]) changes.push({ type: 'removed', ...p });
  return changes;
}

module.exports = { api, listShops, listProducts, getProduct, summarize, disableVariant, snapshot, diff };
