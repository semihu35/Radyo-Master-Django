/* Radyo Master Django - bildirim hizmet çalışanı
   Tasarım ve kodlama: Semih Uzunoğlu */
'use strict';

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (olay) { olay.waitUntil(self.clients.claim()); });

self.addEventListener('push', function (olay) {
  var veri = {};
  try { veri = olay.data ? olay.data.json() : {}; } catch (e) { veri = { metin: olay.data ? olay.data.text() : '' }; }
  var baslik = veri.baslik || 'Radyo';
  var secenekler = {
    body: veri.metin || '',
    icon: veri.simge || undefined,
    badge: veri.simge || undefined,
    lang: 'tr',
    data: { adres: veri.adres || '/' },
    tag: veri.etiket || undefined
  };
  olay.waitUntil(self.registration.showNotification(baslik, secenekler));
});

self.addEventListener('notificationclick', function (olay) {
  olay.notification.close();
  var hedef = (olay.notification.data && olay.notification.data.adres) || '/';
  // Yalnızca sitenin kendi sayfalarına gidilir.
  try {
    var adres = new URL(hedef, self.location.origin);
    hedef = adres.origin === self.location.origin ? adres.href : self.location.origin + '/';
  } catch (e) { hedef = self.location.origin + '/'; }
  olay.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (pencereler) {
    for (var i = 0; i < pencereler.length; i++) {
      if (pencereler[i].url === hedef && 'focus' in pencereler[i]) return pencereler[i].focus();
    }
    return self.clients.openWindow(hedef);
  }));
});
