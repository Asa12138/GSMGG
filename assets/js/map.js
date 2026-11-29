import {
  api,
  load,
  el,
  url
} from './api-client.js';

const PERZONE_COLORS = {
  Isolated: '#e31a1c',
  Sporadic: '#ee7621',
  Discontinuous: '#007500',
  Continuous: '#0840a1'
};

const WINDOW_COLORS = {
  Young: '#1f7a8c',
  Old: '#c86d3b'
};

const SEQ_COLORS = ['#3b73a5', '#1f7a8c', '#2e7d6f', '#c86d3b', '#d15b47'];

export async function drawMap() {
  const sites = await load('sites');
  const sel = document.querySelector('#layer');
  const drawer = document.querySelector('#site-detail');

  const crs = new L.Proj.CRS(
    'EPSG:3413',
    '+proj=stere +lat_0=90 +lat_ts=70 +lon_0=-45 +datum=WGS84 +units=m +no_defs',
    {
      origin: [-4194304, 4194304],
      resolutions: [8192, 4096, 2048, 1024, 512],
      bounds: L.bounds([-4194304, -4194304], [4194304, 4194304])
    }
  );

  const map = L.map('map', {
    crs,
    minZoom: 0,
    maxZoom: 4,
    scrollWheelZoom: false
  });

  const imagery = L.tileLayer(
    'https://gibs.earthdata.nasa.gov/wmts/epsg3413/best/BlueMarble_NextGeneration/default/default/500m/{z}/{y}/{x}.jpeg',
    { tileSize: 512, noWrap: true, attribution: 'Imagery © NASA GIBS' }
  ).addTo(map);

  const labelsLayer = L.tileLayer(
    'https://gibs.earthdata.nasa.gov/wmts/epsg3413/best/Reference_Labels/default/default/250m/{z}/{y}/{x}.png',
    { tileSize: 512, noWrap: true, attribution: 'Labels © NASA GIBS' }
  ).addTo(map);

  L.control.layers(
    { 'Arctic imagery': imagery, 'Sites only': L.layerGroup() },
    { 'Place labels': labelsLayer }
  ).addTo(map);

  const marks = L.layerGroup().addTo(map);
  map.fitBounds(sites.map(s => [+s.latitude, +s.longitude]), { padding: [18, 18] });

  let revision = 0;
  async function inspect(id) {
    if (!id) return;
    const current = ++revision;
    drawer.textContent = 'Loading ' + id + '…';
    try {
      const data = await api('site', { id });
      if (current !== revision) return;
      drawer.replaceChildren(
        el('h3', id),
        el('p', `${data.site.transect} · ${data.site.Perzone} · pH ${Number(data.site.ph).toFixed(2)}`)
      );
      for (const [k, labelText, ds, pageName] of [
        ['samples', 'Soils', 'samples', 'samples'],
        ['mags', 'MAGs', 'mags', 'mags'],
        ['isolates', 'Isolates', 'isolates_genomes', 'isolates']
      ]) {
        drawer.append(el('a', data[k].length + ' ' + labelText, {
          href: url('subpages/' + pageName + '.html?' + new URLSearchParams({ dataset: ds, q: id }))
        }));
      }
    } catch (e) {
      drawer.textContent = e.message;
    }
  }

  function recolor() {
    marks.clearLayers();
    const key = sel.value;
    const values = sites.map(s => s[key]);
    const legend = document.querySelector('#legend');
    legend.replaceChildren();

    let colorFor;
    let entries;
    if (key === 'Perzone') {
      entries = ['Isolated', 'Sporadic', 'Discontinuous', 'Continuous'].map(k => [k, PERZONE_COLORS[k]]);
      colorFor = s => PERZONE_COLORS[s.Perzone] || '#64748b';
    } else if (key === 'window') {
      entries = ['Young', 'Old'].map(k => [k === 'Young' ? 'Young (0–0.12 ka)' : 'Old (7–13 ka)', WINDOW_COLORS[k]]);
      colorFor = s => WINDOW_COLORS[s.window] || '#64748b';
    } else {
      const nums = values.map(Number).filter(Number.isFinite);
      const min = Math.min(...nums);
      const max = Math.max(...nums);
      entries = SEQ_COLORS.map((c, i) => [
        (min + (max - min) * i / 5).toFixed(1) + '–' + (min + (max - min) * (i + 1) / 5).toFixed(1),
        c
      ]);
      colorFor = s => {
        const idx = Math.min(4, Math.max(0, Math.floor(5 * (Number(s[key]) - min) / (max - min || 1))));
        return SEQ_COLORS[idx];
      };
    }

    for (const [textLabel, swatch] of entries) {
      const item = el('span', textLabel);
      item.style.setProperty('--swatch', swatch);
      legend.append(item);
    }

    sites.forEach(s => {
      L.circleMarker([+s.latitude, +s.longitude], {
        radius: 6,
        color: '#0f172a',
        weight: 0.9,
        fillColor: colorFor(s),
        fillOpacity: 0.9
      })
        .bindTooltip(`<strong>${s.site}</strong><br>${s.Perzone} · pH ${Number(s.ph).toFixed(2)}`)
        .on('click', () => {
          const choose = document.querySelector('#site-choice');
          if (choose) choose.value = s.site;
          inspect(s.site);
        })
        .addTo(marks);
    });
  }

  sel.onchange = recolor;
  recolor();

  const choose = document.querySelector('#site-choice');
  sites.forEach(s => choose.append(el('option', s.site, { value: s.site })));
  choose.onchange = () => inspect(choose.value);
}
