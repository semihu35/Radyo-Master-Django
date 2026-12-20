"""
Saat yönetimi (7.1 saat.php ile aynı mantık).
Veri tabanında her şey UTC. Ekranda gösterilen saat = UTC + kaydırma dakikası.
Birinci yol saat dilimi tablosu, ikinci yol panelden elle girilen saattir.
"""
import datetime as dt
from zoneinfo import ZoneInfo, available_timezones

from django.utils import timezone

from .ayarlar import ayar

UTC = dt.timezone.utc

AYLAR = {1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan', 5: 'Mayıs', 6: 'Haziran',
         7: 'Temmuz', 8: 'Ağustos', 9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'}


def simdi_utc():
    return timezone.now()


def saat_kaydirmasi(an=None):
    if ayar('saat_yontemi') == 'elle':
        try:
            return int(ayar('saat_farki_dakika'))
        except ValueError:
            return 180
    try:
        bolge = ZoneInfo(ayar('zaman_dilimi'))
        an = an or simdi_utc()
        fark = an.astimezone(bolge).utcoffset()
        return int(fark.total_seconds() // 60)
    except Exception:
        try:
            return int(ayar('saat_farki_dakika'))
        except ValueError:
            return 180


def yerel_zaman(utc=None):
    """UTC zamanını yerel zamana çevirir. Dönen değer saf (tz bilgisiz) yerel saattir."""
    if utc is None:
        utc = simdi_utc()
    if timezone.is_naive(utc):
        utc = utc.replace(tzinfo=UTC)
    utc = utc.astimezone(UTC)
    return (utc + dt.timedelta(minutes=saat_kaydirmasi(utc))).replace(tzinfo=None)


def yerelden_utc(yerel):
    """Saf yerel saati UTC'ye çevirir."""
    utc = yerel - dt.timedelta(minutes=saat_kaydirmasi())
    return utc.replace(tzinfo=UTC)


def tarih_yaz(tarih):
    if not tarih:
        return ''
    return yerel_zaman(tarih).strftime('%d.%m.%Y %H:%M')


def saat_yaz(tarih):
    if not tarih:
        return ''
    return yerel_zaman(tarih).strftime('%H:%M')


def zaman_damgasindan(saniye):
    return dt.datetime.fromtimestamp(int(saniye), tz=UTC)


def saat_farkini_hesapla(gun, ay, yil, saat, dakika):
    try:
        gun, ay, yil, saat, dakika = int(gun), int(ay), int(yil), int(saat), int(dakika)
    except (TypeError, ValueError):
        return None
    if ay < 1 or ay > 12 or gun < 1 or gun > 31 or yil < 2024 or yil > 2100:
        return None
    if saat < 0 or saat > 23 or dakika < 0 or dakika > 59:
        return None
    try:
        girilen = dt.datetime(yil, ay, gun, saat, dakika, tzinfo=UTC)
    except ValueError:
        return None
    fark = round((girilen - simdi_utc()).total_seconds() / 60)
    # En yakın çeyrek saate yuvarlanır, yazarken geçen saniyeler sorun çıkarmasın.
    fark = int(round(fark / 15) * 15)
    if fark < -14 * 60 or fark > 14 * 60:
        return None
    return fark


def gecerli_dilimler():
    return sorted(available_timezones())


def fark_metni():
    f = saat_kaydirmasi()
    isaret = '+' if f >= 0 else '-'
    return '%s%d saat %d dakika' % (isaret, abs(f) // 60, abs(f) % 60)
