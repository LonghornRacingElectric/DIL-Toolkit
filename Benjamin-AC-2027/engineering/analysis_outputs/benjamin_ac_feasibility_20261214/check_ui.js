// Offline smoke and interaction tests using Node core modules only.
'use strict';
const fs=require('node:fs'), path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(path.join(__dirname,'Feasibility.html'),'utf8');
const source=html.split('<script>')[1].split('</script>')[0];
const elements={};
for(const m of html.matchAll(/ id="([^"]+)"/g)){
  const e={id:m[1],opt:[],events:{},getAttribute(n){return this[n]||''},setAttribute(n,v){this[n]=v},
           add(v){this.opt.push(v)},addEventListener(k,v){this.events[k]=v}};
  elements[m[1]]=e;
}
const $=id=>elements[id];
const document={getElementById:$};
vm.runInNewContext(source,{document,Option:function(label,value){this.label=label;this.value=value}});
const initial=$('reading').textContent;
assert.match(initial,/645 N braking.*1,016 N.*752 N driving/);
assert.equal($('load').opt.length,8);
let checks=0;
for(const f of $('load').opt)for(const a of $('angle').opt)for(const g of $('camber').opt){
  $('load').value=f.value;$('angle').value=a.value;$('camber').value=g.value;
  for(const q of [0,1,20,49,50]){
    $('k').value=q;$('k').events.input();
    for(const chart of ['long','lat']){
      const svg=$(chart).innerHTML;
      assert(!/NaN|undefined|Infinity/.test(svg));assert.equal((svg.match(/<polyline/g)||[]).length,2);
      assert.equal((svg.match(/<circle/g)||[]).length,2);
      for(const m of svg.matchAll(/<circle cx="([^"]+)" cy="([^"]+)"/g)){
        assert(+m[1]>=54.99&&+m[1]<=454.01&&+m[2]>=14.99&&+m[2]<=193.01);
      }
    }
    assert.equal($('slipout').textContent,q/2+'%');
    checks++;
  }
}
$('reset').events.click();
assert.equal($('reading').textContent,initial);
$('angle').value='-6';$('angle').events.input();
assert.match($('reading').textContent,/−623 N braking.*−523 N driving/);
console.log('OK',checks,'UI combinations plus reset and reversed turn');
