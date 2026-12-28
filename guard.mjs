import { randomUUID } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const base = path.dirname(fileURLToPath(import.meta.url));
const state = path.join(base,'state');
const valid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
function readKey(flag) {
  try {return fs.readFileSync(flag,'utf8');}
  catch(e){if(e.code==='ENOENT')return null;throw e;}
}

export async function meter() {
  const p = await import('./node_modules/peras-cli/src/codex.mjs');
  const bin = path.join(process.env.LOCALAPPDATA,'OpenAI','Codex','bin');
  // Only the installed CLI, never an executable resolved from the current project.
  const candidates = (process.env.PATH || '').split(';').map(d=>path.join(d,'codex.exe'))
    .filter(f=>path.resolve(f).toLowerCase().startsWith(bin.toLowerCase()+path.sep));
  if(fs.existsSync(bin)) candidates.push(...fs.readdirSync(bin).map(d=>path.join(bin,d,'codex.exe'))
    .filter(f=>fs.existsSync(f)).sort((a,b)=>fs.statSync(b).mtimeMs-fs.statSync(a).mtimeMs));
  const executable = candidates.find(f=>fs.existsSync(f));
  if(!executable) throw Error('Codex CLI unavailable');
  const data = await p.readRateLimits({executable,timeout:6500});
  return p.readingFromRateLimits(data);
}


function remaining(window) {
  const used = window?.usedPct;
  if (!Number.isFinite(used) || used < 0 || used > 100 ||
      !Number.isFinite(window.resetsAt) || window.resetsAt * 1000 <= Date.now()) return null;
  return 100 - used;
}

// Concurrent sessions share a weekly snapshot. Never expose a partial JSON file.
function record(file, data) {
  const tmp = file + '.' + randomUUID() + '.tmp';
  try {
    fs.writeFileSync(tmp, JSON.stringify(data), {flag:'wx'});
    fs.renameSync(tmp, file);
  } catch {
    try { fs.unlinkSync(tmp); } catch {}
  }
}

export async function check(input, root=state, read=meter) {
  const id = input.session_id, event = input.hook_event_name;
  if (!['UserPromptSubmit','PreToolUse','PostToolUse'].includes(event)) return {};
  const rules = [{name:'weekly', window:'seven_day', title:'周额度', fallback:20}];
  if (typeof id === 'string' && valid.test(id)) {
    rules.push({name:id, window:'five_hour', title:'五小时额度', fallback:15});
  }
  const active = rules.map(rule => ({
    ...rule, key:readKey(path.join(root,rule.name+'.on'))
  })).filter(rule => rule.key !== null);
  if (!active.length) return {};
  let data;
  try { data = await read(); } catch {}
  let reason = '';
  for (const {name,window,title,key,fallback} of active) {
    // A change in one rule must not bypass the other.
    if (readKey(path.join(root,name+'.on')) !== key) continue;
    const floor = Number(key.match(/:(100|[1-9]?\d)$/)?.[1] ?? fallback);
    const left = remaining(data?.[window]);
    const stop = left === null || left <= floor;
    record(path.join(root,name+'.json'),{key,left,stop,event,time:Date.now()});
    if (stop && !reason) {
      reason = left === null ? '无法确认'+title : title+'剩余 '+left+'%，已到 '+floor+'% 保留线';
      reason += name === 'weekly' ? '，本工作区全部会话暂停' : '，此会话暂停';
    }
  }
  if (!reason) return {};
  const msg = reason+'。请立即停止本轮，不再调用工具。可在额度守卫面板调整或关闭限制。';
  if(event==='PreToolUse') return {systemMessage:msg,hookSpecificOutput:{hookEventName:event,permissionDecision:'deny',permissionDecisionReason:msg}};
  return {continue:false,stopReason:msg,systemMessage:msg};
}

if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  if(process.argv[2]==='--meter') console.log(JSON.stringify(await meter()));
  else {
    let body=''; process.stdin.setEncoding('utf8');
    for await(const chunk of process.stdin) body+=chunk;
    const result=await check(JSON.parse(body.replace(/^\uFEFF/,'')));
    if(Object.keys(result).length) process.stdout.write(JSON.stringify(result));
  }
}
