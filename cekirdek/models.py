"""
Veri tabanı tabloları.
7.1'deki on bir tablo aynı alanlarla korunur; yeni özellikler için birkaç tablo eklenir.
Bütün tarih ve saatler UTC tutulur. Yayın akışındaki saatler yereldir.
"""
import secrets

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class Ayar(models.Model):
    anahtar = models.CharField(max_length=60, primary_key=True)
    deger = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'ayarlar'


class KullaniciYonetici(BaseUserManager):
    def create_user(self, kullanici_adi, sifre=None, **alanlar):
        kullanici = self.model(kullanici_adi=kullanici_adi, **alanlar)
        kullanici.set_password(sifre)
        kullanici.save(using=self._db)
        return kullanici

    def create_superuser(self, kullanici_adi, sifre=None, **alanlar):
        alanlar.setdefault('rol', 'yonetici')
        alanlar.setdefault('ad_soyad', kullanici_adi)
        return self.create_user(kullanici_adi, sifre, **alanlar)


# Yöneticinin DJ'lere tek tek verebildiği ek yetkiler. Ek yetkiler yayında olmasa da çalışır.
EK_YETKILER = [
    ('akis_tam', 'Yayın akışının tamamını düzenleme (başkalarının programları ve silme dahil)'),
    ('duyurular', 'Duyurular'),
    ('sayfalar', 'Sayfalar'),
    ('basvurular', 'DJ başvuruları'),
    ('mesajlar', 'İletişim mesajları (görme, yanıtlama, silme)'),
    ('gecmis_istekler', 'Geçmiş istekleri görme ve CSV olarak indirme'),
    ('istatistik', 'Dinleyici istatistikleri'),
    ('kayitlar', 'Yayın kayıtları'),
    ('bildirim', 'Abonelere elle bildirim gönderme'),
]
EK_YETKI_ADLARI = dict(EK_YETKILER)


class Kullanici(AbstractBaseUser):
    kullanici_adi = models.CharField(max_length=40, unique=True)
    ad_soyad = models.CharField(max_length=80)
    eposta = models.CharField(max_length=120, null=True, blank=True)
    rol = models.CharField(max_length=20, default='dj')
    sahne_adi = models.CharField(max_length=80, null=True, blank=True)
    tanitim = models.TextField(null=True, blank=True)
    kadroda = models.BooleanField(default=False)
    olusturma = models.DateTimeField(default=timezone.now)
    ek_yetkiler = models.JSONField(default=list, blank=True)

    USERNAME_FIELD = 'kullanici_adi'
    REQUIRED_FIELDS = ['ad_soyad']
    objects = KullaniciYonetici()

    class Meta:
        db_table = 'kullanicilar'
        ordering = ['id']

    @property
    def son_giris(self):
        return self.last_login

    @property
    def yonetici_mi(self):
        return self.rol == 'yonetici'

    @property
    def gorunen_ad(self):
        return self.sahne_adi or self.ad_soyad

    def ek_yetki_var(self, yetki):
        return yetki in (self.ek_yetkiler or [])


class Akis(models.Model):
    gun = models.PositiveSmallIntegerField(db_index=True)
    baslangic = models.TimeField()
    bitis = models.TimeField()
    program = models.CharField(max_length=120)
    dj_adi = models.CharField(max_length=80, null=True, blank=True)
    # Programı ekleyen hesap. Temel DJ yalnızca kendi eklediği programları düzenler.
    ekleyen = models.ForeignKey('Kullanici', null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        db_table = 'akis'
        ordering = ['gun', 'baslangic', 'id']


def _takip_anahtari():
    return secrets.token_urlsafe(18)


class Istek(models.Model):
    ad = models.CharField(max_length=80)
    sarki = models.CharField(max_length=140)
    mesaj = models.CharField(max_length=500, null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    tarih = models.DateTimeField(default=timezone.now, db_index=True)
    okundu = models.BooleanField(default=False, db_index=True)
    calindi = models.BooleanField(default=False)
    # Dinleyicinin tarayıcısı "isteğin çalındı" duyurusu için bu anahtarla sorar.
    # İstek silinince anahtar da gider; başka hiçbir kayıt tutulmaz.
    takip = models.CharField(max_length=40, default=_takip_anahtari, db_index=True)

    class Meta:
        db_table = 'istekler'


class Mesaj(models.Model):
    ad = models.CharField(max_length=80)
    eposta = models.CharField(max_length=120)
    konu = models.CharField(max_length=120)
    mesaj = models.TextField()
    ip = models.CharField(max_length=45, null=True, blank=True)
    tarih = models.DateTimeField(default=timezone.now)
    okundu = models.BooleanField(default=False)
    yanit = models.TextField(null=True, blank=True)
    yanit_tarihi = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'mesajlar'


class Basvuru(models.Model):
    ad_soyad = models.CharField(max_length=80)
    eposta = models.CharField(max_length=120)
    telefon = models.CharField(max_length=30, null=True, blank=True)
    yas = models.PositiveSmallIntegerField(null=True, blank=True)
    program_turu = models.CharField(max_length=200, null=True, blank=True)
    gunler = models.CharField(max_length=120, null=True, blank=True)
    programlar = models.CharField(max_length=255, null=True, blank=True)
    seviye = models.CharField(max_length=80, null=True, blank=True)
    mesaj = models.TextField(null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    tarih = models.DateTimeField(default=timezone.now)
    durum = models.CharField(max_length=20, default='bekliyor')

    class Meta:
        db_table = 'basvurular'


class Sayfa(models.Model):
    slug = models.CharField(max_length=60, unique=True)
    baslik = models.CharField(max_length=120)
    icerik = models.TextField(null=True, blank=True)
    menude = models.BooleanField(default=True)
    sira = models.IntegerField(default=0)

    class Meta:
        db_table = 'sayfalar'
        ordering = ['sira', 'id']


class Duyuru(models.Model):
    baslik = models.CharField(max_length=120)
    metin = models.TextField()
    pencere = models.BooleanField(default=True)
    bitis = models.DateTimeField(null=True, blank=True)
    olusturma = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'duyurular'


class YayinKaydi(models.Model):
    kullanici_id = models.IntegerField(null=True, blank=True)
    dj_adi = models.CharField(max_length=80)
    program = models.CharField(max_length=120)
    baslangic = models.DateTimeField()
    bitis = models.DateTimeField(null=True, blank=True)
    otomatik_kapandi = models.BooleanField(default=False)

    class Meta:
        db_table = 'yayin_kaydi'


class ParcaGecmisi(models.Model):
    parca = models.CharField(max_length=200)
    anahtar = models.CharField(max_length=200, db_index=True)
    dj_adi = models.CharField(max_length=80, null=True, blank=True)
    tarih = models.DateTimeField(db_index=True)

    class Meta:
        db_table = 'parca_gecmisi'


class DinleyiciKaydi(models.Model):
    saat = models.CharField(max_length=13, unique=True)
    gun = models.DateField(db_index=True)
    saat_no = models.PositiveSmallIntegerField()
    toplam = models.IntegerField(default=0)
    olcum = models.IntegerField(default=0)
    enyuksek = models.IntegerField(default=0)

    class Meta:
        db_table = 'dinleyici_kaydi'


# ---- Yeni tablolar ----

class PushAbone(models.Model):
    """Tarayıcı bildirimi abonesi. Dış servis yoktur, bildirim doğrudan tarayıcı sağlayıcısına gider."""
    ucnokta = models.TextField(unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    olusturma = models.DateTimeField(default=timezone.now)
    son_basari = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'push_aboneler'


class PushHatirlatma(models.Model):
    abone = models.ForeignKey(PushAbone, on_delete=models.CASCADE, related_name='hatirlatmalar')
    akis = models.ForeignKey(Akis, on_delete=models.CASCADE, related_name='hatirlatmalar')
    olusturma = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'push_hatirlatmalar'
        unique_together = [('abone', 'akis')]


class BildirimGecmisi(models.Model):
    baslik = models.CharField(max_length=80)
    metin = models.CharField(max_length=240)
    gonderen = models.CharField(max_length=80)
    abone_sayisi = models.IntegerField(default=0)
    basarili = models.IntegerField(default=0)
    tarih = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'bildirim_gecmisi'
        ordering = ['-id']


class TanidikCihaz(models.Model):
    """Yöneticinin daha önce giriş yaptığı tarayıcılar. Yalnızca anahtarın özeti saklanır."""
    kullanici = models.ForeignKey(Kullanici, on_delete=models.CASCADE, related_name='cihazlar')
    ozet = models.CharField(max_length=64)
    ilk_giris = models.DateTimeField(default=timezone.now)
    son_giris = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'tanidik_cihazlar'
        unique_together = [('kullanici', 'ozet')]
