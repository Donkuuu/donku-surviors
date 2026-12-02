import './native-host.mjs';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import {nativeTransaction,nativeSecondJobLoadout,nativeSecondJobCastleSettlement} from '../native-engine.mjs';
import * as rules from '../client/build/soul_linker-B1Cg7XXW.js';
let jobs=0,nodes=0,skills=0;
for(const job of rules.c.filter(c=>c.rank===2)) {
  const talents=Object.values(rules.d).filter(t=>t.job===job.id);
  assert.equal(talents.length,75,job.id);
  for(const t of talents){assert.ok(existsSync(`client/assets/icons/${t.icon}.png`),`${t.id} icon`);nodes++;}
  for(const branch of [0,1,2]) {
    const root=talents.find(t=>t.branch===branch&&t.row===0&&t.learn);assert.ok(root,job.id);
    const char={id:'rules',name:'Rules QA',job:job.base,promotion:job.id,slot:0,level:1,exp:0,jobLevel:50,jobExp:0,stats:{str:1,agi:1,vit:1,int:1,dex:1,luk:1},talents:{},look:{gender:'m',hair:0,hairColor:0,cloth:0},equipped:{},levelRules:5};
    const doc={'characters.v1':JSON.stringify([char]),'account.v1':JSON.stringify({inventory:[],cards:{},kafra:0,materials:{},unlocks:[]})};
    const result=nativeTransaction(doc,{op:'secondJobsMigrate'});
    const migrated=JSON.parse(result.doc['characters.v1'])[0];migrated.spec=branch;migrated.talents[root.id]=1;
    result.doc['characters.v1']=JSON.stringify([migrated]);
    assert.ok(nativeTransaction(result.doc,{op:'secondJobsValidate',next:result.doc}).ok);
    const active=nativeSecondJobLoadout(result.doc,'rules');assert.equal(active.classId,job.id);assert.equal(active.rank,2);assert.ok(active.learned.includes(root.learn),root.learn);
    assert.ok(active.castle.jobOk&&active.castle.closed,`${job.id} completed castle entry`);
    if(branch===0){
      const initial={...char,starterGiven:true,record:{runs:0,wins:0,totalKills:0,bestTime:0,bestLevel:0,bestKills:0,totalTime:0},stagesCleared:[],mvpsDefeated:[]};delete initial.promotion;
      const input={...doc,'characters.v1':JSON.stringify([initial])};
      const settled=nativeSecondJobCastleSettlement(input,'rules',job.id),saved=JSON.parse(settled.doc['characters.v1'])[0];
      assert.equal(saved.job,job.id);assert.equal(saved.jobLevel,1);assert.equal(saved.jobExp,0);assert.equal(settled.result.jobLevelsGained,0);assert.equal(settled.result.talentPoints,0);
      assert.ok(nativeTransaction(input,{op:'secondJobsValidate',next:settled.doc,castle:true,growth:true}).ok);
    }
  }
  for(const t of talents.filter(t=>t.learn)){const skill=rules.g[t.learn];assert.equal(typeof skill?.create,'function',t.learn);assert.ok(skill.create(),t.learn);skills++;}
  jobs++;
}
console.log(`PASS ${jobs} second jobs and native castle settlements, ${nodes} talent icons, ${skills} skill constructors, 42 specialization loadouts`);

const baseTalent=Object.values(rules.d).find(t=>t.job==='swordsman'&&t.row===0&&!t.req&&!t.req2);
const fighter={id:'fighter',name:'Progress QA',job:'crusader',slot:0,level:30,exp:123,
  jobLevel:12,jobExp:45,stats:{str:1,agi:1,vit:1,int:1,dex:1,luk:1},
  talents:{[baseTalent.id]:1,'crusader.0.p0':1},spec:0,
  look:{gender:'m',hair:0,hairColor:0,cloth:0},equipped:{},levelRules:5,
  stagesCleared:['prt_castle'],localSecondJob:{version:1,base:'swordsman',baseJobLevel:50,baseJobExp:0}};
const doc={'characters.v1':JSON.stringify([fighter]),'account.v1':JSON.stringify({inventory:[],cards:{}})};
const first=save=>JSON.parse(save['characters.v1'])[0];
const action=(save,op,fields)=>nativeTransaction(save,{op,char:fighter.id,...fields}).doc;

assert.throws(()=>action(doc,'switchSecondJob',{from:'crusader',job:'wizard'}),/bad/);
assert.throws(()=>action(doc,'switchSecondJob',{from:'knight',job:'knight'}),/bad/);
const switched=action(doc,'switchSecondJob',{from:'crusader',job:'knight'});
const knight=first(switched);
assert.equal(knight.job,'knight');
assert.deepEqual([knight.jobLevel,knight.jobExp,knight.level,knight.exp],[12,45,30,123]);
assert.deepEqual(knight.talents,{[baseTalent.id]:1});
assert.equal(knight.spec,undefined);
assert.deepEqual(knight.localSecondJob,fighter.localSecondJob);
assert.throws(()=>action(switched,'switchSecondJob',{from:'crusader',job:'knight'}),/bad/);
const baseUp=action(switched,'characterLevelUp',{track:'base',level:30});
assert.deepEqual([first(baseUp).level,first(baseUp).exp,first(baseUp).jobLevel],[31,0,12]);
assert.throws(()=>action(baseUp,'characterLevelUp',{track:'base',level:30}),/bad/);
const jobUp=action(baseUp,'characterLevelUp',{track:'job',level:12,job:'knight'});
assert.deepEqual([first(jobUp).level,first(jobUp).jobLevel,first(jobUp).jobExp],[31,13,0]);
assert.throws(()=>action(jobUp,'characterLevelUp',{track:'job',level:13,job:'crusader'}),/bad/);
const maxed={...doc,'characters.v1':JSON.stringify([{...fighter,level:99,jobLevel:50,exp:0,jobExp:0}])};
assert.throws(()=>action(maxed,'characterLevelUp',{track:'base',level:99}),/bad/);
assert.throws(()=>action(maxed,'characterLevelUp',{track:'job',level:50,job:'crusader'}),/bad/);
console.log('PASS sibling job switch, Base/Job +1, stale actions and max levels');
process.exit(0);
