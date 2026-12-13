// SPDX-License-Identifier: Apache-2.0
const catalog = require('./catalogue.json');
const scopes = ['federal', 'provincial', 'territorial', 'municipal'];
const categories = ['education', 'business'];
const hosts = new Map([
  ['federal', ['www.canada.ca', 'ised-isde.canada.ca']],
  ['provincial', ['studentaid.alberta.ca']],
  ['territorial', ['www.ece.gov.nt.ca']],
  ['municipal', ['www.edmonton.ca']],
]);

function safeSource(raw, scope) {
  if (typeof raw !== 'string' || !/^https:\/\/[a-z0-9.-]+\//.test(raw) ||
      /[\\\s\u0000-\u001f\u007f]/u.test(raw)) return null;
  try {
    const u = new URL(raw);
    return u.protocol === 'https:' && !u.port && !u.username && !u.password &&
      !u.search && !u.hash && hosts.get(scope)?.includes(u.hostname) ? u.href : null;
  } catch { return null; }
}

function validateCatalogue(value) {
  if (value?.schemaVersion !== 1 || !Array.isArray(value.records)) {
    throw new Error('Unsupported discovery catalogue');
  }
  const ids = new Set();
  for (const r of value.records) {
    if (!r || typeof r.id !== 'string' || !/^[a-z0-9-]+$/.test(r.id) || ids.has(r.id) ||
      !scopes.includes(r.scope) || !categories.includes(r.category) || r.status !== 'research' ||
      !['en', 'fr'].every(k => typeof r.label?.[k] === 'string' && r.label[k].trim()) ||
      typeof r.publisher !== 'string' || !r.publisher.trim() || r.sourceLocale !== 'en' ||
      typeof r.reviewedOn !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(r.reviewedOn) ||
      !safeSource(r.source?.default, r.scope) ||
      (r.source?.fr !== undefined && !safeSource(r.source.fr, r.scope))) {
      throw new Error('Invalid research record');
    }
    ids.add(r.id);
  }
  return value.records;
}

function normalized(value) {
  return value.normalize('NFKD').replace(/(\p{Script=Latin})\p{M}+/gu, '$1').toLowerCase()
    .replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim();
}

function createDiscovery(value = catalog, opener) {
  const records = Object.freeze(validateCatalogue(value).map(r => Object.freeze({
    ...r, source: Object.freeze({...r.source}), label: Object.freeze({...r.label}),
  })));
  function find({language = 'en', category = 'all', scope = 'all', query = '', localizedLabels = {}} = {}) {
    if (!['en', 'fr'].includes(language) || !['all', ...categories].includes(category) ||
      !['all', ...scopes].includes(scope) || typeof query !== 'string') return [];
    const terms = normalized(query.slice(0, 100)).split(' ').filter(Boolean);
    return records.filter(r => (category === 'all' || r.category === category) &&
      (scope === 'all' || r.scope === scope) &&
      terms.every(term => normalized((typeof localizedLabels?.[r.id] === 'string' ? localizedLabels[r.id] + ' ' : '') + r.label[language] + ' ' + r.publisher).includes(term)));
  }
  function source(id, language) {
    const record = records.find(r => r.id === id);
    if (!record || !['en', 'fr'].includes(language)) return null;
    const useFrench = language === 'fr' && Boolean(record.source.fr);
    const url = safeSource(useFrench ? record.source.fr : record.source.default, record.scope);
    return url ? {url, language: useFrench ? 'fr' : record.sourceLocale} : null;
  }
  async function open(id, language) {
    const link = source(id, language);
    if (!link || typeof opener !== 'function') return false;
    try { await opener(link.url); return true; } catch { return false; }
  }
  return {find, source, open};
}

module.exports = {createDiscovery, safeSource, validateCatalogue, scopes, categories};
