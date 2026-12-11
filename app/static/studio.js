'use strict';
const $ = id => document.getElementById(id);
const themes = [...document.querySelectorAll('[name=theme]')].map(input => input.value);
const libraryKey = 'slidecraft.library.v1';
let library = [], deck, activeId, index = 0, revision = 0, timer;
const status = message => $('status').textContent = message;
function button(parent, label, action, disabled=false) {
  const control = document.createElement('button');
  control.textContent = label;
  control.onclick = () => Promise.resolve().then(action).catch(e => status(e.message));
  control.disabled = disabled;
  parent.append(control);
}
async function post(path, data) {
  const response = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
  if (!response.ok) throw Error((await response.json().catch(() => ({}))).error || 'Request failed. Check your inputs.');
  return response;
}
const player = () => post('/api/render?index='+index, deck).then(response => response.text());
function persist(items) {
  localStorage.setItem(libraryKey, JSON.stringify(items));
  library = items;
  historyList();
}
function historyList() {
  $('history').replaceChildren();
  for (const entry of library) {
    const row = document.createElement('div'), title = document.createElement('strong');
    title.textContent = entry.deck.title;
    row.append(title);
    button(row,'Open', () => openDeck(structuredClone(entry.deck), entry.id));
    button(row,'Rename', () => {
      const name = prompt('Presentation name', entry.deck.title)?.trim();
      if (!name) return;
      if (name.length > 100) throw Error('Use a name of up to 100 characters.');
      persist(library.map(e => e.id === entry.id ? {...e, deck:{...e.deck,title:name}} : e));
      if (activeId === entry.id) {deck.title=name; refresh();}
    });
    button(row,'Delete', () => {
      if (!confirm('Remove this saved presentation?')) return;
      persist(library.filter(e => e.id !== entry.id));
      if (activeId === entry.id) activeId = crypto.randomUUID();
    });
    $('history').append(row);
  }
}
async function openDeck(data, id=crypto.randomUUID()) {
  await post('/api/render', data);
  deck=data; activeId=id; index=0;
  $('workspace').hidden=false;
  refresh();
  $('workspace').scrollIntoView();
}
function preview() {
  const current = ++revision;
  clearTimeout(timer);
  timer=setTimeout(async () => {
    try {
      const html=await player();
      if (current===revision) $('frame').srcdoc=html;
    } catch(e) {if (current===revision) status(e.message);}
  },120);
}
function field(label, key, options, limit) {
  const slide=deck.slides[index], wrapper=document.createElement('label');
  const input=document.createElement(options ? 'select' : 'textarea');
  wrapper.textContent=label;
  if (options) options.forEach(value => input.add(new Option(value,value)));
  input.value=key==='theme' ? deck.theme : key==='bullets' ? slide.bullets.join('\n') : slide[key] || '';
  if (limit) input.maxLength=limit;
  input.oninput=() => {
    if (key==='theme') deck.theme=input.value;
    else slide[key]=key==='bullets' ? input.value.split('\n').filter(Boolean) : input.value;
    preview();
  };
  wrapper.append(input); $('editor').append(wrapper);
}
function refresh(renderPreview=true) {
  $('name').textContent=deck.title + (deck.mode==='demo' ? ' · Demo' : '');
  const slides=deck.slides, nav=$('navigation');
  nav.replaceChildren();
  function move(i){index=i;refresh();}
  button(nav,'Previous',()=>move(index-1),index===0);
  nav.append(' Slide '+(index+1)+' of '+slides.length+' ');
  button(nav,'Next',()=>move(index+1),index===slides.length-1);
  $('editor').replaceChildren();
  field('Design template','theme',themes);
  field('Layout','layout',['title','list','statement']);
  field('Slide title','title',null,100); field('Main content','content',null,240);
  field('Bullets · one per line, up to 4 × 90 characters','bullets',null,363);
  field('Speaker notes','notes',null,1000);
  const actions=$('actions'); actions.replaceChildren();
  function insert(slide){slides.splice(index+1,0,slide);move(index+1);}
  button(actions,'Add slide',()=>insert({title:'New slide',content:'',bullets:[],notes:'',layout:'list'}),slides.length>=10);
  button(actions,'Duplicate',()=>insert(structuredClone(slides[index])),slides.length>=10);
  button(actions,'Delete slide',()=>{slides.splice(index,1);move(Math.min(index,slides.length-1));},slides.length===1);
  function reorder(offset){const [slide]=slides.splice(index,1);slides.splice(index+offset,0,slide);move(index+offset);}
  button(actions,'Move earlier',()=>reorder(-1),index===0);
  button(actions,'Move later',()=>reorder(1),index===slides.length-1);
  button(actions,'Save to library',async()=>{
    const entry={id:activeId,deck:structuredClone(deck)};
    await post('/api/render',entry.deck);
    persist([entry,...library.filter(e=>e.id!==entry.id)]);status('Saved in this browser.');
  });
  button(actions,'Download HTML',async()=>download(await player(),'html','text/html'));
  button(actions,'Download JSON',async()=>{await player();download(JSON.stringify(deck,null,2),'json','application/json');});
  button(actions,'Print / PDF',async()=>{const html=await player();const frame=$('frame');frame.onload=()=>{frame.onload=null;frame.contentWindow.print();};frame.srcdoc=html;});
  if (renderPreview) preview();
}
function download(text,ext,type){
  const url=URL.createObjectURL(new Blob([text],{type})), link=document.createElement('a');
  link.href=url; link.download=deck.title+'.'+ext; link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
const frame=document.createElement('iframe');
frame.id='frame';frame.title='Presentation viewer';frame.allowFullscreen=true;$('preview').append(frame);
frame.addEventListener('load', () => {
  frame.contentDocument.addEventListener('slidechange', event => {
    index = event.detail;
    refresh(false);
  });
});
$('brief').onsubmit=async event=>{
  event.preventDefault();
  const data=Object.fromEntries(new FormData(event.target));data.count=Number(data.count);
  const submit=event.target.querySelector('.primary'); submit.disabled=true;status('Preparing presentation…');
  try {await openDeck(await (await post('/api/generate',data)).json());status(data.mode==='demo'?'Demo uses the predefined campus garden example.':'Presentation generated.');}
  catch(e){status(e.message);}finally{submit.disabled=false;}
};
$('appearance').onclick=()=>document.documentElement.classList.toggle('dark');
$('importButton').onclick=()=>$('file').click();
$('file').onchange=async event=>{
  try {const file=event.target.files[0];if(!file)return;if(file.size>256000)throw Error('Choose a JSON file smaller than 256 KB.');
    await openDeck(JSON.parse(await file.text()));status('Imported. Save to keep this presentation.');}
  catch(e){status(e.message);}finally{event.target.value='';}
};
try {library=JSON.parse(localStorage.getItem(libraryKey)||'[]');historyList();}
catch {library=[];status('The browser library could not be loaded.');}
