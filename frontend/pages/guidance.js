import { api, button, catalogue, el, field, fmt, heading, link, locale, main, schemePath,
  select, statusBox, t } from '../core.js';

function schemeSelect(records, defaultLabel) {
  const pick = select([['', defaultLabel], ...records.map(item => [item.id, item.name])], 'scheme');
  pick.value = new URLSearchParams(location.search).get('scheme') || '';
  return pick;
}

export async function eligibility() {
  heading(t('eligibility'), t('criteriaPrompt'));
  main.classList.add('mid');
  const records = await catalogue();
  const pick = schemeSelect(records, t('pick'));
  pick.required = true;
  const checks = el('div', 'screening-fields');
  const result = statusBox('result');
  const submit = button(t('check'), 'button', 'submit');
  const form = el('form', 'panel', field(t('pick'), pick), checks, submit, result);
  main.append(form);
  let currentRun = 0;
  function draw() {
    currentRun++;
    checks.replaceChildren();
    result.replaceChildren();
    const scheme = records.find(item => item.id === pick.value);
    if (!scheme) return;
    checks.append(...scheme.criteria.map((criterion, index) => field(criterion,
      select([['', t('unknown')], ['yes', t('yes')], ['no', t('no')]], String(index)))));
  }
  pick.addEventListener('change', draw);
  checks.addEventListener('change', () => {
    currentRun++;
    result.replaceChildren();
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const scheme = records.find(item => item.id === pick.value);
    const answers = [...checks.querySelectorAll('select')].map(input => input.value === '' ? null : input.value === 'yes');
    const thisRun = ++currentRun;
    submit.disabled = true;
    result.textContent = t('workingGeneral');
    try {
      const reply = await api('/api/eligibility/' + encodeURIComponent(scheme.id), { answers });
      if (currentRun !== thisRun) return;
      const title = reply.state === 'unknown' ? t('unknownResult') : t(reply.state);
      const statuses = { met: 'met', unknown: 'unknown', not_met: 'notMetRule' };
      const items = scheme.criteria.map((condition, index) =>
        el('li', '', el('strong', '', t(statuses[reply.checks[index]]) + ' · '), condition));
      result.replaceChildren(el('h2', '', title), el('ol', '', ...items),
        el('p', 'muted', t('disclaimer')), link(t('view'), schemePath(scheme.id)));
    } catch {
      if (currentRun === thisRun) result.textContent = t('error');
    } finally {
      submit.disabled = false;
    }
  });
  draw();
}

export async function assistant() {
  heading(t('assistant'), t('askDesc'));
  main.classList.add('mid');
  const records = await catalogue();
  const pick = schemeSelect(records, t('all'));
  const question = el('input');
  question.name = 'question';
  question.placeholder = t('q1');
  question.required = true;
  question.minLength = 3;
  question.maxLength = 380;
  const submit = button(t('ask'), 'button', 'submit');
  const examples = el('div', 'actions question-examples');
  examples.setAttribute('aria-label', t('examples'));
  const result = statusBox('result');
  const form = el('form', 'panel', el('div', 'fields ask',
    field(t('question'), question), field(t('pick'), pick), submit), examples, result);
  main.append(form);
  for (const id of ['q1', 'q2', 'q3']) {
    const example = button(t(id), 'button secondary');
    example.addEventListener('click', () => {
      if (submit.disabled) return;
      question.value = t(id);
      pick.value = '';
      form.requestSubmit();
    });
    examples.append(example);
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (submit.disabled) return;
    const text = question.value.trim();
    if (text.length < 3) {
      result.textContent = t('noEvidence');
      return;
    }
    submit.disabled = true;
    result.setAttribute('aria-busy', 'true');
    result.textContent = t('working');
    try {
      const reply = await api('/api/ask', { question: text, language: locale, scheme_id: pick.value || null });
      result.replaceChildren();
      if (reply.status === 'answered') {
        result.append(el('h2', '', t('answer')));
        for (const claim of reply.claims) {
          const source = reply.sources.find(item => item.number === claim.source);
          const cite = link('[' + fmt.format(claim.source) + ']', source.source);
          cite.setAttribute('aria-label', t('source') + ' ' + fmt.format(claim.source));
          result.append(el('p', '', claim.text, ' ', cite));
        }
      } else {
        const messages = { deadline_unknown: 'deadline', evidence_only: 'evidenceOnly',
          no_evidence: 'noEvidence', scope_conflict: 'scopeConflict' };
        result.append(el('p', 'notice', t(messages[reply.status])));
      }
      if (reply.portal) result.append(link(t('portal'), reply.portal));
      if (reply.sources.length && reply.status !== 'no_evidence') {
        const list = el('ol');
        for (const source of reply.sources) {
          list.append(el('li', '', el('strong', '', source.scheme + ' · ' + t(source.heading)),
            el('p', '', source.text), link(t('source'), source.source), ' · ',
            el('span', 'muted', t('similarity') + ' ' + source.similarity.toFixed(3))));
        }
        const evidence = el('details', 'section', el('summary', '', t('passages')), list);
        evidence.open = true;
        result.append(evidence);
      }
    } catch {
      result.textContent = t('error');
    } finally {
      submit.disabled = false;
      result.removeAttribute('aria-busy');
    }
  });
}
