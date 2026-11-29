// Shared by the browser and Netlify. Only manifest entries may identify files.
const fail = (message, status = 400) => {
  throw Object.assign(new Error(message), { status });
};

function integer(value, fallback, max) {
  if (value === null) return fallback;
  const n = Number(value);
  if (!Number.isSafeInteger(n) || n < 1 || n > max) fail('Invalid pagination or limit');
  return n;
}

const text = value => String(value ?? '');
const compare = new Intl.Collator('en', {
  numeric: true,
  sensitivity: 'base'
}).compare;

export function csv(rows, columns) {
  const quote = v => '"' + text(v).replaceAll('"', '""') + '"';
  return [columns, ...rows.map(r => columns.map(k => r[k]))]
    .map(row => row.map(quote).join(','))
    .join('\r\n');
}

const columnCache = new WeakMap();

export async function query(endpoint, p, load) {
  const summary = await load('site_summary');
  if (endpoint === 'health') {
    return { status: 'ok', ...summary };
  }
  if (endpoint === 'sequence') {
    const id = p.get('cas_id') || '';
    if (!/^GBcas[1-9]\d{0,4}$/.test(id) || Number(id.slice(5)) > summary.counts.crisprs) {
      fail('Unknown protein ID', 404);
    }
    const chunk = Math.floor((Number(id.slice(5)) - 1) / 100);
    const sequence = (await load('cas_seqs/chunk_' + String(chunk).padStart(2, '0')))[id];
    return p.get('format') === 'fasta'
      ? '>' + id + '\n' + sequence.match(/.{1,80}/g).join('\n') + '\n'
      : { id, sequence };
  }
  if (endpoint === 'site') {
    const id = p.get('id');
    const site = (await load('sites')).find(r => r.site === id);
    if (!site) fail('Unknown site', 404);
    const [samples, mags, isolates] = await Promise.all(['samples', 'mags', 'isolates_genomes'].map(load));
    const linked = {
      site,
      samples: samples.filter(r => r.site === id),
      mags: mags.filter(r => r.source_site === id).map(r => r.ID),
      isolates: isolates.filter(r => r.source_site === id).map(r => r.New_Isolate_ID)
    };
    linked.counts = Object.fromEntries(['samples', 'mags', 'isolates'].map(k => [k, linked[k].length]));
    return linked;
  }

  const q = (p.get('q') || '').trim().toLowerCase();
  if (endpoint === 'search') {
    const limit = integer(p.get('limit'), 30, 100);
    const results = [];
    const groups = new Map();
    const exact = [];
    if (q) {
      for (const [dataset, page, id, terms] of await load('search_index')) {
        if (!(id + ' ' + terms).toLowerCase().includes(q)) continue;
        const hit = {
          dataset,
          id,
          terms,
          url: 'subpages/' + page + '.html?' + new URLSearchParams({ dataset, q: id })
        };
        if (id.toLowerCase() === q) exact.push(hit);
        else {
          if (!groups.has(dataset)) groups.set(dataset, []);
          if (groups.get(dataset).length < limit) groups.get(dataset).push(hit);
        }
      }
    }
    results.push(...exact.slice(0, limit));
    for (let n = 0; n < limit && results.length < limit; n++) {
      for (const hits of groups.values()) {
        if (hits[n]) results.push(hits[n]);
        if (results.length === limit) break;
      }
    }
    return { results };
  }

  if (endpoint !== 'catalog') fail('Unknown endpoint', 404);
  const ds = p.get('dataset');
  if (!Object.hasOwn(summary.datasets, ds)) fail('Unknown dataset');
  const rows = await load(summary.datasets[ds]);
  if (!columnCache.has(rows)) columnCache.set(rows, [...new Set(rows.flatMap(Object.keys))]);
  const columns = columnCache.get(rows);

  let filters;
  try {
    filters = JSON.parse(p.get('filters') || '{}');
  } catch {
    fail('Invalid filters');
  }
  if (!filters || typeof filters !== 'object' || Array.isArray(filters) ||
    Object.keys(filters).some(k => !columns.includes(k))) {
    fail('Invalid filters');
  }

  const pairs = Object.entries(filters);
  const searched = q ? rows.filter(r => Object.values(r).some(v => text(v).toLowerCase().includes(q))) : rows;
  const filtered = searched.filter(r => pairs.every(([k, v]) => text(r[k]) === text(v)));

  const sort = p.get('sort');
  if (sort) {
    if (!columns.includes(sort)) fail('Invalid sort field');
    const direction = p.get('dir') === 'desc' ? -1 : 1;
    filtered.sort((a, b) => {
      const x = a[sort];
      const y = b[sort];
      const numeric = x != null && y != null && x !== '' && y !== '' &&
        Number.isFinite(+x) && Number.isFinite(+y);
      return direction * (numeric ? Number(x) - Number(y) : compare(text(x), text(y)));
    });
  }

  if (p.get('format') === 'csv') return csv(filtered, columns);
  const page = integer(p.get('page'), 1, 100000);
  const pageSize = integer(p.get('pageSize'), 25, 500);
  const facets = {};
  for (const field of (p.get('facets') || '').split(',').filter(k => columns.includes(k))) {
    const values = new Map();
    for (const r of searched) {
      if (!pairs.every(([k, v]) => k === field || text(r[k]) === text(v))) continue;
      const v = text(r[field]);
      values.set(v, (values.get(v) || 0) + 1);
    }
    facets[field] = Object.fromEntries(values);
  }
  return {
    total: filtered.length,
    page,
    pageSize,
    columns,
    facets,
    rows: filtered.slice((page - 1) * pageSize, page * pageSize)
  };
}
