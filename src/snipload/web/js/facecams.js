// Snipload – Facecams: zu einem Meme die passende Reaktion aus der eigenen Facecam-Sammlung finden.
// Meme reinziehen oder waehlen -> Snipload hoert und schaut es an (Knall, Hoehepunkt, ruhig, Musik, Dateiname)
// -> die besten Facecams mit Einsatzzeit, Vorschau uebereinander wie ein Short, an Premiere senden oder Ordner zeigen.
import { S, api, on, runTask, t, h, icon, img, clear, definePage, go, toast, modal, Btn, busy, Note, clock, typing, topModal } from './core.js';

// Gefuehle: Name in der Oberflaeche (englisch, wird uebersetzt) und wofuer sie passen
const CATS = [
  ['schreck', 'Scare', 'For jumpscares and horror memes'],
  ['schrei', 'Scream', 'For loud hype moments'],
  ['schock', 'Shock', 'For “WHAT?!” moments'],
  ['fassungslos', 'Disbelief', 'For “I can’t believe it”'],
  ['staunen', 'Amazed', 'For crazy builds, tricks and skills'],
  ['lachen', 'Laughing', 'For funny memes'],
  ['grinsen', 'Grinning', 'For slightly funny or cheeky ones'],
  ['cringe', 'Cringe', 'For weird or awkward memes'],
  ['verwirrt', 'Confused', 'For “huh?” moments'],
  ['nervoes', 'Nervous', 'For tension right before something happens'],
  ['traurig', 'Sad', 'For sad or emotional clips'],
  ['aww', 'Aww', 'For cute and wholesome clips'],
  ['muede', 'Tired', 'For boring memes'],
  ['nachdenklich', 'Thinking', 'For puzzles, tricks, “how does that work?”'],
  ['zuschauen', 'Watching', 'As a calm face while watching'],
  ['chillen', 'Chilling', 'For relaxed, smug moments'],
];
const CAT_LABEL = Object.fromEntries(CATS.map(([k, l]) => [k, l]));
const CAT_HINT = Object.fromEntries(CATS.map(([k, , hnt]) => [k, hnt]));
const MOMENT = new Set(['schreck', 'schrei', 'schock', 'fassungslos', 'staunen', 'lachen', 'grinsen', 'cringe', 'verwirrt']);
const LOOP = new Set(['traurig', 'aww', 'zuschauen', 'nachdenklich', 'muede', 'chillen']);
const REASONS = {
  bang_quiet: 'Loud bang at {time} after a quiet part – like a jumpscare',
  bang: 'Loud bang at {time}',
  flash: 'The picture flashes at {time}',
  buildup: 'It builds up before the bang – a nervous face fits before it',
  dark: 'Dark picture',
  music: 'Steady music – more something to marvel at',
  cuts: 'Lots of fast cuts – more on the funny side',
  calm: 'Calm and slow – more sad or sweet',
  silent: 'The meme has no sound',
  peak: 'No bang – the loudest moment is at {time}',
  word: 'The file name says “{word}”',
};
const SOUND = { 'fast nur er': 'Sound: mostly the voice', 'etwas Hintergrund': 'Sound: some background', 'viel Hintergrund': 'Sound: lots of background', stumm: 'No sound' };

/** 0:07.4 - Minuten:Sekunden mit Zehnteln (fuer Einsatzzeiten) */
const tt = sec => { const d = Math.max(0, Math.round((sec || 0) * 10)); const s = Math.floor(d / 10); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}.${d % 10}`; };

const V = { lib: null, meme: null, ranked: [], sug: [], past: [], sel: null, tab: 'all', job: null, progress: 0, label: '', premiere: null, mute: { meme: false, cam: false }, autoMuted: false, warmed: false };
let root, P = null;

export function initFacecams() {
  root = document.getElementById('page-facecams');
  definePage('facecams', { show: () => { loadLib(); warm(); }, hide: () => stop() });
  on('meme_drop', d => { if (d && d.path) { go('facecams'); analyze(d.path); } });
  document.addEventListener('keydown', e => {
    if (S.page !== 'facecams' || typing(e) || topModal() || !P) return;
    if (e.code === 'Space') { e.preventDefault(); toggle(); }
  });
}

async function loadLib() {
  if (!root.firstChild) clear(root, h('div.wide', head()));
  try { V.lib = await api('facecams'); } catch (e) { V.lib = { found: false, items: [], looked: [], error: e.message }; }
  if (V.premiere == null) {
    api('editors').then(r => { V.premiere = (r.editors || []).find(x => x.kind === 'premiere') || false; if (S.page === 'facecams') paintSide(); }).catch(() => { V.premiere = false; });
  }
  paint();
}

const byId = () => Object.fromEntries([...(V.lib ? V.lib.items : []), ...(V.past || [])].map(it => [it.id, it]));

/** Fingerabdruecke deiner fertigen Shorts schon mal vorbereiten (einmal je Start). */
function warm() {
  if (V.warmed) return;
  V.warmed = true;
  api('pastshorts_warm').catch(() => { V.warmed = false; });
}

/** Wann die Facecam im Meme beginnt (at) und ab welcher Stelle im Clip (from). */
function place(item, meme) {
  if (item.cat === 'nervoes' && meme.moment_kind === 'bang') return { at: Math.max(0, meme.moment - item.dur), from: Math.max(0, item.dur - meme.moment) };
  if (MOMENT.has(item.cat) && item.peak != null) {
    const target = Math.min(meme.duration, meme.moment + 0.25);
    const start = target - item.peak;
    return start >= 0 ? { at: start, from: 0 } : { at: 0, from: -start };
  }
  return { at: 0, from: 0 };
}

// ------------------------------------------------------------------ Aufbau
function head() {
  return h('div.page-head',
    h('div.grow', h('h1.page-title', t('Facecams')),
      h('div.page-sub', t('Drop in a meme – Snipload picks the matching reaction from your facecam collection and lines it up with the right moment.'))),
    V.meme ? Btn(t('Choose a meme'), { kind: 'ghost', icon: 'upload', onclick: e => pick(e.currentTarget) }) : null);
}

function paint() {
  if (!root) return;
  stop();
  P = null;
  const lib = V.lib || { items: [] };
  const parts = [head()];
  if (V.lib && !lib.found) {
    parts.push(Note('warn', h('div', t('No facecam collection found yet.')),
      h('div.ff-small', t('Snipload looks for a folder “Facecams” with a file “_index.json” here:')),
      h('ul.ff-looked', (lib.looked || []).slice(0, 5).map(p => h('li', p))),
      Btn(t('Choose folder'), { sm: true, icon: 'folder-open', onclick: e => chooseFolder(e.currentTarget) })));
  }
  if (V.job) parts.push(progressView());
  else if (V.meme) parts.push(h('div.ff-work', stageView(), h('aside.ff-side#ff-side')));
  else parts.push(dropView());
  parts.push(libView());
  clear(root, h('div.wide.ff', parts));
  if (V.meme && !V.job) { paintSide(); select(V.sel || (V.sug[0] && V.sug[0].id), true); }
}

function dropView() {
  const zone = h('div.ff-drop', { onclick: e => { if (!e.target.closest('button')) pick(); } },
    h('div.ff-drop-ic', icon('scan-face')),
    h('div.ff-drop-title', t('Drop a meme here')),
    h('div.ff-drop-text', t('Snipload listens for loud bangs and the highlight, looks at the picture and reads the file name – then it suggests the best reactions from your collection.')),
    Btn(t('Choose a meme'), { kind: 'primary', icon: 'upload', onclick: e => pick(e.currentTarget) }));
  return zone;
}

function progressView() {
  return h('div.ff-drop.busy', h('span.spin.lg'),
    h('div.ff-drop-title', V.label || t('Looking at the meme …')),
    h('div.ff-bar', h('i', { style: { width: Math.round((V.progress || 0) * 100) + '%' } })));
}

// ------------------------------------------------------------------ Meme waehlen und untersuchen
async function pick(btn) {
  const run = async () => {
    const path = await api('meme_pick').catch(e => { toast(e.message, 'error'); return null; });
    if (path) analyze(path);
  };
  if (btn) await busy(btn, run); else await run();
}

async function chooseFolder(btn) {
  await busy(btn, async () => {
    try { const lib = await api('facecams_folder'); if (lib) { V.lib = lib; paint(); } }
    catch (e) { toast(e.message, 'error'); }
  });
}

async function analyze(path) {
  if (V.job) return;
  V.job = { path };
  V.progress = 0.02;
  V.label = t('Looking at the meme …');
  if (!V.lib) { try { V.lib = await api('facecams'); } catch (_) { /* egal */ } }
  if (S.page === 'facecams') paint();
  try {
    const res = await runTask('meme_analyze', { path }, d => {
      V.progress = d.progress || 0; V.label = d.label || V.label;
      const bar = root.querySelector('.ff-bar i');
      if (bar) bar.style.width = Math.round(V.progress * 100) + '%';
      const lab = root.querySelector('.ff-drop.busy .ff-drop-title');
      if (lab) lab.textContent = V.label;
    });
    V.meme = res.meme; V.ranked = res.ranked || []; V.sug = res.suggestions || []; V.past = res.past || [];
    try { V.lib = await api('facecams'); } catch (_) { /* alte Liste behalten */ }
    V.sel = V.sug[0] ? V.sug[0].id : null;
    if (!V.sug.length) toast(t('No matching facecam found – is your collection empty?'), 'warn');
  } catch (e) {
    toast(e.message, 'error');
  } finally {
    V.job = null;
    if (S.page === 'facecams') paint();
  }
}

// ------------------------------------------------------------------ Vorschau: Facecam oben, Meme unten (wie ein Short)
function stageView() {
  const m = V.meme;
  const cam = h('video.ff-cam.ff-main', { preload: 'auto', playsInline: true, muted: V.mute.cam });
  const lead = h('video.ff-cam.ff-lead', { preload: 'auto', playsInline: true, muted: V.mute.cam });
  const meme = h('video.ff-meme', { src: m.url, preload: 'auto', playsInline: true, muted: V.mute.meme });
  const frame = h('div.ff-frame', { onclick: () => toggle() }, h('div.ff-camwrap', lead, cam), h('div.ff-memewrap', meme),
    h('div.ff-bigplay', icon('play')));
  const playBtn = Btn('', { icon: 'play', kind: 'ghost', tip: t('Play / pause (space)'), onclick: () => toggle() });
  const time = h('span.ff-time', '0:00 / ' + clock(m.duration));
  const bar = scrubBar(m);
  const camSnd = Btn(t('Facecam sound'), { sm: true, kind: 'ghost', icon: V.mute.cam ? 'volume-x' : 'volume-2', onclick: () => setMute('cam') });
  const memeSnd = Btn(t('Meme sound'), { sm: true, kind: 'ghost', icon: V.mute.meme ? 'volume-x' : 'volume-2', onclick: () => setMute('meme') });
  const reasons = (m.reasons || []).map(([k, vars]) => h('li', t(REASONS[k] || k, vars)));
  const top = V.ranked.slice(0, 3).filter(r => r.score > 0.4);
  P = { meme, cam, lead, frame, playBtn, time, bar, memeSnd, camSnd, item: null, leadInfo: null, place: { at: 0, from: 0 }, raf: 0 };
  meme.addEventListener('ended', () => { if (P) { P.cam.pause(); P.lead.pause(); } paintPlay(); });
  meme.addEventListener('pause', () => paintPlay());
  meme.addEventListener('play', () => { paintPlay(); loop(); });
  meme.addEventListener('loadedmetadata', () => syncNow());
  cam.addEventListener('loadeddata', () => syncNow());
  lead.addEventListener('loadeddata', () => syncNow());
  return h('section.ff-stage',
    h('div.ff-memename', icon('file-video'), h('span', m.name)),
    frame,
    h('div.ff-ctl', playBtn, time, h('div.grow'), memeSnd, camSnd),
    bar,
    h('div.ff-found',
      h('div.ff-found-title', t('What Snipload noticed')),
      reasons.length ? h('ul.ff-reasons', reasons) : h('div.ff-small', t('Nothing special – a calm reaction fits best.')),
      top.length ? h('div.ff-moods', top.map(r => h('span.ff-mood', t(CAT_LABEL[r.cat] || r.cat)))) : null));
}

function scrubBar(m) {
  const W = 1000, H = 40;
  const pts = (m.curve || []).map((v, i, a) => `${(i / Math.max(1, a.length - 1)) * W},${H - 2 - v * (H - 6)}`).join(' ');
  const svg = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><polyline points="${pts}" /></svg>`;
  const marks = (m.bangs || []).map(b => h('i.ff-bang', { style: { left: (b.t / m.duration * 100) + '%' }, tip: t('Loud bang at {time}', { time: tt(b.t) }) }));
  const seg = h('i.ff-seg');
  const head = h('i.ff-head');
  const el = h('div.ff-scrub', { html: svg }, ...marks, seg, head);
  const seek = e => {
    const r = el.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    if (P) { P.meme.currentTime = x * (P.meme.duration || m.duration); syncNow(); }
  };
  el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); seek(e); el.onpointermove = seek; });
  el.addEventListener('pointerup', () => { el.onpointermove = null; });
  return el;
}

function setMute(which) {
  V.mute[which] = !V.mute[which];
  if (which === 'meme') V.autoMuted = false;
  paintMute();
}

function paintMute() {
  if (!P) return;
  P.lead.muted = V.mute.cam;
  for (const which of ['meme', 'cam']) {
    P[which].muted = V.mute[which];
    const btn = which === 'meme' ? P.memeSnd : P.camSnd;
    const ic = btn && btn.querySelector('svg.i');
    if (ic) ic.replaceWith(icon(V.mute[which] ? 'volume-x' : 'volume-2'));
  }
}

function toggle() {
  if (!P) return;
  if (P.meme.paused) {
    if (P.meme.ended || P.meme.currentTime >= (P.meme.duration || 0) - 0.05) P.meme.currentTime = 0;
    P.meme.play().catch(() => {});
  } else { P.meme.pause(); P.cam.pause(); P.lead.pause(); }
}

function paintPlay() {
  if (!P) return;
  const playing = !P.meme.paused;
  const ic = P.playBtn.querySelector('svg.i');
  if (ic) ic.replaceWith(icon(playing ? 'pause' : 'play'));
  P.frame.classList.toggle('playing', playing);
}

function loop() {
  if (!P) return;
  cancelAnimationFrame(P.raf);
  syncNow();
  if (!P.meme.paused) P.raf = requestAnimationFrame(loop);
}

/** Facecam an die Meme-Zeit koppeln: ab "at" laeuft sie ab "from" mit, davor steht sie still. */
function syncNow() {
  if (!P) return;
  const m = P.meme, c = P.cam, pl = P.place;
  const tm = m.currentTime || 0;
  const dur = m.duration || V.meme.duration || 1;
  P.time.textContent = clock(tm) + ' / ' + clock(dur);
  const head = P.bar.querySelector('.ff-head');
  if (head) head.style.left = (tm / dur * 100) + '%';
  if (!P.item || !c.src) return;
  syncLead(tm);
  const camDur = c.duration || P.item.dur || 0;
  let want, active = tm >= pl.at;
  if (!active) want = pl.from;
  else {
    want = pl.from + (tm - pl.at);
    if (want >= camDur - 0.05) {
      if (LOOP.has(P.item.cat) && !P.item.past && camDur - pl.from > 1) want = pl.from + ((tm - pl.at) % (camDur - pl.from));
      else { want = Math.max(0, camDur - 0.05); active = false; }
    }
  }
  if (Math.abs((c.currentTime || 0) - want) > 0.25 || !active) { try { if (Math.abs((c.currentTime || 0) - want) > 0.04) c.currentTime = want; } catch (_) { /* noch nicht geladen */ } }
  if (active && !m.paused) { if (c.paused) c.play().catch(() => {}); }
  else if (!c.paused) c.pause();
}

/** Stilles Zuschauen vor der Reaktion: laeuft von 0 bis "until", so dass es genau vor der Reaktion endet. */
function syncLead(tm) {
  const L = P.leadInfo, v = P.lead;
  const leading = !!L && tm < L.until;
  const wrap = P.frame.querySelector('.ff-camwrap');
  if (wrap) wrap.classList.toggle('leading', leading);
  if (!L) return;
  if (!leading) { if (!v.paused) v.pause(); return; }
  const ld = v.duration || L.item.dur || 0;
  let want = L.from + tm;
  if (ld > 0.5 && want >= ld - 0.05) want = want % ld;
  if (Math.abs((v.currentTime || 0) - want) > 0.25) { try { v.currentTime = want; } catch (_) { /* noch nicht geladen */ } }
  if (!P.meme.paused) { if (v.paused) v.play().catch(() => {}); }
  else if (!v.paused) v.pause();
}

function select(id, quiet) {
  if (!P || !V.lib) return;
  const it = byId()[id];
  if (!it) return;
  V.sel = id;
  const fromSug = V.sug.find(s => s.id === id);
  P.item = it;
  P.place = fromSug ? { at: fromSug.at, from: fromSug.from } : place(it, V.meme);
  P.cam.src = it.url;
  const L = fromSug && fromSug.lead ? byId()[fromSug.lead.id] : null;
  P.leadInfo = L ? { item: L, from: fromSug.lead.from, until: fromSug.lead.until } : null;
  if (L) P.lead.src = L.url; else { P.lead.pause(); P.lead.removeAttribute('src'); }
  // Facecam aus deinem Short bringt den ganzen Ton von damals mit (Meme + Reaktion) - dann das Meme stumm
  if (it.past && !V.mute.meme) { V.mute.meme = true; V.autoMuted = true; }
  else if (!it.past && V.autoMuted) { V.mute.meme = false; V.autoMuted = false; }
  paintMute();
  const seg = P.bar.querySelector('.ff-seg');
  if (seg) {
    const d = V.meme.duration || 1;
    const len = LOOP.has(it.cat) && !it.past ? d - P.place.at : Math.max(0.2, it.dur - P.place.from);
    seg.style.left = (P.place.at / d * 100) + '%';
    seg.style.width = (Math.min(d - P.place.at, len) / d * 100) + '%';
    seg.dataset.tip = t('Facecam from {time}', { time: tt(P.place.at) });
  }
  let lseg = P.bar.querySelector('.ff-seg-lead');
  if (P.leadInfo) {
    if (!lseg) { lseg = h('i.ff-seg.ff-seg-lead'); P.bar.append(lseg); }
    const d = V.meme.duration || 1;
    lseg.style.left = '0%';
    lseg.style.width = (Math.min(d, P.leadInfo.until) / d * 100) + '%';
    lseg.dataset.tip = t('Before it: “{name}”', { name: P.leadInfo.item.name });
  } else if (lseg) lseg.remove();
  for (const row of root.querySelectorAll('.ff-row')) row.classList.toggle('on', row.dataset.id === id);
  for (const card of root.querySelectorAll('.ff-card')) card.classList.toggle('on', card.dataset.id === id);
  paintPick();
  if (!quiet) { P.meme.currentTime = Math.max(0, P.place.at - 1.5); syncNow(); P.meme.play().catch(() => {}); }
  else syncNow();
}

// ------------------------------------------------------------------ Vorschlaege rechts
function paintSide() {
  const side = root.querySelector('#ff-side');
  if (!side || !V.meme) return;
  const all = byId();
  const rows = V.sug.filter(s => all[s.id]).map((s, i) => {
    const it = all[s.id];
    return h('button.ff-row', { type: 'button', data: { id: it.id }, class: it.id === V.sel ? 'on' : '', onclick: () => select(it.id) },
      h('div.ff-thumb', it.thumb_url ? img(it.thumb_url) : null, h('span.tag.br', it.dur.toFixed(1) + ' s'),
        it.past ? h('span.tag.tl.ff-best.ff-past', t('From your short')) : (i === 0 ? h('span.tag.tl.ff-best', t('Best match')) : null)),
      h('div.ff-rowtext',
        h('div.ff-rowname', it.past ? t('The facecam from your short') : it.name),
        it.past
          ? h('div.ff-rowmeta', h('span', t('Starts at {time}', { time: tt(s.at) })))
          : h('div.ff-rowmeta', h('span.ff-cat', { data: { cat: it.cat } }, t(CAT_LABEL[it.cat] || it.cat)), h('span.ff-stars', '★'.repeat(it.stars || 0)),
            h('span', s.at > 0.05 ? t('Starts at {time}', { time: tt(s.at) }) : t('Runs from the start'))),
        it.past ? h('div.ff-rowdesc', t('You already used this meme in “{name}” – same facecam, same timing.', { name: it.past.short }))
          : (it.desc ? h('div.ff-rowdesc', it.desc) : null),
        s.lead && all[s.lead.id] ? h('div.ff-rowlead', icon('eye'), t('Before it: “{name}”', { name: all[s.lead.id].name })) : null));
  });
  clear(side,
    h('div.ff-side-title', t('Best matches')),
    rows.length ? h('div.ff-rows', rows) : h('div.ff-small', t('No matching facecam found – is your collection empty?')),
    h('div.ff-pick#ff-pick'));
  paintPick();
}

function paintPick() {
  const box = root.querySelector('#ff-pick');
  if (!box) return;
  const it = byId()[V.sel];
  if (!it) { clear(box); return; }
  const pl = P ? P.place : place(it, V.meme);
  const lead = P && P.leadInfo && V.sel === it.id ? P.leadInfo.item : null;
  clear(box,
    h('div.ff-pick-name', it.past ? t('The facecam from your short') : it.name),
    h('div.ff-pick-meta', (it.past ? [t('From “{name}”', { name: it.past.short }), `${it.w}×${it.h}`]
      : [t(CAT_LABEL[it.cat] || it.cat), t(SOUND[it.sound] || ''), `${it.w}×${it.h}`]).filter(Boolean).join(' · ')),
    it.past ? h('div.ff-pick-says', t('The sound comes from your short (meme + his reaction), so the meme sound is muted here.')) : null,
    h('div.ff-pick-when', icon('clock'), pl.at > 0.05
      ? t('Put the facecam in at {time} of the meme', { time: tt(pl.at) }) + (pl.from > 0.05 ? ' · ' + t('start it at {sec} s', { sec: pl.from.toFixed(1) }) : '')
      : (pl.from > 0.05 ? t('Start the facecam at {sec} s, at the same time as the meme', { sec: pl.from.toFixed(1) }) : t('Let the facecam run from the start of the meme'))),
    it.says ? h('div.ff-pick-says', t('He says: “{text}”', { text: it.says })) : null,
    lead ? h('div.ff-pick-lead', icon('eye'), t('Before it, from the start until {time}: “{name}” (he just watches)', { time: tt(P.leadInfo.until), name: lead.name })) : null,
    h('div.ff-pick-acts',
      V.premiere ? Btn(lead ? t('Send both to Premiere') : t('Send to Premiere'), { sm: true, kind: 'primary', icon: 'send', onclick: e => sendPremiere(it, e.currentTarget, lead) }) : null,
      Btn(lead ? t('Copy both files') : t('Copy file'), { sm: true, kind: V.premiere ? 'ghost' : 'primary', icon: 'copy', tip: t('Then paste it with Ctrl+V in your editor'), onclick: () => copyFile(it, lead) }),
      Btn('', { sm: true, kind: 'ghost', icon: 'folder-open', tip: t('Show in folder'), onclick: () => api('reveal', { path: it.path }).catch(e => toast(e.message, 'error')) })));
}

async function sendPremiere(it, btn, lead) {
  await busy(btn, async () => {
    try { await api('send_to_editor', { editor: V.premiere.id, files: lead ? [lead.path, it.path] : [it.path] }); }
    catch (e) { toast(e.message, 'error'); }
  });
}
async function copyFile(it, lead) {
  try { await api('copy_file', { paths: lead ? [lead.path, it.path] : [it.path] }); toast(t('Copied – paste it with Ctrl+V in your editor.'), 'success'); }
  catch (e) { toast(e.message, 'error'); }
}

// ------------------------------------------------------------------ Sammlung
function libView() {
  const items = V.lib ? V.lib.items : [];
  if (!items.length) return null;
  const counts = {};
  for (const it of items) counts[it.cat] = (counts[it.cat] || 0) + 1;
  const cats = CATS.filter(([k]) => counts[k]);
  if (V.tab !== 'all' && !counts[V.tab]) V.tab = 'all';
  const tab = (key, label, n) => h('button', { type: 'button', class: key === V.tab ? 'on' : '', onclick: () => { V.tab = key; repaintLib(); } },
    label, h('span.sg-n', String(n)));
  const list = items.filter(it => V.tab === 'all' || it.cat === V.tab)
    .sort((a, b) => (CATS.findIndex(c => c[0] === a.cat) - CATS.findIndex(c => c[0] === b.cat)) || (b.stars - a.stars));
  const hint = V.tab !== 'all' && CAT_HINT[V.tab] ? h('div.ff-small.ff-hint', t(CAT_HINT[V.tab])) : null;
  return h('section.ff-lib#ff-lib',
    h('div.ff-lib-head', h('h2.ff-lib-title', t('Your collection')),
      h('span.ff-small', t('{n} reactions', { n: items.length })), h('div.grow'),
      V.lib && V.lib.folder ? h('a.ff-link', { onclick: () => api('open_file', { path: V.lib.folder }).catch(e => toast(e.message, 'error')) }, icon('folder-open'), t('Open the folder')) : null),
    h('div.tabs.ff-tabs', tab('all', t('All'), items.length), cats.map(([k, l]) => tab(k, t(l), counts[k]))),
    hint,
    h('div.ff-grid', list.map(card)));
}

function repaintLib() {
  const old = root.querySelector('#ff-lib');
  const fresh = libView();
  if (old && fresh) old.replaceWith(fresh);
}

function card(it) {
  const thumb = h('div.ff-cthumb', it.thumb_url ? img(it.thumb_url) : null, h('span.tag.br', it.dur.toFixed(1) + ' s'));
  let vid = null;
  thumb.addEventListener('mouseenter', () => {
    if (!vid) { vid = h('video', { src: it.url, muted: true, loop: true, playsInline: true, preload: 'auto' }); thumb.append(vid); }
    vid.currentTime = 0; vid.play().catch(() => {});
  });
  thumb.addEventListener('mouseleave', () => { if (vid) vid.pause(); });
  return h('button.ff-card', { type: 'button', data: { id: it.id }, class: it.id === V.sel ? 'on' : '', onclick: () => { if (V.meme && P) { select(it.id); P.frame.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } else openItem(it); } },
    thumb,
    h('div.ff-cname', it.name),
    h('div.ff-cmeta', h('span.ff-cat', { data: { cat: it.cat } }, t(CAT_LABEL[it.cat] || it.cat)), h('span.ff-stars', '★'.repeat(it.stars || 0))));
}

function openItem(it) {
  const v = h('video.ff-modal-vid', { src: it.url, controls: true, autoplay: true, playsInline: true });
  modal({
    title: it.name, cls: 'wide',
    body: [v, h('div.ff-pick-meta', [t(CAT_LABEL[it.cat] || it.cat), t(SOUND[it.sound] || ''), `${it.w}×${it.h}`, it.dur.toFixed(1) + ' s'].filter(Boolean).join(' · ')),
      it.desc ? h('div.ff-rowdesc', it.desc) : null],
    foot: [
      Btn('', { kind: 'ghost', icon: 'folder-open', tip: t('Show in folder'), onclick: () => api('reveal', { path: it.path }).catch(e => toast(e.message, 'error')) }),
      Btn(t('Copy file'), { kind: 'ghost', icon: 'copy', onclick: () => copyFile(it) }),
      V.premiere ? Btn(t('Send to Premiere'), { kind: 'primary', icon: 'send', onclick: e => sendPremiere(it, e.currentTarget) }) : null,
    ],
  });
}

function stop() {
  if (!P) return;
  cancelAnimationFrame(P.raf);
  try { P.meme.pause(); P.cam.pause(); P.lead.pause(); } catch (_) { /* egal */ }
}
