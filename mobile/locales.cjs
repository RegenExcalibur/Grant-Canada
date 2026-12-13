// SPDX-License-Identifier: Apache-2.0
const core = require('./core-locales.cjs');
const extra = require('./locale-packs.json');
const requirements = Object.keys(core.en).concat('languageMenu','googleTip','translationNotice');
const localeDefinitions = [
  {id:'en',name:'English (Canada)',languageTag:'en-CA',htmlLanguage:'en',direction:'ltr',sourceLanguage:'en'},
  {id:'fr',name:'Français (Canada)',languageTag:'fr-CA',htmlLanguage:'fr',direction:'ltr',sourceLanguage:'fr'},
  {id:'es-419',name:'Español (América Latina)',languageTag:'es-419',htmlLanguage:'es-419',direction:'ltr',sourceLanguage:'en',googleTarget:'es-419'},
  {id:'zh-Hans',name:'简体中文',languageTag:'zh-Hans',htmlLanguage:'zh-Hans',direction:'ltr',sourceLanguage:'en',googleTarget:'zh-CN'},
  {id:'zh-Hant',name:'繁體中文',languageTag:'zh-Hant',htmlLanguage:'zh-Hant',direction:'ltr',sourceLanguage:'en',googleTarget:'zh-TW'},
  {id:'pa-Guru',name:'ਪੰਜਾਬੀ (ਗੁਰਮੁਖੀ)',languageTag:'pa-Guru',htmlLanguage:'pa-Guru',direction:'ltr',sourceLanguage:'en',googleTarget:'pa'},
  {id:'ar',name:'العربية (الفصحى)',languageTag:'ar',htmlLanguage:'ar',direction:'rtl',sourceLanguage:'en',googleTarget:'ar'},
].map(def => Object.freeze({...def,preview:Boolean(def.googleTarget)}));
Object.freeze(localeDefinitions);
const baseExtra = {
  en:{languageMenu:'Languages and variants',googleTip:'Google Translate opens separately. Copy or enter an official source link there if needed. Do not enter personal information.',translationNotice:''},
  fr:{languageMenu:'Langues et variantes',googleTip:'Google Traduction s’ouvre séparément. Au besoin, saisissez l’adresse d’une source officielle. N’y entrez aucun renseignement personnel.',translationNotice:''}
};
function resolveLocale(id) {
  const def = localeDefinitions.find(l => l.id === id) || localeDefinitions[0];
  const pack = def.preview ? extra[def.id] : {copy:{...core[def.id],...baseExtra[def.id]},labels:{}};
  if (!pack || !requirements.every(k => Object.hasOwn(pack.copy,k) && typeof pack.copy[k] === 'string' &&
      (k === 'translationNotice' && !def.preview || Boolean(pack.copy[k].trim())))) {
    throw new Error('Incomplete locale pack: ' + def.id);
  }
  return {...def,copy:Object.freeze({...pack.copy}),labels:Object.freeze({...pack.labels})};
}

// Explicit external handoff. No query terms, device identifiers, or target URL in the request.
function googleTranslateUrl() {return 'https://translate.google.com/';}
module.exports = {localeDefinitions, resolveLocale, googleTranslateUrl};
