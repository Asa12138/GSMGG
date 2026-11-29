import assert from 'node:assert/strict';
import {
  readFile,
  readdir,
  stat
} from 'node:fs/promises';
import {
  spawn
} from 'node:child_process';
import {
  once
} from 'node:events';
import {
  join
} from 'node:path';
import {
  fileURLToPath
} from 'node:url';
import {
  query
} from '../assets/js/query.mjs';
const root = fileURLToPath(new URL('../',
  import.meta.url));
process.chdir(root);
const load = async n => JSON.parse(await readFile('data/catalogs/' + n + '.json'));
const summary = await load('site_summary');
async function files(dir) {
  let all = [];
  for (const f of await readdir(dir, {
      withFileTypes: true
    })) {
    if (f.name.startsWith('.') || f.name === 'node_modules') continue;
    const path = join(dir, f.name);
    all.push(...(f.isDirectory() ? await files(path) : [path]));
  }
  return all;
}
async function start(staticOnly) {
  const child = spawn(process.execPath, ['scripts/dev_server.mjs', '0', ...(staticOnly ? ['--static'] : [])], {
    stdio: ['ignore', 'pipe', 'inherit']
  });
  const [msg] = await once(child.stdout, 'data');
  return {
    base: String(msg).trim(),
    child
  };
}
const proc = await start(false);
try {
  const {
    base
  } = proc;
  const api = (name, p = {}) => fetch(base + '/api/' + name + '?' + new URLSearchParams(p));
  const health = await (await api('health')).json();
  assert.deepEqual(health.counts, summary.counts);
  let links = new Set();
  const paths = await files('.');
  const html = paths.filter(p => p.endsWith('.html'));
  for (const path of html) {
    const src = (await readFile(path, 'utf8')).replace(/(<script\b[^>]*>)[\s\S]*?<\/script>/gi, '$1</script>');
    const head = src.match(/<head\b[^>]*>([\s\S]*?)<\/head>/i)?.[1] ?? '';
    assert(!/<div\b/i.test(head), path);
    assert(!/Eremibacterota|CRIPSR|MyWebSite/i.test(src), 'Legacy text: ' + path);
    assert((src.match(/<script[^>]+src=["'][^"']*bootstrap[^"']*\.js/gi) || []).length <= 1, path);
    if (path === 'subpages/plants.html') assert(!/Cas type numbers/i.test(src));
    for (const match of src.matchAll(
        /<(?:a|img|script|link|iframe|source)\b[^>]*?\b(?:src|href)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))/gi)) {
      const ref = (match[1] || match[2] || match[3]).replaceAll('&amp;', '&');
      if (ref.startsWith('#') || ref.startsWith('data:')) continue;
      const u = new URL(ref, base + '/' + path);
      if (u.origin === base) links.add(u.pathname);
    }
  }
  for (const path of paths.filter(p => p.endsWith('.css') || p.startsWith('assets/js/') || p.endsWith(
      '.webmanifest'))) {
    const src = await readFile(path, 'utf8');
    const refs = path.endsWith('.css') ? [...src.matchAll(/url\(\s*['"]?([^)'"]+)/g)].map(m => m[1]) : path
      .endsWith('.webmanifest') ? JSON.parse(src).icons.map(i => i.src) : [...src.matchAll(
        /(?:from\s*|import\(\s*)['"](\.\.?\/[^'"]+)['"]/g)].map(m => m[1]);
    for (const ref of refs) {
      if (ref.startsWith('#') || ref.startsWith('data:')) continue;
      const u = new URL(ref, base + '/' + path);
      if (u.origin === base) links.add(u.pathname);
    }
  }
  for (const path of links) assert.equal((await fetch(base + path, {
    method: 'HEAD'
  })).status, 200, path);
  assert.equal((await fetch(base + '/missing-resource')).status, 404);
  console.log(html.length + ' HTML files, ' + links.size + ' local targets, 0 broken links');
  let checks = 0;
  for (const [dataset, file] of Object.entries(summary.datasets)) {
    const rows = await load(file);
    assert.equal(rows.length, summary.counts[dataset]);
    const key = Object.keys(rows[0])[0],
      params = {
        dataset,
        pageSize: 2,
        sort: key,
        dir: 'desc',
        facets: key
      };
    for (const p of [params, {
        ...params,
        page: 2
      }, {
        ...params,
        filters: JSON.stringify({
          [key]: rows[0][key]
        })
      }, {
        ...params,
        q: String(rows[0][key]),
        format: 'csv'
      }]) {
      const r = await api('catalog', p);
      assert.equal(r.status, 200, dataset);
      const expected = await query('catalog', new URLSearchParams(p), load);
      assert.deepEqual(p.format ? await r.text() : await r.json(), expected, dataset);
      checks++;
    }
  }
  assert.equal((await api('catalog', {
    dataset: '../samples'
  })).status, 400);
  assert.equal((await api('catalog', {
    dataset: 'mags',
    filters: '{'
  })).status, 400);
  const paged = await (await api('catalog', {
    dataset: 'mags',
    filters: '{"Group":"Near-complete"}',
    sort: 'ani',
    dir: 'desc'
  })).json();
  assert.equal(paged.total, 1479);
  assert(paged.rows.every(r => r.Group === 'Near-complete'));
  const hits = await (await api('search', {
    q: 'AAB-S01R1_115'
  })).json();
  assert(hits.results.some(r => r.dataset === 'mags'));
  const site = await (await api('site', {
    id: 'AAB-S01'
  })).json();
  assert.equal(site.samples.length, 5);
  assert(site.mags.length > 0);
  const seq = await (await api('sequence', {
    cas_id: 'GBcas3561'
  })).json();
  assert.equal((await (await api('sequence', {
    cas_id: seq.id,
    format: 'fasta'
  })).text()).split('\n').slice(1).join(''), seq.sequence);
  assert.equal((await api('sequence', {
    cas_id: 'GBcas3562'
  })).status, 404);
  for (const [form, status, expect] of [
      [{
        name: 'Test',
        email: 'example@example.org',
        message: 'Validation only'
      }, 200, 'validated'],
      [{}, 422, null],
      [{
        website: 'bot'
      }, 200, 'ignored']
    ]) {
    const r = await fetch(base + '/api/contact', {
      method: 'POST',
      body: JSON.stringify(form),
      headers: {
        'Content-Type': 'application/json'
      }
    });
    assert.equal(r.status, status);
    if (expect) assert.equal((await r.json()).status, expect);
  }
  console.log(Object.keys(summary.datasets).length + ' catalog counts verified, ' + checks +
    ' API/static query comparisons, 6 endpoints passed');
  const size = async p => (await stat(p)).size;
  const before = await size('data/7.cas_info.txt'),
    after = await size('data/catalogs/crisprs_meta.json');
  assert(after < 360000);
  assert(await size('assets/img/logo-96.png') < 40000);
  console.log('Cas table ' + before + ' → ' + after + ' bytes; navbar ' + await size('icon.png') + ' → ' +
    await size('assets/img/logo-96.png') + ' bytes; tree ' + await size('data/1.tree.jpg') + ' → ' + await size(
      'assets/img/mag-tree.jpg') + ' bytes');
  const chartAssets = await Promise.all(['assets/vendor/echarts.min.js', 'assets/js/charts.js',
    'data/catalogs/plants_curated.json', 'data/catalogs/cas_systems.json'
  ].map(size));
  const chartBytes = chartAssets.reduce((a, b) => a + b, 0);
  assert(chartBytes < 3872313 + 3867925);
  console.log('Two legacy Plotly documents: 7740238 bytes; shared ECharts, chart code and both chart inputs: ' +
    chartBytes + ' bytes');
  if (process.env.PLAYWRIGHT_MODULE) {
    const staticServer = await start(true);
    try {
      const {
        smoke
      } = await import('./browser_checks.mjs');
      await smoke([base, staticServer.base]);
    } finally {
      staticServer.child.kill();
    }
  }
} finally {
  proc.child.kill();
}
