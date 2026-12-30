/* TSRS Gage Tracker -> partner portal.
   Checks the Gage Tracker in Google Drive every 5 minutes and sends it to the portal when it has changed.
   It only reads that one file. Set up: run "setup" once and approve access. To stop: run "stop". */
const FILE_ID = 'PASTE_FILE_ID';
const TOKEN = 'PASTE_SYNC_TOKEN';
const URL = 'https://rymjufmsosfbattorgcx.supabase.co/functions/v1/gage-sync';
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

function sync() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return;
  try {
    const file = DriveApp.getFileById(FILE_ID), props = PropertiesService.getScriptProperties();
    if (file.isTrashed()) throw new Error('The Gage Tracker file is in the trash.');
    const changed = String(file.getLastUpdated().getTime()), sent = Number(props.getProperty('sentAt') || 0);
    if (changed === props.getProperty('changed') && Date.now() - sent < RESEND_HOURS * 3600000) return;
    const res = UrlFetchApp.fetch(URL, { method: 'post', contentType: 'application/octet-stream', payload: file.getBlob().getBytes(), headers: { 'x-sync-token': TOKEN }, muteHttpExceptions: true });
    const code = res.getResponseCode();
    // 422 = the sheet has a problem. Do not resend the same version; the portal shows the message.
    if (code === 200 || code === 422) props.setProperties({ changed: changed, sentAt: String(Date.now()) });
    if (code !== 200) throw new Error('Portal said ' + code + ': ' + res.getContentText());
    console.log(res.getContentText());
  } finally { lock.releaseLock(); }
}
