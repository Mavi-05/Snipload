// Snipload – Roblox-Stories: eigene Geschichten im Stil der grossen Story-Shorts. Erzaehler und Figuren spricht
// ElevenLabs (jede Rolle ihre Stimme, Zeit fuer jedes Wort), die Szenen kommen aus Roblox, Untertitel Wort fuer Wort.
import { S, api, runTask, t, h, icon, clear, definePage, toast, Btn, Select, Sec, Row, Note, Empty, busy, mediaUrl, pathText, dateLabel, on } from './core.js';

const V = { data: null, voices: null, tasks: {}, open: new Set(), cast: new Set(), more: new Set(), playing: null, settings: false, thumbs: {}, poll: 0 };
const CLONE_HELP = 'https://elevenlabs.io/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning';
let root;

export function initStories() {
  root = document.getElementById('page-stories');
  definePage('stories', { show: () => load() });
  on('blender', b => {                                         // Blender rendert auf der Grafikkarte dieses PCs
    if (!V.data) return;
    const was = !!V.data.blender;
    V.data.blender = b;
    if (S.page !== 'stories') return;
    const el = root.querySelector('.st-blender');
    if (b && was && el) el.replaceWith(blenderBox(b)); else paint();
  });
}

async function load() {
  try { V.data = await api('stories'); } catch (e) {
    clear(root, h('div.wide', head(), Empty(t('The stories couldn’t be loaded'), e.message,
      Btn(t('Try again'), { icon: 'refresh-cw', onclick: () => load() }))));
    return;
  }
  if (V.data.key && !V.voices) loadVoices();
  paint();
  watch();
}

// solange Claude an einem Video arbeitet: alle 10 s nachsehen (Stand aus auftrag.json, fertiges Video im Ordner)
const working = st => !!(st.status && st.status.job && st.status.job.state !== 'fertig');
function watch() {
  clearTimeout(V.poll);
  if (!V.data || !(V.data.stories || []).some(working)) return;
  V.poll = setTimeout(async () => {
    try {
      const before = V.data.stories.filter(working).map(x => x.id);
      const d = await api('stories');
      const same = JSON.stringify(d.stories) === JSON.stringify(V.data.stories);
      V.data = d;
      for (const st of d.stories) {
        if (before.includes(st.id) && !working(st) && st.status.video) toast(t('“{title}” is finished.', { title: plain(st.title) }), 'success');
      }
      if (!same && S.page === 'stories') paint();
    } catch (_) { /* naechstes Mal */ }
    watch();
  }, 10000);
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

const EMOJI = /\p{Extended_Pictographic}\uFE0F?/gu;
const plain = title => title.replace(EMOJI, '').trim();
const face = title => (title.match(EMOJI) || ['🎬'])[0];

// alles, was man selten braucht: Stimme, Musik, Text, Ordner
function moreActs(st) {
  const s = st.status || {}, task = V.tasks[st.id];
  const flip = (set) => () => { if (set.has(st.id)) set.delete(st.id); else set.add(st.id); paint(); };
  return h('div.hstack', { style: { gap: '8px', marginTop: '10px', flexWrap: 'wrap' } },
    task ? null : Btn(s.voice ? t('Make the voice again') : t('Make the voice'), { icon: 'audio-lines', kind: 'ghost', sm: true, onclick: () => makeVoice(st) }),
    s.voice ? Btn(V.playing === st.id ? t('Stop') : t('Listen'), { sm: true, kind: 'ghost', icon: V.playing === st.id ? 'pause' : 'play', onclick: () => listen(st) }) : null,
    (st.chars || []).length ? Btn(V.cast.has(st.id) ? t('Hide the voices') : t('Show the voices'), { sm: true, kind: 'ghost', icon: 'users', onclick: flip(V.cast) }) : null,
    Btn(V.open.has(st.id) ? t('Hide the script') : t('Show the script'), { sm: true, kind: 'ghost', icon: 'file-text', onclick: flip(V.open) }),
    !task && s.voice ? Btn(s.music ? t('Make music and sounds again') : t('Make music and sounds'), { icon: 'music', kind: 'ghost', sm: true, onclick: () => makeMusic(st) }) : null,
    !task && s.voice && s.clips ? Btn(t('Cut it again'), { icon: 'clapperboard', kind: 'ghost', sm: true, onclick: () => makeVideo(st) }) : null,
    s.video ? Btn(t('Let Claude film it again'), { icon: 'wand-sparkles', kind: 'ghost', sm: true, onclick: () => order(st) }) : null,
    Btn(t('Open the folder'), { sm: true, kind: 'ghost', icon: 'folder-open', onclick: () => api('story_open', { id: st.id }).catch(e => toast(e.message, 'error')) }));
}

function details(st) {
  const player = V.playing === st.id && V.audioEl ? V.audioEl : null;
  const script = V.open.has(st.id) ? h('div.st-script', st.lines.map(l => h('div.st-line',
    h('span.st-who', whoLabel(st, l.who)), h('span.st-text', l.text)))) : null;
  return [V.more.has(st.id) ? moreActs(st) : null, player, V.cast.has(st.id) ? castPanel(st) : null, script];
}

function moreBtn(st) {
  const open = V.more.has(st.id);
  return Btn(open ? t('Less') : t('More'), { sm: true, kind: 'ghost', icon: open ? 'chevron-up' : 'chevron-down', onclick: () => {
    if (open) { V.more.delete(st.id); V.open.delete(st.id); V.cast.delete(st.id); } else V.more.add(st.id);
    paint();
  } });
}

// laufende Arbeit: hier im Programm (Stimme, Schnitt) oder bei Claude (Szenen bauen und aufnehmen)
function progress(st) {
  const task = V.tasks[st.id], job = st.status && st.status.job;
  if (task) return h('div.st-job',
    h('div.hstack', h('span.task-label.grow', task.label || t('Starting…')),
      Btn(t('Cancel'), { sm: true, kind: 'ghost', onclick: () => { if (task.handle.cancel) task.handle.cancel(); else task.handle.wantCancel = true; } })),
    h('div.progress', h('i', { style: { width: Math.round((task.progress || 0) * 100) + '%' } })));
  if (!job || job.state === 'fertig') return null;
  const open = job.state === 'offen';
  return h('div.st-job',
    h('div.hstack', h('span.task-label.grow', open ? t('Claude is open. Press Send there and it gets to work.') : t('Claude is working on the video'))),
    open ? null : h('div.progress', h('i', { style: { width: Math.max(4, Math.round(job.p * 100)) + '%' } })),
    job.text ? h('div.hint', { style: { marginTop: '6px' } }, job.text) : null,
    !open && job.quiet ? h('div.hint', { style: { marginTop: '6px' } }, t('No news for a while. Check the chat in Claude.')) : null,
    h('div.hstack', { style: { gap: '8px', marginTop: '8px' } },
      open ? Btn(t('Open Claude again'), { sm: true, kind: 'ghost', icon: 'refresh-cw', onclick: () => order(st) }) : null,
      Btn(t('Remove the order'), { sm: true, kind: 'ghost', icon: 'x', onclick: () => api('story_drop', { id: st.id })
        .then(r => { V.data.stories = r.stories; paint(); }).catch(e => toast(e.message, 'error')) })));
}

// ein Video, das es noch nicht gibt: worum geht es, ein Knopf
function nextCard(st) {
  const s = st.status || {}, busyNow = V.tasks[st.id] || working(st);
  return h('div.st-card.st-next',
    h('div.st-emoji', face(st.title)),
    h('div.st-body',
      h('div.st-title', plain(st.title)),
      st.about ? h('p.st-about', st.about) : null,
      st.lines[0] ? h('p.st-hook', '“' + st.lines[0].text + '”') : null,
      h('div.hint', [t('About {s}', { s: secs(s.voice ? s.voice_s : st.est_s) }), st.roles.map(r => whoLabel(st, r)).join(', ')].join(' · ')),
      busyNow ? progress(st) : null,
      h('div.hstack', { style: { gap: '8px', marginTop: '12px', flexWrap: 'wrap' } },
        busyNow ? null : Btn(t('Make the video'), { kind: 'primary', icon: 'clapperboard', onclick: () => makeAll(st) }),
        moreBtn(st)),
      details(st)));
}

function thumb(st) {
  const box = h('div.st-thumb', face(st.title));
  const key = st.id + (st.status.video_at || '');
  const put = url => { if (url) clear(box, h('img', { src: url, alt: '' })); };
  if (V.thumbs[key]) put(V.thumbs[key]);
  else if (V.thumbs[key] === undefined) {
    V.thumbs[key] = null;
    api('story_thumb', { id: st.id }).then(r => { V.thumbs[key] = r.url; if (r.url && S.page === 'stories') paint(); }).catch(() => {});
  }
  return box;
}

function doneCard(st) {
  const s = st.status || {};
  const show = () => api('open_file', { path: s.video }).catch(e => toast(e.message, 'error'));
  const pic = thumb(st);
  pic.addEventListener('click', show);
  return h('div.st-card.st-done',
    pic,
    h('div.st-body',
      h('div.st-title', plain(st.title)),
      st.about ? h('p.st-about', st.about) : null,
      h('div.hint', [dateLabel(s.video_at), s.voice_s ? secs(s.voice_s) : ''].filter(Boolean).join(' · ')),
      progress(st),
      h('div.hstack', { style: { gap: '8px', marginTop: '10px', flexWrap: 'wrap' } },
        Btn(t('Show the video'), { sm: true, icon: 'film', onclick: show }), moreBtn(st)),
      details(st)));
}

// "Make the video": fehlt die Stimme, macht ElevenLabs sie zuerst, dann geht der Auftrag an Claude
async function makeAll(st) {
  if (!(st.status && st.status.voice)) {
    if (!await makeVoice(st, true)) return;
  }
  await order(st);
}

async function order(st) {
  try {
    const r = await api('story_make', { id: st.id });
    V.data.stories = r.stories;
    paint(); watch();
    toast(r.how === 'app' ? t('Claude is open with everything filled in. Just press Send.')
      : t('Claude is open in the browser. Send the order in the Claude app on this PC, otherwise it can’t reach Roblox Studio.'), 'success');
  } catch (e) { toast(e.message, 'error'); }
}

async function makeVoice(st, quiet) {
  if (!V.data.key) { toast(t('Connect ElevenLabs first.'), 'error'); return false; }
  let ok = false;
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
    ok = true;
    if (!quiet) toast(t('The voice is ready ({s}).', { s: secs(r && r.seconds) }), 'success');
  } catch (e) { if (!e.cancelled) toast(e.message, 'error'); }
  finally { delete V.tasks[st.id]; await load(); }
  return ok;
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

// laufendes Rendern: welches Bild, wie lange noch, anhalten
function blenderBox(b) {
  const p = b.bilder ? b.bild / b.bilder : 0;
  const left = b.rest > 90 ? t('about {value} min left', { value: Math.round(b.rest / 60) }) : b.rest ? t('about {int} s left', { int: b.rest }) : '';
  return h('div.st-job.st-blender', { style: { marginBottom: '18px' } },
    h('div.hstack', h('span.task-label.grow', t('Blender is rendering “{title}”', { title: b.titel || b.name })),
      Btn(t('Stop'), { sm: true, kind: 'ghost', icon: 'x', onclick: () => api('blender_stop').catch(e => toast(e.message, 'error')) })),
    h('div.progress', h('i', { style: { width: Math.max(2, Math.round(p * 100)) + '%' } })),
    h('div.hint', { style: { marginTop: '6px' } }, [t('Image {n} of {all}', { n: b.bild, all: b.bilder }), left].filter(Boolean).join(' · ')),
    h('div.hint', t('This uses your graphics card, so games may run slower meanwhile.')));
}

function paint() {
  if (!root || !V.data) return;
  const y = root.scrollTop;
  const all = V.data.stories || [];
  const next = all.filter(x => !(x.status && x.status.video));
  const done = all.filter(x => x.status && x.status.video).sort((a, b) => b.status.video_at - a.status.video_at);
  clear(root, h('div.wide', head(),
    V.data.blender ? blenderBox(V.data.blender) : null,
    V.data.key ? null : keyBox(),
    Sec(t('Next videos'),
      next.length ? h('div.st-list', next.map(nextCard)) : Empty(t('No new stories right now'), t('Ask Claude for new ideas.'))),
    done.length ? Sec(t('Finished ({n})', { n: done.length }), h('div.st-list', done.map(doneCard)),
      h('div.hint', { style: { margin: '10px 0 0' } }, t('Saved in {folder}', { folder: pathText(V.data.done_folder || V.data.folder) }))) : null,
    V.data.key ? h('div', { style: { marginTop: '18px' } },
      Btn(t('Voices and settings'), { kind: 'ghost', icon: V.settings ? 'chevron-up' : 'chevron-down', onclick: () => { V.settings = !V.settings; paint(); } }),
      V.settings ? castBox() : null) : null));
  root.scrollTop = y;
}
