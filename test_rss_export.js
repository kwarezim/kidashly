const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const block = {id:'rss',name:'Actualités',rss:{icon:'📰'},x:0,y:0,w:4};
const sandbox = {
  document:{querySelector:()=>null,addEventListener(){}},
  location:{pathname:'/'},window:{},IntersectionObserver:class {},
  state:{categories:[block]},
  fetch:async path=>({ok:true,json:async()=>path.endsWith('/info')
    ? {feeds:[{updated:1720000000}],config:{searches:[]}}
    : {items:[{title:'<script>danger</script>',url:'https://example.org/article'},
              {title:'Adresse interdite',url:'javascript:danger()'}]}})
};
const reader = vm.runInNewContext(fs.readFileSync(__dirname+'/reader.js','utf8')+'\nRSS',sandbox);
reader.snapshot().then(()=>{
  const html=reader.markup(block,false,false);
  assert.match(html,/Dernière actualisation/);
  assert.match(html,/https:\/\/example.org\/article/);
  assert.match(html,/&lt;script&gt;/);
  assert.doesNotMatch(html,/data-rss=|javascript:|<script>|\/api\/|Chargement/);
  assert.match(reader.markup(block,false,true),/data-rss=/);
  console.log('Export RSS autonome et rendu dynamique : OK');
}).catch(error=>{console.error(error);process.exitCode=1});
