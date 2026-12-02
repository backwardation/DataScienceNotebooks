'use strict';
// Fake Printify API for offline testing. Flip stock with POST /_flip.
const http = require('http');
let avail = true;
const product = () => ({ id: 'p1', title: 'Test Tee', visible: true, variants: [
  { id: 1, title: 'S / Black', is_enabled: true, is_available: true },
  { id: 2, title: 'M / Black', is_enabled: true, is_available: avail }] });
http.createServer((req, res) => {
  const send = (b) => { res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(b)); };
  if (req.url === '/_flip') { avail = !avail; return send({ avail }); }
  if (req.url.startsWith('/v1/shops.json')) return send([{ id: 42, title: 'Mock Shop' }]);
  if (req.url.includes('/products.json')) return send({ current_page: 1, last_page: 1, data: [product()] });
  if (req.url.includes('/products/p1.json')) return send(product());
  res.writeHead(404); res.end('{}');
}).listen(process.env.MOCK_PORT || 4010);
