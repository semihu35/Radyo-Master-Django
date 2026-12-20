/* Radyo Master Django - panel ana sayfasındaki canlı istek akışı
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  var betik = document.currentScript;
  var taban = betik && betik.getAttribute('data-taban') ? betik.getAttribute('data-taban') : '/';

  var kutu = document.getElementById('canli-istek-kutusu');
  if (!kutu) return;

  var liste = document.getElementById('canli-liste');
  var durum = document.getElementById('canli-durum');
  var sesOnayi = document.getElementById('ses-uyari');
  var sonId = parseInt(kutu.getAttribute('data-son-istek'), 10) || 0;
  var soruluyor = false;

  function ekle(istek) {
    var madde = document.createElement('li');
    var baslik = document.createElement('h3');
    baslik.textContent = istek.sarki;
    var kim = document.createElement('p');
    kim.textContent = 'İsteyen: ' + istek.ad + ' - ' + istek.tarih;
    madde.appendChild(baslik);
    madde.appendChild(kim);
    if (istek.mesaj) {
      var mesaj = document.createElement('p');
      mesaj.textContent = 'Mesaj: ' + istek.mesaj;
      madde.appendChild(mesaj);
    }
    liste.insertBefore(madde, liste.firstChild);
  }

  function tazele() {
    if (soruluyor) return;
    soruluyor = true;
    fetch(taban + 'api/istekler?son=' + sonId, { cache: 'no-store', credentials: 'same-origin' })
      .then(function (c) { return c.json(); })
      .then(function (veri) {
        if (!veri || !veri.istekler) return;
        if (veri.istekler.length) {
          veri.istekler.forEach(function (istek) {
            ekle(istek);
            if (istek.id > sonId) sonId = istek.id;
          });
          var son = veri.istekler[veri.istekler.length - 1];
          durum.textContent = 'Yeni istek: ' + son.sarki + ', isteyen ' + son.ad + '. Bekleyen istek sayısı ' + veri.bekleyen + '.';
          window.RadyoUyariSesi(sesOnayi);
        }
      })
      .catch(function () {})
      .then(function () { soruluyor = false; });
  }

  window.RadyoCanli(function (haber) {
    if (haber.tur === 'yeni_istek') tazele();
  }, tazele, 15000);
})();
