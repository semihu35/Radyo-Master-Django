"""Panel bölümleri (7.1 yonetim/ klasörü). Bütün panel adresleri /dj/ altındadır."""
import datetime as dt
import hashlib
import secrets

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from cekirdek import eposta
from cekirdek.ayarlar import (TUM_ERISIM_ARACLARI, acik_mi, ayar, ayar_kaydet, ayar_var_mi, ayarlari_kaydet,
                              ham_ayar)
from cekirdek.gecmis import dinleyici_kaydi_acik_mi, dinleyici_ozeti, sunucu_ozeti_acik_mi
from cekirdek.gorsel import TURLER, gorsel_kaldir, gorsel_var_mi, gorsel_yukle
from cekirdek.isler import kuyruga_ekle
from cekirdek.models import (EK_YETKILER, Akis, Basvuru, BildirimGecmisi, Duyuru, Istek, Kullanici, Mesaj,
                             PushAbone, Sayfa, TanidikCihaz, YayinKaydi)
from cekirdek.oturum import ROL_ADLARI, akis_tam, izin, tum_istekleri_gorur, yetki_ozeti
from cekirdek.push import abone_sayisi, hatirlatma_dakikasi, push_hazir_mi
from cekirdek.saat import (AYLAR, fark_metni, gecerli_dilimler, saat_farkini_hesapla, saat_yaz, simdi_utc,
                           tarih_yaz, yerel_zaman, zaman_damgasindan)
from cekirdek.sinir import asildi_mi, sayac, sifirla
from cekirdek.sunucu import son_ulasim, sunucu_durumu
from cekirdek.yardimci import (bildir, eposta_gecerli_mi, girdi, idler, ip_adresi, kes, kutu_bildir,
                               saat_gecerli_mi, slug_yap, tamsayi, yonlendir)
from cekirdek.yayin import (GUN_ADLARI, akis_satiri, akistan_esnek_bul, cakisanlari_bul, canli_yayin_bilgisi,
                            canli_yayin_var_mi, dj_yayinda_mi, gun_adi, gunlere_grupla, haftalik_akis, ss_dd,
                            su_anki_yayin, yayini_baslat, yayini_bitir)
from onyuz.goruntuler import bulunamadi

from .ortak import bolum, panel, yasak_sayfasi

CIHAZ_CEREZI = 'rm_cihaz'


# ---------------------------------------------------------------- giriş ve çıkış

def _giris_sonrasi_adres(kullanici):
    if kullanici.yonetici_mi or dj_yayinda_mi(kullanici):
        return '/dj/panel'
    # DJ yayında değilse doğrudan Canlı yayın bölümüne gider; 7.1'deki gibi hata görmez.
    return '/dj/canli'


@require_http_methods(['GET', 'POST'])
def giris(istek):
    from cekirdek.sayfa import onyuz
    if istek.user.is_authenticated:
        return yonlendir(_giris_sonrasi_adres(istek.user))
    if istek.method == 'POST':
        kadi = kes(girdi(istek, 'kullanici_adi'), 40)
        sifre = istek.POST.get('sifre', '')[:200]
        ip = ip_adresi(istek)
        # Kaba kuvvet koruması: aynı adresten 15 dakikada 10, aynı kullanıcı adına 15 dakikada 5 hatalı deneme.
        if sayac('giris-ip', ip) >= 10 or sayac('giris-ad', kadi.lower()) >= 5:
            bildir(istek, 'hata', 'Çok fazla hatalı giriş denemesi yapıldı. 15 dakika sonra tekrar dene.')
            return yonlendir('/dj')
        kullanici = authenticate(istek, username=kadi, password=sifre) if kadi and sifre else None
        if not kullanici:
            asildi_mi('giris-ip', ip, 10, 900)
            asildi_mi('giris-ad', kadi.lower(), 5, 900)
            bildir(istek, 'hata', 'Kullanıcı adı veya şifre hatalı.')
            return yonlendir('/dj')
        sifirla('giris-ad', kadi.lower())
        login(istek, kullanici)
        yanit = yonlendir(_giris_sonrasi_adres(kullanici))
        if kullanici.yonetici_mi:
            _cihaz_denetle(istek, yanit, kullanici)
        return yanit
    return onyuz(istek, 'onyuz/giris.html', {}, 'Yayıncı girişi')


def _cihaz_denetle(istek, yanit, kullanici):
    """Yönetici daha önce görülmemiş bir tarayıcıdan girerse e-postayla uyarılır."""
    anahtar = istek.get_signed_cookie(CIHAZ_CEREZI, default='', salt='rm-cihaz')
    ozet = hashlib.sha256(anahtar.encode('utf-8')).hexdigest() if anahtar else ''
    simdi = timezone.now()
    if ozet and TanidikCihaz.objects.filter(kullanici=kullanici, ozet=ozet).update(son_giris=simdi):
        return
    ilk_cihaz = not TanidikCihaz.objects.filter(kullanici=kullanici).exists()
    anahtar = secrets.token_urlsafe(32)
    ozet = hashlib.sha256(anahtar.encode('utf-8')).hexdigest()
    TanidikCihaz.objects.create(kullanici=kullanici, ozet=ozet)
    yanit.set_signed_cookie(CIHAZ_CEREZI, anahtar, salt='rm-cihaz', max_age=60 * 60 * 24 * 365,
                            httponly=True, samesite='Lax', secure=settings.HTTPS_KULLAN)
    if ilk_cihaz:
        return
    alici = kullanici.eposta or ham_ayar('iletisim_eposta')
    if not alici:
        return
    tarayici = istek.META.get('HTTP_USER_AGENT', 'bilinmiyor')[:200]
    metin = ('Merhaba %s,\n\n%s yönetim paneline daha önce görülmemiş bir tarayıcıdan giriş yapıldı.\n\n'
             'Zaman: %s\nBağlantı adresi: %s\nTarayıcı: %s\n\nBu giriş sana aitse bir şey yapmana gerek yok. '
             'Sana ait değilse hemen panele gir, Hesabım bölümünden şifreni değiştir ve Kullanıcılar bölümünden '
             'hesapları kontrol et.') % (kullanici.ad_soyad, ayar('site_adi'), tarih_yaz(simdi), ip_adresi(istek), tarayici)
    eposta.gonder([alici], ayar('site_adi') + ': yeni bir tarayıcıdan yönetici girişi', metin)


def cikis(istek):
    # Giriş yapmamış biri için bu adres, var olmayan herhangi bir adresten farksızdır.
    if istek.method != 'POST' or not istek.user.is_authenticated:
        return bulunamadi(istek)
    logout(istek)
    bildir(istek, 'basari', 'Oturumun kapatıldı.')
    return yonlendir('/dj')


def bilinmeyen(istek, yol=''):
    return bulunamadi(istek)


# ---------------------------------------------------------------- panel ana sayfası

@bolum('panel')
@require_http_methods(['GET', 'POST'])
def ana(istek):
    if istek.method == 'POST':
        ayarlari_kaydet({
            'elle_program': kes(girdi(istek, 'program'), 120),
            'elle_dj': kes(girdi(istek, 'dj'), 80),
            'elle_aktif': '1' if girdi(istek, 'aktif') == 'evet' else '0',
        })
        bildir(istek, 'basari', 'Şu an çalan bilgisi kaydedildi.')
        return yonlendir('/dj/panel')

    kullanici = istek.user
    suan = su_anki_yayin()
    istek_gorur = kullanici.yonetici_mi or dj_yayinda_mi(kullanici) or tum_istekleri_gorur(kullanici)
    canli = canli_yayin_bilgisi()
    akis_listesi = []
    son_id = Istek.objects.order_by('-id').values_list('id', flat=True).first() or 0
    if istek_gorur:
        sorgu = Istek.objects.filter(okundu=False, calindi=False)
        if not tum_istekleri_gorur(kullanici) and canli:
            sorgu = sorgu.filter(tarih__gte=zaman_damgasindan(canli['baslangic']))
        akis_listesi = list(sorgu.order_by('-id')[:20])
    baglam = {
        'sunucu_ozeti': sunucu_ozeti_acik_mi(),
        'canli': canli,
        'canli_baslangic': saat_yaz(zaman_damgasindan(canli['baslangic'])) if canli else '',
        'suan': suan,
        'bekleyen': Istek.objects.filter(okundu=False).count(),
        'basvuru_sayisi': Basvuru.objects.filter(durum='bekliyor').count() if izin(kullanici, 'basvurular') else None,
        'mesaj_sayisi': (Mesaj.objects.filter(okundu=False).count()
                         if acik_mi('iletisim_acik') and izin(kullanici, 'mesajlar') else None),
        'program_sayisi': Akis.objects.count(),
        'istek_gorur': istek_gorur,
        'son_istek': son_id,
        'akis_listesi': akis_listesi,
        'otomatik_dj': ayar('otomatik_dj'),
        'elle_program': ham_ayar('elle_program'),
        'elle_dj': ham_ayar('elle_dj'),
        'elle_aktif': ham_ayar('elle_aktif') == '1',
    }
    if baglam['sunucu_ozeti']:
        baglam['yayin_url_var'] = ayar_var_mi('yayin_url')
        baglam['sunucu_takip'] = acik_mi('sunucu_takip')
        baglam['durum_bilgisi'] = sunucu_durumu() if baglam['sunucu_takip'] and baglam['yayin_url_var'] else None
        ulasim = son_ulasim()
        baglam['gecen_dakika'] = int((timezone.now().timestamp() - ulasim) // 60) if ulasim else None
    return panel(istek, 'panel/ana.html', baglam, 'Panel', betikler=['js/canli-baglanti.js', 'js/panel.js'])


# ---------------------------------------------------------------- canlı yayın

@bolum('canli')
@require_http_methods(['GET', 'POST'])
def canli(istek):
    kullanici = istek.user
    if istek.method == 'POST':
        if girdi(istek, 'islem') == 'baslat':
            if canli_yayin_var_mi() and not dj_yayinda_mi(kullanici) and not kullanici.yonetici_mi:
                bildir(istek, 'hata', 'Şu anda başka bir yayıncı yayında: ' + ham_ayar('canli_dj_ad'))
            else:
                if canli_yayin_var_mi():
                    yayini_bitir(False)
                if yayini_baslat(kullanici, girdi(istek, 'program')):
                    bildir(istek, 'basari', 'Yayına başladın. İstek formu dinleyicilere açıldı.')
                else:
                    bildir(istek, 'hata', 'Yayın akışında bu saate ait programın bulunamadı. Yayınını tanımlayan bir başlık yazman gerekiyor.')
        else:
            if not canli_yayin_var_mi():
                bildir(istek, 'hata', 'Şu anda açık bir canlı yayın yok.')
            elif dj_yayinda_mi(kullanici) or kullanici.yonetici_mi:
                yayini_bitir(False)
                bildir(istek, 'basari', 'Yayını bitirdin. Mesajsız istekler silindi, mesajlı olanlar panelde kaldı.')
            else:
                bildir(istek, 'hata', 'Bu yayını yalnızca yayındaki yayıncı ya da yönetici bitirebilir.')
        return yonlendir('/dj/canli')

    bilgi = canli_yayin_bilgisi()
    yayinda = bool(bilgi)
    baglam = {'yayinda': yayinda}
    if yayinda:
        istekler = list(Istek.objects.filter(calindi=False, tarih__gte=zaman_damgasindan(bilgi['baslangic']))
                        .order_by('id')[:100])
        son_id = max([i.id for i in istekler] or [0])
        if not son_id:
            son_id = Istek.objects.order_by('-id').values_list('id', flat=True).first() or 0
        baglam.update({
            'bilgi': bilgi,
            'baslangic': saat_yaz(zaman_damgasindan(bilgi['baslangic'])),
            'dusme': tarih_yaz(zaman_damgasindan(bilgi['dusme'])),
            'bitirebilir': dj_yayinda_mi(kullanici) or kullanici.yonetici_mi,
            'istekler': istekler,
            'son_id': son_id,
        })
        return panel(istek, 'panel/canli.html', baglam, 'Canlı yayın',
                     ek_atla={'hedef': 'istek-listesi', 'ad': 'İsteklere atla'}, betikler=['js/canli-baglanti.js', 'js/yayin-ekrani.js'])
    adres_var = ayar_var_mi('yayin_url')
    sunucu = sunucu_durumu() if adres_var and acik_mi('sunucu_takip') else None
    if not adres_var:
        sunucu_metni = 'kontrol edilemedi'
    elif sunucu is None:
        sunucu_metni = 'kontrol kapalı'
    elif sunucu.get('ulasildi'):
        sunucu_metni = 'ulaşılıyor'
    else:
        sunucu_metni = 'ULAŞILAMIYOR, yayın kapalı olabilir'
    olasi = akistan_esnek_bul()
    baglam.update({'adres_var': adres_var, 'sunucu_metni': sunucu_metni, 'olasi': olasi,
                   'olasi_saat': ss_dd(olasi.baslangic) if olasi else ''})
    return panel(istek, 'panel/canli.html', baglam, 'Canlı yayın')


# ---------------------------------------------------------------- yayın akışı

def _akis_duzenleyebilir(kullanici, kayit):
    if akis_tam(kullanici):
        return True
    adlar = {kullanici.gorunen_ad.lower(), kullanici.ad_soyad.lower()}
    return kayit.ekleyen_id == kullanici.id or (kayit.dj_adi or '').strip().lower() in adlar


def _yayincilar(kullanici):
    if akis_tam(kullanici):
        return [k.gorunen_ad for k in Kullanici.objects.order_by('ad_soyad')]
    return [kullanici.gorunen_ad]


@bolum('akis')
@require_http_methods(['GET', 'POST'])
def akis(istek):
    kullanici = istek.user
    tam = akis_tam(kullanici)
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        if islem in ('sil', 'gun_sil', 'program_sil'):
            if not tam:
                bildir(istek, 'hata', 'Program silme yetkin yok.')
            elif islem == 'sil':
                Akis.objects.filter(id=tamsayi(girdi(istek, 'id'))).delete()
                bildir(istek, 'basari', 'Program silindi.')
            elif islem == 'gun_sil':
                gun = tamsayi(girdi(istek, 'gun'))
                if 1 <= gun <= 7:
                    Akis.objects.filter(gun=gun).delete()
                    bildir(istek, 'basari', gun_adi(gun) + ' gününün bütün programları silindi.')
            else:
                ad = girdi(istek, 'program')
                Akis.objects.filter(program=ad).delete()
                bildir(istek, 'basari', ad + ' adlı programın bütün günleri silindi.')
            return yonlendir('/dj/akis')

        bas, bit = girdi(istek, 'baslangic'), girdi(istek, 'bitis')
        program = kes(girdi(istek, 'program'), 120)
        dj = kes(girdi(istek, 'dj_adi'), 80)
        izinli_adlar = _yayincilar(kullanici)
        if dj and dj not in izinli_adlar and not tam:
            dj = ''

        if islem == 'guncelle':
            kayit = Akis.objects.filter(id=tamsayi(girdi(istek, 'id'))).first()
            gun = tamsayi(girdi(istek, 'gun'))
            if not kayit:
                bildir(istek, 'hata', 'Düzenlenecek program bulunamadı.')
            elif not _akis_duzenleyebilir(kullanici, kayit):
                bildir(istek, 'hata', 'Bu programı düzenleme yetkin yok. Yalnızca kendi eklediğin programları düzenleyebilirsin.')
            elif not program or not saat_gecerli_mi(bas) or not saat_gecerli_mi(bit) or not 1 <= gun <= 7:
                bildir(istek, 'hata', 'Program adı, gün ve saatler doğru doldurulmalı.')
            elif bas == bit:
                bildir(istek, 'hata', 'Başlangıç ve bitiş saati aynı olamaz.')
            else:
                if dj and dj not in izinli_adlar and dj != kayit.dj_adi:
                    dj = kayit.dj_adi or ''
                cakisan = cakisanlari_bul(gun, bas, bit, haric_id=kayit.id)
                kayit.gun, kayit.baslangic, kayit.bitis, kayit.program, kayit.dj_adi = gun, bas, bit, program, dj
                kayit.save()
                if cakisan:
                    bildir(istek, 'hata', 'Dikkat: bu saatler şu programlarla çakışıyor: ' + ', '.join(dict.fromkeys(cakisan)) +
                           '. Kayıt yine de kaydedildi, istersen düzenle ya da sil.')
                bildir(istek, 'basari', 'Program güncellendi.')
            return yonlendir('/dj/akis')

        gunler = [tamsayi(g) for g in istek.POST.getlist('gunler')]
        gunler = [g for g in dict.fromkeys(gunler) if 1 <= g <= 7]
        if not program or not saat_gecerli_mi(bas) or not saat_gecerli_mi(bit):
            bildir(istek, 'hata', 'Program adı ve saatler doğru doldurulmalı.')
        elif bas == bit:
            bildir(istek, 'hata', 'Başlangıç ve bitiş saati aynı olamaz.')
        elif not gunler:
            bildir(istek, 'hata', 'En az bir gün seç.')
        else:
            cakisanlar = []
            with transaction.atomic():
                for g in gunler:
                    cakisanlar += cakisanlari_bul(g, bas, bit)
                    Akis.objects.create(gun=g, baslangic=bas, bitis=bit, program=program, dj_adi=dj, ekleyen=kullanici)
            if cakisanlar:
                bildir(istek, 'hata', 'Dikkat: bu saatler şu programlarla çakışıyor: ' + ', '.join(dict.fromkeys(cakisanlar)) +
                       '. Kayıt yine de eklendi, istersen düzenle ya da sil.')
            bildir(istek, 'basari', '%d gün için program eklendi.' % len(gunler))
        return yonlendir('/dj/akis')

    duzenlenen = None
    if istek.GET.get('duzenle'):
        duzenlenen = Akis.objects.filter(id=tamsayi(istek.GET.get('duzenle'))).first()
        if duzenlenen and not _akis_duzenleyebilir(kullanici, duzenlenen):
            bildir(istek, 'hata', 'Bu programı düzenleme yetkin yok. Yalnızca kendi eklediğin programları düzenleyebilirsin.')
            duzenlenen = None
    akis_kayitlari = haftalik_akis()
    gruplu = gunlere_grupla(akis_kayitlari)
    gunler = []
    for no, ad in GUN_ADLARI.items():
        gunler.append({'no': no, 'ad': ad, 'programlar': [
            {'k': k, 'satir': akis_satiri(k), 'bas': ss_dd(k.baslangic), 'duzenle': _akis_duzenleyebilir(kullanici, k)}
            for k in gruplu.get(no, [])]})
    yayincilar = _yayincilar(kullanici)
    baglam = {
        'duzenlenen': duzenlenen,
        'd_bas': ss_dd(duzenlenen.baslangic) if duzenlenen else '',
        'd_bit': ss_dd(duzenlenen.bitis) if duzenlenen else '',
        'd_ek_ad': duzenlenen.dj_adi if duzenlenen and duzenlenen.dj_adi and duzenlenen.dj_adi not in yayincilar else '',
        'gun_listesi': list(GUN_ADLARI.items()),
        'yayincilar': yayincilar,
        'akis_var': bool(akis_kayitlari),
        'gunler': gunler,
        'silebilir': tam,
        'tam': tam,
    }
    return panel(istek, 'panel/akis.html', baglam, 'Yayın akışı')


# ---------------------------------------------------------------- şarkı istekleri

def _istek_sorgusu(kullanici):
    sorgu = Istek.objects.all()
    if not tum_istekleri_gorur(kullanici):
        canli = canli_yayin_bilgisi()
        sorgu = sorgu.filter(tarih__gte=zaman_damgasindan(canli['baslangic'])) if canli else sorgu.none()
    return sorgu


@bolum('istekler')
@require_http_methods(['GET', 'POST'])
def istekler(istek):
    kullanici = istek.user
    temel = _istek_sorgusu(kullanici)
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        secilen = idler(girdi(istek, 'id'))
        if islem == 'sil':
            temel.filter(id__in=secilen).delete()
            bildir(istek, 'basari', 'İstekler silindi.' if len(secilen) > 1 else 'İstek silindi.')
        elif islem == 'temizle':
            temel.filter(okundu=True).delete()
            bildir(istek, 'basari', 'Okunmuş istekler temizlendi.')
        elif islem == 'tumu_okundu':
            temel.update(okundu=True)
            bildir(istek, 'basari', 'Tüm istekler okundu işaretlendi.')
        else:
            temel.filter(id__in=secilen).update(okundu=True)
            bildir(istek, 'basari', 'İstek okundu işaretlendi.')
        return yonlendir('/dj/istekler')

    filtre = istek.GET.get('filtre', '')
    sorgu = temel
    if filtre == 'okunmamis':
        sorgu = sorgu.filter(okundu=False)
    elif filtre == 'calinanlar':
        sorgu = sorgu.filter(calindi=True)
    elif filtre == 'mesajli':
        sorgu = sorgu.exclude(mesaj__isnull=True).exclude(mesaj='')
    else:
        filtre = 'hepsi'
    kayitlar = list(sorgu.order_by('-id')[:200])
    gruplu = {}
    for i in kayitlar:
        anahtar = ' '.join(i.sarki.split()).lower()
        grup = gruplu.setdefault(anahtar, {'kayit': i, 'isteyenler': [], 'adet': 0, 'idler': []})
        grup['isteyenler'].append(i.ad)
        grup['adet'] += 1
        grup['idler'].append(str(i.id))
        if i.mesaj and not grup['kayit'].mesaj:
            grup['kayit'] = i
    gruplar = []
    for g in gruplu.values():
        i = g['kayit']
        g['durum'] = 'çalındı' if i.calindi else ('okundu' if i.okundu else 'bekliyor')
        g['id_metni'] = ','.join(g['idler'])
        gruplar.append(g)
    baglam = {
        'kayit_sayisi': len(kayitlar),
        'bekleyen': temel.filter(okundu=False).count(),
        'filtre': filtre,
        'filtreler': [('hepsi', 'Hepsini göster'), ('okunmamis', 'Sadece okunmamışlar'),
                      ('mesajli', 'Sadece mesajlı olanlar'), ('calinanlar', 'Çalınanlar')],
        'gruplar': gruplar,
        'csv_hakki': tum_istekleri_gorur(kullanici),
        'kapsam_bu_yayin': not tum_istekleri_gorur(kullanici),
    }
    return panel(istek, 'panel/istekler.html', baglam, 'Şarkı istekleri')


# ---------------------------------------------------------------- DJ başvuruları

DURUM_METNI = {'bekliyor': 'bekliyor', 'kabul': 'kabul edildi', 'red': 'reddedildi'}


@bolum('basvurular')
@require_http_methods(['GET', 'POST'])
def basvurular(istek):
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        b = Basvuru.objects.filter(id=tamsayi(girdi(istek, 'id'))).first()
        if b and islem == 'sil':
            b.delete()
            bildir(istek, 'basari', 'Başvuru silindi.')
        elif b and islem in ('kabul', 'red', 'bekliyor'):
            if b.durum != islem:
                b.durum = islem
                b.save(update_fields=['durum'])
                from api.goruntuler import basvuru_yaniti
                basvuru_yaniti(b, islem)
            bildir(istek, 'basari', 'Başvurunun durumu güncellendi.')
        return yonlendir('/dj/basvurular')
    liste = list(Basvuru.objects.order_by('-id')[:200])
    for b in liste:
        b.durum_metni = DURUM_METNI.get(b.durum, b.durum)
    from urllib.parse import quote
    return panel(istek, 'panel/basvurular.html', {
        'basvurular': liste, 'konu': quote(ayar('site_adi') + ' DJ başvurunuz'),
        'smtp_var': eposta.smtp_tanimli_mi()}, 'DJ başvuruları')


# ---------------------------------------------------------------- iletişim mesajları

@bolum('mesajlar')
@require_http_methods(['GET', 'POST'])
def mesajlar(istek):
    if not acik_mi('iletisim_acik'):
        bildir(istek, 'hata', 'İletişim formu kapalı. Açmak için Site ayarları bölümüne bak.')
        return yonlendir('/dj/panel' if izin(istek.user, 'panel') else '/dj/canli')
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        m = Mesaj.objects.filter(id=tamsayi(girdi(istek, 'id'))).first()
        if m and islem == 'sil':
            m.delete()
            bildir(istek, 'basari', 'Mesaj silindi.')
        elif m and islem == 'yanitla':
            metin = kes(girdi(istek, 'yanit'), 5000)
            if not metin:
                bildir(istek, 'hata', 'Yanıt yazısı boş olamaz.')
            elif not eposta.smtp_tanimli_mi():
                bildir(istek, 'hata', 'E-posta ayarları yapılmadığı için yanıt gönderilemedi. Site ayarları, İletişim sekmesindeki SMTP bölümünü doldur.')
            elif asildi_mi('yanit', istek.user.id, 30, 3600):
                bildir(istek, 'hata', 'Kısa sürede çok fazla yanıt gönderdin. Biraz sonra tekrar dene.')
            else:
                govde = metin + '\n\n---\n' + 'Senin mesajın (%s):\n%s' % (tarih_yaz(m.tarih), m.mesaj)
                eposta.gonder([m.eposta], 'Ynt: ' + m.konu, govde, yanit_adresi=ham_ayar('iletisim_eposta') or None)
                m.yanit, m.yanit_tarihi, m.okundu = metin, timezone.now(), True
                m.save(update_fields=['yanit', 'yanit_tarihi', 'okundu'])
                bildir(istek, 'basari', 'Yanıtın gönderildi: ' + m.eposta)
        elif m:
            m.okundu = True
            m.save(update_fields=['okundu'])
            bildir(istek, 'basari', 'Mesaj okundu işaretlendi.')
        return yonlendir('/dj/mesajlar')
    return panel(istek, 'panel/mesajlar.html', {
        'mesajlar': list(Mesaj.objects.order_by('-id')[:200]), 'smtp_var': eposta.smtp_tanimli_mi()},
        'İletişim mesajları')


# ---------------------------------------------------------------- duyurular

SURELER = [('5', '5 saat'), ('10', '10 saat'), ('24', '1 gün'), ('48', '2 gün'), ('168', '1 hafta'), ('0', 'Süresiz')]


@bolum('duyurular')
@require_http_methods(['GET', 'POST'])
def duyurular(istek):
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        if islem == 'sil':
            Duyuru.objects.filter(id=tamsayi(girdi(istek, 'id'))).delete()
            bildir(istek, 'basari', 'Duyuru silindi.')
            return yonlendir('/dj/duyurular')
        baslik = kes(girdi(istek, 'baslik'), 120)
        metin = kes(girdi(istek, 'metin'), 1000)
        sure = girdi(istek, 'sure')
        pencere = girdi(istek, 'pencere') == 'evet'
        if not baslik or not metin:
            bildir(istek, 'hata', 'Duyuru başlığı ve metni zorunlu.')
            return yonlendir('/dj/duyurular')

        def bitis_hesapla():
            saat = tamsayi(sure, 24) if sure in dict(SURELER) else 24
            return timezone.now() + dt.timedelta(hours=saat) if saat > 0 else None

        if islem == 'guncelle':
            d = Duyuru.objects.filter(id=tamsayi(girdi(istek, 'id'))).first()
            if not d:
                bildir(istek, 'hata', 'Düzenlenecek duyuru bulunamadı.')
                return yonlendir('/dj/duyurular')
            d.baslik, d.metin, d.pencere = baslik, metin, pencere
            # Süreyi koru seçiliyse bitiş değişmez (7.1'de her düzenleme süreyi baştan başlatıyordu).
            if sure != 'koru':
                d.bitis = bitis_hesapla()
            d.save()
            bildir(istek, 'basari', 'Duyuru güncellendi.')
        else:
            if sure not in dict(SURELER):
                sure = '24'
            Duyuru.objects.create(baslik=baslik, metin=metin, pencere=pencere, bitis=bitis_hesapla())
            bildir(istek, 'basari', 'Duyuru yayınlandı.')
        return yonlendir('/dj/duyurular')
    duzenlenen = None
    if istek.GET.get('duzenle'):
        duzenlenen = Duyuru.objects.filter(id=tamsayi(istek.GET.get('duzenle'))).first()
    sureler = list(SURELER)
    if duzenlenen:
        koru = 'Süreyi değiştirme (' + ('bitiş: ' + tarih_yaz(duzenlenen.bitis) if duzenlenen.bitis else 'süresiz') + ')'
        sureler = [('koru', koru)] + sureler
    return panel(istek, 'panel/duyurular.html', {
        'duyurular': list(Duyuru.objects.order_by('-id')[:100]), 'duzenlenen': duzenlenen, 'sureler': sureler,
        'secili_sure': 'koru' if duzenlenen else '24', 'simdi': timezone.now()}, 'Duyurular')


# ---------------------------------------------------------------- elle bildirim

@bolum('bildirim')
@require_http_methods(['GET', 'POST'])
def bildirim(istek):
    if not acik_mi('push_acik'):
        bildir(istek, 'hata', 'Bildirimler kapalı. Açmak için Site ayarları, Bildirimler sekmesine bak.')
        return yonlendir('/dj/panel' if izin(istek.user, 'panel') else '/dj/canli')
    sayi = abone_sayisi()
    baslik = kes(girdi(istek, 'baslik'), 80)
    metin = kes(girdi(istek, 'metin'), 240)
    if istek.method == 'POST':
        adim = girdi(istek, 'adim')
        if not baslik or not metin:
            bildir(istek, 'hata', 'Bildirim başlığı ve metni zorunlu.')
            return yonlendir('/dj/bildirim')
        if not push_hazir_mi():
            bildir(istek, 'hata', 'Bildirim anahtarları sunucuda tanımlı değil. Kurulum betiğini yeniden çalıştırman gerekiyor.')
            return yonlendir('/dj/bildirim')
        if sayi == 0:
            bildir(istek, 'hata', 'Henüz hiç abone yok, bildirim gönderilmedi.')
            return yonlendir('/dj/bildirim')
        if adim == 'gonder':
            if asildi_mi('elle-bildirim', istek.user.id, 10, 3600):
                bildir(istek, 'hata', 'Bir saat içinde en fazla on bildirim gönderebilirsin.')
                return yonlendir('/dj/bildirim')
            kayit = BildirimGecmisi.objects.create(baslik=baslik, metin=metin, gonderen=istek.user.ad_soyad,
                                                   abone_sayisi=sayi)
            kuyruga_ekle({'tur': 'push_hepsi', 'baslik': baslik, 'metin': metin, 'adres': '/', 'gecmis_id': kayit.id})
            bildir(istek, 'basari', 'Bildirim %d aboneye gönderilmek üzere sıraya alındı.' % sayi)
            return yonlendir('/dj/bildirim')
        # İlk adım: onay sorulur.
        return panel(istek, 'panel/bildirim.html', {'onay': True, 'baslik': baslik, 'metin': metin, 'sayi': sayi},
                     'Bildirim gönder')
    return panel(istek, 'panel/bildirim.html', {
        'onay': False, 'sayi': sayi, 'gecmis': list(BildirimGecmisi.objects.order_by('-id')[:50])}, 'Bildirim gönder')


# ---------------------------------------------------------------- sayfalar

@bolum('sayfalar')
@require_http_methods(['GET', 'POST'])
def sayfalar(istek):
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        no = tamsayi(girdi(istek, 'id'))
        if islem == 'sil':
            Sayfa.objects.filter(id=no).delete()
            bildir(istek, 'basari', 'Sayfa silindi.')
            return yonlendir('/dj/sayfalar')
        baslik = kes(girdi(istek, 'baslik'), 120)
        slug = slug_yap(girdi(istek, 'slug') or baslik)
        icerik = kes(istek.POST.get('icerik', ''), 200000)
        menude = girdi(istek, 'menude') == 'evet'
        sira = max(0, min(99, tamsayi(girdi(istek, 'sira'))))
        if not baslik or not slug:
            bildir(istek, 'hata', 'Sayfa başlığı zorunlu.')
        elif Sayfa.objects.filter(slug=slug).exclude(id=no).exists():
            bildir(istek, 'hata', 'Bu adres başka bir sayfada kullanılıyor.')
        elif islem == 'guncelle':
            if Sayfa.objects.filter(id=no).update(baslik=baslik, slug=slug, icerik=icerik, menude=menude, sira=sira):
                bildir(istek, 'basari', 'Sayfa güncellendi.')
            else:
                bildir(istek, 'hata', 'Düzenlenecek sayfa bulunamadı.')
        else:
            Sayfa.objects.create(baslik=baslik, slug=slug, icerik=icerik, menude=menude, sira=sira)
            bildir(istek, 'basari', 'Sayfa eklendi.')
        return yonlendir('/dj/sayfalar')
    duzenlenen = None
    if istek.GET.get('duzenle'):
        duzenlenen = Sayfa.objects.filter(id=tamsayi(istek.GET.get('duzenle'))).first()
    return panel(istek, 'panel/sayfalar.html', {
        'sayfalar': list(Sayfa.objects.order_by('sira', 'id')), 'duzenlenen': duzenlenen},
        'Sayfalar', betikler=['js/onizleme.js'])


# ---------------------------------------------------------------- kullanıcılar

@bolum('kullanicilar')
@require_http_methods(['GET', 'POST'])
def kullanicilar(istek):
    ben = istek.user
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        hedef = Kullanici.objects.filter(id=tamsayi(girdi(istek, 'id'))).first()
        yonetici_sayisi = Kullanici.objects.filter(rol='yonetici').count()
        if islem == 'ekle':
            kadi = kes(girdi(istek, 'kullanici_adi'), 40)
            ad = kes(girdi(istek, 'ad_soyad'), 80)
            adres = kes(girdi(istek, 'eposta'), 120)
            sifre = istek.POST.get('sifre', '')
            rol = girdi(istek, 'rol')
            if not kadi or not ad:
                bildir(istek, 'hata', 'Ad soyad ve kullanıcı adı zorunlu.')
            elif len(sifre) < 8:
                bildir(istek, 'hata', 'Şifre en az 8 karakter olmalı.')
            elif rol not in ROL_ADLARI:
                bildir(istek, 'hata', 'Geçersiz rol.')
            elif adres and not eposta_gecerli_mi(adres):
                bildir(istek, 'hata', 'E-posta adresi geçerli değil.')
            elif Kullanici.objects.filter(kullanici_adi__iexact=kadi).exists():
                bildir(istek, 'hata', 'Bu kullanıcı adı zaten var.')
            else:
                Kullanici.objects.create_user(kadi, sifre, ad_soyad=ad, eposta=adres or None, rol=rol)
                bildir(istek, 'basari', ad + ' için hesap açıldı.')
        elif islem == 'sifre' and hedef:
            sifre = istek.POST.get('sifre', '')
            if len(sifre) < 8:
                bildir(istek, 'hata', 'Şifre en az 8 karakter olmalı.')
            else:
                hedef.set_password(sifre)
                hedef.save(update_fields=['password'])
                bildir(istek, 'basari', hedef.ad_soyad + ' için şifre değiştirildi.')
        elif islem == 'rol' and hedef:
            rol = girdi(istek, 'rol')
            if rol not in ROL_ADLARI:
                bildir(istek, 'hata', 'Geçersiz rol.')
            elif hedef.rol == 'yonetici' and rol != 'yonetici' and yonetici_sayisi <= 1:
                bildir(istek, 'hata', 'Son yöneticinin rolü değiştirilemez.')
            else:
                hedef.rol = rol
                hedef.save(update_fields=['rol'])
                bildir(istek, 'basari', 'Rol güncellendi.')
        elif islem == 'yetki' and hedef:
            if hedef.yonetici_mi:
                bildir(istek, 'hata', 'Yöneticinin bütün yetkileri zaten açık.')
            else:
                gecerli = [k for k, _ in EK_YETKILER]
                hedef.ek_yetkiler = [y for y in istek.POST.getlist('yetkiler') if y in gecerli]
                hedef.save(update_fields=['ek_yetkiler'])
                bildir(istek, 'basari', hedef.ad_soyad + ' için yetkiler kaydedildi.')
        elif islem == 'sil' and hedef:
            if hedef.rol == 'yonetici' and yonetici_sayisi <= 1:
                bildir(istek, 'hata', 'Son yönetici hesabı silinemez.')
            elif hedef.id == ben.id:
                bildir(istek, 'hata', 'Kendi hesabını silemezsin.')
            else:
                if dj_yayinda_mi(hedef):
                    yayini_bitir(True)
                hedef.delete()
                bildir(istek, 'basari', 'Hesap silindi.')
        return yonlendir('/dj/kullanicilar')
    liste = list(Kullanici.objects.order_by('id'))
    for k in liste:
        k.rol_adi = ROL_ADLARI.get(k.rol, k.rol)
        k.ozet = yetki_ozeti(k)
    return panel(istek, 'panel/kullanicilar.html', {'kullanicilar': liste, 'roller': list(ROL_ADLARI.items()),
                                                    'ek_yetkiler': EK_YETKILER}, 'Kullanıcılar')


# ---------------------------------------------------------------- site ayarları

ONAYLAR = ['basvuru_acik', 'bakim_modu', 'suan_goster', 'parca_goster', 'dinleyici_goster', 'sunucu_takip',
           'gecmis_acik', 'top_acik', 'dinleyici_kayit', 'sunucu_ozet', 'istek_acik', 'istek_yayinda',
           'iletisim_acik', 'cerez_kutusu', 'push_acik']
METINLER = {
    'site_adi': 80, 'site_basligi': 140, 'site_aciklamasi': 300, 'alt_bilgi': 200, 'otomatik_dj': 60,
    'iletisim_eposta': 120, 'iletisim_telefon': 40, 'iletisim_adres': 200,
    'istek_metni': 400, 'istek_kapali_metni': 400, 'yayin_yok_metni': 400, 'bos_gun_metni': 400,
    'iletisim_metni': 400, 'basvuru_metni': 1500, 'cerez_metni': 400, 'hakkimizda_metni': 4000,
    'bakim_metni': 1000, 'istatistik_kodu': 4000,
    'smtp_sunucu': 200, 'smtp_kullanici': 200, 'smtp_gonderen': 120, 'smtp_gonderen_adi': 80,
    'eposta_kabul_metni': 2000, 'eposta_red_metni': 2000,
    'push_hosgeldin_baslik': 80, 'push_hosgeldin_metin': 240, 'push_yayin_baslik': 80, 'push_yayin_metin': 240,
    'push_hatirlat_baslik': 80, 'push_hatirlat_metin': 240,
}
SOSYAL = ['sosyal_facebook', 'sosyal_instagram', 'sosyal_x', 'sosyal_tiktok', 'sosyal_youtube',
          'sosyal_telegram', 'sosyal_whatsapp']
SOSYAL_ADLARI = {'sosyal_facebook': 'Facebook', 'sosyal_instagram': 'Instagram', 'sosyal_x': 'X',
                 'sosyal_tiktok': 'TikTok', 'sosyal_youtube': 'YouTube', 'sosyal_telegram': 'Telegram',
                 'sosyal_whatsapp': 'WhatsApp'}


def _http_adresi_mi(adres):
    from urllib.parse import urlsplit
    try:
        parca = urlsplit(adres)
    except ValueError:
        return False
    return parca.scheme in ('http', 'https') and bool(parca.hostname) and ' ' not in adres and len(adres) <= 500


@bolum('ayarlar')
@require_http_methods(['GET', 'POST'])
def ayarlar(istek):
    if istek.method == 'POST':
        kaldirilacak = istek.POST.get('gorsel_kaldir', '')
        if kaldirilacak in TURLER:
            gorsel_kaldir(kaldirilacak)
            kutu_bildir(istek, TURLER[kaldirilacak]['ad'] + ' kaldırıldı. Aynı anda başka alanları değiştirdiysen onlar kaydedilmedi, gerekirse tekrar Kaydet düğmesine bas.')
            return yonlendir('/dj/ayarlar')
        if not girdi(istek, 'site_adi'):
            kutu_bildir(istek, 'Site adı boş bırakılamaz. Hiçbir ayar kaydedilmedi.')
            return yonlendir('/dj/ayarlar')
        yayin_url = girdi(istek, 'yayin_url')
        if yayin_url and not _http_adresi_mi(yayin_url):
            kutu_bildir(istek, 'Yayın adresi geçerli bir adres değil.')
            return yonlendir('/dj/ayarlar')
        hatali_sosyal = [SOSYAL_ADLARI[s] for s in SOSYAL if girdi(istek, s) and not _http_adresi_mi(girdi(istek, s))]
        if hatali_sosyal:
            kutu_bildir(istek, 'Şu sosyal medya adresleri geçerli değil, http ya da https ile başlamalı: ' +
                        ', '.join(hatali_sosyal) + '. Hiçbir ayar kaydedilmedi.')
            return yonlendir('/dj/ayarlar')
        adres = girdi(istek, 'iletisim_eposta')
        gonderen = girdi(istek, 'smtp_gonderen')
        for alan, deger in (('İletişim e-posta adresi', adres), ('Gönderen e-posta adresi', gonderen)):
            if deger and not eposta_gecerli_mi(deger):
                kutu_bildir(istek, alan + ' geçerli değil. Hiçbir ayar kaydedilmedi.')
                return yonlendir('/dj/ayarlar')
        dilim = girdi(istek, 'zaman_dilimi')
        if dilim not in gecerli_dilimler():
            dilim = 'Europe/Istanbul'

        yeni = {k: kes(girdi(istek, k), uzunluk) for k, uzunluk in METINLER.items()}
        yeni.update({k: ('1' if girdi(istek, k) == 'evet' else '0') for k in ONAYLAR})
        yeni.update({k: girdi(istek, k) for k in SOSYAL})
        yeni.update({
            'zaman_dilimi': dilim,
            'saat_yontemi': 'elle' if girdi(istek, 'saat_yontemi') == 'elle' else 'dilim',
            'yayin_url': yayin_url,
            'akis_esnemesi': max(0, min(120, tamsayi(girdi(istek, 'akis_esnemesi'), 30))),
            'istek_sinir': max(0, min(600, tamsayi(girdi(istek, 'istek_sinir'), 60))),
            'istek_saklama_gunu': max(1, min(90, tamsayi(girdi(istek, 'istek_saklama_gunu'), 7))),
            'yedek_sayisi': max(1, min(60, tamsayi(girdi(istek, 'yedek_sayisi'), 7))),
            'push_hatirlat_dakika': max(1, min(120, tamsayi(girdi(istek, 'push_hatirlat_dakika'), 10))),
            'smtp_port': max(1, min(65535, tamsayi(girdi(istek, 'smtp_port'), 587))),
            'smtp_guvenlik': girdi(istek, 'smtp_guvenlik') if girdi(istek, 'smtp_guvenlik') in ('starttls', 'ssl', 'yok') else 'starttls',
            'erisim_araclari': ','.join(k for k, _ in TUM_ERISIM_ARACLARI if girdi(istek, 'erisim_' + k) == 'evet'),
        })
        if girdi(istek, 'smtp_sifre_sil') == 'evet':
            yeni['smtp_sifre'] = ''
        elif istek.POST.get('smtp_sifre'):
            yeni['smtp_sifre'] = eposta.sifrele(istek.POST.get('smtp_sifre')[:500])
        ayarlari_kaydet(yeni)

        hatalar = []
        for tur in TURLER:
            dosya = istek.FILES.get('gorsel_' + tur)
            if dosya is None:
                continue
            sonuc, hata = gorsel_yukle(tur, dosya)
            if sonuc is False and hata:
                hatalar.append(hata)

        if yeni['saat_yontemi'] == 'elle':
            fark = saat_farkini_hesapla(girdi(istek, 'el_gun'), girdi(istek, 'el_ay'), girdi(istek, 'el_yil'),
                                        girdi(istek, 'el_saat'), girdi(istek, 'el_dakika'))
            if fark is None:
                ayar_kaydet('saat_yontemi', 'dilim')
                kutu_bildir(istek, 'Elle girilen tarih ve saat anlaşılamadı. Saat dilimi yöntemine geri dönüldü, alanları kontrol edip tekrar dene.')
                return yonlendir('/dj/ayarlar')
            ayar_kaydet('saat_farki_dakika', fark)
        if hatalar:
            kutu_bildir(istek, 'Ayarlar kaydedildi ama görsel yüklenemedi. ' + ' '.join(hatalar))
        else:
            kutu_bildir(istek, 'Değişiklikler kaydedildi.')
        return yonlendir('/dj/ayarlar')

    yerel = yerel_zaman()
    # 7.1'deki gibi boş bırakılan yazının yerinde varsayılanı görünür.
    a = {k: ayar(k) for k in METINLER}
    a.update({k: ham_ayar(k) for k in SOSYAL + ['yayin_url', 'smtp_port', 'smtp_guvenlik']})
    for k in ('otomatik_dj', 'akis_esnemesi', 'istek_sinir', 'istek_saklama_gunu', 'yedek_sayisi',
              'push_hatirlat_dakika', 'smtp_port', 'smtp_guvenlik', 'eposta_kabul_metni', 'eposta_red_metni',
              'push_hosgeldin_baslik', 'push_hosgeldin_metin', 'push_yayin_baslik', 'push_yayin_metin',
              'push_hatirlat_baslik', 'push_hatirlat_metin'):
        a[k] = ayar(k)
    acik = {k: acik_mi(k) for k in ONAYLAR}
    secili_araclar = set(ayar('erisim_araclari').split(','))
    gorseller = []
    for tur, bilgi in TURLER.items():
        ek = {'banner': ' Banner, ana sayfanın en üstünde görünür. Geniş, yatay bir görsel yükle. Dikey fotoğraf sayfayı gereksiz uzatır.',
              'logo': ' Logo, üst bölümde site adının yanında görünür.',
              'favicon': ' Favicon, tarayıcı sekmesinde ve yer imlerinde görünen küçük simgedir.'}[tur]
        gorseller.append({'tur': tur, 'ad': bilgi['ad'], 'var': gorsel_var_mi(tur), 'ek': ek})
    baglam = {
        'a': a, 'acik': acik,
        'sekmeler': [('genel', 'Genel'), ('yayin', 'Yayın'), ('istekler', 'İstekler'), ('iletisim', 'İletişim'),
                     ('yazilar', 'Yazılar'), ('bildirimler', 'Bildirimler'), ('erisim', 'Erişilebilirlik')],
        'gorseller': gorseller,
        'saat_yontemi': ayar('saat_yontemi'),
        'fark_metni': fark_metni(),
        'simdi_metni': yerel.strftime('%d.%m.%Y %H:%M'),
        'el': {'gun': yerel.day, 'ay': yerel.month, 'yil': yerel.year, 'saat': yerel.hour, 'dakika': yerel.strftime('%M')},
        'aylar': list(AYLAR.items()),
        'dilimler': gecerli_dilimler(),
        'secili_dilim': ayar('zaman_dilimi'),
        'smtp_sifre_var': bool(ham_ayar('smtp_sifre')),
        'abone_sayisi': abone_sayisi(),
        'push_hazir': push_hazir_mi(),
        'vapid_acik': settings.VAPID_ACIK,
        'araclar': [{'kod': k, 'ad': ad, 'secili': k in secili_araclar} for k, ad in TUM_ERISIM_ARACLARI],
    }
    return panel(istek, 'panel/ayarlar.html', baglam, 'Site ayarları', betikler=['js/ayarlar.js'])


# ---------------------------------------------------------------- dinleyici istatistikleri

def _gun_metni(tarih):
    return '%d %s %d' % (tarih.day, AYLAR.get(tarih.month, ''), tarih.year)


@bolum('istatistik')
def istatistik(istek):
    if not dinleyici_kaydi_acik_mi():
        return panel(istek, 'panel/istatistik.html', {'kapali': True}, 'Dinleyici istatistikleri')
    ozet = dinleyici_ozeti()
    durum = sunucu_durumu() if acik_mi('sunucu_takip') else {'dinleyici': None}
    bugun = [{'saat': '%02d' % s.saat_no, 'ortalama': round(s.toplam / max(1, s.olcum)), 'enyuksek': s.enyuksek}
             for s in ozet['bugun'] if s.toplam > 0]
    gunler = [{'gun': _gun_metni(g['gun']), 'ortalama': round(g['toplam'] / max(1, g['olcum'])),
               'enyuksek': g['enyuksek']} for g in ozet['gunler']]
    rekor = ozet['rekor']
    return panel(istek, 'panel/istatistik.html', {
        'kapali': False, 'dinleyen': durum.get('dinleyici'), 'bugun': bugun, 'gunler': gunler,
        'gun_sayisi': ozet['gun_sayisi'],
        'rekor': {'sayi': rekor.enyuksek, 'gun': _gun_metni(rekor.gun), 'saat': rekor.saat_no} if rekor else None,
    }, 'Dinleyici istatistikleri')


# ---------------------------------------------------------------- sağlık ve yedek

@bolum('saglik')
@require_http_methods(['GET', 'POST'])
def saglik(istek):
    from cekirdek import saglik as saglik_kontrol
    from cekirdek import yedek
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        ad = girdi(istek, 'ad')
        if islem == 'yedek_al':
            try:
                yol = yedek.yedek_al('elle')
                bildir(istek, 'basari', 'Yedek alındı: ' + yol.name)
            except Exception:
                import logging
                logging.getLogger('radyo').exception('Yedek alınamadı')
                bildir(istek, 'hata', 'Yedek alınamadı. Son hata kayıtlarına bak.')
        elif islem == 'sil':
            yol = yedek.yedek_yolu(ad)
            if yol:
                yol.unlink()
                bildir(istek, 'basari', 'Yedek silindi: ' + yol.name)
            else:
                bildir(istek, 'hata', 'Yedek bulunamadı.')
        elif islem == 'geri_don':
            try:
                yedek.geri_don(ad)
            except Exception as hata:
                import logging
                logging.getLogger('radyo').exception('Yedeğe geri dönülemedi')
                bildir(istek, 'hata', 'Yedeğe geri dönülemedi: ' + (str(hata) if isinstance(hata, ValueError) else 'beklenmeyen bir hata oluştu, son hata kayıtlarına bak.'))
                return yonlendir('/dj/saglik')
            # Geri dönüşte bütün oturumlar kapanır; yeniden giriş gerekir.
            logout(istek)
            bildir(istek, 'basari', 'Yedeğe geri dönüldü. Güvenlik için bütün oturumlar kapatıldı, yeniden giriş yap.')
            return yonlendir('/dj')
        return yonlendir('/dj/saglik')
    kontroller = saglik_kontrol.kontroller(istek)
    from cekirdek.hata import son_hatalar
    boyut, hatalar = son_hatalar(10)
    liste = yedek.yedekler()
    for y in liste:
        y['tarih'] = tarih_yaz(dt.datetime.fromtimestamp(y['zaman'], tz=dt.timezone.utc))
        y['boyut_metni'] = ('%.1f megabayt' % (y['boyut'] / 1048576)).replace('.', ',') if y['boyut'] >= 1048576 \
            else ('%.1f kilobayt' % (y['boyut'] / 1024)).replace('.', ',')
    sorunlu = sum(1 for k in kontroller if not k['tamam'])
    return panel(istek, 'panel/saglik.html', {
        'kontroller': kontroller, 'sorunlu': sorunlu, 'hatalar': hatalar,
        'hata_boyutu': ('%.1f' % (boyut / 1024)).replace('.', ','), 'yedekler': liste,
        'yedek_sayisi': ayar('yedek_sayisi')}, 'Site sağlık kontrolü')


@bolum('saglik')
def yedek_dosyasi(istek, ad):
    from cekirdek import yedek
    yol = yedek.yedek_yolu(ad)
    if not yol:
        return HttpResponse('Yedek bulunamadı.', status=404, content_type='text/plain; charset=utf-8')
    yanit = FileResponse(open(yol, 'rb'), as_attachment=True, filename=yol.name, content_type='application/gzip')
    yanit['Cache-Control'] = 'no-store'
    return yanit


# ---------------------------------------------------------------- yayın kayıtları

@bolum('kayitlar')
def yayinlar(istek):
    kayitlar = list(YayinKaydi.objects.order_by('-id')[:100])
    return panel(istek, 'panel/yayinlar.html', {'kayitlar': kayitlar}, 'Yayın kayıtları')


# ---------------------------------------------------------------- hesabım

@bolum('hesabim')
@require_http_methods(['GET', 'POST'])
def hesabim(istek):
    kullanici = istek.user
    if istek.method == 'POST':
        islem = girdi(istek, 'islem')
        if islem == 'tanitim':
            kullanici.sahne_adi = kes(girdi(istek, 'sahne_adi'), 80) or None
            kullanici.tanitim = kes(girdi(istek, 'tanitim'), 1000) or None
            kullanici.kadroda = girdi(istek, 'kadroda') == 'evet'
            kullanici.save(update_fields=['sahne_adi', 'tanitim', 'kadroda'])
            if dj_yayinda_mi(kullanici):
                ayar_kaydet('canli_dj_ad', kullanici.gorunen_ad)
            bildir(istek, 'basari', 'Yayıncı bilgilerin kaydedildi.')
        elif islem == 'eposta':
            adres = kes(girdi(istek, 'eposta'), 120)
            if adres and not eposta_gecerli_mi(adres):
                bildir(istek, 'hata', 'E-posta adresi geçerli değil.')
            else:
                kullanici.eposta = adres or None
                kullanici.save(update_fields=['eposta'])
                bildir(istek, 'basari', 'E-posta adresin kaydedildi.')
        else:
            eski = istek.POST.get('eski_sifre', '')
            yeni = istek.POST.get('yeni_sifre', '')
            tekrar = istek.POST.get('yeni_sifre_tekrar', '')
            if not kullanici.check_password(eski):
                bildir(istek, 'hata', 'Şu anki şifren yanlış.')
            elif len(yeni) < 8:
                bildir(istek, 'hata', 'Yeni şifre en az 8 karakter olmalı.')
            elif yeni != tekrar:
                bildir(istek, 'hata', 'İki yeni şifre alanı aynı değil.')
            else:
                kullanici.set_password(yeni)
                kullanici.save(update_fields=['password'])
                from django.contrib.auth import update_session_auth_hash
                update_session_auth_hash(istek, kullanici)
                bildir(istek, 'basari', 'Şifren değiştirildi.')
        return yonlendir('/dj/hesabim')
    return panel(istek, 'panel/hesabim.html', {'rol_metni': ROL_ADLARI.get(kullanici.rol, kullanici.rol),
                                               'ozet': yetki_ozeti(kullanici)}, 'Hesabım')


__all__ = ['Q', 'simdi_utc', 'hatirlatma_dakikasi', 'PushAbone']
