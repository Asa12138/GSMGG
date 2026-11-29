import {
  api,
  el,
  url
} from './api-client.js';

export function search() {
  const d = document.querySelector('#search');
  if (!d) return;
  const input = d.querySelector('input');
  const out = d.querySelector('ul');

  const open = () => {
    if (!d.open) d.showModal();
    input.focus();
  };

  document.querySelectorAll('[data-search]').forEach(b => (b.onclick = open));
  d.querySelector('button').onclick = () => d.close();
  d.addEventListener('click', e => {
    if (e.target === d) d.close();
  });

  document.addEventListener('keydown', e => {
    if (((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') ||
      (e.key === '/' && !e.target.closest('input,textarea,select'))) {
      e.preventDefault();
      open();
    }
  });

  let timer;
  let version = 0;

  input.oninput = () => {
    clearTimeout(timer);
    const n = ++version;
    timer = setTimeout(async () => {
      try {
        const { results } = await api('search', { q: input.value });
        if (n !== version) return;
        out.replaceChildren(...results.map(r => {
          const li = el('li');
          const link = el('a', r.id, { href: url(r.url) });
          link.append(el('small', r.dataset + ' · ' + r.terms));
          li.append(link);
          return li;
        }));
        if (!results.length && input.value) {
          out.append(el('li', 'No matching records found.', { class: 'text-muted' }));
        }
      } catch (e) {
        out.textContent = e.message;
      }
    }, 180);
  };
}
