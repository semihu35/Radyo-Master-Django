"""Ön yüz sayfaları (7.1 sayfalar/ klasörü)."""
from django.conf import settings
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.views.decorators.http import require_http_methods

from cekirdek import eposta
from cekirdek.ayarlar import acik_mi, ayar, ayar_var_mi, ham_ayar, sosyal_hesaplar
from cekirdek.gecmis import en_cok_calinanlar, gecmis_acik_mi, son_calinanlar, top_acik_mi
from cekirdek.gorsel import gorsel_bagi
from cekirdek.icerik import icerik_bloklari, whatsapp_numarasi
from cekirdek.isler import kanala_gonder
from cekirdek.models import Basvuru, Istek, Kullanici, Mesaj, Sayfa
from cekirdek.push import hatirlatma_dakikasi, push_hazir_mi
from cekirdek.saat import simdi_utc
from cekirdek.sayfa import aktif_duyurular, onyuz, tam_adres
from cekirdek.sinir import asildi_mi
from cekirdek.yardimci import eposta_gecerli_mi, girdi, ip_adresi, kes, kutu_bildir, tamsayi, yonlendir
from cekirdek.yayin import (GUN_ADLARI, akis_satiri, canli_yayin_bilgisi, gun_adi, gunlere_grupla,
                            haftalik_akis, istek_formu_acik_mi, sonraki_program, ss_dd, su_anki_yayin,
                            yerel_an)

YAYIN_PROGRAMLARI = ['RadioBOSS', 'SAM Broadcaster', 'Mixxx', 'Zara Radio', 'VirtualDJ',
                     'StationPlaylist', 'BUTT', 'Winamp ve Shoutcast eklentisi']
SEVIYELER = ['Hiç yayın yapmadım, öğrenmek istiyorum', 'Biraz denedim, temel bilgim var',
             'Daha önce radyoda yayın yaptım', 'Uzun süredir yayıncılık yapıyorum']


def iletisim_baglami():
    telefon = ham_ayar('iletisim_telefon')
    bilgi = {
        'eposta': ham_ayar('iletisim_eposta'),
        'telefon': telefon,
        'tel': ''.join(c for c in telefon if c.isdigit() or c == '+'),
        'whatsapp': whatsapp_numarasi(telefon),
        'adres': ham_ayar('iletisim_adres'),
        'sosyal': sosyal_hesaplar(),
    }
    bilgi['var'] = bool(bilgi['eposta'] or bilgi['telefon'] or bilgi['adres'] or bilgi['sosyal'])
    return {'iletisim': bilgi, 'iletisim_formu_acik': acik_mi('iletisim_acik')}


def _push_baglami():
    return {'push_hazir': acik_mi('push_acik') and push_hazir_mi(), 'vapid_acik': settings.VAPID_ACIK}


def anasayfa(istek):
    suan = su_anki_yayin()
    baglam = {
        'banner': gorsel_bagi('banner'),
        'suan_goster': acik_mi('suan_goster'),
        'parca_goster': acik_mi('parca_goster'),
        'dinleyici_goster': acik_mi('dinleyici_goster'),
        'suan': suan,
        'sonraki': None if suan['canli'] else sonraki_program(),
        'yayin_yok_metni': ayar('yayin_yok_metni'),
        'yayin_url': ham_ayar('yayin_url'),
        'medya_simgesi': gorsel_bagi('logo') or gorsel_bagi('favicon'),
        'istek_acik': istek_formu_acik_mi(),
        'istek_metni': ayar('istek_metni'),
        'istek_kapali_metni': ayar('istek_kapali_metni'),
    }
    baglam.update(_push_baglami())
    return onyuz(istek, 'onyuz/anasayfa.html', baglam)


@require_http_methods(['GET', 'POST'])
def istek_gonder(istek):
    if istek.method != 'POST':
        return yonlendir('/')
    if not istek_formu_acik_mi():
        kutu_bildir(istek, 'İstek gönderimi şu anda kapalı. Yayıncı yayına geçtiğinde açılacak.')
        return yonlendir('/')
    ad = kes(girdi(istek, 'ad'), 80)
    sarki = kes(girdi(istek, 'sarki'), 140)
    mesaj = kes(girdi(istek, 'mesaj'), 500)
    if not ad or not sarki:
        kutu_bildir(istek, 'Lütfen bütün alanları doldurun. Adınız ve şarkı isteğiniz zorunlu.')
        return yonlendir('/')
    ip = ip_adresi(istek)
    sinir = tamsayi(ayar('istek_sinir'), 60)
    if sinir > 0:
        son = Istek.objects.filter(ip=ip).order_by('-id').first()
        if son and (simdi_utc() - son.tarih).total_seconds() < sinir:
            kutu_bildir(istek, 'Az önce bir istek gönderdin. Biraz sonra tekrar deneyebilirsin.')
            return yonlendir('/')
    # Süre sınırı 0 olsa bile saniyede onlarca istekle panel doldurulamasın.
    if asildi_mi('istek', ip, 20, 600):
        kutu_bildir(istek, 'Az önce bir istek gönderdin. Biraz sonra tekrar deneyebilirsin.')
        return yonlendir('/')
    kayit = Istek.objects.create(ad=ad, sarki=sarki, mesaj=mesaj or None, ip=ip)
    kanala_gonder('istekler', {'tur': 'yeni_istek'})
    istek.session['istek_takip'] = {'anahtar': kayit.takip, 'sarki': kayit.sarki}
    kutu_bildir(istek, 'Şarkı isteğiniz alındı. Teşekkürler.')
    return yonlendir('/')


def yayin_akisi(istek):
    akis = haftalik_akis()
    gruplu = gunlere_grupla(akis)
    bugun = yerel_an()['gun']
    gunler = []
    for no, ad in GUN_ADLARI.items():
        gunler.append({
            'no': no, 'ad': ad, 'bugun': no == bugun,
            'programlar': [{'id': k.id, 'satir': akis_satiri(k), 'baslangic': ss_dd(k.baslangic),
                            'program': k.program} for k in gruplu.get(no, [])],
        })
    baglam = {'gunler': gunler, 'otomatik_dj': ayar('otomatik_dj'), 'bos_gun_metni': ayar('bos_gun_metni'),
              'hatirlat_dakika': hatirlatma_dakikasi()}
    baglam.update(_push_baglami())
    return onyuz(istek, 'onyuz/yayin-akisi.html', baglam, 'Yayın akışı',
                 ayar('site_adi') + ' haftalık yayın akışı: hangi program hangi gün ve saatte yayında.')


def hakkimizda(istek):
    if not ayar_var_mi('hakkimizda_metni'):
        return bulunamadi(istek)
    metin = ham_ayar('hakkimizda_metni')
    baglam = {'sayfa_basligi': 'Hakkımızda', 'bloklar': icerik_bloklari(metin)}
    baglam.update(iletisim_baglami())
    return onyuz(istek, 'onyuz/icerik-sayfasi.html', baglam, 'Hakkımızda', metin)


def icerik_sayfasi(istek, slug):
    kayit = Sayfa.objects.filter(slug=slug).first()
    if not kayit:
        return bulunamadi(istek)
    baglam = {'sayfa_basligi': kayit.baslik, 'bloklar': icerik_bloklari(kayit.icerik)}
    baglam.update(iletisim_baglami())
    return onyuz(istek, 'onyuz/icerik-sayfasi.html', baglam, kayit.baslik, kayit.icerik or '')


def yayincilar(istek):
    kisiler = list(Kullanici.objects.filter(kadroda=True).order_by('ad_soyad'))
    if not kisiler:
        return bulunamadi(istek)
    canli = canli_yayin_bilgisi()
    akis = haftalik_akis()
    liste = []
    for y in kisiler:
        ad = y.gorunen_ad
        programlar = []
        for k in akis:
            karsilastir = (k.dj_adi or '').strip().lower()
            if karsilastir and karsilastir in (ad.lower(), y.ad_soyad.lower()):
                programlar.append(gun_adi(k.gun) + ', ' + ss_dd(k.baslangic) + ' - ' + ss_dd(k.bitis) + ', ' + k.program)
        liste.append({'id': y.id, 'ad': ad, 'yayinda': bool(canli and canli['dj_id'] == y.id),
                      'tanitim': y.tanitim or '', 'programlar': programlar})
    return onyuz(istek, 'onyuz/yayincilar.html', {'yayincilar': liste}, 'Yayıncılarımız',
                 ayar('site_adi') + ' yayıncı kadrosu ve programları.')


@require_http_methods(['GET', 'POST'])
def dj_basvuru(istek):
    if istek.method == 'POST':
        if not acik_mi('basvuru_acik'):
            kutu_bildir(istek, 'Başvuru formu şu anda kapalı.')
            return yonlendir('/dj-basvuru')
        ad = kes(girdi(istek, 'ad_soyad'), 80)
        adres = kes(girdi(istek, 'eposta'), 120)
        telefon = kes(girdi(istek, 'telefon'), 30)
        yas = tamsayi(girdi(istek, 'yas'), 0)
        program_turu = kes(girdi(istek, 'program_turu'), 200)
        gunler = [gun_adi(tamsayi(g)) for g in istek.POST.getlist('gunler') if gun_adi(tamsayi(g))]
        gunler = list(dict.fromkeys(gunler))
        programlar = [p for p in istek.POST.getlist('programlar') if p in YAYIN_PROGRAMLARI]
        seviye = girdi(istek, 'seviye')
        if seviye not in SEVIYELER:
            seviye = SEVIYELER[0]
        mesaj = kes(girdi(istek, 'mesaj'), 1500)
        if not ad or not program_turu or not eposta_gecerli_mi(adres) or yas < 13 or yas > 99:
            kutu_bildir(istek, 'Lütfen bütün zorunlu alanları doldurun. Ad soyad, e-posta, yaş ve program türü gerekli.')
            return yonlendir('/dj-basvuru')
        if not gunler:
            kutu_bildir(istek, 'En az bir gün seçmeniz gerekiyor.')
            return yonlendir('/dj-basvuru')
        if asildi_mi('basvuru', ip_adresi(istek), 3, 3600):
            kutu_bildir(istek, 'Kısa süre içinde çok fazla başvuru gönderildi. Biraz sonra tekrar deneyebilirsin.')
            return yonlendir('/dj-basvuru')
        b = Basvuru.objects.create(ad_soyad=ad, eposta=adres, telefon=telefon, yas=yas, program_turu=program_turu,
                                   gunler=', '.join(gunler), programlar=', '.join(programlar), seviye=seviye,
                                   mesaj=mesaj, ip=ip_adresi(istek), durum='bekliyor')
        site = ayar('site_adi')
        metin = ('%s sitesine yeni bir DJ başvurusu geldi.\n\nAd soyad: %s\nE-posta: %s\nTelefon: %s\nYaş: %s\n'
                 'Program türü: %s\nUygun günler: %s\nKullandığı programlar: %s\nTecrübe: %s\n\nNotu:\n%s\n\n'
                 'Başvuruyu panelde DJ başvuruları bölümünde görebilirsin.') % (
            site, b.ad_soyad, b.eposta, b.telefon or 'belirtilmemiş', b.yas, b.program_turu, b.gunler,
            b.programlar or 'belirtilmemiş', b.seviye, b.mesaj or 'yok')
        eposta.gonder(eposta.yonetici_adresleri(), site + ': yeni DJ başvurusu', metin, yanit_adresi=b.eposta)
        kutu_bildir(istek, 'Başvurunuz gönderildi. En kısa sürede değerlendirilecektir.')
        return yonlendir('/dj-basvuru')
    baglam = {
        'basvuru_metni': ham_ayar('basvuru_metni').strip(),
        'basvuru_acik': acik_mi('basvuru_acik'),
        'gun_listesi': list(GUN_ADLARI.items()),
        'yayin_programlari': YAYIN_PROGRAMLARI,
        'seviyeler': SEVIYELER,
    }
    return onyuz(istek, 'onyuz/dj-basvuru.html', baglam, 'DJ başvurusu',
                 ayar('site_adi') + ' yayıncı ekibine katılmak için başvuru formu.')


def duyurular(istek):
    return onyuz(istek, 'onyuz/duyurular.html', {'duyurular': list(aktif_duyurular())}, 'Duyurular',
                 ayar('site_adi') + ' duyuruları: yayın değişiklikleri ve haberler.')


@require_http_methods(['GET', 'POST'])
def iletisim(istek):
    if istek.method == 'POST':
        if not acik_mi('iletisim_acik'):
            kutu_bildir(istek, 'İletişim formu şu anda kapalı.')
            return yonlendir('/iletisim')
        ad = kes(girdi(istek, 'ad'), 80)
        adres = kes(girdi(istek, 'eposta'), 120)
        konu = kes(girdi(istek, 'konu'), 120)
        mesaj = kes(girdi(istek, 'mesaj'), 1500)
        if not ad or not konu or not mesaj or not eposta_gecerli_mi(adres):
            kutu_bildir(istek, 'Lütfen bütün alanları doldurun ve geçerli bir e-posta adresi yazın.')
            return yonlendir('/iletisim')
        if asildi_mi('iletisim', ip_adresi(istek), 5, 600):
            kutu_bildir(istek, 'Kısa süre içinde çok fazla mesaj gönderildi. Biraz sonra tekrar deneyebilirsin.')
            return yonlendir('/iletisim')
        m = Mesaj.objects.create(ad=ad, eposta=adres, konu=konu, mesaj=mesaj, ip=ip_adresi(istek))
        site = ayar('site_adi')
        metin = ('%s iletişim formundan yeni bir mesaj geldi.\n\nGönderen: %s\nE-posta: %s\nKonu: %s\n\n%s\n\n'
                 'Bu e-postayı yanıtlarsan yanıtın doğrudan gönderene gider. Mesajı panelde İletişim '
                 'mesajları bölümünden de yanıtlayabilirsin.') % (site, m.ad, m.eposta, m.konu, m.mesaj)
        eposta.gonder(eposta.yonetici_adresleri(), site + ': ' + m.konu, metin, yanit_adresi=m.eposta)
        kutu_bildir(istek, 'Mesajınız gönderildi. Teşekkürler.')
        return yonlendir('/iletisim')
    baglam = {'iletisim_metni': ayar('iletisim_metni')}
    baglam.update(iletisim_baglami())
    return onyuz(istek, 'onyuz/iletisim.html', baglam, 'İletişim', ayar('site_adi') + ' iletişim bilgileri ve mesaj formu.')


def gecmis(istek):
    if not gecmis_acik_mi():
        return bulunamadi(istek)
    return onyuz(istek, 'onyuz/gecmis.html', {'kayitlar': son_calinanlar(50)}, 'Çalınan şarkılar',
                 ayar('site_adi') + ' yayınında son çalınan şarkıların listesi.')


def top_liste(istek):
    if not top_acik_mi():
        return bulunamadi(istek)
    return onyuz(istek, 'onyuz/top-liste.html', {'hafta': en_cok_calinanlar(7, 10), 'ay': en_cok_calinanlar(30, 10)},
                 'En çok çalınanlar', ayar('site_adi') + ' yayınında en çok çalınan şarkılar.')


def bakim(istek):
    baglam = {'bloklar': icerik_bloklari(ayar('bakim_metni'))}
    baglam.update(iletisim_baglami())
    return onyuz(istek, 'onyuz/bakim.html', baglam, 'Kısa bir ara', durum=503)


def bulunamadi(istek, exception=None):
    return onyuz(istek, 'onyuz/bulunamadi.html', {}, 'Sayfa bulunamadı', durum=404)


def site_haritasi(istek):
    adresler = [('', '1.0'), ('yayin-akisi', '0.8')]
    if ayar_var_mi('hakkimizda_metni'):
        adresler.append(('hakkimizda', '0.6'))
    if Kullanici.objects.filter(kadroda=True).exists():
        adresler.append(('yayincilar', '0.6'))
    if acik_mi('basvuru_acik'):
        adresler.append(('dj-basvuru', '0.5'))
    if aktif_duyurular().exists():
        adresler.append(('duyurular', '0.5'))
    if gecmis_acik_mi():
        adresler.append(('gecmis', '0.4'))
    if top_acik_mi():
        adresler.append(('top-liste', '0.4'))
    adresler.append(('iletisim', '0.5'))
    for s in Sayfa.objects.order_by('sira', 'id'):
        adresler.append(('sayfa/' + s.slug, '0.5'))
    from django.utils.html import escape
    satirlar = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for yol, oncelik in adresler:
        satirlar += ['  <url>', '    <loc>' + escape(tam_adres(istek, yol)) + '</loc>',
                     '    <priority>' + oncelik + '</priority>', '  </url>']
    satirlar.append('</urlset>')
    return HttpResponse('\n'.join(satirlar), content_type='application/xml; charset=utf-8')


# Arama motorları ve yapay zekâ araçları sitenin herkese açık sayfalarını okuyabilsin diye
# her biri için ayrı izin yazılır. Bir bot kendi adını taşıyan bölümü okur, genel bölümü değil.
IZINLI_BOTLAR = ['ClaudeBot', 'Claude-User', 'Claude-SearchBot', 'anthropic-ai', 'GPTBot', 'ChatGPT-User',
                 'OAI-SearchBot', 'Google-Extended', 'Googlebot', 'Bingbot', 'PerplexityBot', 'Applebot',
                 'Applebot-Extended']


def robots(istek):
    bakim = acik_mi('bakim_modu')
    satirlar = []
    for bot in ['*'] + IZINLI_BOTLAR:
        satirlar.append('User-agent: ' + bot)
        if bakim:
            satirlar.append('Disallow: /')
        else:
            satirlar += ['Allow: /', 'Disallow: /api/']
        satirlar.append('')
    satirlar.append('Sitemap: ' + tam_adres(istek, 'site-haritasi.xml'))
    return HttpResponse('\n'.join(satirlar) + '\n', content_type='text/plain; charset=utf-8')


def servis_iscisi(istek):
    """Bildirimleri gösteren küçük betik. Kök adresten sunulur ki bütün siteyi kapsasın."""
    yol = settings.KOK / 'varliklar' / 'js' / 'sw.js'
    with open(yol, encoding='utf-8') as dosya:
        icerik = dosya.read()
    yanit = HttpResponse(icerik, content_type='application/javascript; charset=utf-8')
    yanit['Cache-Control'] = 'no-cache'
    yanit['Service-Worker-Allowed'] = '/'
    return yanit


def manifest(istek):
    import json
    site = ayar('site_adi')
    simgeler = []
    for tur in ('logo', 'favicon'):
        adres = gorsel_bagi(tur)
        if adres:
            uzanti = adres.rsplit('.', 1)[-1]
            mime = {'png': 'image/png', 'webp': 'image/webp', 'jpg': 'image/jpeg', 'gif': 'image/gif',
                    'ico': 'image/x-icon'}.get(uzanti, 'image/png')
            simgeler.append({'src': adres, 'type': mime, 'sizes': 'any', 'purpose': 'any'})
    veri = {
        'name': site, 'short_name': site[:24], 'start_url': '/', 'scope': '/', 'display': 'standalone',
        'lang': 'tr', 'dir': 'ltr', 'background_color': '#ffffff', 'theme_color': '#0f4696',
        'description': ayar('site_aciklamasi') or site, 'icons': simgeler,
    }
    return HttpResponse(json.dumps(veri, ensure_ascii=False), content_type='application/manifest+json; charset=utf-8')


def ayar_boyut_hatasi(istek):
    """Nginx, sınırı aşan gönderimi buraya yollar."""
    if istek.user.is_authenticated:
        kutu_bildir(istek, 'Gönderdiğin dosya sunucunun izin verdiği boyutu aştığı için hiçbir ayar kaydedilemedi. Daha küçük bir görsel dene.')
        return yonlendir('/dj/ayarlar')
    return yonlendir('/')


def sunucu_hatasi(istek):
    from django.template import loader
    try:
        icerik = loader.get_template('ortak/500.html').render({})
    except Exception:
        icerik = '<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>Bir sorun oluştu</title></head><body><h1>Bir sorun oluştu</h1><p>Site şu anda isteğini karşılayamadı. Birazdan tekrar dener misin?</p></body></html>'
    return HttpResponse(icerik, status=500)


__all__ = ['Q', 'Http404']
