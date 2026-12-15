// Snipload – Vorschlaege: beliebte Clips anderer Kanaele, deren Stelle im Stream schon gefunden ist.
// Ansehen, mit einem Klick die Stelle aus dem Stream laden oder ausblenden.
import { S, api, runTask, t, h, icon, img, clear, go, definePage, toast, modal, Btn, Seg, busy, Empty, compact, clock, fire } from './core.js';
import { openVideo } from './editor.js';

const V = { items: [], updated: '', folder: '', dl: '', tab: 'all', loaded: false, req: 0,
  titles: {},                     // getippte Titel je Vorschlag (bleiben beim Neuzeichnen)
  finish: { mode: 'topaz', ae: true, ae_ready: false, ae_open: false, topaz: false },
  timer: null };
let root;

export function initSuggest() {
  root = document.getElementById('page-suggestions');
  definePage('suggestions', { show: () => load() });
  // Anzahl offener Vorschlaege fuer den Knopf links – einmal beim Start
  load(true);
}

/** Fertig gemacht (Snipload hat das Video gebaut)? */
const isMade = it => !!(it.made && it.made.state === 'done');
/** Laeuft gerade (wartet oder arbeitet)? */
const isBusy = it => !!(it.job && (it.job.state === 'waiting' || it.job.state === 'running'));
const isOpen = it => !it.state && !isMade(it);
const titleOf = it => V.titles[it.id] != null ? V.titles[it.id] : ((it.made && it.made.title) || it.ae_title || it.title);

/** Offene Vorschlaege (weder geladen noch ausgeblendet noch fertig gemacht). */
export function openCount() { return V.items.filter(isOpen).length; }

async function load(quiet) {
  const req = ++V.req;
  if (!quiet && !V.loaded) clear(root, h('div.wide', head(), skeleton()));
  let res;
  try { res = await api('suggestions'); } catch (e) {
    if (req !== V.req || quiet) return;
    clear(root, h('div.wide', head(), Empty(t('The suggestions couldn’t be loaded'), e.message,
      Btn(t('Try again'), { icon: 'refresh-cw', onclick: () => load() }))));
    return;
  }
  if (req !== V.req) return;
  const before = sig();
  Object.assign(V, { items: res.items || [], updated: res.updated || '', folder: res.folder || '', dl: res.download_folder || '', loaded: true });
  if (res.finish) V.finish = res.finish;
  fire('suggestions-count', openCount());
  // Nur Fortschritt geaendert und jemand tippt gerade einen Titel: nicht alles neu zeichnen
  const typing = root && root.contains(document.activeElement) && document.activeElement.tagName === 'INPUT';
  if (!quiet || S.page === 'suggestions') {
    if (quiet && (typing || sig() === before) && root && root.querySelector('.sg-grid')) paintJobs();
    else paint();
  }
  watchJobs();
}

/** Kurzform des Zustands aller Karten (aendert er sich, wird neu gezeichnet). */
function sig() {
  return V.items.map(it => `${it.id}:${it.state || ''}:${it.made ? it.made.state : ''}:${it.job ? it.job.state : ''}`).join('|');
}

/** Solange etwas laeuft (oder gerade fertig wurde und noch nicht eingetragen ist): alle 2 s nachsehen. */
function watchJobs() {
  const pending = it => isBusy(it) || (it.job && it.made && it.made.state === 'queued');
  const busyNow = V.items.some(pending);
  if (busyNow && !V.timer) V.timer = setInterval(() => load(true), 2000);
  if (!busyNow && V.timer) { clearInterval(V.timer); V.timer = null; }
}

/** Nur die Fortschrittsbalken der laufenden Karten auffrischen. */
function paintJobs() {
  for (const it of V.items) {
    const el = root.querySelector(`.sg-card[data-id="${CSS.escape(it.id)}"]`);
    if (!el || !it.job) continue;
    const pct = Math.round((it.job.progress || 0) * 100);
    const fill = el.querySelector('.mm-prog-fill'); if (fill) fill.style.width = pct + '%';
    const lab = el.querySelector('.mm-prog-label'); if (lab) lab.textContent = jobLabel(it.job);
    const pc = el.querySelector('.mm-prog-pct'); if (pc) pc.textContent = pct + ' %';
  }
}

function jobLabel(j) {
  if (!j) return '';
  if (j.state === 'waiting') return t('Waiting …');
  return j.stage || t('Working …');
}

function head() {
  return h('div.page-head',
    h('div.grow', h('h1.page-title', t('Suggestions')),
      h('div.page-sub', t('Popular clips from other channels that you haven’t uploaded yet. Watch them, then download the moment from the stream with one click.'))),
    Btn(t('Refresh'), { kind: 'ghost', icon: 'refresh-cw', onclick: e => busy(e.currentTarget, () => load()) }));
}

function skeleton() {
  return h('div.sg-grid', Array.from({ length: 10 }, () => h('div.sg-card', h('div.thumb.sg-thumb.skel'), h('div.skel.skel-line'), h('div.skel.skel-line.short'))));
}

function channels() {
  const out = new Map();
  for (const it of V.items) {
    const k = it.handle || it.channel || '?';
    if (!out.has(k)) out.set(k, { key: k, label: it.handle || it.channel, open: 0 });
    if (isOpen(it)) out.get(k).open++;
  }
  return [...out.values()];
}

function paint() {
  if (!root) return;
  const chs = channels();
  const open = V.items.filter(isOpen);
  const done = V.items.filter(it => !isOpen(it));
  if (V.tab !== 'all' && V.tab !== 'done' && !chs.some(c => c.key === V.tab)) V.tab = 'all';
  const tabs = h('div.tabs',
    tab('all', t('All'), open.length),
    chs.map(c => tab(c.key, c.label, c.open)),
    done.length ? tab('done', t('Done'), done.length) : null);
  let list;
  if (V.tab === 'done') list = done;
  else if (V.tab === 'all') list = open;
  else list = open.filter(it => (it.handle || it.channel || '?') === V.tab);
  list = list.slice().sort((a, b) => (b.views || 0) - (a.views || 0));
  let content;
  if (!V.items.length) {
    content = Empty(t('No suggestions yet'), t('Claude puts the most popular clips of the channels you follow here. They show up as soon as there are some.'),
      V.folder ? h('div.sg-where', t('Snipload looks for the list here: {folder}', { folder: V.folder })) : null);
  } else if (!list.length) {
    content = Empty(V.tab === 'done' ? t('Nothing downloaded or hidden yet') : t('You’ve gone through all of them'),
      V.tab === 'done' ? null : t('New suggestions show up here when Claude finds more.'));
  } else {
    content = h('div.sg-grid', list.map(card));
  }
  const upd = V.updated ? h('div.sg-upd', t('Updated {when}', { when: when(V.updated) })) : null;
  const dest = V.dl ? h('div.sg-dest', icon('folder'), h('span', t('Clips are saved to {folder}', { folder: V.dl })),
    h('a', { onclick: () => api('open_file', { path: V.dl }).catch(e => toast(e.message, 'error')) }, t('Open the folder'))) : null;
  clear(root, h('div.wide', head(), dest, finishBar(list), tabs, content, upd));
}

/** Leiste oben: alle fertig machen, Topaz/Turbo/Schnell, direkt in After Effects. */
function finishBar(list) {
  if (!V.items.some(it => it.kind === 'clip')) return null;
  const todo = V.tab === 'done' ? [] : list.filter(it => it.kind === 'clip' && isOpen(it) && !isBusy(it) && !it.uploaded);
  const f = V.finish;
  const setMode = async mode => {
    try { const r = await api('suggestion_settings', { mode }); f.mode = r.mode; } catch (e) { toast(e.message, 'error'); }
  };
  const aeOn = f.ae !== false;
  const aeChip = Btn(t('Straight into After Effects'), { sm: true, kind: 'ghost', icon: aeOn ? 'circle-check' : 'square', class: 'mm-aeauto' + (aeOn ? ' on' : ''),
    tip: t('On: each finished cut goes into your After Effects template with its title and is rendered into your Videos folder. Off: it only opens there, so you can add subtitles first.'),
    onclick: async () => {
      try { const r = await api('suggestion_settings', { ae: !aeOn }); f.ae = r.ae; paint(); } catch (e) { toast(e.message, 'error'); }
    } });
  const hint = !f.ae_ready ? t('After Effects wasn’t found – the finished cuts land in “Auto Clips”.')
    : f.ae_open ? t('After Effects is open – every cut gets its title there.')
    : t('Open After Effects with your project (and the bridge) – otherwise the cuts wait in “Auto Clips”.');
  return h('div.sg-finish',
    h('div.sg-finish-row',
      Btn(todo.length ? t('Make all ({n})', { n: todo.length }) : t('Make all'), { kind: 'primary', sm: true, icon: 'clapperboard', disabled: !todo.length,
        tip: t('Makes every clip in this list into a finished Short, one after another in the background – your facecam on top, the meme below, cut like the original, upscaled and titled in After Effects.'),
        onclick: e => busy(e.currentTarget, () => make(todo)) }),
      Seg([['topaz', t('Topaz'), 'sparkles', t('Facecam upscaled with Topaz (Iris 3, x2) on half the graphics card – the PC stays usable. About 10 minutes per clip.')],
        ['turbo', t('Topaz Turbo'), 'zap', t('Topaz on the whole graphics card – about twice as fast, but the PC gets slow. Good for overnight.')],
        ['fast', t('Fast'), 'gauge', t('Without Topaz: ready in 1–2 minutes, the facecam looks softer.')]], f.mode || 'topaz', setMode),
      aeChip),
    h('div.sg-finish-hint', hint));
}

function tab(key, label, n) {
  return h('button', { type: 'button', class: key === V.tab ? 'on' : '', onclick: () => { V.tab = key; paint(); } },
    label, n ? h('span.sg-n', String(n)) : null);
}

function when(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  try { return new Intl.DateTimeFormat(S.lang, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }).format(d); }
  catch (_) { return iso; }
}
function day(iso) {
  if (!iso) return '';
  const d = new Date(iso + 'T12:00:00');
  if (isNaN(d)) return iso;
  try { return new Intl.DateTimeFormat(S.lang, { day: 'numeric', month: 'short', year: 'numeric' }).format(d); }
  catch (_) { return iso; }
}
const length = it => it.parts.reduce((a, p) => a + (p.end - p.start), 0);
const thumbOf = it => it.short ? `https://i.ytimg.com/vi/${it.short}/hqdefault.jpg` : `https://i.ytimg.com/vi/${it.stream}/hqdefault.jpg`;
const streamUrl = it => `https://www.youtube.com/watch?v=${it.stream}`;

function card(it) {
  const p0 = it.parts[0];
  const tags = [h('span.tag.br', clock(length(it)))];
  if (it.parts.length > 1) tags.push(h('span.tag.tl', t('{n} parts', { n: it.parts.length })));
  else if (it.confidence !== 'sure') tags.push(h('span.tag.tl.sg-unsure', t('Check the moment')));
  const clip = it.kind === 'clip';
  const m = it.made;
  let stateLine = it.state === 'downloaded' ? h('div.sg-state.ok', icon('circle-check'), t('Downloaded'))
    : it.state === 'dismissed' ? h('div.sg-state', icon('x'), t('Hidden')) : null;
  if (isBusy(it)) stateLine = jobBox(it);
  else if (m && m.state === 'done') stateLine = madeLine(it);
  else if (m && (m.state === 'failed' || m.state === 'cancelled')) {
    stateLine = h('div.sg-state.sg-bad', icon('triangle-alert'), m.state === 'cancelled' ? t('Stopped') : t('Didn’t work: {error}', { error: m.error || '?' }));
  }
  const audioBtn = it.short ? Btn('', { sm: true, kind: 'ghost', icon: 'music', tip: t('Download the Short’s audio'), onclick: e => shortAudio(it, e.currentTarget) }) : null;
  const makeBtn = clip && !isBusy(it) ? Btn(isMade(it) || (m && m.state !== 'queued') ? t('Make it again') : t('Make it'),
    { sm: true, kind: isMade(it) || it.uploaded ? 'ghost' : 'primary', icon: 'clapperboard',
      tip: t('Facecam on top, meme below, cut like the original Short, upscaled – then your After Effects template with this title.'),
      onclick: e => busy(e.currentTarget, () => make([it])) }) : null;
  const acts = it.state || isMade(it) ? [
    makeBtn,
    Btn(isMade(it) ? '' : t('Watch'), { sm: true, kind: 'ghost', icon: 'play', tip: t('Watch'), onclick: () => watch(it) }),
    it.state ? Btn('', { sm: true, kind: 'ghost', icon: 'undo-2', tip: t('Show again'), onclick: () => setState(it, null) }) : null,
    audioBtn,
  ] : [
    makeBtn,
    Btn(clip ? '' : t('Download'), { sm: true, kind: clip ? 'ghost' : 'primary', icon: 'download', tip: t('Download'), onclick: e => download(it, e.currentTarget) }),
    Btn('', { sm: true, kind: 'ghost', icon: 'play', tip: t('Watch'), onclick: () => watch(it) }),
    audioBtn,
    Btn('', { sm: true, kind: 'ghost', icon: 'x', tip: t('Hide'), onclick: () => setState(it, 'dismissed') }),
  ];
  const titleBox = clip && !isBusy(it) ? h('input.field.sg-ttl', { value: titleOf(it), spellcheck: false, placeholder: t('Title'),
    tip: t('Title in After Effects'), oninput: e => { V.titles[it.id] = e.target.value; } }) : null;
  const up = it.uploaded ? h('div.sg-up', icon('circle-check'), t('Already on your channel: {title}', { title: it.uploaded })) : null;
  return h('article.sg-card' + (it.state || isMade(it) ? '.gone' : ''), { data: { id: it.id } },
    h('button.thumb.sg-thumb', { type: 'button', onclick: () => watch(it), 'aria-label': t('Watch') },
      img(thumbOf(it)), h('span.sg-play', icon('play')), tags),
    h('div.sg-title', it.title),
    h('div.vcard-meta', [it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null, it.handle ? h('span', it.handle) : null]),
    h('div.vcard-meta', [h('span', it.stream_date ? t('Stream from {date}', { date: day(it.stream_date) }) : t('Stream')),
      h('span', t('at {time}', { time: clock(p0.start) }))]),
    up,
    titleBox,
    stateLine,
    h('div.sg-acts', acts));
}

function jobBox(it) {
  const j = it.job;
  const pct = Math.round((j.progress || 0) * 100);
  return h('div.mm-prog',
    h('div.mm-prog-bar', h('div.mm-prog-fill', { style: { width: pct + '%' } })),
    h('div.mm-prog-row', h('span.mm-prog-label', jobLabel(j)), h('span.mm-prog-pct', pct + ' %'),
      h('a', { onclick: () => stop(it) }, t('Stop'))));
}

function madeLine(it) {
  const m = it.made;
  const file = m.final_url ? m.final : m.file_url ? m.file : null;
  const url = m.final_url || m.file_url;
  const label = m.final ? t('Finished') : m.opened ? t('Opened in After Effects') : t('Cut is ready');
  return h('div.sg-made',
    h('div.sg-state.ok', icon('circle-check'), label),
    !m.final && m.ae_error ? h('div.sg-made-note', m.ae_error) : null,
    h('div.sg-made-acts',
      url ? h('a', { onclick: () => playFile(url, m.title) }, icon('play'), t('Play')) : null,
      file ? h('a', { onclick: () => api('reveal', { path: file }).catch(e => toast(e.message, 'error')) }, icon('folder'), t('Show in folder')) : null,
      !m.final && m.file && !m.file_gone ? h('a', { onclick: e => toAe(it, e.currentTarget) }, icon('send'), h('span', t('Send to After Effects'))) : null));
}

function playFile(url, title) {
  modal({ title: title || '', cls: 'sg-modal sg-vid', body: h('video.sg-video', { src: url, controls: true, autoplay: true, playsinline: true }) });
}

/** Schnitt ist fertig, After Effects war zu: jetzt mit Titel in die Vorlage (rendern). */
async function toAe(it, el) {
  const title = (titleOf(it) || '').trim();
  const lab = el && el.querySelector('span');
  const old = lab ? lab.textContent : '';
  try {
    await runTask('suggestion_ae', { id: it.id, title, render: V.finish.ae !== false }, d => { if (lab && d.label) lab.textContent = d.label; });
    await load(true);
    paint();
  } catch (e) {
    if (lab) lab.textContent = old;
    toast(e.message, 'error');
  }
}

async function make(list) {
  if (!list.length) return;
  const titles = {};
  for (const it of list) titles[it.id] = (titleOf(it) || '').trim();
  try {
    const res = await api('suggestion_finish', { ids: list.map(it => it.id), titles, mode: V.finish.mode });
    const n = (res.started || []).length;
    if (n) toast(n > 1 ? t('Making {n} videos – one after another in the background.', { n }) : t('Making “{title}” …', { title: titles[res.started[0]] || '' }), 'info',
      { action: { label: t('Show'), fn: () => go('exports') } });
    else toast(t('Already running.'), 'info');
    await load(true);
    paint();
  } catch (e) { toast(e.message, 'error'); }
}

async function stop(it) {
  try { await api('suggestion_stop', { id: it.id }); await load(true); paint(); } catch (e) { toast(e.message, 'error'); }
}

async function download(it, btn) {
  await busy(btn, async () => {
    try {
      const res = await api('suggestion_download', { id: it.id });
      it.state = 'downloaded';
      const n = (res.jobs || []).length;
      toast(n > 1 ? t('Downloading {n} parts of “{title}”', { n, title: it.title }) : t('Downloading “{title}”', { title: it.title }), 'info',
        { action: { label: t('Show'), fn: () => go('exports') } });
      fire('suggestions-count', openCount());
      if (S.page === 'suggestions') paint();
    } catch (e) { toast(e.message, 'error'); }
  });
}

/** Ton des Original-Shorts laden (wenn im Stream-VOD die Musik stummgeschaltet ist). */
async function shortAudio(it, btn) {
  const run = async () => {
    try {
      await api('suggestion_short_audio', { id: it.id });
      toast(t('Downloading the audio of “{title}”', { title: it.title }), 'info', { action: { label: t('Show'), fn: () => go('exports') } });
    } catch (e) { toast(e.message, 'error'); }
  };
  if (btn) await busy(btn, run); else await run();
}

async function setState(it, state) {
  try {
    await api('suggestion_state', { id: it.id, state });
    it.state = state;
    fire('suggestions-count', openCount());
    paint();
  } catch (e) { toast(e.message, 'error'); }
}

function watch(it) {
  let k = 0;
  const frame = h('div.sg-player');
  const partSeg = it.parts.length > 1 ? h('div.sg-parts', Seg(it.parts.map((p, i) => [i, t('Part {i}', { i: i + 1 })]), 0, i => { k = i; play(); })) : null;
  const play = () => {
    const p = it.parts[k];
    const q = new URLSearchParams({ start: String(Math.floor(p.start)), end: String(Math.ceil(p.end)), autoplay: '1', rel: '0', modestbranding: '1', playsinline: '1', iv_load_policy: '3', origin: location.origin });
    clear(frame, h('iframe', { src: `https://www.youtube.com/embed/${it.stream}?${q}`, allow: 'autoplay; encrypted-media; picture-in-picture', allowFullscreen: true, referrerPolicy: 'strict-origin-when-cross-origin', title: it.title }));
  };
  const p0 = it.parts[k];
  const info = h('div.sg-info',
    h('div.vcard-meta', [it.handle ? h('span', it.handle) : null, it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null,
      it.stream_date ? h('span', t('Stream from {date}', { date: day(it.stream_date) })) : null,
      h('span', it.parts.map(p => clock(p.start) + '–' + clock(p.end)).join(', '))]),
    it.note ? h('div.sg-note', it.note) : null,
    h('div.sg-links',
      it.short ? h('a', { onclick: () => api('open_url', { url: `https://www.youtube.com/shorts/${it.short}` }) }, icon('external-link'), t('Original Short')) : null,
      h('a', { onclick: () => { m.close(); openVideo(streamUrl(it), { a: p0.start, b: it.parts[it.parts.length - 1].end }); } }, icon('scissors'), t('Open in the editor'))));
  const audio = it.short ? Btn(t('Short audio'), { kind: 'ghost', icon: 'music', tip: t('Download the Short’s audio'), onclick: e => shortAudio(it, e.currentTarget) }) : null;
  const foot = it.state ? [audio, Btn(t('Show again'), { kind: 'ghost', icon: 'undo-2', onclick: () => { m.close(); setState(it, null); } })] : [
    audio,
    Btn(t('Hide'), { kind: 'ghost', icon: 'x', onclick: () => { m.close(); setState(it, 'dismissed'); } }),
    Btn(t('Download'), { kind: 'primary', icon: 'download', onclick: e => download(it, e.currentTarget).then(() => { if (it.state) m.close(); }) }),
  ];
  const m = modal({ title: it.title, cls: 'wide sg-modal', body: [partSeg, frame, info], foot });
  play();
}

export { load as loadSuggestions };
