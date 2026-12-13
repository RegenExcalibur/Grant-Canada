// SPDX-License-Identifier: Apache-2.0
const {test}=require('node:test'), assert=require('node:assert/strict');
const {guideFor,validate}=require('./guides.cjs');
const {records}=require('./catalogue.json');
const bundle=require('./guide-data.json');
test('every pilot card has a four-section guide in English and French tied to its source',()=>{
 for(const r of records) {
  const en=guideFor(r.id,'en'), fr=guideFor(r.id,'fr');
  assert.equal(en.source,r.source.default);
  assert.equal(en.sections.length,4);
  assert.equal(fr.sections.length,4);
  assert.notEqual(en.sections[0].body,fr.sections[0].body);
 }
});
test('English fallback explicitly disclosed in every additional supported language',()=>{
 for(const lang of ['es-419','zh-Hans','zh-Hant','pa-Guru','ar']){
  const g=guideFor('federal',lang);
  assert.equal(g.language,'en');
  assert.ok(g.fallback);
 }
});
test('grant figures shown only during reviewed period, with all seven threshold rows',()=>{
 assert.equal(guideFor('federal','en','2026-12-12').figures,null);
 const g=guideFor('federal','en','2026-12-13');
 assert.deepEqual(g.figures.rows.at(-1),[7,101797,161321]);
 assert.deepEqual(guideFor('federal','en','2027-07-31').figures.rows[0],[1,38474,69987]);
 assert.equal(guideFor('federal','en','2027-08-01').figures,null);
 assert.equal(guideFor('federal','en','2027-02-30').figures,null);
});
test('directories and older source do not get numeric award or current-intake claims',()=>{
 for(const id of ['edmonton-support','business-supports','nwt-aid']){
  const g=guideFor(id,'en');
  assert.equal(g.figures,null);
  assert.notEqual(g.type,'program');
 }
 assert.match(guideFor('nwt-aid','en').sections.at(-1).body,/no longer updated/);
});
test('guide model rejects partial content, mismatched keys and malformed thresholds',()=>{
 assert.equal(guideFor('unlisted','en'),null);
 const missing=structuredClone(bundle);
 delete missing.guides['alberta-aid'];
 assert.throws(()=>validate(missing));
 const mismatch=structuredClone(bundle);
 mismatch.guides['federal'].en=['Partial'];
 assert.throws(()=>validate(mismatch));
 const threshold=structuredClone(bundle);
 threshold.guides.federal.currentPeriod.incomeRows[0]=[1,69987,38474];
 assert.throws(()=>validate(threshold));
});
