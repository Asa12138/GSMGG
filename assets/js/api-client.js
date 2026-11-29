import {
  query
} from './query.mjs';
export const root = new URL('../../',
  import.meta.url);
export const url = path => new URL(path, root).href;
const cache = new Map();
export async function load(name) {
  if (!cache.has(name)) cache.set(name, fetch(url('data/catalogs/' + name + '.json')).then(r => {
    if (!r.ok) throw Error('Catalog unavailable: ' + name);
    if (name === 'site_summary') staticOnly = !r.headers.has('x-greenbiome-api') && !r.headers.has(
      'x-nf-request-id') && !location.hostname.endsWith('.netlify.app');
    return r.json();
  }).catch(e => {
    cache.delete(name);
    throw e;
  }));
  return cache.get(name);
}
let staticOnly = false;
export async function api(endpoint, options = {}) {
  await load('site_summary');
  const p = new URLSearchParams(options);
  if (!staticOnly) {
    let response;
    try {
      response = await fetch(url('api/' + endpoint + '?' + p));
    } catch {}
    if (response?.ok && /json|text\/csv|text\/plain/.test(response.headers.get('Content-Type') || '')) {
      return response.headers.get('Content-Type').includes('json') ? response.json() : response.text();
    }
    if (response && !response.ok && response.status < 500 && response.headers.get('Content-Type')?.includes(
        'application/json')) throw Error((await response.json()).error);
    staticOnly = true;
  }
  return query(endpoint, p, load);
}
export function el(tag, content, attrs = {}) {
  const node = document.createElement(tag);
  if (content != null) node.textContent = content;
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}
export function save(name, body, type) {
  const href = URL.createObjectURL(new Blob([body], {
    type
  }));
  el('a', null, {
    href,
    download: name
  }).click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}
