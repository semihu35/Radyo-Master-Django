/* Radyo Master Django - panelde anlık haber bağlantısı
   Tasarım ve kodlama: Semih Uzunoğlu */
(function () {
  'use strict';
  // Yeni istek ya da yayın bitti haberi WebSocket ile anında gelir.
  // Bağlantı kurulamazsa sayfa eskisi gibi belirli aralıklarla kendisi sorar.
  window.RadyoCanli = function (haberGeldi, yedekSor, aralik) {
    var soket = null;
    var yedek = null;
    var deneme = 0;
    var kapandi = false;

    function yedegiBaslat() {
      if (!yedek) yedek = setInterval(yedekSor, aralik);
    }
    function yedegiDurdur() {
      if (yedek) { clearInterval(yedek); yedek = null; }
    }
    function baglan() {
      if (kapandi || !('WebSocket' in window)) { yedegiBaslat(); return; }
      var protokol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
      try { soket = new WebSocket(protokol + window.location.host + '/ws/istekler'); }
      catch (e) { yedegiBaslat(); return; }
      var canlilik = null;
      soket.onopen = function () {
        deneme = 0;
        yedegiDurdur();
        // Arada kaçan bir şey olmasın diye bağlanınca bir kez sorulur.
        yedekSor();
        canlilik = setInterval(function () {
          try { soket.send(JSON.stringify({ tur: 'ping' })); } catch (e) {}
        }, 30000);
      };
      soket.onmessage = function (olay) {
        var veri;
        try { veri = JSON.parse(olay.data); } catch (e) { return; }
        if (veri && veri.tur && veri.tur !== 'pong') haberGeldi(veri);
      };
      soket.onclose = function (olay) {
        clearInterval(canlilik);
        yedegiBaslat();
        if (olay.code === 4403) { kapandi = true; return; }
        deneme++;
        setTimeout(baglan, Math.min(60000, 3000 * deneme));
      };
    }
    baglan();
  };

  window.RadyoCsrf = function () {
    var eslesme = document.cookie.match(/(?:^|;\s*)rm_csrf=([^;]+)/);
    return eslesme ? decodeURIComponent(eslesme[1]) : '';
  };

  // Uyarı sesi dosyadan değil, tarayıcının kendi ses motorundan üretilir.
  var motor = null;
  window.RadyoUyariSesi = function (onayKutusu) {
    if (onayKutusu && !onayKutusu.checked) return;
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!motor) motor = new AC();
      if (motor.state === 'suspended') motor.resume();
      var simdi = motor.currentTime;
      [880, 1320].forEach(function (frekans, sira) {
        var osilator = motor.createOscillator();
        var kazanc = motor.createGain();
        osilator.type = 'sine';
        osilator.frequency.value = frekans;
        kazanc.gain.setValueAtTime(0.0001, simdi + sira * 0.18);
        kazanc.gain.exponentialRampToValueAtTime(0.25, simdi + sira * 0.18 + 0.02);
        kazanc.gain.exponentialRampToValueAtTime(0.0001, simdi + sira * 0.18 + 0.16);
        osilator.connect(kazanc);
        kazanc.connect(motor.destination);
        osilator.start(simdi + sira * 0.18);
        osilator.stop(simdi + sira * 0.18 + 0.18);
      });
    } catch (hata) { /* ses çalınamazsa liste yine çalışır */ }
  };
})();
