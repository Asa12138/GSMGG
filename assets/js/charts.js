import {
  load,
  el
} from './api-client.js';

const palette = ['#1f7a8c', '#c86d3b', '#3b73a5', '#d15b47', '#2e7d6f', '#0d6efd'];
const label = s => s.replaceAll('_', ' ');

function chart(titleText, controls, draw, click) {
  const panel = el('section', null, { class: 'chart-panel' });
  const head = el('div', null, { class: 'chart-panel-head' });
  const bar = el('div', null, { class: 'toolbar' });
  const canvas = el('div', null, {
    class: 'plot',
    role: 'img',
    'aria-label': titleText
  });
  head.append(el('h3', titleText), bar);
  panel.append(head, canvas);
  document.querySelector('#charts').append(panel);

  const instance = echarts.init(canvas, null, { renderer: 'svg' });
  const settings = {};

  const render = () => instance.setOption({
    color: palette,
    textStyle: {
      fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
      color: '#334155'
    },
    tooltip: {
      trigger: 'item',
      renderMode: 'richText'
    },
    aria: { enabled: true },
    ...draw(settings)
  }, true);

  for (const [name, values] of Object.entries(controls)) {
    const select = el('select', null, { 'aria-label': name });
    values.forEach(v => select.append(el('option', label(v), { value: v })));
    settings[name] = values[0];
    select.onchange = () => {
      settings[name] = select.value;
      render();
    };
    bar.append(select);
  }

  render();
  new ResizeObserver(() => instance.resize()).observe(canvas);
  if (click) instance.on('click', click);
}

function bars(categories, series, horizontal = false) {
  const cat = {
    type: 'category',
    data: categories,
    axisLine: { lineStyle: { color: '#cbd5e1' } },
    axisLabel: {
      color: '#334155',
      width: horizontal ? 140 : 96,
      overflow: 'truncate',
      interval: 0,
      rotate: horizontal ? 0 : (categories.length > 5 ? 24 : 0)
    }
  };
  const val = {
    type: 'value',
    splitLine: { lineStyle: { color: '#edf2f7' } },
    axisLabel: { color: '#64748b' }
  };
  return {
    grid: { left: 16, right: 24, top: 40, bottom: 16, containLabel: true },
    legend: { type: 'scroll', top: 6 },
    xAxis: horizontal ? val : cat,
    yAxis: horizontal ? cat : val,
    series: series.map(([name, data]) => ({
      type: 'bar',
      name,
      data,
      barMaxWidth: 34,
      itemStyle: { borderRadius: horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0] }
    }))
  };
}

function partition(rows, keys) {
  const groups = new Map();
  for (const r of rows) {
    const key = r[keys[0]] || 'Unresolved';
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(r);
  }
  return [...groups].map(([name, items]) => keys.length === 1 ? {
    name,
    value: items.length
  } : {
    name,
    children: partition(items, keys.slice(1))
  });
}

const filter = (dataset, k, v) => document.dispatchEvent(new CustomEvent('catalog-filter', {
  detail: { dataset, filters: { [k]: v } }
}));

export async function charts(page) {
  if (page === 'plants' || page === 'crisprs') {
    const plants = page === 'plants';
    const rows = await load(plants ? 'plants_curated' : 'cas_systems');
    chart(plants ? 'Taxonomic hierarchy of curated plant DNA signals' : 'Recorded Cas system types & subtypes', {}, () => ({
      series: [{
        type: 'sunburst',
        radius: ['14%', '92%'],
        sort: null,
        itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 1.5 },
        label: { minAngle: 12 },
        data: partition(rows, plants ? ['Class', 'Order', 'Taxa'] : ['type', 'subtype'])
      }]
    }));
  }

  if (page === 'samples') {
    const sites = await load('sites');
    let key = 'Perzone';
    chart('Sampling sites breakdown (click bar to filter sites)', {
      group_by: ['Perzone', 'region', 'window']
    }, s => {
      key = s.group_by;
      const counts = {};
      for (const r of sites) {
        const v = r[key] || 'Unknown';
        counts[v] = (counts[v] || 0) + 1;
      }
      const entries = Object.entries(counts).sort((a, b) => a[1] - b[1]);
      return bars(entries.map(x => x[0]), [['Field sites', entries.map(x => x[1])]], true);
    }, e => filter('sites', key, e.name));
  }

  if (page === 'mags' || page === 'args' || page === 'fungi') {
    const [ds, fields] = ({
      mags: ['mags', ['phylum', 'Group']],
      args: ['args', ['Broad Drug Class', 'Resistance Mechanism']],
      fungi: ['fungi_families', ['site_mean_percent', 'sites_detected']]
    }[page]);
    const rows = await load(ds);
    let key = fields[0];
    chart(
      page === 'fungi' ? 'Top fungal families by relative abundance & site detection' : 'Catalog breakdown (click bar to filter table)',
      { field: fields },
      s => {
        key = s.field;
        const counts = {};
        for (const r of rows) {
          if (page === 'fungi') counts[r.family] = +r[key];
          else counts[r[key]] = (counts[r[key]] || 0) + 1;
        }
        const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 10).reverse();
        return bars(entries.map(x => x[0]), [
          [page === 'fungi' ? label(key) : 'Records', entries.map(x => x[1])]
        ], true);
      },
      e => filter(ds, page === 'fungi' ? 'family' : key, e.name)
    );
  }

  if (page === 'bgcs') {
    const rows = await load('bgcs');
    const classes = ['NRPS', 'Terpene', 'Others', 'RiPPs', 'Other PKSs', 'PKS-NRP_Hybrids', 'PKSI', 'Saccharides'];
    chart('Biosynthetic gene clusters by class (14,592 total)', {
      view: ['Total BGCs', 'Source MAGs']
    }, s => {
      const entries = classes.map(cls => [
        label(cls),
        s.view === 'Total BGCs'
          ? rows.reduce((acc, r) => acc + Number(r[cls] || 0), 0)
          : rows.filter(r => Number(r[cls] || 0) > 0).length
      ]).sort((a, b) => a[1] - b[1]);
      return bars(entries.map(x => x[0]), [
        [s.view, entries.map(x => x[1])]
      ], true);
    });
  }

  if (page === 'viral') {
    const v = await load('viral_summary');
    chart('Virome CheckV quality, lifestyle & host annotations', {
      view: ['CheckV quality', 'Lifestyle', 'Terminal repeats', 'Host evidence']
    }, s => {
      const values = {
        'CheckV quality': v.checkv_quality,
        'Lifestyle': v.PhaTYP,
        'Terminal repeats': v.topology,
        'Host evidence': {
          'CHERRY named phylum': v.host_named,
          'Exact MAG spacer': v.full_spacer_mavs
        }
      }[s.view];
      return bars(Object.keys(values), [['MAVs', Object.values(values)]], true);
    });
  }

  if (page === 'genes') {
    const [cycle, cold] = await Promise.all(['genes_cycle', 'cold_categories'].map(load));
    chart('Element-cycling KO catalog by biogeochemical cycle', {}, () => {
      const counts = {};
      for (const r of cycle) counts[r.Type] = (counts[r.Type] || 0) + 1;
      const entries = Object.entries(counts).sort((a, b) => a[1] - b[1]);
      return bars(entries.map(x => x[0]), [['Annotated KOs', entries.map(x => x[1])]], true);
    }, e => filter('genes_cycle', 'Type', e.name));

    chart('Cold-adaptation gene catalog categories', {}, () => {
      const entries = cold.map(r => [r.category, +r.ortholog_records]).sort((a, b) => a[1] - b[1]);
      return bars(entries.map(x => x[0]), [['Ortholog records', entries.map(x => x[1])]], true);
    });
  }

  if (page === 'isolates') {
    const [genomes, bgcs] = await Promise.all(['isolates_genomes', 'isolates_bgcs'].map(load));
    let key = 'Genus_clean';
    chart('Sequenced isolate genomes by genus & quality tier (click to filter)', {
      field: ['Genus_clean', 'Quality_tier', 'Phylum_clean']
    }, s => {
      key = s.field;
      const counts = {};
      for (const r of genomes) {
        const v = r[key] || 'Unassigned';
        counts[v] = (counts[v] || 0) + 1;
      }
      const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 10).reverse();
      return bars(entries.map(x => x[0]), [['Isolate genomes', entries.map(x => x[1])]], true);
    }, e => filter('isolates_genomes', key, e.name));

    chart('Isolate biosynthetic gene clusters by BiG-SCAPE class (727 BGCs)', {}, () => {
      const counts = {};
      for (const r of bgcs) {
        const v = r.BiG_SCAPE_class || 'Others';
        counts[v] = (counts[v] || 0) + 1;
      }
      const entries = Object.entries(counts).sort((a, b) => a[1] - b[1]);
      return bars(entries.map(x => x[0]), [['Isolate BGCs', entries.map(x => x[1])]], true);
    }, e => filter('isolates_bgcs', 'BiG_SCAPE_class', e.name));
  }
}
