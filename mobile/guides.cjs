// SPDX-License-Identifier: Apache-2.0
const bundle = require('./guide-data.json');
const {records} = require('./catalogue.json');
const sections = ['summary','who','steps','checks'];
const sources = new Map(records.map(r=>[r.id,r.source.default]));
const catalogIds = new Set(sources.keys());
const text = {
 en:{open:'Read funding guide',close:'Close funding guide',summary:'What it offers',who:'Who should look at it',steps:'How to get started',checks:'What to confirm',date:'Summary checked',directory:'Funding directory',program:'Programme guide',reference:'Programme reference',
 year:'2026–27 published figures',cap:'Maximum: CAD $4,200 per academic year or $525 per month of study. The actual amount is assessed by the student aid office.',
 table:'Previous-year gross family income in Canadian dollars. These are reference figures, not an eligibility check.',
 family:'Family size',max:'Maximum-grant threshold',cutoff:'Grant cutoff',expired:'The dated figures are not shown outside their stated period. Consult the current programme information.',
 nonOfficial:'Independent summary. The programme administrator makes the decision.'},
 fr:{open:'Lire le guide de financement',close:'Fermer le guide de financement',summary:'Ce qui est offert',who:'À qui cela s’adresse',steps:'Par où commencer',checks:'Points à confirmer',date:'Résumé vérifié le',directory:'Répertoire de financement',program:'Guide du programme',reference:'Référence sur le programme',
 year:'Chiffres publiés pour 2026–2027',cap:'Maximum : 4 200 $ CA par année scolaire ou 525 $ CA par mois d’études. Le bureau d’aide financière évalue le montant réel.',
 table:'Revenu familial brut de l’année précédente en dollars canadiens. Ces chiffres ne constituent pas une évaluation d’admissibilité.',
 family:'Taille de la famille',max:'Seuil de la bourse maximale',cutoff:'Seuil d’exclusion',expired:'Les chiffres datés ne sont pas affichés en dehors de la période indiquée. Consultez les renseignements actuels.',
 nonOfficial:'Résumé indépendant. L’organisme responsable prend la décision.'},
 'es-419':{open:'Leer la guía de financiamiento',close:'Cerrar la guía de financiamiento',fallback:'La guía completa está en inglés. Puedes cambiar a francés con el selector.'},
 'zh-Hans':{open:'阅读资助指南',close:'关闭资助指南',fallback:'完整指南以英语显示。您也可以通过语言菜单切换到法语。'},
 'zh-Hant':{open:'閱讀資助指南',close:'關閉資助指南',fallback:'完整指南以英文顯示。您也可以透過語言選單切換至法文。'},
 'pa-Guru':{open:'ਵਿੱਤੀ ਸਹਾਇਤਾ ਗਾਈਡ ਪੜ੍ਹੋ',close:'ਵਿੱਤੀ ਸਹਾਇਤਾ ਗਾਈਡ ਬੰਦ ਕਰੋ',fallback:'ਪੂਰੀ ਗਾਈਡ ਅੰਗਰੇਜ਼ੀ ਵਿੱਚ ਹੈ। ਤੁਸੀਂ ਭਾਸ਼ਾ ਮੀਨੂ ਤੋਂ ਫ਼ਰਾਂਸੀਸੀ ਵੀ ਚੁਣ ਸਕਦੇ ਹੋ।'},
 ar:{open:'اقرأ دليل التمويل',close:'أغلق دليل التمويل',fallback:'الدليل الكامل باللغة الإنجليزية. يمكنك أيضًا اختيار الفرنسية من قائمة اللغات.'},
};
function iso(s) {
 if (typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
 const n=Date.parse(s+'T00:00:00Z');
 return Number.isFinite(n) && new Date(n).toISOString().slice(0,10)===s;
}
function validate(input) {
 if(input?.schemaVersion!==1||!iso(input.checkedOn)||!input.guides||Object.keys(input.guides).length!==catalogIds.size) throw Error('Invalid guide bundle');
 for(const [id,r] of Object.entries(input.guides)) {
  if(!catalogIds.has(id)||!['program','directory','reference'].includes(r?.type)||
     !['en','fr'].every(l=>Array.isArray(r[l])&&r[l].length===sections.length&&r[l].every(x=>typeof x==='string'&&x.trim()&&x.length<=800))) throw Error('Invalid grant guide');
  if(r.currentPeriod!==undefined) {
   const p=r.currentPeriod;
   if(id!=='federal'||!p||!iso(p.from)||!iso(p.until)||p.from>p.until||!Array.isArray(p.incomeRows)||p.incomeRows.length!==7||
    !p.incomeRows.every((row,i)=>Array.isArray(row)&&row.length===3&&row.every(Number.isSafeInteger)&&row[0]===i+1&&row[1]>0&&row[2]>row[1])) throw Error('Invalid dated figures');
  }
 }
}
validate(bundle);
function guideFor(id,locale,day=new Date().toISOString().slice(0,10)) {
 if(!catalogIds.has(id))return null;
 const language=locale==='fr'?'fr':'en', t=text[language];
 const ui=Object.hasOwn(text,locale)?text[locale]:text.en;
 const r=bundle.guides[id],p=r.currentPeriod;
 // Conservative: never show date-bound values before source review, outside the period,
 // or when the app cannot derive a valid calendar date.
 const current=p&&iso(day)&&day>=bundle.checkedOn&&day>=p.from&&day<=p.until;
 return {
  source:sources.get(id),type:r.type,checkedOn:bundle.checkedOn,language,
  open:ui.open,close:ui.close,fallback:ui.fallback??null,
  sections:sections.map((key,i)=>({key,title:t[key],body:r[language][i]})),
  title:t[r.type], dateLabel:t.date, nonOfficial:t.nonOfficial,
  figures: current?{from:p.from,until:p.until,rows:p.incomeRows.map(row=>[...row]),
   year:t.year,cap:t.cap,table:t.table,family:t.family,max:t.max,cutoff:t.cutoff}:null,
  expired:p&&!current?t.expired:null
 };
}
module.exports={guideFor,validate};
