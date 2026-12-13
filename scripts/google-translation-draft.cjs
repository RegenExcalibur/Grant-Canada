// SPDX-License-Identifier: Apache-2.0
// Maintainer-only tool. Not imported by Expo and not called by CI.
const {execFileSync} = require('node:child_process');
const {createHash} = require('node:crypto');
const {writeFileSync, existsSync} = require('node:fs');
const core = require('../mobile/core-locales.cjs');
const catalogue = require('../mobile/catalogue.json');
const {localeDefinitions} = require('../mobile/locales.cjs');

const MAX_INPUT = 4500;
function makeRequest(localeId, project) {
  const def = localeDefinitions.find(d => d.id === localeId && d.preview);
  if (!def || typeof project !== 'string' || !/^[a-z][a-z0-9-]{4,28}[a-z0-9]$/.test(project)) {
    throw new Error('Use a supported preview locale and a valid Google Cloud project ID.');
  }
  const parent = 'projects/' + project + '/locations/global';
  // Existing author-written UI and labels only. Exclude credit, attribution, locale controls and notices.
  const reserved = new Set(['lang','switch','footer','mark']);
  const entries = Object.entries(core.en).filter(([k]) => !reserved.has(k))
    .map(([key,text])=>['copy.'+key,text])
    .concat(catalogue.records.map(r=>['labels.'+r.id,r.label.en]));
  const contents = entries.map(e=>e[1]);
  const characters = contents.reduce((n,s)=>n+[...s].length,0);
  if (contents.length > 60 || characters > MAX_INPUT) throw new Error('Input exceeds one bounded request.');
  const model = def.id === 'es-419' ? 'translation-llm' : 'nmt';
  return {localeId,keys:entries.map(r=>r[0]),characters,
    endpoint:'https://translate.googleapis.com/v3/' + parent + ':translateText',
    request:{contents,mimeType:'text/plain',sourceLanguageCode:'en',targetLanguageCode:def.googleTarget,
      model:parent+'/models/general/'+model}};
}

async function fetchDraft(plan, {request, approvedCharacters}) {
  if (!Number.isInteger(approvedCharacters) || plan.characters > approvedCharacters ||
    approvedCharacters > MAX_INPUT) throw new Error('Approved input character ceiling missing or insufficient.');
  // Production caller passes only a preflight-built plan.
  const response = await request(plan);
  const rows = response?.translations;
  if (!Array.isArray(rows) || rows.length !== plan.keys.length ||
      !rows.every(r => typeof r?.translatedText === 'string' && r.translatedText.trim() &&
        [...r.translatedText].length <= 1000)) throw new Error('Unexpected translation response.');
  return {state:'REVIEW_REQUIRED',provider:'Google Cloud Translation',locale:plan.localeId,
    inputSha256:createHash('sha256').update(JSON.stringify(plan.request)).digest('hex'),
    fields:Object.fromEntries(rows.map((r,i)=>[plan.keys[i],r.translatedText]))};
}

async function main([mode, id, project, out, max]) {
  if (!['plan','request'].includes(mode)) throw new Error('Usage: node scripts/google-translation-draft.cjs plan LOCALE PROJECT or request LOCALE PROJECT OUTPUT APPROVED_INPUT_CHARACTERS');
  const plan = makeRequest(id,project);
  if (mode === 'plan') {
    console.log(JSON.stringify({mode:'offline',locale:id,fields:plan.keys.length,
      inputCharacters:plan.characters,model:plan.request.model},null,2));
    return;
  }
  if (process.env.CIVITAS_GOOGLE_TRANSLATION_APPROVED !== 'yes' || !out || existsSync(out) || !/^\d+$/.test(max ?? '')) {
    throw new Error('Explicit operator approval, new output path and character ceiling required.');
  }
  const draft = await fetchDraft(plan,{approvedCharacters:Number(max),request:async p=>{
    const token = execFileSync('gcloud',['auth','application-default','print-access-token'],{
      timeout:12000,encoding:'utf8',stdio:['ignore','pipe','ignore']
    }).trim();
    if (!token || /\s/.test(token)) throw new Error('No usable ADC token.');
    const r = await fetch(p.endpoint,{method:'POST',redirect:'error',signal:AbortSignal.timeout(12000),
      headers:{authorization:'Bearer '+token,'content-type':'application/json','x-goog-user-project':project},
      body:JSON.stringify(p.request)});
    if (!r.ok) throw new Error('Cloud Translation returned HTTP '+r.status+'. No automatic retry.');
    return r.json();
  }});
  writeFileSync(out,JSON.stringify(draft,null,2)+'\n',{flag:'wx',mode:0o600});
}

if (require.main===module) main(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1;});
module.exports={makeRequest,fetchDraft};
