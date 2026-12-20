"""
Çalınan parça geçmişi ve dinleyici sayısı kayıtları (7.1 gecmis.php).
Yalnızca metin satırları tutulur; ses kaydı hiçbir zaman tutulmaz.
Kayıt tutma özellikleri varsayılan olarak kapalıdır; kapalıyken hiç kayıt tutulmaz.
"""
import datetime as dt
import re

from django.db import transaction
from django.db.models import Count, F, Max, Sum
from django.db.models.functions import Greatest

from .ayarlar import acik_mi, ayar_kaydet, ham_ayar
from .models import DinleyiciKaydi, ParcaGecmisi
from .saat import simdi_utc, yerel_zaman


def gecmis_acik_mi():
    return acik_mi('gecmis_acik')


def top_acik_mi():
    return acik_mi('top_acik')


def dinleyici_kaydi_acik_mi():
    return acik_mi('dinleyici_kayit')


def sunucu_ozeti_acik_mi():
    return acik_mi('sunucu_ozet')


def parca_anahtari(ad):
    return re.sub(r'\s+', ' ', str(ad or '').strip()).lower()


def gecmisi_isle(durum):
    if not durum or not durum.get('ulasildi'):
        return
    if gecmis_acik_mi() or top_acik_mi():
        parca = str(durum.get('parca') or '').strip()
        if parca:
            anahtar = parca_anahtari(parca)
            if anahtar[:200] != ham_ayar('son_parca_anahtari'):
                from .yayin import canli_yayin_bilgisi
                canli = canli_yayin_bilgisi()
                ParcaGecmisi.objects.create(parca=parca[:200], anahtar=anahtar[:200],
                                            dj_adi=canli['dj'] if canli else '', tarih=simdi_utc())
                ayar_kaydet('son_parca_anahtari', anahtar[:200])
    if dinleyici_kaydi_acik_mi() and durum.get('dinleyici') is not None:
        dinleyici_kaydet(int(durum['dinleyici']))


def dinleyici_kaydet(sayi):
    an = yerel_zaman()
    saat_anahtari = an.strftime('%Y-%m-%d %H')
    with transaction.atomic():
        kayit, yeni = DinleyiciKaydi.objects.select_for_update().get_or_create(
            saat=saat_anahtari,
            defaults={'gun': an.date(), 'saat_no': an.hour, 'toplam': sayi, 'olcum': 1, 'enyuksek': sayi})
        if not yeni:
            DinleyiciKaydi.objects.filter(id=kayit.id).update(
                toplam=F('toplam') + sayi, olcum=F('olcum') + 1, enyuksek=Greatest(F('enyuksek'), sayi))


def son_calinanlar(adet=50):
    return list(ParcaGecmisi.objects.order_by('-id')[:max(1, min(200, adet))])


def en_cok_calinanlar(gun=7, adet=10):
    sinir = simdi_utc() - dt.timedelta(days=max(1, min(365, gun)))
    return list(ParcaGecmisi.objects.filter(tarih__gte=sinir).values('anahtar')
                .annotate(parca=Max('parca'), adet=Count('id'))
                .order_by('-adet', 'parca')[:max(1, min(50, adet))])


def dinleyici_ozeti():
    bugun = yerel_zaman().date()
    gunler_sorgu = (DinleyiciKaydi.objects.values('gun')
                    .annotate(toplam=Sum('toplam'), olcum=Sum('olcum'), enyuksek=Max('enyuksek'))
                    .order_by('-gun'))
    return {
        'bugun': list(DinleyiciKaydi.objects.filter(gun=bugun).order_by('saat_no')),
        'gunler': list(gunler_sorgu[:14]),
        'gun_sayisi': gunler_sorgu.count(),
        'rekor': DinleyiciKaydi.objects.order_by('-enyuksek', 'id').first(),
    }


def gecmisi_temizle():
    ParcaGecmisi.objects.filter(tarih__lt=simdi_utc() - dt.timedelta(days=30)).delete()
    # 7.1'de veri tabanının kendi tarihi kullanılıyordu; burada sitenin yerel günü esas alınır.
    DinleyiciKaydi.objects.filter(gun__lt=yerel_zaman().date() - dt.timedelta(days=365)).delete()
