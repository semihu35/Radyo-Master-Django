#!/usr/bin/env bash
# Radyo Master Django kurulum betiği
# Tasarım ve kodlama: Semih Uzunoğlu
#
# Ubuntu 22.04 ya da 24.04 yüklü, boş bir sunucuda root olarak çalıştırılır:
#   bash kur.sh
# Zip dosyasından açılan klasörün içinden çalıştırılırsa o klasördeki dosyalar kurulur.
# Tek başına çalıştırılırsa dosyalar aşağıdaki GitHub deposundan indirilir.

set -Eeuo pipefail

# ---------------------------------------------------------------- değiştirilebilir ayarlar
DEPO="semihu35/radyo-master-django"
DAL="main"
TAILWIND_SURUMU="v4.3.5"

KOK="/opt/radyo-master"
KOD="$KOK/kod"
SANAL="$KOK/venv"
VERI="/var/lib/radyo-master"
AYAR_KLASORU="/etc/radyo-master"
ORTAM="$AYAR_KLASORU/ortam"
KULLANICI="radyo"
SOKET="/run/radyo-master/web.sock"
KAYIT="/var/log/radyo-master-kurulum.log"

BETIK_YOLU="$(readlink -f "${BASH_SOURCE[0]}")"
BETIK_KLASORU="$(dirname "$BETIK_YOLU")"

# ---------------------------------------------------------------- yardımcılar
mavi() { printf '\n\033[1;34m%s\033[0m\n' "$*"; }
yesil() { printf '\033[1;32m%s\033[0m\n' "$*"; }
sari() { printf '\033[1;33m%s\033[0m\n' "$*"; }
kirmizi() { printf '\033[1;31m%s\033[0m\n' "$*" >&2; }

hata_yakala() {
    local satir=$1
    kirmizi "Kurulum $satir. satırda durdu."
    kirmizi "Ayrıntılar şu dosyada: $KAYIT"
    kirmizi "Sorunu giderdikten sonra betiği yeniden çalıştırabilirsin, yarım kalan adımlar baştan yapılır."
    exit 1
}
trap 'hata_yakala $LINENO' ERR

calistir() {
    # Komutun çıktısı ekrana değil kayıt dosyasına gider; hata olursa son satırlar gösterilir.
    if ! "$@" >>"$KAYIT" 2>&1; then
        kirmizi "Şu komut başarısız oldu: $*"
        tail -n 20 "$KAYIT" >&2 || true
        return 1
    fi
}

sor() {
    # sor "Soru" degisken [varsayılan]
    local soru=$1 degisken=$2 varsayilan=${3:-} cevap
    while true; do
        if [ -n "$varsayilan" ]; then
            read -r -p "$soru [$varsayilan]: " cevap || true
            cevap=${cevap:-$varsayilan}
        else
            read -r -p "$soru: " cevap || true
        fi
        cevap="$(printf '%s' "$cevap" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        if [ -n "$cevap" ]; then
            printf -v "$degisken" '%s' "$cevap"
            return
        fi
        sari "Bu alan boş bırakılamaz."
    done
}

evet_mi() {
    local cevap
    while true; do
        read -r -p "$1 (e/h): " cevap || true
        case "${cevap,,}" in
            e|evet) return 0 ;;
            h|hayir|hayır) return 1 ;;
        esac
        sari "Lütfen e ya da h yaz."
    done
}

rastgele() {
    tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-40}" || true
}

# ---------------------------------------------------------------- ön denetimler
if [ "$(id -u)" -ne 0 ]; then
    kirmizi "Bu betik root olarak çalıştırılmalı. Başına sudo ekleyip tekrar dene: sudo bash kur.sh"
    exit 1
fi

: >"$KAYIT"
chmod 600 "$KAYIT"

if [ ! -r /etc/os-release ]; then
    kirmizi "İşletim sistemi anlaşılamadı. Bu betik yalnızca Ubuntu 22.04 ve 24.04 içindir."
    exit 1
fi
. /etc/os-release
if [ "${ID:-}" != "ubuntu" ] || { [ "${VERSION_ID:-}" != "22.04" ] && [ "${VERSION_ID:-}" != "24.04" ]; }; then
    kirmizi "Bu sunucuda ${PRETTY_NAME:-bilinmeyen bir sistem} var. Betik yalnızca Ubuntu 22.04 ve 24.04 üzerinde denendi."
    if ! evet_mi "Yine de devam etmek istiyor musun?"; then
        exit 1
    fi
fi

if [ -f "$ORTAM" ] && [ -d "$KOD" ]; then
    sari "Bu sunucuda Radyo Master Django zaten kurulu görünüyor."
    sari "Güncellemek için şu komutu kullan: radyo-master guncelle"
    if ! evet_mi "Yine de kurulumu baştan çalıştırmak istiyor musun? Mevcut veriler silinmez, ayar dosyası korunur."; then
        exit 0
    fi
fi

clear 2>/dev/null || true
cat <<'YAZI'
Radyo Master Django kurulumu

Birkaç soru soracağım, sonra her şeyi kendim kuracağım.
Kurulum sunucunun hızına göre 5 ile 15 dakika sürer.
Cevapları yazıp Enter tuşuna bas.
YAZI

# ---------------------------------------------------------------- sorular
mavi "Alan adı"
echo "Sitenin açılacağı alan adını yaz. Başına http ya da www koyma. Örnek: radyom.com"
while true; do
    sor "Alan adı" ALAN
    ALAN="${ALAN,,}"
    ALAN="${ALAN#http://}"; ALAN="${ALAN#https://}"; ALAN="${ALAN%%/*}"; ALAN="${ALAN#www.}"
    if [[ "$ALAN" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$ ]]; then
        break
    fi
    sari "Bu bir alan adına benzemiyor. Örnek: radyom.com"
done

WWW=0
if evet_mi "www.$ALAN adresi de çalışsın mı? İkisinin de sunucuyu gösterdiğinden eminsen e yaz"; then
    WWW=1
fi

mavi "SSL sertifikası"
echo "Ücretsiz Let's Encrypt sertifikası alınacak. Sertifikanın süresi yaklaşınca uyarı bu adrese gelir."
while true; do
    sor "E-posta adresi" EPOSTA
    if [[ "$EPOSTA" =~ ^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$ ]]; then
        break
    fi
    sari "Bu bir e-posta adresine benzemiyor."
done
echo "Sertifika için Let's Encrypt'in kullanım koşullarını kabul etmen gerekiyor."
echo "Koşulları şu adreste okuyabilirsin: https://letsencrypt.org/repository/"
SSL_KABUL=0
if evet_mi "Let's Encrypt kullanım koşullarını kabul ediyor musun? Hayır dersen site şimdilik https olmadan kurulur"; then
    SSL_KABUL=1
fi

mavi "Radyo"
sor "Radyonun adı" SITE_ADI
SITE_ADI="${SITE_ADI:0:80}"

mavi "Yönetici hesabı"
echo "Panele bu bilgilerle gireceksin. Panel adresi: https://$ALAN/dj"
sor "Adın ve soyadın" YONETICI_AD
while true; do
    sor "Kullanıcı adı" YONETICI_KADI
    if [[ "$YONETICI_KADI" =~ ^[A-Za-z0-9._-]{3,40}$ ]]; then
        break
    fi
    sari "Kullanıcı adı 3 ile 40 karakter olmalı; harf, rakam, nokta, tire ve alt çizgi kullanılabilir."
done
while true; do
    read -r -s -p "Şifre (en az 8 karakter, yazarken görünmez): " YONETICI_SIFRE || true
    echo
    if [ "${#YONETICI_SIFRE}" -lt 8 ]; then
        sari "Şifre en az 8 karakter olmalı."
        continue
    fi
    read -r -s -p "Şifreyi tekrar yaz: " SIFRE_TEKRAR || true
    echo
    if [ "$YONETICI_SIFRE" != "$SIFRE_TEKRAR" ]; then
        sari "İki şifre aynı değil, tekrar dene."
        continue
    fi
    break
done
unset SIFRE_TEKRAR

ALANLAR="$ALAN"
[ "$WWW" = 1 ] && ALANLAR="$ALAN www.$ALAN"

mavi "Özet"
echo "Alan adı: $ALANLAR"
echo "SSL e-postası: $EPOSTA"
echo "Radyo adı: $SITE_ADI"
echo "Yönetici: $YONETICI_AD ($YONETICI_KADI)"
if ! evet_mi "Bu bilgilerle kurulum başlasın mı?"; then
    echo "Kurulum iptal edildi, sunucuda hiçbir şey değişmedi."
    exit 0
fi

# ---------------------------------------------------------------- paketler
mavi "1/9 Sistem paketleri kuruluyor"
export DEBIAN_FRONTEND=noninteractive
calistir apt-get update
calistir apt-get install -y python3 python3-venv python3-dev build-essential postgresql redis-server nginx \
    certbot python3-certbot-nginx curl ca-certificates tar unzip
yesil "Paketler kuruldu."

PY_SURUM="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    kirmizi "Python $PY_SURUM bulundu, en az 3.10 gerekiyor."
    exit 1
fi

# ---------------------------------------------------------------- dosyalar
mavi "2/9 Dosyalar hazırlanıyor"
if ! id "$KULLANICI" >/dev/null 2>&1; then
    calistir useradd --system --home-dir "$VERI" --shell /usr/sbin/nologin --user-group "$KULLANICI"
fi
# Nginx yükleme klasörünü ve uygulama soketini okuyabilsin.
calistir usermod -a -G "$KULLANICI" www-data

KAYNAK=""
if [ -f "$BETIK_KLASORU/../manage.py" ] && [ -d "$BETIK_KLASORU/../cekirdek" ]; then
    KAYNAK="$(readlink -f "$BETIK_KLASORU/..")"
    echo "Dosyalar betiğin bulunduğu klasörden kurulacak: $KAYNAK"
else
    echo "Dosyalar GitHub'dan indiriliyor: $DEPO"
    GECICI="$(mktemp -d)"
    if ! curl -fsSL "https://codeload.github.com/$DEPO/tar.gz/refs/heads/$DAL" -o "$GECICI/kaynak.tar.gz" 2>>"$KAYIT"; then
        kirmizi "Dosyalar GitHub'dan indirilemedi. Sunucunun internet bağlantısını kontrol et."
        kirmizi "İstersen zip dosyasını sunucuya yükleyip içindeki kurulum/kur.sh betiğini çalıştırabilirsin."
        exit 1
    fi
    calistir tar -xzf "$GECICI/kaynak.tar.gz" -C "$GECICI"
    KAYNAK="$(find "$GECICI" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
fi

mkdir -p "$KOK"
if [ "$KAYNAK" != "$KOD" ]; then
    rm -rf "$KOD.yeni"
    mkdir -p "$KOD.yeni"
    calistir cp -a "$KAYNAK/." "$KOD.yeni/"
    rm -rf "$KOD.yeni/.git" "$KOD.yeni/veri"
    if [ -d "$KOD" ]; then
        rm -rf "$KOD.eski"
        mv "$KOD" "$KOD.eski"
    fi
    mv "$KOD.yeni" "$KOD"
    rm -rf "$KOD.eski"
fi
chown -R root:root "$KOD"
chmod -R go-w "$KOD"
find "$KOD" -type d -exec chmod 755 {} +
find "$KOD" -type f -exec chmod 644 {} +
chmod 755 "$KOD/manage.py" "$KOD"/kurulum/*.sh

mkdir -p "$VERI"/{statik,yukleme,yedekler,kayitlar} "$AYAR_KLASORU"
chown -R "$KULLANICI:$KULLANICI" "$VERI"
chmod 750 "$VERI" "$VERI/yedekler" "$VERI/kayitlar"
chmod 755 "$VERI/statik" "$VERI/yukleme"
yesil "Dosyalar yerleştirildi."

# ---------------------------------------------------------------- Python ortamı
mavi "3/9 Python ortamı kuruluyor"
if [ ! -x "$SANAL/bin/python" ]; then
    calistir python3 -m venv "$SANAL"
fi
calistir "$SANAL/bin/pip" install --upgrade pip wheel
calistir "$SANAL/bin/pip" install -r "$KOD/requirements.txt"
yesil "Python paketleri kuruldu."

# ---------------------------------------------------------------- veritabanı
mavi "4/9 Veritabanı hazırlanıyor"
calistir systemctl enable --now postgresql
calistir systemctl enable --now redis-server

DB_SIFRE=""
if [ -f "$ORTAM" ]; then
    DB_SIFRE="$(grep -E '^RM_DB_SIFRE=' "$ORTAM" | head -n 1 | cut -d= -f2- || true)"
fi
[ -z "$DB_SIFRE" ] && DB_SIFRE="$(rastgele 32)"

if su - postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='radyo'\"" | grep -q 1; then
    calistir su - postgres -c "psql -c \"ALTER ROLE radyo WITH LOGIN PASSWORD '$DB_SIFRE';\""
else
    calistir su - postgres -c "psql -c \"CREATE ROLE radyo WITH LOGIN PASSWORD '$DB_SIFRE';\""
fi
if ! su - postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='radyo'\"" | grep -q 1; then
    calistir su - postgres -c "createdb -O radyo -E UTF8 -T template0 radyo"
fi
yesil "PostgreSQL hazır."

# ---------------------------------------------------------------- ayar dosyası
mavi "5/9 Ayar dosyası yazılıyor"
ESKI_ORTAM=""
[ -f "$ORTAM" ] && ESKI_ORTAM="$(cat "$ORTAM")"
eski_deger() { printf '%s\n' "$ESKI_ORTAM" | grep -E "^$1=" | head -n 1 | cut -d= -f2- || true; }

GIZLI="$(eski_deger RM_SECRET_KEY)"; [ -z "$GIZLI" ] && GIZLI="$(rastgele 64)"
VAPID_OZEL="$(eski_deger RM_VAPID_OZEL)"
VAPID_ACIK="$(eski_deger RM_VAPID_ACIK)"
SIFRELEME="$(eski_deger RM_SIFRELEME_ANAHTARI)"
HTTPS_DURUMU="$(eski_deger RM_HTTPS)"; [ -z "$HTTPS_DURUMU" ] && HTTPS_DURUMU=0

ALAN_LISTESI="$ALAN"
[ "$WWW" = 1 ] && ALAN_LISTESI="$ALAN,www.$ALAN"

ortam_yaz() {
    umask 027
    cat >"$ORTAM.yeni" <<ORTAMSONU
# Radyo Master Django ayarları. Bu dosyayı kimseyle paylaşma.
RM_SECRET_KEY=$GIZLI
RM_DEBUG=0
RM_ALAN_ADLARI=$ALAN_LISTESI
RM_HTTPS=$HTTPS_DURUMU
RM_VERI_KLASORU=$VERI
RM_DB_AD=radyo
RM_DB_KULLANICI=radyo
RM_DB_SIFRE=$DB_SIFRE
RM_DB_SUNUCU=127.0.0.1
RM_DB_PORT=5432
RM_REDIS=redis://127.0.0.1:6379/3
RM_VAPID_OZEL=$VAPID_OZEL
RM_VAPID_ACIK=$VAPID_ACIK
RM_SIFRELEME_ANAHTARI=$SIFRELEME
RM_DEPO=$DEPO
ORTAMSONU
    chown root:"$KULLANICI" "$ORTAM.yeni"
    chmod 640 "$ORTAM.yeni"
    mv "$ORTAM.yeni" "$ORTAM"
    umask 022
}
ortam_yaz

if [ -z "$VAPID_OZEL" ] || [ -z "$VAPID_ACIK" ] || [ -z "$SIFRELEME" ]; then
    ANAHTARLAR="$(cd "$KOD" && "$SANAL/bin/python" manage.py anahtar_uret)"
    VAPID_OZEL="$(printf '%s\n' "$ANAHTARLAR" | grep '^RM_VAPID_OZEL=' | cut -d= -f2-)"
    VAPID_ACIK="$(printf '%s\n' "$ANAHTARLAR" | grep '^RM_VAPID_ACIK=' | cut -d= -f2-)"
    SIFRELEME="$(printf '%s\n' "$ANAHTARLAR" | grep '^RM_SIFRELEME_ANAHTARI=' | cut -d= -f2-)"
    ortam_yaz
fi
yesil "Ayar dosyası yazıldı: $ORTAM"

django() {
    (cd "$KOD" && runuser -u "$KULLANICI" -- "$SANAL/bin/python" manage.py "$@")
}

# ---------------------------------------------------------------- tasarım ve tablolar
mavi "6/9 Tasarım derleniyor ve tablolar kuruluyor"
TW_MIMARI=""
case "$(uname -m)" in
    x86_64|amd64) TW_MIMARI="x64" ;;
    aarch64|arm64) TW_MIMARI="arm64" ;;
esac
mkdir -p "$KOK/araclar"
if [ -n "$TW_MIMARI" ] && curl -fsSL "https://github.com/tailwindlabs/tailwindcss/releases/download/$TAILWIND_SURUMU/tailwindcss-linux-$TW_MIMARI" \
        -o "$KOK/araclar/tailwindcss.yeni" 2>>"$KAYIT"; then
    mv "$KOK/araclar/tailwindcss.yeni" "$KOK/araclar/tailwindcss"
    chmod 755 "$KOK/araclar/tailwindcss"
fi
if [ -x "$KOK/araclar/tailwindcss" ] && (cd "$KOD" && "$KOK/araclar/tailwindcss" -i tasarim/stil.css -o varliklar/css/stil.css.yeni --minify) >>"$KAYIT" 2>&1; then
    mv "$KOD/varliklar/css/stil.css.yeni" "$KOD/varliklar/css/stil.css"
    chmod 644 "$KOD/varliklar/css/stil.css"
    yesil "Tasarım derlendi."
else
    rm -f "$KOD/varliklar/css/stil.css.yeni"
    sari "Tailwind indirilemedi ya da çalışmadı. Paketle gelen hazır stil dosyası kullanılacak, görünüş aynıdır."
fi

calistir django migrate --noinput
calistir django collectstatic --noinput --clear
RM_KUR_SITE_ADI="$SITE_ADI" RM_KUR_AD="$YONETICI_AD" RM_KUR_KULLANICI="$YONETICI_KADI" \
    RM_KUR_SIFRE="$YONETICI_SIFRE" RM_KUR_EPOSTA="$EPOSTA" \
    bash -c "cd '$KOD' && runuser -u '$KULLANICI' --preserve-environment -- '$SANAL/bin/python' manage.py ilk_kurulum" >>"$KAYIT" 2>&1
unset YONETICI_SIFRE
yesil "Tablolar ve yönetici hesabı hazır."

# ---------------------------------------------------------------- servisler
mavi "7/9 Servisler kuruluyor"
for dosya in "$KOD"/kurulum/systemd/*; do
    ad="$(basename "$dosya")"
    sed -e "s#__KOD__#$KOD#g; s#__SANAL__#$SANAL#g; s#__VERI__#$VERI#g; s#__KULLANICI__#$KULLANICI#g" \
        "$dosya" >"/etc/systemd/system/$ad"
done
calistir systemctl daemon-reload
calistir systemctl enable --now radyo-master-web.service radyo-master-isci.service radyo-master-zamanlayici.timer
calistir systemctl restart radyo-master-web.service radyo-master-isci.service

install -m 755 "$KOD/kurulum/radyo-master" /usr/local/bin/radyo-master
yesil "Servisler çalışıyor."

# ---------------------------------------------------------------- nginx
mavi "8/9 Web sunucusu ayarlanıyor"
NGINX_DOSYA="/etc/nginx/sites-available/radyo-master"
sed -e "s#__ALANLAR__#$ALANLAR#g; s#__VERI__#$VERI#g; s#__SOKET__#unix:$SOKET#g" \
    "$KOD/kurulum/nginx.conf.sablon" >"$NGINX_DOSYA"
if [ ! -f /proc/net/if_inet6 ]; then
    # IPv6 kapalı sunucuda bu satır Nginx'in açılmasını engeller.
    sed -i '/listen \[::\]:80;/d' "$NGINX_DOSYA"
fi
ln -sf "$NGINX_DOSYA" /etc/nginx/sites-enabled/radyo-master
if [ -L /etc/nginx/sites-enabled/default ]; then
    rm -f /etc/nginx/sites-enabled/default
fi
mkdir -p /var/www/html
if ! nginx -t >>"$KAYIT" 2>&1; then
    kirmizi "Nginx ayarı denetimden geçmedi."
    tail -n 10 "$KAYIT" >&2
    exit 1
fi
calistir systemctl enable nginx
calistir systemctl reload-or-restart nginx
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
    calistir ufw allow 'Nginx Full'
fi
yesil "Nginx ayarlandı."

# ---------------------------------------------------------------- SSL
mavi "9/9 SSL sertifikası alınıyor"
SSL_TAMAM=0
if [ "$SSL_KABUL" = 1 ]; then
    CERTBOT_ALANLARI=(-d "$ALAN")
    [ "$WWW" = 1 ] && CERTBOT_ALANLARI+=(-d "www.$ALAN")
    if certbot --nginx "${CERTBOT_ALANLARI[@]}" --non-interactive --agree-tos -m "$EPOSTA" --redirect >>"$KAYIT" 2>&1; then
        SSL_TAMAM=1
        HTTPS_DURUMU=1
        ortam_yaz
        calistir systemctl restart radyo-master-web.service
        yesil "SSL sertifikası alındı, site https ile açılıyor."
    else
        sari "SSL sertifikası alınamadı. Site şimdilik http ile çalışıyor."
        sari "Alan adının bu sunucunun IP adresini gösterdiğinden emin olduktan sonra şu komutla tekrar dene: radyo-master ssl"
    fi
else
    sari "SSL kurulmadı. Daha sonra şu komutla kurabilirsin: radyo-master ssl"
fi

# ---------------------------------------------------------------- bitti
ADRES="http://$ALAN"
[ "$SSL_TAMAM" = 1 ] && ADRES="https://$ALAN"

mavi "Kurulum tamamlandı"
echo "Site: $ADRES"
echo "Panel: $ADRES/dj"
echo "Kullanıcı adın: $YONETICI_KADI"
echo
echo "Yayın adresini, iletişim bilgilerini ve diğer ayarları panelde Site ayarları bölümünden girebilirsin."
echo "Sunucu komutlarını görmek için: radyo-master yardim"
echo "Kurulum kaydı: $KAYIT"

# Kurulum betiği işini bitirince kendini siler; kurulu kopya $KOD/kurulum içinde durur.
if [ "$BETIK_YOLU" != "$KOD/kurulum/kur.sh" ]; then
    rm -f "$BETIK_YOLU"
fi
