/** Rendu et actions de partie */

let state = null;
let catalog = null;
let legal = null;
let myPlayerId = null;
let selectedPit = null;
let selectedMonsters = new Set();

function syncMyPlayerId(msg) {
  if (msg?.yourPlayerId) {
    myPlayerId = String(msg.yourPlayerId);
    return;
  }
  const user = API.user;
  if (!user || !state) return;
  const byId = state.players.find((p) => String(p.player_id) === String(user.id));
  if (byId) {
    myPlayerId = String(byId.player_id);
    return;
  }
  const byName = state.players.find((p) => p.display_name === user.display_name);
  if (byName) myPlayerId = String(byName.player_id);
}

function cardClass(archetype) {
  return archetype ? `archetype-${archetype}` : '';
}

function triggerText(trigger) {
  if (!trigger) return '—';
  if (trigger.kind === 'parity') return trigger.parity === 'even' ? 'pair' : 'impair';
  if (trigger.kind === 'always') return 'toujours';
  return 'sur ' + (trigger.values || []).join(', ');
}

function renderCard(card, extra = '') {
  if (!card) return '';
  const effects = (card.effects || []).map(e => e.type + (e.amount ? ` +${e.amount}` : '')).join(', ');
  return `<div class="${extra}">
    <strong>${card.name}</strong> <span class="badge">${card.id}</span><br>
    <span class="muted">${triggerText(card.trigger)} → ${effects || card.description || ''}</span>
  </div>`;
}

function findMe() {
  if (!myPlayerId || !state) return null;
  return state.players.find((p) => String(p.player_id) === String(myPlayerId));
}

function isMyTurn() {
  if (!state || !myPlayerId) return false;
  return String(state.current_player_id) === String(myPlayerId);
}

function myLegal() {
  if (!legal || !myPlayerId) return {};
  return legal[String(myPlayerId)] || legal[myPlayerId] || {};
}

const ARCHETYPE_LABELS = {
  demon: 'Démon',
  angel: 'Ange',
  goblin: 'Gobelin',
  dragon: 'Dragon',
  undead: 'Mort-Vivant',
  elemental: 'Élémentaire',
  chimera: 'Chimère',
};

function archetypeLabel(arch) {
  return ARCHETYPE_LABELS[arch] || arch;
}

function getRitualOptionsFromLegal(L) {
  if (Array.isArray(L.ritual_options) && L.ritual_options.length) {
    return L.ritual_options;
  }
  return (L.can_ritual || []).map(id => {
    const inv = catalog?.invocations?.[id];
    if (!inv) return { id, name: id, recipe_text: '', invocation_cost: 0 };
    return {
      id,
      name: inv.name,
      recipe_text: inv.recipe_text || '',
      invocation_cost: inv.invocation_cost,
    };
  });
}

function findRitualOption(options, id) {
  return options.find(o => String(o.id) === String(id)) || null;
}

function invocationSummary(inv) {
  if (!inv) return '';
  const trig = triggerText(inv.trigger);
  const effects = (inv.effects || []).map(e => {
    let label = e.type.replace(/_/g, ' ');
    if (e.amount) label += ` +${e.amount}`;
    if (e.condition_roll?.length) label += ` (dé ${e.condition_roll.join('/')})`;
    return label;
  }).join(', ');
  if (inv.is_fusion) return 'Fusion — effets passifs aux dés';
  return `${trig} → ${effects || '—'}`;
}

function selectedArchetypeCounts(monsterIds) {
  const me = findMe();
  const counts = {};
  for (const id of monsterIds) {
    const m = me?.army?.find(x => x.instance_id === id);
    const card = catalog?.monsters?.[m?.card_id];
    const arch = card?.archetype;
    if (arch) counts[arch] = (counts[arch] || 0) + 1;
  }
  return counts;
}

function validateRitualSelection(invId, monsterIds) {
  const inv = catalog?.invocations?.[invId];
  if (!inv) return 'Invocation inconnue';
  const me = findMe();
  if (!me) return 'Joueur introuvable';
  if (me.invocation_points >= 15) {
    return 'Seuil d\'invocation atteint (15+) — plus de rituel possible';
  }
  const cost = inv.ritual_cost;
  if (monsterIds.length !== cost) {
    return `Sélectionnez exactement ${cost} monstre(s) à sacrifier`;
  }
  const counts = selectedArchetypeCounts(monsterIds);
  for (const req of inv.requirements || []) {
    const have = counts[req.archetype] || 0;
    if (have < req.count) {
      return `Recette : ${req.count} ${archetypeLabel(req.archetype)} requis (${have} sélectionné(s))`;
    }
  }
  if (inv.is_fusion) {
    const present = (inv.requirements || []).filter(r => (counts[r.archetype] || 0) > 0).length;
    if (present < 2) return 'Fusion : au moins 2 archétypes différents requis';
  }
  if (inv.min_archetypes >= 3) {
    const eligible = Object.values(counts).filter(c => c >= 2).length;
    if (eligible < inv.min_archetypes) {
      return `Minimum ${inv.min_archetypes} archétypes avec 2 monstres chacun`;
    }
  }
  return '';
}

function currentPlayerName() {
  const p = state?.players?.find(
    (pl) => String(pl.player_id) === String(state.current_player_id)
  );
  return p?.display_name || '?';
}

function render() {
  if (!state) return;
  const me = findMe();
  if (!me) {
    document.getElementById('game-info').textContent =
      'Chargement de votre profil joueur…';
    return;
  }

  const turnLabel = isMyTurn() ? ' (VOTRE TOUR)' : ` — tour de ${currentPlayerName()}`;
  document.getElementById('game-info').textContent =
    `Manche ${state.round_number} — Phase: ${state.phase}${turnLabel}`;

  document.getElementById('my-name').textContent = me.display_name;
  document.getElementById('my-blood').textContent = me.blood;
  document.getElementById('my-inv').textContent = me.invocation_points;
  const lockBanner = document.getElementById('inv-lock-banner');
  if (lockBanner) {
    lockBanner.textContent = me.invocation_points >= 15 ? '— Rituels terminés' : '';
  }

  const grim = catalog?.grimoires?.[me.grimoire_id];
  document.getElementById('my-grimoire').textContent = grim
    ? `Grimoire: ${grim.name} (${triggerText(grim.trigger)})`
    : '';

  const armyEl = document.getElementById('my-army');
  armyEl.innerHTML = '';
  me.army.forEach(m => {
    const card = catalog?.monsters?.[m.card_id];
    const div = document.createElement('div');
    div.className = `monster-card ${cardClass(card?.archetype)} ${selectedMonsters.has(m.instance_id) ? 'selected' : ''}`;
    div.innerHTML = renderCard(card);
    div.onclick = () => {
      if (state.phase !== 'ritualOrSkip' || !isMyTurn()) return;
      if (selectedMonsters.has(m.instance_id)) selectedMonsters.delete(m.instance_id);
      else selectedMonsters.add(m.instance_id);
      render();
    };
    armyEl.appendChild(div);
  });

  const invEl = document.getElementById('my-invocations');
  invEl.innerHTML = me.invocations.map(i => {
    const c = catalog?.invocations?.[i.card_id];
    const summary = invocationSummary(c);
    return `<div class="inv-card"><strong>${c?.name || i.card_id}</strong> (${i.invocation_cost} pts)<br><span class="muted">${summary}</span></div>`;
  }).join('') || '<span class="muted">Aucune</span>';

  const pitEl = document.getElementById('pit');
  pitEl.innerHTML = '';
  state.pit.forEach((cardId, idx) => {
    const card = catalog?.monsters?.[cardId];
    const div = document.createElement('div');
    div.className = `pit-card ${cardClass(card?.archetype)} ${selectedPit === idx ? 'selected' : ''}`;
    div.innerHTML = renderCard(card);
    div.onclick = () => {
      if (state.phase !== 'recruitOrSkip' || !isMyTurn()) return;
      selectedPit = idx;
      render();
    };
    pitEl.appendChild(div);
  });

  const oppEl = document.getElementById('opponents');
  oppEl.innerHTML = state.players.filter(p => String(p.player_id) !== String(myPlayerId)).map(p => `
    <div class="player-panel ${String(p.player_id) === String(state.current_player_id) ? 'active' : ''}">
      <strong>${p.display_name}</strong> — Sang: ${p.blood} | Inv: ${p.invocation_points}/15
      <br><span class="muted">${p.army.length} monstres, ${p.invocations.length} invocations</span>
    </div>
  `).join('');

  const logEl = document.getElementById('log');
  logEl.innerHTML = (state.log || []).slice().reverse().map(e =>
    `<div class="log-entry">[${e.kind || 'info'}] ${e.message}</div>`
  ).join('');

  if (me.turn_dice_roll) {
    document.getElementById('dice-result').textContent =
      `Dernier lancer: ${me.turn_dice_roll[0]}+${me.turn_dice_roll[1]}=${me.turn_dice_sum}`;
  } else {
    document.getElementById('dice-result').textContent = '';
  }

  renderActions();
  renderRitualSelect();

  if (state.finished) {
    const winner = state.players.find(p => String(p.player_id) === String(state.winner_id));
    document.getElementById('victory-overlay').classList.remove('hidden');
    document.getElementById('victory-text').textContent =
      winner ? `Victoire de ${winner.display_name} !` : 'Partie terminée';
  }
}

function renderActions() {
  const el = document.getElementById('actions');
  el.innerHTML = '';

  if (!isMyTurn()) {
    el.innerHTML = `<p class="muted">En attente — c'est au tour de <strong>${currentPlayerName()}</strong></p>`;
    return;
  }

  const L = myLegal();

  const addBtn = (label, action, enabled = true) => {
    const b = document.createElement('button');
    b.textContent = label;
    b.disabled = !enabled;
    b.onclick = () => gameSocket.dispatch(action);
    el.appendChild(b);
  };

  if (state.phase === 'rollDice') {
    addBtn('Lancer les dés', { type: 'rollDice' }, !!L.can_roll_dice);
  } else if (state.phase === 'recruitOrSkip') {
    addBtn('Recruter sélection', { type: 'recruit', pit_index: selectedPit },
      Array.isArray(L.can_recruit) && L.can_recruit.includes(selectedPit));
    addBtn('Passer recrutement', { type: 'recruitOrSkip' }, !!L.can_skip_recruit);
  } else if (state.phase === 'ritualOrSkip') {
    addBtn('Passer rituel', { type: 'ritualOrSkip' }, !!L.can_skip_ritual);
  } else if (state.phase === 'endTurn') {
    addBtn('Fin de tour', { type: 'endTurn' }, !!L.can_end_turn);
  }
}

function renderRitualSelect() {
  const sel = document.getElementById('ritual-select');
  const emptyEl = document.getElementById('ritual-empty');
  const helpEl = document.getElementById('ritual-help');
  const errEl = document.getElementById('ritual-error');
  const btn = document.getElementById('btn-ritual');
  const L = myLegal();
  const ritualOptions = getRitualOptionsFromLegal(L);
  const prev = sel.value;

  const showRitualUi = isMyTurn() && state.phase === 'ritualOrSkip';
  const hasOptions = ritualOptions.length > 0;

  sel.classList.toggle('hidden', showRitualUi && !hasOptions);
  if (emptyEl) {
    emptyEl.classList.toggle('hidden', !showRitualUi || hasOptions);
  }
  if (btn) btn.classList.toggle('hidden', showRitualUi && !hasOptions);

  sel.innerHTML = '<option value="">— Choisir —</option>';
  ritualOptions.forEach(opt => {
    const option = document.createElement('option');
    option.value = opt.id;
    const recipe = opt.recipe_text ? `[${opt.recipe_text}] ` : '';
    option.textContent = `${recipe}${opt.name} — ${opt.invocation_cost} pts`;
    sel.appendChild(option);
  });
  if ([...sel.options].some(o => o.value === prev)) sel.value = prev;

  const selected = findRitualOption(ritualOptions, sel.value);
  const inv = catalog?.invocations?.[sel.value];
  if (helpEl) {
    if (selected) {
      const recipeText = selected.recipe_text || inv?.recipe_text || '';
      const reqText = (inv?.requirements || [])
        .map(r => `${r.count}× ${archetypeLabel(r.archetype)}`)
        .join(' + ');
      const extra = (inv?.ritual_cost || 0) - (inv?.requirements || []).reduce((s, r) => s + r.count, 0);
      const freePart = extra > 0 ? ` + ${extra} libre(s)` : '';
      const sacrifice = inv?.ritual_cost
        ? `Sacrifier ${inv.ritual_cost} monstre(s)${reqText ? ` : ${reqText}${freePart}` : ''}. `
        : '';
      helpEl.textContent =
        `${recipeText ? `Recette : ${recipeText}. ` : ''}${sacrifice}` +
        (inv ? `Effet : ${invocationSummary(inv)}` : '');
    } else {
      helpEl.textContent = '';
    }
  }

  const monsterIds = [...selectedMonsters];
  const validationError = sel.value ? validateRitualSelection(sel.value, monsterIds) : '';
  if (errEl) {
    if (validationError) {
      errEl.textContent = validationError;
      errEl.classList.remove('hidden');
    } else {
      errEl.textContent = '';
      errEl.classList.add('hidden');
    }
  }

  const canRitual = showRitualUi && sel.value && !validationError;
  btn.disabled = !canRitual;
  btn.onclick = () => {
    const err = validateRitualSelection(sel.value, [...selectedMonsters]);
    if (err) {
      alert(err);
      return;
    }
    gameSocket.dispatch({
      type: 'ritual',
      invocation_id: sel.value,
      monster_instance_ids: [...selectedMonsters],
    });
    selectedMonsters.clear();
  };

  sel.onchange = () => render();
}

function onGameMessage(msg) {
  state = msg.state;
  legal = msg.legal_actions;
  if (msg.catalog) catalog = msg.catalog;
  syncMyPlayerId(msg);
  render();
}

async function init() {
  if (!API.token) {
    location.href = '/index.html';
    return;
  }

  try {
    await API.me();
  } catch {
    location.href = '/index.html';
    return;
  }

  const cached = sessionStorage.getItem('sanguis_game');
  if (cached) {
    const msg = JSON.parse(cached);
    sessionStorage.removeItem('sanguis_game');
    onGameMessage(msg);
  }

  gameSocket.on('GAME_STARTED', onGameMessage);
  gameSocket.on('STATE_UPDATE', onGameMessage);
  gameSocket.on('ERROR', (msg) => alert(msg.message || msg.code));

  gameSocket.connect(() => {
    if (gameSocket.roomCode && gameSocket.sessionId) {
      gameSocket.reconnectToRoom();
    }
  });
}

init();
