import {
  api,
  el,
  save,
  url,
  load
} from './api-client.js';

const button = (label, action, cls = 'btn btn-sm btn-outline') => {
  const b = el('button', label, {
    type: 'button',
    class: cls
  });
  b.onclick = action;
  return b;
};

const title = k => k.replaceAll('_', ' ');

const BADGES = {
  'Near-complete': 'badge-success',
  'Near complete': 'badge-success',
  'Complete': 'badge-success',
  'High-quality': 'badge-primary',
  'Strict HQ': 'badge-success',
  'HQ': 'badge-success',
  'Medium-quality': 'badge-primary',
  'Medium quality': 'badge-primary',
  'Partial': 'badge-warning',
  'Low-quality': 'badge-danger',
  'virulent': 'badge-danger',
  'temperate': 'badge-teal',
  'Acidic': 'badge-teal',
  'Neutral': 'badge-warm',
  'NS': 'badge-muted',
  'Old': 'badge-warm',
  'Young': 'badge-teal',
  'Yes': 'badge-success',
  'No': 'badge-muted',
  'true': 'badge-primary',
  'false': 'badge-muted',
  'TRUE': 'badge-primary',
  'FALSE': 'badge-muted'
};

const BADGE_COLS = new Set([
  'Group', 'checkv_quality', 'PhaTYP', 'pH_association', 'CRISPR',
  'window', 'Quality_tier', 'has_antismash_preview', 'Is_Rep95_HQ', 'sequenced'
]);

const MONO_COLS = new Set([
  'ID', 'virus_id', 'SampleID', 'site', 'source_site', 'New_Isolate_ID',
  'StrainID', 'BGC_ID', 'KO', 'ARO Accession', 'Protein Accession',
  'DNA Accession', 'Taxid', 'NCBI_2025_TaxID', 'id', 'qseqid', 'sample_id'
]);

function renderCell(td, ds, k, r) {
  const v = r[k];
  if (v === null || v === undefined || v === '') {
    td.textContent = '—';
    return;
  }
  const str = String(v);

  if (k === 'ARO Accession' && r['CVTERM ID']) {
    td.append(el('a', str, {
      href: 'https://card.mcmaster.ca/ontology/' + encodeURIComponent(r['CVTERM ID']),
      target: '_blank',
      rel: 'noopener',
      class: 'mono'
    }));
    return;
  }
  if (k === 'Protein Accession') {
    td.append(el('a', str, {
      href: 'https://www.ncbi.nlm.nih.gov/protein/' + encodeURIComponent(str),
      target: '_blank',
      rel: 'noopener',
      class: 'mono'
    }));
    return;
  }
  if (k === 'DNA Accession') {
    td.append(el('a', str, {
      href: 'https://www.ncbi.nlm.nih.gov/nuccore/' + encodeURIComponent(str),
      target: '_blank',
      rel: 'noopener',
      class: 'mono'
    }));
    return;
  }
  if (k === 'Taxid' || k === 'taxid' || k === 'NCBI_2025_TaxID') {
    td.append(el('a', str, {
      href: 'https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=' + encodeURIComponent(str),
      target: '_blank',
      rel: 'noopener',
      class: 'badge badge-muted mono'
    }));
    return;
  }

  if (BADGE_COLS.has(k) && BADGES[str]) {
    const labelText = k === 'has_antismash_preview' ? (str === 'true' ? 'antiSMASH' : 'Summary') : str;
    td.append(el('span', labelText, { class: 'badge ' + BADGES[str] }));
    return;
  }

  if (MONO_COLS.has(k)) td.className = 'mono';
  td.textContent = str;
}

export function dialog(titleText) {
  const d = el('dialog');
  const close = el('button', 'Close', { type: 'button' });
  close.onclick = () => d.close();
  d.append(close, el('h2', titleText));
  document.body.append(d);
  d.showModal();
  d.addEventListener('close', () => d.remove(), { once: true });
  return d;
}

async function detail(ds, r) {
  const key = Object.values(r)[0];
  const d = dialog(String(key));
  try {
    if (ds === 'crisprs') {
      const [fasta, systems] = await Promise.all([
        api('sequence', { cas_id: r.id, format: 'fasta' }),
        load('cas_systems')
      ]);
      const system = systems.find(s => s.system === r.system);
      if (system) {
        d.append(
          el('p', system.genome + ' · ' + system.subtype + ' · ' + r.protein, { class: 'lead' }),
          el('p', system.Cas_id, { class: 'mono text-muted' })
        );
      }
      const actions = el('div', null, { class: 'toolbar' });
      actions.append(
        button('Copy FASTA', async e => {
          await navigator.clipboard.writeText(fasta);
          e.target.textContent = 'Copied!';
        }, 'btn btn-sm btn-primary'),
        button('Download FASTA', () => save(r.id + '.fasta', fasta, 'text/plain'), 'btn btn-sm btn-outline')
      );
      d.append(el('pre', fasta), actions);
    } else if (ds === 'bgcs') {
      const list = el('dl');
      for (const [k, v] of Object.entries(r).filter(([k]) => !['ID', 'has_antismash_preview'].includes(k))) {
        const item = el('dd', String(v));
        if (k !== 'total') {
          const meter = el('meter', null, {
            min: 0,
            max: r.total || 1,
            value: v,
            'aria-label': title(k) + ' count'
          });
          item.prepend(meter, ' ');
        }
        list.append(el('dt', title(k)), item);
      }
      d.append(list, el('a', 'Browse external data and downloads →', {
        href: url('subpages/download.html'),
        class: 'btn btn-sm btn-outline-primary'
      }));
      if (r.has_antismash_preview) {
        d.append(el('iframe', null, {
          title: 'antiSMASH report for ' + r.ID,
          src: url('subpages/bgcs/' + r.ID + '/index.html')
        }));
      }
    } else {
      const list = el('dl');
      for (const [k, v] of Object.entries(r)) {
        list.append(el('dt', title(k)), el('dd', v ?? '—'));
      }
      d.append(list);
      if (ds === 'fungi' && r.NCBI_2025_TaxID) {
        d.append(el('a', 'Open NCBI Taxonomy record →', {
          href: 'https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id=' + encodeURIComponent(r.NCBI_2025_TaxID),
          target: '_blank',
          rel: 'noopener',
          class: 'btn btn-sm btn-outline-primary'
        }));
      }
    }
  } catch (e) {
    d.append(el('p', e.message));
  }
}

export function table(host) {
  const ds = host.dataset.table;
  const facetKeys = (host.dataset.facets || '').split('|').filter(Boolean);
  const params = new URLSearchParams(location.search);
  const q = params.get('dataset') === ds ? params.get('q') || '' : '';

  let page = 1;
  let filters = {};
  let sort = '';
  let dir = 'asc';
  let columns = null;
  let version = 0;
  let timer;

  const input = el('input', null, {
    placeholder: 'Search ' + title(ds) + '…',
    'aria-label': 'Search ' + ds,
    type: 'search'
  });
  input.value = q;

  const tools = el('div', null, { class: 'toolbar' });
  const facets = el('span', null, { class: 'toolbar-facets' });
  const body = el('div', null, { class: 'scroll' });
  const nav = el('div', null, { class: 'table-pager' });
  const status = el('output', 'Loading…', { class: 'table-status' });

  const request = () => ({
    dataset: ds,
    q: input.value,
    filters: JSON.stringify(filters),
    sort,
    dir
  });

  async function download(format) {
    const opts = request();
    let data;
    if (format === 'csv') {
      data = await api('catalog', { ...opts, format });
    } else {
      let rows = [];
      let i = 1;
      let result;
      do {
        result = await api('catalog', { ...opts, page: i++, pageSize: 500 });
        rows.push(...result.rows);
      } while (rows.length < result.total);
      data = JSON.stringify(rows, null, 2);
    }
    save(ds + '.' + format, data, format === 'csv' ? 'text/csv' : 'application/json');
  }

  const onError = fn => async () => {
    try {
      await fn();
    } catch (e) {
      status.textContent = e.message;
    }
  };

  const visibility = el('details');
  const menu = el('div', null, { class: 'colmenu' });
  visibility.append(el('summary', 'Columns'), menu);

  tools.append(
    input,
    facets,
    button('Reset', () => {
      input.value = '';
      filters = {};
      sort = '';
      dir = 'asc';
      page = 1;
      columns = null;
      render();
    }),
    visibility,
    button('CSV', onError(() => download('csv'))),
    button('JSON', onError(() => download('json')))
  );

  host.append(tools, status, body, nav);

  input.oninput = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      page = 1;
      render();
    }, 180);
  };

  host.addEventListener('filter', e => {
    filters = { ...e.detail };
    page = 1;
    render();
  });

  async function render() {
    const current = ++version;
    try {
      const result = await api('catalog', {
        ...request(),
        page,
        facets: facetKeys.join(',')
      });
      if (current !== version) return;

      if (!columns) {
        columns = (host.dataset.columns?.split('|') || result.columns.slice(0, 7)).filter(k =>
          result.columns.includes(k)
        );
      }

      menu.replaceChildren();
      for (const k of result.columns) {
        const labelNode = el('label');
        const box = el('input', null, { type: 'checkbox' });
        box.checked = columns.includes(k);
        box.onchange = () => {
          columns = box.checked ? [...columns, k] : columns.filter(v => v !== k);
          render();
        };
        labelNode.append(box, title(k));
        menu.append(labelNode);
      }

      facets.replaceChildren();
      for (const field of facetKeys) {
        const s = el('select', null, { 'aria-label': title(field) });
        s.append(el('option', 'All · ' + title(field), { value: '' }));
        for (const v of Object.keys(result.facets[field] || {}).filter(Boolean).sort()) {
          s.append(el('option', v, { value: v }));
        }
        if (filters[field] && !Array.from(s.options).some(o => o.value === filters[field])) {
          s.append(el('option', filters[field], { value: filters[field] }));
        }
        s.value = filters[field] || '';
        s.onchange = () => {
          if (s.value) filters[field] = s.value;
          else delete filters[field];
          page = 1;
          render();
        };
        facets.append(s);
      }

      const tbl = el('table', null, { 'aria-label': title(ds) });
      const head = tbl.createTHead().insertRow();
      head.append(el('th', 'Action', { scope: 'col' }));
      for (const k of columns) {
        const th = el('th', null, { scope: 'col' });
        const sortBtn = el('button', title(k) + (sort === k ? (dir === 'asc' ? ' ↑' : ' ↓') : ''), {
          type: 'button'
        });
        sortBtn.onclick = () => {
          dir = sort === k && dir === 'asc' ? 'desc' : 'asc';
          sort = k;
          page = 1;
          render();
        };
        th.append(sortBtn);
        head.append(th);
      }

      const tb = tbl.createTBody();
      for (const r of result.rows) {
        const tr = tb.insertRow();
        const isPreview = ds === 'bgcs' && r.has_antismash_preview;
        const btnLabel = ds === 'crisprs' ? 'FASTA' : isPreview ? 'Preview' : 'View';
        const btnCls = isPreview || ds === 'crisprs' ? 'action-btn action-primary' : 'action-btn';
        const actBtn = el('button', btnLabel, { type: 'button', class: btnCls });
        actBtn.onclick = () => detail(ds, r);
        tr.insertCell().append(actBtn);
        for (const k of columns) {
          renderCell(tr.insertCell(), ds, k, r);
        }
      }

      body.replaceChildren(tbl);
      status.textContent = result.total.toLocaleString() + (result.total === 1 ? ' record' : ' records');

      const pages = Math.max(1, Math.ceil(result.total / result.pageSize));
      const startRow = result.total ? (page - 1) * result.pageSize + 1 : 0;
      const endRow = Math.min(result.total, page * result.pageSize);
      const prev = button('Previous', () => { page--; render(); });
      const next = button('Next', () => { page++; render(); });
      prev.disabled = page === 1;
      next.disabled = page >= pages;

      const pagerRight = el('div', null, { class: 'pager-controls' });
      pagerRight.append(prev, el('span', 'Page ' + page + ' / ' + pages), next);
      nav.replaceChildren(
        el('span', `Showing ${startRow.toLocaleString()}–${endRow.toLocaleString()} of ${result.total.toLocaleString()}`, {
          class: 'text-muted',
          style: 'font-size:0.85rem'
        }),
        pagerRight
      );
    } catch (e) {
      if (current === version) {
        status.textContent = e.message;
        nav.replaceChildren(button('Retry', render, 'btn btn-sm btn-primary'));
      }
    }
  }

  render();
}
