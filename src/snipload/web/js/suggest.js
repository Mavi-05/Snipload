// Snipload – Vorschlaege: beliebte Clips anderer Kanaele, deren Stelle im Stream schon gefunden ist.
// Ansehen, mit einem Klick die Stelle aus dem Stream laden oder ausblenden.
import { S, api, t, h, icon, img, clear, go, definePage, toast, modal, Btn, Seg, busy, Empty, compact, clock, fire } from './core.js';
import { openVideo } from './editor.js';

const V = { items: [], updated: '', folder: '', dl: '', tab: 'all', loaded: false, req: 0 };
let root;

export function initSuggest() {
  root = document.getElementById('page-suggestions');
  definePage('suggestions', { show: () => load() });
  // Anzahl offener Vorschlaege fuer den Knopf links – einmal beim Start
  load(true);
}

/** Offene Vorschlaege (weder geladen noch ausgeblendet). */
export function openCount() { return V.items.filter(it => !it.state).length; }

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
  Object.assign(V, { items: res.items || [], updated: res.updated || '', folder: res.folder || '', dl: res.download_folder || '', loaded: true });
  fire('suggestions-count', openCount());
  if (!quiet || S.page === 'suggestions') paint();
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
    if (!it.state) out.get(k).open++;
  }
  return [...out.values()];
}

function paint() {
  if (!root) return;
  const chs = channels();
  const open = V.items.filter(it => !it.state);
  const done = V.items.filter(it => it.state);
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
  clear(root, h('div.wide', head(), dest, tabs, content, upd));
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
  const stateLine = it.state === 'downloaded' ? h('div.sg-state.ok', icon('circle-check'), t('Downloaded'))
    : it.state === 'dismissed' ? h('div.sg-state', icon('x'), t('Hidden')) : null;
  const audioBtn = it.short ? Btn('', { sm: true, kind: 'ghost', icon: 'music', tip: t('Download the Short’s audio'), onclick: e => shortAudio(it, e.currentTarget) }) : null;
  const acts = it.state ? [
    Btn(t('Watch'), { sm: true, kind: 'ghost', icon: 'play', onclick: () => watch(it) }),
    Btn('', { sm: true, kind: 'ghost', icon: 'undo-2', tip: t('Show again'), onclick: () => setState(it, null) }),
    audioBtn,
  ] : [
    Btn(t('Download'), { sm: true, kind: 'primary', icon: 'download', onclick: e => download(it, e.currentTarget) }),
    Btn('', { sm: true, kind: 'ghost', icon: 'play', tip: t('Watch'), onclick: () => watch(it) }),
    audioBtn,
    Btn('', { sm: true, kind: 'ghost', icon: 'x', tip: t('Hide'), onclick: () => setState(it, 'dismissed') }),
  ];
  return h('article.sg-card' + (it.state ? '.gone' : ''), { data: { id: it.id } },
    h('button.thumb.sg-thumb', { type: 'button', onclick: () => watch(it), 'aria-label': t('Watch') },
      img(thumbOf(it)), h('span.sg-play', icon('play')), tags),
    h('div.sg-title', it.title),
    h('div.vcard-meta', [it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null, it.handle ? h('span', it.handle) : null]),
    h('div.vcard-meta', [h('span', it.stream_date ? t('Stream from {date}', { date: day(it.stream_date) }) : t('Stream')),
      h('span', t('at {time}', { time: clock(p0.start) }))]),
    stateLine,
    h('div.sg-acts', acts));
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
