// Session boundaries are a reading preference, not a measure of progress.
function pageCount(file) {
  return new Set(file.done.filter(n => Number.isInteger(n) && n>=1 && n<=file.pages)).size;
}
function subjectProgress(files, videos, watched) {
  const total = files.reduce((n,file)=>n+file.pages, videos);
  const complete = files.reduce((n,file)=>n+pageCount(file), watched);
  return total ? Math.min(100, Math.round(100*complete/total)) : 0;
}
function confirmPages(file,range) {
  const pages = new Set(file.done);
  for(let p=range.a;p<=range.b;p++) pages.add(p);
  file.done = [...pages];
}
function rememberQuiz(file,items,label) {
  file.quizzes ||= [];
  file.quizzes.unshift({label,ts:Date.now(),items:items.slice()});
}
