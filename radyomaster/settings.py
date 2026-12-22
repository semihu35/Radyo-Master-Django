"""
Radyo Master Django - genel yapılandırma.
Tasarım ve kodlama: Semih Uzunoğlu

Gizli bilgiler koda yazılmaz. Kurulum betiği hepsini /etc/radyo-master/ortam dosyasına yazar,
systemd bu dosyayı servislere ortam değişkeni olarak verir.
"""
import os
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SURUM = '1.0.0'


def _ortam(ad, varsayilan=''):
    return os.environ.get(ad, varsayilan)


def _ortam_dosyasini_oku():
    # manage.py elle çalıştırıldığında da aynı ayarlar kullanılsın.
    yol = _ortam('RM_ORTAM_DOSYASI', '/etc/radyo-master/ortam')
    try:
        with open(yol, encoding='utf-8') as dosya:
            for satir in dosya:
                satir = satir.strip()
                if not satir or satir.startswith('#') or '=' not in satir:
                    continue
                anahtar, deger = satir.split('=', 1)
                os.environ.setdefault(anahtar.strip(), deger.strip())
    except OSError:
        pass


_ortam_dosyasini_oku()

SECRET_KEY = _ortam('RM_SECRET_KEY')
DEBUG = _ortam('RM_DEBUG', '0') == '1'
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'gelistirme-anahtari-yalnizca-yerel'
    else:
        raise RuntimeError('RM_SECRET_KEY tanımlı değil. /etc/radyo-master/ortam dosyasını kontrol et.')

ALAN_ADLARI = [a.strip() for a in _ortam('RM_ALAN_ADLARI', 'localhost,127.0.0.1').split(',') if a.strip()]
ALLOWED_HOSTS = ALAN_ADLARI
HTTPS_KULLAN = _ortam('RM_HTTPS', '0') == '1'
CSRF_TRUSTED_ORIGINS = [('https://' if HTTPS_KULLAN else 'http://') + a for a in ALAN_ADLARI]

VERI_KLASORU = Path(_ortam('RM_VERI_KLASORU', str(KOK / 'veri')))
YUKLEME_KLASORU = VERI_KLASORU / 'yukleme'
YEDEK_KLASORU = VERI_KLASORU / 'yedekler'
HATA_KAYDI = VERI_KLASORU / 'kayitlar' / 'hata-kaydi.log'

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.staticfiles',
    'channels',
    'cekirdek',
    'onyuz',
    'panel',
    'api',
    'canli',
]

MIDDLEWARE = [
    'cekirdek.ara_katman.GuvenlikBasliklari',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'cekirdek.ara_katman.IstekHazirligi',
    'cekirdek.ara_katman.BakimKapisi',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'radyomaster.urls'
ASGI_APPLICATION = 'radyomaster.asgi.application'
WSGI_APPLICATION = 'radyomaster.wsgi.application'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [KOK / 'sablonlar'],
    'APP_DIRS': False,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.request',
            'cekirdek.baglam.genel',
        ],
        'builtins': ['cekirdek.templatetags.radyo', 'django.templatetags.static'],
        'string_if_invalid': '',
    },
}]

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': _ortam('RM_DB_AD', 'radyomaster'),
        'USER': _ortam('RM_DB_KULLANICI', 'radyomaster'),
        'PASSWORD': _ortam('RM_DB_SIFRE', ''),
        'HOST': _ortam('RM_DB_SUNUCU', '127.0.0.1'),
        'PORT': _ortam('RM_DB_PORT', '5432'),
        'CONN_MAX_AGE': 60,
        'CONN_HEALTH_CHECKS': True,
    }
}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REDIS_ADRESI = _ortam('RM_REDIS', 'redis://127.0.0.1:6379/0')
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_ADRESI,
        'KEY_PREFIX': 'rm',
        'TIMEOUT': 300,
    }
}
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {'hosts': [REDIS_ADRESI], 'prefix': 'rm-kanal'},
    }
}

AUTH_USER_MODEL = 'cekirdek.Kullanici'
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]

SESSION_ENGINE = 'django.contrib.sessions.backends.cached_db'
SESSION_COOKIE_NAME = 'rm_oturum'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = HTTPS_KULLAN
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
CSRF_COOKIE_NAME = 'rm_csrf'
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = HTTPS_KULLAN
CSRF_FAILURE_VIEW = 'cekirdek.goruntuler.csrf_hatasi'
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_CONTENT_TYPE_NOSNIFF = True
# Site https ile kurulduysa tarayıcı bir yıl boyunca yalnızca https kullanır.
SECURE_HSTS_SECONDS = 31536000 if HTTPS_KULLAN else 0
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
# Tarayıcılar bu başlığı yalnızca https sitelerde dikkate alır, http sitede konsola uyarı yazar.
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin' if HTTPS_KULLAN else None
X_FRAME_OPTIONS = 'DENY'
USE_X_FORWARDED_HOST = False

DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 3 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 400

LANGUAGE_CODE = 'tr'
TIME_ZONE = 'UTC'
USE_I18N = False
USE_TZ = True

STATIC_URL = '/varliklar/'
STATICFILES_DIRS = [KOK / 'varliklar']
STATIC_ROOT = VERI_KLASORU / 'statik'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'
                    if not DEBUG else 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
MEDIA_URL = '/yukleme/'
MEDIA_ROOT = YUKLEME_KLASORU

VAPID_OZEL = _ortam('RM_VAPID_OZEL')
VAPID_ACIK = _ortam('RM_VAPID_ACIK')
SIFRELEME_ANAHTARI = _ortam('RM_SIFRELEME_ANAHTARI')
DEPO = _ortam('RM_DEPO', 'semihu35/radyo-master-django')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {'duz': {'format': '[%(asctime)s] %(levelname)s %(name)s: %(message)s'}},
    'handlers': {
        'dosya': {
            'class': 'cekirdek.hata.HataDosyasi',
            'formatter': 'duz',
            'level': 'WARNING',
        },
        'konsol': {'class': 'logging.StreamHandler', 'formatter': 'duz', 'level': 'INFO'},
    },
    'loggers': {
        'django': {'handlers': ['dosya', 'konsol'], 'level': 'WARNING', 'propagate': False},
        # Bulunamadı ve yasak sayfa uyarıları hata kaydını doldurmasın; gerçek hatalar yine yazılır.
        'django.request': {'handlers': ['dosya', 'konsol'], 'level': 'ERROR', 'propagate': False},
        'django.security.csrf': {'handlers': ['konsol'], 'level': 'WARNING', 'propagate': False},
        'django.security.DisallowedHost': {'handlers': [], 'propagate': False},
        'radyo': {'handlers': ['dosya', 'konsol'], 'level': 'INFO', 'propagate': False},
    },
}
