import {
  el,
  url
} from './api-client.js';
import {
  search
} from './search-modal.js';
import {
  table
} from './data-table.js';

search();

const page = document.body.dataset.page;
const nav = document.querySelector('#navlinks');
const toggle = document.querySelector('#nav-toggle');

if (toggle && nav) {
  toggle.onclick = () => {
    const open = nav.classList.toggle('open');
    toggle.setAttribute('aria-expanded', String(open));
  };
  for (const a of nav.querySelectorAll('a')) {
    if (a.pathname === location.pathname || (location.pathname === '/' && a.pathname.endsWith('/index.html'))) {
      a.setAttribute('aria-current', 'page');
    }
  }
  document.addEventListener('click', e => {
    for (const d of nav.querySelectorAll('details[open]')) {
      if (!d.contains(e.target)) d.removeAttribute('open');
    }
  });
  const desktopHover = window.matchMedia('(hover: hover) and (min-width: 1081px)');
  for (const d of nav.querySelectorAll('details')) {
    d.addEventListener('mouseenter', () => {
      if (desktopHover.matches) d.setAttribute('open', '');
    });
    d.addEventListener('mouseleave', () => {
      if (desktopHover.matches) d.removeAttribute('open');
    });
  }
}

const selector = document.querySelector('#dataset');
const tabs = Array.from(document.querySelectorAll('.dataset-tab'));

function activate(id) {
  if (!selector) return;
  const target = Array.from(document.querySelectorAll('[data-table]')).find(n => n.dataset.table === id);
  if (!target) return;
  selector.value = id;
  for (const tab of tabs) {
    const active = tab.dataset.dataset === id;
    tab.classList.toggle('active', active);
    tab.setAttribute('aria-pressed', String(active));
  }
  for (const node of document.querySelectorAll('[data-table]')) {
    node.hidden = node !== target;
  }
  if (!target.childElementCount) table(target);
  return target;
}

if (selector) {
  const id = new URLSearchParams(location.search).get('dataset');
  activate(id) || activate(selector.value);
  selector.onchange = () => activate(selector.value);
  for (const tab of tabs) {
    tab.onclick = () => activate(tab.dataset.dataset);
  }
  if (id) document.querySelector('#browser')?.scrollIntoView({ behavior: 'smooth' });
}

document.addEventListener('catalog-filter', e => {
  const n = activate(e.detail.dataset);
  n?.dispatchEvent(new CustomEvent('filter', {
    detail: e.detail.filters
  }));
  n?.scrollIntoView({
    behavior: 'smooth',
    block: 'center'
  });
});

function report(area, e) {
  area.append(el('p', 'Unable to load this view. ' + e.message, { class: 'text-muted' }));
}

const charts = document.querySelector('#charts');
if (charts) import('./charts.js').then(m => m.charts(page)).catch(e => report(charts, e));

const map = document.querySelector('#map');
if (map) import('./map.js').then(m => m.drawMap()).catch(e => report(map, e));

const form = document.forms.contact;
if (form) {
  form.onsubmit = async e => {
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"], button');
    const out = form.querySelector('output');
    const body = new URLSearchParams(new FormData(form));
    if (btn) btn.disabled = true;
    try {
      const response = await fetch(url('api/contact'), {
        method: 'POST',
        body
      });
      if (!response.headers.get('content-type')?.includes('application/json')) {
        throw Error('Use the direct email link below on this static copy.');
      }
      const data = await response.json();
      if (!response.ok) throw Error(data.error);
      if (data.status === 'ignored') {
        out.textContent = 'Submission received.';
        return;
      }
      if (!form.hasAttribute('data-netlify')) {
        const sent = await fetch(url(''), {
          method: 'POST',
          body
        });
        if (!sent.ok) throw Error('Delivery could not be confirmed. Use the direct email link below.');
        out.textContent = 'Thank you — your message has been sent.';
        form.reset();
      } else {
        out.textContent = 'Form validated locally. On the deployed Netlify site this submits directly; locally please use the email link below.';
      }
    } catch (err) {
      out.textContent = err.message;
    } finally {
      if (btn) btn.disabled = false;
    }
  };
}
