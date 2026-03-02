// ============================================================
// preload.js — Jembatan IPC (Main Process ↔ Renderer)
//
// File ini dijalankan di konteks khusus:
//   ✅ Punya akses ke Node.js API (ipcRenderer)
//   ✅ Punya akses ke DOM window
//   ❌ Tidak bisa langsung akses filesystem, dll (keamanan)
//
// Tugasnya: expose fungsi aman ke renderer via contextBridge
// ============================================================

const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('nikipanel', {

  // ── Kirim pesan ke Main Process ──────────────────────────

  // Toggle tampilkan/sembunyikan main window
  toggleMain: () => {
    ipcRenderer.send('toggle-main')
  },

  // Navigasi ke halaman tertentu
  navigate: (page) => {
    ipcRenderer.send('navigate', page)
  },

  // Dapatkan port backend yang aktif
  // Pakai: const port = await window.nikipanel.getPort()
  // Lalu fetch ke: `http://127.0.0.1:${port}/api/...`
  getPort: () => ipcRenderer.invoke('get-port'),

  // Sembunyikan main window (tombol close di index.html)
  hideMain: () => {
    ipcRenderer.send('hide-main')
  },

  // Pindahkan window saat drag (dipanggil dari floating.html)
  moveWindow: (dx, dy) => {
    ipcRenderer.send('move-window', dx, dy)
  },

  // Minta main process untuk start Python backend
  startBackend: () => {
    ipcRenderer.send('start-backend')
  },

  // Launch aplikasi / shortcut / exe via shell.openPath
  // Dipanggil dari game.html: await window.nikipanel.launchApp(path)
  // Returns: '' jika sukses, error string jika gagal
  // Requires di main.js:
  //   ipcMain.handle('launch-app', async (_, path) => shell.openPath(path))
  launchApp: (path) => ipcRenderer.invoke('launch-app', path),
  getUptime: () => ipcRenderer.invoke('get-uptime'),
  openExternal: (url) => ipcRenderer.send('open-external', url),
  shutdownNow: () => ipcRenderer.send('shutdown-now'),
  runScript: (cmd) => ipcRenderer.invoke('run-script', cmd),

  // ── Terima pesan dari Main Process ───────────────────────

  // Animasi buka panel — dipanggil main.js saat show
  onAnimateOpen: (cb) => ipcRenderer.on('animate-open', (_, origin) => cb(origin)),

  // Animasi tutup panel — dipanggil main.js sebelum hide
  onAnimateClose: (cb) => ipcRenderer.on('animate-close', () => cb()),

  // Daftarkan callback untuk event navigasi dari main process
  onNavigate: (callback) => {
    ipcRenderer.on('do-navigate', (event, page) => {
      callback(page)
    })
  },

  // Hapus listener navigasi (untuk mencegah memory leak)
  removeNavigateListener: () => {
    ipcRenderer.removeAllListeners('do-navigate')
  }

})