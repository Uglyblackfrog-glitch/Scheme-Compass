import { api, badges, button, catalogue, categories, el, field, fmt, heading, link, locale,
  main, schemeCard, screeningPath, select, statusBox, t } from '../core.js';

export async function home() {
  document.title = t('brand') + ' | ' + t('home');
  const stats = el('div', 'stats');
  main.append(el('section', 'hero',
    el('div', '', el('h1', '', t('hero')), el('p', '', t('heroText')), el('div', 'actions',
      link(t('schemes'), '/schemes', 'button'), link(t('profile'), '/profile', 'button secondary'))),
    stats
  ));
  const options = [
    ['schemes', 'catalogDesc', '/schemes'], ['profile', 'profileDesc', '/profile'], ['assistant', 'askDesc', '/assistant']
  ];
  main.append(el('section', 'section', el('h2', '', t('start')), el('div', 'grid',
    ...options.map(([title, desc, url]) => el('article', 'card', el('h3', '', t(title)), el('p', '', t(desc)),
      el('div', 'actions', link(t(title), url, 'button secondary'))))
  )));
  const health = await api('/api/health');
  for (const scope of ['state', 'central']) {
    stats.append(el('div', 'stat', el('strong', '', fmt.format(health[scope])), el('span', '', t(scope))));
  }
}

export async function schemes() {
  heading(t('schemes'), t('catalogDesc'));
  const params = new URLSearchParams(location.search);
  const search = el('input');
  search.type = 'search';
  search.placeholder = t('searchHint');
  search.value = params.get('q') || '';
  const scope = select([['', t('all')], ['state', t('state')], ['central', t('central')]], 'scope');
  const category = select([['', t('all')], ...categories.map(item => [item, t(item)])], 'category');
  scope.value = ['state', 'central'].includes(params.get('scope')) ? params.get('scope') : '';
  category.value = categories.includes(params.get('category')) ? params.get('category') : '';
  const reset = button(t('reset'), 'button secondary');
  const count = statusBox('muted intro section');
  const results = el('div', 'grid');
  main.append(el('div', 'panel fields filters', field(t('search'), search), field(t('scope'), scope),
    field(t('category'), category), reset), count, results);
  main.append(el('section', 'section panel', el('h2', '', t('more')), el('div', 'actions',
    link('MahaDBT', 'https://mahadbt.maharashtra.gov.in/home/index'),
    link('Divyang Sahayak', 'https://divyangsahayak.maharashtra.gov.in/site/new-schemes'),
    link('myScheme', 'https://www.myscheme.gov.in/')
  )));
  count.textContent = t('workingGeneral');
  const records = await catalogue();
  const norm = text => text.normalize('NFC').toLocaleLowerCase(locale).replace(/[-–]/g, ' ');
  const update = () => {
    const terms = norm(search.value).trim().split(/\s+/).filter(Boolean);
    const matches = records.filter(item =>
      (!scope.value || item.scope === scope.value) && (!category.value || item.category === category.value) &&
      terms.every(term => norm([item.name, item.summary, t(item.category), ...item.search_names].join(' ')).includes(term))
    );
    count.textContent = matches.length ? t('results') + ' · ' + fmt.format(matches.length) : t('empty');
    results.replaceChildren(...matches.map(item => schemeCard(item)));
  };
  for (const control of [search, scope, category]) control.addEventListener('input', update);
  reset.addEventListener('click', () => {
    search.value = scope.value = category.value = '';
    update();
    search.focus();
  });
  update();
}

export async function details(id) {
  const scheme = await api('/api/schemes/' + encodeURIComponent(id), undefined, true);
  main.classList.add('mid');
  main.append(el('div', 'actions intro', link(t('back'), '/schemes')), badges(scheme));
  heading(scheme.name, scheme.summary);
  const date = new Intl.DateTimeFormat(locale + '-IN', { dateStyle: 'medium', timeZone: 'UTC' })
    .format(new Date(scheme.checked + 'T00:00:00Z'));
  const section = (title, body) => el('section', '', el('h2', '', t(title)), body);
  main.append(el('article', 'panel detail',
    section('benefit', el('p', '', scheme.benefit)),
    section('criteria', el('ul', '', ...scheme.criteria.map(item => el('li', '', item)))),
    section('apply', el('p', '', scheme.apply)),
    section('source', el('div', '', el('p', 'muted', t('checked') + ' · ' + date),
      el('div', 'actions', link(t('source'), scheme.source), link(t('portal'), scheme.application)))),
    el('div', 'actions section', link(t('eligibility'), screeningPath(scheme.id), 'button'),
      link(t('assistant'), '/assistant?scheme=' + encodeURIComponent(scheme.id), 'button secondary'))));
}


