// Headless logic test. Only the DOM operations used by this offline page are mocked.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/ZVE10-Guide.html','utf8');
class El{
 constructor(text='',value=''){this.children=[];this.value=value;this.textContent=text;this.hidden=false}
 replaceChildren(...v){this.options=v;this.value=v[0].value}
 append(e){this.children.push(e)}
 setAttribute(k,v){this[k]=v}
 click(){if(!this.disabled)this.onclick()}
}
const els={};
for(const m of html.matchAll(/ id="(\w+)"/g)) els[m[1]]=new El();
els.side.value=-1;
const document={getElementById:id=>els[id],createElement:()=>new El()};
const code=html.split('<script>')[1].split('</script>')[0];
vm.runInNewContext(code,{document,Option:El});
assert.equal(els.scene.children.length,9);
assert.equal(els.shownF.textContent,'F1.8');
const click=(id,i)=>els[id].children[i].click();
const set=(id,val)=>{els[id].value=val;els[id].oninput()};
click('lights',1);
set('f',2.8);set('dist',2);set('speed',250);
assert.match(els.exwarn.textContent,/同步/);
assert.match(els.result.textContent,/1\/8$/);
click('issues',2);assert.match(els.advice.textContent,/1\/16/);
set('iso',400);assert.match(els.result.textContent,/1\/32$/);
set('f',1.4);set('dist',.5);assert.match(els.warning.textContent,/最低/);
set('f',16);set('dist',5);assert.match(els.warning.textContent,/全功率/);
click('lights',2);set('tone',5600);set('side',1);assert.match(els.result.textContent,/5600/);
assert.match(els.how.textContent,/右/);set('dist',4);assert.match(els.warning.textContent,/移到/);
for(const scene of els.scene.children){
 scene.click();
 for(const light of els.lights.children){
  if(light.disabled)continue;
  light.click();
  for(const choice of els.issues.children){
   choice.click();
   for(const k of ['shownF','shownS','shownI','result','how','tip','advice','delta','lightG']){
    assert.doesNotMatch(String(k==='lightG'?els[k].transform:els[k].textContent),/^$|undefined|NaN|Infinity/);
   }
  }
 }
}
assert(els.lights.children[1].disabled && els.lights.children[2].disabled);
console.log('PASS: 9 scenes, exposure advice, sync warning, flash limits and LED placement');
