const RSS=(()=>{
'use strict';
const doc=document,one=(s,p=doc)=>p.querySelector(s),all=(s,p=doc)=>[...p.querySelectorAll(s)];
const root=one('#board'),editor=!!one('#addRSS'),prefix=location.pathname.match(/^\/w\/[a-z0-9-]+/)?.[0]||'';
const esc=s=>String(s??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const url=s=>/^https?:\/\//i.test(s||'')?esc(s):'';
const color=v=>/^#[a-f0-9]{6}$/i.test(v)?v:'#79bfff';
const date=t=>t?new Date(t*1000).toLocaleString('fr-FR',{dateStyle:'short',timeStyle:'short'}):'Jamais';
const daysAgo=n=>{let d=new Date();d.setDate(d.getDate()-n);return d.toLocaleDateString('sv-SE')};
const size=n=>(n/1048576).toFixed(2)+' Mo';
const minutes=a=>Math.max(1,Math.ceil((a.chars||a.body?.length||0)/1200))+' min';
const frequencies={0:'Manuelle',5:'5 minutes',15:'15 minutes',30:'30 minutes',60:'1 heure',180:'3 heures',360:'6 heures',720:'12 heures',1440:'24 heures'};
const modes={compact:'Liste compacte',detail:'Liste détaillée',cards:'Cartes',magazine:'Magazine',gallery:'Galerie',ticker:'Bandeau défilant'};
let info,reader,revision=0,refreshTimer,previewTimer,lastSync=0;
const snapshots=new Map();
async function call(action,data={}){
 const response=await fetch(prefix+'/api/rss/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 const r=await response.json();
 if(!response.ok||r.error)throw Error(r.error||'Service RSS indisponible');
 return r;
}
function toast(text){
 let el=one('#rssToast')||doc.createElement('div');el.id='rssToast';el.setAttribute('role','status');
 (all('dialog[open]').at(-1)||doc.body).append(el);el.textContent=text;
 clearTimeout(el.timer);el.timer=setTimeout(()=>el.remove(),4500);
}
const guard=fn=>async(...args)=>{try{return await fn(...args)}catch(e){toast(e.message)}};
function btn(key,label,tip=label){return '<button type="button" data-do="'+key+'" title="'+esc(tip)+'" aria-label="'+esc(tip)+'">'+esc(label)+'</button>'}
function field(name,label,value='',type='text',extra=''){
 return '<label>'+esc(label)+'<input type="'+type+'" name="'+name+'" value="'+esc(value)+'" '+extra+'></label>';
}
function check(name,label,value){return '<label class="r-check"><input type="checkbox" name="'+esc(name)+'" '+(value?'checked':'')+'> '+esc(label)+'</label>'}
function select(name,label,options,value){
 return '<label>'+esc(label)+'<select name="'+name+'">'+Object.entries(options).map(([v,n])=>'<option value="'+esc(v)+'" '+(String(value)===v?'selected':'')+'>'+esc(n)+'</option>').join('')+'</select></label>';
}
function values(el){
 const obj={};
 for(const e of all('[name]',el))obj[e.name]=e.type==='checkbox'?e.checked:e.type==='number'?Number(e.value):e.value.trim();
 return obj;
}
function dialog(title,content,wide=false){
 const el=doc.createElement('dialog');el.className='r-dialog'+(wide?' r-wide':'');
 el.innerHTML='<div class="r-top"><strong>'+esc(title)+'</strong>'+btn('close','×','Fermer')+'</div>'+content;
 doc.body.append(el);el.showModal();
 one('[data-do=close]',el).onclick=()=>el.close();
 el.addEventListener('close',()=>el.remove(),{once:true});
 return el;
}
function on(el,key,fn){one('[data-do="'+key+'"]',el).onclick=guard(fn)}
function download(name,text,type='text/plain'){
 if(native){native.postMessage({file:name,text});return}
 const a=doc.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;
 doc.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function relative(t){
 const mins=Math.floor((Date.now()/1000-t)/60);
 return mins<1?'maintenant':mins<60?mins+' min':mins<1440?Math.floor(mins/60)+' h':Math.floor(mins/1440)+' j';
}
function folders(){
 const paths=new Set(info.config.folders);
 for(const f of info.feeds){
  let p='';for(const part of f.folder.split('/').filter(Boolean)){p=p?p+'/'+part:part;paths.add(p)}
 }
 return [...paths].sort();
}
function folderFeeds(folder){return info.feeds.filter(f=>!folder||(f.folder+'/').startsWith(folder+'/'))}
function sources(w){return info.feeds.filter(f=>(!w.feeds?.length&&!w.folders?.length)||w.feeds?.includes(f.id)||w.folders?.some(k=>(f.folder+'/').startsWith(k+'/')))}
function query(w){
 const smart=info.config.searches.find(s=>s.id===w.smart)?.query||{};
 return {...smart,feeds:w.feeds||[],folders:w.folders||[],asc:w.asc,limit:w.limit,unread:smart.unread||w.unread||w.hideRead};
}
const pictures=new Map();
const observer=new IntersectionObserver(entries=>{
 for(const e of entries){
  if(!e.isIntersecting)continue;
  const img=e.target;observer.unobserve(img);
  const target=img.dataset.pic;
  if(!info?.config.images||!target)continue;
  if(!pictures.has(target)){
   if(pictures.size>70)pictures.delete(pictures.keys().next().value);
   pictures.set(target,call('image',{url:target}).then(r=>r.src).catch(()=>''));
  }
  pictures.get(target).then(src=>{if(src&&img.isConnected&&info.config.images)img.src=src;else img.remove()});
 }
});
function hydrate(el){for(const img of all('[data-pic]',el))observer.observe(img)}
function pic(src,cls='r-thumb'){
 return src&&info?.config.images?'<img class="'+cls+'" alt="" data-pic="'+url(src)+'">':'';
}
const defaults={mode:'detail',icon:'📰',accent:'#84baff',limit:6,interval:30,font:14,thumb:90,lines:2,images:true,favicon:true,source:true,date:true,counter:true,scroll:true,unread:true,height:400};
function toolbar(){
 return btn('sync','↻','Actualiser')+
  btn('all','✓','Marquer comme lus les articles affichés uniquement')+
  btn('block-read','✓✓','Marquer tout le bloc comme lu, même les articles non affichés')+
  btn('search','⌕','Rechercher')+btn('expand','⛶','Ouvrir le lecteur')+btn('more','⋯','Autres actions');
}
function markup(c,edit,live){
 const w=c.rss,online=edit||live;
 const tools=toolbar();
 const controls=edit?'<button class="edit" data-act="config" title="Configurer le flux RSS">⚙</button><button class="edit" data-act="collapse" title="Replier ou déplier">'+(c.collapsed?'▸':'▾')+'</button>':'';
 return '<section class="panel rss-panel" data-id="'+esc(c.id)+'" data-x="'+Number(c.x)+'" data-y="'+Number(c.y)+'" data-w="'+Number(c.w)+'" style="background:'+color(c.color)+';--accent:'+color(w.accent)+'" '+(online?'data-rss="'+esc(JSON.stringify(w))+'"':'')+'><div class="panelhead"><strong>'+esc(w.icon)+' '+esc(c.name)+'</strong><span class="r-count"></span>'+(online?'<div class="r-tools">'+tools+'</div>':'')+controls+'</div><div class="items rss-widget '+(c.collapsed?'hidden':'')+'">'+(online?'Chargement…':snapshots.get(c.id)||'Aucun article')+'</div></section>';
}
async function snapshot(){
 const blocks=state.categories.filter(c=>c.rss);
 if(!blocks.length)return;
 info=await call('info');
 for(const c of blocks){
  const result=await call('query',query(c.rss));
  const when=Math.max(0,...sources(c.rss).map(f=>f.updated));
  snapshots.set(c.id,'<small>Dernière actualisation : '+date(when)+'</small>'+result.items.map(a=>'<p><a target="_blank" rel="noopener noreferrer" href="'+url(a.url)+'">'+esc(a.title)+'</a><br><small>'+esc(a.source)+' · '+date(a.published)+'</small></p>').join(''));
 }
}
function sourceLink(a){
 const href=url(a.url);
 if(!href)return '';
 const label='Ouvrir l’article source dans un nouvel onglet';
 return '<a class="r-original" href="'+href+'" target="_blank" rel="noopener noreferrer" title="'+label+'" aria-label="'+label+' : '+esc(a.title)+'">↗</a>';
}
function item(a,w,i){
 const compact=w.mode==='compact'||w.mode==='ticker'||(w.mode==='magazine'&&i);
 const photo=w.images?pic(a.image):'';
 const cover=photo?'<span class="r-photo">'+photo+'</span>':'';
 const meta=[w.source&&!compact?esc(a.source):'',w.date?(compact?relative(a.published):date(a.published)):''].filter(Boolean).join(' · ');
 return '<article class="r-item '+(compact?'r-mini ':'')+(a.seen?'r-read':'')+'" data-key="'+a.id+'" style="--mark:'+color(a.color||w.accent)+'" draggable="true">'+cover+sourceLink(a)+
 '<div><button class="r-title" data-do="open">'+(w.favicon?pic(a.icon,'r-icon'):'')+esc(a.title)+'</button><small>'+meta+'</small>'+
 (!compact&&w.mode!=='gallery'&&w.lines?'<p>'+esc(a.summary)+'</p>':'')+
 (w.mode==='cards'?btn('star',a.star?'★':'☆','Favori')+btn('later',a.later?'✓':'◷','À lire plus tard')+btn('seen',a.seen?'●':'✓','Changer le statut'):'')+'</div></article>';
}
const paints=new WeakMap();
async function paint(panel,w,preview=false){
 const box=one('.rss-widget',panel),q=query(w);
 const token={};
 paints.set(panel,token);
 const previous=one('.r-items',box);
 const progressive=w.scroll!==false&&w.mode!=='ticker';
 const extra=progressive&&!preview?Number(previous?.dataset.extra||0):0;
 const result=await call('query',q);
 let offset=result.items.filter(a=>!a.seen).length;
 let remaining=result.unread-offset;
 async function next(limit){
  const page=await call('query',{...q,unread:true,offset,limit});
  offset+=page.items.length;
  remaining=page.items.length?page.total-offset:0;
  const ids=new Set(result.items.map(a=>a.id));
  const added=page.items.filter(a=>!ids.has(a.id));
  result.items.push(...added);
  return added;
 }
 // Reconstituer les pages déjà chargées lors des actualisations périodiques.
 for(let n=extra;n>0&&remaining>0;n-=200)await next(Math.min(n,200));
 if(!panel.isConnected||paints.get(panel)!==token)return;
 const count=one('.r-count',panel);
 if(count)count.textContent=w.counter?result.unread:'';
 const feeds=sources(w),errors=feeds.filter(f=>f.error),when=Math.max(0,...feeds.map(f=>f.updated));
 const list=doc.createElement('div');list.className='r-items r-'+w.mode;
 list.style.cssText='--thumb:'+Number(w.thumb)+'px;--font:'+Number(w.font)+'px;--lines:'+Number(w.lines);
 if(progressive){
  list.classList.add('r-scroll');
  list.style.maxHeight=(Number(w.height)||400)+'px';
  list.tabIndex=0;
  list.dataset.extra=extra;
 }
 list.innerHTML=result.items.map((a,i)=>item(a,w,i)).join('')||'<p>'+(feeds.length?'Aucun article pour ce filtre.':'Aucun abonnement.')+'</p>';
 const foot=doc.createElement('div');foot.className='r-foot';
 foot.innerHTML=(w.mode==='ticker'?btn('pause','Ⅱ','Pause ou reprise'):'')+btn('expand','Voir tous les articles →')+
 '<small>'+ (feeds.some(f=>info.busy.includes(f.id))?'Actualisation…':date(when))+'</small>'+
 (errors.length?'<small class="danger">'+esc(errors[0].name+' : '+errors[0].error)+'</small>':'')+(!feeds.length?btn('manage','＋ Abonnement'):'');
 const top=previous?.scrollTop||0;
 box.replaceChildren(list,foot);hydrate(box);
 list.scrollTop=top;
 if(preview)return;
 if(progressive){
  const more=doc.createElement('button');
  more.type='button';more.textContent='10 non lus suivants ↓';
  foot.prepend(more);
  const updateMore=()=>{more.hidden=remaining<=0||list.scrollHeight>list.clientHeight};
  const resize=new ResizeObserver(()=>{if(!list.isConnected)resize.disconnect();else updateMore()});
  resize.observe(list);
  previous?.disconnectResize?.();
  list.disconnectResize=()=>resize.disconnect();
  let busy=false;
  const loadMore=guard(async()=>{
   if(busy||remaining<=0||!list.isConnected)return;
   busy=true;more.disabled=true;
   try{
    const start=result.items.length;
    const added=await next(10);
    if(!list.isConnected)return;
    list.dataset.extra=Number(list.dataset.extra)+added.length;
    list.insertAdjacentHTML('beforeend',added.map((a,i)=>item(a,w,start+i)).join(''));
    for(const img of all('[data-pic]:not([src])',list))observer.observe(img);
    updateMore();layout();
   }catch(error){more.hidden=false;throw error}
   finally{busy=false;more.disabled=false}
  });
  more.onclick=loadMore;
  let lastTop=list.scrollTop;
  list.onscroll=()=>{
   const down=list.scrollTop>lastTop;
   lastTop=list.scrollTop;
   if(down&&lastTop+list.clientHeight>=list.scrollHeight-2)loadMore();
  };
  updateMore();
 }
 panel.onclick=guard(async e=>{
  const action=e.target.closest('[data-do]')?.dataset.do;
  if(!action)return;
  const a=result.items.find(a=>a.id===Number(e.target.closest('[data-key]')?.dataset.key));
  if(action==='pause'){list.classList.toggle('paused');e.target.textContent=list.classList.contains('paused')?'▶':'Ⅱ'}
  if(action==='open'){
   if(w.external&&a.url){window.open(a.url,'_blank','noopener,noreferrer');await changeState([a.id],{seen:1,visited:Math.floor(Date.now()/1000)})}
   else openReader(q,a.id);
  }
  if(['star','later','seen'].includes(action))await changeState([a.id],{[action]:+!a[action]});
  if(action==='sync')await reloadFeeds(feeds.map(f=>f.id));
  if(action==='all'||action==='block-read'){
   const entire=action==='block-read';
   const target=entire?{filter:{...q,unread:true}}:{ids:result.items.filter(a=>!a.seen).map(a=>a.id)};
   if(entire){
    delete target.filter.limit;
    delete target.filter.offset;
   }else if(!target.ids.length)return toast('Aucun article non lu dans la liste chargée.');
   list.dataset.extra=0;list.scrollTop=0;
   await group(target,{seen:1});
  }
  if(action==='expand'||action==='search')openReader(q,null,action==='search');
  if(action==='manage')manage();
  if(action==='more'){
   const menu=dialog('Actions du bloc',btn('manage','Abonnements')+(editor?btn('duplicate','Dupliquer le bloc'):'')+btn('prefs','Préférences RSS'));
   on(menu,'manage',()=>manage());on(menu,'prefs',preferences);
   if(editor)on(menu,'duplicate',()=>{
    const c=state.categories.find(c=>c.id===panel.dataset.id);
    state.categories.push({...JSON.parse(JSON.stringify(c)),name:c.name+' · copie',id:uid(),...free(c.w,2)});
    menu.close();change();
   });
  }
 });
 list.ondragstart=e=>{
  const a=result.items.find(a=>a.id===Number(e.target.closest('[data-key]')?.dataset.key));
  if(!a?.url)return;
  e.stopPropagation();e.dataTransfer.setData('application/x-kidashly-rss',JSON.stringify({name:a.title,url:a.url}));
 };
 layout();
}
async function mount(){
 const seq=++revision,panels=all('[data-rss]',root);
 if(!panels.length&&!reader&&!one('.r-manager')&&!info)return;
 info=await call('info');
 if(seq!==revision)return;
 await Promise.all(panels.map(p=>paint(p,JSON.parse(p.dataset.rss))));
 if(info.busy.length){clearTimeout(refreshTimer);refreshTimer=setTimeout(guard(refreshAll),1800)}
 lastSync=Date.now();
}
async function refreshAll(){
 await mount();
 if(reader)await reader.refresh();
 if(one('.r-manager'))one('.r-manager').refresh();
}
async function reloadFeeds(ids){
 if(ids&&!ids.length)return toast('Aucune source sélectionnée');
 await call('refresh',{ids});await refreshAll();
}
async function changeState(ids,values){
 await call('state',{ids,values});await refreshAll();
}
async function group(target,values){
 const r=await call('state',{...target,values,undo:true});
 await refreshAll();
 const el=dialog(r.count+' article(s) modifié(s)',btn('undo','Annuler cette action')+btn('ok','Terminer'));
 on(el,'undo',async()=>{await call('undo',{undo:r.undo});el.close();await refreshAll()});
 on(el,'ok',()=>el.close());
}
async function configure(c){
 info=await call('info');
 const w={...defaults,...c?.rss};
 const el=dialog(c?'Modifier le bloc RSS':'Nouveau bloc RSS',
 '<div class="r-form">'+field('name','Titre',c?.name||'Actualités')+field('icon','Icône ou emoji',w.icon)+
 field('color','Fond',c?.color||'#21304a','color')+field('accent','Accent',w.accent,'color')+
 field('w','Largeur en colonnes',c?.w||Math.ceil(state.columns/3),'number','min="1" max="'+state.columns+'"')+
 select('mode','Présentation',modes,w.mode)+field('limit','Articles au premier affichage',w.limit,'number','min="1" max="200"')+
 field('height','Hauteur max. de la liste (px)',w.height||400,'number','min="50"')+
 field('font','Titres (px)',w.font,'number','min="10" max="36"')+field('thumb','Miniatures (px)',w.thumb,'number','min="24" max="400"')+
 field('lines','Lignes de résumé',w.lines,'number','min="0" max="12"')+select('interval','Actualisation',frequencies,w.interval)+
 select('smart','Recherche intelligente',{'':'Aucune',...Object.fromEntries(info.config.searches.map(s=>[s.id,s.name]))},w.smart)+'</div>'+
 '<details><summary>Options d’affichage</summary><div class="r-form">'+Object.entries({scroll:'Défilement interne',images:'Images',favicon:'Favicons',source:'Source',date:'Date',counter:'Compteur',unread:'Non lus seulement',hideRead:'Masquer après lecture',asc:'Plus anciens en premier',external:'Ouvrir dans le navigateur',notify:'Notifications (voir préférences)'}).map(([k,v])=>check(k,v,w[k])).join('')+'</div></details>'+
 '<p class="hint">Défilement interne : 10 non lus supplémentaires en bas de liste (hors bandeau). Sans défilement, la hauteur est automatique.</p>'+
 '<h3>Abonnements</h3>'+btn('manage','Gérer les sources')+' '+btn('prefs','Confidentialité et images')+'<p class="hint">Aucune sélection = toutes les sources. Pour les photos, autorise les images distantes dans « Confidentialité et images ».</p><div class="r-sources"></div>'+
 '<h3>Aperçu</h3><div class="rss-widget"></div><div class="actions">'+(c?btn('delete','Supprimer'):'')+btn('save','Valider')+'</div>');
 function picks(type){return all('[data-pick='+type+']:checked',el).map(i=>type==='feed'?Number(i.value):i.value)}
 function choices(feeds,dirs){
  const row=(type,id,name,checked)=>'<label class="r-check"><input type="checkbox" data-pick="'+type+'" value="'+esc(id)+'" '+(checked?'checked':'')+'> '+esc(name)+'</label>';
  one('.r-sources',el).innerHTML=folders().map(k=>row('folder',k,'📁 '+k,dirs.includes(k))).join('')+info.feeds.map(f=>row('feed',f.id,f.name,feeds.includes(f.id))).join('');
 }
 choices(w.feeds||[],w.folders||[]);
 function get(){
  const {name,color,w,...rss}=values(el);
  return {name,color,w,rss:{...rss,feeds:picks('feed'),folders:picks('folder'),interval:Number(rss.interval)}};
 }
 function preview(){
  const data=get(),box=one('.rss-widget',el);
  box.style.background=data.color;box.style.width=Math.max(100,root.clientWidth*data.w/state.columns)+'px';
  box.style.maxWidth='100%';
  clearTimeout(previewTimer);previewTimer=setTimeout(guard(()=>paint(el,data.rss,true)),200);
 }
 el.oninput=preview;preview();
 on(el,'manage',()=>manage(null,()=>{choices(picks('feed'),picks('folder'));preview()}));
 on(el,'prefs',preferences);
 if(c)on(el,'delete',()=>{if(confirm('Supprimer ce bloc sans supprimer les abonnements ?')){
  state.categories=state.categories.filter(x=>x!==c);el.close();change();
 }});
 on(el,'save',()=>{
  const data=get();
  if(!data.name||!data.w||!data.rss.limit||all('input',el).some(i=>!i.reportValidity()))return toast('Vérifie le titre et les dimensions.');
  if(c)Object.assign(c,data,{x:Math.min(c.x,state.columns-data.w)});
  else state.categories.push({id:uid(),links:[],h:2,...free(data.w,2),...data});
  el.close();change();
 });
}
async function manage(initial,done){
 info=await call('info');
 const el=dialog('Abonnements RSS','<div class="r-bar">'+btn('add','＋ Source')+btn('folder','＋ Dossier')+btn('import','Importer OPML')+btn('export','Exporter OPML')+btn('refresh','↻ Tout')+'</div><input hidden type="file" accept=".opml,.xml"><div class="r-feeds"></div>');
 el.classList.add('r-manager');
 el.onclose=()=>{done?.()};
 const list=one('.r-feeds',el);
 let drag;
 el.refresh=()=>{
  list.replaceChildren();
  if(!info.feeds.length)list.textContent='Ajoute un flux RSS, Atom, JSON Feed ou l’adresse d’un site.';
  for(const f of info.feeds){
   const row=doc.createElement('div');row.draggable=true;row.className='r-feed';
   row.innerHTML='<div>⠿ '+pic(f.icon,'r-icon')+'<b>'+esc(f.name)+'</b><small>'+esc(f.folder||'Sans dossier')+' · '+(f.enabled?info.busy.includes(f.id)?'Actualisation…':date(f.updated):'Désactivé')+' · '+f.total+' articles</small><small class="danger">'+esc(f.error||((f.latest&&Date.now()/1000-f.latest>2592000)?'Inactif depuis plus de 30 jours':''))+'</small></div>'+btn('edit','Modifier')+btn('sync','↻','Actualiser')+btn('remove','×','Supprimer');
   row.ondragstart=event=>{drag=f.id;event.dataTransfer.setData('text/plain',f.name)};
   row.ondragover=e=>e.preventDefault();
   row.ondrop=guard(async e=>{
    e.preventDefault();if(!drag||drag===f.id)return;
    const ids=info.feeds.map(x=>x.id).filter(id=>id!==drag);
    ids.splice(ids.indexOf(f.id)+(e.clientY>row.getBoundingClientRect().top+row.offsetHeight/2?1:0),0,drag);
    drag=null;await call('order',{ids});await refreshAll();
   });
   on(row,'sync',()=>reloadFeeds([f.id]));on(row,'edit',()=>source(f));
   on(row,'remove',async()=>{if(confirm('Supprimer cet abonnement et ses articles non protégés ?')){await call('remove',{id:f.id});await refreshAll()}});
   list.append(row);
  }
  hydrate(list);
 };
 el.refresh();
 function source(f={}){
  const form=dialog(f.id?'Modifier une source':'Nouvelle source',
   field('url','Adresse du site ou du flux',f.url||'','url')+btn('inspect','Détecter et vérifier')+
   '<div class="r-sample"></div>'+field('name','Nom',f.name||'')+field('folder','Dossier (ex. Tech / Apple)',f.folder||'','text','list="rssFolders"')+
   '<datalist id="rssFolders">'+folders().map(k=>'<option value="'+esc(k)+'">').join('')+'</datalist>'+
   select('interval','Fréquence sans widget',frequencies,f.interval??30)+check('enabled','Abonnement actif',f.enabled??true)+btn('save','Enregistrer la source'));
  const sample=one('.r-sample',form),input=one('[name=url]',form);
  let checked=f.id?f.url:null;
  async function inspect(){
   const value=input.value.trim();sample.textContent='Vérification…';
   try{
    const r=await call('inspect',{url:value});
    if(input.value.trim()!==value)return false;
    if(r.choices){
     sample.textContent='Choisis le flux à utiliser :';
     for(const uri of r.choices){const b=doc.createElement('button');b.textContent=uri;b.onclick=guard(()=>{input.value=uri;return inspect()});sample.append(b)}
     return false;
    }
    input.value=checked=r.url;
    if(!one('[name=name]',form).value)one('[name=name]',form).value=r.name;
    sample.innerHTML=pic(r.icon,'r-icon')+'<b>'+esc(r.name)+'</b><p>'+esc(r.description)+'</p>'+r.titles.map(t=>'<small>• '+esc(t)+'</small>').join('');
    hydrate(sample);return true;
   }catch(error){sample.textContent=error.message;return false}
  }
  on(form,'inspect',inspect);
  on(form,'save',async()=>{
   if(checked!==input.value.trim()&&!await inspect())return;
   await call('subscribe',{...values(form),id:f.id});form.close();await refreshAll();
  });
 }
 on(el,'add',()=>source());
 if(initial)source({url:initial});
 on(el,'folder',()=>editText('Nom du dossier ou chemin (ex. Tech/Apple)','',async value=>{
  const name=value.trim();
  if(name){await setting('folders',[...new Set([...info.config.folders,name])]);el.refresh()}
 }));
 on(el,'refresh',()=>reloadFeeds());
 on(el,'export',async()=>download('KiDashly.opml',(await call('opml')).text,'application/xml'));
 const file=one('[type=file]',el);
 on(el,'import',()=>file.click());
 file.onchange=guard(async()=>{
  if(!file.files[0]||!confirm('Importer ces abonnements et contacter les sites listés ?'))return;
  const r=await call('import',{text:await file.files[0].text()});
  toast(r.count+' ajout(s), '+r.duplicates+' doublon(s)');await refreshAll();
 });
}
async function setting(key,value){
 await call('setting',{key,value});info.config[key]=value;
}
if(editor){
 one('#addRSS').onclick=guard(()=>configure());
 one('#rssLibrary').onclick=guard(()=>openReader());
 root.addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('application/x-kidashly-rss'))e.preventDefault()},true);
 root.addEventListener('drop',e=>{
  const raw=e.dataTransfer.getData('application/x-kidashly-rss');
  if(!raw||previewMode)return;
  e.preventDefault();e.stopPropagation();
  const c=state.categories.find(c=>c.id===e.target.closest('.panel')?.dataset.id);
  if(!c||c.rss||c.images||c.html||c.agenda)return;
  const a=JSON.parse(raw);
  if(valid(a.url)){c.links.push({id:uid(),name:String(a.name),url:a.url,icon:'',comment:''});change()}
 },true);
}
function init(){
 // Les anciennes pages live embarquent le HTML et les styles de leur publication.
 if(!editor){
  for(const bar of all('[data-rss] .r-tools',root)){
   bar.innerHTML=toolbar();
   bar.style.flexWrap='wrap';
   for(const action of ['all','block-read'])one('[data-do="'+action+'"]',bar).style.opacity='1';
  }
 }
 const resize=new ResizeObserver(()=>layout());
 for(const node of all('.rss-widget',root))resize.observe(node);
 new MutationObserver(()=>{resize.disconnect();for(const node of all('.rss-widget',root))resize.observe(node)}).observe(root,{childList:true});
 setInterval(guard(async()=>{
  if(Date.now()-lastSync>30000)await refreshAll();
  await notify();
 }),15000);
 if(!editor)guard(mount)();
 if(/^#rss-\d+$/.test(location.hash))guard(()=>openReader({},Number(location.hash.slice(5))))();
}
doc.addEventListener('DOMContentLoaded',init);
async function openReader(initial={},firstId=null,focusSearch=false){
 if(reader)reader.el.close();
 info=await call('info');
 const el=dialog('KiDashly · Lecture',
 '<div class="r-bar">'+btn('nav','☰','Navigation')+'<input type="search" aria-label="Recherche RSS" placeholder="Rechercher…  /">'+btn('filters','Filtres')+btn('smart','Enregistrer la recherche')+btn('refresh','↻','Actualiser')+btn('manage','Sources')+btn('rules','Règles')+btn('prefs','⚙','Préférences RSS')+btn('help','?','Raccourcis')+'</div>'+
 '<div class="r-columns"><aside></aside><div class="r-split"></div><section class="r-center"><div class="r-bar"><small></small>'+btn('batch','Sélection et actions')+'</div><div class="r-scroll"><div></div></div></section><div class="r-split"></div><section class="r-right"><div class="r-controls"></div><div class="r-page" tabindex="0">Choisis un article pour commencer la lecture.</div></section></div>',true);
 const aside=one('aside',el),scroll=one('.r-scroll',el),canvas=scroll.firstChild,page=one('.r-page',el),tools=one('.r-controls',el),search=one('[type=search]',el),count=one('.r-center small',el);
 const filters={...initial};delete filters.limit;
 let q=filters,total=0,current=null,idx=-1,epoch=0,searchTimer,positionTimer;
 const selected=new Set(),pages=new Map(),height=142;
 const label={all:'Tous les articles',unread:'Non lus',today:'Aujourd’hui',star:'Favoris',later:'À lire plus tard',note:'Annotés',history:'Historique',archived:'Archives',hidden:'Masqués'};
 const apiReader=reader={el,refresh:async()=>{navigation();await reset(false)}};
 el.addEventListener('close',()=>{if(reader===apiReader)reader=null;clearTimeout(searchTimer);clearTimeout(positionTimer);epoch++});
 function navigation(){
  aside.replaceChildren();
  function add(name,filter,n){
   const b=doc.createElement('button');b.textContent=name+(n!=null?' · '+n:'');
   if(JSON.stringify(filter)===JSON.stringify(q))b.className='r-active';
   b.onclick=guard(async()=>{q={...filter};search.value=q.query||'';selected.clear();navigation();await reset()});aside.append(b);
  }
  function heading(name){const h=doc.createElement('h4');h.textContent=name;aside.append(h)}
  for(const [key,name] of Object.entries(label))add(name,{mode:key},key==='unread'?info.stats.unread||0:null);
  heading('Dossiers');
  for(const k of folders())add(k,{folder:k},folderFeeds(k).reduce((sum,f)=>sum+f.unread,0));
  heading('Abonnements');
  for(const f of info.feeds)add(f.name,{feed:f.id},f.unread);
  heading('Étiquettes et collections');
  for(const t of info.tags)add(t,{tag:t});
  heading('Recherches intelligentes');
  for(const s of info.config.searches)add(s.name,s.query);
  const button=doc.createElement('button');button.textContent='＋ Abonnement';button.onclick=guard(()=>manage());aside.append(button);
 }
 async function getPage(offset){
  if(!pages.has(offset))pages.set(offset,call('query',{...q,offset,limit:60}));
  return pages.get(offset);
 }
 async function get(i){return (await getPage(Math.floor(i/60)*60)).items[i%60]}
 async function draw(){
  const rev=epoch,start=Math.max(0,Math.floor(scroll.scrollTop/height)-3),end=Math.min(total,start+Math.ceil(scroll.clientHeight/height)+7);
  const rows=await Promise.all(Array.from({length:Math.max(0,end-start)},(_,k)=>get(start+k)));
  if(epoch!==rev||!el.open)return;
  if(!total){canvas.innerHTML='<p>Aucun article. Modifie les filtres ou ajoute une source.</p>'+btn('manage','Gérer les abonnements');on(canvas,'manage',()=>manage());return}
  canvas.innerHTML=rows.map((a,k)=>a?'<article class="r-result '+(current?.id===a.id?'r-active ':'')+(a.seen?'r-read':'')+'" style="top:'+(start+k)*height+'px;height:'+height+'px" data-row="'+(start+k)+'"><input aria-label="Sélectionner" type="checkbox" '+(selected.has(a.id)?'checked':'')+'>'+pic(a.image)+
    '<button><b>'+(!a.seen?'● ':'')+(a.star?'★ ':'')+esc(a.title)+'</b><small>'+esc(a.source)+' · '+esc(a.author)+' · '+date(a.published)+' · '+minutes(a)+'</small><span>'+esc(a.summary)+'</span><small>'+esc(a.tags)+'</small></button>'+sourceLink(a)+'</article>':'').join('');
  hydrate(canvas);
  for(const row of all('[data-row]',canvas)){
   const i=Number(row.dataset.row),a=rows[i-start];
   one('button',row).onclick=guard(()=>choose(i));
   one('input',row).onchange=e=>{if(e.target.checked)selected.add(a.id);else selected.delete(a.id);summary()};
  }
 }
 function summary(){count.textContent=total+' article(s)'+(selected.size?' · '+selected.size+' sélectionné(s)':'')}
 async function reset(top=true){
  const rev=++epoch;pages.clear();if(top){scroll.scrollTop=0;idx=-1;selected.clear()}
  try{
   const r=await getPage(0);
   if(rev!==epoch)return;
   total=r.total;summary();canvas.style.height=total?total*height+'px':'auto';await draw();
  }catch(error){count.textContent=error.message;canvas.replaceChildren()}
 }
 scroll.onscroll=guard(draw);
 const resize=new ResizeObserver(guard(draw));resize.observe(scroll);
 el.addEventListener('close',()=>resize.disconnect(),{once:true});
 async function choose(i,id){
  if(!id&&(i<0||i>=total))return;
  const a=await call('article',{id:id||(await get(i)).id});
  idx=i;current=a;
  if(i>=0&&(i*height<scroll.scrollTop||(i+1)*height>scroll.scrollTop+scroll.clientHeight))scroll.scrollTop=i*height;
  await call('state',{ids:[a.id],values:{seen:1,visited:Math.floor(Date.now()/1000)}});
  a.seen=1;
  if(i>=0){const row=await get(i);if(row)row.seen=1}
  show(a);await draw();await mount();navigation();
 }
 function theme(){
  const p=info.config.prefs;
  page.dataset.theme=p.theme||'dark';
  Object.assign(page.style,{fontFamily:p.font||'system-ui',fontSize:(p.size||18)+'px',lineHeight:p.line||1.7});
  page.style.setProperty('--measure',(p.width||680)+'px');
 }
 async function update(data){
  if(!current)return;
  Object.assign(current,data);
  const position=page.scrollTop;
  await changeState([current.id],data);
  show(current,position);
 }
 let audioURL;
 function stopAudio(){
  one('audio',page)?.pause();
  if(audioURL)URL.revokeObjectURL(audioURL);
  audioURL=null;
 }
 el.addEventListener('close',stopAudio);
 function show(a,position=a.position){
  stopAudio();
  const podcast=a.media&&(/^audio\//i.test(a.kind)||/\.(mp3|m4a|ogg|wav)([?#]|$)/i.test(a.media));
  tools.innerHTML=btn('prev','←','Précédent')+btn('next','→','Suivant')+btn('seen',a.seen?'Non lu':'Lu')+btn('star',a.star?'★':'☆','Favori')+btn('later',a.later?'✓':'◷','À lire plus tard')+btn('tag','Étiquettes')+btn('note','Note')+btn('actions','⋯','Actions')+btn('focus','⛶','Lecture sans distraction')+btn('type','Aa','Typographie');
  page.onscroll=null;clearTimeout(positionTimer);
  const images=[...new Set([a.image,...JSON.parse(a.images)].filter(Boolean))];
  page.innerHTML='<article><small>'+esc(a.source)+' · '+date(a.published)+' · '+minutes(a)+'</small><h1>'+esc(a.title)+'</h1><p>'+esc(a.author)+' '+esc(a.tags)+'</p>'+
    (a.url?'<a target="_blank" rel="noopener noreferrer" href="'+url(a.url)+'">Lire l’original ↗</a> '+btn('extract','Charger le texte public'):'')+
    (podcast?btn('audio','Charger l’audio (50 Mo max.)'):'')+
    (a.media?'<p><a target="_blank" rel="noopener noreferrer" href="'+url(a.media)+'">Ouvrir le média ↗</a></p>':'')+
    (a.note?'<blockquote>'+esc(a.note)+'</blockquote>':'')+pic(images[0],'r-cover')+
    '<div class="r-body">'+esc(a.body||a.summary||'Le flux ne fournit pas de texte.')+'</div>'+
    images.slice(1).map(src=>pic(src,'r-cover')).join('')+
    JSON.parse(a.links).map(h=>'<p><a href="'+url(h)+'" target="_blank" rel="noopener noreferrer">'+esc(h)+'</a></p>').join('')+'</article>';
  if(podcast)on(page,'audio',async()=>{
   const button=one('[data-do=audio]',page);
   button.disabled=true;
   try{
    const response=await fetch(prefix+'/api/rss/audio',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:a.id})});
    if(!response.ok)throw Error((await response.json()).error);
    const blob=await response.blob();
    if(!el.open||!button.isConnected)return;
    const player=doc.createElement('audio');
    player.controls=true;player.src=audioURL=URL.createObjectURL(blob);
    button.replaceWith(player);
   }finally{button.disabled=false}
  });
  theme();hydrate(page);page.scrollTop=position||0;
  page.onscroll=()=>{clearTimeout(positionTimer);positionTimer=setTimeout(guard(()=>call('state',{ids:[a.id],values:{position:Math.round(page.scrollTop)}})),350)};
  on(tools,'prev',()=>choose(idx-1));on(tools,'next',()=>choose(idx+1));
  for(const key of ['seen','star','later'])on(tools,key,()=>update({[key]:+!a[key]}));
  on(tools,'focus',()=>el.classList.toggle('r-focus'));
  on(tools,'type',()=>typography(theme));
  on(tools,'tag',()=>editText('Étiquettes séparées par une virgule',a.tags,v=>update({tags:v.split(',').map(t=>t.trim()).filter(Boolean).join(',')})));
  on(tools,'note',()=>editText('Annotation personnelle',a.note,v=>update({note:v})));
  on(tools,'actions',()=>actions(a,update));
  if(a.url)on(page,'extract',async()=>{
   if(!confirm('Contacter le site original pour lire le texte public accessible sans compte ?'))return;
   const r=await call('extract',{id:a.id});if(current===a)one('.r-body',page).textContent=r.text;
  });
 }
 search.value=q.query||'';
 search.oninput=()=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>{q.query=search.value;reset()},260)};
 on(el,'nav',()=>el.classList.toggle('r-fold'));
 on(el,'filters',()=>filterForm(q,async result=>{q=result;navigation();await reset()}));
 on(el,'smart',()=>editText('Nom de la recherche intelligente','',async name=>{
   if(!name)return;
  await setting('searches',[...info.config.searches,{id:crypto.randomUUID(),name,query:{...q,query:search.value}}]);navigation();
 }));
 on(el,'refresh',()=>reloadFeeds());on(el,'manage',()=>manage());
 on(el,'prefs',preferences);on(el,'rules',rulesDialog);
 on(el,'batch',()=>batch(q,selected,idx,current));
 function help(){dialog('Raccourcis','<p>J / K · suivant / précédent<br>N · prochain non lu<br>M · lu ou non lu<br>S · favori<br>L · plus tard<br>T · étiquettes<br>O · original<br>R · actualiser<br>F · lecture seule<br>/ · recherche<br>Échap · retour ou fermeture<br>? · aide</p>')}
 on(el,'help',help);
 el.onkeydown=guard(async e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||e.target.matches('input,textarea,select,[contenteditable]')||e.isComposing)return;
  const k=e.key.toLowerCase(),map={m:'seen',s:'star',l:'later',t:'tag',f:'focus'};
  if(!['j','k','n','r','o','/','?','escape',...Object.keys(map)].includes(k))return;
  e.preventDefault();
  if(k==='escape'){if(el.classList.contains('r-focus'))el.classList.remove('r-focus');else el.close()}
  if(k==='?')help();
  if(k==='/')search.focus();
  if(k==='r')await reloadFeeds();
  if(k==='o'&&current?.url)window.open(current.url,'_blank','noopener,noreferrer');
  if(map[k]&&current)one('[data-do='+map[k]+']',tools).click();
  if(k==='j'||k==='k')await choose(idx+(k==='j'?1:-1));
  if(k==='n')for(let i=idx+1;i<total;i++)if(!(await get(i)).seen){await choose(i);break}
 });
 all('.r-split',el).forEach((split,i)=>{
  split.onpointerdown=e=>{
   split.setPointerCapture(e.pointerId);
   const from=e.clientX,width=split.previousElementSibling.offsetWidth;
   split.onpointermove=ev=>el.style.setProperty(i?'--middle':'--left',Math.min(innerWidth*.45,Math.max(150,width+ev.clientX-from))+'px');
   split.onlostpointercapture=()=>split.onpointermove=null;
  };
 });
 navigation();await reset();
 if(firstId){
  let found=-1;
  for(let i=0;i<Math.min(200,total);i++)if((await get(i)).id===firstId){found=i;break}
  await choose(found,firstId);
 }
 if(focusSearch)search.focus();
}
function editText(title,initial,save){
 const el=dialog(title,'<textarea rows="4" aria-label="'+esc(title)+'">'+esc(initial)+'</textarea>'+btn('save','Valider'));
 one('textarea',el).focus();on(el,'save',async()=>{await save(one('textarea',el).value.trim());el.close()});
}
function typography(done){
 const p=info.config.prefs;
 const el=dialog('Lecture',select('theme','Thème',{dark:'Sombre',light:'Clair',sepia:'Sépia'},p.theme)+select('font','Police',{'system-ui':'Système',Georgia:'Georgia',Arial:'Arial',monospace:'Monospace'},p.font)+field('size','Taille (px)',p.size||18,'number','min="11" max="42"')+field('width','Largeur (px)',p.width||680,'number','min="240" max="1300"')+field('line','Interligne',p.line||1.7,'number','min="1" max="3" step="0.1"')+btn('save','Appliquer'));
 on(el,'save',async()=>{await setting('prefs',values(el));el.close();done()});
}
function actions(a,update){
 const el=dialog('Actions',btn('archive',a.archived?'Désarchiver':'Archiver')+btn('hide',a.hidden?'Réafficher':'Masquer')+btn('markdown','Exporter en Markdown')+
  (a.url?btn('copy','Copier le lien')+btn('share','Partager')+(editor?btn('bookmark','Ajouter aux favoris KiDashly'):''):''));
 on(el,'archive',()=>{el.close();return update({archived:+!a.archived})});
 on(el,'hide',()=>{el.close();return update({hidden:+!a.hidden})});
 on(el,'markdown',()=>download('article.md','# '+a.title+'\n\n'+a.url+'\n\n'+a.body+'\n\n'+a.note));
 if(!a.url)return;
 on(el,'copy',async()=>{await navigator.clipboard.writeText(a.url);toast('Lien copié')});
 on(el,'share',()=>navigator.share?navigator.share({title:a.title,url:a.url}):window.open('mailto:?subject='+encodeURIComponent(a.title)+'&body='+encodeURIComponent(a.url),'_blank'));
 if(editor)on(el,'bookmark',()=>{
  const cats=state.categories.filter(c=>!c.images&&!c.html&&!c.agenda&&!c.rss);
  const target=dialog('Enregistrer le favori',select('id','Catégorie',{'':'Nouvelle catégorie « Lectures »',...Object.fromEntries(cats.map(c=>[c.id,c.name]))},cats[0]?.id)+btn('ok','Ajouter'));
  on(target,'ok',()=>{
   let c=cats.find(x=>x.id===values(target).id);
   if(!c){c={id:uid(),name:'Lectures',color:'#22344b',mode:'list',links:[],w:3,h:2,...free(3,2)};state.categories.push(c)}
   if(!c.links.some(l=>l.url===a.url))c.links.push({id:uid(),name:a.title,url:a.url,icon:'',comment:''});
   change();target.close();el.close();toast('Favori ajouté · Enregistre ton tableau');
  });
 });
}
function filterForm(q,done){
 const el=dialog('Filtres',select('feed','Source',{'':'Toutes',...Object.fromEntries(info.feeds.map(f=>[f.id,f.name]))},q.feed)+
 select('folder','Dossier',{'':'Tous',...Object.fromEntries(folders().map(k=>[k,k]))},q.folder)+
 field('from','Du',q.from,'date')+field('to','Au',q.to,'date')+field('language','Langue (fr, en…)',q.language)+
 Object.entries({unread:'Non lus',read:'Lus',star:'Favoris',image:'Avec image',media:'Avec média',asc:'Anciens en premier'}).map(([k,v])=>check(k,v,q[k])).join('')+
 '<p class="hint">Exemple : ("ChatGPT" OR "Claude") AND "Apple" NOT "publicité"</p>'+btn('apply','Appliquer'));
 on(el,'apply',()=>{const v=values(el);if(v.read&&v.unread)return toast('Choisis lus ou non lus.');el.close();return done({...q,...v})});
}
function batch(q,selected,idx,current){
 const el=dialog('Actions groupées',select('range','Articles',{selection:'Sélection',all:'Tous les résultats',day:'Plus de 24 heures',week:'Plus de 7 jours',date:'Avant la date',above:'Au-dessus de l’article ouvert',below:'En dessous de l’article ouvert'},selected.size?'selection':'all')+
 field('before','Date exclue',daysAgo(1),'date')+select('action','Action',{seen:'Marquer comme lus',unread:'Marquer non lus',star:'Favoris',later:'À lire plus tard',archived:'Archiver',hidden:'Masquer'},'seen')+btn('go','Appliquer'));
 on(el,'go',async()=>{
  const {range,before,action}=values(el);
  const filter={...q};let target={filter};
  if(range==='selection'){if(!selected.size)return toast('Sélectionne des articles.');target={ids:[...selected]}}
  if(range==='day'||range==='week'||range==='date'){
   filter.before=range==='date'?new Date(before+'T00:00:00').getTime()/1000:Date.now()/1000-(range==='day'?1:7)*86400;
   if(!filter.before)return toast('Choisis une date.');
  }
  if(range==='above'||range==='below'){
   if(!current||idx<0)return toast('Ouvre un article de la liste.');
   target.range=range;target.anchor=current.id;
  }
  el.close();await group(target,action==='unread'?{seen:0}:{[action]:1});
 });
}
function rulesDialog(){
 const rules=info.config.rules.slice();
 const el=dialog('Règles automatiques','<p>Les règles actives s’appliquent aux nouveaux articles.</p><div class="r-rules"></div>'+btn('new','＋ Règle'));
 function list(){
  const box=one('.r-rules',el);box.replaceChildren();
  rules.forEach((rule,i)=>{
   const row=doc.createElement('div');row.className='r-feed';
   row.innerHTML='<b>'+esc(rule.name)+(rule.enabled?'':' · inactive')+'</b>'+btn('edit','Modifier')+btn('delete','Supprimer');
   on(row,'edit',()=>edit(rule,i));
   on(row,'delete',async()=>{if(confirm('Supprimer cette règle ?')){rules.splice(i,1);await setting('rules',rules);list()}});
   box.append(row);
  });
 }
 function edit(rule={},i=rules.length){
  const form=dialog('Si… alors…',field('name','Nom',rule.name)+select('join','Conditions',{all:'Toutes (ET)',any:'Au moins une (OU)'},rule.any?'any':'all')+
   '<div class="r-conditions"></div>'+btn('condition','＋ Condition')+'<p class="hint">Expression limitée au titre avec . | ^ $ sans quantificateurs.</p><h3>Alors</h3><div class="r-effects"></div>'+btn('effect','＋ Action')+
   check('enabled','Activer',rule.enabled??true)+btn('test','Tester')+btn('save','Enregistrer')+'<div class="r-test"></div>');
  function line(condition,item={}){
   const el=doc.createElement('div');el.className='r-line';
   el.innerHTML=select(condition?'field':'key','',condition?{title:'Titre contient',exclude:'Titre exclut',body:'Contenu',author:'Auteur',source:'Source',folder:'Dossier',image:'Avec image',video:'Avec vidéo',url:'URL',regex:'Expression limitée'}:{star:'Favori',seen:'Lu',later:'Plus tard',hidden:'Masquer',tags:'Étiquette',collection:'Collection',color:'Couleur',notify:'Notifier'},item.field||item.key)+field('value','',item.value||'')+btn('remove','×','Retirer');
   const sel=one('select',el),input=one('input',el);
   sel.onchange=()=>{input.hidden=['image','video','star','seen','later','hidden','notify'].includes(sel.value);input.type=sel.value==='color'?'color':'text'};
   sel.onchange();on(el,'remove',()=>el.remove());one(condition?'.r-conditions':'.r-effects',form).append(el);
  }
  (rule.conditions||[{}]).forEach(x=>line(true,x));(rule.actions||[{}]).forEach(x=>line(false,x));
  on(form,'condition',()=>line(true));on(form,'effect',()=>line(false));
  function read(){
   const f=values(form);
   const r={name:f.name,enabled:f.enabled,any:f.join==='any',conditions:all('.r-conditions .r-line',form).map(values),actions:all('.r-effects .r-line',form).map(values)};
   if(!r.conditions.length||!r.actions.length||all('.r-line input:not([hidden])',form).some(x=>!x.value.trim()))throw Error('Complète les conditions et les actions.');
   return r;
  }
  on(form,'test',async()=>{const r=await call('test',read());one('.r-test',form).innerHTML='<p>'+r.count+' résultat(s)</p>'+r.samples.map(t=>'<small>'+esc(t)+'</small>').join('')});
  on(form,'save',async()=>{const r=read();if(!r.name)return toast('Nomme la règle.');await call('test',r);rules[i]=r;await setting('rules',rules);list();form.close()});
 }
 list();on(el,'new',()=>edit());
}
const native=window.webkit?.messageHandlers?.rss;
async function notify(){
 if(!editor||!info?.config.notify.enabled)return;
 if(!native&&(!window.Notification||Notification.permission!=='granted'))return;
 const {items}=await call('notices');
 if(!items.length)return;
 const title=items.length+' nouvelle(s) publication(s)',text=items[0].title;
 if(native)native.postMessage({title,text,id:items[0].id});
 else{const n=new Notification(title,{body:text});n.onclick=()=>openReader({},items[0].id)}
}
async function preferences(){
 info=await call('info');
 const f=info.feeds,s=info.stats,p=info.config,n=p.notify;
 const el=dialog('Préférences RSS','<p>'+f.length+' abonnements · '+s.total+' articles · '+(s.unread||0)+' non lus · '+(s.visited||0)+' consultés · '+(s.stars||0)+' favoris</p><p>Base : '+size(info.size)+' · Cache : '+size(info.cache)+'<br>Dernière actualisation : '+date(Math.max(0,...f.map(x=>x.updated)))+' · '+f.filter(x=>x.error).length+' erreur(s)</p>'+
 btn('backup','Sauvegarder la base')+(info.backup?btn('restore','Restaurer'):'')+btn('clear','Vider le cache')+
 select('days','Conservation',{0:'Illimitée',7:'7 jours',30:'30 jours',90:'90 jours',180:'180 jours',365:'1 an'},p.days)+
 check('images','Télécharger les images distantes et favicons (les sites verront ton adresse IP)',p.images)+
 '<h3>Notifications</h3><p class="hint">Choisis les sources et dossiers dans les blocs avec notifications activées, ou utilise une règle.</p>'+
 check('enabled','Autoriser les notifications',n.enabled)+field('keywords','Mots-clés séparés par des virgules',n.keywords)+
 check('daily','Résumé quotidien',n.daily)+'<div class="r-form">'+field('hour','Heure du résumé',n.hour??9,'number','min="0" max="23"')+
 field('start','Silence de',n.start??22,'number','min="0" max="23"')+field('end','à',n.end??8,'number','min="0" max="23"')+'</div>'+btn('save','Appliquer'));
 on(el,'backup',async()=>{if(!info.backup||confirm('Remplacer la sauvegarde RSS précédente ?')){await call('backup');el.close();await preferences()}});
 if(info.backup)on(el,'restore',async()=>{if(confirm('Remplacer les abonnements, règles et articles actuels par la sauvegarde ?')){await call('restore');el.close();reader?.el.close();pictures.clear();await mount()}});
 on(el,'clear',async()=>{await call('clear');pictures.clear();toast('Cache vidé')});
 on(el,'save',async()=>{
  if(all('input',el).some(i=>!i.reportValidity()))return;
  const {days,images,...notify}=values(el);
  if(Number(days)!==p.days&&Number(days)&&!confirm('Nettoyer les anciens articles non protégés selon cette durée ?'))return;
  if(notify.enabled){
   if(native)native.postMessage({authorize:true});
   else if(!window.Notification||await Notification.requestPermission()!=='granted')return toast('Notifications indisponibles ou refusées.');
  }
  await setting('notify',{...n,...notify});await setting('images',images);await setting('days',Number(days));
  pictures.clear();el.close();await refreshAll();
 });
}
return {markup,mount:guard(mount),configure:guard(configure),snapshot,notify:guard(notify),open:guard(id=>openReader({},id)),preferences:guard(preferences),subscribe:guard(url=>manage(url))};
})();
