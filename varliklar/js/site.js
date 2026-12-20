/* Radyo Master Django - ön yüz betiği
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  var betik = document.currentScript;
  var taban = betik && betik.getAttribute('data-taban') ? betik.getAttribute('data-taban') : '/';

  function hatirla(anahtar, deger) {
    try { localStorage.setItem(anahtar, deger); } catch (e) {}
  }
  function hatirlanan(anahtar) {
    try { return localStorage.getItem(anahtar); } catch (e) { return null; }
  }
  function csrf() {
    var eslesme = document.cookie.match(/(?:^|;\s*)rm_csrf=([^;]+)/);
    return eslesme ? decodeURIComponent(eslesme[1]) : '';
  }
  function jsonGonder(adres, veri) {
    return fetch(taban + adres, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() },
      body: JSON.stringify(veri || {})
    }).then(function (c) { return c.json(); });
  }
  // Ekran okuyucuya kısa duyuru (görünmez canlı bölge).
  function duyur(metin) {
    var alan = document.getElementById('genel-duyuru');
    if (!alan) return;
    alan.textContent = '';
    setTimeout(function () { alan.textContent = metin; }, 60);
  }

  // ---- Sunucudan gelen onay kutusu mesajı ----
  var kutu = document.getElementById('kutu-mesaji');
  if (kutu) {
    var kutuMetni = kutu.getAttribute('data-metin');
    if (kutuMetni) window.alert(kutuMetni);
  }

  // ---- Gezinme düğmeleri ----
  // Boş GET formu adresin sonuna soru işareti ekler; JavaScript açıksa doğrudan adrese gidilir.
  Array.prototype.slice.call(document.querySelectorAll('form.gezinme-formu')).forEach(function (form) {
    if ((form.getAttribute('method') || 'get').toLowerCase() !== 'get') return;
    if (form.querySelector('input[name], select[name], textarea[name]')) return;
    form.addEventListener('submit', function (olay) {
      olay.preventDefault();
      window.location.href = form.getAttribute('action') || '/';
    });
  });

  // ---- Form doğrulaması ----
  // Tarayıcının kendi baloncuğu ekran okuyucuda okunmadığı için kapatıldı.
  // Eksik alan varsa onay kutusuyla söylenir ve odak ilk eksik alana gider.
  Array.prototype.slice.call(document.querySelectorAll('form.dogrula')).forEach(function (form) {
    form.setAttribute('novalidate', 'novalidate');
    form.addEventListener('submit', function (olay) {
      // Görsel kaldırma gibi doğrulama istemeyen düğmeler
      if (olay.submitter && olay.submitter.hasAttribute('formnovalidate')) return;
      var eksikler = [];
      var ilkEksik = null;

      Array.prototype.slice.call(form.querySelectorAll('[required]')).forEach(function (alan) {
        var bos = (alan.type === 'checkbox' || alan.type === 'radio') ? !alan.checked : alan.value.trim() === '';
        if (!bos) return;
        var etiket = form.querySelector('label[for="' + alan.id + '"]');
        var ad = etiket ? etiket.textContent.replace(/\(zorunlu\)/i, '').trim() : 'bir alan';
        eksikler.push(ad);
        if (!ilkEksik) ilkEksik = alan;
      });

      // En az bir kutucuk seçilmesi gereken gruplar
      Array.prototype.slice.call(form.querySelectorAll('[data-en-az-bir]')).forEach(function (grup) {
        if (grup.querySelector('input[type="checkbox"]:checked')) return;
        var baslik = grup.querySelector('legend');
        eksikler.push(baslik ? baslik.textContent.trim() : 'bir seçim');
        if (!ilkEksik) ilkEksik = grup.querySelector('input[type="checkbox"]');
      });

      if (!eksikler.length) return;
      olay.preventDefault();
      window.alert('Lütfen şu alanları doldurun: ' + eksikler.join(', ') + '.');
      if (ilkEksik) ilkEksik.focus();
    });
  });

  // ---- Menü düğmesi ----
  var menuDugmesi = document.getElementById('menu-dugmesi');
  var menuListesi = document.getElementById('menu-listesi');
  if (menuDugmesi && menuListesi) {
    menuDugmesi.hidden = false;
    menuListesi.hidden = true;
    menuDugmesi.setAttribute('aria-expanded', 'false');
    menuDugmesi.addEventListener('click', function () {
      var acik = menuDugmesi.getAttribute('aria-expanded') === 'true';
      menuDugmesi.setAttribute('aria-expanded', acik ? 'false' : 'true');
      menuListesi.hidden = acik;
      if (!acik) {
        var ilkDugme = menuListesi.querySelector('button');
        if (ilkDugme) ilkDugme.focus();
      }
    });
  }

  // ---- Ayar sekmeleri ----
  // JavaScript kapalıysa bütün bölümler alt alta açık durur, hiçbir ayar kaybolmaz.
  var sekmeKutusu = document.getElementById('ayar-sekmeleri');
  if (sekmeKutusu) {
    var sekmeler = Array.prototype.slice.call(sekmeKutusu.querySelectorAll('[role="tab"]'));
    var bolumler = sekmeler.map(function (s) { return document.getElementById(s.getAttribute('aria-controls')); });
    sekmeKutusu.hidden = false;

    var sekmeAc = function (sira, odakla) {
      sekmeler.forEach(function (sekme, i) {
        var secili = i === sira;
        sekme.setAttribute('aria-selected', secili ? 'true' : 'false');
        sekme.setAttribute('tabindex', secili ? '0' : '-1');
        if (bolumler[i]) bolumler[i].hidden = !secili;
      });
      if (odakla && sekmeler[sira]) sekmeler[sira].focus();
    };

    sekmeler.forEach(function (sekme, i) {
      sekme.addEventListener('click', function () { sekmeAc(i, false); });
      sekme.addEventListener('keydown', function (olay) {
        var hedef = null;
        if (olay.key === 'ArrowRight') hedef = (i + 1) % sekmeler.length;
        else if (olay.key === 'ArrowLeft') hedef = (i - 1 + sekmeler.length) % sekmeler.length;
        else if (olay.key === 'Home') hedef = 0;
        else if (olay.key === 'End') hedef = sekmeler.length - 1;
        if (hedef !== null) { olay.preventDefault(); sekmeAc(hedef, true); }
      });
    });
    sekmeAc(0, false);

    // Kaydederken boş zorunlu alan kapalı bir sekmedeyse önce o sekme açılır.
    var ayarFormu = bolumler[0] ? bolumler[0].closest('form') : null;
    if (ayarFormu) {
      ayarFormu.addEventListener('submit', function () {
        var bos = ayarFormu.querySelector('[required]');
        Array.prototype.slice.call(ayarFormu.querySelectorAll('[required]')).some(function (alan) {
          if (alan.value.trim() === '') { bos = alan; return true; }
          bos = null; return false;
        });
        if (!bos) return;
        var bolum = bos.closest('[role="tabpanel"]');
        var sira = bolumler.indexOf(bolum);
        if (sira >= 0) sekmeAc(sira, false);
      }, true);
    }
  }

  // ---- Oynatıcı ----
  var ses = document.getElementById('yayin-sesi');
  var durumAlani = document.getElementById('oynatici-durum');
  var medyaBilgisiniGuncelle = function () {};
  if (ses && durumAlani) {
    var adres = ses.getAttribute('data-adres') || '';
    var radyoAdi = ses.getAttribute('data-radyo') || document.title;
    var simge = ses.getAttribute('data-simge') || '';
    var kayitliSes = parseInt(hatirlanan('radyo-ses'), 10);
    var seviye = (!isNaN(kayitliSes) && kayitliSes >= 10 && kayitliSes <= 100) ? kayitliSes : 80;
    var calmakIstendi = false;
    var denemeSayisi = 0;
    var zamanlayici = null;
    ses.volume = seviye / 100;

    var yaz = function (metin) { durumAlani.textContent = metin; };

    // Telefonun kilit ekranında ve bildirim alanında radyo adı ile çalan parça görünür.
    var medyaOturumu = ('mediaSession' in navigator) ? navigator.mediaSession : null;
    medyaBilgisiniGuncelle = function () {
      if (!medyaOturumu || typeof window.MediaMetadata !== 'function') return;
      var parcaAlani = document.getElementById('suan-parca');
      var programAlani = document.getElementById('suan-program');
      var parcaMetni = parcaAlani ? parcaAlani.textContent.replace(/^Çalan parça:\s*/, '') : '';
      var baslik = parcaMetni || (programAlani ? programAlani.textContent : '') || radyoAdi;
      var bilgi = { title: baslik, artist: radyoAdi, album: 'Canlı yayın' };
      if (simge) bilgi.artwork = [{ src: simge }];
      try { medyaOturumu.metadata = new window.MediaMetadata(bilgi); } catch (e) {}
    };
    var medyaDurumu = function (durum) {
      if (medyaOturumu) { try { medyaOturumu.playbackState = durum; } catch (e) {} }
    };

    var baslat = function () {
      if (!adres) { yaz('Yayın adresi tanımlı değil.'); return; }
      if (!ses.getAttribute('src')) ses.setAttribute('src', adres);
      var sonuc = ses.play();
      if (sonuc && sonuc.then) {
        sonuc.then(function () {
          denemeSayisi = 0;
          hatirla('radyo-caliyor', '1');
          yaz('Yayın çalıyor. Ses seviyesi yüzde ' + seviye + '.');
          medyaBilgisiniGuncelle();
          medyaDurumu('playing');
        }).catch(function () {
          if (calmakIstendi) yenidenDene();
        });
      }
    };

    // Bağlantı koparsa kendiliğinden tekrar bağlanır.
    var yenidenDene = function () {
      if (!calmakIstendi) return;
      denemeSayisi++;
      if (denemeSayisi > 10) {
        yaz('Yayına bağlanılamadı. Oynat düğmesine basarak tekrar dene.');
        calmakIstendi = false;
        medyaDurumu('none');
        return;
      }
      yaz('Bağlantı koptu, yeniden bağlanılıyor. Deneme ' + denemeSayisi + '.');
      clearTimeout(zamanlayici);
      zamanlayici = setTimeout(function () {
        ses.removeAttribute('src');
        ses.load();
        ses.setAttribute('src', adres);
        baslat();
      }, 3000);
    };

    var oynat = function () {
      calmakIstendi = true;
      denemeSayisi = 0;
      yaz('Yayına bağlanılıyor, lütfen bekle.');
      baslat();
    };
    var duraklat = function () {
      // Yayın zaten çalmıyorsa yanlış bilgi verilmez.
      if (!ses.getAttribute('src') || ses.paused) {
        calmakIstendi = false;
        clearTimeout(zamanlayici);
        yaz('Yayın zaten çalmıyor.');
        return;
      }
      calmakIstendi = false;
      hatirla('radyo-caliyor', '0');
      clearTimeout(zamanlayici);
      ses.pause();
      yaz('Yayın duraklatıldı.');
      medyaDurumu('paused');
    };
    var durdur = function () {
      if (!ses.getAttribute('src')) {
        calmakIstendi = false;
        clearTimeout(zamanlayici);
        yaz('Yayın zaten durdurulmuş.');
        return;
      }
      calmakIstendi = false;
      hatirla('radyo-caliyor', '0');
      clearTimeout(zamanlayici);
      ses.pause();
      ses.removeAttribute('src');
      ses.load();
      yaz('Yayın durduruldu.');
      medyaDurumu('none');
    };
    // Ses en fazla 100, en az 10. Seçilen seviye hatırlanır.
    var sesDegistir = function (fark) {
      seviye = Math.min(100, Math.max(10, seviye + fark));
      ses.volume = seviye / 100;
      hatirla('radyo-ses', String(seviye));
      yaz('Ses seviyesi yüzde ' + seviye + '.');
    };

    // Ana sayfaya dönüldüğünde, önceki sayfada çalıyorduysa sessizce devam eder.
    // Tarayıcı izin vermezse hiçbir uyarı gösterilmez, oynatıcı durmuş görünür.
    if (adres && hatirlanan('radyo-caliyor') === '1') {
      calmakIstendi = true;
      ses.setAttribute('src', adres);
      var sessizDeneme = ses.play();
      if (sessizDeneme && sessizDeneme.then) {
        sessizDeneme.then(function () {
          yaz('Yayın çalıyor. Ses seviyesi yüzde ' + seviye + '.');
          medyaBilgisiniGuncelle();
          medyaDurumu('playing');
        }).catch(function () {
          calmakIstendi = false;
          ses.removeAttribute('src');
        });
      }
    }

    var d;
    if ((d = document.getElementById('dugme-oynat'))) d.addEventListener('click', oynat);
    if ((d = document.getElementById('dugme-duraklat'))) d.addEventListener('click', duraklat);
    if ((d = document.getElementById('dugme-durdur'))) d.addEventListener('click', durdur);
    if ((d = document.getElementById('dugme-ses-artir'))) d.addEventListener('click', function () { sesDegistir(10); });
    if ((d = document.getElementById('dugme-ses-azalt'))) d.addEventListener('click', function () { sesDegistir(-10); });

    ses.addEventListener('stalled', function () { if (calmakIstendi) yenidenDene(); });
    ses.addEventListener('ended', function () { if (calmakIstendi) yenidenDene(); });
    ses.addEventListener('error', function () { if (calmakIstendi) yenidenDene(); });

    // Kilit ekranı ve kulaklık düğmeleri, sitedeki düğmelerin aynısını yapar.
    if (medyaOturumu) {
      try { medyaOturumu.setActionHandler('play', oynat); } catch (e) {}
      try { medyaOturumu.setActionHandler('pause', duraklat); } catch (e) {}
      try { medyaOturumu.setActionHandler('stop', durdur); } catch (e) {}
    }
  }

  // ---- Şu an yayında bilgisini sessizce tazele ----
  var programAlani = document.getElementById('suan-program');
  var istekAcikKutu = document.getElementById('istek-acik-kutu');
  if (programAlani || istekAcikKutu) {
    var oncekiCanli = null;
    setInterval(function () {
      fetch(taban + 'api/simdi', { cache: 'no-store' })
        .then(function (c) { return c.json(); })
        .then(function (v) {
          if (programAlani) {
            if (v.program && v.program !== programAlani.textContent) {
              programAlani.textContent = v.program;
            }
            var dj = document.getElementById('suan-dj');
            var djMetni = v.dj ? 'Sunan: ' + v.dj : '';
            if (dj && dj.textContent !== djMetni) dj.textContent = djMetni;
            var parca = document.getElementById('suan-parca');
            if (parca) {
              var yeni = v.parca ? 'Çalan parça: ' + v.parca : '';
              if (yeni !== parca.textContent) { parca.textContent = yeni; medyaBilgisiniGuncelle(); }
            }
            var dinleyici = document.getElementById('suan-dinleyici');
            if (dinleyici && v.dinleyici !== null && typeof v.dinleyici !== 'undefined') {
              var metin = 'Şu an ' + v.dinleyici + ' kişi dinliyor.';
              if (metin !== dinleyici.textContent) dinleyici.textContent = metin;
            }
            var saat = document.getElementById('suan-saat');
            if (saat && saat.textContent !== (v.saat || '')) { saat.textContent = v.saat || ''; saat.hidden = !v.saat; }
            var bosAlan = document.getElementById('suan-bos-alan');
            if (bosAlan) bosAlan.hidden = v.canli === 1;
            var sonraki = document.getElementById('suan-sonraki');
            if (sonraki && sonraki.textContent !== (v.sonraki || '')) { sonraki.textContent = v.sonraki || ''; sonraki.hidden = !v.sonraki; }
          }
          // İstek formu yayın başlayınca ya da bitince sayfa yenilenmeden açılıp kapanır.
          var kapaliKutu = document.getElementById('istek-kapali-kutu');
          if (istekAcikKutu && kapaliKutu) {
            var acik = v.istekAcik === 1;
            if (acik === istekAcikKutu.hidden) {
              var formdaYaziVar = Array.prototype.slice.call(istekAcikKutu.querySelectorAll('input[type="text"], textarea'))
                .some(function (a) { return a.value.trim() !== ''; });
              // Dinleyici formu doldururken form kapanmaz; gönderince sunucu durumu söyler.
              if (!acik && formdaYaziVar) return;
              istekAcikKutu.hidden = !acik;
              kapaliKutu.hidden = acik;
              if (oncekiCanli !== null) duyur(acik ? 'Şarkı istek formu açıldı.' : 'Şarkı istek formu kapandı.');
            }
          }
          oncekiCanli = v.canli;
        })
        .catch(function () {});
    }, 60000);
  }

  // ---- Duyuru pencereleri ----
  // Birden çok açılır duyuru varsa sırayla çıkar. Kapatılanlar tarayıcıda hatırlanır;
  // düzenlenen duyuru, daha önce kapatan kişiye yeniden çıkmaz.
  var ortular = Array.prototype.slice.call(document.querySelectorAll('.duyuru-ortu[data-duyuru]'));
  if (ortular.length) {
    var kapatilanlar = [];
    try { kapatilanlar = JSON.parse(hatirlanan('radyo-duyurular') || '[]'); } catch (e) { kapatilanlar = []; }
    if (!Array.isArray(kapatilanlar)) kapatilanlar = [];
    var eskiKapatilan = hatirlanan('radyo-duyuru');
    if (eskiKapatilan && kapatilanlar.indexOf(eskiKapatilan) < 0) kapatilanlar.push(eskiKapatilan);
    var sira = ortular.filter(function (o) { return kapatilanlar.indexOf(o.getAttribute('data-duyuru')) < 0; });
    var ilkOdak = document.activeElement;

    var pencereAc = function () {
      var ortu = sira.shift();
      if (!ortu) {
        var icerik = document.getElementById('icerik');
        if (ilkOdak && ilkOdak.focus && ilkOdak !== document.body) ilkOdak.focus();
        else if (icerik) icerik.focus();
        return;
      }
      var duyuruNo = ortu.getAttribute('data-duyuru');
      var pencere = ortu.querySelector('.duyuru-pencere');
      var kapatDugmesi = ortu.querySelector('.duyuru-kapat');
      ortu.hidden = false;
      kapatDugmesi.focus();

      var kapat = function () {
        ortu.hidden = true;
        if (kapatilanlar.indexOf(duyuruNo) < 0) kapatilanlar.push(duyuruNo);
        // Silinmiş duyuruların numaraları zamanla birikmesin.
        var gecerli = ortular.map(function (o) { return o.getAttribute('data-duyuru'); });
        kapatilanlar = kapatilanlar.filter(function (no) { return gecerli.indexOf(no) >= 0; });
        hatirla('radyo-duyurular', JSON.stringify(kapatilanlar));
        pencere.removeEventListener('keydown', tuslar);
        pencereAc();
      };
      // Odak pencerenin içinde kalır, arka sayfaya kaçmaz.
      var tuslar = function (olay) {
        if (olay.key === 'Escape') { kapat(); return; }
        if (olay.key !== 'Tab') return;
        var odaklanabilir = pencere.querySelectorAll('button, a[href], input, textarea, select');
        if (!odaklanabilir.length) return;
        var ilk = odaklanabilir[0];
        var son = odaklanabilir[odaklanabilir.length - 1];
        if (olay.shiftKey && document.activeElement === ilk) { olay.preventDefault(); son.focus(); }
        else if (!olay.shiftKey && document.activeElement === son) { olay.preventDefault(); ilk.focus(); }
      };
      kapatDugmesi.addEventListener('click', kapat, { once: true });
      pencere.addEventListener('keydown', tuslar);
    };
    pencereAc();
  }

  // ---- Çerez bilgilendirmesi ----
  var cerezKutusu = document.getElementById('cerez-kutusu');
  if (cerezKutusu && hatirlanan('radyo-cerez') !== 'kapali') {
    cerezKutusu.hidden = false;
    var cerezKapat = document.getElementById('cerez-kapat');
    if (cerezKapat) {
      cerezKapat.addEventListener('click', function () {
        cerezKutusu.hidden = true;
        hatirla('radyo-cerez', 'kapali');
      });
    }
  }

  // ---- İsteğin çalındı duyurusu ----
  // Gönderilen istek bu tarayıcıda hatırlanır. DJ "Çaldım" deyince, ziyaretçi hâlâ sitedeyse
  // ekran okuyucuya söylenir. Sunucuda bunun için ayrı bir kayıt tutulmaz.
  (function () {
    var yeniTakip = document.getElementById('istek-takip');
    var bekleyenler = [];
    try { bekleyenler = JSON.parse(hatirlanan('radyo-isteklerim') || '[]'); } catch (e) { bekleyenler = []; }
    if (!Array.isArray(bekleyenler)) bekleyenler = [];
    var simdi = Date.now();
    bekleyenler = bekleyenler.filter(function (b) { return b && b.a && simdi - (b.z || 0) < 12 * 3600 * 1000; });
    if (yeniTakip) {
      bekleyenler.push({ a: yeniTakip.getAttribute('data-anahtar'), s: yeniTakip.getAttribute('data-sarki'), z: simdi });
    }
    var kaydet = function () { hatirla('radyo-isteklerim', JSON.stringify(bekleyenler.slice(-10))); };
    kaydet();
    if (!bekleyenler.length) return;
    var sor = function () {
      if (!bekleyenler.length) return;
      bekleyenler.slice().forEach(function (b) {
        fetch(taban + 'api/istek-durumu?t=' + encodeURIComponent(b.a), { cache: 'no-store' })
          .then(function (c) { return c.json(); })
          .then(function (v) {
            if (v.durum === 'calindi') duyur('İsteğiniz çalındı: ' + (v.sarki || b.s) + '.');
            if (v.durum === 'calindi' || v.durum === 'yok') {
              bekleyenler = bekleyenler.filter(function (x) { return x.a !== b.a; });
              kaydet();
            }
          })
          .catch(function () {});
      });
    };
    setTimeout(sor, 4000);
    setInterval(sor, 20000);
  })();

  // ---- Tarayıcı bildirimleri ----
  var bildirimKutusu = document.getElementById('bildirim-kutusu');
  var hatirlatDugmeleri = Array.prototype.slice.call(document.querySelectorAll('.hatirlat-dugmesi'));
  var pushDestek = ('serviceWorker' in navigator) && ('PushManager' in window) && ('Notification' in window);
  var anahtarMetni = bildirimKutusu ? bildirimKutusu.getAttribute('data-anahtar') : null;

  function anahtarDizisi(metin) {
    var dolgu = '='.repeat((4 - metin.length % 4) % 4);
    var ham = window.atob((metin + dolgu).replace(/-/g, '+').replace(/_/g, '/'));
    var dizi = new Uint8Array(ham.length);
    for (var i = 0; i < ham.length; i++) dizi[i] = ham.charCodeAt(i);
    return dizi;
  }
  function kayit() {
    return navigator.serviceWorker.register(taban + 'sw.js', { scope: taban }).then(function () {
      return navigator.serviceWorker.ready;
    });
  }
  function mevcutAbonelik() {
    if (!pushDestek) return Promise.resolve(null);
    return kayit().then(function (k) { return k.pushManager.getSubscription(); });
  }
  function aboneOl(anahtar) {
    return Notification.requestPermission().then(function (izin) {
      if (izin !== 'granted') throw new Error('izin');
      return kayit();
    }).then(function (k) {
      return k.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: anahtarDizisi(anahtar) });
    }).then(function (abonelik) {
      return jsonGonder('api/push/abone', abonelik.toJSON()).then(function (v) {
        if (v.sonuc !== 'tamam') throw new Error(v.mesaj || 'sunucu');
        hatirla('radyo-push-anahtar', anahtar);
        return { abonelik: abonelik, hatirlatmalar: v.hatirlatmalar || [] };
      });
    });
  }

  if (bildirimKutusu) {
    var bildirimDugmesi = document.getElementById('bildirim-dugmesi');
    var bildirimDurum = document.getElementById('bildirim-durum');
    if (!pushDestek) {
      bildirimDurum.textContent = 'Bu tarayıcı bildirimleri desteklemiyor. Telefonda bildirim almak için siteyi tarayıcının menüsünden ana ekrana ekleyip oradan açmayı dene.';
    } else {
      var abone = false;
      var dugmeyiAyarla = function () {
        bildirimDugmesi.hidden = false;
        bildirimDugmesi.textContent = abone ? 'Bildirim aboneliğini kapat' : 'Bildirimlere abone ol';
      };
      mevcutAbonelik().then(function (a) { abone = !!a; dugmeyiAyarla(); }).catch(function () { dugmeyiAyarla(); });
      bildirimDugmesi.addEventListener('click', function () {
        bildirimDugmesi.disabled = true;
        if (abone) {
          mevcutAbonelik().then(function (a) {
            if (!a) return null;
            return jsonGonder('api/push/iptal', { endpoint: a.endpoint }).then(function () { return a.unsubscribe(); });
          }).then(function () {
            abone = false;
            bildirimDurum.textContent = 'Bildirim aboneliğin kapatıldı. Artık bildirim gelmeyecek.';
          }).catch(function () {
            bildirimDurum.textContent = 'Abonelik kapatılamadı, biraz sonra tekrar dene.';
          }).then(function () { bildirimDugmesi.disabled = false; dugmeyiAyarla(); });
          return;
        }
        bildirimDurum.textContent = 'Tarayıcın bildirim izni isteyecek, izin verirsen abone olursun.';
        aboneOl(anahtarMetni).then(function () {
          abone = true;
          bildirimDurum.textContent = 'Bildirimlere abone oldun. Canlı yayın başladığında haber vereceğiz.';
        }).catch(function (hata) {
          bildirimDurum.textContent = hata && hata.message === 'izin'
            ? 'Bildirim izni verilmedi. İzni tarayıcının site ayarlarından açabilirsin.'
            : 'Abone olunamadı, biraz sonra tekrar dene.';
        }).then(function () { bildirimDugmesi.disabled = false; dugmeyiAyarla(); });
      });
    }
  }

  if (hatirlatDugmeleri.length && pushDestek) {
    var hatirlatDurum = document.getElementById('hatirlat-durum');
    var hatirlatAciklama = document.getElementById('hatirlat-aciklama');
    var acikHatirlatmalar = [];
    var dugmeMetni = function (dugme) {
      var acik = acikHatirlatmalar.indexOf(parseInt(dugme.getAttribute('data-akis'), 10)) >= 0;
      dugme.textContent = (acik ? 'Hatırlatmayı kapat: ' : 'Hatırlat: ') + dugme.getAttribute('data-ad');
      dugme.setAttribute('aria-pressed', acik ? 'true' : 'false');
    };
    var hepsiniGoster = function () {
      if (hatirlatAciklama) hatirlatAciklama.hidden = false;
      hatirlatDugmeleri.forEach(function (d) { d.hidden = false; dugmeMetni(d); });
    };
    mevcutAbonelik().then(function (a) {
      if (!a) return hepsiniGoster();
      return jsonGonder('api/push/durum', { endpoint: a.endpoint }).then(function (v) {
        acikHatirlatmalar = v.hatirlatmalar || [];
        hepsiniGoster();
      });
    }).catch(hepsiniGoster);

    hatirlatDugmeleri.forEach(function (dugme) {
      dugme.addEventListener('click', function () {
        var no = parseInt(dugme.getAttribute('data-akis'), 10);
        var ac = acikHatirlatmalar.indexOf(no) < 0;
        dugme.disabled = true;
        mevcutAbonelik().then(function (a) {
          if (a) return a;
          var anahtar = document.querySelector('[data-push-anahtar]');
          var metin = anahtar ? anahtar.getAttribute('data-push-anahtar') : hatirlanan('radyo-push-anahtar');
          if (!metin) throw new Error('anahtar');
          return aboneOl(metin).then(function (s) { return s.abonelik; });
        }).then(function (a) {
          return jsonGonder('api/push/hatirlat', { endpoint: a.endpoint, akis: no, ac: ac });
        }).then(function (v) {
          if (v.sonuc !== 'tamam') throw new Error(v.mesaj || 'sunucu');
          if (ac) acikHatirlatmalar.push(no);
          else acikHatirlatmalar = acikHatirlatmalar.filter(function (x) { return x !== no; });
          hatirlatDurum.textContent = ac ? 'Hatırlatma kuruldu: ' + dugme.getAttribute('data-ad') + '.'
                                         : 'Hatırlatma kapatıldı: ' + dugme.getAttribute('data-ad') + '.';
        }).catch(function (hata) {
          hatirlatDurum.textContent = hata && hata.message === 'izin'
            ? 'Bildirim izni verilmedi. Hatırlatma için tarayıcının bildirim iznini açman gerekiyor.'
            : 'Hatırlatma kurulamadı, biraz sonra tekrar dene.';
        }).then(function () { dugme.disabled = false; dugmeMetni(dugme); });
      });
    });
  }

  // ---- Yayın adresi testi ----
  var testDugmesi = document.getElementById('yayin-testi');
  if (testDugmesi) {
    var testSonuc = document.getElementById('yayin-testi-sonuc');
    testDugmesi.addEventListener('click', function () {
      testSonuc.textContent = 'Yayın adresi sınanıyor, lütfen bekle.';
      fetch(taban + 'api/yayin-testi', { cache: 'no-store', credentials: 'same-origin' })
        .then(function (c) { return c.json(); })
        .then(function (v) { testSonuc.textContent = v.metin; })
        .catch(function () { testSonuc.textContent = 'Test yapılamadı, bağlantı kurulamadı.'; });
    });
  }

  // ---- Bildirim varsa odağı üstüne al ----
  var ilkBildirim = document.getElementById('ilk-bildirim');
  if (ilkBildirim) ilkBildirim.focus();
})();
