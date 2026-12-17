/* 올릿 제품 가이드 — 정적 사이트 (빌드 없음)
   주소 규칙 (해시 라우팅, catalog.js 의 브랜드 code·제품 id 사용 → 이름이 바뀌어도 링크 유지)
   #/                         홈
   #/common                   전 브랜드 공통 QnA
   #/b/slm                    브랜드 페이지
   #/p/slm-07[/섹션]           제품 페이지 (섹션: kp | usage | faq=제품별 QnA | star=FAQ(즐겨찾기))
   옛 주소 #/b/브랜드명, #/p/브랜드명/제품명[/섹션] 은 새 주소로 바꿔서 열림
   #/search/검색어             검색 결과
*/
(function(){
const SITE = window.SITE || {};
const G = window.GUIDE;
const $ = id => document.getElementById(id);

/* ───── 데이터 정규화 ───── */
G.brands.forEach(b=>{
  b.code = b.code || b.name;   // code·id 가 없는 새 항목은 이름으로 대체
  b.commonFaq = b.commonFaq || [];
  b.cats = b.cats || [];
  b.cats.forEach(c=>c.products.forEach(p=>{
    p.brand = b; p.cat = c.name || null; p.id = p.id || p.name;
    p.kp = (p.kp||'').trim();
    p.usage = p.usage || []; p.faq = p.faq || []; p.images = p.images || [];
  }));
  b.products = b.cats.flatMap(c=>c.products);
});
G.common = G.common || {faq:[]};
G.appendix = G.appendix || [];
// 사업자 → 브랜드 묶음 (companies에 없는 브랜드는 '기타'로)
G.companies = (G.companies||[]).map(c=>({name:c.name, brands:c.brands.map(n=>G.brands.find(b=>b.name===n)).filter(Boolean)}));
const listed = new Set(G.companies.flatMap(c=>c.brands));
const rest = G.brands.filter(b=>!listed.has(b));
if(rest.length) G.companies.push({name:'기타', brands:rest});
G.companies.forEach(c=>c.brands.forEach(b=>b.company=c.name));
// 사이드바 표시용 짧은 이름 (브랜드명으로 시작하면 생략)
const shortName = p => p.name.startsWith(p.brand.name+' ') ? p.name.slice(p.brand.name.length+1) : p.name;
const findBrand = n => G.brands.find(b=>b.code===n) || G.brands.find(b=>b.name===n);
const findProductById = id => G.brands.flatMap(b=>b.products).find(p=>p.id===id);
const findProduct = (bn,pn) => { const b=findBrand(bn); return b && b.products.find(p=>p.name===pn); };

/* ───── 맨 위로 버튼 ───── */
(function(){
  const b=document.createElement('button'); b.className='to-top'; b.type='button'; b.title='맨 위로'; b.setAttribute('aria-label','맨 위로'); b.textContent='↑';
  b.onclick=()=>window.scrollTo({top:0,behavior:'smooth'});
  const sync=()=>b.classList.toggle('show', window.scrollY>400);
  window.addEventListener('scroll', sync, {passive:true});
  (document.body ? document.body.appendChild(b) : document.addEventListener('DOMContentLoaded',()=>document.body.appendChild(b)));
  sync();
})();

/* ───── 유틸 ───── */
const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const enc = s => encodeURIComponent(s);
function richText(s, q){
  // 빈 줄 기준으로 문단을 나눠 문단 사이 간격을 CSS로 조절 (원문·복사 내용은 그대로)
  const blocks = String(s||'').replace(/\r/g,'').replace(/^\n+|\n+$/g,'').split(/\n[ \t]*\n+/);
  const h = blocks.map(b => {
    const raw = b.replace(/^\n+|\n+$/g,'');
    // 표: 모든 줄이 '|'로 시작하면 표로 (첫 줄은 머리행)
    const rows = raw.split('\n');
    if (rows.length > 1 && rows.every(r => /^\s*\|.*\|\s*$/.test(r))) {
      const cells = r => r.trim().replace(/^\||\|$/g,'').split('|').map(c => c.trim());
      const [head, ...body] = rows.map(cells);
      return `<div class="tbl-wrap"><table class="tbl"><thead><tr>${head.map(c=>`<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${body.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
    }
    let t = esc(raw);
    // [보이는 글자](주소) 링크 → 글자에 링크, 그 외 주소는 그대로 링크
    const L = [];
    t = t.replace(/\[([^\]\n]+)\]\((https?:\/\/[^)\s]+)\)/g, (m, a, u) => `\u0000${L.push([a,u])-1}\u0001`);
    // 아주 긴 주소는 '제목:' 뒤에서 줄바꿈 — 같은 줄에 두면 양쪽 정렬 때문에 앞 글자 사이가 크게 벌어짐
    t = t.replace(/:[ \t]+(https?:\/\/[^\s<\u0000\u0001]{80,})/g, ':\n$1');
    t = t.replace(/(https?:\/\/[^\s<\u0000\u0001]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
    t = t.replace(/\u0000(\d+)\u0001/g, (m, i) => `<a class="lnk" href="${L[i][1]}" target="_blank" rel="noopener">${L[i][0]} ↗</a>`);
    t = t.replace(/^([ \t]*\[(?:CHECK|STEP) ?\d+\])/gm, '<b class="lbl">$1</b>');
    t = t.replace(/^(⚠️[^\n]*)$/gm, '<span class="warn-line">$1</span>');   // ⚠️로 시작하는 줄은 강조 (핵심 규정)
    // 본문 소제목 줄(주제 이모지 + 짧은 제목, 문장 아님)은 굵게
    t = t.replace(/^([ \t]*)((?:\p{Extended_Pictographic}\uFE0F?|[①-⑳])[^\n]{1,28})$/gmu, (m0, ind, body) => /[.?!다요]\s*$/.test(body) || /:\s*\S/.test(body) || body.startsWith('👉') ? m0 : `${ind}<b class="subh">${body}</b>`);
    return `<p>${t}</p>`;
  }).join('');
  return q ? highlight(h, q) : h;
}
function highlight(html, q){
  const terms = tokens(q); if(!terms.length) return html;
  const re = new RegExp('('+terms.map(t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')','gi');
  // 태그 바깥 텍스트에만 표시
  return html.split(/(<[^>]+>)/).map(part => part.startsWith('<') ? part : part.replace(re,'<mark>$1</mark>')).join('');
}
const tokens = q => (q||'').toLowerCase().split(/\s+/).filter(Boolean);
const badge = p => p.discontinued ? '<span class="badge-dc">단종</span>'
  : p.lifecycle === '단종예정' ? '<span class="badge-dc badge-pre">단종 예정</span>' : '';
const pLink = (p,sec) => `#/p/${enc(p.id)}${sec?'/'+sec:''}`;
const bLink = b => `#/b/${enc(b.code)}`;

let copyBuf = [];
function toast(msg){ const t=$('toast'); t.textContent=msg||'복사됨'; t.classList.add('show'); clearTimeout(toast._t); toast._t=setTimeout(()=>t.classList.remove('show'),1000); }
function copy(text, msg){
  text = String(text).replace(/\[([^\]\n]+)\]\((https?:\/\/[^)\s]+)\)/g, '$1: $2');   // 링크는 '글자: 주소'로 복사
  const done = () => toast(msg);
  if(navigator.clipboard && window.isSecureContext){ navigator.clipboard.writeText(text).then(done, ()=>fallback()); }
  else fallback();
  function fallback(){ const ta=document.createElement('textarea'); ta.value=text; document.body.appendChild(ta); ta.select(); try{document.execCommand('copy');}catch(e){} ta.remove(); done(); }
}
window.__copyIdx = i => copy(copyBuf[i]);
window.__copyLink = h => copy(location.href.split('#')[0]+h, '링크 복사됨');

/* ───── 카드 ───── */
function imagesHTML(imgs){
  if(!imgs || !imgs.length) return '';
  return `<div class="imgs">${imgs.map(im=>`<figure><img src="${esc(im.src)}" alt="${esc(im.caption||'')}" loading="lazy">${im.caption?`<figcaption>${esc(im.caption)}</figcaption>`:''}</figure>`).join('')}</div>`;
}
function usageCard(u, q){
  const i = copyBuf.push(u.body)-1;
  return `<div class="card" data-t="${esc(u.title)}"><div class="card-h"><span>${esc(u.title)}${u.when?`<span class="when">${esc(u.when)}</span>`:''}</span>
    <button class="btn" onclick="__copyIdx(${i})">복사</button></div>
    <div class="card-b">${richText(u.body,q)}</div>${imagesHTML(u.images)}</div>`;
}
/* ───── 즐겨찾기(★) — 이 브라우저에만 저장 (다른 PC·브라우저에선 비어 있음) ───── */
const STAR_KEY = 'pg-stars-v1';
let stars;
try{ stars = new Set(JSON.parse(localStorage.getItem(STAR_KEY)||'[]')); }catch(e){ stars = new Set(); }
const saveStars = () => { try{ localStorage.setItem(STAR_KEY, JSON.stringify([...stars])); }catch(e){} };
const starKey = (pid, f) => pid+'::'+f.q;
let starBuf = [];
window.__star = (i, el) => {
  const k = starBuf[i]; if(!k) return;
  stars.has(k) ? stars.delete(k) : stars.add(k); saveStars();
  if(parse().sec==='star'){ const y=window.scrollY; render(); window.scrollTo(0,y); return; }
  const on = stars.has(k);
  document.querySelectorAll('[data-sk]').forEach(b=>{ if(starBuf[+b.dataset.sk]!==k) return; b.classList.toggle('on',on); b.textContent=on?'★':'☆'; b.title=on?'FAQ에서 빼기':'FAQ에 추가 (즐겨찾기)'; });
  const pid = k.split('::')[0], c = document.getElementById('star-cnt');
  if(c){ const n=[...stars].filter(x=>x.startsWith(pid+'::')).length; c.textContent=n; c.parentNode.classList.toggle('empty',n===0); }
};
function faqCard(f, q, open, pid){
  const i = copyBuf.push(f.a)-1;
  let star = '';
  if(pid){ const k=starKey(pid,f), si=starBuf.push(k)-1, on=stars.has(k);
    star = `<button class="btn star${on?' on':''}" data-sk="${si}" title="${on?'FAQ에서 빼기':'FAQ에 추가 (즐겨찾기)'}" onclick="__star(${si},this)">${on?'★':'☆'}</button>`; }
  return `<div class="card faq${open?'':' closed'}" data-t="${esc(f.q)}"><div class="card-h" onclick="if(event.target.closest('button'))return;this.parentNode.classList.toggle('closed')">
    <span class="q">${q?highlight(esc(f.q),q):esc(f.q)}</span>
    <span class="card-btns">${star}<button class="btn" onclick="__copyIdx(${i})">복사</button></span></div>
    <div class="card-b">${f.aka&&f.aka.length?`<div class="aka">같은 질문 다른 표현 · ${f.aka.map(esc).join(' / ')}</div>`:''}${richText(f.a,q)}</div>${imagesHTML(f.images)}</div>`;
}
function faqList(list, q, open, idp, pid){
  if(!list.length) return '';
  const hasG = list.some(f=>f.group);
  if(!hasG) return list.map(f=>faqCard(f,q,open,pid)).join('');
  const groups=[]; list.forEach(f=>{ const g=f.group||'그 외 기타'; let x=groups.find(y=>y.g===g); if(!x) groups.push(x={g,items:[]}); x.items.push(f); });
  const chips = groups.length>1 ? `<div class="faq-chips">${groups.map((x,i)=>`<a class="chip" onclick="document.getElementById('${idp}-g${i}').scrollIntoView({behavior:'smooth',block:'start'})">${esc(x.g)} <span>${x.items.length}</span></a>`).join('')}</div>` : '';
  return chips + groups.map((x,i)=>`<div class="faq-group" id="${idp}-g${i}">${esc(x.g)}</div>`+x.items.map(f=>faqCard(f,q,open,pid)).join('')).join('');
}
const foldTools = `<span class="tools"><button class="btn ghost" onclick="this.closest('.sec').querySelectorAll('.card.faq').forEach(c=>c.classList.remove('closed'))">모두 펼치기</button><button class="btn ghost" onclick="this.closest('.sec').querySelectorAll('.card.faq').forEach(c=>c.classList.add('closed'))">모두 접기</button></span>`;

/* ───── 사이드바 ───── */
const FOLD_CAT_BRANDS = ['슬룸'];   // 부위·라인업을 접어서 보여줄 브랜드
const catOpen = new Set();          // 사용자가 펼친 부위 (화면 이동해도 유지)
document.addEventListener('toggle', e => { const d=e.target; if(d.classList && d.classList.contains('sb-catd')){ d.open ? catOpen.add(d.dataset.k) : catOpen.delete(d.dataset.k); } }, true);
function renderSidebar(r){
  let h = `<a class="sb-link ${r.view==='home'?'active':''}" href="#/">🏠 홈</a>
    <a class="sb-link ${r.view==='common'?'active':''}" href="#/common">🌐 전 브랜드 공통 QnA</a>`;
  G.companies.forEach(co=>{
    h += `<div class="sb-company">${esc(co.name)}</div>`;
    co.brands.forEach(b=>{
      const curB = r.brand===b.name;
      h += `<details class="sb-brand" ${curB?'open':''}><summary class="${curB&&r.view==='brand'?'active':''}"><span class="nm">${esc(b.name)}</span><span class="ct">${b.products.length}</span></summary>
`;
      const foldCats = FOLD_CAT_BRANDS.includes(b.name);   // 슬룸: 부위만 보이고 눌러서 펼치기 (채널톡 방식)
      const onB = part => curB && r.view==='brand' && r.part===part ? 'active' : '';
      h += foldCats
        ? `<a class="sb-item sub ${onB('faq')}" href="${bLink(b)}/faq"><span>· 공통 QnA</span></a>`
        : `<a class="sb-item sub ${onB(null)}" href="${bLink(b)}"><span>· ${esc(b.name)} 전체 보기${b.commonFaq.length?' / 공통 QnA':''}</span></a>`;
      b.cats.forEach((c,ci)=>{
        const items = c.products.map(p=>{
          const act = r.view==='product' && curB && r.product===p.name;
          return `<a class="sb-item ${act?'active':''}" href="${pLink(p)}" title="${esc(p.name)}"><span>${esc(shortName(p))}</span>${badge(p)}</a>`;
        }).join('');
        if(foldCats && c.name){
          const key = b.name+'|'+c.name;
          const hasAct = curB && ((r.view==='product' && c.products.some(p=>p.name===r.product)) || (r.view==='brand' && r.part===ci));
          h += `<details class="sb-catd" data-k="${esc(key)}" ${(hasAct||catOpen.has(key))?'open':''}><summary class="sb-cat">${esc(c.name)}<span class="ct">${c.products.length}</span></summary><a class="sb-item ${onB(ci)}" href="${bLink(b)}/c/${ci}"><span>${esc(c.name)} 전체 보기</span></a>${items}</details>`;
        } else {
          if(c.name) h += `<div class="sb-cat">${esc(c.name)}</div>`;
          h += items;
        }
      });
      h += `</details>`;
    });
  });
  if(G.appendix.length) h += `<div class="sb-sep sb-sep-apx"></div><div class="sb-apx-title">📎 부록</div>`+G.appendix.map(a=>`<a class="sb-apx-item ${r.view==='appendix'&&r.id===a.id?'active':''}" href="#/a/${enc(a.id)}">${esc(a.title)}</a>`).join('');
  h = `<div class="sb-main">${h}</div>`;
  $('sidebar').innerHTML = h;
  const act = $('sidebar').querySelector('.sb-item.active');
  if(act && r.scrollSidebar) act.scrollIntoView({block:'center'});
}

/* ───── 화면들 ───── */
function viewHome(){
  const all = G.brands.flatMap(b=>b.products);
  let h = `<div class="hero"><h1>올릿 제품 가이드</h1><p>올릿 전 브랜드 제품 정보와 고객 응대 기준을 정리한 사이트입니다.</p><ul class="hero-guide"><li>제품별 핵심 특징, 사용법, QnA를 확인할 수 있습니다. 답변은 복사해서 그대로 쓰거나 활용할 수 있습니다.</li><li>상단 🔍 검색창에 제품명이나 궁금한 키워드를 입력해 찾아보세요.</li><li>A/S·100% 환불 이벤트 등 브랜드 공통 정책은 왼쪽 메뉴의 📎 부록에서 확인하세요.</li><li>이 사이트에 없는 내용이나 관련 질문은 슬랙 #2_ask_cx 채널로 CX팀에 남겨주세요.</li></ul></div>
`;
  G.companies.forEach(co=>{
    h += `<div class="h2">${esc(co.name)}</div><div class="grid">`;
    co.brands.forEach(b=>{
      h += `<a class="tile" href="${bLink(b)}"><b>${esc(b.name)}</b><small>제품 ${b.products.length}개${b.cats.some(c=>c.name)?` · ${b.cats.filter(c=>c.name).map(c=>esc(c.name)).join(' · ')}`:''}</small></a>`;
    });
    h += `</div>`;
  });
  if(SITE.showStatus){
    h += `<div class="h2">데이터 등록 현황 <span style="font-size:11px;color:var(--ink-faint);font-weight:500">(내부 확인용)</span></div>
      <table class="stat"><tr><th>브랜드</th><th>제품 수</th><th>키포인트</th><th>사용법·유의사항</th><th>QnA 보유 제품</th><th>QnA 문항</th></tr>`;
    G.companies.flatMap(c=>c.brands).forEach(b=>{
      const ps=b.products;
      h += `<tr><td><a href="${bLink(b)}">${esc(b.name)}</a></td><td class="n">${ps.length}</td>
        <td class="n">${ps.filter(p=>p.kp).length}</td><td class="n">${ps.filter(p=>p.usage.length).length}</td>
        <td class="n">${ps.filter(p=>p.faq.length).length}</td><td class="n">${ps.reduce((s,p)=>s+p.faq.length,0)+b.commonFaq.length}</td></tr>`;
    });
    h += `<tr><td><b>합계</b></td><td class="n"><b>${all.length}</b></td><td class="n">${all.filter(p=>p.kp).length}</td><td class="n">${all.filter(p=>p.usage.length).length}</td><td class="n">${all.filter(p=>p.faq.length).length}</td><td class="n">${all.reduce((s,p)=>s+p.faq.length,0)}</td></tr></table>`;
  }
  return h + foot();
}
function viewCommon(){
  return `<div class="crumb"><a href="#/">홈</a> › <b>전 브랜드 공통 QnA</b></div>
    <div class="p-title">🌐 전 브랜드 공통 QnA</div>
    <div class="p-meta">브랜드와 무관한 문의 · ${esc(SITE.placeholderHint||'')}</div>
    <div class="sec"><div class="sec-h">❓ 자주 묻는 질문 ${foldTools}</div>${G.common.faq.map(f=>faqCard(f)).join('')||'<div class="empty-box">등록된 내용 없음</div>'}</div>`;
}
function viewAppendix(a){
  let h = `<div class="crumb"><a href="#/">홈</a> › 부록 › <b>${esc(a.title)}</b></div><div class="p-title">📎 ${esc(a.title)}</div>
    <div class="p-meta">${esc(a.intro||'')}</div>`;
  if(!a.sections.length) return h + `<div class="empty-box">등록된 내용 없음</div>`;
  // 브랜드별로 묶어서 표시 (brand 없으면 '공통')
  const groups = [];
  a.sections.forEach(sec=>{ const k=sec.brand||'공통'; let g=groups.find(x=>x.k===k); if(!g) groups.push(g={k,items:[]}); g.items.push(sec); });
  groups.forEach(g=>{
    h += `<div class="sec"><div class="sec-h">${esc(g.k)}</div>${g.items.map(it=>usageCard({title:it.title,when:it.when,body:it.body,images:it.images})).join('')}</div>`;
  });
  return h;
}
function viewBrand(b, part){
  const crumb = t => `<div class="crumb"><a href="#/">홈</a> › ${esc(b.company)} › <a href="${bLink(b)}">${esc(b.name)}</a> › <b>${esc(t)}</b></div>`;
  if(part==='faq') return crumb('공통 QnA')+`<div class="p-title">${esc(b.name)} 공통 QnA</div><div class="sec">${b.commonFaq.length?`<div class="sec-h">❓ ${esc(b.name)} 공통 QnA ${foldTools}</div>`+faqList(b.commonFaq,null,false,'bf'):'<div class="empty-box">등록된 내용 없음</div>'}</div>`;
  if(part!=null){
    const c = b.cats[part];
    return crumb(c.name)+`<div class="p-title">${esc(b.name)} · ${esc(c.name)}</div><div class="p-meta">제품 ${c.products.length}개</div><div class="grid">`
      + c.products.map(p=>`<a class="tile" href="${pLink(p)}"><b>${esc(p.name)} ${badge(p)}</b><small>${p.kp?esc(p.kp.slice(0,48))+'…':'키포인트 미등록'}</small></a>`).join('') + `</div>`;
  }
  let h = `<div class="crumb"><a href="#/">홈</a> › ${esc(b.company)} › <b>${esc(b.name)}</b></div><div class="p-title">${esc(b.name)}</div>
    <div class="p-meta">제품 ${b.products.length}개</div>`;
  if(FOLD_CAT_BRANDS.includes(b.name)){   // 제품이 많은 브랜드: 전 제품 카드 대신 부위별 바로가기 + 공통 QnA
    h += `<div class="h2">부위별 제품</div><div class="grid">` + b.cats.map((c,ci)=>`<a class="tile" href="${bLink(b)}/c/${ci}"><b>${esc(c.name)}</b><small>제품 ${c.products.length}개</small></a>`).join('') + `</div>`;
    if(b.commonFaq.length) h += `<div class="sec"><div class="sec-h">❓ ${esc(b.name)} 공통 QnA ${foldTools}</div>${faqList(b.commonFaq,null,false,'bf')}</div>`;
    return h;
  }
  if(b.commonFaq.length) h += `<div class="sec"><div class="sec-h">❓ ${esc(b.name)} 공통 QnA ${foldTools}</div>${faqList(b.commonFaq,null,false,'bf')}</div>`;
  b.cats.forEach(c=>{
    h += `<div class="h2">${c.name?esc(c.name):'제품'}</div><div class="grid">`;
    c.products.forEach(p=>{
      h += `<a class="tile" href="${pLink(p)}"><b>${esc(p.name)} ${badge(p)}</b><small>${p.kp?esc(p.kp.slice(0,48))+'…':'키포인트 미등록'}</small></a>`;
    });
    h += `</div>`;
  });
  return h;
}
function viewProduct(p, sec){
  const b = p.brand;
  const starred = p.faq.filter(f=>stars.has(starKey(p.id,f)));
  const tabs = [['','전체',null],['kp','키포인트',p.kp?1:0],['usage','사용법·유의사항',p.usage.length],['faq','QnA',p.faq.length],['star','FAQ',starred.length]];
  let h = `<div class="crumb"><a href="#/">홈</a> › ${esc(b.company)} › <a href="${bLink(b)}">${esc(b.name)}</a>${p.cat?' › '+esc(p.cat):''} › <b>${esc(p.name)}</b></div>
    <div class="p-title">${esc(p.name)}${p.formerName?` <span class="former">(구 ${esc(p.formerName)})</span>`:''} ${badge(p)}</div>
    <div class="p-meta">${esc(b.name)}${b.commonFaq.length?` · 브랜드 공통 문의(어댑터·충전 등)는 <a href="${bLink(b)}${FOLD_CAT_BRANDS.includes(b.name)?'/faq':''}">${esc(b.name)} 공통 QnA</a> 참고`:''}</div>`;
  if(SITE.showStaffNotes && p.staffNote) h += `<div class="staff-note">${esc(p.staffNote)}</div>`;
  h += `<nav class="tabs">${tabs.map(([k,l,c])=>`<a class="tab ${(sec||'')===k?'active':''} ${c===0?'empty':''}" href="${pLink(p,k)}">${l}${c!==null?`<span class="cnt"${k==='star'?' id="star-cnt"':''}>${c}</span>`:''}</a>`).join('')}</nav>`;
  const show = k => !sec || sec===k;
  const linkBtn = k => `<button class="btn ghost" onclick="__copyLink('${pLink(p,k)}')">🔗 링크 복사</button>`;
  if(show('kp')) h += `<div class="sec" id="s-kp"><div class="sec-h">🔑 제품 키포인트 <span class="tools">${p.kp?`<button class="btn" onclick="__copyIdx(${copyBuf.push(p.kp)-1})">복사</button>`:''}${linkBtn('kp')}</span></div>
      ${p.kp?`<div class="kp">${richText(p.kp)}</div>${imagesHTML(p.images)}`:'<div class="empty-box">등록된 키포인트 없음</div>'}</div>`;
  if(show('usage')) h += `<div class="sec" id="s-usage"><div class="sec-h">📖 사용법 · 유의사항 <span class="tools">${linkBtn('usage')}</span></div>
      ${p.usage.length?p.usage.map(u=>usageCard(u)).join(''):'<div class="empty-box">등록된 사용법 없음</div>'}</div>`;
  if(show('faq')) h += `<div class="sec" id="s-faq"><div class="sec-h">💬 제품별 QnA <span class="tools">${p.faq.length?foldTools.replace(/^<span class="tools">|<\/span>$/g,''):''}${linkBtn('faq')}</span></div>
      ${p.faqSource?`<div class="src-note">출처: ${esc(p.faqSource)}</div>`:''}${p.faq.length?faqList(p.faq,null,false,'pf',p.id):'<div class="empty-box">등록된 QnA 없음</div>'}</div>`;
  if(sec==='star' || (!sec && starred.length)) h += `<div class="sec" id="s-star"><div class="sec-h">⭐ FAQ <span class="tools">${linkBtn('star')}</span></div>
      <div class="src-note">제품별 QnA에서 ☆를 눌러 즐겨찾기한 질문 · 이 PC 이 브라우저에만 저장됨</div>
      ${starred.length?starred.map(f=>faqCard(f,null,false,p.id)).join(''):'<div class="empty-box">즐겨찾기한 질문 없음 — 제품별 QnA 질문 오른쪽 ☆를 누르면 여기에 모임</div>'}</div>`;
  return h;
}

/* ───── 검색 ───── */
function search(q){
  const ts = tokens(q); if(!ts.length) return [];
  const hit = s => { const l=(s||'').toLowerCase(); return ts.every(t=>l.includes(t)); };
  const out = [];
  G.appendix.forEach(ap=>ap.sections.forEach(sec=>{ if(hit(ap.title+' '+(sec.brand||'')+' '+sec.title+' '+sec.body)) out.push({type:'usage',where:'부록 › '+ap.title+(sec.brand?' › '+sec.brand:''),title:sec.title,body:sec.body,href:'#/a/'+enc(ap.id)}); }));
  G.common.faq.forEach(f=>{ if(hit(f.q+' '+f.a)) out.push({type:'faq',where:'전 브랜드 공통',title:f.q,body:f.a,href:'#/common'}); });
  G.brands.forEach(b=>{
    b.commonFaq.forEach(f=>{ if(hit(b.name+' '+f.q+' '+(f.aka||[]).join(' ')+' '+f.a)) out.push({type:'faq',where:b.name+' 공통',title:f.q,body:f.a,href:bLink(b)+(FOLD_CAT_BRANDS.includes(b.name)?'/faq':'')}); });
    b.products.forEach(p=>{
      const ctx = b.name+' '+p.name+' ';
      if(hit(ctx+(p.cat||'')+' '+(p.aka||[]).join(' '))) out.push({type:'product',where:b.name+(p.cat?' › '+p.cat:''),title:p.name+(p.discontinued?' (단종)':''),body:p.kp,href:pLink(p)});
      else if(p.kp && hit(ctx+p.kp)) out.push({type:'kp',where:b.name+' › '+p.name,title:'키포인트',body:p.kp,href:pLink(p,'kp')});
      p.usage.forEach(u=>{ if(hit(ctx+u.title+' '+(u.when||'')+' '+u.body)) out.push({type:'usage',where:b.name+' › '+p.name,title:u.title,body:u.body,href:pLink(p,'usage')}); });
      p.faq.forEach(f=>{ if(hit(ctx+f.q+' '+(f.aka||[]).join(' ')+' '+f.a)) out.push({type:'faq',where:b.name+' › '+p.name,title:f.q,body:f.a,href:pLink(p,'faq')}); });
    });
  });
  return out;
}
function snippet(body, q){
  if(!body) return '';
  const l=body.toLowerCase(); const t=tokens(q).find(t=>l.includes(t));
  const i = t ? Math.max(0,l.indexOf(t)-30) : 0;
  return ((i>0?'…':'')+body.slice(i, i+160)).replace(/\s*\n+\s*/g,' ');
}
function viewSearch(q){
  const res = search(q);
  const groups = [['product','제품'],['faq','QnA'],['usage','사용법 · 유의사항 · 부록'],['kp','키포인트 본문']];
  let h = `<div class="crumb"><a href="#/">홈</a> › <b>검색</b></div><div class="p-title">"${esc(q)}" 검색 결과</div>
    <div class="p-meta">${res.length}건 · 띄어쓰기로 여러 단어를 넣으면 모두 포함된 항목만 표시</div>`;
  if(!res.length) return h + `<div class="empty-box">결과 없음 · 제품명 일부나 다른 표현으로 검색해볼 것</div>`;
  groups.forEach(([k,l])=>{
    const rs = res.filter(r=>r.type===k); if(!rs.length) return;
    h += `<div class="res-group"><div class="h2">${l} <span style="color:var(--ink-faint);font-weight:500">${rs.length}</span></div>`;
    rs.slice(0,80).forEach(r=>{
      h += `<a class="res" href="${r.href}" data-jt="${esc(r.type==='product'||r.type==='kp'?'':r.title)}"><div class="where">${esc(r.where)}</div><div class="t">${highlight(esc(r.title),q)}</div>${r.body?`<div class="snip">${highlight(esc(snippet(r.body,q)),q)}</div>`:''}</a>`;
    });
    h += `</div>`;
  });
  return h;
}
const foot = () => `<div class="foot">데이터 기준: ${esc(SITE.dataUpdated||'')}</div>`;

/* ───── 라우터 ───── */
function parse(){
  const parts = location.hash.replace(/^#\/?/,'').split('/').map(s=>{ try{return decodeURIComponent(s);}catch(e){return s;} });
  const [v,a,b2,c] = parts;
  if(v==='common') return {view:'common'};
  if(v==='a' && a) return {view:'appendix',id:a};
  // 브랜드·제품은 이름으로 풀어 돌려줌 (화면 쪽 비교는 이름 기준). 옛 한글 주소면 새 주소로 교체
  const canon = (h, r) => { if(location.hash!==h) history.replaceState(null,'',h); return r; };
  if(v==='b' && a){
    const b=findBrand(a); if(!b) return {view:'brand',brand:a};
    const part = b2==='faq' ? 'faq' : (b2==='c' && b.cats[+c]) ? +c : null;   // 공통 QnA만 / 부위 하나만
    return canon(bLink(b)+(part==='faq'?'/faq':part!==null?'/c/'+part:''), {view:'brand',brand:b.name,part});
  }
  if(v==='p' && a){
    let p=findProductById(a), sec=b2||'';
    if(!p && b2){ p=findProduct(a,b2); sec=c||''; }
    return p ? canon(pLink(p,sec), {view:'product',brand:p.brand.name,product:p.name,sec}) : {view:'product',brand:a,product:b2||a,sec:''};
  }
  if(v==='search') return {view:'search',q:parts.slice(1).join('/')};
  return {view:'home'};
}
let lastKey = '';
function render(){
  const r = parse(); copyBuf = []; starBuf = [];
  const key = r.view+'|'+(r.brand||'')+'|'+(r.product||'')+'|'+(r.part??'');
  r.scrollSidebar = lastKey==='';   // 링크로 처음 열 때만 선택 항목으로 이동, 클릭 이동 중엔 사이드바 위치 유지
  let h;
  if(r.view==='common') h = viewCommon();
  else if(r.view==='appendix'){ const ap=G.appendix.find(x=>x.id===r.id); h = ap?viewAppendix(ap):notFound(); }
  else if(r.view==='brand'){ const b=findBrand(r.brand); h = b?viewBrand(b,r.part):notFound(); }
  else if(r.view==='product'){ const p=findProduct(r.brand,r.product); h = p?viewProduct(p,r.sec):notFound(); }
  else if(r.view==='search'){ h = viewSearch(r.q); if($('q').value!==r.q) $('q').value=r.q; }
  else h = viewHome();
  if(r.view!=='search' && document.activeElement!==$('q')) $('q').value='';
  $('content').innerHTML = h;
  renderSidebar(r);
  if(key!==lastKey) window.scrollTo(0,0);
  lastKey = key;
  document.title = (r.product||r.brand||(r.view==='search'?'검색':'')) ? `${r.product||r.brand||'검색'} · ${SITE.title}` : SITE.title;
  document.body.classList.remove('nav-open');
  jumpToCard();
}
function notFound(){ return `<div class="empty-box">해당 항목을 찾을 수 없음 · 이름이 바뀌었을 수 있으니 검색을 이용할 것</div>`; }

let st;
$('q').addEventListener('input', e=>{
  clearTimeout(st); const v=e.target.value.trim();
  st = setTimeout(()=>{ const h = v ? '#/search/'+enc(v) : '#/'; if(location.hash!==h) history.replaceState(null,'',h); render(); }, 180);
});
$('q').addEventListener('keydown', e=>{ if(e.key==='Escape'){ e.target.value=''; location.hash='#/'; } });
// 사이드바 폭 드래그 조절 (브라우저별로 localStorage에 기억)
const SB_MIN=270, SB_MAX=640, setSide=w=>document.documentElement.style.setProperty('--side',Math.min(SB_MAX,Math.max(SB_MIN,w))+'px');
if(+localStorage.sbWidth) setSide(+localStorage.sbWidth);
$('sbResize').addEventListener('pointerdown', e=>{
  e.preventDefault(); const el=e.currentTarget; el.setPointerCapture(e.pointerId); document.body.classList.add('sb-dragging');
  const move=ev=>setSide(ev.clientX);
  el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', ()=>{ el.removeEventListener('pointermove', move); document.body.classList.remove('sb-dragging'); localStorage.sbWidth=parseInt(getComputedStyle(document.documentElement).getPropertyValue('--side')); }, {once:true});
});
$('sbResize').addEventListener('dblclick', ()=>{ document.documentElement.style.removeProperty('--side'); localStorage.removeItem('sbWidth'); });
$('menuBtn').addEventListener('click', ()=>document.body.classList.toggle('nav-open'));
let jumpTo = '';   // 검색 결과에서 고른 카드 제목 (주소에는 넣지 않음)
document.addEventListener('click', e => { const a=e.target.closest('a.res[data-jt]'); if(a) jumpTo = a.dataset.jt; }, true);
function jumpToCard(){
  if(!jumpTo) return; const t = jumpTo; jumpTo = '';
  const card = [...document.querySelectorAll('#content .card[data-t]')].find(c=>c.dataset.t===t); if(!card) return;
  card.classList.remove('closed'); card.scrollIntoView({block:'center'});
  card.classList.add('jump-hl'); setTimeout(()=>card.classList.remove('jump-hl'), 1600);
}
window.addEventListener('hashchange', render);
render();
})();
