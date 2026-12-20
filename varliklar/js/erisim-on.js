/* Radyo Master Django - erişilebilirlik araçları
   Tasarım ve kodlama: Semih Uzunoğlu
   Sayfanın başında yüklenir ki seçilen tema ve yazı boyutu sayfa çizilmeden uygulansın. */
(function () {
  'use strict';
  var kok = document.documentElement;
  var ANAHTAR = 'radyo-erisim';
  var SINIFLAR = {
    kontrast: 'yuksek-kontrast', satir: 'genis-satir', harf: 'genis-harf', odak: 'belirgin-odak',
    baglanti: 'baglanti-vurgu', hareket: 'hareketsiz', disleksi: 'disleksi'
  };
  var ADLAR = {
    kontrast: 'Yüksek kontrast', satir: 'Geniş satır aralığı', harf: 'Geniş harf aralığı',
    odak: 'Belirgin odak çerçevesi', baglanti: 'Bağlantı vurgusu', hareket: 'Hareketleri durdurma',
    disleksi: 'Disleksi yazı tipi'
  };
  var TEMALAR = { acik: 'Açık tema', koyu: 'Koyu tema', sistem: 'Sistem teması' };

  function oku() {
    var veri = {};
    try { veri = JSON.parse(localStorage.getItem(ANAHTAR) || '{}') || {}; } catch (e) { veri = {}; }
    if (typeof veri !== 'object') veri = {};
    return veri;
  }
  function yaz(veri) {
    try { localStorage.setItem(ANAHTAR, JSON.stringify(veri)); } catch (e) {}
  }
  function uygula(veri) {
    Object.keys(SINIFLAR).forEach(function (kod) {
      kok.classList.toggle(SINIFLAR[kod], !!veri[kod]);
    });
    if (veri.tema === 'acik' || veri.tema === 'koyu') kok.setAttribute('data-tema', veri.tema);
    else kok.removeAttribute('data-tema');
    var boyut = parseInt(veri.boyut, 10) || 0;
    kok.style.fontSize = boyut ? (100 + boyut * 10) + '%' : '';
  }
  var ayarlar = oku();
  uygula(ayarlar);

  function hazir() {
    var dugme = document.getElementById('erisim-dugmesi');
    var panel = document.getElementById('erisim-paneli');
    if (!dugme || !panel) return;
    var durum = document.getElementById('erisim-durum');
    var kapatDugmesi = document.getElementById('erisim-kapat');
    var baslik = document.getElementById('erisim-baslik');
    dugme.hidden = false;

    function soyle(metin) {
      durum.textContent = '';
      setTimeout(function () { durum.textContent = metin; }, 50);
    }
    function dugmeleriGuncelle() {
      Array.prototype.slice.call(panel.querySelectorAll('[data-arac]')).forEach(function (d) {
        var kod = d.getAttribute('data-arac');
        if (SINIFLAR[kod]) d.setAttribute('aria-pressed', ayarlar[kod] ? 'true' : 'false');
        if (kod === 'tema') {
          var secili = (ayarlar.tema || 'sistem') === d.getAttribute('data-tema');
          d.setAttribute('aria-pressed', secili ? 'true' : 'false');
        }
      });
    }
    function ac() {
      panel.hidden = false;
      dugme.setAttribute('aria-expanded', 'true');
      baslik.focus();
    }
    function kapat() {
      panel.hidden = true;
      dugme.setAttribute('aria-expanded', 'false');
      dugme.focus();
    }
    dugmeleriGuncelle();
    dugme.addEventListener('click', function () { if (panel.hidden) ac(); else kapat(); });
    kapatDugmesi.addEventListener('click', kapat);
    panel.addEventListener('keydown', function (olay) {
      if (olay.key === 'Escape') { olay.preventDefault(); kapat(); }
    });

    panel.addEventListener('click', function (olay) {
      var d = olay.target.closest ? olay.target.closest('[data-arac]') : null;
      if (!d) return;
      var kod = d.getAttribute('data-arac');
      var boyut = parseInt(ayarlar.boyut, 10) || 0;
      if (kod === 'buyut' || kod === 'kucult') {
        boyut += kod === 'buyut' ? 1 : -1;
        if (boyut > 5) { boyut = 5; soyle('Yazı en büyük boyutta.'); }
        else if (boyut < -2) { boyut = -2; soyle('Yazı en küçük boyutta.'); }
        else soyle('Yazı boyutu yüzde ' + (100 + boyut * 10) + '.');
        ayarlar.boyut = boyut;
      } else if (kod === 'tema') {
        ayarlar.tema = d.getAttribute('data-tema');
        soyle(TEMALAR[ayarlar.tema] + ' seçildi.');
      } else if (kod === 'sifirla') {
        ayarlar = {};
        soyle('Bütün erişilebilirlik ayarları sıfırlandı.');
      } else if (SINIFLAR[kod]) {
        ayarlar[kod] = !ayarlar[kod];
        soyle(ADLAR[kod] + (ayarlar[kod] ? ' açıldı.' : ' kapatıldı.'));
      }
      uygula(ayarlar);
      yaz(ayarlar);
      dugmeleriGuncelle();
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hazir);
  else hazir();
})();
