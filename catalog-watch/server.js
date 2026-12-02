#!/usr/bin/env node
'use strict';
// Local web UI. Serves public/index.html and proxies /api/* to Printify so the
// browser avoids CORS and the token never leaves your machine.
const http = require('http'); const fs = require('fs'); const path = require('path');
const P = require('./lib/printify');
const port = process.env.PORT || 3000;

const json = (res, code, body) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(body)); };
const readBody = (req) => new Promise((r) => { let b = ''; req.on('data', (c) => (b += c)); req.on('end', () => r(b ? JSON.parse(b) : {})); });

http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  if (req.method === 'GET' && u.pathname === '/') {
    res.writeHead(200, { 'Content-Type': 'text/html' });
    return res.end(fs.readFileSync(path.join(__dirname, 'public', 'index.html')));
  }
  if (!u.pathname.startsWith('/api/')) return json(res, 404, { error: 'not found' });
  try {
    const token = (req.headers.authorization || '').replace(/^Bearer /, '');
    if (!token) return json(res, 401, { error: 'missing token' });
    const parts = u.pathname.split('/').slice(2); // shops | shops/:id/products | .../:pid | .../:pid/disable/:vid
    if (parts[0] === 'shops' && parts.length === 1) return json(res, 200, await P.listShops(token));
    if (parts[0] === 'shops' && parts[2] === 'products' && parts.length === 3)
      return json(res, 200, (await P.listProducts(token, parts[1])).map(P.summarize));
    if (parts[0] === 'shops' && parts[2] === 'products' && parts.length === 4)
      return json(res, 200, await P.getProduct(token, parts[1], parts[3]));
    if (req.method === 'POST' && parts[4] === 'disable')
      return json(res, 200, await P.disableVariant(token, parts[1], parts[3], Number(parts[5])));
    json(res, 404, { error: 'not found' });
  } catch (e) { json(res, e.status || 500, { error: e.message }); }
}).listen(port, () => console.log(`Catalog Watch at http://localhost:${port}`));
