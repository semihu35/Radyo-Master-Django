"""
Arka plan uçları (7.1 api/ klasörü). Hepsi JSON döner, önbelleğe alınmaz.
Oturum isteyen uçlarda yetki 7.1'den sıkıdır: yayında olmayan DJ, ek yetkisi yoksa
istekleri ve mesajları göremez, indiremez (7.1 hata 9 ve 10 düzeltildi).
"""
from functools import wraps
import base64
import csv
import io
import json

from django.conf import settings
from django.db import transaction
from django.http import FileResponse, HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from cekirdek import eposta
from cekirdek.ayarlar import acik_mi, ayar, ham_ayar
from cekirdek.isler import kanala_gonder
from cekirdek.models import Akis, Basvuru, Duyuru, Istek, Mesaj, PushAbone, PushHatirlatma, Sayfa
from cekirdek.oturum import akis_tam, izin, tum_istekleri_gorur
from cekirdek.push import aboneye_gonder, push_hazir_mi, ucnokta_gecerli_mi
from cekirdek.saat import tarih_yaz, zaman_damgasindan, yerel_zaman
from cekirdek.sinir import asildi_mi
from cekirdek.sunucu import sunucu_durumu, yayin_adresine_ulasiliyor_mu
from cekirdek.yardimci import csv_hucresi, girdi, idler, ip_adresi, slug_yap
from cekirdek.yayin import (canli_yayin_bilgisi, dj_yayinda_mi, gun_adi, istek_formu_acik_mi,
                            su_anki_yayin)


def json_yaz(veri, durum=200):
    yanit = JsonResponse(veri, status=durum, json_dumps_params={'ensure_ascii': False})
    yanit['Cache-Control'] = 'no-store'
    return yanit


def _kullanici(istek):
    return istek.user if istek.user.is_authenticated else None


def oturum_gerekli(gorunum):
    """Panelin kullandığı uçlar, giriş yapmamış biri için var olmayan adresten farksızdır."""
    @wraps(gorunum)
    def sarici(istek, *args, **kwargs):
        if not istek.user.is_authenticated:
            from onyuz.goruntuler import bulunamadi
            return bulunamadi(istek)
        return gorunum(istek, *args, **kwargs)
    return sarici


# ---- Herkese açık uçlar ----

@require_GET
def simdi(istek):
    suan = su_anki_yayin()
    from cekirdek.yayin import sonraki_program
    sonraki = None if suan['canli'] else sonraki_program()
    sonraki_metin = ''
    if sonraki:
        sonraki_metin = 'Sıradaki program: %s, %s%s.' % (
            sonraki['program'], sonraki['ne_zaman'], (', sunan ' + sonraki['dj_adi']) if sonraki['dj_adi'] else '')
    return json_yaz({
        'program': suan['program'],
        'dj': suan['dj'],
        'parca': suan['parca'],
        'dinleyici': suan['dinleyici'] if acik_mi('dinleyici_goster') else None,
        'canli': 1 if suan['canli'] else 0,
        'istekAcik': 1 if istek_formu_acik_mi() else 0,
        'saat': ('Yayın saati: %s - %s' % (suan['baslangic'], suan['bitis'])) if suan['baslangic'] else '',
        'sonraki': sonraki_metin,
    })


@require_GET
def calma_listesi(istek):
    adres = ham_ayar('yayin_url')
    if not adres:
        return HttpResponse('Yayın adresi tanımlı değil.', status=404, content_type='text/plain; charset=utf-8')
    ad = ayar('site_adi').replace('\r', ' ').replace('\n', ' ')
    tur = 'm3u' if istek.GET.get('tur') == 'm3u' else 'pls'
    dosya = slug_yap(ad) or 'radyo'
    if tur == 'm3u':
        icerik = '#EXTM3U\r\n#EXTINF:-1,' + ad + '\r\n' + adres + '\r\n'
        yanit = HttpResponse(icerik, content_type='audio/x-mpegurl; charset=utf-8')
    else:
        icerik = ('[playlist]\r\nNumberOfEntries=1\r\nFile1=' + adres + '\r\nTitle1=' + ad +
                  '\r\nLength1=-1\r\nVersion=2\r\n')
        yanit = HttpResponse(icerik, content_type='audio/x-scpls; charset=utf-8')
    yanit['Content-Disposition'] = 'attachment; filename="%s.%s"' % (dosya, tur)
    yanit['Cache-Control'] = 'no-store'
    return yanit


@require_GET
def istek_durumu(istek):
    """Dinleyicinin tarayıcısı, gönderdiği isteğin çalınıp çalınmadığını sorar."""
    anahtar = (istek.GET.get('t') or '')[:40]
    if asildi_mi('istek-durumu', ip_adresi(istek), 120, 600):
        return json_yaz({'durum': 'bekle'}, 429)
    kayit = Istek.objects.filter(takip=anahtar).only('sarki', 'calindi').first() if len(anahtar) >= 20 else None
    if not kayit:
        return json_yaz({'durum': 'yok'})
    return json_yaz({'durum': 'calindi' if kayit.calindi else 'bekliyor', 'sarki': kayit.sarki})


# ---- Bildirim aboneliği ----

def _govde(istek):
    try:
        return json.loads(istek.body.decode('utf-8') or '{}')
    except (ValueError, UnicodeDecodeError):
        return {}


def _b64_uzunluk(metin):
    try:
        return len(base64.urlsafe_b64decode(metin + '=' * (-len(metin) % 4)))
    except Exception:
        return -1


@require_POST
def push_abone(istek):
    if not (acik_mi('push_acik') and push_hazir_mi()):
        return json_yaz({'sonuc': 'kapali', 'mesaj': 'Bildirimler şu anda kapalı.'}, 400)
    if asildi_mi('push', ip_adresi(istek), 30, 3600):
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Çok fazla deneme yapıldı. Biraz sonra tekrar dene.'}, 429)
    veri = _govde(istek)
    ucnokta = str(veri.get('endpoint') or '')
    anahtarlar = veri.get('keys') if isinstance(veri.get('keys'), dict) else {}
    p256dh = str(anahtarlar.get('p256dh') or '')[:200]
    auth = str(anahtarlar.get('auth') or '')[:100]
    if not ucnokta_gecerli_mi(ucnokta) or _b64_uzunluk(p256dh) != 65 or _b64_uzunluk(auth) != 16:
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Abonelik bilgisi geçersiz.'}, 400)
    abone, yeni = PushAbone.objects.update_or_create(ucnokta=ucnokta, defaults={'p256dh': p256dh, 'auth': auth})
    if yeni:
        from cekirdek.isler import kuyruga_ekle, sablon_doldur
        degerler = {'radyo': ayar('site_adi')}
        kuyruga_ekle({'tur': 'push_tek', 'abone_id': abone.id,
                      'baslik': sablon_doldur(ayar('push_hosgeldin_baslik'), degerler),
                      'metin': sablon_doldur(ayar('push_hosgeldin_metin'), degerler), 'adres': '/'})
    return json_yaz({'sonuc': 'tamam', 'hatirlatmalar': list(abone.hatirlatmalar.values_list('akis_id', flat=True))})


@require_POST
def push_iptal(istek):
    veri = _govde(istek)
    PushAbone.objects.filter(ucnokta=str(veri.get('endpoint') or '')).delete()
    return json_yaz({'sonuc': 'tamam'})


@require_POST
def push_durum(istek):
    veri = _govde(istek)
    abone = PushAbone.objects.filter(ucnokta=str(veri.get('endpoint') or '')).first()
    if not abone:
        return json_yaz({'sonuc': 'yok', 'hatirlatmalar': []})
    return json_yaz({'sonuc': 'tamam', 'hatirlatmalar': list(abone.hatirlatmalar.values_list('akis_id', flat=True))})


@require_POST
def push_hatirlat(istek):
    if asildi_mi('push-hatirlat', ip_adresi(istek), 120, 3600):
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Çok fazla deneme yapıldı. Biraz sonra tekrar dene.'}, 429)
    veri = _govde(istek)
    abone = PushAbone.objects.filter(ucnokta=str(veri.get('endpoint') or '')).first()
    akis = Akis.objects.filter(id=_sayi(veri.get('akis'))).first()
    if not abone or not akis:
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Hatırlatma kaydedilemedi. Sayfayı yenileyip tekrar dene.'}, 400)
    if veri.get('ac'):
        if abone.hatirlatmalar.count() >= 100:
            return json_yaz({'sonuc': 'hata', 'mesaj': 'En fazla yüz hatırlatma kurabilirsin.'}, 400)
        PushHatirlatma.objects.get_or_create(abone=abone, akis=akis)
        return json_yaz({'sonuc': 'tamam', 'acik': 1})
    PushHatirlatma.objects.filter(abone=abone, akis=akis).delete()
    return json_yaz({'sonuc': 'tamam', 'acik': 0})


def _sayi(deger):
    try:
        return int(deger)
    except (TypeError, ValueError):
        return 0


# ---- Panel uçları ----

@oturum_gerekli
@require_GET
def istekler(istek):
    kullanici = _kullanici(istek)
    if not kullanici or not (kullanici.yonetici_mi or tum_istekleri_gorur(kullanici) or dj_yayinda_mi(kullanici)):
        return json_yaz({'hata': 'yetkisiz'}, 403)
    son_id = _sayi(istek.GET.get('son'))
    sorgu = Istek.objects.filter(id__gt=son_id)
    if istek.GET.get('bekleyen') == '1':
        sorgu = sorgu.filter(calindi=False)
    canli = canli_yayin_bilgisi()
    if not tum_istekleri_gorur(kullanici) and canli:
        sorgu = sorgu.filter(tarih__gte=zaman_damgasindan(canli['baslangic']))
    liste = [{'id': k.id, 'ad': k.ad, 'sarki': k.sarki, 'mesaj': k.mesaj or '', 'tarih': tarih_yaz(k.tarih)}
             for k in sorgu.order_by('id')[:50]]
    return json_yaz({
        'istekler': liste,
        'bekleyen': Istek.objects.filter(okundu=False).count(),
        'yayinda': 1 if canli else 0,
    })


@oturum_gerekli
@require_POST
def caldim(istek):
    kullanici = _kullanici(istek)
    if not kullanici:
        return json_yaz({'sonuc': 'yetkisiz', 'mesaj': 'Oturumun kapanmış. Sayfayı yenile.'}, 403)
    if not (kullanici.yonetici_mi or dj_yayinda_mi(kullanici)):
        return json_yaz({'sonuc': 'yetkisiz', 'mesaj': 'Bu işlem yayına başladığını bildirdikten sonra yapılabilir.'}, 403)
    secilen = idler(istek.POST.get('id'))
    if not secilen:
        return json_yaz({'sonuc': 'eksik'})
    sorgu = Istek.objects.filter(id__in=secilen)
    canli = canli_yayin_bilgisi()
    if not kullanici.yonetici_mi and canli:
        # Yayındaki DJ yalnızca kendi yayını sırasında gelen istekleri işaretleyebilir.
        sorgu = sorgu.filter(tarih__gte=zaman_damgasindan(canli['baslangic']))
    secilen = list(sorgu.values_list('id', flat=True))
    adet = Istek.objects.filter(id__in=secilen).update(calindi=True, okundu=True)
    for no in secilen:
        kanala_gonder('istekler', {'tur': 'calindi', 'id': no})
    return json_yaz({'sonuc': 'tamam', 'adet': adet})


def _yetkisiz(mesaj='Bu işlem için yetkin yok.'):
    return json_yaz({'sonuc': 'yetkisiz', 'mesaj': mesaj}, 403)


DURUM_METNI = {'bekliyor': 'bekliyor', 'kabul': 'kabul edildi', 'red': 'reddedildi'}


def basvuru_yaniti(b, durum):
    """Kabul ya da ret sonrası başvurana e-posta (SMTP tanımlıysa)."""
    if durum not in ('kabul', 'red'):
        return
    from cekirdek.isler import sablon_doldur
    metin = ayar('eposta_kabul_metni' if durum == 'kabul' else 'eposta_red_metni')
    metin = sablon_doldur(metin, {'ad': b.ad_soyad, 'radyo': ayar('site_adi')})
    eposta.gonder([b.eposta], ayar('site_adi') + ' DJ başvurunuz', metin, yanit_adresi=ham_ayar('iletisim_eposta') or None)


@oturum_gerekli
@require_POST
def liste_islem(istek):
    kullanici = _kullanici(istek)
    if not kullanici:
        return json_yaz({'sonuc': 'yetkisiz', 'mesaj': 'Oturumun kapanmış. Sayfayı yenile.'}, 403)
    tur = girdi(istek, 'tur')
    islem = girdi(istek, 'islem')
    secilen = idler(girdi(istek, 'id'))
    kaldir, mesaj, ek = True, '', {}

    if tur == 'istekler':
        if not izin(kullanici, 'istekler'):
            if not dj_yayinda_mi(kullanici) and not kullanici.yonetici_mi:
                return _yetkisiz('Bu işlem yayına başladığını bildirdikten sonra yapılabilir.')
            return _yetkisiz()
        sorgu = Istek.objects.all()
        canli = canli_yayin_bilgisi()
        if not tum_istekleri_gorur(kullanici):
            if not canli:
                return _yetkisiz('Bu işlem yayına başladığını bildirdikten sonra yapılabilir.')
            sorgu = sorgu.filter(tarih__gte=zaman_damgasindan(canli['baslangic']))
        if islem == 'sil':
            sorgu.filter(id__in=secilen).delete()
            mesaj = 'İstek silindi.'
        elif islem == 'okundu':
            sorgu.filter(id__in=secilen).update(okundu=True)
            mesaj, kaldir = 'İstek okundu işaretlendi.', False
        elif islem == 'temizle':
            sorgu.filter(okundu=True).delete()
            mesaj = 'Okunmuş istekler silindi.'
        elif islem == 'tumu_okundu':
            sorgu.update(okundu=True)
            mesaj, kaldir = 'Tüm istekler okundu işaretlendi.', False

    elif tur == 'mesajlar':
        if not izin(kullanici, 'mesajlar'):
            return _yetkisiz()
        if islem == 'sil':
            Mesaj.objects.filter(id__in=secilen).delete()
            mesaj = 'Mesaj silindi.'
        elif islem == 'okundu':
            Mesaj.objects.filter(id__in=secilen).update(okundu=True)
            mesaj, kaldir = 'Mesaj okundu işaretlendi.', False

    elif tur == 'basvurular':
        if not izin(kullanici, 'basvurular'):
            return _yetkisiz()
        if islem == 'sil':
            Basvuru.objects.filter(id__in=secilen).delete()
            mesaj = 'Başvuru silindi.'
        elif islem in ('kabul', 'red', 'bekliyor'):
            for b in Basvuru.objects.filter(id__in=secilen):
                if b.durum != islem:
                    b.durum = islem
                    b.save(update_fields=['durum'])
                    basvuru_yaniti(b, islem)
            mesaj = {'kabul': 'Başvuru kabul edildi.', 'red': 'Başvuru reddedildi.',
                     'bekliyor': 'Başvuru beklemeye alındı.'}[islem]
            kaldir = False
            ek['durum_metni'] = 'Durum: ' + DURUM_METNI[islem]

    elif tur == 'duyurular':
        if not izin(kullanici, 'duyurular'):
            return _yetkisiz()
        if islem == 'sil':
            Duyuru.objects.filter(id__in=secilen).delete()
            mesaj = 'Duyuru silindi.'

    elif tur == 'akis':
        if not akis_tam(kullanici):
            return _yetkisiz()
        if islem == 'sil':
            Akis.objects.filter(id__in=secilen).delete()
            mesaj = 'Program silindi.'
        elif islem == 'gun_sil':
            gun = _sayi(girdi(istek, 'gun'))
            if 1 <= gun <= 7:
                Akis.objects.filter(gun=gun).delete()
                mesaj = gun_adi(gun) + ' gününün programları silindi.'
        elif islem == 'program_sil':
            Akis.objects.filter(program=girdi(istek, 'program')).delete()
            mesaj = 'Program bütün günlerden silindi.'

    elif tur == 'sayfalar':
        if not izin(kullanici, 'sayfalar'):
            return _yetkisiz()
        if islem == 'sil':
            Sayfa.objects.filter(id__in=secilen).delete()
            mesaj = 'Sayfa silindi.'

    if not mesaj:
        return json_yaz({'sonuc': 'hata', 'mesaj': 'İşlem anlaşılamadı.'}, 400)
    veri = {'sonuc': 'tamam', 'mesaj': mesaj, 'kaldir': 1 if kaldir else 0}
    veri.update(ek)
    return json_yaz(veri)


@oturum_gerekli
@require_GET
def disa_aktar(istek):
    kullanici = _kullanici(istek)
    tur = istek.GET.get('tur', 'istekler')
    tanimlar = {
        'istekler': (tum_istekleri_gorur, Istek, ['ad', 'sarki', 'mesaj', 'tarih', 'okundu']),
        'basvurular': (lambda k: izin(k, 'basvurular'), Basvuru,
                       ['ad_soyad', 'eposta', 'telefon', 'yas', 'program_turu', 'gunler', 'programlar', 'seviye',
                        'mesaj', 'tarih', 'durum']),
        'mesajlar': (lambda k: izin(k, 'mesajlar'), Mesaj, ['ad', 'eposta', 'konu', 'mesaj', 'tarih', 'okundu']),
    }
    if not kullanici or tur not in tanimlar or not tanimlar[tur][0](kullanici):
        return HttpResponse('Yetkisiz.', status=403, content_type='text/plain; charset=utf-8')
    _, model, sutunlar = tanimlar[tur]
    tampon = io.StringIO()
    tampon.write('\ufeff')
    yazici = csv.writer(tampon, delimiter=';', lineterminator='\n')
    satirlar = list(model.objects.order_by('-id').values(*sutunlar))
    if satirlar:
        yazici.writerow(sutunlar)
        for satir in satirlar:
            degerler = []
            for s in sutunlar:
                d = satir[s]
                if s == 'tarih':
                    d = tarih_yaz(d)
                elif isinstance(d, bool):
                    d = 1 if d else 0
                degerler.append(csv_hucresi(d))
            yazici.writerow(degerler)
    else:
        yazici.writerow(['kayit yok'])
    yanit = HttpResponse(tampon.getvalue(), content_type='text/csv; charset=utf-8')
    yanit['Content-Disposition'] = 'attachment; filename="%s-%s.csv"' % (tur, yerel_zaman().strftime('%Y-%m-%d'))
    yanit['Cache-Control'] = 'no-store'
    return yanit


@oturum_gerekli
@require_GET
def yedek_indir(istek):
    """7.1'deki doğrudan indirme düğmesi: o anki veriyle yeni bir yedek üretip indirir."""
    kullanici = _kullanici(istek)
    if not kullanici or not kullanici.yonetici_mi:
        return HttpResponse('Bu işlem için yetkin yok.', status=403, content_type='text/plain; charset=utf-8')
    from cekirdek.yedek import yedek_al
    yol = yedek_al('indirme', kaydet=False)
    dosya = open(yol, 'rb')
    yanit = FileResponse(dosya, as_attachment=True, filename=yol.name, content_type='application/gzip')
    yanit['Cache-Control'] = 'no-store'

    def _temizle(dosya_yolu=yol):
        try:
            dosya_yolu.unlink()
        except OSError:
            pass
    yanit._resource_closers.append(_temizle)
    return yanit


@oturum_gerekli
@require_GET
def yayin_testi(istek):
    kullanici = _kullanici(istek)
    if not kullanici or not kullanici.yonetici_mi:
        return json_yaz({'sonuc': 'yetkisiz', 'metin': 'Bu işlem için yetkin yok.'}, 403)
    if asildi_mi('yayin-testi', kullanici.id, 20, 300):
        return json_yaz({'sonuc': 'hata', 'metin': 'Çok sık test ettin. Bir dakika sonra tekrar dene.'}, 429)
    if not ham_ayar('yayin_url'):
        return json_yaz({'sonuc': 'yok', 'metin': 'Kayıtlı bir yayın adresi yok.'})
    durum = sunucu_durumu(zorla=True)
    if durum['ulasildi']:
        metin = 'Yayın sunucusuna ulaşıldı.'
        if durum['parca']:
            metin += ' Şu an çalan: ' + durum['parca'] + '.'
        if durum['dinleyici'] is not None:
            metin += ' Dinleyici sayısı: %d.' % durum['dinleyici']
        return json_yaz({'sonuc': 'tamam', 'metin': metin})
    if yayin_adresine_ulasiliyor_mu():
        return json_yaz({'sonuc': 'kismi', 'metin': 'Yayın adresine ulaşıldı ama sunucu durum bilgisi vermiyor. Ses çalışır, parça adı gelmeyebilir.'})
    return json_yaz({'sonuc': 'hata', 'metin': 'Yayın adresine ulaşılamadı. Adres yanlış olabilir ya da yayın kapalı olabilir.'})


@oturum_gerekli
@require_POST
def smtp_testi(istek):
    kullanici = _kullanici(istek)
    if not kullanici or not kullanici.yonetici_mi:
        return json_yaz({'sonuc': 'yetkisiz', 'metin': 'Bu işlem için yetkin yok.'}, 403)
    if asildi_mi('smtp-testi', kullanici.id, 10, 600):
        return json_yaz({'sonuc': 'hata', 'metin': 'Çok sık test ettin. Birkaç dakika sonra tekrar dene.'}, 429)
    if not eposta.smtp_tanimli_mi():
        return json_yaz({'sonuc': 'yok', 'metin': 'SMTP sunucusu ve gönderen adresi kayıtlı değil. Önce doldurup ayarları kaydet.'})
    alici = kullanici.eposta or ham_ayar('iletisim_eposta') or ham_ayar('smtp_gonderen')
    try:
        eposta.hemen_gonder([alici], ayar('site_adi') + ': deneme e-postası',
                            'Bu bir deneme e-postasıdır. Bunu okuyorsan e-posta ayarların çalışıyor.')
    except Exception as hata:
        ad = type(hata).__name__
        aciklama = {
            'SMTPAuthenticationError': 'Kullanıcı adı ya da şifre kabul edilmedi.',
            'SMTPConnectError': 'Sunucuya bağlanılamadı.',
            'SMTPServerDisconnected': 'Sunucu bağlantıyı kesti. Port ve güvenlik türünü kontrol et.',
            'TimeoutError': 'Sunucu yanıt vermedi. Adres ve port doğru mu, sunucu dışarıya izin veriyor mu kontrol et.',
            'ConnectionRefusedError': 'Bağlantı reddedildi. Port yanlış olabilir.',
            'SSLError': 'Güvenli bağlantı kurulamadı. Güvenlik türünü değiştirip dene.',
            'gaierror': 'Sunucu adresi bulunamadı.',
        }.get(ad, 'E-posta gönderilemedi.')
        return json_yaz({'sonuc': 'hata', 'metin': 'Deneme e-postası gönderilemedi. ' + aciklama})
    return json_yaz({'sonuc': 'tamam', 'metin': 'Deneme e-postası gönderildi: %s. Gelen kutunu ve gereksiz klasörünü kontrol et.' % alici})


@oturum_gerekli
@require_POST
def push_kendine_test(istek):
    kullanici = _kullanici(istek)
    if not kullanici or not kullanici.yonetici_mi:
        return json_yaz({'sonuc': 'yetkisiz', 'mesaj': 'Bu işlem için yetkin yok.'}, 403)
    if not push_hazir_mi():
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Bildirim anahtarları sunucuda tanımlı değil.'})
    veri = _govde(istek)
    abone = PushAbone.objects.filter(ucnokta=str(veri.get('endpoint') or '')).first()
    if not abone:
        return json_yaz({'sonuc': 'hata', 'mesaj': 'Bu tarayıcı bildirimlere abone değil. Önce sitenin ana sayfasından abone ol, sonra tekrar dene.'})
    if aboneye_gonder(abone, ayar('site_adi'), 'Deneme bildirimi. Bunu görüyorsan bildirimler çalışıyor.', '/'):
        return json_yaz({'sonuc': 'tamam', 'mesaj': 'Deneme bildirimi gönderildi. Birkaç saniye içinde gelmesi gerekir.'})
    return json_yaz({'sonuc': 'hata', 'mesaj': 'Deneme bildirimi gönderilemedi. Hata kaydına bak.'})


__all__ = ['transaction', 'settings']
