// Snipload – Roblox-Stories: eigene Geschichten im Stil der grossen Story-Shorts. Erzaehler und Figuren spricht
// ElevenLabs (jede Rolle ihre Stimme, Zeit fuer jedes Wort), die Szenen kommen aus Roblox, Untertitel Wort fuer Wort.
import { S, api, runTask, t, h, icon, clear, definePage, toast, Btn, Select, Sec, Row, Note, Empty, busy, mediaUrl, pathText } from './core.js';

const V = { data: null, voices: null, tasks: {}, open: new Set(), playing: null };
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
    if (V.data) V.data.cast = V.voices.cast || {};
    ownToast(V.voices);
  } catch (e) { V.voices = { error: e.message, voices: [] }; }
  if (S.page === 'stories') paint();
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
      V.voices = { key: true, voices: r.voices, cast: r.cast };
      V.data.cast = r.cast;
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

function usedRoles() {
  const seen = [];
  for (const s of V.data.stories || []) for (const r of s.roles) if (!seen.includes(r)) seen.push(r);
  return seen;
}

function castBox() {
  const vo = V.voices;
  if (!vo) return Sec(t('Voices from ElevenLabs'), h('p.hint', t('Loading your voices …')));
  if (vo.error) {
    return Sec(t('Voices from ElevenLabs'), Note('error', vo.error),
      h('div.hstack', { style: { marginTop: '8px', gap: '8px' } },
        Btn(t('Try again'), { sm: true, icon: 'refresh-cw', onclick: () => { V.voices = null; paint(); loadVoices(true); } }),
        disconnectBtn()));
  }
  const all = vo.voices || [];
  const own = all.filter(v => v.own);                 // eigene Klone (die Stimme des Nutzers)
  const rows = usedRoles().map(role => {
    const r = (V.data.roles || {})[role] || { label: role };
    const cur = (V.data.cast || {})[role] || '';
    // Hauptfigur: erst die eigene Stimme. Dann die Vorschlaege fuer diese Rolle (der erste = meine Wahl), die anderen
    // Vorschlaege und das Konto
    const lead = role === 'narrator' ? own : [];
    const mine = all.filter(v => !v.own && (v.pick || []).includes(role));
    const more = all.filter(v => !v.own && (v.pick || []).length && !(v.pick || []).includes(role));
    const acct = all.filter(v => !v.own && !(v.pick || []).length);
    const tail = role === 'narrator' ? [] : own;
    const best = (lead[0] || mine[0] || {}).id;
    const label = v => (v.own ? '🎙 ' : v.inf ? '∞ ' : '') + v.name + (v.id === best ? ' ★' : '')
      + (v.own ? ` – ${t('your voice')}` : v.desc ? ` – ${v.desc}` : '');
    const opts = [...lead, ...mine, ...more, ...acct, ...tail].map(v => [v.id, label(v)]);
    if (cur && !opts.some(o => o[0] === cur)) opts.push([cur, cur]);
    // eigene Klone haben meist keine Hoerprobe von ElevenLabs - dann nur "Ausprobieren"
    const cv = all.find(v => v.id === cur) || {};
    const canPlay = cur && !(cv.own && !cv.preview);
    const play = Btn('', { sm: true, kind: 'ghost', icon: 'play', tip: t('Listen to this voice'),
      onclick: e => busy(e.currentTarget, async () => {
        try { const x = await api('story_preview', { voice: cur }); preview(x.url); } catch (err) { toast(err.message, 'error'); }
      }) });
    const probe = Btn(t('Try it'), { sm: true, kind: 'ghost', icon: 'audio-lines', tip: t("Hear this role's first line in this voice"),
      onclick: e => busy(e.currentTarget, async () => {
        try { const x = await api('story_sample', { role, voice: cur }); preview(x.url); } catch (err) { toast(err.message, 'error'); }
      }) });
    return Row(r.label, h('div.hstack', { style: { gap: '6px', minWidth: '0' } },
      Select(opts, cur, v => api('story_cast', { role, voice: v }).then(c => { V.data.cast = c; paint(); }).catch(e => toast(e.message, 'error')), { style: { maxWidth: '340px' } }),
      canPlay ? play : null, cur ? probe : null), { hint: r.desc });
  });
  const fmtX = x => { try { return new Intl.NumberFormat(S.lang, { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(x) + '×'; } catch (_) { return x + '×'; } };
  const tempos = [['auto', t('Decide automatically')], ...(V.data.tempos || [1, 1.05, 1.1, 1.15, 1.2, 1.25]).map(x => [x, fmtX(x)])];
  const tempo = Row(t('Speed'), Select(tempos, V.data.tempo || 'auto', v => api('story_tempo', { tempo: v })
    .then(r => { V.data.tempo = r.tempo; V.data.stories = r.stories; paint(); }).catch(e => toast(e.message, 'error')), { style: { maxWidth: '220px' } }),
    { hint: t('Changing the speed costs no credits.') });
  // noch kein eigener Klon im Konto: sagen, wie die eigene Stimme an die Hauptfigur kommt
  const cloneHint = !own.length && usedRoles().includes('narrator') ? Note('info',
    t('Want your own voice for the main character? Clone it at ElevenLabs (Voices → + → Instant Voice Clone), then press “{button}”.', { button: t('Reload voices') }), ' ',
    h('a', { onclick: () => api('open_url', { url: CLONE_HELP }) }, t('How do I clone my voice?'))) : null;
  return Sec(t('Voices from ElevenLabs'),
    h('p.hint', { style: { marginBottom: '6px' } }, t('Each role keeps its voice in every story. Voices you add to your ElevenLabs account show up here too.'), ' ',
      t('Voices with ∞ come from ElevenLabs itself and stay available for good.')),
    cloneHint, rows, tempo,
    h('div.hstack', { style: { marginTop: '10px', gap: '8px' } },
      Btn(t('Reload voices'), { sm: true, kind: 'ghost', icon: 'refresh-cw', onclick: () => { V.voices = null; paint(); loadVoices(true); } }),
      disconnectBtn()));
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
    s.video ? h('span.tag', icon('circle-check'), ' ', t('Video ready')) : null);
  const cast = h('div.hint', st.roles.map(r => ((V.data.roles || {})[r] || { label: r }).label).join(' · '));
  const acts = h('div.hstack', { style: { gap: '8px', marginTop: '10px', flexWrap: 'wrap' } },
    task ? null : Btn(s.voice ? t('Make the voice again') : t('Make the voice'), {
      icon: 'audio-lines', kind: s.voice ? 'ghost' : undefined, sm: true,
      onclick: () => makeVoice(st) }),
    s.voice ? Btn(V.playing === st.id ? t('Stop') : t('Listen'), { sm: true, kind: 'ghost', icon: V.playing === st.id ? 'pause' : 'play', onclick: () => listen(st) }) : null,
    !task && s.voice && s.clips ? Btn(s.video ? t('Make the video again') : t('Make the video'), {
      icon: 'clapperboard', kind: s.video ? 'ghost' : undefined, sm: true, onclick: () => makeVideo(st) }) : null,
    Btn(V.open.has(st.id) ? t('Hide the script') : t('Show the script'), { sm: true, kind: 'ghost', icon: 'file-text', onclick: () => { if (V.open.has(st.id)) V.open.delete(st.id); else V.open.add(st.id); paint(); } }),
    Btn('', { sm: true, kind: 'ghost', icon: 'folder-open', tip: t('Open the folder'), onclick: () => api('story_open', { id: st.id }).catch(e => toast(e.message, 'error')) }),
    s.video ? Btn(t('Show the video'), { sm: true, kind: 'ghost', icon: 'film', onclick: () => api('open_file', { path: s.video }).catch(e => toast(e.message, 'error')) }) : null);
  const prog = task ? h('div.task-row', { style: { marginTop: '10px' } },
    h('div.hstack', h('span.task-label.grow', task.label || t('Starting…')),
      Btn(t('Cancel'), { sm: true, kind: 'ghost', onclick: () => task.handle.cancel && task.handle.cancel() })),
    h('div.progress', h('i', { style: { width: Math.round((task.progress || 0) * 100) + '%' } }))) : null;
  const script = V.open.has(st.id) ? h('div.st-script', st.lines.map(l => h('div.st-line',
    h('span.st-who', ((V.data.roles || {})[l.who] || { label: l.who }).label), h('span.st-text', l.text)))) : null;
  const player = V.playing === st.id && V.audioEl ? V.audioEl : null;
  return h('div.st-card',
    h('div.st-title', st.title), cast, h('div', { style: { marginTop: '8px' } }, chips), acts, prog, player, script);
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
  } catch (e) { toast(e.message, 'error'); }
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
  } catch (e) { toast(e.message, 'error'); }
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
