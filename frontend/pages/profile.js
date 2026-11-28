import { api, button, categories, el, field, heading, main, persist, saved, schemeCard,
  select, statusBox, t } from '../core.js';

const key = 'scheme-compass-mh.profile';
const incomeBands = ['< ₹21,000', '₹21,000 – ₹1,00,000', '₹1,00,001 – ₹2,50,000',
  '₹2,50,001 – ₹5,00,000', '₹5,00,001 – ₹8,00,000', '> ₹8,00,000'];

function readProfile() {
  try { return JSON.parse(saved(key)) ?? {}; } catch { return {}; }
}

export async function profile() {
  const initial = readProfile();
  heading(t('profile'), t('profileDesc'));
  const name = el('input');
  name.name = 'name';
  name.autocomplete = 'nickname';
  name.maxLength = 45;
  name.value = initial.name || '';
  const district = el('input');
  district.name = 'district';
  district.maxLength = 45;
  district.value = initial.district || '';
  const age = el('input');
  age.name = 'age';
  age.type = 'number';
  age.min = 0;
  age.max = 120;
  age.value = initial.age ?? '';
  const gender = select([['', t('optional')], ['yes', t('yes')], ['no', t('no')]], 'gender');
  gender.value = initial.woman === true ? 'yes' : initial.woman === false ? 'no' : '';
  const income = select([['', t('optional')], ...incomeBands.map((band, i) => [String(i), band])], 'income');
  income.value = initial.income ?? '';
  const areas = el('div', 'options');
  for (const category of categories) {
    const option = el('input');
    option.type = 'checkbox';
    option.name = 'interests';
    option.value = category;
    option.checked = (initial.interests || []).includes(category);
    areas.append(el('label', 'option', option, t(category)));
  }
  const form = el('form', 'panel');
  const save = button(t('save'), 'button', 'submit');
  const clear = button(t('delete'), 'button secondary');
  const notice = statusBox();
  const recommendations = el('section', 'section');
  recommendations.setAttribute('aria-live', 'polite');
  form.append(el('p', 'muted intro', t('privacy')),
    el('div', 'fields', field(t('name'), name), field(t('district'), district), field(t('age'), age),
      field(t('gender'), gender), field(t('income'), income)),
    el('fieldset', '', el('legend', '', t('interest')), areas), el('div', 'actions', save, clear), notice);
  main.append(form, recommendations);

  let request = 0;
  async function show(person) {
    const { name: displayName, ...profileFields } = person;
    const version = ++request;
    recommendations.replaceChildren(el('p', 'muted', t('workingGeneral')));
    try {
      const results = await api('/api/recommendations', profileFields, true);
      if (version !== request) return;
      recommendations.replaceChildren(
        el('h2', '', t('recommended') + (displayName ? ' · ' + displayName : '')),
        el('p', 'muted intro', t('guide'))
      );
      if (!results.length) recommendations.append(el('p', 'notice', t('noRecommendations')));
      else recommendations.append(el('div', 'grid', ...results.map(({ scheme, missing }) =>
        schemeCard(scheme, el('p', 'muted', missing.length ?
          t('remaining') + ' · ' + missing.map(t).join(', ') : t('guide')))
      )));
    } catch {
      if (version === request) recommendations.replaceChildren(el('p', 'notice', t('error')));
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = new FormData(form);
    const current = {
      name: name.value.trim(), district: district.value.trim() || null,
      age: age.value === '' ? null : Number(age.value),
      woman: gender.value === '' ? null : gender.value === 'yes',
      income: income.value === '' ? null : Number(income.value),
      interests: data.getAll('interests')
    };
    notice.textContent = t(persist(key, JSON.stringify(current)) ? 'saved' : 'storageError');
    void show(current);
  });
  clear.addEventListener('click', () => {
    request++;
    const removed = persist(key, null);
    for (const control of [name, district, age, gender, income]) control.value = '';
    for (const option of areas.querySelectorAll('input')) option.checked = false;
    recommendations.replaceChildren();
    notice.textContent = t(removed ? 'clear' : 'storageError');
    name.focus();
  });
  if (Object.keys(initial).length) await show(initial);
}
