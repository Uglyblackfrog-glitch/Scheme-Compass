import { el, languages, link, locale, main, persist, select, t } from './core.js';
import { home, schemes, details } from './pages/catalogue.js';
import { profile } from './pages/profile.js';
import { eligibility, assistant } from './pages/guidance.js';

const navItems = [['/', 'home'], ['/schemes', 'schemes'], ['/profile', 'profile'],
  ['/eligibility', 'eligibility'], ['/assistant', 'assistant']];
const path = location.pathname.replace(/\/$/, '') || '/';
document.documentElement.lang = locale;
document.querySelector('#skip').textContent = t('skip');
const nav = el('nav');
nav.setAttribute('aria-label', t('nav'));
for (const [href, label] of navItems) {
  const item = link(t(label), href);
  if (path === href || (href !== '/' && path.startsWith(href + '/'))) item.setAttribute('aria-current', 'page');
  nav.append(item);
}
const lang = select(Object.entries(languages), 'language');
lang.value = locale;
lang.setAttribute('aria-label', t('lang'));
lang.addEventListener('change', () => {
  const url = new URL(location.href);
  if (persist('scheme-compass-mh.language', lang.value)) url.searchParams.delete('lang');
  else url.searchParams.set('lang', lang.value);
  location.assign(url);
});
const symbol = el('span', 'mark', '✦');
symbol.setAttribute('aria-hidden', 'true');
const brand = link('', '/', 'brand');
brand.append(symbol, t('brand'));
document.querySelector('#header').append(el('div', 'wrap header-inner', brand, nav, el('div', 'language', lang)));
document.querySelector('#footer').append(el('div', 'wrap footer-inner', el('strong', '', t('brand')),
  el('span', '', t('disclaimer'))));

try {
  if (path.startsWith('/schemes/')) await details(decodeURIComponent(path.split('/')[2]));
  else if (path === '/schemes') await schemes();
  else if (path === '/profile') await profile();
  else if (path === '/eligibility') await eligibility();
  else if (path === '/assistant') await assistant();
  else await home();
} catch {
  main.append(el('p', 'notice', t('error')));
}

