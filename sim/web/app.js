/* “教 AI 说话”的玩偶这一侧：画脸、收音、播放、显示学了多少。
   脸的画法来自 preview/face-model.js（由服务原样提供），这里只在每一帧的结果上叠加
   说话口型、歪头、摇头这些原预览没有的动作，不改那个文件。 */
(() => {
  'use strict';
  const F = globalThis.EchoBotFace;
  const $ = id => document.getElementById(id);
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  const seconds = () => performance.now() / 1000;
  const face = (eyes, mouth, extra = 'none') => ({ eyes, mouth, extra });

  const screen = $('screen'), ctx = screen.getContext('2d');
  const env = { px: screen.width / F.SCREEN.width };
  // 黄色拼图：用原版配色里最接近 logo 的橙色
  const animator = new F.BotAnimator({ state: 'idle', style: 'toy', color: 'orange', shape: 'squircle', face: 'smile', mode: 'bot', doneEffect: 'confetti' });

  const MAX_RECORD_MS = 8000, MIN_RECORD_MS = 350, MIN_THINK_MS = 900;
  // 学舌：把访客的录音加快放，音调跟着变高，听起来像小孩。这是最简单的做法，语速也会变快。试玩后可以调
  const MIMIC_RATE = 1.3;
  // 讨厌的话故意学得怪腔怪调：放慢，音调变低
  const MOCK_RATE = 0.8;
  const LEVEL_NAMES = { loves: '超爱', likes: '喜欢', meh: '一般', hates: '讨厌', sound: '不是话', woke: '叫醒了', locked: '还在睡' };
  const MODE_TEXT = {
    ears: { title: '听', ready: 'Whisper 在本机转文字', loading: 'Whisper 模型加载中，第一次要下载', unavailable: '没有 Whisper：只学舌，不进词库' },
    brain: { title: '想', claude: 'Claude 在决定喜欢程度', rules: '本机规则在决定喜欢程度', untried: '还没用过；没有 key 时会用本机规则' },
    voice: { title: '说', 'edge-tts': '学舌用你的录音；俏皮话由 edge-tts 合成', unavailable: '学舌用你的录音；俏皮话合成不了，改用浏览器朗读', untried: '学舌用你的录音；俏皮话还没合成过' }
  };

  let phase = 'idle';            // idle / listening / thinking / reacting
  let act = null;                // 叠加在脸上的动作，见 applyAct
  let talking = false;
  let caption = '';
  let stats = { languages: 0, phrases: 0 };
  let learnedAt = -10;           // 上一次学会新话的时刻，用来让底部的计数亮一下
  let pageVersion = null;        // 服务端页面文件的版本，变了就刷新
  let recorder = null, stream = null, chunks = [], recordStart = 0, recordTimer = null, wantStop = false;
  // 暗号：睡着时只有说出暗号才醒。没设暗号时 passphrase 是空的，一直醒着
  let awake = true, awakeUntil = 0, passphrase = '', restShown = false;

  // ---- 画面 ----
  function applyAct(scene, t) {
    if (!act) return;
    if (act.look) scene.look = act.look;
    if (act.tilt) { scene.turn += act.tilt + Math.sin(t * 2) * 1.5; scene.lookX = 1.8; scene.lookY = -1.4; }
    if (act.droop) { scene.lookY = 1.3; scene.turn -= 3; }
    if (act.shakeFrom !== undefined) {
      const age = t - act.shakeFrom, fade = Math.max(0, 1 - age / (act.shakeFor || 1));
      scene.turn += Math.sin(age * 17) * 10 * fade;
      scene.lookX += Math.sin(age * 17) * 2 * fade;
    }
    if (act.nod) scene.nodFace += Math.max(0, Math.sin(t * 9)) * 1.6;
    if (talking) {
      // 口型不是音素，只是按原版群聊的节奏开合：每秒约 5.7 次
      const open = Math.floor(t * 11.4) % 2 === 0;
      scene.look = { ...scene.look, mouth: open ? (act.openMouth || 'open') : (act.closedMouth || scene.look.mouth) };
    }
  }
  function fitText(text, width) {
    if (ctx.measureText(text).width <= width) return text;
    let cut = text;
    while (cut.length > 1 && ctx.measureText(cut + '…').width > width) cut = cut.slice(0, -1);
    return cut + '…';
  }
  function drawHud(t) {
    const font = (size, weight = 600) => `${weight} ${size}px system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif`;
    ctx.save();
    ctx.textBaseline = 'top';
    // 右上角：正在录音必须看得见
    ctx.textAlign = 'right';
    if (phase === 'listening') {
      if (Math.floor(t * 2.5) % 2 === 0) { ctx.fillStyle = '#F87171'; ctx.beginPath(); ctx.arc(276, 16, 5, 0, Math.PI * 2); ctx.fill(); }
      ctx.fillStyle = '#F87171'; ctx.font = font(12, 700); ctx.fillText('REC', 310, 9);
    } else if (phase === 'thinking') {
      ctx.fillStyle = '#A1A1AA'; ctx.font = font(14, 700); ctx.fillText('.'.repeat(1 + Math.floor(t * 3) % 3), 310, 6);
    }
    // 底部：说话时显示这句话，平时显示学了多少
    ctx.textAlign = 'center';
    if (caption) { ctx.fillStyle = '#FFFFFF'; ctx.font = font(13); ctx.fillText(fitText(caption, 300), 160, 218); }
    else if (!awake && passphrase) { ctx.fillStyle = '#FFFFFF'; ctx.font = font(12); ctx.fillText(fitText(`Say "${passphrase}" to wake me`, 300), 160, 219); }
    else {
      // 刚学会一句时，计数亮两秒
      const fresh = t - learnedAt < 2;
      ctx.fillStyle = fresh ? '#4ADE80' : '#A1A1AA'; ctx.font = font(fresh ? 13 : 11, fresh ? 700 : 500);
      ctx.fillText(`${stats.languages} languages · ${stats.phrases} phrases`, 160, fresh ? 218 : 220);
    }
    ctx.restore();
  }
  function frame(now) {
    const t = now / 1000, scene = animator.frame(t);
    applyAct(scene, t);
    ctx.setTransform(env.px, 0, 0, env.px, 0, 0);
    F.draw(ctx, scene, env);
    drawHud(t);
    requestAnimationFrame(frame);
  }

  // ---- 声音 ----
  function playUrl(url, speed = 1) {
    return new Promise(resolve => {
      const audio = new Audio(url);
      let settled = false;
      const done = ok => { if (!settled) { settled = true; clearTimeout(timer); resolve(ok); } };
      const timer = setTimeout(() => { audio.pause(); done(false); }, 20000);
      audio.preservesPitch = false; audio.playbackRate = speed;
      audio.onended = () => done(true); audio.onerror = () => done(false);
      audio.play().catch(() => done(false));
    });
  }
  function speakLocally(text, speed = 1) {
    // 浏览器自带的朗读，不用网。声音和 edge-tts 不一样，只是保证游戏不停
    return new Promise(resolve => {
      if (!('speechSynthesis' in window) || !text) { setTimeout(resolve, 900); return; }
      const say = new SpeechSynthesisUtterance(text);
      say.pitch = 1.8; say.rate = 1.05 * speed;
      const timer = setTimeout(resolve, 1500 + text.length * 220);
      say.onend = say.onerror = () => { clearTimeout(timer); resolve(); };
      speechSynthesis.cancel(); speechSynthesis.speak(say);
    });
  }
  /** 说一句。
      学舌（phrase）：把访客刚才的录音变调放出来。没有录音时（打字测试）才用合成的声音。
      俏皮话（remark）：用合成的声音；合成不了就让浏览器朗读。 */
  async function sayLine(line, recording, speed = 1) {
    caption = line.text || (line.kind === 'phrase' ? '♪ ? ♪' : '');
    talking = true;
    try {
      if (line.kind === 'phrase' && recording) {
        const url = URL.createObjectURL(recording);
        const ok = await playUrl(url, (line.mock ? MOCK_RATE : MIMIC_RATE) * speed);
        URL.revokeObjectURL(url);
        if (ok) return;
      }
      if (line.audio && await playUrl(line.audio, (line.mock ? 0.75 : 1) * speed)) return;
      await speakLocally(line.text, speed);
    } finally { talking = false; }
  }

  // ---- 一次反应 ----
  const REST_HINT = '按住屏幕、按钮或空格键说话，松开结束。最长 8 秒。它会用自己的嗓音学你。';
  function setWake(info) {
    passphrase = info.passphrase || '';
    awake = info.awake !== false;
    awakeUntil = performance.now() + (info.awake_left || 0) * 1000;
  }
  /** 没人教它时的样子：醒着就待机，睡着就打瞌睡。 */
  function rest() {
    animator.set({ state: awake ? 'idle' : 'asleep' }); animator.lookAt(null);
    $('hold').textContent = awake ? '按住，教它一句话' : `按住，说暗号“${passphrase}”叫醒它`;
    if (!$('hint').classList.contains('is-error')) hint(awake ? REST_HINT : `它在睡觉。按住说出暗号“${passphrase}”，它才会醒过来学你说话。`);
  }
  function backToIdle() {
    act = null; caption = ''; phase = 'idle';
    $('hold').disabled = false;
    rest();
  }
  // 醒着但一直没人理：到时间就睡着
  setInterval(() => {
    if (phase === 'idle' && awake && passphrase && performance.now() > awakeUntil) { awake = false; rest(); }
  }, 1000);
  async function react(result, recording) {
    phase = 'reacting';
    $('hold').disabled = true; $('hold').textContent = '它在回应…';
    showLast(result, Boolean(recording));
    const lines = result.say || [];
    if (result.level === 'woke') {
      animator.set({ state: 'done', doneEffect: 'stars' });      // 醒过来：跳一下、冒星星
      act = { look: face('big', 'smile'), openMouth: 'open' };
      await sleep(650);
      for (const line of lines) await sayLine(line, null);
      await sleep(400);
      return backToIdle();
    }
    if (result.level === 'locked') {
      animator.set({ state: 'asleep' });                         // 没说暗号：不醒，只在梦里嘟囔
      act = { openMouth: 'o' };
      for (const line of lines) await sayLine(line, null);
      await sleep(300);
      return backToIdle();
    }
    if (!result.heard) {
      act = { look: face('big', 'o'), shakeFrom: seconds(), shakeFor: 0.9, closedMouth: 'o' };
      for (const line of lines) await sayLine(line, null);
      await sleep(400);
      return backToIdle();
    }
    const level = result.level;
    let speed = 1;
    if (level === 'sound') {
      // 不是话：好奇地歪头，照样学，不进词库
      act = { look: face('big', 'o'), tilt: 7, closedMouth: 'o' };
      for (const line of lines) { await sayLine(line, recording); await sleep(180); }
      await sleep(500);
      return backToIdle();
    }
    if (level === 'loves') {
      animator.set({ state: 'done', doneEffect: 'confetti' });   // 原版的“做完了”：跳一下、撒彩屑
      act = { look: face('arc', 'open'), closedMouth: 'w', nod: true };
      await sleep(650);
    } else if (level === 'likes') {
      animator.press();
      act = { look: face('arc', 'w') };
    } else if (level === 'meh') {
      act = { look: face('line', 'tiny'), openMouth: 'o', droop: true };
      speed = 0.9;                                                // 放慢一点，没精打采
    } else {
      act = { look: face('squint', 'smirk'), shakeFrom: seconds(), shakeFor: 1.1, openMouth: 'o' };
      await sleep(900);
    }
    for (const line of lines) {
      if (line.celebrate) { animator.spawn('stars'); act = { look: face('arc', 'open'), closedMouth: 'w', nod: true }; }
      await sayLine(line, recording, line.kind === 'phrase' ? speed : 1);
      await sleep(180);
    }
    if (level === 'hates') {
      act = { look: face('arc', 'open') };                        // 耍完赖自己笑
      for (let i = 0; i < 3; i++) { animator.press(); await sleep(230); }
    }
    caption = '';
    if (result.stored && !result.known) learnedAt = seconds();
    stats = result.stats;
    if (result.new_language) caption = `New language: ${result.language_name}!`;
    await sleep(1700);
    backToIdle();
    refresh();
  }
  function startThinking() {
    phase = 'thinking';
    animator.lookAt(null);
    if (awake) { animator.set({ state: 'idle' }); act = { look: face('dot', 'tiny', 'brows'), tilt: 9 }; }
    else { animator.set({ state: 'asleep' }); act = null; }       // 睡着时不做“在想”的样子
    $('hold').disabled = true; $('hold').textContent = '它在想…';
  }
  async function ask(request, recording) {
    startThinking();
    const began = performance.now();
    let result;
    try {
      const response = await request();
      result = await response.json();
      if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
    } catch (error) {
      hint(`连不上本地服务（${error.message}）。先启动 sim/server.py。`, true);
      return backToIdle();
    }
    await sleep(Math.max(0, MIN_THINK_MS - (performance.now() - began)));
    setWake(result);
    await react(result, recording);
  }

  // ---- 按住说话 ----
  function hint(text, isError = false) { $('hint').textContent = text; $('hint').classList.toggle('is-error', isError); }
  async function startListening() {
    if (phase !== 'idle' || recorder) return;
    wantStop = false;
    phase = 'listening';
    if (awake) { animator.set({ state: 'listening' }); animator.lookAt({ x: 0, y: 0 }); }
    $('hold').setAttribute('aria-pressed', 'true'); $('hold').textContent = '在听… 松开结束';
    try {
      if (!navigator.mediaDevices || !window.MediaRecorder) throw new Error('这个浏览器不支持录音');
      stream = stream || await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (error) {
      $('hold').setAttribute('aria-pressed', 'false');
      hint(`用不了麦克风（${error.message}）。可以先用下面的输入框打一句。`, true);
      return backToIdle();
    }
    chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    recorder.start();
    recordStart = performance.now();
    recordTimer = setTimeout(stopListening, MAX_RECORD_MS);
    hint(awake ? '在听。松开结束。' : '在录音。说出暗号，松开结束。');
    if (wantStop) stopListening();   // 弹麦克风授权时手已经松开了
  }
  async function stopListening() {
    if (phase !== 'listening') return;
    if (!recorder) { wantStop = true; return; }
    clearTimeout(recordTimer);
    $('hold').setAttribute('aria-pressed', 'false');
    const active = recorder, held = performance.now() - recordStart;
    recorder = null;
    const blob = await new Promise(resolve => {
      active.onstop = () => resolve(new Blob(chunks, { type: active.mimeType || 'audio/webm' }));
      active.stop();
    });
    if (held < MIN_RECORD_MS) { hint('按得太短了。按住再说，说完再松开。', true); return backToIdle(); }
    hint(awake ? '它在想…' : '…');
    await ask(() => fetch('/api/teach', { method: 'POST', headers: { 'Content-Type': blob.type || 'audio/webm' }, body: blob }), blob);
  }
  for (const target of [screen, $('hold')]) {
    target.addEventListener('pointerdown', event => { event.preventDefault(); try { target.setPointerCapture(event.pointerId); } catch (error) { /* 没有也行 */ } startListening(); });
    target.addEventListener('pointerup', stopListening);
    target.addEventListener('pointercancel', stopListening);
  }
  document.addEventListener('keydown', event => {
    if (event.key !== ' ' || event.repeat || event.target.closest('input, select, textarea, button')) return;
    event.preventDefault(); startListening();
  });
  document.addEventListener('keyup', event => { if (event.key === ' ') stopListening(); });

  $('type-form').addEventListener('submit', async event => {
    event.preventDefault();
    const text = $('type-text').value.trim();
    if (!text || phase !== 'idle') return;
    $('type-text').value = '';
    await ask(() => fetch('/api/teach-text', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, language: $('type-language').value }) }), null);
  });

  // ---- 右边的面板 ----
  function showLast(result, mimicked) {
    const said = (result.say || []).map(line => (line.kind === 'phrase' && mimicked)
      ? (line.mock ? '（怪腔怪调地学你）' : '（学你的声音）') : line.text).filter(Boolean);
    $('last-text').textContent = result.level === 'woke' ? '（暗号）' : result.level === 'locked' ? '（不是暗号，它没在听）'
      : !result.heard ? '没听清' : result.blocked ? '（不合适的内容，不显示、不进词库）'
      : result.sound ? '（不是话，是声音；不进词库）' : result.text || '—';
    $('last-language').textContent = result.language_name
      ? `${result.language_name}${result.confidence != null ? `（把握 ${Math.round(result.confidence * 100)}%）` : ''}` : '—';
    const level = $('last-level');
    level.textContent = '';
    if (result.heard && result.level) {
      const tag = document.createElement('span');
      tag.className = `level level-${result.level}`; tag.textContent = LEVEL_NAMES[result.level];
      if (LEVEL_NAMES[result.level] === undefined) tag.textContent = result.level;
      level.append(tag, ` ${result.judged_by === 'claude' ? 'Claude 定的' : result.judged_by === 'rules' ? '本机规则定的' : ''}${result.known ? '，学过了' : ''}`);
    } else level.textContent = '—';
    $('last-say').textContent = said.length ? said.join(' / ') : '—';
    $('last-stored').textContent = !result.heard || ['woke', 'locked'].includes(result.level) ? '—'
      : result.stored ? (result.known ? '学过了，只记一次' : `进词库了${result.new_language ? '，是新语言' : ''}`) : '没进词库';
  }
  function showModes(modes) {
    const list = $('modes');
    list.textContent = '';
    for (const key of ['ears', 'brain', 'voice']) {
      const mode = modes[key], text = MODE_TEXT[key], item = document.createElement('li');
      const good = ['ready', 'claude', 'edge-tts'].includes(mode.status), waiting = ['loading', 'untried'].includes(mode.status);
      item.className = good ? 'is-good' : waiting ? 'is-wait' : 'is-warn';
      const dot = document.createElement('span'); dot.className = 'dot';
      const main = document.createElement('span'); main.textContent = `${text.title}：${text[mode.status] || mode.status}`;
      const detail = document.createElement('small');
      detail.textContent = [mode.model || mode.voice, mode.reason].filter(Boolean).join(' · ');
      item.append(dot, main, detail);
      list.append(item);
    }
  }
  function showVocab(recent) {
    const list = $('vocab');
    list.textContent = '';
    $('vocab-count').textContent = `${stats.languages} 种语言 / ${stats.phrases} 句`;
    if (!recent.length) { const empty = document.createElement('li'); empty.className = 'quiet'; empty.textContent = '还没学会任何话。'; list.append(empty); }
    for (const phrase of recent) {
      const item = document.createElement('li'), text = document.createElement('span'), meta = document.createElement('span');
      text.className = 'phrase'; text.textContent = phrase.text;
      meta.className = 'meta'; meta.textContent = `${phrase.language_name} · ${LEVEL_NAMES[phrase.level] || phrase.level}`;
      item.append(text, meta); list.append(item);
    }
  }
  async function refresh() {
    try {
      const state = await (await fetch('/api/state')).json();
      // 页面文件改过了：等它闲下来就刷新，免得开着旧页面配新服务
      if (pageVersion === null) pageVersion = state.page;
      else if (state.page && state.page !== pageVersion && phase === 'idle') { location.reload(); return; }
      if (phase === 'idle') {
        stats = state.stats;
        const was = awake;
        setWake(state);
        if (was !== awake || !restShown) { restShown = true; rest(); }
      }
      showModes(state.modes); showVocab(state.recent);
    } catch (error) { hint('连不上本地服务。先启动 sim/server.py。', true); }
  }
  $('reset').addEventListener('click', async () => {
    if (!confirm('清空词库？旧词库会留一份备份文件。')) return;
    await fetch('/api/reset', { method: 'POST' });
    $('last-text').textContent = $('last-language').textContent = $('last-level').textContent = $('last-say').textContent = $('last-stored').textContent = '—';
    refresh();
  });
  setInterval(refresh, 5000);

  refresh();
  requestAnimationFrame(frame);
  // 给自动检查用：能读到现在处于哪一步
  globalThis.teachSim = {
    get phase() { return phase; }, get stats() { return stats; }, get caption() { return caption; },
    // 把一段现成的声音当作刚录的音教给它：不用麦克风也能走完“录音 → 学舌”这条路
    teachBlob(blob) { return phase === 'idle' ? ask(() => fetch('/api/teach', { method: 'POST', headers: { 'Content-Type': blob.type || 'audio/webm' }, body: blob }), blob) : null; }
  };
})();
