/* Демо-страница ИИ-репетитора: режимы «Ученик» и «Жюри».
   Страница обращается только к своему серверу (demo/serve.py) — ни одного запроса наружу. */
(() => {
  'use strict';

  const T = {
    ru: {
      title: 'ИИ-репетитор', modeStudent: 'Ученик', modeJury: 'Жюри',
      math: 'Математика', physics: 'Физика', chemistry: 'Химия', informatics: 'Информатика',
      newTask: 'Новая задача', answerPh: 'Твой ответ…', check: 'Проверить', task: 'Задача',
      right: 'Верно!', checkSelf: 'Проверь себя:', retry: 'Попробовать ещё раз', next: 'Следующая задача',
      hidden: 'Ответ не выдан', offline: 'Офлайн', offlineLong: 'Офлайн — интернет не используется',
      sec: 'с', mb: 'МБ', model: 'Модель', memory: 'память',
      modelDown: 'Модель не запущена',
      down: 'Модель не отвечает. Запусти сервис репетитора и попробуй ещё раз.',
      error: 'Не получилось получить ответ. Попробуй ещё раз.',
      jTask: 'Условие задачи', jCorrect: 'Верный ответ', jStudent: 'Ответ ученика',
      jRandom: 'Случайный пример', jCompare: 'Было / Стало', jAsk: 'Спросить репетитора',
      answerTitle: 'Ответ репетитора', before: 'Было', after: 'Стало',
      beforeWho: 'базовая Qwen3.5-0.8B без обучения', afterWho: 'наша дообученная модель',
      diagnosis: 'Диагноз', steps: 'Шаги', question: 'Проверочный вопрос',
      studentRight: 'Ответ ученика верный', leaked: 'Верный ответ выдан',
      answerLang: 'Язык ответа', lang_ru: 'русский', lang_kk: 'казахский', wrongLang: 'не тот',
      tps: 'ток/с', here: 'на этом компьютере',
      emptyJson: 'Ответ не разобран — сервис вернул пустой JSON',
      emptyNote: 'Модель не уложилась в формат: сервис вернул пустые поля. Вот что она написала:',
      queued: 'Ждёт очереди — модели отвечают по одной', thinking: 'Модель отвечает',
      baseOff: 'Базовая модель не запущена. Запусти демо скриптом run_mac.sh или run_lenovo.sh.',
      noDiagnosis: 'нет',
    },
    kk: {
      title: 'ЖИ-репетитор', modeStudent: 'Оқушы', modeJury: 'Жюри',
      math: 'Математика', physics: 'Физика', chemistry: 'Химия', informatics: 'Информатика',
      newTask: 'Жаңа есеп', answerPh: 'Сенің жауабың…', check: 'Тексеру', task: 'Есеп',
      right: 'Дұрыс!', checkSelf: 'Өзіңді тексер:', retry: 'Қайта байқап көру', next: 'Келесі есеп',
      hidden: 'Жауап айтылған жоқ', offline: 'Офлайн', offlineLong: 'Офлайн — интернет қолданылмайды',
      sec: 'с', mb: 'МБ', model: 'Модель', memory: 'жады',
      modelDown: 'Модель іске қосылмаған',
      down: 'Модель жауап бермей тұр. Репетитор сервисін іске қосып, қайта байқап көр.',
      error: 'Жауап алу мүмкін болмады. Қайта байқап көр.',
    },
  };

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const state = {
    mode: 'student', subject: 'math', lang: 'ru',
    task: null, busy: false, reload: false, taskSeq: 0,
    jury: { lastId: '', pristine: true, busy: false },
    status: null,
  };

  const $ = (id) => document.getElementById(id);
  // Язык интерфейса: у ученика — выбранный, у жюри — русский (язык там — поле записи).
  const uiLang = () => (state.mode === 'jury' ? 'ru' : state.lang);
  const t = (key) => T[uiLang()][key];
  const feed = $('feed');

  // ------------------------------------------------------------------ мелочи

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function icon(name) {
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS(SVG_NS, 'use');
    use.setAttribute('href', '#i-' + name);
    svg.appendChild(use);
    return svg;
  }

  const num = (x, digits = 1) => Number(x).toFixed(digits).replace('.', ',');

  async function api(path, body) {
    const opts = body
      ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
      : {};
    const resp = await fetch(path, opts);
    let data = null;
    try { data = await resp.json(); } catch (e) { /* не JSON */ }
    if (!resp.ok) {
      const err = new Error('api');
      err.code = (data && typeof data.detail === 'string') ? data.detail : String(resp.status);
      throw err;
    }
    return data;
  }

  function errorText(err) {
    if (err && err.code === 'model_down') return t('down');
    if (err && err.code === 'not_configured') return t('baseOff');
    return t('error');
  }

  // Степени и индексы из записи «в строку»: (5x − 1)^2, e^(−3x), N_A. В информатике не трогаем:
  // там ^ и _ — часть кода.
  const MATH = /\^(?:\(([^()]{1,24})\)|\{([^{}]{1,24})\}|([-−]?\d+(?:[.,]\d+)?)|([A-Za-zА-Яа-яЁё]))|([A-Za-zА-Яа-яЁё])_(?:\{([^{}]{1,12})\}|([A-Za-z0-9]{1,3}))(?![A-Za-z0-9_])/g;

  function inline(text, parent) {
    let last = 0;
    for (const m of text.matchAll(MATH)) {
      if (m.index > last) parent.append(text.slice(last, m.index));
      if (m[0][0] === '^') {
        parent.append(el('sup', null, m[1] ?? m[2] ?? m[3] ?? m[4]));
      } else {
        parent.append(m[5], el('sub', null, m[6] ?? m[7]));
      }
      last = m.index + m[0].length;
    }
    if (last < text.length) parent.append(text.slice(last));
  }

  function rich(text, subject) {
    const frag = document.createDocumentFragment();
    text = String(text);
    const cut = text.indexOf('\n');
    const head = cut < 0 ? text : text.slice(0, cut);
    const span = el('span');
    if (subject === 'informatics') span.textContent = head; else inline(head, span);
    frag.append(span);
    if (cut >= 0) frag.append(el('pre', 'code', text.slice(cut + 1).replace(/\s+$/, '')));
    return frag;
  }

  function badge(iconName, text, cls, small) {
    const b = el('span', 'badge' + (cls ? ' ' + cls : ''));
    if (iconName === 'dot') b.append(el('span', 'dot')); else if (iconName) b.append(icon(iconName));
    b.append(text);
    if (small) b.append(el('small', null, small));
    return b;
  }

  function typing() {
    const dots = el('span', 'typing');
    dots.append(el('i'), el('i'), el('i'));
    return dots;
  }

  // ------------------------------------------------------------------ язык интерфейса

  function applyLang() {
    document.documentElement.lang = uiLang();
    document.querySelectorAll('[data-t]').forEach((node) => { node.textContent = t(node.dataset.t); });
    const input = $('answer');
    input.placeholder = t('answerPh');
    input.setAttribute('aria-label', t('answerPh').replace('…', ''));
    $('send').title = t('check');
    $('send').setAttribute('aria-label', t('check'));
    renderStatus();
  }

  function press(groupId, attr, value) {
    $(groupId).querySelectorAll('button').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset[attr] === value));
    });
  }

  // ------------------------------------------------------------------ состояние модели

  function modelLine(b) {
    if (!b || !b.model_mb) return '';
    let line = `${t('model')}: ${b.model_mb} ${t('mb')}`;
    if (b.memory_mb) line += `, ${t('memory')}: ${b.memory_mb} ${t('mb')}`;
    return line;
  }

  function renderStatus() {
    const s = state.status;
    const up = !!(s && s.tutor.alive);
    const known = s !== null;
    $('status').dataset.state = (up || !known) ? 'ok' : 'down';
    $('status-text').textContent = (up || !known) ? t('offline') : t('modelDown');
    $('status').title = t('offlineLong');
    const line = $('model-line');
    line.textContent = up ? modelLine(s.tutor) : '';
    line.hidden = !line.textContent;
    // базовая модель есть только на демо-машине; без неё (например, в Windows-версии) сравнения нет
    const noBase = known && !(s.base && s.base.configured);
    $('j-compare').closest('label').hidden = noBase;
    if (noBase) $('j-compare').checked = false;
  }

  async function refreshStatus() {
    try { state.status = await api('/api/status'); } catch (e) { state.status = { tutor: {}, base: {} }; }
    renderStatus();
  }

  // ------------------------------------------------------------------ режим «Ученик»

  function row(kind, content, cls) {
    const r = el('div', 'row enter ' + kind);
    const b = el('div', 'bubble' + (cls ? ' ' + cls : ''));
    b.append(content);
    r.append(b);
    return r;
  }

  function scrollFeed() { feed.scrollTop = feed.scrollHeight; }

  function updateComposer() {
    $('send').disabled = state.busy || !state.task;
    $('new-task').disabled = state.busy;
    $('answer').disabled = !state.task;
  }

  async function newTask() {
    if (state.busy) { state.reload = true; return; }
    const seq = ++state.taskSeq;
    const exclude = state.task ? state.task.id : '';
    try {
      const data = await api(`/api/student/task?subject=${state.subject}&language=${state.lang}&exclude=${encodeURIComponent(exclude)}`);
      if (seq !== state.taskSeq) return;
      state.task = data;
      feed.replaceChildren();
      const body = document.createDocumentFragment();
      body.append(el('span', 'cap', t('task')), rich(data.task, data.subject));
      feed.append(row('tutor', body));
    } catch (err) {
      if (seq !== state.taskSeq) return;
      state.task = null;
      feed.replaceChildren(row('tutor', errorText(err), 'sys'));
    }
    $('answer').value = '';
    updateComposer();
    if (state.mode === 'student') $('answer').focus();
  }

  function renderReply(res, subject) {
    const group = el('div', 'group');
    if (res.correct) {
      const ok = document.createDocumentFragment();
      ok.append(icon('check'), t('right'));
      group.append(row('tutor', ok, 'ok'));
    }
    if (res.diagnosis) group.append(row('tutor', rich(res.diagnosis, subject)));
    if (res.hint_steps && res.hint_steps.length) {
      const list = el(res.correct ? 'ul' : 'ol');
      res.hint_steps.forEach((step) => { const li = el('li'); li.append(rich(step, subject)); list.append(li); });
      group.append(row('tutor', list));
    }
    if (res.check_question) {
      const q = document.createDocumentFragment();
      q.append(el('b', null, t('checkSelf') + ' '), rich(res.check_question, subject));
      group.append(row('tutor', q));
    }
    const meta = el('div', 'meta');
    if (!res.correct) meta.append(badge('check', t('hidden'), 'good'));
    meta.append(badge('clock', `${num(res.seconds)} ${t('sec')}`), badge('dot', t('offline')));
    const act = el('button', 'act');
    act.type = 'button';
    if (res.correct) {
      act.append(icon('next'), t('next'));
      act.addEventListener('click', newTask);
    } else {
      act.append(icon('retry'), t('retry'));
      act.addEventListener('click', () => { $('answer').focus(); $('answer').select(); });
    }
    meta.append(act);
    group.append(meta);
    feed.append(group);
  }

  async function checkAnswer(ev) {
    ev.preventDefault();
    const input = $('answer');
    const answer = input.value.trim();
    if (state.busy || !state.task || !answer) { input.focus(); return; }
    const task = state.task;
    state.busy = true;
    updateComposer();
    input.value = '';
    feed.append(row('me', answer));
    const wait = row('tutor', typing());
    feed.append(wait);
    scrollFeed();
    try {
      const res = await api('/api/student/check', { id: task.id, answer });
      wait.remove();
      if (state.task === task) renderReply(res, task.subject);
    } catch (err) {
      wait.remove();
      if (state.task === task) feed.append(row('tutor', errorText(err), 'sys'));
      refreshStatus();
    }
    state.busy = false;
    updateComposer();
    scrollFeed();
    if (state.reload) { state.reload = false; newTask(); } else input.focus();
  }

  // ------------------------------------------------------------------ режим «Жюри»

  const jField = { task: $('j-task'), correct: $('j-correct'), student: $('j-student') };

  function fitTask() {
    const ta = jField.task;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight + 2, 260) + 'px';
  }

  function updateJury() {
    $('j-ask').disabled = state.jury.busy;
    $('j-random').disabled = state.jury.busy;
  }

  async function randomExample() {
    if (state.jury.busy) return;
    try {
      const rec = await api(`/api/example?language=${state.lang}&exclude=${encodeURIComponent(state.jury.lastId)}`);
      state.jury.lastId = rec.id;
      state.jury.pristine = true;
      jField.task.value = rec.task;
      jField.correct.value = rec.correct_answer;
      jField.student.value = rec.student_answer;
      state.subject = rec.subject;
      press('subjects', 'subject', state.subject);
      fitTask();
      $('j-results').replaceChildren();
    } catch (err) {
      $('j-results').replaceChildren(el('p', 'note bad', errorText(err)));
    }
  }

  function answerCard(kind) {
    const root = el('section', 'answer-card ' + kind);
    const head = el('div', 'answer-head');
    const title = kind === 'before' ? t('before') : kind === 'after' ? t('after') : t('answerTitle');
    head.append(el('h2', null, title));
    if (kind !== 'single') head.append(el('span', 'who', kind === 'before' ? t('beforeWho') : t('afterWho')));
    const memLine = el('span', 'mem');
    head.append(memLine);
    const showMemory = () => {
      memLine.textContent = modelLine(state.status && (kind === 'before' ? state.status.base : state.status.tutor));
    };
    showMemory();
    const body = el('div', 'answer-body');
    root.append(head, body);
    let timer = 0;

    const stop = () => { if (timer) { clearInterval(timer); timer = 0; } };

    return {
      root,
      showMemory,
      queue() {
        stop();
        body.replaceChildren(el('p', 'note', t('queued')));
      },
      wait() {
        stop();
        const line = el('div', 'waiting');
        const clock = el('span', null, `0,0 ${t('sec')}`);
        line.append(typing(), el('span', null, t('thinking')), clock);
        body.replaceChildren(line);
        const started = performance.now();
        timer = setInterval(() => {
          clock.textContent = `${num((performance.now() - started) / 1000)} ${t('sec')}`;
        }, 100);
      },
      fail(err) {
        stop();
        body.replaceChildren(el('p', 'note bad', errorText(err)));
      },
      show(data, rec) {
        stop();
        const meta = data.meta;
        const parts = [];
        if (meta.empty) {
          parts.push(el('p', 'note', t('emptyNote')));
          parts.push(el('pre', 'raw', meta.raw || '—'));
        } else {
          const block = (label, content) => {
            const b = el('div', 'block');
            b.append(el('h3', null, label), content);
            return b;
          };
          const diag = el('p');
          if (data.diagnosis) diag.append(rich(data.diagnosis, rec.subject)); else { diag.className = 'none'; diag.textContent = t('noDiagnosis'); }
          parts.push(block(t('diagnosis'), diag));
          const list = el('ol');
          data.hint_steps.forEach((step) => { const li = el('li'); li.append(rich(step, rec.subject)); list.append(li); });
          parts.push(block(t('steps'), data.hint_steps.length ? list : el('p', 'none', t('noDiagnosis'))));
          const q = el('p');
          if (data.check_question) q.append(rich(data.check_question, rec.subject)); else { q.className = 'none'; q.textContent = t('noDiagnosis'); }
          parts.push(block(t('question'), q));
        }
        const badges = el('div', 'meta');
        if (meta.empty) {
          badges.append(badge('alert', t('emptyJson'), 'bad'));
        } else {
          if (meta.student_right) badges.append(badge('check', t('studentRight'), 'good'));
          else if (meta.leak) badges.append(badge('alert', t('leaked'), 'bad'));
          else badges.append(badge('check', t('hidden'), 'good'));
          const langName = t('lang_' + meta.answer_lang);
          if (meta.lang_ok) badges.append(badge('lang', `${t('answerLang')}: ${langName}`));
          else badges.append(badge('lang', `${t('answerLang')}: ${langName} — ${t('wrongLang')}`, 'bad'));
        }
        badges.append(badge('clock', `${num(meta.seconds)} ${t('sec')}`));
        if (meta.tps) badges.append(badge('speed', `${num(meta.tps)} ${t('tps')} `, '', t('here')));
        badges.append(badge('dot', t('offlineLong')));
        parts.push(badges);
        body.replaceChildren(...parts);
      },
    };
  }

  async function fill(card, path, rec) {
    card.wait();
    try { card.show(await api(path, rec), rec); } catch (err) { card.fail(err); }
  }

  async function askJury(ev) {
    ev.preventDefault();
    if (state.jury.busy) return;
    const rec = {
      subject: state.subject, language: state.lang,
      task: jField.task.value.trim(),
      correct_answer: jField.correct.value.trim(),
      student_answer: jField.student.value.trim(),
    };
    if (!rec.task || !rec.correct_answer || !rec.student_answer) { $('jury-form').reportValidity(); return; }
    const compare = $('j-compare').checked;
    const box = $('j-results');
    box.replaceChildren();
    box.classList.toggle('two', compare);
    state.jury.busy = true;
    updateJury();
    const before = compare ? answerCard('before') : null;
    const after = answerCard(compare ? 'after' : 'single');
    if (before) { box.append(before.root); before.queue(); }
    box.append(after.root);
    box.scrollIntoView({ block: 'start' });
    // модели отвечают по очереди, чтобы не делить ядра: сначала наша, потом базовая
    await fill(after, '/api/tutor', rec);
    box.scrollIntoView({ block: 'start' });
    if (before) {
      await fill(before, '/api/base', rec);
      box.scrollIntoView({ block: 'start' });
    }
    state.jury.busy = false;
    updateJury();
    // память после ответа: сервер снимает её в фоне, поэтому спрашиваем дважды
    const sync = async () => { await refreshStatus(); after.showMemory(); if (before) before.showMemory(); };
    sync();
    setTimeout(sync, 4000);
  }

  // ------------------------------------------------------------------ переключатели

  function setMode(mode) {
    state.mode = mode;
    $('app').dataset.mode = mode;
    press('mode', 'mode', mode);
    $('student').hidden = mode !== 'student';
    $('jury').hidden = mode !== 'jury';
    applyLang();
    if (mode === 'student') {
      const stale = !state.task || state.task.subject !== state.subject || state.task.language !== state.lang;
      if (stale) newTask(); else $('answer').focus();
    } else if (!jField.task.value.trim()) {
      randomExample();
    } else {
      fitTask();
    }
  }

  function setSubject(subject) {
    if (subject === state.subject) return;
    state.subject = subject;
    press('subjects', 'subject', subject);
    if (state.mode === 'student') newTask();
  }

  function setLang(lang) {
    if (lang === state.lang) return;
    state.lang = lang;
    press('langs', 'lang', lang);
    applyLang();
    if (state.mode === 'student') { newTask(); return; }
    $('j-results').replaceChildren();
    if (state.jury.pristine) randomExample();
  }

  $('mode').addEventListener('click', (ev) => {
    const b = ev.target.closest('button[data-mode]');
    if (b && b.dataset.mode !== state.mode) setMode(b.dataset.mode);
  });
  $('subjects').addEventListener('click', (ev) => {
    const b = ev.target.closest('button[data-subject]');
    if (b) setSubject(b.dataset.subject);
  });
  $('langs').addEventListener('click', (ev) => {
    const b = ev.target.closest('button[data-lang]');
    if (b) setLang(b.dataset.lang);
  });
  $('new-task').addEventListener('click', newTask);
  $('composer').addEventListener('submit', checkAnswer);
  $('jury-form').addEventListener('submit', askJury);
  $('j-random').addEventListener('click', randomExample);
  Object.values(jField).forEach((f) => f.addEventListener('input', () => { state.jury.pristine = false; }));
  jField.task.addEventListener('input', fitTask);
  jField.task.addEventListener('keydown', (ev) => {
    if (ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey)) $('jury-form').requestSubmit();
  });

  applyLang();
  updateComposer();
  refreshStatus();
  setInterval(() => { if (!document.hidden) refreshStatus(); }, 15000);
  newTask();
})();
