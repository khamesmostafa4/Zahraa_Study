const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const read=name=>fs.readFileSync(__dirname+'/../app/src/main/assets/'+name,'utf8');
const html=read('index.html');
const chunk=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
const elements=new Map();
const local=new Map([['user','old']]);
const ctx=vm.createContext({
  crypto:require('node:crypto').webcrypto,TextEncoder,TextDecoder,Uint8Array,
  document:{getElementById(id){if(!elements.has(id))elements.set(id,{});return elements.get(id)}},
  localStorage:{get length(){return local.size},key:i=>[...local.keys()][i],
    getItem:k=>local.get(k),clear:()=>local.clear(),setItem(k,v){if(v==='over-quota')throw Error('quota');local.set(k,v)}},
  cfg:{per:5,brk:5,long:15}, tasks:[],stats:{count:0},navigator:{},
  run(){},paint(){},saveTasks(){},persist(){},unlockScreen(){},beep(){},snapshot(){},addMin(){},day(){return 'today'},pos:{}
});
const exec=src=>vm.runInContext(src,ctx);
for(const file of ['storage.js','private-room.js','progress.js']){
  assert(html.includes('src="'+file+'"'));exec(read(file));
}
exec(chunk('function sessions(f)','const kidsOf='));
exec(chunk('function acknowledge(', 'let ac=null;'));
async function test(){
  const file={id:'a',type:'pdf',done:[1,2,3,4,5],pages:10};
  for(const n of [5,3,1,10]){
    ctx.cfg.per=n;
    assert.equal(ctx.subjectProgress([file],0,0),50);
    assert.equal(ctx.sessions(file).length,Math.ceil(10/n));
  }
  ctx.S={phase:'work',s:{a:6,b:7},f:file,total:60000};
  ctx.finish();assert.equal(ctx.S.phase,'confirm');ctx.acknowledge(false);
  assert.equal(ctx.pageCount(file),5);ctx.acknowledge(true);assert.equal(ctx.pageCount(file),7);
  assert.equal(ctx.stats.count,1);
  ctx.tasks=[{id:'t',done:false}];ctx.S={taskId:'t',s:{free:true},phase:'work',total:60000};
  ctx.finish();assert.equal(ctx.tasks[0].done,false);ctx.acknowledge(true);assert(ctx.tasks[0].done);
  ctx.rememberQuiz(file,[{q:'test'}],'all');assert.equal(structuredClone(file).quizzes[0].items[0].q,'test');
  const invite=ctx.makeInvite(),key=ctx.roomKey(invite.split('-')[1]);
  const data=new TextEncoder().encode('درس');
  const packet=await ctx.sealRoom(key,'room',data);
  assert.deepEqual(await ctx.openRoom(key,'room',packet),data);
  await assert.rejects(ctx.openRoom(key,'wrong',packet));
  await assert.rejects(ctx.store('readwrite',()=>{}));
  assert.equal(ctx.save('user',{name:'test'}),true);
  const previous=local.get('user');
  let files=new Map([['a',file]]);
  ctx.store=async(_,fn)=>{
    const copy=new Map(files);
    fn({add(f){if(copy.has(f.id))throw Error('duplicate');copy.set(f.id,f)},clear(){copy.clear()},delete:k=>copy.delete(k)});
    files=copy;
  };
  await assert.rejects(ctx.restoreAll([],{user:'over-quota'}));
  await assert.rejects(ctx.restoreAll([file,file],{user:'new'}));
  assert.equal(local.get('user'),previous);assert.equal(files.get('a'),file);
  await ctx.restoreAll([{id:'b'}],{user:'new'});
  assert.equal(local.get('user'),'new');assert.deepEqual([...files.keys()],['b']);
  console.log('PASS: progress, completion, task, quiz, private rooms, storage failure and restore rollback');
}
test().catch(e=>{console.error(e);process.exitCode=1});
