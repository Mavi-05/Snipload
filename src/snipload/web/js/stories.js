// Snipload – Roblox-Stories: eigene Geschichten im Stil der grossen Story-Shorts. Erzaehler und Figuren spricht
// ElevenLabs (jede Rolle ihre Stimme, Zeit fuer jedes Wort), die Szenen kommen aus Roblox, Untertitel Wort fuer Wort.
import { S, api, runTask, t, h, icon, clear, definePage, toast, Btn, Select, Sec, Row, Note, Empty, busy, mediaUrl, pathText } from './core.js';

const V = { data: null, voices: null, tasks: {}, open: new Set(), cast: new Set(), playing: null };
const CLONE_HELP = 'https://elevenlabs.io/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning';
let root;

export function initStories() {
  root = document.getElementById('page-stories');
  definePage('stories', { show: () => load() });
}

async function load() {
  try { V.data = await api('stories'); } catch (e) {
    clear(root, h('div.wide', head(), Empty(t('The stories couldn’t be loaded'), e.message,
      Btn(t('Try again'), { icon: 'refresh-cw', onclick: () => load() }))));
    return;
  }
  if (V.data.key && !V.voices) loadVoices();
  paint();
}

async function loadVoices(fresh) {
  try {
    V.voices = await api('story_voices', { fresh: !!fresh });
    takeVoices(V.voices);
    ownToast(V.voices);
  } catch (e) { V.voices = { error: e.message, voices: [] }; }
  if (S.page === 'stories') paint();
}

// Antwort mit Stimme der Hauptfigur und den Stories (Figuren mit ihren Stimmen) uebernehmen
function takeVoices(r) {
  if (!V.data || !r) return;
  if (r.main) V.data.main = r.main;
  if (r.stories) V.data.stories = r.stories;
}

// ein neuer eigener Klon im ElevenLabs-Konto spricht ab jetzt die Hauptfigur - einmal Bescheid sagen
function ownToast(r) {
  if (r && r.own_new) toast(t('Your own voice now speaks the main character.'), 'success');
}

function head() {
  return h('div.page-head',
    h('div.grow', h('h1.page-title', t('Roblox Stories')),
      h('div.page-sub', t('Your own stories in the style of the big story shorts – voices from ElevenLabs, scenes filmed in Roblox, captions word by word.'))),
    Btn(t('Open the folder'), { kind: 'ghost', icon: 'folder-open', onclick: () => api('story_open').catch(e => toast(e.message, 'error')) }));
}

// ------------------------------------------------------------------ ElevenLabs
function keyBox() {
  const inp = h('input.field', { type: 'password', placeholder: t('Paste your ElevenLabs API key'), spellcheck: false, autocomplete: 'off', style: { width: '100%' } });
  inp.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') save.click(); });
  const save = Btn(t('Connect'), { icon: 'key-round', onclick: e => busy(e.currentTarget, async () => {
    const key = inp.value.trim();
    if (!key) { inp.focus(); return; }
    try {
      const r = await api('story_key', { key });
      V.data.key = true;
      V.voices = { key: true, voices: r.voices, main: r.main };
      takeVoices(r);
      toast(t('ElevenLabs is connected.'), 'success');
      ownToast(r);
      paint();
    } catch (err) { toast(err.message, 'error'); }
  }) });
  return Sec(t('Voices from ElevenLabs'),
    h('p.hint', { style: { marginBottom: '10px' } },
      t('Snipload uses your ElevenLabs account for the narrator and every character. The key stays on this PC.'), ' ',
      h('a', { onclick: () => api('open_url', { url: 'https://elevenlabs.io/app/settings/api-keys' }) }, t('Where do I find my key?'))),
    h('div.hstack', { style: { gap: '8px' } }, h('div.grow', inp), save));
}

// ------------------------------------------------------------------ Stimmen-Auswahl
function voiceLabel(v, star) {
  return (v.own ? '🎙 ' : v.inf ? '∞ ' : '') + v.name + (star ? ' ★' : '')
    + (v.own ? ` – ${t('your voice')}` : v.desc ? ` – ${v.desc}` : '');
}

// erst die Vorschlaege (der erste = meine Wahl, mit Stern), dann der Rest meiner Sammlung, dann das Konto
function voiceOpts(first, cur) {
  const all = (V.voices && V.voices.voices) || [];
  const byId = new Map(all.map(v => [v.id, v]));
  const top = first.filter((id, i) => first.indexOf(id) === i).map(id => byId.get(id) || { id, name: id });
  const rest = all.filter(v => !first.includes(v.id));
  const opts = [...top.map((v, i) => [v.id, voiceLabel(v, i === 0)]), ...rest.map(v => [v.id, voiceLabel(v)])];
  if (cur && !opts.some(o => o[0] === cur)) opts.push([cur, cur]);
  return opts;
}

// eine Figur: Stimme waehlen, ElevenLabs-Hoerprobe, ihr erster Satz in dieser Stimme
function voiceRow(label, hint, role, sid, cur, first, onPick) {
  const all = (V.voices && V.voices.voices) || [];
  const cv = all.find(v => v.id === cur) || {};
  const canPlay = cur && !(cv.own && !cv.preview);    // eigene Klone haben meist keine Hoerprobe von ElevenLabs
  const play = Btn('', { sm: true, kind: 'ghost', icon: 'play', tip: t('Listen to this voice'),
    onclick: e => busy(e.currentTarget, async () => {
      try { const x = await api('story_preview', { voice: cur }); preview(x.url); } catch (err) { toast(err.message, 'error'); }
    }) });
  const probe = Btn(t('Try it'), { sm: true, kind: 'ghost', icon: 'audio-lines', tip: t("Hear this role's first line in this voice"),
    onclick: e => busy(e.currentTarget, async () => {
      try { const x = await api('story_sample', { role, voice: cur, id: sid }); preview(x.url); } catch (err) { toast(err.message, 'error'); }
    }) });
  return Row(label, h('div.hstack', { style: { gap: '6px', minWidth: '0' } },
    Select(voiceOpts(first, cur), cur, onPick, { style: { maxWidth: '340px' } }),
    canPlay ? play : null, cur ? probe : null), { hint });
}

function pickVoice(role, voice, sid) {
  api('story_cast', { role, voice, id: sid }).then(r => { takeVoices(r); paint(); }).catch(e => toast(e.message, 'error'));
}

// Hauptfigur (gilt fuer jede Story) + Tempo; die anderen Figuren stehen bei ihrer Story
function castBox() {
  const vo = V.voices;
  if (!vo) return Sec(t('Voices from ElevenLabs'), h('p.hint', t('Loading your voices …')));
  if (vo.error) {
    return Sec(t('Voices from ElevenLabs'), Note('error', vo.error),
      h('div.hstack', { style: { marginTop: '8px', gap: '8px' } },
        Btn(t('Try again'), { sm: true, icon: 'refresh-cw', onclick: () => { V.voices = null; paint(); loadVoices(true); } }),
        disconnectBtn()));
  }
  const own = (vo.voices || []).filter(v => v.own);           // eigene Klone (die Stimme des Nutzers)
  const r = (V.data.roles || {}).narrator || { label: t('Main character') };
  const main = V.data.main || '';
  const row = voiceRow(r.label, r.desc, 'narrator', null, main, [...own.map(v => v.id), ...(V.data.main_picks || [])],
    v => pickVoice('narrator', v, null));
  // noch kein eigener Klon im Konto: sagen, wie die eigene Stimme an die Hauptfigur kommt
  const cloneHint = !own.length ? Note('info',
    t('Want your own voice for the main character? Clone it at ElevenLabs (Voices → + → Instant Voice Clone), then press “{button}”.', { button: t('Reload voices') }), ' ',
    h('a', { onclick: () => api('open_url', { url: CLONE_HELP }) }, t('How do I clone my voice?'))) : null;
  const fmtX = x => { try { return new Intl.NumberFormat(S.lang, { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(x) + '×'; } catch (_) { return x + '×'; } };
  const tempos = [['auto', t('Decide automatically')], ...(V.data.tempos || [1, 1.05, 1.1, 1.15, 1.2, 1.25]).map(x => [x, fmtX(x)])];
  const tempo = Row(t('Speed'), Select(tempos, V.data.tempo || 'auto', v => api('story_tempo', { tempo: v })
    .then(r => { V.data.tempo = r.tempo; V.data.stories = r.stories; paint(); }).catch(e => toast(e.message, 'error')), { style: { maxWidth: '220px' } }),
    { hint: t('Changing the speed costs no credits.') });
  const caps = Row(t('Captions'), Select([['off', t('Off')], ['on', t('Show')]], V.data.captions ? 'on' : 'off',
    v => api('story_captions', { on: v === 'on' }).then(r => { V.data.captions = r.captions; paint(); })
      .catch(e => toast(e.message, 'error')), { style: { maxWidth: '220px' } }));
  const music = Row(t('Music'), Select([['on', t('On')], ['off', t('Off')]], V.data.music ? 'on' : 'off',
    v => api('story_music_on', { on: v === 'on' }).then(r => { V.data.music = r.music; paint(); })
      .catch(e => toast(e.message, 'error')), { style: { maxWidth: '220px' } }),
    { hint: t('ElevenLabs makes music and sound effects to fit each story (costs credits). Your own music.mp3 in the story folder works too.') });
  const markInp = h('input.field', { type: 'text', value: V.data.watermark || '', spellcheck: false, style: { maxWidth: '220px' },
    onchange: e => api('story_watermark', { text: e.target.value }).then(r => { V.data.watermark = r.watermark; })
      .catch(err => toast(err.message, 'error')) });
  const mark = Row(t('Watermark'), markInp, { hint: t('Your name, small and see-through in the video. Leave empty for none.') });
  return Sec(t('Voices from ElevenLabs'),
    h('p.hint', { style: { marginBottom: '6px' } }, t('The main character is you in every story. Everyone else gets a fitting voice for each story – you can change it in the story.'), ' ',
      t('Voices with ∞ come from ElevenLabs itself and stay available for good.')),
    cloneHint, row, tempo, caps, music, mark,
    h('div.hstack', { style: { marginTop: '10px', gap: '8px' } },
      Btn(t('Reload voices'), { sm: true, kind: 'ghost', icon: 'refresh-cw', onclick: () => { V.voices = null; paint(); loadVoices(true); } }),
      disconnectBtn()));
}

// Figuren einer Story mit ihren Stimmen (meine Wahl je Story, aenderbar)
function castPanel(st) {
  if (!V.data.key) return h('div.st-voices', Note('info', t('Connect ElevenLabs first.')));
  if (!V.voices || V.voices.error) return h('div.st-voices', h('p.hint', t('Loading your voices …')));
  return h('div.st-voices', { style: { marginTop: '10px' } },
    (st.chars || []).map(c => voiceRow(c.label, c.desc, c.id, st.id, c.voice, c.picks || [], v => pickVoice(c.id, v, st.id))));
}

function whoLabel(st, who) {
  if (who === 'narrator') return ((V.data.roles || {}).narrator || { label: who }).label;
  const c = (st.chars || []).find(x => x.id === who);
  return c ? c.label : who;
}

function disconnectBtn() {
  return Btn(t('Disconnect'), { sm: true, kind: 'ghost', icon: 'x', onclick: async () => {
    await api('story_key', { key: '' }).catch(() => {});
    V.data.key = false; V.voices = null; paint();
  } });
}

let previewEl = null;
function preview(url) {
  if (!url) return;
  if (!previewEl) previewEl = new Audio();
  previewEl.src = url;
  previewEl.play().catch(() => toast(t('The preview couldn’t be played.'), 'error'));
}

// ------------------------------------------------------------------ Stories
function secs(s) { return s == null ? '' : `${Math.round(s)} s`; }

function storyCard(st) {
  const s = st.status || {};
  const task = V.tasks[st.id];
  const chips = h('div.hstack', { style: { gap: '6px', flexWrap: 'wrap' } },
    h('span.tag.soft', t('{n} words', { n: st.words })),
    h('span.tag.soft', s.voice ? t('Voice ready · {s}', { s: secs(s.voice_s) }) : t('About {s}', { s: secs(st.est_s) })),
    h('span.tag' + (s.clips ? '' : '.soft'), t('Roblox scenes {n}/{total}', { n: s.clips || 0, total: s.shots || 0 })),
    s.music ? h('span.tag.soft', t('Music and sounds ready')) : null,
    s.video ? h('span.tag', icon('circle-check'), ' ', t('Video ready')) : null);
  const cast = h('div.hint', st.roles.map(r => whoLabel(st, r)).join(' · '));
  const acts = h('div.hstack', { style: { gap: '8px', marginTop: '10px', flexWrap: 'wrap' } },
    task ? null : Btn(s.voice ? t('Make the voice again') : t('Make the voice'), {
      icon: 'audio-lines', kind: s.voice ? 'ghost' : undefined, sm: true,
      onclick: () => makeVoice(st) }),
    s.voice ? Btn(V.playing === st.id ? t('Stop') : t('Listen'), { sm: true, kind: 'ghost', icon: V.playing === st.id ? 'pause' : 'play', onclick: () => listen(st) }) : null,
    !task && s.voice ? Btn(s.music ? t('Make music and sounds again') : t('Make music and sounds'), {
      icon: 'music', kind: 'ghost', sm: true, onclick: () => makeMusic(st) }) : null,
    !task && s.voice && s.clips ? Btn(s.video ? t('Make the video again') : t('Make the video'), {
      icon: 'clapperboard', kind: s.video ? 'ghost' : undefined, sm: true, onclick: () => makeVideo(st) }) : null,
    (st.chars || []).length ? Btn(V.cast.has(st.id) ? t('Hide the voices') : t('Show the voices'), { sm: true, kind: 'ghost', icon: 'users', onclick: () => { if (V.cast.has(st.id)) V.cast.delete(st.id); else V.cast.add(st.id); paint(); } }) : null,
    Btn(V.open.has(st.id) ? t('Hide the script') : t('Show the script'), { sm: true, kind: 'ghost', icon: 'file-text', onclick: () => { if (V.open.has(st.id)) V.open.delete(st.id); else V.open.add(st.id); paint(); } }),
    Btn('', { sm: true, kind: 'ghost', icon: 'folder-open', tip: t('Open the folder'), onclick: () => api('story_open', { id: st.id }).catch(e => toast(e.message, 'error')) }),
    s.video ? Btn(t('Show the video'), { sm: true, kind: 'ghost', icon: 'film', onclick: () => api('open_file', { path: s.video }).catch(e => toast(e.message, 'error')) }) : null);
  const prog = task ? h('div.task-row', { style: { marginTop: '10px' } },
    h('div.hstack', h('span.task-label.grow', task.label || t('Starting…')),
      Btn(t('Cancel'), { sm: true, kind: 'ghost', onclick: () => {
        if (task.handle.cancel) task.handle.cancel(); else task.handle.wantCancel = true;
      } })),
    h('div.progress', h('i', { style: { width: Math.round((task.progress || 0) * 100) + '%' } }))) : null;
  const script = V.open.has(st.id) ? h('div.st-script', st.lines.map(l => h('div.st-line',
    h('span.st-who', whoLabel(st, l.who)), h('span.st-text', l.text)))) : null;
  const voices = V.cast.has(st.id) ? castPanel(st) : null;
  const player = V.playing === st.id && V.audioEl ? V.audioEl : null;
  return h('div.st-card',
    h('div.st-title', st.title), cast, h('div', { style: { marginTop: '8px' } }, chips), acts, prog, player, voices, script);
}

async function makeVoice(st) {
  if (!V.data.key) { toast(t('Connect ElevenLabs first.'), 'error'); return; }
  const handle = {};
  V.tasks[st.id] = { label: t('ElevenLabs is speaking …'), progress: 0, handle };
  paint();
  try {
    const r = await runTask('story_voice', { id: st.id }, d => {
      const x = V.tasks[st.id];
      if (!x) return;
      x.label = d.label || x.label; x.progress = d.progress || 0;
      if (S.page === 'stories') paint();
    }, handle);
    toast(t('The voice is ready ({s}).', { s: secs(r && r.seconds) }), 'success');
  } catch (e) { if (!e.cancelled) toast(e.message, 'error'); }
  finally { delete V.tasks[st.id]; load(); }
}

async function makeMusic(st) {
  if (!V.data.key) { toast(t('Connect ElevenLabs first.'), 'error'); return; }
  const handle = {};
  V.tasks[st.id] = { label: t('ElevenLabs is composing …'), progress: 0, handle };
  paint();
  try {
    await runTask('story_music', { id: st.id }, d => {
      const x = V.tasks[st.id];
      if (!x) return;
      x.label = d.label || x.label; x.progress = d.progress || 0;
      if (S.page === 'stories') paint();
    }, handle);
    toast(t('Music and sounds are ready. Make the video again to hear them.'), 'success');
  } catch (e) { if (!e.cancelled) toast(e.message, 'error'); }
  finally { delete V.tasks[st.id]; load(); }
}

async function makeVideo(st) {
  const handle = {};
  V.tasks[st.id] = { label: t('Putting the story together …'), progress: 0, handle };
  paint();
  try {
    await runTask('story_cut', { id: st.id }, d => {
      const x = V.tasks[st.id];
      if (!x) return;
      x.label = d.label || x.label; x.progress = d.progress || 0;
      if (S.page === 'stories') paint();
    }, handle);
    toast(t('The video is ready.'), 'success');
  } catch (e) { if (!e.cancelled) toast(e.message, 'error'); }
  finally { delete V.tasks[st.id]; load(); }
}

function listen(st) {
  if (V.audioEl) { try { V.audioEl.pause(); } catch (_) {} V.audioEl = null; }
  V.playing = V.playing === st.id ? null : st.id;
  if (V.playing && st.status && st.status.voice_file) {
    V.audioEl = h('audio', { src: mediaUrl(st.status.voice_file) + '&v=' + Date.now(), controls: true, autoplay: true,
      style: { width: '100%', marginTop: '10px' }, onended: () => { V.playing = null; V.audioEl = null; paint(); } });
  }
  paint();
}

function paint() {
  if (!root || !V.data) return;
  const y = root.scrollTop;
  const list = (V.data.stories || []).map(storyCard);
  clear(root, h('div.wide', head(),
    V.data.key ? castBox() : keyBox(),
    Sec(t('Stories'),
      h('div.hint', { style: { margin: '-4px 0 10px' } }, t('Saved in {folder}', { folder: pathText(V.data.folder) })),
      list.length ? h('div.st-list', list) : Empty(t('No stories yet'), null))));
  root.scrollTop = y;
}
