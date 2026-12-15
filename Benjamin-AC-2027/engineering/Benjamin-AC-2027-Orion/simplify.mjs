// Offline pipeline only. The game consumes baked KN5 geometry and no JS.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const {MeshoptSimplifier: m} = await import(pathToFileURL(process.argv[2]));
await m.ready;
const readBytes = n => {
  const buf=new Uint8Array(n);
  let off=0;
  while(off<n) {
    const count=fs.readSync(0,buf,off,n-off);
    if(!count) throw new Error('Incomplete source mesh');
    off+=count;
  }
  return buf.buffer;
};
const write = arr => {
  const b=new Uint8Array(arr.buffer,arr.byteOffset,arr.byteLength);
  for(let off=0;off<b.length;) off+=fs.writeSync(1,b,off,b.length-off);
};
while(true) {
  const [nv,nt,count,mode]=new Uint32Array(readBytes(16));
  if(nv===0) break;
  const pos=new Float32Array(readBytes(nv*12));
  const idx=new Uint32Array(readBytes(nt*12));
  const flags=['Prune','Permissive'];
  const [next,err]=m.simplify(idx,pos,3,count*3,1.0,flags);
  let out=next;
  if(mode===1 && next.length>count*3.75+60) {
    const [approx]=m.simplifySloppy(idx,pos,3,null,count*3,1.0);
    if(approx.length>Math.max(10,count*.8) && approx.length<next.length) out=approx;
  }
  write(new Uint32Array([out.length/3]));write(out);
}
