// ============================================================
// main.js — Entry point Electron (Main Process)
// Ini adalah "server"-nya aplikasi kita. Berjalan di Node.js,
// punya akses penuh ke sistem operasi.
// ============================================================
const { app, BrowserWindow, ipcMain, screen, shell } = require('electron')
const path = require('path')
const fs = require('fs')
const { spawn } = require('child_process')

require('dotenv').config()

// ── Variabel Global ──────────────────────────────────────────
let floatingWindow = null
let mainWindow = null
let backendProcess = null

// Port file — ditulis oleh Python saat startup, dibaca Electron
// Di production, pakai temp folder agar bisa ditulis
const PORT_FILE = app.isPackaged
  ? path.join(app.getPath('temp'), 'nexus.port')
  : path.join(__dirname, '.port')

let BACKEND_PORT = 8765   // default, akan diupdate setelah Python tulis .port

// Baca port aktif dari file (dengan retry, karena Python butuh waktu startup)
function readPortFile(retries = 20, delay = 300) {
  return new Promise((resolve) => {
    const attempt = (n) => {
      if (fs.existsSync(PORT_FILE)) {
        const port = parseInt(fs.readFileSync(PORT_FILE, 'utf-8').trim())
        if (!isNaN(port)) {
          BACKEND_PORT = port
          console.log(`[App] Backend port: ${port}`)
          return resolve(port)
        }
      }
      if (n <= 0) {
        console.warn('[App] Tidak bisa baca port file, pakai default 8765')
        return resolve(8765)
      }
      setTimeout(() => attempt(n - 1), delay)
    }
    attempt(retries)
  })
}

// ============================================================
// FUNGSI: Jalankan Python FastAPI backend
// ============================================================
function startBackend() {
  console.log('[Backend] Mencoba menjalankan backend...')

  // Hapus .port lama agar tidak terbaca port yang sudah tidak valid
  if (fs.existsSync(PORT_FILE)) fs.unlinkSync(PORT_FILE)

  const isProd = app.isPackaged

  if (isProd) {
    // Production: jalankan backend.exe yang sudah di-bundle
    const backendExe = path.join(process.resourcesPath, 'backend.exe')
    console.log(`[Backend] Production mode, path: ${backendExe}`)

    backendProcess = spawn(backendExe, [], {
      cwd: process.resourcesPath,
      env: {
        ...process.env,
        PORT_FILE: PORT_FILE   // beritahu Python di mana nulis .port
      }
    })
  } else {
    // Development: jalankan Python langsung
    backendProcess = spawn('python', ['-m', 'backend.main'], {
      cwd: path.join(__dirname),
      env: { ...process.env },
      shell: true
    })
  }

  backendProcess.stdout.on('data', (data) => {
    console.log(`[Python] ${data}`)
  })

  backendProcess.stderr.on('data', (data) => {
    const msg = data.toString()
    if (msg.includes('ERROR') || msg.includes('error')) {
      console.error(`[Python ERROR] ${msg}`)
    }
  })

  backendProcess.on('close', (code) => {
    console.log(`[Backend] Proses berhenti dengan kode: ${code}`)
    backendProcess = null
  })
}

// ============================================================
// FUNGSI: Buat Floating Button (tombol kecil always on top)
// ============================================================
function createFloatingButton() {
  // Ukuran fix untuk layar 1536x864 (1920x1080 @ 125% scaling)
  floatingWindow = new BrowserWindow({
    width: 76,
    height: 76,
    x: 1450,   // 1536 - 86
    y: 778,    // 864 - 86

    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,

    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  })

  floatingWindow.loadFile('renderer/floating.html')
  floatingWindow.setSkipTaskbar(true)
}

// ============================================================
// FUNGSI: Buat Main Window (panel utama)
// ============================================================
function createMainWindow() {
  // Ukuran fix hasil kalkulasi dari 1536x864 (1920x1080 @ 125% scaling):
  // winWidth  = Math.round(1536 * 0.60) = 922
  // winHeight = Math.round(922 * (6591 / 9467)) = 642
  // posX = 1536 - 922 - 20 = 594
  // posY = 864 - 642 - 20  = 202
  const winWidth  = 922
  const winHeight = 642
  const posX      = 594
  const posY      = 202

  mainWindow = new BrowserWindow({
    width: winWidth,
    height: winHeight,
    x: posX,
    y: posY,

    frame: false,
    transparent: true,
    backgroundColor: '#00000000',
    roundedCorners: false,
    hasShadow: false,
    alwaysOnTop: true,
    show: false,
    resizable: false,
    skipTaskbar: false,

    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  })

  mainWindow.loadFile('renderer/index.html')

  mainWindow.on('close', (event) => {
    event.preventDefault()
    mainWindow.hide()
  })
}

// ============================================================
// IPC HANDLERS
// ============================================================

function getFloatingOrigin() {
  if (!floatingWindow) return null
  const [fx, fy] = floatingWindow.getPosition()
  const [fw, fh] = floatingWindow.getSize()
  const [mx, my] = mainWindow.getPosition()
  const [mw, mh] = mainWindow.getSize()
  return {
    originX: (fx + fw / 2 - mx) / mw,
    originY: (fy + fh / 2 - my) / mh,
  }
}

ipcMain.on('toggle-main', () => {
  if (!mainWindow) return
  if (mainWindow.isVisible()) {
    mainWindow.webContents.send('animate-close')
    setTimeout(() => {
      mainWindow.hide()
      if (floatingWindow) floatingWindow.show()
    }, 280)
  } else {
    const origin = getFloatingOrigin()
    mainWindow.show()
    mainWindow.focus()
    if (floatingWindow) floatingWindow.hide()
    mainWindow.webContents.send('animate-open', origin)
  }
})

ipcMain.on('hide-main', () => {
  if (!mainWindow) return
  mainWindow.webContents.send('animate-close')
  setTimeout(() => {
    mainWindow.hide()
    if (floatingWindow) floatingWindow.show()
  }, 280)
})

ipcMain.on('navigate', (event, page) => {
  if (!mainWindow) return
  mainWindow.webContents.send('do-navigate', page)
  if (!mainWindow.isVisible()) {
    mainWindow.show()
    mainWindow.focus()
  }
})

ipcMain.on('move-window', (event, targetX, targetY) => {
  const win = BrowserWindow.fromWebContents(event.sender)
  if (!win) return
  win.setPosition(Math.round(targetX), Math.round(targetY))
})

ipcMain.handle('get-port', () => BACKEND_PORT)

ipcMain.on('start-backend', () => {
  if (!backendProcess) {
    startBackend()
  } else {
    console.log('[Backend] Sudah berjalan.')
  }
})

ipcMain.handle('launch-app', async (event, filePath) => {
  console.log(`[Shell] Mencoba membuka: ${filePath}`)
  try {
    const errorMessage = await shell.openPath(filePath)
    if (errorMessage) {
      console.error(`[Shell Error] ${errorMessage}`)
      return errorMessage
    }
    return ''
  } catch (err) {
    console.error(`[Shell Exception] ${err.message}`)
    return err.message
  }
})

ipcMain.handle('get-uptime', () => require('os').uptime())

ipcMain.on('shutdown-now', () => {
  require('child_process').exec('shutdown /s /t 0')
})

ipcMain.handle('run-script', (_, cmd) => {
  require('child_process').exec(cmd)
})

ipcMain.on('open-external', (event, url) => {
  const { exec } = require('child_process')
  const chromePaths = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    process.env.LOCALAPPDATA + '\\Google\\Chrome\\Application\\chrome.exe',
  ]
  const found = chromePaths.find(p => fs.existsSync(p))
  if (found) {
    exec(`"${found}" "${url}"`)
  } else {
    shell.openExternal(url)
  }
})

// ============================================================
// APP LIFECYCLE
// ============================================================
app.commandLine.appendSwitch('ignore-certificate-errors')

app.whenReady().then(async () => {
  console.log('[Nexus] Electron siap!')

  // Auto-start saat Windows nyala
  app.setLoginItemSettings({
    openAtLogin: true,
    path: app.getPath('exe')
  })

  // 1. Jalankan backend
  startBackend()

  // 2. Tunggu Python tulis .port file (max ~6 detik)
  await readPortFile()

  // 3. Set port global
  global.BACKEND_PORT = BACKEND_PORT

  // 4. Buat windows
  createFloatingButton()
  createMainWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createFloatingButton()
      createMainWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    if (backendProcess) backendProcess.kill()
    app.quit()
  }
})

function killBackend() {
  if (!backendProcess) return
  console.log('[Backend] Mematikan...')
  if (process.platform === 'win32') {
    const { execSync } = require('child_process')
    try {
      execSync(`taskkill /F /T /PID ${backendProcess.pid}`, { stdio: 'ignore' })
    } catch (e) { /* sudah mati */ }
  } else {
    backendProcess.kill('SIGTERM')
  }
  backendProcess = null
}

app.on('before-quit', () => {
  if (mainWindow) mainWindow.removeAllListeners('close')
  killBackend()
})

process.on('SIGINT', () => {
  console.log('[Nexus] SIGINT diterima, matikan backend...')
  killBackend()
  app.quit()
})

process.on('SIGTERM', () => {
  killBackend()
  app.quit()
})