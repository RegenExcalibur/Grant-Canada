// SPDX-License-Identifier: Apache-2.0
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {localeDefinitions,resolveLocale,googleTranslateUrl} = require('./locales.cjs');
const {createDiscovery} = require('./discovery.cjs');
const {makeRequest,fetchDraft} = require('../scripts/google-translation-draft.cjs');

test('exact 7 locale choices use their own scripts and cover every source label',()=>{
  const d=createDiscovery();
  assert.equal(localeDefinitions.length,7);
  assert.equal(new Set(localeDefinitions.map(x=>x.languageTag)).size,7);
  for (const option of localeDefinitions) {
    const locale=resolveLocale(option.id);
    if (locale.preview) {
      assert.ok(locale.copy.translationNotice);
      assert.deepEqual(Object.keys(locale.labels).sort(),d.find().map(x=>x.id).sort());
    }
  }
  assert.notEqual(resolveLocale('zh-Hans').copy.search,resolveLocale('zh-Hant').copy.search);
  assert.equal(resolveLocale('ar').direction,'rtl');
});
test('unavailable locale falls back to English without inferring identity',()=>{
  assert.equal(resolveLocale('missing-locale').id,'en');
  assert.equal(resolveLocale('zh-HK').id,'en');
});
test('search matches Arabic, Chinese and Punjabi text while keeping official link identity',()=>{
  const d=createDiscovery();
  for(const [id,query] of [['ar','إدمونتون'],['zh-Hant','愛民頓'],['pa-Guru','ਐਡਮਿੰਟਨ']]) {
    assert.deepEqual(d.find({query,localizedLabels:resolveLocale(id).labels}).map(x=>x.id),['edmonton-support']);
  }
  assert.equal(d.source('edmonton-support',resolveLocale('ar').sourceLanguage).language,'en');
});
test('Google Translate website handoff contains no data or parameters',()=>{
  const u = new URL(googleTranslateUrl());
  assert.equal(u.origin,'https://translate.google.com');
  assert.equal(u.search,'');
  assert.equal(u.hash,'');
});
test('review draft uses exact region target and only static project-authored strings',()=>{
  const p=makeRequest('es-419','grant-civitas-lab');
  assert.equal(p.request.targetLanguageCode,'es-419');
  assert.match(p.request.model,/translation-llm$/);
  assert.match(p.endpoint,/^https:\/\/translate.googleapis.com\/v3\//);
  assert.ok(p.characters < 4500);
  assert.equal(p.request.contents.some(x=>x.includes('https://')),false);
  assert.throws(()=>makeRequest('es-419','bad/path'));
  assert.throws(()=>makeRequest('xx','grant-civitas-lab'));
});
test('approved cap rejects under-limit request before invoking provider',async()=>{
  const p=makeRequest('ar','grant-civitas-lab');
  let calls=0;
  await assert.rejects(fetchDraft(p,{approvedCharacters:p.characters-1,request:async()=>calls++}));
  assert.equal(calls,0);
});
test('provider response is a review draft, with partial response rejection',async()=>{
  const p=makeRequest('ar','grant-civitas-lab');
  const req=async()=>({translations:p.keys.map(()=>({translatedText:'اختبار'}))});
  assert.equal((await fetchDraft(p,{approvedCharacters:4000,request:req})).state,'REVIEW_REQUIRED');
  await assert.rejects(fetchDraft(p,{approvedCharacters:4000,request:async()=>({translations:[]})}));
});
