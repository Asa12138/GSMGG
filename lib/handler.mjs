import {
  readFile
} from 'node:fs/promises';
import {
  resolve
} from 'node:path';
import {
  query
} from '../assets/js/query.mjs';
const cache = new Map();
async function load(name) {
  if (!cache.has(name)) cache.set(name, readFile(resolve('data/catalogs', name + '.json'), 'utf8').then(JSON
    .parse).catch(err => {
    cache.delete(name);
    throw err;
  }));
  return cache.get(name);
}
export function handler(endpoint) {
  return async request => {
    if (request.method !== 'GET') return new Response(null, {
      status: 405,
      headers: {
        Allow: 'GET'
      }
    });
    try {
      const p = new URL(request.url).searchParams;
      const result = await query(endpoint, p, load);
      return typeof result === 'string' ? new Response(result, {
        headers: {
          'Content-Type': p.get('format') === 'csv' ? 'text/csv; charset=utf-8' :
            'text/plain; charset=utf-8'
        }
      }) : Response.json(result);
    } catch (e) {
      return Response.json({
        error: e.status ? e.message : 'Catalog unavailable'
      }, {
        status: e.status || 500
      });
    }
  };
}
