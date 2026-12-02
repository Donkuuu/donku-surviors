// Shared by the preserved browser module and its server-side rules adapter.
// A promotion becomes an actual rank-2 job; first-job data remains recoverable.
function localSecondJobId(c) {return c.promotion??(Ie(c.job).rank===2?c.job:null);}
function localSiblingJobs(c) {
  const current=Ie(c.job);
  return current.rank===2&&current.base
    ?sr(current.base).filter(job=>job.rank===2&&job.id!==current.id)
    :[];
}
function localActivateSecond(c) {
  const next=c.promotion&&Ie(c.promotion);
  if(!next||next.rank!==2||next.base!==c.job||c.jobLevel<Wi(c.job))return false;
  c.localSecondJob={version:1,base:c.job,baseJobLevel:c.jobLevel,baseJobExp:c.jobExp??0};
  c.job=next.id;c.jobLevel=1;c.jobExp=0;
  delete c.promotion;delete c.spec;
  return true;
}

async function localResetSpecialization(c) {
  await Ys();
  const reply=await et('POST','op',{op:'secondSpecReset',char:c.id});
  Qo(se.id,reply.rev,reply.doc);
  const fresh=it(c.id);
  delete c.spec;Object.assign(c,fresh);
}

function localCharacterControls(getCharacter,refresh,isOpen) {
  const base=Se('cp-level-base-up');
  const job=Se('cp-level-job-up');
  const change=Se('cp-job-switch');
  const switchTitle=()=>S('Cambiar 2.º job','Switch second job','更換二轉職業','Trocar 2ª classe','二次職を変更');
  let busy=false;
  const available=c=>!!c&&en()&&!se.guest&&!c.dev&&c.id!=='dev';
  function render() {
    const c=getCharacter();
    const enabled=available(c);
    base.textContent='Base +1';
    job.textContent='Job +1';
    change.textContent=switchTitle();
    base.classList.toggle('hidden',!enabled);
    job.classList.toggle('hidden',!enabled);
    change.classList.toggle('hidden',!enabled||!localSiblingJobs(c).length);
    base.disabled=!enabled||busy||c.level>=bh;
    job.disabled=!enabled||busy||!!c.promotion||c.jobLevel>=Wi(c.job);
    change.disabled=busy;
  }
  async function apply(intent) {
    if(busy||!available(getCharacter()))return;
    busy=true;
    render();
    try {
      await an(intent,S('Actualiza el personaje e inténtalo de nuevo.','Refresh the character and try again.','請重新開啟角色頁面後再試一次。','Atualize o personagem e tente novamente.','キャラクターを更新して再試行してください。'));
      if(isOpen())refresh(intent.op==='switchSecondJob');
    } catch(error) {
      if(isOpen())Re(d('Personaje'),nt(error.message),[{label:d('Cerrar')}]);
    } finally {
      busy=false;
      if(isOpen())render();
    }
  }
  base.onclick=()=>{
    const c=getCharacter();
    if(c&&!base.disabled)void apply({op:'characterLevelUp',char:c.id,track:'base',level:c.level});
  };
  job.onclick=()=>{
    const c=getCharacter();
    if(c&&!job.disabled)void apply({op:'characterLevelUp',char:c.id,track:'job',level:c.jobLevel,job:c.job});
  };
  change.onclick=()=>{
    const c=getCharacter();
    if(!available(c)||busy)return;
    const choices=localSiblingJobs(c);
    if(!choices.length)return;
    const description=S(
      'Conservarás el nivel y la EXP de Job. Se reiniciarán los talentos y la especialización del segundo job y se quitará el equipo incompatible.',
      'Your Job level and EXP are kept. Second-job talents and specialization will reset, and incompatible equipment will be unequipped.',
      '保留 Job 等級與經驗。二轉天賦和專精會重置，點數可重新分配。不相容的裝備會卸下。',
      'O nível e a EXP de Job serão mantidos. Os talentos e a especialização da segunda classe serão reiniciados, e o equipamento incompatível será desequipado.',
      'Jobレベルと経験値は維持されます。二次職のタレントと専門化はリセットされ、装備できないアイテムは外されます。');
    Re(switchTitle(),`<p>${nt(description)}</p>`,[
      {label:d('Cancelar')},
      ...choices.map(next=>({label:Ta(next,c.look.gender),primary:true,
        run:()=>void apply({op:'switchSecondJob',char:c.id,from:c.job,job:next.id})}))
    ]);
  };
  return render;
}

export const localSecondJobs={version:1,jobs:za.filter(c=>c.rank===2).map(c=>({id:c.id,base:c.base,name:c.name,nameF:c.nameF})),activate:localActivateSecond};
