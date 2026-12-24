// سكربت Google Drive لمفروشات الأمل: يحفظ نسخة احتياطية من الموقع في Drive كل أسبوع.
// شغّل الدالة setup مرة واحدة فقط. بعدها يعمل وحده كل سبت، ويحتفظ بآخر 8 نسخ.
const BACKUP_URL = "https://github.com/TheProgrammerOmarAl-Shami/amal-furniture/releases/download/backup/amal-backup.zip";
const FOLDER_NAME = "نسخ مفروشات الأمل الاحتياطية";
const KEEP = 8;

function setup() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger("backup").timeBased().onWeekDay(ScriptApp.WeekDay.SATURDAY).atHour(9).inTimezone("Asia/Damascus").create();
  backup();
}

function backup() {
  const res = UrlFetchApp.fetch(BACKUP_URL, {followRedirects: true, muteHttpExceptions: true});
  if (res.getResponseCode() !== 200) throw new Error("تعذّر تنزيل النسخة الاحتياطية، الرمز: " + res.getResponseCode());
  const bytes = res.getContent();
  if (bytes.length < 1000 || bytes[0] !== 0x50 || bytes[1] !== 0x4b) throw new Error("الملف الذي وصل ليس ملف zip صحيحًا.");
  const day = Utilities.formatDate(new Date(), "Asia/Damascus", "yyyy-MM-dd");
  const blob = Utilities.newBlob(bytes, "application/zip", "amal-backup-" + day + ".zip");
  const it = DriveApp.getFoldersByName(FOLDER_NAME);
  const folder = it.hasNext() ? it.next() : DriveApp.createFolder(FOLDER_NAME);
  folder.getFilesByName(blob.getName()).hasNext() || folder.createFile(blob);
  const files = [];
  const fi = folder.getFiles();
  while (fi.hasNext()) { const f = fi.next(); if (/^amal-backup-.*\.zip$/.test(f.getName())) files.push(f); }
  files.sort((a, b) => b.getDateCreated() - a.getDateCreated());
  files.slice(KEEP).forEach(f => f.setTrashed(true));
  console.log("تم حفظ " + blob.getName() + " (" + Math.round(bytes.length / 1024 / 1024 * 10) / 10 + " ميغا). عدد النسخ: " + Math.min(files.length, KEEP));
}
