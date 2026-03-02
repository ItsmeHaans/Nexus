/**
 * scripts/autostart.js
 * Registers NikiPanel to auto-start with Windows via HKCU registry.
 * Run once: node scripts/autostart.js
 * Remove:   node scripts/autostart.js --remove
 */

const { execSync } = require('child_process');
const path = require('path');

const APP_NAME = 'NikiPanel';
const REG_KEY = 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run';

// Resolve the actual Electron executable path
// In production (packaged): process.execPath points to NikiPanel.exe
// In dev: points to electron.exe — we use the project path instead
const isPackaged = !process.execPath.includes('electron');
const exePath = isPackaged
  ? process.execPath
  : path.join(__dirname, '..', 'node_modules', '.bin', 'electron.cmd') + ` "${path.join(__dirname, '..')}"`;

const regValue = isPackaged ? `"${process.execPath}"` : `"${exePath}"`;

function addAutostart() {
  try {
    const cmd = `reg add "${REG_KEY}" /v "${APP_NAME}" /t REG_SZ /d ${regValue} /f`;
    execSync(cmd, { stdio: 'pipe' });
    console.log(`[Autostart] ✅ "${APP_NAME}" added to startup registry.`);
    console.log(`[Autostart]    Key : ${REG_KEY}`);
    console.log(`[Autostart]    Value: ${regValue}`);
  } catch (err) {
    console.error('[Autostart] ❌ Failed to add registry entry:', err.message);
    process.exit(1);
  }
}

function removeAutostart() {
  try {
    const cmd = `reg delete "${REG_KEY}" /v "${APP_NAME}" /f`;
    execSync(cmd, { stdio: 'pipe' });
    console.log(`[Autostart] ✅ "${APP_NAME}" removed from startup registry.`);
  } catch (err) {
    // Exit code 1 = key not found, not a real error
    if (err.status === 1) {
      console.log(`[Autostart] ⚠️  "${APP_NAME}" was not in startup registry.`);
    } else {
      console.error('[Autostart] ❌ Failed to remove registry entry:', err.message);
      process.exit(1);
    }
  }
}

function checkAutostart() {
  try {
    const cmd = `reg query "${REG_KEY}" /v "${APP_NAME}"`;
    const result = execSync(cmd, { stdio: 'pipe' }).toString();
    console.log(`[Autostart] 🔍 Current entry:\n${result}`);
  } catch {
    console.log(`[Autostart] 🔍 "${APP_NAME}" is NOT currently registered.`);
  }
}

// ─── CLI ───────────────────────────────────
const args = process.argv.slice(2);

if (args.includes('--remove')) {
  removeAutostart();
} else if (args.includes('--check')) {
  checkAutostart();
} else {
  addAutostart();
}