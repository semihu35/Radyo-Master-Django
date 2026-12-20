/* Radyo Master Django - panel listelerinde sayfa yenilemeden işlem
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  // Ajax kullanmayan ama onay isteyen formlar (toplu silme gibi)
  Array.prototype.slice.call(document.querySelectorAll('form.onay-iste')).forEach(function (form) {
    form.addEventListener('submit', function (olay) {
      var soru = form.getAttribute('data-sor') || 'Bu işlemi yapmak istediğine emin misin?';
      if (!window.confirm(soru)) olay.preventDefault();
    });
  });

  var formlar = document.querySelectorAll('form.ajax-islem');
  if (!formlar.length) return;

  var taban = document.body.getAttribute('data-taban') || '/';
  var duyuru = document.getElementById('liste-durum');
  if (!duyuru) {
    duyuru = document.createElement('p');
    duyuru.id = 'liste-durum';
    duyuru.setAttribute('role', 'status');
    duyuru.setAttribute('aria-live', 'polite');
    var icerik = document.getElementById('icerik');
    if (icerik && icerik.firstChild) icerik.insertBefore(duyuru, icerik.firstChild);
    else document.body.appendChild(duyuru);
  }

  function csrf() {
    var eslesme = document.cookie.match(/(?:^|;\s*)rm_csrf=([^;]+)/);
    return eslesme ? decodeURIComponent(eslesme[1]) : '';
  }

  function odagiTasi(kapsayici) {
    // Silinen kaydın yerine bir üstteki kayda, yoksa bölüm başlığına geçilir.
    var hedef = kapsayici.previousElementSibling || kapsayici.nextElementSibling;
    if (hedef && hedef.querySelector) {
      var dugme = hedef.querySelector('button, a, h2, h3');
      if (dugme) { if (!dugme.hasAttribute('tabindex') && dugme.tagName.indexOf('H') === 0) dugme.setAttribute('tabindex', '-1'); dugme.focus(); return; }
    }
    duyuru.setAttribute('tabindex', '-1');
    duyuru.focus();
  }

  Array.prototype.slice.call(formlar).forEach(function (form) {
    form.addEventListener('submit', function (olay) {
      olay.preventDefault();

      var soru = form.getAttribute('data-sor');
      if (soru && !window.confirm(soru)) return;

      var dugme = form.querySelector('button[type="submit"]');
      if (dugme) dugme.disabled = true;
      duyuru.textContent = 'İşlem yapılıyor.';

      fetch(taban + 'api/liste-islem', {
        method: 'POST',
        body: new FormData(form),
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': csrf() }
      })
        .then(function (c) { return c.json(); })
        .then(function (v) {
          if (v.sonuc !== 'tamam') {
            if (dugme) dugme.disabled = false;
            duyuru.textContent = v.mesaj || 'İşlem yapılamadı.';
            return;
          }
          duyuru.textContent = v.mesaj;
          var hedefSecici = form.getAttribute('data-kapsayici');
          var kapsayici = hedefSecici ? form.closest(hedefSecici) : null;
          var durumSecici = form.getAttribute('data-durum');
          if (v.kaldir && kapsayici) {
            odagiTasi(kapsayici);
            kapsayici.parentNode.removeChild(kapsayici);
          } else if (v.kaldir && !kapsayici) {
            window.location.reload();
          } else if (v.durum_metni && durumSecici && kapsayici) {
            // Başvuru durumu yerinde güncellenir; fikir değişirse diğer düğmeler kullanılabilir.
            var durumAlani = kapsayici.querySelector(durumSecici);
            if (durumAlani) durumAlani.textContent = v.durum_metni;
            if (dugme) dugme.disabled = false;
          } else {
            if (dugme) { dugme.disabled = true; dugme.textContent = 'İşlendi'; }
          }
        })
        .catch(function () {
          if (dugme) dugme.disabled = false;
          duyuru.textContent = 'Bağlantı kurulamadı, işlem yapılamadı.';
        });
    });
  });
})();
