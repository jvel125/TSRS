/* TSRS Gage Tracker -> TSRS Portal.
   Checks the Gage Tracker in Google Drive every 5 minutes and sends it to the portal when it has changed.
   It only reads that one file, and never while the file is in a Draft or Archive folder, at any level. Set up: run "setup" once and approve access. To stop: run "stop". */
const FILE_ID = 'PASTE_FILE_ID';
const TOKEN = 'PASTE_SYNC_TOKEN';
const URL = 'https://rymjufmsosfbattorgcx.supabase.co/functions/v1/gage-sync';
const BLOCKED = /draft|archiv/i;  // never send a file from a folder with these words in its name
const RESEND_HOURS = 12;  // also send when unchanged, so the portal can tell the sync is alive

function setup() {
  stop();
  PropertiesService.getScriptProperties().deleteAllProperties();
  sync();
  ScriptApp.newTrigger('sync').timeBased().everyMinutes(5).create();
  console.log('Done. The portal now follows the Gage Tracker.');
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
}

/* Every folder above the file, up to the top of the drive */
function foldersOf(file) {
  const names = [], seen = {}, walk = it => { while (it.hasNext()) { const f = it.next(); if (seen[f.getId()]) continue; seen[f.getId()] = true; names.push(f.getName()); walk(f.getParents()); } };
  walk(file.getParents());
  return names;
}

function sync() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const file = DriveApp.getFileById(FILE_ID), props = PropertiesService.getScriptProperties();
    if (file.isTrashed()) throw new Error('The Gage Tracker file is in the trash.');
    const folders = foldersOf(file), blocked = !folders.length || folders.some(n => BLOCKED.test(n));
    const changed = file.getLastUpdated().getTime() + ' ' + folders.join(' / '), sent = Number(props.getProperty('sentAt') || 0);
    if (changed === props.getProperty('changed') && Date.now() - sent < RESEND_HOURS * 3600000) return;
    const res = UrlFetchApp.fetch(URL, { method: 'post', contentType: 'application/octet-stream', payload: blocked ? '' : file.getBlob().getBytes(), headers: { 'x-sync-token': TOKEN, 'x-drive-folders': encodeURIComponent(JSON.stringify(folders)) }, muteHttpExceptions: true });
    const code = res.getResponseCode();
    // A blocked file is never read or sent, only its folder names, so the portal can say why it stopped.
    // 422 = the sheet or its folder has a problem. Do not resend the same version; the portal shows the message.
    if (code === 200 || code === 422) props.setProperties({ changed: changed, sentAt: String(Date.now()) });
    if (code !== 200) throw new Error('Portal said ' + code + ': ' + res.getContentText());
    console.log(res.getContentText());
  } finally { lock.releaseLock(); }
}
