import http from 'node:http';
import {
  readFile
} from 'node:fs/promises';
import {
  resolve,
  extname,
  sep
} from 'node:path';
import {
  fileURLToPath
} from 'node:url';
const root = fileURLToPath(new URL('../',
  import.meta.url));
process.chdir(root);
const types = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.webmanifest': 'application/manifest+json',
  '.svg': 'image/svg+xml',
  '.jpg': 'image/jpeg',
  '.png': 'image/png',
  '.tsv': 'text/tab-separated-values',
  '.ico': 'image/x-icon'
};
export const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    const path = decodeURIComponent(url.pathname);
    if (!process.argv.includes('--static') && /^\/api\/(health|catalog|search|sequence|contact|site)$/.test(
        path)) {
      const handler = (await import('../netlify/functions/' + path.slice(5) + '.mjs')).default;
      const request = new Request(url, {
        method: req.method,
        headers: req.headers,
        ...(req.method === 'POST' ? {
          body: req,
          duplex: 'half'
        } : {})
      });
      const result = await handler(request);
      res.writeHead(result.status, Object.fromEntries(result.headers));
      return res.end(Buffer.from(await result.arrayBuffer()));
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405);
      return res.end();
    }
    const file = resolve(root, '.' + path + (path.endsWith('/') ? 'index.html' : ''));
    if (!file.startsWith(resolve(root) + sep) || path.split('/').some(s => s.startsWith('.'))) throw Error();
    const body = await readFile(file);
    if (!process.argv.includes('--static')) res.setHeader('X-GreenBiome-API', '1');
    res.writeHead(200, {
      'Content-Type': types[extname(file)] || 'application/octet-stream'
    });
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    res.writeHead(404, {
      'Content-Type': 'text/html'
    });
    res.end(await readFile(resolve(root, '404.html')));
  }
});
server.listen(Number(process.env.PORT || process.argv.find(v => /^\d+$/.test(v)) || 8000), '127.0.0.1', () =>
  console.log('http://127.0.0.1:' + server.address().port));
