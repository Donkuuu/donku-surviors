// Shared by the browser and settlement. A drop's ordinal is counted when it
// spawns, so walking over its sprite cannot affect the final reward.
function localVisibleGear(seed, mob, ordinal, easy, tier3) {
  const boss = Xe[mob].boss;
  const pool = (qi[mob] ?? []).filter(item => !Iu(item.id));
  const id = fP(rr(seed, mob, ordinal, 20), pool.map(item => [item.id, sy(item.id, item.rate, !!boss)]));
  const floor = boss === 'mvp' ? Or : boss === 'mini' ? ay : 0;
  const quality = PE(floor, easy, tier3, false, rr(seed, mob, ordinal, 21), 0);
  return {id, quality};
}

function localVisibleEgg(mob) {
  const pet = $n[mob];
  return pet && !pet.from && !pet.secret ? pet : null;
}

function localEggRate(boss, raised) {
  return raised ? (boss ? .01 : .0002) : un(boss);
}

function localCardRate(boss, easy, cap) {
  if (boss && easy) return 0;
  const base = cap.raisedDrops
    ? localEggRate(boss, true)
    : un(boss) + (cap.unlimitedGear ? .00005 : 0);
  return easy ? base * $k : base;
}

function localRecordDrop(game, enemy, kind, ref, quality) {
  const mob = enemy.def.id;
  const counts = game.dropsBy.get(mob) ?? [0, 0];
  const slot = kind === 3 ? 2 : kind;
  counts[slot] = (counts[slot] ?? 0) + 1;
  game.dropsBy.set(mob, counts);
  game.onDrop?.(!!enemy.def.boss);
  game.dropPickup('drop', enemy.x + (ge() - .5) * 60, enemy.y + 10 + ge() * 20,
                  kind, ref, quality, mob);
}

const localCardTextures = new Map();
function localShowCardArt(pickup, id) {
  const url = _a(id);
  if (!url || url.endsWith('/')) return;
  if (!localCardTextures.has(url)) {
    const image = new Image();
    localCardTextures.set(url, new Promise(resolve => {
      image.onload = () => resolve(image);
      image.onerror = () => resolve(null);
      image.src = url;
    }).then(art => art ? Mn.from(art) : null));
  }
  localCardTextures.get(url).then(texture => {
    if (!texture || pickup.dead || pickup.sprite.destroyed) return;
    const {width, height} = pickup.sprite;
    const scale = Math.max(width, height) / Math.max(texture.width, texture.height);
    pickup.sprite.texture = texture;
    pickup.sprite.scale.set(scale);
  }).catch(() => {});
}
