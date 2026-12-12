// 설치(홈 화면 앱)와 알림창을 위한 최소 서비스워커.
// 파일을 저장해두지 않고 항상 인터넷에서 새로 받아요 → index.html을 새로 올리면 바로 반영됨.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
// (12/12) 화면(html)은 브라우저 임시 저장(최대 10분)도 건너뛰고 늘 최신으로 받음
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.mode === 'navigate') { e.respondWith(fetch(r, { cache: 'no-store' }).catch(() => fetch(r))); return; }
  e.respondWith(fetch(r));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(cs => {
    for (const c of cs) { if ('focus' in c) return c.focus(); }
    return self.clients.openWindow('./');
  }));
});
