"""Adresler. Ön yüz adresleri 7.1 ile aynıdır; panel tek giriş adresi olan /dj altındadır."""
from django.conf import settings
from django.urls import path, re_path

from api import goruntuler as api
from onyuz import goruntuler as onyuz
from panel import goruntuler as panel

urlpatterns = [
    path('', onyuz.anasayfa),
    path('istek', onyuz.istek_gonder),
    path('yayin-akisi', onyuz.yayin_akisi),
    path('hakkimizda', onyuz.hakkimizda),
    path('yayincilar', onyuz.yayincilar),
    path('dj-basvuru', onyuz.dj_basvuru),
    path('duyurular', onyuz.duyurular),
    path('iletisim', onyuz.iletisim),
    path('gecmis', onyuz.gecmis),
    path('top-liste', onyuz.top_liste),
    path('sayfa/<slug:slug>', onyuz.icerik_sayfasi),
    path('site-haritasi.xml', onyuz.site_haritasi),
    path('robots.txt', onyuz.robots),
    path('sw.js', onyuz.servis_iscisi),
    path('site.webmanifest', onyuz.manifest),
    path('ayar-boyut-hatasi', onyuz.ayar_boyut_hatasi),

    # Eski panel adresi herkese kapalıdır.

    # Tek giriş ve panel
    path('dj', panel.giris),
    path('dj/', panel.giris),
    path('dj/cikis', panel.cikis),
    path('dj/panel', panel.ana),
    path('dj/canli', panel.canli),
    path('dj/akis', panel.akis),
    path('dj/istekler', panel.istekler),
    path('dj/basvurular', panel.basvurular),
    path('dj/mesajlar', panel.mesajlar),
    path('dj/duyurular', panel.duyurular),
    path('dj/bildirim', panel.bildirim),
    path('dj/sayfalar', panel.sayfalar),
    path('dj/kullanicilar', panel.kullanicilar),
    path('dj/ayarlar', panel.ayarlar),
    path('dj/istatistik', panel.istatistik),
    path('dj/saglik', panel.saglik),
    path('dj/saglik/yedek/<str:ad>', panel.yedek_dosyasi),
    path('dj/yayinlar', panel.yayinlar),
    path('dj/hesabim', panel.hesabim),
    re_path(r'^dj/(?P<yol>.+)$', panel.bilinmeyen),

    # Arka plan uçları
    path('api/simdi', api.simdi),
    path('api/calma-listesi', api.calma_listesi),
    path('api/istek-durumu', api.istek_durumu),
    path('api/push/abone', api.push_abone),
    path('api/push/iptal', api.push_iptal),
    path('api/push/durum', api.push_durum),
    path('api/push/hatirlat', api.push_hatirlat),
    path('api/push/test', api.push_kendine_test),
    path('api/istekler', api.istekler),
    path('api/caldim', api.caldim),
    path('api/liste-islem', api.liste_islem),
    path('api/disa-aktar', api.disa_aktar),
    path('api/yedek', api.yedek_indir),
    path('api/yayin-testi', api.yayin_testi),
    path('api/smtp-testi', api.smtp_testi),
]

handler404 = 'onyuz.goruntuler.bulunamadi'
handler500 = 'onyuz.goruntuler.sunucu_hatasi'


if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.YUKLEME_KLASORU)
