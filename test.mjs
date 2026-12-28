import {tmpdir} from 'node:os';
import {check} from './guard.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {randomUUID} from 'node:crypto';
const dir=fs.mkdtempSync(path.join(tmpdir(),'guard-'));
const a=randomUUID(), b=randomUUID(), flag=path.join(dir,a+'.on');
const windowOf = usedPct => ({usedPct,resetsAt:Date.now()/1000+500});
const weekly=path.join(dir,'weekly.on');
const call=(id,event,p)=>check({session_id:id,hook_event_name:event,cwd:process.cwd()},dir,async()=>({five_hour:windowOf(p)}));
try {
  for(const e of ['UserPromptSubmit','PreToolUse','PostToolUse']){
    assert.deepEqual(await call(a,e,100),{});
    fs.writeFileSync(flag,randomUUID());
    assert.deepEqual(await call(b,e,99),{});
    assert.deepEqual(await call(a,e,84),{});
    for(const used of [85,86,100,undefined]){
      const r=await call(a,e,used);
      if(e==='PreToolUse')assert.equal(r.hookSpecificOutput.permissionDecision,'deny');
      else assert.equal(r.continue,false);
    }
    for(const floor of [0,1,27,99,100]){
      fs.writeFileSync(flag,randomUUID()+':'+floor);
      if(floor<100)assert.deepEqual(await call(a,e,99-floor),{});
      assert.ok((await call(a,e,100-floor)).systemMessage.includes('已到 '+floor+'%'));
      assert.deepEqual(await call(b,e,100),{});
    }
    fs.unlinkSync(flag);
    assert.deepEqual(await call(a,e,100),{});
  }
  for(const event of ['UserPromptSubmit','PreToolUse','PostToolUse']){
    const run=(id,five,week)=>check({session_id:id,hook_event_name:event},dir,async()=>({
      five_hour:windowOf(five),seven_day:windowOf(week)
    }));
    fs.writeFileSync(weekly,randomUUID()+':20');
    for(const id of [a,b,randomUUID(),undefined]){
      assert.deepEqual(await run(id,100,79),{});
      for(const used of [80,81,undefined]){
        const result=await run(id,0,used);
        assert.match(result.systemMessage,/全部会话暂停/);
        if(event==='PreToolUse')assert.equal(result.hookSpecificOutput.permissionDecision,'deny');
        else assert.equal(result.continue,false);
      }
      assert.deepEqual(await run(id,99,0),{});
    }
    fs.writeFileSync(flag,randomUUID()+':33');
    assert.match((await run(a,67,79)).systemMessage,/五小时/);
    assert.match((await run(a,67,80)).systemMessage,/周额度/);
    assert.deepEqual(await run(b,99,10),{});
    let reads=0;
    const r=await check({session_id:a,hook_event_name:event},dir,async()=>{
      reads++;
      fs.unlinkSync(weekly);
      return {five_hour:windowOf(90),seven_day:windowOf(90)};
    });
    assert.equal(reads,1);
    assert.match(r.systemMessage,/五小时/);
    assert.deepEqual(await run(b,100,100),{});
    fs.unlinkSync(flag);
  }
  fs.unlinkSync(path.join(dir,'weekly.json'));
  console.log('PASS: weekly global, reset, combined rules and race');
  console.log('PASS: opt-in, same-cwd isolation, boundary, missing quota and disable');
} finally {fs.unlinkSync(path.join(dir,a+'.json'));fs.rmdirSync(dir)}
