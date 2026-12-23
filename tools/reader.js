'use strict';
const $=id=>document.getElementById(id);
const all=s=>Array.from(document.querySelectorAll(s));
const cards=all('article');
const index=new Map(cards.map(c=>[c.dataset.id,c]));
const normalize=s=>s.normalize('NFKC').toLowerCase().replace(/\s/g,'');
const content=new Map(cards.map(c=>[c,normalize([c.querySelector('h3').textContent,c.querySelector('.summary').textContent,
  ...Array.from(c.querySelector('template').content.children).filter(el=>!el.matches('.nextStory')).map(el=>el.textContent),
  c.dataset.tags,c.dataset.scope,c.dataset.year,c.dataset.number.replace('·','')].join(' '))]));

// Cache original title/summary text for safe highlight/restore & append cardMeta
const sectionCards=new Map();
for(const c of cards){
  const sec=c.dataset.section;
  if(!sectionCards.has(sec))sectionCards.set(sec,[]);
  sectionCards.get(sec).push(c.dataset.id);
  const a=c.querySelector('h3 a'), sm=c.querySelector('.summary');
  c.dataset.origTitle=a.textContent;
  c.dataset.origSummary=sm.innerHTML;
  if(a.textContent.includes('｜')){
    const parts=a.textContent.split('｜');
    a.innerHTML='<span class="titlePrefix">'+parts[0]+'</span>'+parts.slice(1).join('｜');
    c.dataset.origTitleHtml=a.innerHTML;
  }
  const meta=document.createElement('div');
  meta.className='cardMeta';
  const yrList=c.dataset.year.trim().split(/\s+/).filter(Boolean);
  const yrLabel=yrList.length>=4?'全年级':yrList.join('·');
  const yrSpan=document.createElement('span');yrSpan.className='metaBadge';yrSpan.textContent=yrLabel;
  const lvSpan=document.createElement('span');lvSpan.className='metaBadge';lvSpan.textContent=c.dataset.level+' 级出处';
  const rdSpan=document.createElement('span');rdSpan.className='metaRead';rdSpan.hidden=true;rdSpan.textContent='✓ 已读';
  meta.append(yrSpan,lvSpan,rdSpan);
  c.append(meta);
}

// Ordered chapter catalog from #cats buttons
const catMeta=all('#cats [data-cat]').map(b=>({
  id:b.dataset.cat,
  name:b.querySelector('span').textContent.trim(),
  icon:b.querySelector('use')?.getAttribute('href')||'#cat'
}));
const chapterList=catMeta.filter(x=>x.id);
const chapters=new Map(catMeta.map(x=>[x.id,x.name]));

// Add count badges to category buttons
for(const b of all('#cats [data-cat]')){
  const cnt=b.dataset.cat?(sectionCards.get(b.dataset.cat)||[]).length:cards.length;
  const sm=document.createElement('small');
  sm.className='catCount';
  sm.textContent=cnt;
  b.append(sm);
}

const input=$('searchBox'), topic=$('readingTopic'), evidence=$('evidenceFilters'), sort=$('ordering');
const reader=$('reader'), story=$('story');
const key='college-guide.favorites.v1';
const readKey='college-guide.read.v1';
const themeKey='college-guide.theme.v1';
const fontKey='college-guide.font.v1';
const viewKey='college-guide.view.v1';
const lastKey='college-guide.lastRead.v1';

let activeChapter='', year='', savedOnly=false, unreadOnly=false, limit=12, current='', trail=[], priorFocus=null, timer, available=true;
const redirects=JSON.parse($('redirects').textContent);
const resolveId=id=>redirects[id]||id;
const chapterRedirects=JSON.parse($('chapterRedirects').textContent);

function savedIds(id){
  const chapter=chapterRedirects[id];
  return chapter?cards.filter(c=>c.dataset.section===chapter).map(c=>c.dataset.id):[resolveId(id)];
}
let saved=new Set();
let readSet=new Set();
try{
  saved=new Set(JSON.parse(localStorage.getItem(key)||'[]').flatMap(savedIds).filter(id=>index.has(id)));
  readSet=new Set(JSON.parse(localStorage.getItem(readKey)||'[]').map(resolveId).filter(id=>index.has(id)));
}catch(e){available=false}

// Theme management
function applyTheme(mode){
  const isDark=mode==='dark';
  document.documentElement.dataset.theme=isDark?'dark':'light';
  const meta=document.querySelector('meta[name="theme-color"]');
  if(meta)meta.content=isDark?'#101816':'#f8f8f3';
  const btn=$('themeToggle');
  btn.innerHTML='<svg aria-hidden="true"><use href="#'+(isDark?'sun':'moon')+'"/></svg>';
  btn.setAttribute('aria-label',isDark?'切换浅色模式':'切换深色模式');
}
let initTheme='light';
try{
  initTheme=localStorage.getItem(themeKey)||(window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light');
}catch(e){}
applyTheme(initTheme);
$('themeToggle').onclick=()=>{
  const next=document.documentElement.dataset.theme==='dark'?'light':'dark';
  applyTheme(next);
  try{localStorage.setItem(themeKey,next)}catch(e){}
  message(next==='dark'?'已切换至深色护眼模式':'已切换至浅色模式');
};

// Font size cycling in reader
const fontModes=['md','lg','xl'];
const fontLabels={md:'A+',lg:'A++',xl:'A'};
let fontMode='md';
try{const f=localStorage.getItem(fontKey);if(fontModes.includes(f))fontMode=f}catch(e){}
function applyFont(){
  story.dataset.font=fontMode;
  $('fontCycle').textContent=fontLabels[fontMode];
}
applyFont();
$('fontCycle').onclick=()=>{
  fontMode=fontModes[(fontModes.indexOf(fontMode)+1)%fontModes.length];
  applyFont();
  try{localStorage.setItem(fontKey,fontMode)}catch(e){}
  message(fontMode==='md'?'标准字号':fontMode==='lg'?'舒适字号':'大字号');
};

// Compact directory / card grid view toggle
const cardsEl=$('cards'), viewBtn=$('viewToggle'), contBtn=$('continueRead');
function applyView(isCompact){
  cardsEl.classList.toggle('compact',isCompact);
  if(viewBtn){
    viewBtn.setAttribute('aria-pressed',String(isCompact));
    viewBtn.textContent=isCompact?'卡片视图':'紧凑目录';
  }
  try{localStorage.setItem(viewKey,isCompact?'compact':'grid')}catch(e){}
}
try{if(localStorage.getItem(viewKey)==='compact')applyView(true)}catch(e){}
if(viewBtn){
  viewBtn.onclick=()=>{
    const next=!cardsEl.classList.contains('compact');
    applyView(next);
    message(next?'已切换为紧凑目录视图':'已切换为双栏卡片视图');
  };
}

// Resume last read article
function refreshContinueBtn(){
  if(!contBtn)return;
  let lastId='';
  try{lastId=localStorage.getItem(lastKey)||''}catch(e){}
  const card=lastId&&index.get(lastId);
  if(card){
    contBtn.hidden=false;
    const t=card.dataset.origTitle||'';
    contBtn.title='继续阅读：'+card.dataset.number+' '+t;
    contBtn.textContent='继续：'+t.slice(0,11)+(t.length>11?'…':'')+' ↗';
  }else{
    contBtn.hidden=true;
  }
}
refreshContinueBtn();
if(contBtn){
  contBtn.onclick=()=>{
    let lastId='';
    try{lastId=localStorage.getItem(lastKey)||''}catch(e){}
    if(lastId&&index.has(lastId))show(lastId);
  };
}

function persistRead(){
  try{localStorage.setItem(readKey,JSON.stringify([...readSet]))}catch(e){}
}
function markRead(id){
  if(!index.has(id))return;
  try{localStorage.setItem(lastKey,id)}catch(e){}
  refreshContinueBtn();
  if(readSet.has(id))return;
  readSet.add(id);
  persistRead();
  updateReadUI();
}
function chapterReadCount(sec){
  const list=sec?(sectionCards.get(sec)||[]):cards.map(c=>c.dataset.id);
  let done=0;
  for(const id of list)if(readSet.has(id))done++;
  return {done,total:list.length};
}
function updateReadUI(){
  const pct=Math.round((readSet.size/cards.length)*100);
  $('readText').textContent='已读 '+readSet.size+' / '+cards.length+' 篇（'+pct+'%）';
  $('readBarFill').style.width=pct+'%';
  $('unreadOnly').setAttribute('aria-pressed',unreadOnly);
  for(const c of cards){
    const done=readSet.has(c.dataset.id);
    c.classList.toggle('is-read',done);
    c.querySelector('.metaRead').hidden=!done;
  }
  if(!$('catDrawer').hidden)renderDrawer();
}

function saveUI(){
  $('saves').setAttribute('aria-pressed',savedOnly);
  $('saves').querySelector('span').textContent=saved.size;
  $('saves').setAttribute('aria-label','收藏，共 '+saved.size+' 篇');
  $('exportSaves').hidden=!(saved.size>0);
  for(const b of all('[data-save]')){
    const id=b.dataset.save, on=saved.has(id);
    b.setAttribute('aria-pressed',on);
    b.setAttribute('aria-label',(on?'取消收藏':'收藏')+' '+index.get(id).dataset.number);
    b.title=on?'取消收藏':'收藏';
  }
  const storyButton=$('saveStory');
  storyButton.setAttribute('aria-pressed',saved.has(current));
  storyButton.querySelector('span').textContent=saved.has(current)?'已收藏':'收藏';
  $('saves').title=available?'收藏保存在本机当前浏览器':'此浏览器未允许保存，收藏仅本次有效';
}
function toggleSave(id){
  if(!index.has(id))return;
  if(saved.has(id))saved.delete(id);else saved.add(id);
  try{localStorage.setItem(key,JSON.stringify([...saved]));available=true}catch(e){available=false}
  saveUI();
  if(savedOnly)render();
  if(!available)message('浏览器限制了存储，收藏仅本次有效');
  else message(saved.has(id)?'已加入收藏':'已取消收藏');
}

function escapeReg(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}
function highlightCard(c,tokens){
  const a=c.querySelector('h3 a'), sm=c.querySelector('.summary');
  if(!tokens.length){
    if(c.dataset.origTitleHtml){a.innerHTML=c.dataset.origTitleHtml}else{a.textContent=c.dataset.origTitle}
    sm.innerHTML=c.dataset.origSummary;
    return;
  }
  const re=new RegExp('('+tokens.filter(t=>t.length>=1&&!/^#\d+/.test(t)).map(escapeReg).join('|')+')','gi');
  if(!re.source||re.source==='()')return;
  a.innerHTML=c.dataset.origTitle.replace(re,'<mark>$1</mark>');
  sm.innerHTML=c.dataset.origSummary;
  const walker=document.createTreeWalker(sm,NodeFilter.SHOW_TEXT);
  const textNodes=[];
  let n;while((n=walker.nextNode()))if(n.parentElement.tagName!=='A')textNodes.push(n);
  for(const tn of textNodes){
    if(re.test(tn.nodeValue)){
      const span=document.createElement('span');
      span.innerHTML=tn.nodeValue.replace(re,'<mark>$1</mark>');
      tn.replaceWith(...span.childNodes);
    }
  }
}

// === STICKY BAR, BOTTOM HUB & FLOATING DRAWER BUILDERS ===
const stickyBar=$('stickyCatBar'), stickyTrack=$('stickyTrack'), fab=$('quickCatFab'), fabLabel=$('fabLabel');
const drawer=$('catDrawer'), drawerBackdrop=$('catDrawerBackdrop'), drawerGrid=$('drawerGrid');

// Build Sticky Chapter Bar pills once
for(const cm of catMeta){
  const btn=document.createElement('button');
  btn.type='button';
  btn.className='stickyPill';
  btn.dataset.jumpCat=cm.id;
  btn.setAttribute('aria-pressed',cm.id===''?'true':'false');
  const cnt=cm.id?(sectionCards.get(cm.id)||[]).length:cards.length;
  btn.innerHTML='<span>'+(cm.id?cm.name:'全部')+'</span><small>'+cnt+'</small>';
  stickyTrack.append(btn);
}
// Smooth horizontal mouse-wheel scroll on sticky track
stickyTrack.addEventListener('wheel',e=>{
  if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){
    e.preventDefault();
    stickyTrack.scrollLeft+=e.deltaY;
  }
},{passive:false});

function syncStickyBar(){
  const pills=Array.from(stickyTrack.querySelectorAll('.stickyPill'));
  let activePill=null;
  for(const p of pills){
    const on=p.dataset.jumpCat===activeChapter;
    p.setAttribute('aria-pressed',String(on));
    if(on)activePill=p;
  }
  if(activePill){
    const targetLeft=activePill.offsetLeft-(stickyTrack.clientWidth-activePill.clientWidth)/2;
    stickyTrack.scrollTo({left:Math.max(0,targetLeft),behavior:'smooth'});
  }
  fabLabel.textContent=activeChapter?(chapters.get(activeChapter)+' · 切换'):'切换板块';
}

function renderDrawer(){
  drawerGrid.replaceChildren();
  for(const cm of catMeta){
    const stat=chapterReadCount(cm.id);
    const pct=stat.total?Math.round((stat.done/stat.total)*100):0;
    const btn=document.createElement('button');
    btn.type='button';
    btn.className='drawerItem';
    btn.dataset.jumpCat=cm.id;
    if(cm.id)btn.dataset.section=cm.id;
    btn.setAttribute('aria-current',String(cm.id===activeChapter));
    btn.innerHTML=
      '<div class="drawerItemTop"><svg aria-hidden="true"><use href="'+cm.icon+'"/></svg><span>'+cm.name+'</span></div>'+
      '<div class="drawerItemSub"><span>'+stat.total+' 篇</span><span>已读 '+stat.done+'/'+stat.total+'</span></div>'+
      '<div class="drawerMiniBar"><i style="width:'+pct+'%"></i></div>';
    drawerGrid.append(btn);
  }
}

function openDrawer(){
  renderDrawer();
  drawer.hidden=false;
  drawerBackdrop.hidden=false;
  fab.setAttribute('aria-expanded','true');
}
function closeDrawer(){
  if(drawer.hidden)return;
  drawer.hidden=true;
  drawerBackdrop.hidden=true;
  fab.setAttribute('aria-expanded','false');
}
fab.onclick=()=>drawer.hidden?openDrawer():closeDrawer();
$('stickyDrawerBtn').onclick=()=>drawer.hidden?openDrawer():closeDrawer();
$('closeDrawer').onclick=closeDrawer;
drawerBackdrop.onclick=closeDrawer;

function renderChapterFooter(){
  const box=$('chapterFooterNav');
  box.replaceChildren();
  if(!activeChapter||savedOnly||input.value.trim()){box.hidden=true;return}
  box.hidden=false;

  const stat=chapterReadCount(activeChapter);
  const head=node('div','','cfHead');
  const title=node('div','','cfTitle');
  title.innerHTML='看完「'+chapters.get(activeChapter)+'」了？<span>本板块共 '+stat.total+' 篇 · 已读 '+stat.done+' 篇</span>';
  const allBtn=node('button','返回全部 '+cards.length+' 篇','cfAllBack');
  allBtn.type='button';allBtn.dataset.jumpCat='';
  head.append(title,allBtn);
  box.append(head);

  const idx=chapterList.findIndex(x=>x.id===activeChapter);
  const prev=chapterList[(idx-1+chapterList.length)%chapterList.length];
  const next=chapterList[(idx+1)%chapterList.length];
  const pn=node('div','','cfPrevNext');

  const pBtn=node('button','','cfBigBtn');
  pBtn.type='button';pBtn.dataset.jumpCat=prev.id;pBtn.dataset.section=prev.id;
  const pCnt=(sectionCards.get(prev.id)||[]).length;
  pBtn.innerHTML='<em>← 上一板块</em><strong>'+prev.name+'</strong><small>共 '+pCnt+' 篇</small>';

  const nBtn=node('button','','cfBigBtn isNext');
  nBtn.type='button';nBtn.dataset.jumpCat=next.id;nBtn.dataset.section=next.id;
  const nCnt=(sectionCards.get(next.id)||[]).length;
  nBtn.innerHTML='<em>下一板块 →</em><strong>'+next.name+'</strong><small>共 '+nCnt+' 篇</small>';

  pn.append(pBtn,nBtn);
  box.append(pn);
}

// Show/hide Sticky Bar & Floating FAB when user scrolls past #cats
const pageHeader=document.querySelector('header');
const guideFooter=document.querySelector('.guideFooter');
function updateScrollChrome(){
  // Keep the GitHub link tappable when the floating controls reach the footer.
  const footerSpace=Math.max(0,innerHeight-guideFooter.getBoundingClientRect().top);
  $('floatDock').style.setProperty('--footer-space',footerSpace+'px');
  const catsEl=$('cats');
  const pastCats=catsEl.getBoundingClientRect().bottom<=pageHeader.offsetHeight+stickyBar.offsetHeight;
  stickyBar.inert=!pastCats;
  stickyBar.classList.toggle('show',pastCats);
  stickyBar.setAttribute('aria-hidden',String(!pastCats));
  fab.classList.toggle('show',pastCats);
  $('backTop').classList.toggle('show',window.scrollY>360);
}
window.addEventListener('scroll',updateScrollChrome,{passive:true});
window.addEventListener('resize',updateScrollChrome,{passive:true});
$('backTop').onclick=()=>window.scrollTo({top:0,behavior:'smooth'});

// Unified, smart chapter selection used by ALL 4 navigation surfaces
function scrollToResults(){
  const target=$('results');
  if(!target)return;
  const headerH=pageHeader.offsetHeight;
  const stickyH=stickyBar.offsetHeight;
  const top=Math.max(0,target.getBoundingClientRect().top+window.scrollY-headerH-stickyH-10);
  window.scrollTo({top,behavior:'smooth'});
}
function selectChapter(catId,{fromTopGrid=false}={}){
  closeDrawer();
  if(fromTopGrid&&activeChapter===catId&&catId!==''){
    clear();activeChapter='';refresh();
    message('已切回全部问题');
    return;
  }
  if(!fromTopGrid&&activeChapter===catId){
    scrollToResults();
    message(catId?'已定位到「'+chapters.get(catId)+'」顶部':'已定位到全部问题顶部');
    return;
  }
  clear();
  activeChapter=catId;
  refresh();
  if(fromTopGrid){
    const top=$('results').getBoundingClientRect().top;
    if(top<pageHeader.offsetHeight+stickyBar.offsetHeight||top>window.innerHeight*0.72)scrollToResults();
  }else{
    scrollToResults();
  }
}

function render(){
  const rawQ=input.value;
  $('clearSearch').hidden=!rawQ.length;
  const tokens=rawQ.replace(/·/g,'').trim().normalize('NFKC').toLowerCase().split(/\s+/).filter(Boolean);
  const ids=topic.value?topic.value.split(' '):[];
  const chapter=activeChapter && document.querySelector('[data-chapter-intro="'+activeChapter+'"]');
  const rank=ids.length?ids:chapter?[]:year?all('.plan[data-name="'+year+'"] .ref').map(a=>a.hash.slice(7)):[];
  const filtering=!!(tokens.length||ids.length||activeChapter||evidence.value||unreadOnly);
  $('heading').textContent=savedOnly?'我的收藏':tokens.length?'搜索结果':chapter?chapters.get(activeChapter):year?year+'选读':unreadOnly?'未读问题':'全部问题';
  all('[data-chapter-intro]').forEach(el=>el.hidden=el!==chapter||savedOnly||!!tokens.length||!!evidence.value||!!year||unreadOnly);
  all('#cats [data-cat]').forEach(b=>b.setAttribute('aria-pressed',String(activeChapter===b.dataset.cat)));
  all('[data-year]').forEach(b=>b.setAttribute('aria-pressed',String(year===b.dataset.year)));
  all('.plan').forEach(p=>p.hidden=p.dataset.name!==year||filtering||savedOnly);
  for(const b of all('nav [data-nav]')){
    const selected=!savedOnly&&b.dataset.nav===(year?'plans':'guide');
    b.classList.toggle('chosen',selected);
    if(selected)b.setAttribute('aria-current','location');
    else b.removeAttribute('aria-current');
  }
  $('reset').hidden=!(filtering||year||savedOnly);
  $('ordering').disabled=ids.length>0;
  $('sceneName').hidden=!ids.length;
  $('sceneName').textContent=ids.length?topic.selectedOptions[0].textContent:'';
  const af=$('activeFilters');af.replaceChildren();
  const chips=[];
  if(activeChapter)chips.push({t:'主题：'+chapters.get(activeChapter),fn:()=>{activeChapter='';refresh()}});
  if(year)chips.push({t:'年级：'+year,fn:()=>{year='';refresh()}});
  if(rawQ.trim())chips.push({t:'搜索：'+rawQ.trim(),fn:()=>{input.value='';refresh()}});
  if(ids.length)chips.push({t:'场景：'+topic.selectedOptions[0].textContent,fn:()=>{topic.value='';refresh()}});
  if(evidence.value)chips.push({t:'出处：'+evidence.value+' 级',fn:()=>{evidence.value='';refresh()}});
  if(savedOnly)chips.push({t:'仅看我的收藏',fn:()=>{savedOnly=false;refresh()}});
  if(unreadOnly)chips.push({t:'仅看未读',fn:()=>{unreadOnly=false;refresh()}});
  af.hidden=!chips.length;
  for(const ch of chips){
    const el=node('span','','filterChip'), x=node('button','×');
    x.type='button';x.setAttribute('aria-label','移除筛选 '+ch.t);x.onclick=ch.fn;
    el.append(document.createTextNode(ch.t),x);af.append(el);
  }
  const result=cards.filter(c=>{
    const d=c.dataset;
    return (!savedOnly||saved.has(d.id))&&(!unreadOnly||!readSet.has(d.id))&&(!year||d.year.includes(year))&&
      (!activeChapter||activeChapter===d.section)&&(!ids.length||ids.includes(d.id))&&
      (!evidence.value||evidence.value===d.level)&&
      tokens.every(t=>{
        if(/^#\d+$|^#?\d\d\.\d\d$/.test(t)){
          const key=t.replace('#','').padStart(2,'0');
          return d.section===chapterRedirects[key]||d.code===key||d.id===resolveId(key);
        }
        return content.get(c).includes(t);
      });
  });
  function weight(c){
    const n=rank.indexOf(c.dataset.id),title=normalize(c.dataset.origTitle);
    const aliases=c.dataset.tags.split(' ').map(normalize);
    const boost=tokens.reduce((s,t)=>s+(title.includes(t)?2:aliases.some(a=>a.includes(t))?1:0),0);
    return (n===-1?500+cards.indexOf(c):n)-1000*boost;
  }
  if(sort.value==='pick'||ids.length)result.sort((a,b)=>weight(a)-weight(b));
  else result.reverse();
  const pageSize=chapter?result.length:limit;
  const visible=result.slice(0,pageSize);
  const showSet=new Set(visible);
  for(const c of cards){
    const vis=showSet.has(c);
    c.hidden=!vis;
    if(vis)highlightCard(c,tokens);
  }
  $('cards').replaceChildren(...visible,...cards.filter(c=>!showSet.has(c)));
  $('empty').hidden=result.length!==0;
  $('empty').querySelector('p').textContent=savedOnly&&!saved.size?'看到想留着的内容，点问题右上角的书签。收藏保存在当前浏览器。':unreadOnly?'这一栏里的内容你已经全部读完了！':'没找到符合全部条件的问题。试试取消筛选，或换个短一点的词。';
  $('resultCount').textContent='共 '+result.length+' 条';
  $('more').hidden=result.length<=pageSize;
  if(!$('more').hidden)$('more').textContent='再看 '+Math.min(12,result.length-limit)+' 条　↓';
  saveUI();
  updateReadUI();
  syncStickyBar();
  renderChapterFooter();
  updateScrollChrome();
}
function refresh(){
  limit=12;render();
  if(!reader.open)updateHash('');
}
function clear(){
  savedOnly=false; unreadOnly=false; year=''; activeChapter='';
  for(const f of [input,topic,evidence])f.value='';
  sort.value='pick';
}
function jump(where){$(where).scrollIntoView({block:'start',behavior:'smooth'})}
function chooseYear(y){
  clear(); year=y; refresh(); jump('guide');
}
input.addEventListener('input',()=>{
  year='';savedOnly=false;activeChapter=topic.value=evidence.value='';refresh();
});
$('clearSearch').onclick=()=>{input.value='';refresh();input.focus()};
$('searchForm').onsubmit=e=>{e.preventDefault();input.blur();scrollToResults()};
for(const f of [topic,evidence,sort])f.onchange=()=>{
  if(f===topic&&f.value){year='';activeChapter=evidence.value=input.value='';savedOnly=false}
  refresh();
};
$('more').onclick=()=>{
  const start=limit;limit+=12;render();
  const next=$('cards').children[start];
  if(next)next.querySelector('h3 a').focus({preventScroll:true});
};
$('saves').onclick=()=>{const on=!savedOnly;clear();savedOnly=on;refresh();scrollToResults()};
$('unreadOnly').onclick=()=>{unreadOnly=!unreadOnly;refresh()};
$('reset').onclick=()=>{clear();refresh();scrollToResults()};

function openRandom(){
  const pool=cards.filter(c=>!readSet.has(c.dataset.id));
  const list=pool.length?pool:cards;
  const pick=list[Math.floor(Math.random()*list.length)];
  if(pick)show(pick.dataset.id);
}
$('randomPick').onclick=openRandom;
$('heroRandom').onclick=openRandom;

// Export favorites as Markdown
$('exportSaves').onclick=()=>{
  if(!saved.size)return;
  const lines=['# 我的高性价比大学指南 · 收藏笔记','> 导出时间：'+new Date().toLocaleDateString('zh-CN'),''];
  for(const id of saved){
    const c=index.get(id);if(!c)continue;
    lines.push('## '+c.dataset.number+'：'+c.dataset.origTitle);
    lines.push('- **适用年级**：'+c.dataset.year+'　|　**出处等级**：'+c.dataset.level+' 级');
    lines.push('- **核心摘要**：'+c.querySelector('.summary').textContent.trim());
    lines.push('');
  }
  const blob=new Blob([lines.join('\n')],{type:'text/markdown;charset=utf-8'});
  const url=URL.createObjectURL(blob);
  const a=document.createElement('a');
  a.href=url;a.download='高性价比大学指南-我的收藏.md';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
  message('已导出 '+saved.size+' 篇收藏为 Markdown');
};

// Unified, single Keyboard Shortcuts listener (zero duplicates!)
document.addEventListener('keydown',e=>{
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){
    e.preventDefault();
    if(reader.open)closeReader();
    closeDrawer();
    window.scrollTo({top:0,behavior:'smooth'});
    input.focus();input.select();
    return;
  }
  if(e.key==='Escape'&&!drawer.hidden){closeDrawer();return}
  if(/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)){
    if(e.key==='Escape'&&e.target===input){input.value='';refresh();input.blur()}
    return;
  }
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  const k=e.key.toLowerCase();
  if(e.key==='/'&&!reader.open){
    e.preventDefault();closeDrawer();window.scrollTo({top:0,behavior:'smooth'});input.focus();
  }else if(k==='g'&&!reader.open){
    e.preventDefault();drawer.hidden?openDrawer():closeDrawer();
  }else if(k==='d'){
    e.preventDefault();$('themeToggle').click();
  }else if(reader.open&&index.has(current)){
    const sec=index.get(current).dataset.section;
    const list=sectionCards.get(sec)||[];
    const idx=list.indexOf(current);
    if(e.key==='ArrowLeft'&&idx>0){e.preventDefault();show(list[idx-1])}
    else if(e.key==='ArrowRight'&&idx>=0&&idx<list.length-1){e.preventDefault();show(list[idx+1])}
    else if(k==='s'||k==='f'){e.preventDefault();toggleSave(current)}
  }
});

// Reading progress bar inside dialog
story.addEventListener('scroll',()=>{
  const max=story.scrollHeight-story.clientHeight;
  const pct=max>0?Math.min(100,Math.round((story.scrollTop/max)*100)):100;
  $('readProgress').firstElementChild.style.width=pct+'%';
},{passive:true});

function message(text){
  clearTimeout(timer);
  (reader.open?reader:document.body).append($('toast'));
  $('toast').textContent=text;
  timer=setTimeout(()=>$('toast').textContent='',2500);
}
const panels={angel:'序章',author:'关于我',intro:'序章',citation:'引用说明',helpPanel:'紧急求助',download:'下载指南'};
function updateHash(id){
  let fragment=activeChapter?'#chapter-'+activeChapter:'';
  if(index.has(id))fragment='#entry-'+id;
  if(id==='author'||id==='intro'||id==='angel'||id==='download')fragment='#'+id;
  if(fragment===location.hash)return;
  try{history.replaceState(null,'',location.href.split('#')[0]+fragment)}catch(e){}
}
function showAngel(){
  story.append($('angel').content.cloneNode(true));
  for(const quote of story.querySelectorAll('blockquote[data-prompt]')){
    const copy=node('button','复制这段苏格拉底提示词','copyPrompt');
    copy.onclick=async()=>{
      try{await navigator.clipboard.writeText(quote.textContent.trim());message('提示词已复制，去考考你的 AI 吧')}
      catch{
        const r=document.createRange(), selection=window.getSelection();
        r.selectNodeContents(quote);selection.removeAllRanges();selection.addRange(r);
        message('已选中提示词，请用系统复制');
      }
    };
    quote.after(copy);
  }
  const ak='college-guide.angelCheck.v1';
  let checked=new Set();
  try{checked=new Set(JSON.parse(localStorage.getItem(ak)||'[]'))}catch(e){}
  const boxes=Array.from(story.querySelectorAll('[data-angel-q]'));
  const cntEl=story.querySelector('#angelCheckCount');
  const sync=()=>{
    if(cntEl)cntEl.textContent='已能独立回答 '+checked.size+' / '+boxes.length+' 题';
  };
  for(const cb of boxes){
    const k=cb.dataset.angelQ;
    cb.checked=checked.has(k);
    cb.onchange=()=>{
      if(cb.checked)checked.add(k);else checked.delete(k);
      try{localStorage.setItem(ak,JSON.stringify([...checked]))}catch(e){}
      sync();
      if(checked.size===boxes.length)message('太棒了！你已经在成为自己人生的出题人');
    };
  }
  sync();
}
function showAuthor(){
  story.append($('author').content.cloneNode(true));
  story.querySelector('.authorAvatar').src=$('authorPortrait').src;
  bindWeChatCard(story.querySelector('.authorWeChat'));
}
function showDownload(){
  story.append($('download').content.cloneNode(true));
  const wechat=$('author').content.querySelector('.authorWeChat').cloneNode(true);
  story.querySelector('[data-download-wechat]').append(wechat);
  bindWeChatCard(wechat);
  const keyword=story.querySelector('[data-download-keyword]');
  story.querySelector('[data-copy-download-keyword]').onclick=()=>copySelectedText(keyword,
    '已复制「下载」，发给公众号 AI峰研','已选中「下载」，请手动复制');
}
function bindWeChatCard(wechat){
  wechat.querySelector('a[download]').href=wechat.querySelector('img').src;
  const account=wechat.querySelector('strong');
  wechat.querySelector('[data-copy-account]').onclick=()=>copySelectedText(account,
    '已复制公众号名，去微信搜索即可','已选中公众号名，请手动复制');
}
async function copySelectedText(target,success,fallback){
  try{
    await navigator.clipboard.writeText(target.textContent);
    message(success);
  }catch{
    const range=document.createRange();
    range.selectNodeContents(target);
    const selection=window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    message(fallback);
  }
}

$('copyLink').onclick=async()=>{
  const c=index.get(current);
  if(!c)return;
  const shareUrl=location.href.split('#')[0]+'#entry-'+current;
  const text=c.dataset.number+'｜'+c.dataset.origTitle+'\n'+shareUrl;
  try{await navigator.clipboard.writeText(text);message('已复制本篇标题和链接')}
  catch{message('请直接复制浏览器地址栏链接')}
};

const openingTabs=all('#introSwitch button');
const isOpening=name=>name==='intro'||name==='angel';
function show(name,restore=null){
  if(!index.has(name)&&!panels[name]&&!tools[name])return;
  closeDrawer();
  if(!reader.open){
    priorFocus=document.activeElement;trail=[];
  }else if(!restore&&current!==name&&!(isOpening(name)&&isOpening(current))){
    trail.push({name:current,scroll:story.scrollTop,nodes:Array.from(story.childNodes)});
  }
  current=name;
  $('introSwitch').hidden=!isOpening(name);
  for(const tab of openingTabs)tab.setAttribute('aria-pressed',tab.dataset.open===name);
  const c=index.get(name);
  $('saveStory').hidden=!c;
  $('copyLink').hidden=!c;
  $('toggleReadBtn').hidden=!c;
  $('goBack').hidden=!trail.length;
  $('crumb').textContent=c?'大学指南　/　'+c.dataset.number:panels[name]||'实用工具';
  story.dataset.section=c?c.dataset.section:'';
  story.replaceChildren();
  if(restore)story.append(...restore.nodes);
  else if(c){
    markRead(name);
    story.append(c.querySelector('template').content.cloneNode(true));
    const explain=node('button','分级说明','explainSources');
    explain.type='button';
    explain.dataset.open='citation';
    story.querySelector('.sources h4').append(explain);
    const txtLen=story.textContent.replace(/\s/g,'').length;
    const mins=Math.max(1,Math.round(txtLen/380));
    const h2=story.querySelector('h2');
    if(h2){
      const rm=node('div','','readerMeta');
      const yrList=c.dataset.year.trim().split(/\s+/).filter(Boolean);
      rm.append(
        node('span','约 '+mins+' 分钟阅读'),
        node('span',c.dataset.level+' 级出处'),
        node('span',yrList.length>=4?'全年级适用':yrList.join(' · '))
      );
      h2.after(rm);
    }
    const trBtn=$('toggleReadBtn');
    const syncTr=()=>{const d=readSet.has(name);trBtn.textContent=d?'✓ 已读':'标为已读';trBtn.title=d?'点击改为未读':'点击标为已读'};
    syncTr();
    trBtn.onclick=()=>{
      if(readSet.has(name))readSet.delete(name);else readSet.add(name);
      persistRead();
      updateReadUI();syncTr();
      message(readSet.has(name)?'已标记为已读':'已改为未读');
    };
    const isPrompt=['11','104','145','147','13','199','200','218'].includes(name);
    for(const quote of story.querySelectorAll('blockquote')){
      const copy=node('button',isPrompt?'复制提示词':'复制这段话','copyPrompt');
      copy.onclick=async()=>{
        try{await navigator.clipboard.writeText(quote.textContent.trim());message(isPrompt?'提示词已复制':'已复制，可直接粘贴修改')}
        catch{
          const r=document.createRange(), selection=window.getSelection();
          r.selectNodeContents(quote);selection.removeAllRanges();selection.addRange(r);
          message('已选中内容，请用系统复制');
        }
      };
      quote.after(copy);
    }
    const oldNext=story.querySelector('.nextStory');
    if(oldNext)oldNext.remove();
    const list=sectionCards.get(c.dataset.section)||[];
    const idx=list.indexOf(name);
    const prevId=idx>0?list[idx-1]:null;
    const nextId=idx>=0&&idx<list.length-1?list[idx+1]:null;
    if(prevId||nextId){
      const navBox=node('div','','storyNav');
      if(prevId){
        const pc=index.get(prevId);
        const pa=node('a','','nextStory prevStory'+(nextId?'':' nextOnly'));
        pa.href='#entry-'+prevId;
        pa.innerHTML='<span>←　上一篇　'+pc.dataset.number+'</span><strong>'+pc.dataset.origTitle+'</strong>';
        navBox.append(pa);
      }
      if(nextId){
        const nc=index.get(nextId);
        const na=node('a','','nextStory'+(prevId?'':' nextOnly'));
        na.href='#entry-'+nextId;
        na.innerHTML='<span>下一篇　'+nc.dataset.number+'　→</span><strong>'+nc.dataset.origTitle+'</strong>';
        navBox.append(na);
      }
      story.append(navBox);
    }
    const kh=node('div','','kbdHint');
    kh.innerHTML='<span>快捷键：<kbd>←</kbd><kbd>→</kbd> 切换上下篇</span><span><kbd>S</kbd> 收藏</span><span><kbd>ESC</kbd> 关闭</span>';
    story.append(kh);
  }
  else if(name==='angel')showAngel();
  else if(name==='author')showAuthor();
  else if(name==='download')showDownload();
  else if(panels[name])story.append($(name).content.cloneNode(true));
  else tool(name);
  saveUI();updateHash(name);
  if(!reader.open)reader.showModal();
  story.focus({preventScroll:true});
  story.scrollTop=restore?restore.scroll:0;
  $('readProgress').firstElementChild.style.width='0%';
  $('toast').textContent='';
}
function closeReader(){
  if(reader.open)reader.close();
  trail=[];current='';updateHash('');
  priorFocus?.focus({preventScroll:true});
}
$('close').onclick=closeReader;
$('goBack').onclick=()=>{const item=trail.pop();if(item)show(item.name,item)};
$('saveStory').onclick=()=>toggleSave(current);
reader.oncancel=e=>{e.preventDefault();closeReader()};
reader.addEventListener('click',e=>{
  if(e.target!==reader)return;
  const r=reader.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeReader();
});

document.addEventListener('click',e=>{
  const b=e.target.closest('button,a');
  if(!b)return;
  const d=b.dataset;
  if(d.quick!==undefined){
    clear();input.value=d.quick;refresh();scrollToResults();return;
  }
  if(b.hash?.startsWith('#entry-')&&!e.ctrlKey&&!e.metaKey){e.preventDefault();show(b.hash.slice(7))}
  else if(d.save)toggleSave(d.save);
  else if(d.open){
    if(b.closest('#introSwitch')&&d.open===current)return;
    show(d.open);
    if(b.closest('#introSwitch'))b.focus({preventScroll:true});
  }
  else if(d.tool)show(d.tool);
  else if(d.home!==undefined){e.preventDefault();clear();refresh();window.scrollTo({top:0,behavior:'smooth'})}
  else if(d.year!==undefined)chooseYear(d.year);
  else if(d.nav==='plans')chooseYear(year||'大一');
  else if(d.nav==='toolset')show('toolset');
  else if(d.nav==='guide'){clear();refresh();jump('guide')}
  else if(d.cat!==undefined){selectChapter(d.cat,{fromTopGrid:true})}
  else if(d.jumpCat!==undefined){if(reader.open)closeReader();selectChapter(d.jumpCat,{fromTopGrid:false})}
});

const tools={
  toolset:{title:'工具箱'},
  score:{
    title:'期末分数试算',info:'守住不挂科底线，把省下来的时间留给更重要的事。没有期中考试，把期中权重改成 0。',refs:['144','104','187'],
    presets:[
      {label:'守住 60 分及格线',vals:[80,20,70,30,50,60,0]},
      {label:'无期中（平时30%+期末70%）',vals:[85,30,0,0,70,60,0]},
      {label:'冲 80 分良好',vals:[82,20,76,30,50,80,0]}
    ],
    fields:[['平时成绩',80,100],['平时权重（%）',20,100],['期中成绩',70,100],['期中权重（%）',30,100],
      ['期末权重（%）',50,100],['总评目标',60,100],['卷面最低分（没有填 0）',0,100]],
    calc:([a,b,c,d,w,target,line])=>{
      const sum=b+d+w;
      if(Math.abs(sum-100)>1e-7)return '三项权重合计 '+round(sum)+'%，请调整到 100%。';
      const base=(a*b+c*d)/100;
      if(!w)return base+1e-9<target?'期末权重为零，总评 '+round(base)+' 分，达不到目标。':
        line?'总评已够，另需满足卷面线 '+Math.ceil(line)+' 分。':'期末权重为零，已达到总评目标。';
      const points=Math.max(0,Math.ceil((target*100-a*b-c*d)/w-1e-9),Math.ceil(line));
      return points>100?'即使卷面满分，总评也只有 '+round(base+w)+' 分。请核对各项成绩和补交规则。':
        '卷面至少需要 '+points+' 分\n平时和期中已计入 '+round(base)+' 分，按这个卷面分，总评为 '+round(base+points*w/100)+' 分。';
    },
    note:'按总评不四舍五入、卷面取整试算。即使算出 0 分，仍需按课规参加考核。实验、出勤和缺考规则另外查。'
  },
  worth:{
    title:'机会成本 · 这件事值不值？',info:'“多做一点总有好处”的另一面，是你为此放弃了什么。把要花的时间和钱摊开算一笔账，跳出评价体系看真实代价。',refs:['190','187','186','204'],
    presets:[
      {label:'刷一门水课多拿 5 分',vals:[25,0,25,0]},
      {label:'报 1800 元考证培训班',vals:[60,1800,25,0]},
      {label:'学生会一学期杂活',vals:[80,100,25,0]},
      {label:'用周末做个个人作品',vals:[30,50,25,0]}
    ],
    fields:[['预计投入总时间（小时）',25,2000],['直接花销（报名费/资料/交通，元）',0,100000],['你的时间参考价（元/小时）',25,500],['预计直接现金回报（没有填 0）',0,100000]],
    calc:([hrs,cost,rate,gain])=>{
      if(hrs<=0&&cost<=0)return '请输入预计投入的时间或直接花销。';
      const timeVal=hrs*rate;
      const total=timeVal+cost;
      const net=total-gain;
      const days=round(hrs/6);
      const line1='总隐性投入：约 '+money(total)+' 元（直接花销 '+money(cost)+' 元 + 时间成本 '+money(timeVal)+' 元）';
      const line2=gain>0?('\n扣除直接回报 '+money(gain)+' 元，净投入约 '+money(net)+' 元'):'';
      const line3='\n这 '+round(hrs)+' 小时 ≈ '+days+' 个完整的 6 小时专注日。';
      const line4='\n\n清醒三问：\n1. 半年后，这件事能留下作品、真实技能或开心吗？\n2. 如果不干它，你最愿意把这 '+days+' 天拿去做什么？\n3. 你是在满足自己的目标，还是在替别人的表格打工？';
      return line1+line2+line3+line4;
    },
    note:'时间参考价可按你本地兼职净时薪（如 20–35 元/小时）填写。不是所有事都要赚钱，但值得知道自己付出了什么。'
  },
  budget:{
    title:'生活费日均预算',info:'把距离下次生活费到账的余额、固定开销和应急钱分开，算出今天实际能花多少。',refs:['23','07','181'],
    presets:[
      {label:'月生活费 1500（剩 20 天）',vals:[1200,20,200,200]},
      {label:'月底救急（剩 7 天）',vals:[320,7,40,50]},
      {label:'实习前过渡（30 天）',vals:[2500,30,600,400]}
    ],
    fields:[['手头可用余额（元）',1200],['距下次到账天数（天）',20,365],['期间固定必花项（话费/网费/买书等）',200],['应急预留（元）',200]],
    calc:([bal,days,fixed,reserve])=>{
      if(days<=0)return '天数需大于 0。';
      const free=bal-fixed-reserve;
      if(free<0)return '可用资金缺口 '+money(Math.abs(free))+' 元\n扣掉固定支出和应急预留后已超支，建议压缩非必要开销或调整预留。';
      const daily=free/days;
      return '每天安全可花 '+money(daily)+' 元\n剩余可支配 '+money(free)+' 元（共 '+round(days)+' 天），若三餐约占 75%，每日餐费约 '+money(daily*0.75)+' 元，零花约 '+money(daily*0.25)+' 元。';
    },
    note:'如果本月有大额体检、买教材或回家车票，请提前写进“固定必花项”。'
  },
  pay:{
    title:'兼职真实时薪',info:'按同一次、同一班或同一个月填写。把往返通勤、等开门、收摊和准备材料的时间全算进去。',refs:['12','15','74'],
    presets:[
      {label:'校外家教（含 1h 通勤）',vals:[160,12,2,1]},
      {label:'校内勤工助学',vals:[75,0,3,0.2]},
      {label:'周末展会/促销一天',vals:[220,35,8,2]}
    ],
    fields:[['拿到手的报酬（元）',150],['额外花费（车费/餐饮/材料，元）',30],['工作时间（小时）',5],['通勤、等候与准备（小时）',1]],
    calc:([income,cost,h,t])=>{
      if(h+t<=0)return '请填写实际用时。';
      const net=income-cost, realRate=net/(h+t), nominal=h>0?income/h:0;
      return '真实净时薪 '+money(realRate)+' 元/小时'+(nominal>0?'（表面时薪 '+money(nominal)+' 元）':'')+'\n净到手 '+money(net)+' 元，总耗时 '+round(h+t)+' 小时。';
    },
    note:'用于比较个人时间成本，不用于判定法定工资和工时。'
  },
  city:{
    title:'两城 Offer · 真实薪资结余对比',info:'对比两份不同城市或不同公司的 Offer：不要只看月薪数字，扣掉房租、通勤、日常开销和搬家成本，看一年到底能攒下多少钱、储蓄率有多高。',refs:['96','72','07'],
    presets:[
      {label:'一线 10k vs 省会 7k',vals:[8200,5900,2800,1200,2400,1700,1500,400]},
      {label:'大厂 8k×14薪 vs 稳妥 9k×12薪',vals:[7800,7600,2600,1800,2200,1900,1000,500]},
      {label:'外地实习 4.5k vs 本地 2.5k',vals:[4500,2500,1600,0,1500,900,1200,0]}
    ],
    fields:[['Offer 甲 · 每月实发到手（元）',8200],['Offer 乙 · 每月实发到手（元）',5900],['Offer 甲 · 每月房租水电（元）',2800],['Offer 乙 · 每月房租水电（元）',1200],['Offer 甲 · 餐饮通勤及日常（元）',2400],['Offer 乙 · 餐饮通勤及日常（元）',1700],['Offer 甲 · 搬家/中介等一次性费用',1500],['Offer 乙 · 搬家/中介等一次性费用',400]],
    calc:([a,b,c,d,e,f,g,h])=>{
      const x=a-c-e, y=b-d-f;
      const yrA=12*x-g, yrB=12*y-h, diff=yrA-yrB;
      const rateA=a>0?round(x/a*100):0, rateB=b>0?round(y/b*100):0;
      return '月结余：Offer 甲 '+money(x)+' 元（攒钱率 '+rateA+'%） ｜ Offer 乙 '+money(y)+' 元（攒钱率 '+rateB+'%）\n'+
        '首年净存：Offer 甲 '+money(yrA)+' 元 ｜ Offer 乙 '+money(yrB)+' 元\n'+
        (Math.abs(diff)<0.005?'两者第一年净结余基本持平。':'扣掉一次性开销后，第一年 '+(diff>0?'Offer 甲':'Offer 乙')+' 多存下 '+money(Math.abs(diff))+' 元。');
    },
    note:'按满 12 个月固定实发试算，未确定的年终奖建议先不计入。可退押金虽不计入损耗但会占用首月现金，另需综合评估行业成长空间与通勤时间。'
  },
  skill:{title:'按专业找开源 Skill'}
};
const round=n=>+n.toFixed(2);
const money=n=>n.toLocaleString('zh-CN',{maximumFractionDigits:2});
function node(tag,text='',cl=''){
  const n=document.createElement(tag);n.textContent=text;if(cl)n.className=cl;return n;
}
function related(refs){
  const block=node('div','接着看','related');
  for(const id of refs){
    if(!index.has(id))continue;
    const link=node('a',index.get(id).dataset.number+'　'+index.get(id).dataset.origTitle);
    link.href='#entry-'+id;block.append(link);
  }
  story.append(block);
}
function guideSkillLink(){
  const link=$('agentSkill').cloneNode(true);
  link.removeAttribute('id');
  link.className='agentLink';
  const area=node('div','','agentInvite');
  area.append(node('span','想让自己的 Agent 查这本指南？'),link);
  return area;
}
function tool(name){
  const cfg=tools[name];
  story.append(node('h2',cfg.title));
  if(name==='skill')return skillTool();
  if(name==='toolset'){
    story.append(node('p','点开试算，把数字改成自己的。计算在本机完成，访问开源项目需要联网。'));
    const list=node('div','','helpLinks');
    for(const b of all('#toolset button')){
      const st=b.querySelector('strong')?.textContent||b.textContent;
      const sm=b.querySelector('small')?.textContent||'';
      const link=node('button','');link.dataset.tool=b.dataset.tool;
      link.innerHTML='<span><strong>'+st+'</strong>'+(sm?'<em class="hubSub">'+sm+'</em>':'')+'</span><span>↗</span>';
      list.append(link);
    }
    story.append(list,guideSkillLink());return;
  }
  story.append(node('p',cfg.info));
  const fields=node('div','','fields'), output=node('output');
  const inputs=cfg.fields.map(([label,value,max])=>{
    const l=node('label',label),f=node('input');
    f.type='number';f.min='0';f.step='any';f.inputMode='decimal';f.value=value;
    if(max!==undefined)f.max=max;
    l.append(f);fields.append(l);return f;
  });
  function calculate(){
    const bad=inputs.some(f=>f.value===''||!f.validity.valid||!Number.isFinite(f.valueAsNumber));
    output.classList.toggle('invalid',bad||(name==='score'&&Math.abs([1,3,4].reduce((sum,i)=>sum+inputs[i].valueAsNumber,0)-100)>1e-7));
    output.textContent=bad?(name==='score'?'请填完各项，分数与权重应在 0 到 100 之间。':'请填完各项，使用非负数。'):cfg.calc(inputs.map(f=>f.valueAsNumber));
  }
  if(cfg.presets){
    const pBar=node('div','快捷场景：','toolPresets');
    for(const pr of cfg.presets){
      const pb=node('button',pr.label);pb.type='button';
      pb.onclick=()=>{pr.vals.forEach((v,i)=>{if(inputs[i])inputs[i].value=v});calculate()};
      pBar.append(pb);
    }
    story.append(pBar);
  }
  const actions=node('div','','toolActions');
  const copyOut=node('button','复制试算结果','play');
  copyOut.type='button';
  copyOut.onclick=async()=>{
    try{await navigator.clipboard.writeText(cfg.title+'\n'+output.textContent);message('试算结果已复制')}
    catch{message('复制失败，请手动选中复制')}
  };
  const reset=node('button','恢复例子','secondary');
  reset.type='button';
  reset.onclick=()=>{inputs.forEach((f,i)=>f.value=cfg.fields[i][1]);calculate()};
  actions.append(copyOut,reset);
  fields.oninput=calculate;calculate();
  story.append(fields,output,node('p',cfg.note,'scope'),actions);
  related(cfg.refs);
}
function skillTool(){
  const items=JSON.parse($('skills').textContent);
  const label=node('label','按专业、任务或项目名查找','toolLabel'), filter=node('input');
  filter.type='search';filter.placeholder='试试「数学」「文献」或「设计」';
  label.append(filter);
  const majors=['全部',...new Set(items.map(s=>s.major))];
  let activeMajor='全部';
  const chips=node('div','','skillChips');
  const status=node('div','','skillCount'), list=node('div','','skillList');
  status.setAttribute('role','status');
  function link(text,url){
    const a=node('a',text);
    a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
  }
  function update(){
    const q=normalize(filter.value);
    const found=items.filter(s=>(activeMajor==='全部'||s.major===activeMajor)&&normalize([s.major,s.task,s.name,s.example,s.repo].join(' ')).includes(q));
    status.textContent=found.length?'找到 '+found.length+' 项技能':'没有匹配的技能。换个短词，或清空搜索框试试。';
    list.replaceChildren();
    for(const s of found){
      const card=node('section'), title=node('h3'), meta=node('div','','repo');
      title.append(link(s.task+' ↗',s.url));
      meta.append(link(s.repo,'https://github.com/'+s.repo),node('span','★ '+s.stars.toLocaleString('en-US')+' · '+s.license));
      card.append(node('span',s.major,'tag'),title,node('code',s.name),node('p',s.example),meta);
      list.append(card);
    }
  }
  for(const m of majors){
    const btn=node('button',m,m==='全部'?'active':'');
    btn.type='button';
    btn.onclick=()=>{
      activeMajor=m;
      chips.querySelectorAll('button').forEach(x=>x.classList.toggle('active',x===btn));
      update();
    };
    chips.append(btn);
  }
  filter.oninput=update;update();
  story.append(guideSkillLink(),node('p','下面是各专业常用的开源技能。点任务名查看原作者的 SKILL.md，点仓库名查安装方法。'),
    node('p','星数为整个 GitHub 仓库的记录（2026 年 12 月 17 日），这里列的是用法示例，未逐项安装测试。','scope'),label,chips,status,list);
  related(['163','108','107']);
}
function handleHash(){
  if(location.hash==='#angel'){show('angel');return}
  if(location.hash==='#intro'){show('intro');return}
  if(location.hash==='#author'){show('author');return}
  if(location.hash==='#download'){show('download');return}
  const id=location.hash.match(/^#entry-(\d+)$/)?.[1];
  if(id&&index.has(resolveId(id))){show(resolveId(id));return}
  const chapter=chapterRedirects[id]||location.hash.match(/^#chapter-(\d+)$/)?.[1];
  if(chapter&&chapters.has(chapter)){
    if(reader.open)closeReader();
    clear();activeChapter=chapter;refresh();scrollToResults();
  }
}
window.addEventListener('hashchange',handleHash);
render();handleHash();
