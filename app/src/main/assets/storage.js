// Stage the previous preferences before touching localStorage. Commit the new
// file set and remove the rollback record in the same IndexedDB transaction.
const journalId = '__restore_v22__';
const database = new Promise(resolve => {
  try {
    const request = indexedDB.open('study', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('f', {keyPath:'id'});
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => resolve(null);
  } catch { resolve(null); }
});
async function store(mode, run) {
  const db = await database;
  if (!db) throw Error('Database unavailable');
  return new Promise((resolve,reject) => {
    const tx = db.transaction('f',mode);
    let request;
    tx.oncomplete = () => resolve(request?.result);
    tx.onabort = () => reject(tx.error || Error('Transaction aborted'));
    try { request = run(tx.objectStore('f')); }
    catch (error) { tx.abort(); reject(error); }
  });
}
function storageWarning(message) {
  const banner = document.getElementById('storageWarning');
  banner.textContent = message || 'الحفظ على الجهاز فشل. اتأكد من المساحة واحفظ نسخة قبل ما تقفل التطبيق.';
  banner.hidden = false;
}
let restoring=false;
function save(key,value) {
  if(restoring)return false;
  try { localStorage.setItem(key,JSON.stringify(value)); return true; }
  catch { storageWarning(); return false; }
}
function preferences() {
  const data = Object.create(null);
  for (let i=0; i<localStorage.length; i++) {
    const key = localStorage.key(i);
    data[key] = localStorage.getItem(key);
  }
  return data;
}
function replacePreferences(data) {
  localStorage.clear();
  for (const [key,value] of Object.entries(data)) localStorage.setItem(key,value);
}
async function restoreAll(files, next) {
  const previous = preferences();
  await store('readwrite', table => table.add({id:journalId,previous}));
  try {
    replacePreferences(next);
    await store('readwrite', table => {
      table.clear();
      for (const file of files) table.add(file);
    });
  } catch (error) {
    replacePreferences(previous);
    await store('readwrite', table => table.delete(journalId));
    throw error;
  }
}
async function recoverRestore() {
  if (!await database) { storageWarning(); return; }
  const journal = await store('readonly', table => table.get(journalId));
  if (!journal) return;
  replacePreferences(journal.previous);
  await store('readwrite', table => table.delete(journalId));
}
function migrateSecret(key,field,slot,settings) {
  const secret = settings[field];
  if (!secret) return;
  if (!window.Android?.storeSecret?.(slot,secret)) {
    storageWarning('تعذر نقل المفتاح للتخزين الآمن. راجع إعدادات الخدمة قبل استخدامها.');
    return;
  }
  delete settings[field];
  save(key,settings);
}
