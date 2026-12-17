'use strict';
const $=id=>document.getElementById(id);
const all=s=>Array.from(document.querySelectorAll(s));
const cards=all('article');
const index=new Map(cards.map(c=>[c.dataset.id,c]));
const normalize=s=>s.normalize('NFKC').toLowerCase().replace(/\s/g,'');
const content=new Map(cards.map(c=>[c,normalize([c.querySelector('h3').textContent,c.querySelector('.summary').textContent,
  ...Array.from(c.querySelector('template').content.children).filter(el=>!el.matches('.nextStory')).map(el=>el.textContent),
  c.dataset.tags,c.dataset.scope,c.dataset.year,c.dataset.number.replace('·','')].join(' '))]));
const input=$('searchBox'), topic=$('readingTopic'), evidence=$('evidenceFilters'), sort=$('ordering');
const reader=$('reader'), story=$('story'), key='college-guide.favorites.v1';
const chapters=new Map(all('[data-cat]').map(b=>[b.dataset.cat,b.textContent.trim()]));
let activeChapter='', year='', savedOnly=false, limit=12, current='', trail=[], priorFocus=null, timer, available=true;
let saved=new Set();
try{
  saved=new Set(JSON.parse(localStorage.getItem(key)||'[]').filter(id=>index.has(id)));
}catch(e){available=false}
function saveUI(){
  $('saves').setAttribute('aria-pressed',savedOnly);
  $('saves').querySelector('span').textContent=saved.size;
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
}
function render(){
  const tokens=input.value.replace(/·/g,'').trim().normalize('NFKC').toLowerCase().split(/\s+/).filter(Boolean);
  const ids=topic.value?topic.value.split(' '):[];
  const chapter=activeChapter && document.querySelector('[data-chapter-intro="'+activeChapter+'"]');
  const rank=ids.length?ids:chapter?[]:year?all('.plan[data-name="'+year+'"] .ref').map(a=>a.hash.slice(7)):[];
  const filtering=!!(tokens.length||ids.length||activeChapter||evidence.value);
  $('heading').textContent=savedOnly?'我的收藏':tokens.length?'搜索结果':chapter?chapters.get(activeChapter):year?year+'选读':'全部问题';
  all('[data-chapter-intro]').forEach(el=>el.hidden=el!==chapter||savedOnly||!!tokens.length||!!evidence.value||!!year);
  all('[data-cat]').forEach(b=>b.setAttribute('aria-pressed',activeChapter===b.dataset.cat));
  all('[data-year]').forEach(b=>b.setAttribute('aria-pressed',year===b.dataset.year));
  all('.plan').forEach(p=>p.hidden=p.dataset.name!==year||filtering||savedOnly);
  all('nav button').forEach(b=>b.classList.toggle('chosen',!savedOnly&&(year?b.dataset.nav==='plans':b.dataset.nav==='guide')));
  $('reset').hidden=!(filtering||year||savedOnly);
  $('ordering').disabled=ids.length>0;
  $('sceneName').hidden=!ids.length;
  $('sceneName').textContent=ids.length?topic.selectedOptions[0].textContent:'';
  const result=cards.filter(c=>{
    const d=c.dataset;
    return (!savedOnly||saved.has(d.id))&&(!year||d.year.includes(year))&&
      (!activeChapter||activeChapter===d.section)&&(!ids.length||ids.includes(d.id))&&
      (!evidence.value||evidence.value===d.level)&&
      tokens.every(t=>{
        if(/^#\d+$/.test(t))return d.id===t.slice(1).padStart(2,'0');
        if(/^#?\d\d\.\d\d$/.test(t))return d.code===t.replace('#','');
        return content.get(c).includes(t);
      });
  });
  function weight(c){
    const n=rank.indexOf(c.dataset.id),title=normalize(c.querySelector('h3').textContent);
    const aliases=c.dataset.tags.split(' ').map(normalize);
    const boost=tokens.reduce((s,t)=>s+(title.includes(t)?2:aliases.some(a=>a.includes(t))?1:0),0);
    return (n===-1?500+cards.indexOf(c):n)-1000*boost;
  }
  if(sort.value==='pick'||ids.length)result.sort((a,b)=>weight(a)-weight(b));
  else result.reverse();
  const pageSize=chapter?result.length:limit;
  const visible=result.slice(0,pageSize);
  const show=new Set(visible);
  for(const c of cards)c.hidden=!show.has(c);
  $('cards').replaceChildren(...visible,...cards.filter(c=>!show.has(c)));
  $('empty').hidden=result.length!==0;
  $('empty').querySelector('p').textContent=savedOnly&&!saved.size?'看到想留着的内容，点问题右上角的书签。收藏保存在当前浏览器。':'没找到符合全部条件的问题。试试取消筛选，或换个短一点的词。';
  $('resultCount').textContent='共 '+result.length+' 条';
  $('more').hidden=result.length<=pageSize;
  if(!$('more').hidden)$('more').textContent='再看 '+Math.min(12,result.length-limit)+' 条　↓';
  saveUI();
}
function refresh(){
  limit=12;render();
  if(!reader.open)updateHash('');
}
function clear(){
  savedOnly=false; year=''; activeChapter='';
  for(const f of [input,topic,evidence])f.value='';
  sort.value='pick';
}
function jump(where){$(where).scrollIntoView({block:'start'})}
function chooseYear(y){
  clear(); year=y; refresh(); jump('guide');
}
input.addEventListener('input',()=>{
  year='';savedOnly=false;activeChapter=topic.value=evidence.value='';refresh();
});
$('searchForm').onsubmit=e=>{e.preventDefault();input.blur();jump('results')};
for(const f of [topic,evidence,sort])f.onchange=()=>{
  if(f===topic&&f.value){year='';activeChapter=evidence.value=input.value='';savedOnly=false}
  refresh();
};
$('more').onclick=()=>{
  const start=limit;limit+=12;render();
  const next=$('cards').children[start];
  if(next)next.querySelector('h3 a').focus({preventScroll:true});
};
$('saves').onclick=()=>{const on=!savedOnly;clear();savedOnly=on;refresh();jump('guide')};
$('reset').onclick=()=>{clear();refresh();jump('guide')};
document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!reader.open&&!e.ctrlKey&&!e.metaKey&&!/INPUT|TEXTAREA|SELECT/.test(e.target.tagName)){
    e.preventDefault();window.scrollTo(0,0);input.focus();
  }
});
function message(text){
  clearTimeout(timer);
  (reader.open?reader:document.body).append($('toast'));
  $('toast').textContent=text;
  timer=setTimeout(()=>$('toast').textContent='',2500);
}
const panels={intro:'序章与专业去向',citation:'引用说明',manual:'原章与页码',helpPanel:'紧急求助'};
function updateHash(id){
  const fragment=index.has(id)?'#entry-'+id:activeChapter?'#chapter-'+activeChapter:'';
  if(fragment===location.hash)return;
  try{history.replaceState(null,'',location.href.split('#')[0]+fragment)}catch(e){}
}
function show(name,restore=null){
  if(!index.has(name)&&!panels[name]&&!tools[name])return;
  if(!reader.open){
    priorFocus=document.activeElement;trail=[];
  }else if(!restore&&current!==name){
    trail.push({name:current,scroll:story.scrollTop,nodes:Array.from(story.childNodes)});
  }
  current=name;
  const c=index.get(name);
  $('saveStory').hidden=!c;
  $('goBack').hidden=!trail.length;
  $('crumb').textContent=c?'大学指南　/　'+c.dataset.number:panels[name]||'实用工具';
  story.dataset.section=c?c.dataset.section:'';
  story.replaceChildren();
  if(restore)story.append(...restore.nodes);
  else if(c){
    story.append(c.querySelector('template').content.cloneNode(true));
    if(['104','145','147','13'].includes(name)){
      for(const quote of story.querySelectorAll('blockquote')){
        const copy=node('button','复制提示词','copyPrompt');
        copy.onclick=async()=>{
          try{await navigator.clipboard.writeText(quote.textContent);message('提示词已复制')}
          catch{
            const r=document.createRange(), selection=window.getSelection();
            r.selectNodeContents(quote);selection.removeAllRanges();selection.addRange(r);
            message('已选中提示词，请用系统复制');
          }
        };
        quote.after(copy);
      }
    }
  }
  else if(panels[name])story.append($(name).content.cloneNode(true));
  else tool(name);
  saveUI();updateHash(name);
  if(!reader.open)reader.showModal();
  story.focus({preventScroll:true});
  story.scrollTop=restore?restore.scroll:0;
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
  if(b.hash?.startsWith('#entry-')&&!e.ctrlKey&&!e.metaKey){e.preventDefault();show(b.hash.slice(7))}
  else if(d.save)toggleSave(d.save);
  else if(d.open)show(d.open);
  else if(d.tool)show(d.tool);
  else if(d.home!==undefined){e.preventDefault();clear();refresh();window.scrollTo(0,0)}
  else if(d.year!==undefined)chooseYear(d.year);
  else if(d.nav==='plans')chooseYear(year||'大一');
  else if(d.nav==='toolset')show('toolset');
  else if(d.nav==='guide'){clear();refresh();jump('guide')}
  else if(d.cat!==undefined){
    const next=activeChapter===d.cat?'':d.cat;
    clear();activeChapter=next;refresh();jump('guide');
  }
});
const tools={
  toolset:{title:'工具箱'},
  score:{
    title:'期末分数试算',info:'各项按百分制填写。没有期中考试，把期中权重改成 0，再调平时和期末的占比。',refs:['144','104','103'],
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
  gpa:{
    title:'绩点规划',info:'按学分加权试算，输入实际计入同一口径的课程。',refs:['08','47','53'],
    fields:[['已修学分',90],['当前平均绩点',3.5],['还可修的学分',30],['希望达到的绩点',3.6],['本校满绩',4]],
    calc:([a,b,c,d,max])=>{
      if(!max||max<b||max<d)return '先核对满绩、当前绩点和目标。';
      if(!c)return '没有剩余学分可计入。当前绩点为 '+b+'。';
      const needed=Math.max(0,(d*(a+c)-a*b)/c);
      const best=(a*b+c*max)/(a+c);
      return (needed>max+1e-9?'剩余课程全拿满绩也够不到目标。':'剩余课程的平均绩点至少要达到 '+roundUp(needed)+'。')+'\n按当前学分，最高可达约 '+round(best)+'。';
    },
    note:'本工具不处理重修替换、排名加分或只记通过的课程。申请时看截止学期。'
  },
  pay:{
    title:'兼职时薪',info:'按同一次、同一班或同一个月填写。等开门、收摊和准备材料的时间都算进去。',refs:['12','15','74'],
    fields:[['拿到手的报酬（元）',150],['额外花费（元）',30],['工作时间（小时）',5],['通勤、等候与准备（小时）',1]],
    calc:([income,cost,h,t])=>h+t>0?'实际每小时 '+money((income-cost)/(h+t))+' 元\n净收入 '+money(income-cost)+' 元，共用时 '+round(h+t)+' 小时。':'请填写实际用时。',
    note:'用于比较个人时间成本，不用于判定法定工资和工时。'
  },
  city:{
    title:'城市收支对比',info:'两份工作按每月到手的固定收入比较。食宿、通勤和必要支出按各地真实报价填，没确定的奖金先不算。',refs:['96','72','07'],
    fields:[['甲 · 每月到手',8000],['乙 · 每月到手',6100],['甲 · 月租',2800],['乙 · 月租',1250],['甲 · 通勤及其他开销',2400],['乙 · 通勤及其他开销',1800],['甲 · 一次性不退费用',1200],['乙 · 一次性不退费用',400]],
    calc:([a,b,c,d,e,f,g,h])=>{
      const x=a-c-e,y=b-d-f,diff=12*(x-y)-g+h;
      return '月结余　甲 '+money(x)+' 元　乙 '+money(y)+' 元\n扣掉一次性开销后，第一年'+(Math.abs(diff)<0.005?'两边结余相同。':(diff>0?'甲':'乙')+'多留 '+money(Math.abs(diff))+' 元。');
    },
    note:'示例按工作满十二个月计算。可退押金会占用现金，首月要另备。也考虑通勤时间、亲友支持和下一份工作的选择。'
  },
  skill:{title:'开源 Skill'}
};
const round=n=>+n.toFixed(3);
const roundUp=n=>Math.ceil(n*1000-1e-7)/1000;
const money=n=>n.toLocaleString('zh-CN',{maximumFractionDigits:2});
function node(tag,text='',cl=''){
  const n=document.createElement(tag);n.textContent=text;if(cl)n.className=cl;return n;
}
function related(refs){
  const block=node('div','接着看','related');
  for(const id of refs){
    const link=node('a',index.get(id).dataset.number+'　'+index.get(id).querySelector('h3').textContent);
    link.href='#entry-'+id;block.append(link);
  }
  story.append(block);
}
function tool(name){
  const cfg=tools[name];
  story.append(node('h2',cfg.title));
  if(name==='skill')return skillTool();
  if(name==='toolset'){
    story.append(node('p','点开试算，把数字改成自己的。计算在本机完成，访问开源项目需要联网。'));
    const list=node('div','','helpLinks');
    for(const b of all('#toolset button')){
      const link=node('button',b.textContent+'　↗');link.dataset.tool=b.dataset.tool;list.append(link);
    }
    story.append(list);return;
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
  const reset=node('button','恢复例子','secondary');
  reset.onclick=()=>{inputs.forEach((f,i)=>f.value=cfg.fields[i][1]);calculate()};
  fields.oninput=calculate;calculate();
  story.append(fields,output,node('p',cfg.note,'scope'),reset);
  related(cfg.refs);
}
function skillTool(){
  const items=JSON.parse($('skills').textContent);
  const label=node('label','按专业、任务或项目名查找','toolLabel'), filter=node('input');
  filter.type='search';filter.placeholder='试试「数学」「文献」或「设计」';
  label.append(filter);
  const status=node('div','','skillCount'), list=node('div','','skillList');
  status.setAttribute('role','status');
  function link(text,url){
    const a=node('a',text);
    a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
  }
  function update(){
    const q=normalize(filter.value);
    const found=items.filter(s=>normalize([s.major,s.task,s.name,s.example,s.repo].join(' ')).includes(q));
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
  filter.oninput=update;update();
  story.append(node('p','点任务名看原作者的 SKILL.md，点仓库名查安装方法。先读权限和依赖，拿一份公开材料试手。'),
    node('p','星数为整个 GitHub 仓库的记录（2026 年 12 月 17 日），这里列的是用法示例，未逐项安装测试。','scope'),label,status,list);
  related(['163','108','107']);
}
function handleHash(){
  const id=location.hash.match(/^#entry-(\d+)$/)?.[1];
  if(id&&index.has(id)){show(id);return}
  const chapter=location.hash.match(/^#chapter-(\d+)$/)?.[1];
  if(chapter&&chapters.has(chapter)){
    if(reader.open)closeReader();
    clear();activeChapter=chapter;refresh();jump('guide');
  }
}
window.addEventListener('hashchange',handleHash);
render();handleHash();
