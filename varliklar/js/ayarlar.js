/* Radyo Master Django - site ayarları sayfasındaki deneme düğmeleri
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  function csrf() {
    var eslesme = document.cookie.match(/(?:^|;\s*)rm_csrf=([^;]+)/);
    return eslesme ? decodeURIComponent(eslesme[1]) : '';
  }
  function gonder(adres, veri) {
    return fetch(adres, {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() },
      body: JSON.stringify(veri || {})
    }).then(function (c) { return c.json(); });
  }

  var smtpDugmesi = document.getElementById('smtp-testi');
  if (smtpDugmesi) {
    var smtpSonuc = document.getElementById('smtp-testi-sonuc');
    smtpDugmesi.addEventListener('click', function () {
      smtpDugmesi.disabled = true;
      smtpSonuc.textContent = 'Deneme e-postası gönderiliyor, lütfen bekle.';
      gonder('/api/smtp-testi')
        .then(function (v) { smtpSonuc.textContent = v.metin; })
        .catch(function () { smtpSonuc.textContent = 'Deneme yapılamadı, bağlantı kurulamadı.'; })
        .then(function () { smtpDugmesi.disabled = false; });
    });
  }

  var pushDugmesi = document.getElementById('push-testi');
  if (pushDugmesi) {
    var pushSonuc = document.getElementById('push-testi-sonuc');
    pushDugmesi.addEventListener('click', function () {
      if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
        pushSonuc.textContent = 'Bu tarayıcı bildirimleri desteklemiyor.';
        return;
      }
      pushDugmesi.disabled = true;
      pushSonuc.textContent = 'Deneme bildirimi gönderiliyor.';
      navigator.serviceWorker.getRegistration('/')
        .then(function (kayit) { return kayit ? kayit.pushManager.getSubscription() : null; })
        .then(function (abonelik) {
          if (!abonelik) {
            pushSonuc.textContent = 'Bu tarayıcı bildirimlere abone değil. Önce sitenin ana sayfasından abone ol, sonra tekrar dene.';
            return;
          }
          return gonder('/api/push/test', { endpoint: abonelik.endpoint })
            .then(function (v) { pushSonuc.textContent = v.mesaj; });
        })
        .catch(function () { pushSonuc.textContent = 'Deneme yapılamadı, bağlantı kurulamadı.'; })
        .then(function () { pushDugmesi.disabled = false; });
    });
  }
})();
