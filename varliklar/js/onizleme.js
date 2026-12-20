/* Radyo Master Django - sayfa önizlemesi
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  var dugme = document.getElementById('onizle-dugmesi');
  var alan = document.getElementById('onizleme-alani');
  var kutu = document.getElementById('onizleme-icerik');
  var metinAlani = document.getElementById('s-icerik');
  if (!dugme || !alan || !kutu || !metinAlani) return;

  // Sayfa içeriğindeki kurallar burada da aynen uygulanır.
  function bicimlendir(metin) {
    kutu.textContent = '';
    var satirlar = String(metin).replace(/\r\n/g, '\n').split('\n');
    var paragraf = [];
    var liste = null;

    function paragrafiKapat() {
      if (!paragraf.length) return;
      var p = document.createElement('p');
      p.textContent = paragraf.join(' ');
      kutu.appendChild(p);
      paragraf = [];
    }
    function listeyiKapat() {
      if (liste) { kutu.appendChild(liste); liste = null; }
    }

    satirlar.forEach(function (ham) {
      var satir = ham.trim();
      if (satir === '') { paragrafiKapat(); listeyiKapat(); return; }
      if (satir === '[iletisim-formu]' || satir === '[iletisim-bilgi]') {
        paragrafiKapat(); listeyiKapat();
        var not = document.createElement('p');
        not.textContent = satir === '[iletisim-formu]'
          ? 'Burada iletişim formu görünecek.'
          : 'Burada iletişim bilgileri görünecek.';
        kutu.appendChild(not);
        return;
      }
      if (satir.indexOf('## ') === 0) {
        paragrafiKapat(); listeyiKapat();
        var h = document.createElement('h4');
        h.textContent = satir.slice(3).trim();
        kutu.appendChild(h);
        return;
      }
      if (satir.indexOf('- ') === 0) {
        paragrafiKapat();
        if (!liste) liste = document.createElement('ul');
        var li = document.createElement('li');
        li.textContent = satir.slice(2).trim();
        liste.appendChild(li);
        return;
      }
      listeyiKapat();
      paragraf.push(satir);
    });
    paragrafiKapat();
    listeyiKapat();

    if (!kutu.childNodes.length) {
      var bos = document.createElement('p');
      bos.textContent = 'İçerik boş.';
      kutu.appendChild(bos);
    }
  }

  dugme.addEventListener('click', function () {
    bicimlendir(metinAlani.value);
    alan.hidden = false;
    alan.focus();
  });
})();
