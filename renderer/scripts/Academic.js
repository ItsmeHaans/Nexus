/* ============================================================
   academic.js — NikiPanel Academic Page
   + dual-write: academic tasks → /api/tasks (Notes)
   ============================================================ */

const API = 'http://127.0.0.1:8765';

const COLUMNS = {
  quiz: {
    label: 'Quiz/Exam', listEl: 'list-quiz',
    types: [
      { value: 'LEC', label: 'LEC', color: '#00C94B' },
      { value: 'LAB', label: 'LAB', color: '#FF3D00' },
    ]
  },
  aol: {
    label: 'AOL/Task', listEl: 'list-aol',
    types: [
      { value: 'Task', label: 'Task', color: '#FBBC04' },
      { value: 'AOL',  label: 'AOL',  color: '#7C4DFF' },
    ]
  },
  mentor: {
    label: 'Mentor/FP', listEl: 'list-mentor',
    types: [
      { value: 'Mentor', label: 'Mentor', color: '#0079FF' },
      { value: 'FP',     label: 'FP',     color: '#0079FF' },
    ]
  }
};

const SHORTCUTS_DEFAULT = [
  {
    id: 'binus-maya',
    label: 'Binus Maya', icon: '../assets/images/binus.png',
    bgLight: false, iconPad: false,
    path: 'https://lms.binus.ac.id/lms/dashboard'
  },
  {
    id: 'chatgpt',
    label: 'ChatGPT', icon: '../assets/vectors/gpt.svg',
    bgColor: '#34A853', iconPad: true,
    path: 'D:\Penyimpanan Utama\Desktop\ChatGPT (Hans).lnk'
  },
  {
    id: 'gemini',
    label: 'Gemini', icon: '../assets/vectors/gemini.svg',
    bgLight: true, iconPad: true,
    path: 'https://gemini.google.com/?hl=id'
  },
  {
    id: 'colab',
    label: 'Colab', icon: '../assets/vectors/colab.svg',
    bgLight: true, iconPad: true,
    path: 'https://colab.google/'
  },
  {
    id: 'ms-teams',
    label: 'MS Teams', icon: '../assets/vectors/teams.svg',
    bgLight: true, iconPad: true,
    path: null
  },
  {
    id: 'google-docs',
    label: 'Google Docs', icon: '../assets/vectors/docs.svg',
    bgLight: true, iconPad: true,
    path: 'https://docs.google.com/document/create'
  },
  {
    id: 'outlook',
    label: 'Outlook', icon: '../assets/vectors/outlook.svg',
    bgLight: true, iconPad: true,
    path: null
  },
  {
    id: 'google-meet',
    label: 'Google Meet', icon: '../assets/vectors/gmeet.svg',
    bgLight: true, iconPad: true,
    path: 'https://meet.google.com/landing'
  },
  {
    id: 'mentoring',
    label: 'Mentoring', icon: '../assets/vectors/mentor.svg',
    bgLight: true, iconPad: true,
    path: 'https://mentoring.apps.binus.ac.id/'
  }
];

/* ══════════════════════════════════════════
   NOTES SYNC HELPERS

   Academic tasks sync to /api/tasks on create/update/delete.
   task_id is stored on the academic task record.

   - submitTask (new)  → POST /api/tasks
   - submitTask (edit) → PUT  /api/tasks/:task_id  (or POST if missing)
   - deleteTask        → DELETE /api/tasks/:task_id
══════════════════════════════════════════ */

/**
 * Sync an academic task to Notes.
 * Pass the full saved academic task (with id, title, due_date, link, task_id).
 * Returns the notes task_id (or null on failure).
 */
async function syncToNotes(academicTask) {
  const payload = {
    title: academicTask.title,
    date:  academicTask.due_date,           // Notes uses date-only (YYYY-MM-DD)
    link:  academicTask.link || null,
  };

  // UPDATE existing notes task
  if (academicTask.task_id) {
    try {
      const res = await fetch(`${API}/api/tasks/${academicTask.task_id}`, {
        method:  'PUT',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify(payload),
      });
      if (res.ok) return academicTask.task_id;
      // Fall through to POST if task no longer exists
    } catch (e) {
      console.warn('[Academic→Notes] PUT failed, retrying as POST', e);
    }
  }

  // CREATE new notes task
  try {
    const res = await fetch(`${API}/api/tasks`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`status ${res.status}`);
    const created = await res.json();
    // Persist task_id back onto the academic task record
    await patchAcademicTaskId(academicTask.id, created.id);
    return created.id;
  } catch (e) {
    console.warn('[Academic→Notes] POST failed', e);
    return null;
  }
}

/**
 * Delete the linked Notes task.
 */
async function deleteFromNotes(taskId) {
  if (!taskId) return;
  try {
    await fetch(`${API}/api/tasks/${taskId}`, { method: 'DELETE' });
  } catch (e) {
    console.warn('[Academic→Notes] DELETE failed', e);
  }
}

/**
 * Persist task_id on the academic task record (fire-and-forget).
 */
async function patchAcademicTaskId(academicId, notesTaskId) {
  try {
    await fetch(`${API}/api/academic/tasks/${academicId}`, {
      method:  'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ task_id: notesTaskId }),
    });
  } catch (e) {
    console.warn('[Academic] patchAcademicTaskId failed', e);
  }
}

// ── Shortcut path storage ──────────────────────────────────────
const STORAGE_KEY = 'nikipanel_shortcut_paths';

function loadStoredPaths() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
  } catch { return {}; }
}

function savePath(id, path) {
  const stored = loadStoredPaths();
  stored[id] = path;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
}

function getShortcuts() {
  const stored = loadStoredPaths();
  return SHORTCUTS_DEFAULT.map(s => ({
    ...s,
    path: (id => id in stored ? stored[id] : s.path)(s.id)
  }));
}

// ── Detect path type & launch ──────────────────────────────────
function isWebUrl(path) {
  if (!path) return false;
  return /^https?:\/\//i.test(path.trim());
}

function launchPath(path) {
  if (!path) {
    console.warn('[academic] path not set');
    return;
  }
  const panel = window.nikipanel ?? window.top?.nikipanel;
  if (isWebUrl(path)) {
    if (panel?.openExternal) panel.openExternal(path);
    else window.open(path, '_blank');
  } else {
    if (panel?.openPath) panel.openPath(path);
    else if (panel?.openExternal) panel.openExternal(path);
    else console.warn('[academic] nikipanel not available, path:', path);
  }
}

// ── State ──────────────────────────────────────────────────────
let activeCol    = null;
let selectedType = null;
let editingId    = null;
let ctxTask      = null;
let pathEditorShortcut = null;

// ── Helpers ────────────────────────────────────────────────────
function escHtml(str) {
  return String(str).replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function formatDate(dateStr) {
  if (!dateStr) return { day: '--', month: '--' };
  const d = new Date(dateStr);
  return {
    day:   String(d.getDate()).padStart(2, '0'),
    month: String(d.getMonth() + 1).padStart(2, '0')
  };
}

// ── Render: task card ──────────────────────────────────────────
function createTaskItem(task, colId, index) {
  const { day, month } = formatDate(task.due_date);
  const typeCfg = COLUMNS[colId]?.types.find(t => t.value === task.type);
  const color   = typeCfg?.color ?? '#0079FF';

  const el = document.createElement('div');
  el.className = 'task-item' + (task.link ? ' has-link' : '');
  el.style.background = color;
  el.style.animationDelay = `${0.1 + index * 0.065}s`;
  el.dataset.id    = task.id;
  el.dataset.colId = colId;

  el.innerHTML = `
    <span class="task-name">${escHtml(task.title)}</span>
    <div class="task-date">
      <span class="day">${day}</span>
      <span class="month">${month}</span>
    </div>
  `;

  el.addEventListener('click', e => {
    e.stopPropagation();
    if (task.link) launchPath(task.link);
  });

  el.addEventListener('contextmenu', e => {
    e.preventDefault();
    e.stopPropagation();
    showCtxMenu(e.clientX, e.clientY, task, colId);
  });

  return el;
}

// ── Render: column ─────────────────────────────────────────────
function renderColumn(colId, tasks) {
  const listEl = document.getElementById(COLUMNS[colId].listEl);
  listEl.innerHTML = '';
  if (!tasks?.length) {
    const p = document.createElement('p');
    p.className = 'empty-state';
    p.textContent = 'No tasks yet';
    listEl.appendChild(p);
    return;
  }
  tasks.forEach((task, i) => listEl.appendChild(createTaskItem(task, colId, i)));
}

// ── Fetch ──────────────────────────────────────────────────────
async function fetchTasks() {
  try {
    const res  = await fetch(`${API}/api/academic/tasks`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderColumn('quiz',   data.quiz   || []);
    renderColumn('aol',    data.aol    || []);
    renderColumn('mentor', data.mentor || []);
  } catch (err) {
    console.error('[academic] fetchTasks:', err);
    ['quiz','aol','mentor'].forEach(c => renderColumn(c, []));
  }
}

// ── Shortcuts ──────────────────────────────────────────────────
function renderShortcuts() {
  const row = document.getElementById('shortcuts-row');
  row.innerHTML = '';

  getShortcuts().forEach(s => {
    const btn = document.createElement('button');
    const cls = ['shortcut-btn'];
    if (s.bgLight)  cls.push('bg-light');
    if (s.iconPad)  cls.push('icon-pad');
    btn.className = cls.join(' ');
    btn.setAttribute('data-label', s.label);
    btn.setAttribute('data-shortcut-id', s.id);
    if (s.bgColor) btn.style.background = s.bgColor;
    if (!s.path) btn.classList.add('path-unset');

    const img = document.createElement('img');
    img.src = s.icon;
    img.alt = s.label;
    img.draggable = false;
    btn.appendChild(img);

    btn.addEventListener('click', () => launchPath(s.path));
    btn.addEventListener('contextmenu', e => {
      e.preventDefault();
      e.stopPropagation();
      openPathEditor(s.id, s.label, s.path, btn, e.clientX, e.clientY);
    });

    row.appendChild(btn);
  });
}

// ── Path Editor Mini Popup ─────────────────────────────────────
function injectPathEditorDOM() {
  if (document.getElementById('path-editor-overlay')) return;

  const overlay = document.createElement('div');
  overlay.id = 'path-editor-overlay';
  overlay.style.cssText = `display:none; position:fixed; inset:0; z-index:9998; background:transparent;`;
  overlay.addEventListener('click', closePathEditor);
  document.body.appendChild(overlay);

  const popup = document.createElement('div');
  popup.id = 'path-editor-popup';
  popup.innerHTML = `
    <div class="pe-header">
      <span class="pe-icon">🔗</span>
      <span class="pe-title" id="pe-title">Edit Path</span>
    </div>
    <div class="pe-type-hint" id="pe-type-hint"></div>
    <input class="pe-input" id="pe-input" type="text"
      placeholder="URL (https://...) or local path / .lnk"
      autocomplete="off" spellcheck="false"/>
    <div class="pe-actions">
      <button class="pe-btn-cancel" id="pe-btn-cancel">Cancel</button>
      <button class="pe-btn-save"   id="pe-btn-save">Save</button>
    </div>
  `;
  popup.addEventListener('click', e => e.stopPropagation());
  document.body.appendChild(popup);

  const style = document.createElement('style');
  style.textContent = `
    #path-editor-popup {
      display: none; position: fixed; z-index: 9999;
      min-width: 300px; max-width: 380px;
      background: rgba(3,14,40,1);
      border: 1px solid rgba(255,255,255,0.12);
      border-radius: 12px; padding: 14px 16px 12px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.6), 0 2px 8px rgba(0,0,0,0.4);
      animation: pe-pop .18s cubic-bezier(.34,1.56,.64,1) forwards;
    }
    @keyframes pe-pop {
      from { opacity:0; transform:scale(.88) translateY(-6px); }
      to   { opacity:1; transform:scale(1)   translateY(0); }
    }
    .pe-header { display:flex; align-items:center; gap:7px; margin-bottom:10px; }
    .pe-icon { font-size:15px; line-height:1; }
    .pe-title { font-family:inherit; font-size:13px; font-weight:600; color:#e8e8e8; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .pe-type-hint { font-size:11px; color:#888; margin-bottom:8px; min-height:14px; transition:color .2s; }
    .pe-type-hint.is-web  { color:#00C94B; }
    .pe-type-hint.is-path { color:#FBBC04; }
    .pe-input { width:100%; box-sizing:border-box; background:#111115; border:1px solid rgba(255,255,255,0.1); border-radius:7px; color:#e8e8e8; font-size:12px; font-family:'Consolas','Monaco',monospace; padding:8px 10px; outline:none; transition:border-color .2s; }
    .pe-input:focus { border-color:rgba(0,121,255,0.6); }
    .pe-actions { display:flex; justify-content:flex-end; gap:8px; margin-top:10px; }
    .pe-btn-cancel, .pe-btn-save { border:none; border-radius:7px; font-size:12px; font-weight:600; padding:6px 14px; cursor:pointer; transition:opacity .15s, transform .1s; }
    .pe-btn-cancel:hover, .pe-btn-save:hover { opacity:.85; }
    .pe-btn-cancel:active, .pe-btn-save:active { transform:scale(.96); }
    .pe-btn-cancel { background:rgba(255,255,255,0.07); color:#aaa; }
    .pe-btn-save { background:#0079FF; color:#fff; }
    .shortcut-btn.path-unset { opacity:0.55; position:relative; }
    .shortcut-btn.path-unset::after { content:''; position:absolute; inset:0; border-radius:inherit; border:1.5px dashed rgba(255,255,255,0.3); pointer-events:none; }
  `;
  document.head.appendChild(style);

  document.getElementById('pe-input').addEventListener('input', updateTypeHint);
  document.getElementById('pe-btn-cancel').addEventListener('click', closePathEditor);
  document.getElementById('pe-btn-save').addEventListener('click', savePathEditor);
  document.getElementById('pe-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') savePathEditor();
    if (e.key === 'Escape') closePathEditor();
  });
}

function updateTypeHint() {
  const val  = document.getElementById('pe-input').value.trim();
  const hint = document.getElementById('pe-type-hint');
  if (!val) {
    hint.textContent = '';
    hint.className   = 'pe-type-hint';
  } else if (isWebUrl(val)) {
    hint.textContent = '🌐 Web URL';
    hint.className   = 'pe-type-hint is-web';
  } else {
    hint.textContent = '📂 Local path / app';
    hint.className   = 'pe-type-hint is-path';
  }
}

function openPathEditor(shortcutId, label, currentPath, btnEl, cx, cy) {
  injectPathEditorDOM();
  pathEditorShortcut = { id: shortcutId, label };
  document.getElementById('pe-title').textContent = label;
  const input = document.getElementById('pe-input');
  input.value = currentPath || '';
  updateTypeHint();

  const overlay = document.getElementById('path-editor-overlay');
  const popup   = document.getElementById('path-editor-popup');
  overlay.style.display = 'block';
  popup.style.display   = 'block';
  popup.style.animation = 'none';
  popup.offsetHeight;
  popup.style.animation = '';

  requestAnimationFrame(() => {
    const pw = popup.offsetWidth, ph = popup.offsetHeight;
    let x = cx + 8, y = cy + 8;
    if (x + pw > window.innerWidth  - 12) x = cx - pw - 8;
    if (y + ph > window.innerHeight - 12) y = cy - ph - 8;
    x = Math.max(8, x); y = Math.max(8, y);
    popup.style.left = `${x}px`;
    popup.style.top  = `${y}px`;
    setTimeout(() => input.focus(), 50);
  });
}

function closePathEditor() {
  const overlay = document.getElementById('path-editor-overlay');
  const popup   = document.getElementById('path-editor-popup');
  if (overlay) overlay.style.display = 'none';
  if (popup)   popup.style.display   = 'none';
  pathEditorShortcut = null;
}

function savePathEditor() {
  if (!pathEditorShortcut) return;
  const val = document.getElementById('pe-input').value.trim();
  savePath(pathEditorShortcut.id, val || null);
  closePathEditor();
  renderShortcuts();
}

// ── Context Menu (tasks) ───────────────────────────────────────
function showCtxMenu(x, y, task, colId) {
  ctxTask = { ...task, colId };
  const menu = document.getElementById('ctx-menu');
  menu.style.display = 'block';
  menu.style.animation = 'none';
  menu.offsetHeight;
  menu.style.animation = '';

  requestAnimationFrame(() => {
    const mw = menu.offsetWidth, mh = menu.offsetHeight;
    menu.style.left = `${Math.min(x, window.innerWidth  - mw - 8)}px`;
    menu.style.top  = `${Math.min(y, window.innerHeight - mh - 8)}px`;
  });
}

function hideCtxMenu() {
  document.getElementById('ctx-menu').style.display = 'none';
  ctxTask = null;
}

async function deleteTask(id, notesTaskId) {
  try {
    // Delete from Notes first
    await deleteFromNotes(notesTaskId);

    const res = await fetch(`${API}/api/academic/tasks/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    fetchTasks();
  } catch (err) { console.error('[academic] deleteTask:', err); }
}

// ── Modal ──────────────────────────────────────────────────────
function openModal(colId, taskData = null) {
  activeCol    = colId;
  selectedType = taskData?.type ?? null;
  editingId    = taskData?.id   ?? null;

  document.getElementById('modal-title-text').textContent =
    taskData ? 'Edit Task' : `New ${COLUMNS[colId].label} Task`;
  document.getElementById('btn-submit').textContent =
    taskData ? 'Save Changes' : 'Add Task';

  document.getElementById('input-title').value = taskData?.title    ?? '';
  document.getElementById('input-date').value  = taskData?.due_date ?? '';
  document.getElementById('input-link').value  = taskData?.link     ?? '';

  const selector = document.getElementById('type-selector');
  selector.innerHTML = '';
  COLUMNS[colId].types.forEach(t => {
    const btn = document.createElement('button');
    btn.className        = 'type-option' + (t.value === selectedType ? ' selected' : '');
    btn.textContent      = t.label;
    btn.style.background = t.color;
    btn.dataset.value    = t.value;
    btn.addEventListener('click', () => {
      selector.querySelectorAll('.type-option').forEach(b => b.classList.remove('selected'));
      btn.classList.add('selected');
      selectedType = t.value;
    });
    selector.appendChild(btn);
  });

  document.getElementById('modal-overlay').classList.add('open');
  setTimeout(() => document.getElementById('input-title').focus(), 280);
}

function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
  activeCol = selectedType = editingId = null;
}

async function submitTask() {
  const title = document.getElementById('input-title').value.trim();
  const date  = document.getElementById('input-date').value;
  const link  = document.getElementById('input-link').value.trim();

  if (!title)        { shakeEl('input-title');   return; }
  if (!date)         { shakeEl('input-date');     return; }
  if (!selectedType) { shakeEl('type-selector'); return; }

  const payload = { title, due_date: date, link: link || null, type: selectedType, column: activeCol };

  try {
    const url    = editingId ? `${API}/api/academic/tasks/${editingId}` : `${API}/api/academic/tasks`;
    const method = editingId ? 'PUT' : 'POST';
    const res    = await fetch(url, {
      method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const saved = await res.json();

    // Sync to Notes — pass task_id if editing so we update the same note task
    if (editingId) {
      // Find the current task_id from the existing data (ctxTask might have it,
      // or we fetch from the saved response)
      const notesTaskId = saved.task_id ?? ctxTask?.task_id ?? null;
      await syncToNotes({ ...saved, task_id: notesTaskId });
    } else {
      await syncToNotes(saved);
    }

    closeModal();
    fetchTasks();
  } catch (err) { console.error('[academic] submitTask:', err); }
}

function shakeEl(id) {
  const el = document.getElementById(id);
  if (!el) return;
  el.style.borderColor = '#FF3D00';
  el.animate([
    { transform: 'translateX(0)' },
    { transform: 'translateX(-5px)' },
    { transform: 'translateX(5px)' },
    { transform: 'translateX(-5px)' },
    { transform: 'translateX(0)' }
  ], { duration: 300, easing: 'ease' });
  setTimeout(() => el.style.borderColor = '', 800);
}

// ── Events ─────────────────────────────────────────────────────
function bindEvents() {
  document.querySelectorAll('.btn-add').forEach(btn =>
    btn.addEventListener('click', () => openModal(btn.dataset.col))
  );
  document.getElementById('btn-cancel').addEventListener('click', closeModal);
  document.getElementById('btn-submit').addEventListener('click', submitTask);
  document.getElementById('modal-overlay').addEventListener('click', e => {
    if (e.target === e.currentTarget) closeModal();
  });

  document.getElementById('ctx-edit').addEventListener('click', () => {
    if (!ctxTask) return;
    const t = { ...ctxTask };
    hideCtxMenu();
    openModal(t.colId, t);
  });
  document.getElementById('ctx-delete').addEventListener('click', () => {
    if (!ctxTask) return;
    const id = ctxTask.id;
    const notesTaskId = ctxTask.task_id ?? null;
    hideCtxMenu();
    deleteTask(id, notesTaskId);
  });

  document.addEventListener('click', e => {
    const menu = document.getElementById('ctx-menu');
    if (menu && !menu.contains(e.target)) hideCtxMenu();
  });
  document.addEventListener('contextmenu', e => {
    if (!e.target.closest('.task-item')) hideCtxMenu();
    if (!e.target.closest('.shortcut-btn') && !e.target.closest('#path-editor-popup')) {
      closePathEditor();
    }
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { closeModal(); hideCtxMenu(); closePathEditor(); }
    if (e.key === 'Enter' && document.getElementById('modal-overlay').classList.contains('open')) submitTask();
  });
}

// ── Init ───────────────────────────────────────────────────────
function initPage() {
  renderShortcuts();
  fetchTasks();
  bindEvents();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initPage);
} else {
  initPage();
}