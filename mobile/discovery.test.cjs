// SPDX-License-Identifier: Apache-2.0
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {createDiscovery, safeSource} = require('./discovery.cjs');
const catalog = require('./catalogue.json');
const d = createDiscovery();
test('research-only and unique; all four jurisdictions represented', () => {
  const rows = d.find();
  assert.equal(rows.length, 7);
  assert.equal(new Set(rows.map(r => r.id)).size, 7);
  assert.equal(new Set(rows.map(r => r.scope)).size, 4);
  assert.ok(rows.every(r => r.status === 'research'));
});
test('accent-insensitive French search with intersected filters', () => {
  assert.equal(d.find({language:'fr',query:'aide etudes',scope:'territorial',category:'education'})[0].id,'nwt-aid');
  assert.deepEqual(d.find({language:'fr',query:'aide etudes',scope:'municipal',category:'education'}),[]);
});
test('education and business routes stay distinct', () => {
  assert.deepEqual(d.find({category:'business',scope:'municipal'}).map(r=>r.id),['edmonton-support']);
  assert.deepEqual(d.find({category:'education',scope:'municipal'}),[]);
});
test('invalid filters and invalid language fail closed', () => {
  assert.deepEqual(d.find({scope:'other'}), []);
  assert.equal(d.source('federal','es'), null);
  assert.equal(d.source('unknown','en'), null);
});
test('chooses verified French URL or declares English fallback', () => {
  assert.match(d.source('federal','fr').url,/\/fr\//);
  assert.equal(d.source('nwt-aid','fr').language,'en');
});
test('source policy rejects off-scope and inexact hosts', () => {
  assert.equal(safeSource('https://www.canada.ca.example.org/','federal'),null);
  assert.equal(safeSource('https://www.edmonton.ca/','federal'),null);
  assert.equal(safeSource('https://www.canada.ca/?query=abc','federal'),null);
});
test('injected opener sees only an exact approved URL and fails safely', async () => {
  const opened = [];
  const a = createDiscovery(undefined, async url => opened.push(url));
  assert.equal(await a.open('edmonton-support','en'), true);
  assert.equal(await a.open('unlisted','en'), false);
  assert.equal(opened.length,1);
  const b = createDiscovery(undefined, async () => {throw new Error('offline');});
  assert.equal(await b.open('federal','en'),false);
});
test('rejects invalid publication states and duplicate IDs', () => {
  const r = catalog.records[0];
  assert.throws(()=>createDiscovery({schemaVersion:1,records:[r,r]}));
  assert.throws(()=>createDiscovery({schemaVersion:1,records:[{...r,status:'current_verified'}]}));
});
