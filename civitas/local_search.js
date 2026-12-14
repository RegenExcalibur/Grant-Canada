// SPDX-License-Identifier: Apache-2.0
// Search terms remain in the document; no storage, fetch, forms or telemetry.
(() => {
  const input=document.getElementById("local-search"), count=document.getElementById("local-count");
  if(!input||!count) return;
  const cards=[...document.querySelectorAll("article[data-discovery]")];
  const norm=s=>s.normalize("NFKD").replace(/\p{M}/gu,"").toLocaleLowerCase(document.documentElement.lang);
  input.addEventListener("input",()=>{
    const q=norm(input.value.slice(0,100)).trim().split(/\s+/).filter(Boolean);
    let n=0;
    for(const card of cards){const hay=norm(card.textContent); card.hidden=!q.every(t=>hay.includes(t)); if(!card.hidden)n++;}
    count.textContent=String(n);
  });
})();
