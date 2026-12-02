"""Apply explicit loopback-only deployment adaptations to the preserved build."""
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
client=ROOT/'client'
main=client/'build/main-BhDiOjbR.js'
source=(ROOT/'reference/main.js').read_text('utf8')
old='function Yc(){return ly===null&&(ly=o_.includes(i_(location.hostname))),ly}'
assert source.count(old)==1
source=source.replace(old,'function Yc(){return ["127.0.0.1","localhost","[::1]"].includes(location.hostname)||o_.includes(i_(location.hostname))}')
def patch_once(old,new):
    global source
    assert source.count(old)==1,old[:100]
    source=source.replace(old,new)
patch_once('function qI(a){const e=', 'function qI(a){a={...a};localActivateSecond(a);const e=')
patch_once('function io(a){const e=', 'function io(a){if((a.stagesCleared??[]).includes("prt_castle"))localActivateSecond(a);const e=')
patch_once('let t=it(a),s=()=>{};const n=()=>{io(t),t=it(a)};',
           'let t=it(a),s=()=>{};const progress=localCharacterControls(()=>t,changed=>{const fresh=it(a);if(!fresh)return;t=fresh;if(changed){o="";Nh=0;po();Hh="";void Gh();void Zl(a)}Ja()},()=>Od===Uh&&!Se("charpanel").classList.contains("hidden"));const n=()=>{io(t),t=it(a)};')
patch_once('Se("cp-stat-points").classList.toggle("none",ce===0)},',
           'Se("cp-stat-points").classList.toggle("none",ce===0),progress()},')
patch_once('c=!s.jobLvMin||a.jobLevel>=s.jobLvMin', 'c=!s.jobLvMin||a.jobLevel>=s.jobLvMin||(s.id==="prt_castle"&&Ie(a.job).rank===2)')
patch_once('h=!!s.storyOnly&&(!!a.promotion||', 'h=!!s.storyOnly&&(!!localSecondJobId(a)||')
patch_once('a.flatMap(s=>s.promotion?[s.promotion]:[])', 'a.flatMap(s=>localSecondJobId(s)?[localSecondJobId(s)]:[])')
patch_once('a.filter(s=>s.record.runs>0).map(s=>s.job)', 'a.filter(s=>s.record.runs>0).map(s=>Ie(s.job).base??s.job)')
patch_once('...a.map(s=>s.jobLevel)', '...a.map(s=>Math.max(s.jobLevel,s.localSecondJob?.baseJobLevel??0))')
patch_once('jobLevelsGained:a.jobLevel-r', 'jobLevelsGained:Math.max(0,a.jobLevel-r)')
patch_once('talentPoints:rk(a.jobLevel)-rk(r)', 'talentPoints:Math.max(0,rk(a.jobLevel)-rk(r))')
patch_once('return t!=null&&t.promotion?Ta(Ie(t.promotion),t.look.gender):null', 'const job=t?.promotion??(this.g.classDef.rank===2?this.g.classDef.id:null);return job?Ta(Ie(job),t.look.gender):null')
patch_once('if(t.reward&&!a.promotion&&', 'if(t.reward&&!localSecondJobId(a)&&')
# GETs and transaction receipts can finish out of order just like save replies.
patch_once('function Qo(a,e,t){return(se==null?void 0:se.id)!==a?!1:',
           'function Qo(a,e,t){return(se==null?void 0:se.id)!==a||!Number.isSafeInteger(e)||e<0||e<Wt(a).rev?!1:')
patch_once('if(y.status===409&&(wd=[]),y.status===409){',
           'if(y.status===409&&(wd=[]),y.status===409){console.warn("coffee-save-conflict",{version:"save-order-2",code:y.code,wid:f.wid,baseRev:f.rev,localRev:Wt(t.id).rev,serverRev:y.body.rev});')
# Keep the entire original save intent when delivery has an unknown result.
# Replaying the existing receipt is safe; a new wid with its old revision is not.
patch_once('let vd=null,Xw=!1,wd=[];', 'let vd=null,Xw=!1,wd=[],localSaveRetry=null;')
patch_once('if(ka!=null&&ka.ended&&!a||e&&Date.now()<$y)return Promise.resolve();const t=se,s=Wc()',
           'if(ka!=null&&ka.ended&&!a||e&&Date.now()<$y)return Promise.resolve();if(localSaveRetry){const account=se;return localSaveRetry().then(reply=>{if(reply&&se===account&&!localSaveRetry)return Ys(a,e)})}const t=se,s=Wc()')
patch_once('return vd=et("PUT","save",f,a&&g).then(y=>{var v;if(se!==t)return;',
           'const localSend=()=>vd=et("PUT","save",f,a&&g).then(y=>{var v;if(se!==t)return;localSaveRetry=null;if(y.rev<Wt(t.id).rev)return y;')
patch_once('y.doc&&Qo(t.id,y.rev,y.doc)}).catch(y=>', 'y.doc&&Qo(t.id,y.rev,y.doc);return y}).catch(y=>')
patch_once('}).catch(y=>{if(se===t&&(!(y instanceof Ot)||y.status>=500)',
           '}).catch(y=>{if(se===t&&y instanceof Ot&&y.status<500)localSaveRetry=null;if(se===t&&(!(y instanceof Ot)||y.status>=500)')
patch_once('}).finally(()=>vd=null),vd}', '}).finally(()=>vd=null);localSaveRetry=localSend;return localSend()}')
patch_once('function pf(a){', 'function pf(a){localSaveRetry=null;')
patch_once('function Zo(){', 'function Zo(){localSaveRetry=null;')
patch_once('if(s instanceof Ot&&s.status<500&&s.status!==429)return nh(a.key),mB',
           'if(s instanceof Ot&&s.status<500&&s.status!==429){const code=["clock","kills","bad","run","session","intent","authority"].includes(s.code)?s.code:"rejected";console.warn("coffee-loot-rejected",{version:"loot-summons-1",code});return nh(a.key),{...mB,localError:code}}')
patch_once('function u4(a){var n;const e=document.getElementById("go-server-loot");if(!e)return;',
           'function u4(a){var n;const e=document.getElementById("go-server-loot");if(!e)return;if(a?.localError){e.textContent="戰利品結算未完成（"+a.localError+"）。請保留此錯誤代碼並更新遊戲。";return;}')
patch_once('async function ml(){if(!se)return;const a=se,e=await et("GET","save");',
           'async function ml(){if(!se)return;if(localSaveRetry){await Ys(!0);if(localSaveRetry)return;}const a=se,e=await et("GET","save");')
# When a run-item illustration is absent, use its bundled inventory icon.
run_item_images = sorted(
    path.relative_to(client / 'assets').as_posix()
    for path in (client / 'assets' / 'runitems').rglob('*.png')
    if path.is_file()
)
patch_once('function Li(a,e,t){',
           f'const localRunItemImages=new Set({json.dumps(run_item_images)});function Li(a,e,t){{')
patch_once('return s!=null&&s.img?`assets/${s.img}`:Ee((s==null?void 0:s.icon)??0)',
           'return localRunItemImages.has(s?.img)?`assets/${s.img}`:Ee(s?.icon??0)')

# The title and character selection screens share the same News panel.
for first_release, local_release in [
    ('## Beta 0.9.1 — 30 de noviembre de 2026', '''## Actualización local — 2 de diciembre de 2026

- [Cambio] Cruzado: Grand Peco admite 5 puntos. Cada punto da +6% de velocidad de movimiento, hasta +30%, y alcanzar 5 puntos en la primera fila desbloquea la segunda.
- [Arreglo] Se restauraron las ilustraciones originales de las cartas de los cofres del tesoro y de las mejoras de la Torre.
- [Arreglo] Kafra de presets: las ranuras vacías ya no impiden que se carguen los presets guardados.
- [Cambio] El equipo, las cartas y los huevos muestran su icono al caer y su nombre y calidad al recogerlos. Los que queden en el suelo también se incluyen al terminar.
- [Cambio] Se eliminó el límite de equipo por partida. La probabilidad base de cartas y huevos es 0,02% para monstruos normales y 1% para jefes.
- [Arreglo] El Descubrimiento ahora mejora la calidad del equipo al caer, y se conserva esa calidad al terminar la partida.
- [Cambio] Minijefes y MVP: la resistencia a las habilidades se redujo al 35%, 30%, 25%, 15% o 10% según la habilidad.
- [Nuevo] El panel de personaje permite cambiar entre segundos jobs de la misma clase base y subir un nivel de Base o Job.
'''),
    ('## Beta 0.9.1 — November 30, 2026', '''## Local update — December 2, 2026

- [Change] Crusader: Grand Peco has 5 ranks. Each rank adds 6% movement speed, up to 30%. Spending 5 points in the first row unlocks the second row.
- [Fix] Restored the original artwork for treasure chest item cards and Tower upgrades.
- [Fix] Preset Kafra: empty slots no longer prevent saved presets from loading.
- [Change] Dropped equipment, cards, and pet eggs show their icons on the ground. Picking one up shows its name in its quality color. Loot left on the ground is included at settlement.
- [Change] Removed the per-run equipment loot cap. Base card and pet egg drop rates are 0.02% for normal monsters and 1% for bosses.
- [Fix] Discovery now affects equipment quality at the moment it drops, and that quality is kept through settlement.
- [Change] Miniboss and MVP skill damage reduction is now 35%, 30%, 25%, 15%, or 10%, depending on the skill.
- [New] The character panel lets you switch between second jobs of the same base class and gain one Base or Job level at a time.
'''),
    ('## Beta 0.9.1 — 2026 年 11 月 30 日', '''## 本機版更新 — 2026 年 12 月 2 日

- [調整] 十字軍二轉「神聖大嘴鳥」可投入 5 點，每點移動速度 +6%，上限維持 +30%。第一排投入 5 點即可解鎖第二排。
- [修正] 補齊副本寶箱道具卡和魔物塔強化選項的原版插圖。
- [修正] 預設組合卡普拉：修正有空槽時一直顯示「載入中」，無法讀取已儲存的組合。
- [調整] 關卡掉落的裝備、卡片和寵物蛋會在地上顯示圖示。拾取時跳出以品質顏色標示的物品名稱，留在地上的戰利品也會計入結算。
- [調整] 取消副本每場的裝備掉落上限。一般怪的卡片、寵物蛋基礎掉率調為 0.02%，王卡與王寵調為 1%。
- [修正] 地面裝備現在會以掉落當下的尋寶率計算品質，結算時會保留相同品質。
- [調整] 小王與 MVP 的技能減傷依技能降為 35%、30%、25%、15% 或 10%。
- [新增] 角色頁可在同一基礎職業的二轉之間切換，並可分別提升一級 Base 或 Job。
'''),
]:
    patch_once(f'\n{first_release}\n', f'\n{local_release}\n{first_release}\n')

# Local visible drops retain the existing settlement counters and pickup UI.
patch_once('stage:a,mult:t,key:f,bv:Rb.date,', 'stage:a,mult:t,key:f,bv:Rb.date,localVisibleDrops:4,')
patch_once('{mob:e.mob,card:e.card,boss:{...e.boss}}',
           '{mob:e.mob,card:e.card,boss:{...e.boss},unlimitedGear:e.unlimitedGear===!0,raisedDrops:e.raisedDrops===!0,discoveryGear:e.discoveryGear===!0}')
patch_once('u(1)<(i?.001:this.difficulty.easy===1?1e-4*$k:1e-4)*s',
           'u(1)<localCardRate(i,this.difficulty.easy===1,o)*s')
patch_once('if(p>=(o.boss[f]??0))return;', 'if(!o.unlimitedGear&&p>=(o.boss[f]??0))return;')
patch_once('if(this.mobLoot>=o.mob||u(0)>=m)return;', 'if((!o.unlimitedGear&&this.mobLoot>=o.mob)||u(0)>=m)return;')
patch_once('if(this.dropSeed!==null)return this.dropSeeded(e,t,s,n);',
           'if(this.dropSeed!==null)return localSpawnVisibleDrop(this,e,t,n);')
patch_once('return this.dropSeed!==null?Object.fromEntries(this.dropsIdx):Object.fromEntries(this.dropsBy)',
           'return Object.fromEntries(this.dropsBy)')
patch_once('if(i&&c!==null&&!r&&this.itemTier()>=$5)for(let f=0;f<h;f++)this.dropJewel(e,(l-1)*h+f+1,c);',
           'const pet=localVisibleEgg(e.def.id);if(c!==null&&pet&&!r&&!this.noEgg.has(pet.id)&&!this.dropsBy.get(e.def.id)?.[2]&&u(7)<localEggRate(i,o.raisedDrops)*s){this.noEgg.add(pet.id);localRecordDrop(this,e,3,pet.egg,Gn)}')
patch_once('h.ref=o,h.src=r,(e===', 'h.ref=o,h.src=r,e==="drop"&&n===1&&localShowCardArt(h,o),(e===')
patch_once('else if(e.value===2){const c=na(e.jewel);',
           'else if(e.value===3)this.events.onLoot(`${Ue[e.quality].name}: ${to(e.ref,"")}`,e.quality);else if(e.value===2){const c=na(e.jewel);')
patch_once('this.events.onLoot(`¡${jt(e.ref)}!`,Gn)',
           'this.events.onLoot(`${Ue[Gn].name}: ${jt(e.ref)}`,Gn)')
patch_once('r.kind==="card"||r.kind==="egg")?[{kind:r.kind,x:r.x,y:r.y,ref:r.ref,quality:r.quality,',
           'r.kind==="card"||r.kind==="egg"||r.kind==="drop")?[{kind:r.kind,x:r.x,y:r.y,ref:r.ref,quality:r.quality,...r.kind==="drop"?{value:r.value}:{},')
patch_once('this.dropPickup(i.kind,i.x,i.y,0,i.kind==="mystery"',
           'this.dropPickup(i.kind,i.x,i.y,i.value??0,i.kind==="mystery"')
source+='\n'+(ROOT/'scripts/visible-drops.js').read_text('utf8')

# The tower is deferred, but eligibility still recognizes an actual second job.
patch_once('function Au(a){return!!a.promotion}', 'function Au(a){return!!a.promotion||(Ie(a.job).rank??1)>=2}')
patch_once('()=>{var he;Y&&Lw(-Y);for(const ce of Object.keys(t.talents))((he=It[ce])==null?void 0:he.job)===t.job&&delete t.talents[ce];delete t.spec,n(),Oh={reset:_},H.ui("ef_blessing",.3),Ja()}',
           'async()=>{try{await localResetSpecialization(t);n(),Oh={reset:_},H.ui("ef_blessing",.3),Ja()}catch(error){Re(P,Zs(error),[{label:d("Cerrar")}])}}')
source+='\n'+(ROOT/'scripts/second-jobs.js').read_text('utf8')
prefix='async function et(a,e,t,s=!1){if(!Yc())throw new Error("host");'
assert source.count(prefix)==1
source=source.replace(prefix,prefix+'let localOperationKey=null;if((e==="op"||e.startsWith("endless/"))&&t&&!["loot","tick","runstate"].includes(t.op)&&["127.0.0.1","localhost"].includes(location.hostname)){const k="local-operation:"+e+":"+JSON.stringify(t);localOperationKey=k;let id=sessionStorage.getItem(k);if(!id){id=crypto.randomUUID();sessionStorage.setItem(k,id)}t={...t,wid:id};}')
reply='if(!o.ok)throw new Ot(o.status,i);return i}'
assert source.count(reply)==1
source=source.replace(reply,'if(localOperationKey&&(o.ok||o.status<500))sessionStorage.removeItem(localOperationKey);'+reply)
source+='\nexport const preservedRules={items:Ae,monsters:Xe,stages:St,story:We,prices:cb,weaponPrice:xl,drops:qi,cardDrops:og,petDrops:$n,qualities:Ue,gearCap:Nl(1)};export const preservationFunctions={refine:__.toString(),refineOre:db.toString(),dropRate:sy.toString(),quality:PE.toString(),affixes:wh.toString()};\n'
main.parent.mkdir(exist_ok=True)
main.write_text(source,'utf8')
start=source.rindex('$V().catch(')
end=source.index(';export{',start)
native=(source[:start]+'Promise.resolve()'+source[end:]).replace('from"./','from"./client/build/')
native+='\n'+(ROOT/'scripts/native-api.js').read_text('utf8')
native=native.replace('this.world3d=new OE(this.map,document.getElementById("stage"))','this.world3d=new NativeWorld(this.map)')
native=native.replace('this.ambient=new LT(this.map),this.mapEffects=new hN(this.map)','this.ambient=new NativeWorld(this.map),this.mapEffects=new NativeWorld(this.map)')
native=native.replace('this.player=new Hu(t,s)','this.player=new NativeAvatar(t,s)')
native+='\n'+(ROOT/'scripts/native-simulation-api.js').read_text('utf8')
(ROOT/'native-engine.mjs').write_text(native,'utf8')
html=(ROOT/'reference/index.html').read_text('utf8')
for exp_id,button_id in [('cp-exp-text','cp-level-base-up'),('cp-job-exp-text','cp-level-job-up')]:
    anchor=f'<div id="{exp_id}" class="muted"></div>'
    assert html.count(anchor)==1
    html=html.replace(anchor,f'<div style="display:flex;align-items:center;gap:4px;flex-wrap:wrap"><span id="{exp_id}" class="muted"></span><button type="button" class="ro-btn small hidden" id="{button_id}"></button></div>')
anchor='<div id="cp-trees" class="talent-trees"></div>'
assert html.count(anchor)==1
html=html.replace(anchor,'<button type="button" class="ro-btn small hidden" id="cp-job-switch"></button>\n            '+anchor)
html=re.sub(r'<link[^>]*href="https://fonts\.[^"]*"[^>]*>','',html)
html=html.replace('<title>','<meta name="local-build" content="9742f92f6"><title>')
(client/'index.html').write_text(html,'utf8')
(client/'status.json').write_text('{"state":"ok"}','utf8')
(client/'sw.js').write_text("self.addEventListener('install',()=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));",'utf8')
print('Prepared official build 9742f92f6 for loopback deployment')
