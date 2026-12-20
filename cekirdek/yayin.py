"""
Yayın akışı, şu an çalan bilgisi ve canlı yayın beyanı (7.1 yayin.php karşılığı).
7.1'deki üç akış hatası düzeltildi:
- Esnek arama artık yalnızca gerçekten yakın saatleri bulur (dünün ya da yarının aynı saatini değil).
- Çakışan programlarda her zaman en son başlamış olan seçilir.
- Başlangıcı ve bitişi aynı olan kayıt 24 saatlik program sayılmaz.
"""
import time

from django.db import transaction

from .ayarlar import acik_mi, ayar, ayar_var_mi, ayarlari_kaydet, ham_ayar
from .models import Akis, Istek, Kullanici, YayinKaydi
from .saat import simdi_utc, yerel_zaman

GUN_ADLARI = {1: 'Pazartesi', 2: 'Salı', 3: 'Çarşamba', 4: 'Perşembe', 5: 'Cuma', 6: 'Cumartesi', 7: 'Pazar'}
HAFTA = 7 * 1440


def gun_adi(no):
    try:
        return GUN_ADLARI.get(int(no), '')
    except (TypeError, ValueError):
        return ''


def yerel_an():
    simdi = yerel_zaman()
    return {'gun': simdi.isoweekday(), 'dakika': simdi.hour * 60 + simdi.minute, 'saat': simdi.strftime('%H:%M')}


def saat_dakika(deger):
    if hasattr(deger, 'hour'):
        return deger.hour * 60 + deger.minute
    parca = str(deger or '').split(':')
    try:
        return int(parca[0]) * 60 + (int(parca[1]) if len(parca) > 1 else 0)
    except ValueError:
        return 0


def ss_dd(deger):
    if hasattr(deger, 'strftime'):
        return deger.strftime('%H:%M')
    return str(deger or '')[:5]


def _hafta_dakikasi(gun, dakika):
    return (int(gun) - 1) * 1440 + int(dakika)


def _sure(kayit):
    bas = saat_dakika(kayit.baslangic)
    bit = saat_dakika(kayit.bitis)
    if bit == bas:
        return 0
    return bit - bas if bit > bas else bit + 1440 - bas


def tum_akis():
    return list(Akis.objects.all())


def akistan_bul(an=None, kayitlar=None):
    """Şu an süren programı bulur. Birden çok varsa en son başlamış olan seçilir."""
    an = an or yerel_an()
    simdi = _hafta_dakikasi(an['gun'], an['dakika'])
    en_iyi, en_kisa = None, None
    for kayit in (kayitlar if kayitlar is not None else tum_akis()):
        sure = _sure(kayit)
        if sure <= 0:
            continue
        basla = _hafta_dakikasi(kayit.gun, saat_dakika(kayit.baslangic))
        gecen = (simdi - basla) % HAFTA
        if gecen < sure and (en_kisa is None or gecen < en_kisa):
            en_iyi, en_kisa = kayit, gecen
    return en_iyi


def akistan_esnek_bul(esneme=None):
    """Programına yarım saat kala ya da yarım saat geçmiş de olsa aynı programı bulur."""
    if esneme is None:
        try:
            esneme = max(0, min(120, int(ayar('akis_esnemesi'))))
        except ValueError:
            esneme = 30
    an = yerel_an()
    kayitlar = tum_akis()
    kayit = akistan_bul(an, kayitlar)
    if kayit:
        return kayit
    simdi = _hafta_dakikasi(an['gun'], an['dakika'])
    en_iyi, en_kucuk = None, None
    for k in kayitlar:
        if _sure(k) <= 0:
            continue
        basla = _hafta_dakikasi(k.gun, saat_dakika(k.baslangic))
        bitis = basla + _sure(k)
        # Başlangıca uzaklık (erken başlama) ya da bitişten sonra geçen süre (geç kalma).
        erken = (basla - simdi) % HAFTA
        gec = (simdi - bitis) % HAFTA
        fark = min(erken, gec)
        if fark <= esneme and (en_kucuk is None or fark < en_kucuk):
            en_iyi, en_kucuk = k, fark
    return en_iyi


def _uzaklik(kayit, an):
    simdi = _hafta_dakikasi(an['gun'], an['dakika'])
    basla = _hafta_dakikasi(kayit.gun, saat_dakika(kayit.baslangic))
    uzaklik = (basla - simdi) % HAFTA
    if uzaklik == 0:
        uzaklik = HAFTA
    return uzaklik


def sonraki_program():
    an = yerel_an()
    kayitlar = [k for k in tum_akis() if _sure(k) > 0]
    if not kayitlar:
        return None
    simdiki = akistan_bul(an, kayitlar)
    en_iyi, en_kucuk = None, None
    for k in kayitlar:
        if simdiki and k.id == simdiki.id:
            continue
        uzaklik = _uzaklik(k, an)
        if en_kucuk is None or uzaklik < en_kucuk:
            en_iyi, en_kucuk = k, uzaklik
    if not en_iyi:
        return None
    gun_farki = (an['dakika'] + en_kucuk) // 1440
    if gun_farki == 0:
        ne_zaman = 'bugün'
    elif gun_farki == 1:
        ne_zaman = 'yarın'
    else:
        ne_zaman = gun_adi(en_iyi.gun) + ' günü'
    return {
        'kayit': en_iyi,
        'program': en_iyi.program,
        'dj_adi': en_iyi.dj_adi or '',
        'gun': en_iyi.gun,
        'baslangic': ss_dd(en_iyi.baslangic),
        'uzaklik': en_kucuk,
        'ne_zaman': ne_zaman + ' saat ' + ss_dd(en_iyi.baslangic),
    }


def cakisanlari_bul(gun, bas, bit, haric_id=None):
    """Aynı güne üst üste binen programlar (gece yarısını aşanlar 1440 eklenerek)."""
    sonuc = []
    y_bas, y_bit = saat_dakika(bas), saat_dakika(bit)
    if y_bit <= y_bas:
        y_bit += 1440
    sorgu = Akis.objects.filter(gun=gun)
    if haric_id:
        sorgu = sorgu.exclude(id=haric_id)
    for v in sorgu:
        v_bas, v_bit = saat_dakika(v.baslangic), saat_dakika(v.bitis)
        if v_bit <= v_bas:
            v_bit += 1440
        if y_bas < v_bit and v_bas < y_bit:
            sonuc.append(gun_adi(gun) + ' günü ' + v.program)
    return sonuc


# ---- Canlı yayın beyanı ----

def canli_yayin_var_mi():
    return ham_ayar('canli_aktif') == '1'


def canli_yayin_bilgisi():
    if not canli_yayin_var_mi():
        return None

    def sayi(anahtar):
        try:
            return int(ham_ayar(anahtar) or 0)
        except ValueError:
            return 0
    return {
        'dj': ham_ayar('canli_dj_ad'),
        'dj_tam_ad': ham_ayar('canli_dj_tam_ad') or ham_ayar('canli_dj_ad'),
        'dj_id': sayi('canli_dj_id'),
        'program': ham_ayar('canli_program'),
        'baslangic': sayi('canli_baslangic'),
        'dusme': sayi('canli_dusme'),
        'kayit_id': sayi('canli_kayit_id'),
    }


def dj_yayinda_mi(kullanici):
    if not canli_yayin_var_mi() or not kullanici:
        return False
    try:
        return int(ham_ayar('canli_dj_id') or 0) == kullanici.id
    except ValueError:
        return False


def dusme_zamani_hesapla(kayit=None):
    """Bitirilmeyen yayının kendiliğinden kapanacağı an (Unix saniyesi)."""
    an = yerel_an()
    simdi = int(time.time())
    if kayit:
        kalan = saat_dakika(kayit.bitis) - an['dakika']
        if kalan <= 0:
            kalan += 1440
        return simdi + (kalan + 15) * 60
    uc_saat = simdi + 3 * 3600
    sonraki = sonraki_program()
    if not sonraki:
        return uc_saat
    sonraki_zaman = simdi + sonraki['uzaklik'] * 60
    # Yayın her hâlükârda en az yarım saat açık kalsın.
    return max(simdi + 1800, min(sonraki_zaman, uc_saat))


def yayini_baslat(kullanici, elle_program=''):
    kayit = akistan_esnek_bul()
    program = kayit.program if kayit else (elle_program or '').strip()[:120]
    if not program:
        return False
    dusme = dusme_zamani_hesapla(kayit)
    with transaction.atomic():
        yk = YayinKaydi.objects.create(kullanici_id=kullanici.id, dj_adi=kullanici.ad_soyad,
                                       program=program, baslangic=simdi_utc())
        ayarlari_kaydet({
            'canli_aktif': '1',
            'canli_dj_id': kullanici.id,
            'canli_dj_ad': kullanici.gorunen_ad,
            'canli_dj_tam_ad': kullanici.ad_soyad,
            'canli_program': program,
            'canli_baslangic': int(time.time()),
            'canli_dusme': dusme,
            'canli_kayit_id': yk.id,
        })
    from . import isler
    isler.yayin_basladi_bildirimi(program, kullanici.gorunen_ad)
    isler.kanala_gonder('yayin', {'tur': 'yayin_basladi'})
    return True


def yayini_bitir(otomatik=False):
    """Yayın biterken mesajsız istekler silinir, mesajlı olanlar kayıt olarak kalır."""
    bilgi = canli_yayin_bilgisi()
    if not bilgi:
        return
    with transaction.atomic():
        if bilgi['kayit_id']:
            YayinKaydi.objects.filter(id=bilgi['kayit_id']).update(bitis=simdi_utc(), otomatik_kapandi=otomatik)
        Istek.objects.filter(mesaj__isnull=True).delete()
        Istek.objects.filter(mesaj='').delete()
        ayarlari_kaydet({
            'canli_aktif': '0', 'canli_dj_id': '', 'canli_dj_ad': '', 'canli_dj_tam_ad': '',
            'canli_program': '', 'canli_baslangic': '', 'canli_dusme': '', 'canli_kayit_id': '',
        })
    from . import isler
    isler.kanala_gonder('yayin', {'tur': 'yayin_bitti', 'otomatik': 1 if otomatik else 0})


def yayin_suresini_denetle():
    bilgi = canli_yayin_bilgisi()
    if not bilgi:
        return
    if bilgi['dusme'] and time.time() >= bilgi['dusme']:
        yayini_bitir(True)
        return
    # Yayındaki hesap silinmişse yayın açık kalmaz.
    if bilgi['dj_id'] and not Kullanici.objects.filter(id=bilgi['dj_id']).exists():
        yayini_bitir(True)


def istek_formu_acik_mi():
    if not acik_mi('istek_acik'):
        return False
    if not acik_mi('istek_yayinda'):
        return True
    return canli_yayin_var_mi()


def su_anki_yayin(sunucu_bilgisi=True):
    durum = {'parca': '', 'dinleyici': None, 'ulasildi': False}
    if sunucu_bilgisi and acik_mi('sunucu_takip'):
        from .sunucu import sunucu_durumu
        durum = sunucu_durumu()

    if ham_ayar('elle_aktif') == '1' and ayar_var_mi('elle_program'):
        sonuc = {'program': ham_ayar('elle_program'), 'dj': ham_ayar('elle_dj'), 'baslangic': '', 'bitis': '',
                 'kaynak': 'Panelden elle girildi', 'canli': False}
    elif canli_yayin_var_mi():
        c = canli_yayin_bilgisi()
        sonuc = {'program': c['program'], 'dj': c['dj'], 'baslangic': '', 'bitis': '',
                 'kaynak': 'Canlı yayın', 'canli': True}
    else:
        kayit = akistan_bul()
        if kayit:
            sonuc = {'program': kayit.program, 'dj': kayit.dj_adi or '', 'baslangic': ss_dd(kayit.baslangic),
                     'bitis': ss_dd(kayit.bitis), 'kaynak': 'Yayın akışından', 'canli': False}
        else:
            sonuc = {'program': ayar('otomatik_dj'), 'dj': '', 'baslangic': '', 'bitis': '',
                     'kaynak': 'Programsız saat', 'canli': False}
    sonuc['parca'] = durum.get('parca') or ''
    sonuc['dinleyici'] = durum.get('dinleyici')
    return sonuc


def haftalik_akis():
    return list(Akis.objects.all().order_by('gun', 'baslangic', 'id'))


def gunlere_grupla(akis):
    gruplu = {no: [] for no in GUN_ADLARI}
    for k in akis:
        gruplu.setdefault(int(k.gun), []).append(k)
    return gruplu


def akis_satiri(k, gun_ile=False):
    satir = ss_dd(k.baslangic) + ' - ' + ss_dd(k.bitis) + ', ' + k.program
    if k.dj_adi:
        satir += ', sunan ' + k.dj_adi
    return (gun_adi(k.gun) + ', ' + satir) if gun_ile else satir
