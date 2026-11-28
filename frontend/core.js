export const languages = { mr: 'मराठी', hi: 'हिन्दी', en: 'English' };
export const categories = ['farming', 'education', 'health', 'women', 'pension',
  'housing', 'work', 'food', 'finance', 'energy'];
export const main = document.querySelector('#main');

export function saved(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

export function persist(key, value) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
    return true;
  } catch { return false; }
}

const requested = new URLSearchParams(location.search).get('lang');
const candidate = requested || saved('scheme-compass-mh.language');
export const locale = Object.hasOwn(languages, candidate) ? candidate : 'mr';

export async function api(path, body, localize = false) {
  if (localize) path += (path.includes('?') ? '&' : '?') + 'language=' + locale;
  const options = { signal: AbortSignal.timeout(50000) };
  if (body !== undefined) Object.assign(options, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
  });
  const response = await fetch(path, options);
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return response.json();
}

export const labels = await api('/assets/i18n/' + locale + '.json');
export const t = key => labels[key] ?? key;
export const fmt = new Intl.NumberFormat(locale + '-IN');

export function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

export function link(text, href, cls) {
  const anchor = el('a', cls, text);
  anchor.href = href;
  if (href.startsWith('https://')) {
    anchor.target = '_blank';
    anchor.rel = 'noopener noreferrer';
  }
  return anchor;
}

export function button(text, cls = 'button', type = 'button') {
  const control = el('button', cls, text);
  control.type = type;
  return control;
}

export function select(options, name) {
  const control = el('select');
  control.name = name;
  for (const [value, label] of options) control.add(new Option(label, value));
  return control;
}

export function field(text, control) {
  return el('label', 'field', el('span', '', text), control);
}

export function heading(title, description = '') {
  document.title = title + ' | ' + t('brand');
  main.append(el('h1', 'page-title', title));
  if (description) main.append(el('p', 'intro muted', description));
}

export function statusBox(className = 'notice') {
  const box = el('div', className);
  box.setAttribute('role', 'status');
  return box;
}

export const catalogue = () => api('/api/schemes', undefined, true);
export const schemePath = id => '/schemes/' + encodeURIComponent(id);
export const screeningPath = id => '/eligibility?scheme=' + encodeURIComponent(id);

export function badges(scheme) {
  return el('div', 'tags', el('span', 'tag ' + scheme.scope, t(scheme.scope)),
    el('span', 'tag', t(scheme.category)));
}

export function schemeCard(scheme, extra) {
  const actions = el('div', 'actions', link(t('view'), schemePath(scheme.id), 'button secondary'));
  if (extra) actions.append(link(t('eligibility'), screeningPath(scheme.id)));
  return el('article', 'card', badges(scheme), el('h3', '', scheme.name),
    el('p', '', scheme.summary), ...(extra ? [el('p', '', scheme.benefit), extra] : []), actions);
}
