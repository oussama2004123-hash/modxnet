import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const before = readFileSync(new URL('../catalog-hook.html', import.meta.url),'utf8');
const release = readFileSync(new URL('catalog-hook-v3.html', import.meta.url),'utf8');
const code = readFileSync(new URL('entry.js', import.meta.url),'utf8');
const segment = code.split('\n').filter(x=>!x.trim().startsWith('//')).map(x=>x.trim()).join(' ').trim();

test('V3 preserves the complete V2 module and has one extra listing action',()=>{
  assert.equal(release, before.replace('mx-catalog-links-v2','mx-catalog-links-v3').replace('</script>', ' '+segment+'</script>'));
  assert.equal(release.trim().split('\n').length,1);
  assert.doesNotMatch(segment,/\b(innerHTML|fetch|sendBeacon|src|cookie|localStorage|XMLHttpRequest)\b/);
  new vm.Script(release.slice(release.indexOf('>')+1,release.lastIndexOf('</script>')));
});

function run(pathname, options={}){
  let entry;
  let load;
  let writes=0;
  const root = {
    parentElement:{}, closest:()=>options.unsafe?{}:null,
    querySelector(s){assert.equal(s,'.game-card .game-info .game-title');return options.empty ? null : {}},
    insertAdjacentElement(where,e){assert.equal(where,'afterend');entry=e;writes++}
  };
  const doc={
    getElementById:id=>id==='gamesList'?root:entry,
    querySelector:s=>options.duplicate?{}:null,
    createElement(tag){assert.equal(tag,'a');return {tag,style:{},setAttribute(name,value){assert.equal(name,'href');this.href=value}}},
    defaultView:{addEventListener(type,f,opts){assert.equal(type,'load');assert.equal(opts.once,true);load=f}},
    readyState:'interactive'
  };
  vm.runInNewContext(segment,{document:doc,location:{pathname}});
  if(load)load();
  return {writes,entry};
}

test('the one visible text link appears after each existing unfiltered catalog',()=>{
  for(const p of ['/','/index.html','/all-games','/all-games.html','/all-games/']){
    const {writes,entry}=run(p);
    assert.equal(writes,1);
    assert.equal(entry.tag,'a');
    assert.equal(entry.textContent,'Game Guides');
    assert.equal(entry.href,'/game-guides/');
    assert.doesNotMatch(entry.style.cssText,/display:none|visibility:hidden|opacity|position/);
  }
});

test('no entry on categories, game pages, empty or protected areas or where another entry exists',()=>{
  for(const p of ['/category/racing','/category/action','/BeamNG-drive-Mobile/','/game-guides/','/elsewhere'])assert.equal(run(p).writes,0);
  for(const opt of [{empty:true},{unsafe:true},{duplicate:true}])assert.equal(run('/',opt).writes,0);
});
