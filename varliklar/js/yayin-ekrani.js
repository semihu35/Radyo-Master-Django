/* Radyo Master Django - DJ yayın ekranı
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  var kutu = document.getElementById('istek-listesi');
  if (!kutu) return;

  var taban = kutu.getAttribute('data-taban') || '/';
  var sonId = parseInt(kutu.getAttribute('data-son'), 10) || 0;
  var liste = document.getElementById('istek-kutulari');
  var durum = document.getElementById('istek-durum');
  var sesOnayi = document.getElementById('ses-uyari');
  var soruluyor = false;
  var bitti = false;

  function bekleyenSayisi() {
    return liste.querySelectorAll('.istek-kutusu').length;
  }

  function durumYaz(metin) {
    durum.textContent = metin;
  }

  function caldimBagla(dugme, kapsayici) {
    dugme.addEventListener('click', function () {
      var sarki = kapsayici.getAttribute('data-sarki') || '';
      var govde = new FormData();
      govde.append('id', kapsayici.getAttribute('data-id'));
      dugme.disabled = true;
      fetch(taban + 'api/caldim', {
        method: 'POST', body: govde, credentials: 'same-origin',
        headers: { 'X-CSRFToken': window.RadyoCsrf() }
      })
        .then(function (c) { return c.json(); })
        .then(function (v) {
          if (v.sonuc === 'tamam') {
            if (kapsayici.parentNode) kapsayici.parentNode.removeChild(kapsayici);
            durumYaz('Çalındı olarak işaretlendi: ' + sarki + '. Kalan istek: ' + bekleyenSayisi() + '.');
          } else {
            dugme.disabled = false;
            durumYaz(v.mesaj || 'İşaretlenemedi, tekrar dene.');
          }
        })
        .catch(function () {
          dugme.disabled = false;
          durumYaz('İşaretlenemedi, bağlantı kurulamadı.');
        });
    });
  }

  // Sayfadaki mevcut istekler
  Array.prototype.slice.call(liste.querySelectorAll('.istek-kutusu')).forEach(function (kapsayici) {
    var dugme = kapsayici.querySelector('.caldim-dugmesi');
    if (dugme) caldimBagla(dugme, kapsayici);
  });

  // Yeni istekler listenin en altına eklenir, okuma sırası bozulmaz.
  function ekle(istek) {
    if (liste.querySelector('.istek-kutusu[data-id="' + istek.id + '"]')) return;
    var kapsayici = document.createElement('details');
    kapsayici.className = 'istek-kutusu';
    kapsayici.setAttribute('data-id', istek.id);
    kapsayici.setAttribute('data-sarki', istek.sarki);

    var baslik = document.createElement('summary');
    baslik.textContent = istek.sarki + ' - ' + istek.ad;
    kapsayici.appendChild(baslik);

    if (istek.mesaj) {
      var mesaj = document.createElement('p');
      mesaj.textContent = 'Mesaj: ' + istek.mesaj;
      kapsayici.appendChild(mesaj);
    }
    var zaman = document.createElement('p');
    zaman.className = 'ipucu';
    zaman.textContent = istek.tarih;
    kapsayici.appendChild(zaman);

    var dugme = document.createElement('button');
    dugme.type = 'button';
    dugme.className = 'dugme caldim-dugmesi';
    dugme.textContent = 'Çaldım: ' + istek.sarki;
    kapsayici.appendChild(dugme);

    liste.appendChild(kapsayici);
    caldimBagla(dugme, kapsayici);
  }

  function yayinBitti() {
    if (bitti) return;
    bitti = true;
    durumYaz('Yayın sona erdi. Sayfa birazdan yenilenecek.');
    Array.prototype.slice.call(liste.querySelectorAll('.caldim-dugmesi')).forEach(function (d) { d.disabled = true; });
    setTimeout(function () { window.location.reload(); }, 5000);
  }

  function tazele() {
    if (soruluyor || bitti) return;
    soruluyor = true;
    fetch(taban + 'api/istekler?bekleyen=1&son=' + sonId, { cache: 'no-store', credentials: 'same-origin' })
      .then(function (c) {
        if (c.status === 403) { yayinBitti(); return null; }
        return c.json();
      })
      .then(function (veri) {
        if (!veri || !veri.istekler) return;
        if (veri.yayinda === 0) { yayinBitti(); return; }
        if (veri.istekler.length) {
          veri.istekler.forEach(function (istek) {
            ekle(istek);
            if (istek.id > sonId) sonId = istek.id;
          });
          var son = veri.istekler[veri.istekler.length - 1];
          durumYaz('Yeni istek: ' + son.sarki + ', isteyen ' + son.ad + '. Bekleyen istek: ' + bekleyenSayisi() + '.');
          window.RadyoUyariSesi(sesOnayi);
        }
      })
      .catch(function () {})
      .then(function () { soruluyor = false; });
  }

  window.RadyoCanli(function (haber) {
    if (haber.tur === 'yeni_istek') tazele();
    else if (haber.tur === 'yayin_bitti') yayinBitti();
    else if (haber.tur === 'calindi') {
      // Başka bir oturumdan çalındı denen istek bu ekrandan da düşer.
      var kapsayici = liste.querySelector('.istek-kutusu[data-id="' + haber.id + '"]');
      if (kapsayici) kapsayici.parentNode.removeChild(kapsayici);
    }
  }, tazele, 12000);
})();
