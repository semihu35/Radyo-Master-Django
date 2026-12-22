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
DEPO="semihu35/Radyo-Master-Django"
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
ADIM_SAYISI=10

BETIK_YOLU="$(readlink -f "${BASH_SOURCE[0]}")"
BETIK_KLASORU="$(dirname "$BETIK_YOLU")"
GECICI=""

temizle() {
    [ -n "$GECICI" ] && rm -rf "$GECICI"
    return 0
}
trap temizle EXIT

hata_yakala() {
    local satir=$1
    printf '\nHATA: Kurulum yarıda kaldı (betiğin %s. satırı).\n' "$satir" >&2
    printf 'Ayrıntılar şu dosyada: %s\n' "$KAYIT" >&2
    printf 'Sorunu giderdikten sonra aynı komutu yeniden çalıştırabilirsin. Yapılmış adımlar bozulmaz, yarım kalan adım baştan yapılır.\n' >&2
    printf 'Kurulum betiği silinmedi, yerinde duruyor.\n' >&2
    exit 1
}
trap 'hata_yakala $LINENO' ERR

adim_bas() {
    printf '\nAdım %s / %s: %s\n' "$1" "$ADIM_SAYISI" "$2"
}

calistir() {
    # Komutun çıktısı ekrana değil kayıt dosyasına gider; hata olursa son satırlar gösterilir.
    if ! "$@" >>"$KAYIT" 2>&1; then
        printf 'HATA: Şu komut başarısız oldu: %s\n' "$*" >&2
        tail -n 20 "$KAYIT" >&2 || true
        return 1
    fi
}

rastgele() {
    tr -dc 'A-Za-z0-9' </dev/urandom 2>/dev/null | head -c "${1:-40}" || true
}

# ---------------------------------------------------------------- ön denetim
if [ "$(id -u)" -ne 0 ]; then
    echo "HATA: Bu betik root olarak çalıştırılmalı. Önce sudo -i yazıp root ol, sonra komutu yeniden çalıştır." >&2
    exit 1
fi

: >"$KAYIT"
chmod 600 "$KAYIT"

echo "Radyo Master Django kurulumu"
echo
echo "Önce sunucuyu denetliyorum, sonra birkaç soru soracağım. Sorular bitince kurulum kendi kendine ilerler."
echo "Evet ya da hayır sorularında büyük harfle yazılan seçenek varsayılandır, sadece Enter'a basman yeterli."

if [ ! -r /etc/os-release ]; then
    echo "HATA: İşletim sistemi anlaşılamadı. Bu betik Ubuntu 22.04 ve 24.04 içindir." >&2
    exit 1
fi
. /etc/os-release
SISTEM_UYGUN=1
if [ "${ID:-}" != "ubuntu" ] || { [ "${VERSION_ID:-}" != "22.04" ] && [ "${VERSION_ID:-}" != "24.04" ]; }; then
    SISTEM_UYGUN=0
fi

# Denetim için gereken küçük araçlar çoğu sunucuda zaten vardır, yoksa kurulur.
EKSIK=()
command -v curl >/dev/null 2>&1 || EKSIK+=(curl ca-certificates)
command -v tar >/dev/null 2>&1 || EKSIK+=(tar)
command -v ss >/dev/null 2>&1 || EKSIK+=(iproute2)
if [ "${#EKSIK[@]}" -gt 0 ]; then
    echo "Gerekli araçlar kuruluyor: ${EKSIK[*]}"
    calistir apt-get update
    calistir env DEBIAN_FRONTEND=noninteractive apt-get install -y "${EKSIK[@]}"
fi

# Dosyaları bul ya da indir. Soruların yardımcıları da bu dosyaların içinde.
KAYNAK=""
if [ -f "$BETIK_KLASORU/../manage.py" ] && [ -d "$BETIK_KLASORU/../cekirdek" ]; then
    KAYNAK="$(readlink -f "$BETIK_KLASORU/..")"
else
    GECICI="$(mktemp -d)"
    if ! curl -fsSL "https://codeload.github.com/$DEPO/tar.gz/refs/heads/$DAL" -o "$GECICI/kaynak.tar.gz" 2>>"$KAYIT"; then
        echo "HATA: Dosyalar GitHub'dan indirilemedi. Sunucunun internet bağlantısını denetle." >&2
        echo "Zip dosyasıyla da kurabilirsin: zipi sunucuya yükle, açılan klasördeki kurulum/kur.sh betiğini çalıştır." >&2
        exit 1
    fi
    calistir tar -xzf "$GECICI/kaynak.tar.gz" -C "$GECICI"
    KAYNAK="$(dirname "$(find "$GECICI" -maxdepth 3 -name manage.py -type f | head -n 1)")"
fi
if [ ! -f "$KAYNAK/kurulum/ortak.sh" ]; then
    echo "HATA: Kurulum dosyaları eksik. Zipi ya da depoyu yeniden indir." >&2
    exit 1
fi
# shellcheck source=ortak.sh
. "$KAYNAK/kurulum/ortak.sh"
KAYIT="/var/log/radyo-master-kurulum.log"

adim "Sunucu denetimi"
if [ "$SISTEM_UYGUN" = 1 ]; then
    bilgi "İşletim sistemi: ${PRETTY_NAME:-Ubuntu}."
else
    uyari "Bu sunucuda ${PRETTY_NAME:-bilinmeyen bir sistem} var. Betik yalnızca Ubuntu 22.04 ve 24.04 üzerinde denendi."
    if ! evet_mi "Yine de devam edilsin mi?" H; then
        bilgi "Kurulum durdu, sunucuda hiçbir değişiklik yapılmadı."
        exit 0
    fi
fi
RAM_MB="$(awk '/^MemTotal:/ {print int($2 / 1024)}' /proc/meminfo)"
BOS_MB="$(df -Pm / | awk 'NR==2 {print $4}')"
bilgi "Bellek: $RAM_MB MB. Boş disk: $((BOS_MB / 1024)) GB."
if [ "$BOS_MB" -lt 2048 ]; then
    hata "Diskte en az 2 GB boş yer gerekiyor, şu an $BOS_MB MB var. Yer açıp komutu yeniden çalıştır."
    exit 1
fi
if [ "$RAM_MB" -lt 1900 ]; then
    bilgi "Bellek 2 GB'tan az. Takas alanı yoksa kurulum sırasında kendiliğinden açılacak."
fi

# Daha önce kurulmuş mu?
YENIDEN=0
if [ -f "$ORTAM" ] && [ -d "$KOD" ]; then
    YENIDEN=1
    bilgi "Bu sunucuda Radyo Master Django zaten kurulu."
    bilgi "Bir sorun varsa radyo-master onar, yeni sürüm için radyo-master guncelle komutu daha uygundur."
    if ! evet_mi "Kurulum yine de yeniden çalıştırılsın mı? Site ayarları, hesaplar ve veriler korunur." H; then
        bilgi "Kurulum durdu, sunucuda hiçbir değişiklik yapılmadı."
        exit 0
    fi
fi

# 80 ve 443 portlarını başka bir web sunucusu tutuyor mu?
KALDIRILACAK=()
while read -r program <&3; do
    [ -z "$program" ] && continue
    if kaldirilabilir_mi "$program"; then
        ad="$(web_sunucusu_adi "$program")"
        if ss -Hltnp 2>/dev/null | awk '$4 ~ /:(80|443)$/' | grep -q "\"$program\""; then
            bilgi "$ad kurulu ve web portunu kullanıyor. Radyo Master'ın çalışması için bu portun boş olması gerekiyor."
        else
            bilgi "$ad kurulu. Şu an çalışmıyor ama sunucu yeniden başlayınca web portunu kapabilir."
        fi
        if evet_mi "$ad kaldırılsın mı?" E; then
            KALDIRILACAK+=("$program")
        else
            bilgi "Kurulum durdu, sunucuda hiçbir değişiklik yapılmadı. $ad yerinde dururken Radyo Master web portunu kullanamaz."
            exit 0
        fi
    else
        hata "80 ya da 443 portunu $program programı kullanıyor. Bu betik boş bir sunucu için yapıldı ve bu programı tanımıyor. Programı kapatıp komutu yeniden çalıştır."
        exit 1
    fi
done 3< <(web_portu_tutanlar)

# ---------------------------------------------------------------- sorular
ALAN="$(ortam_oku RM_ALAN_ADLARI | cut -d, -f1)"
WWW_VARSAYILAN=E
if [ "$YENIDEN" = 1 ] && ! ortam_oku RM_ALAN_ADLARI | grep -q ',www\.'; then
    WWW_VARSAYILAN=H
fi
EPOSTA="$(ortam_oku RM_SSL_EPOSTA)"
SITE_ADI=""
YONETICI_AD=""
YONETICI_KADI=""
YONETICI_SIFRE=""

soru_sor() {
    # soru_sor "Soru" degisken  (değişkenin şimdiki değeri varsayılan olur)
    local soru=$1 degisken=$2 varsayilan cevap
    varsayilan="${!degisken}"
    while true; do
        if [ -n "$varsayilan" ]; then
            read -r -p "$soru [$varsayilan]: " cevap || cevap=""
            cevap="${cevap:-$varsayilan}"
        elif ! read -r -p "$soru: " cevap; then
            [ -n "$cevap" ] || { hata "Cevap okunamadı, kurulum durdu. Sunucuda hiçbir değişiklik yapılmadı."; exit 1; }
        fi
        cevap="$(printf '%s' "$cevap" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        if [ -n "$cevap" ]; then
            printf -v "$degisken" '%s' "$cevap"
            return
        fi
        bilgi "Bu soru boş geçilemez."
    done
}

sorulari_sor() {
    adim "Alan adı"
    bilgi "Radyonun açılacağı alan adını yaz. Örnek: radyom.com"
    while true; do
        soru_sor "Alan adı" ALAN
        ALAN="${ALAN,,}"
        ALAN="${ALAN#http://}"; ALAN="${ALAN#https://}"; ALAN="${ALAN%%/*}"; ALAN="${ALAN%%:*}"; ALAN="${ALAN#www.}"
        if [[ "$ALAN" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$ ]]; then
            break
        fi
        bilgi "Bu bir alan adına benzemiyor. Başına http ya da www yazman gerekmez. Örnek: radyom.com"
        ALAN=""
    done
    dns_durumu_yaz "$ALAN" || true

    WWW=0
    if evet_mi "www.$ALAN adresi de çalışsın mı?" "$WWW_VARSAYILAN"; then
        WWW=1
        WWW_VARSAYILAN=E
        dns_durumu_yaz "www.$ALAN" || true
    else
        WWW_VARSAYILAN=H
    fi

    adim "E-posta"
    bilgi "Sertifika uyarıları bu adrese gelir. Yönetici hesabının e-postası da bu olur, sonradan panelden değiştirebilirsin."
    while true; do
        soru_sor "E-posta adresin" EPOSTA
        if [[ "$EPOSTA" =~ ^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$ ]]; then
            break
        fi
        bilgi "Bu bir e-posta adresine benzemiyor. İçinde @ ve nokta olmalı. Örnek: ad@ornek.com"
        EPOSTA=""
    done

    if [ "$YENIDEN" = 1 ]; then
        bilgi "Radyo adı ve yönetici hesabı zaten var, onlar sorulmadan korunacak. Şifreni unuttuysan: radyo-master sifre kullanici_adin"
        return
    fi

    adim "Radyo"
    bilgi "Sitede, sekme adında ve bildirimlerde görünen ad. Sonradan panelden değiştirebilirsin."
    soru_sor "Radyonun adı" SITE_ADI
    SITE_ADI="${SITE_ADI:0:80}"

    adim "Yönetici hesabı"
    bilgi "Panele bu bilgilerle gireceksin."
    soru_sor "Adın ve soyadın" YONETICI_AD
    while true; do
        soru_sor "Kullanıcı adın" YONETICI_KADI
        if [[ "$YONETICI_KADI" =~ [[:space:]] ]]; then
            bilgi "Kullanıcı adında boşluk olamaz."
        elif [[ ! "$YONETICI_KADI" =~ ^[A-Za-z0-9._-]+$ ]]; then
            bilgi "Kullanıcı adında Türkçe karakter (ç, ğ, ı, ö, ş, ü) ya da özel işaret olamaz. Harf, rakam, nokta, tire ve alt çizgi kullanabilirsin."
        elif [ "${#YONETICI_KADI}" -lt 3 ] || [ "${#YONETICI_KADI}" -gt 40 ]; then
            bilgi "Kullanıcı adı 3 ile 40 karakter arasında olmalı."
        else
            break
        fi
        YONETICI_KADI=""
    done
    local sifre tekrar
    while true; do
        if [ -n "$YONETICI_SIFRE" ]; then
            read -r -s -p "Şifren (yazarken görünmez, öncekini korumak için sadece Enter'a bas): " sifre || sifre=""
            echo
            if [ -z "$sifre" ]; then
                break
            fi
        else
            if ! read -r -s -p "Şifren (en az 8 karakter, yazarken görünmez): " sifre && [ -z "$sifre" ]; then
                echo
                hata "Cevap okunamadı, kurulum durdu. Sunucuda hiçbir değişiklik yapılmadı."
                exit 1
            fi
            echo
        fi
        if [ "${#sifre}" -lt 8 ]; then
            bilgi "Şifre en az 8 karakter olmalı."
            continue
        fi
        read -r -s -p "Şifreni bir kez daha yaz: " tekrar || tekrar=""
        echo
        if [ "$sifre" != "$tekrar" ]; then
            bilgi "İki şifre aynı değil, yeniden yaz."
            continue
        fi
        YONETICI_SIFRE="$sifre"
        break
    done
}

while true; do
    sorulari_sor
    adim "Özet"
    if [ "$WWW" = 1 ]; then bilgi "Alan adı: $ALAN ve www.$ALAN"; else bilgi "Alan adı: $ALAN"; fi
    bilgi "E-posta: $EPOSTA"
    if [ "$YENIDEN" = 0 ]; then
        bilgi "Radyonun adı: $SITE_ADI"
        bilgi "Yönetici: $YONETICI_AD, kullanıcı adı $YONETICI_KADI"
        bilgi "Şifre: yazdığın şifre (gösterilmez)"
    fi
    for program in "${KALDIRILACAK[@]}"; do
        bilgi "Kaldırılacak: $(web_sunucusu_adi "$program")"
    done
    if evet_mi "Bilgiler doğru mu? Doğruysa kurulum başlar." E; then
        break
    fi
    bilgi "Sorular yeniden geliyor. Önceki cevapların köşeli parantez içinde duruyor, değiştirmeyeceklerinde sadece Enter'a bas."
done

ALAN_LISTESI="$ALAN"
[ "$WWW" = 1 ] && ALAN_LISTESI="$ALAN,www.$ALAN"

echo
bilgi "Kurulum başladı. Bundan sonra hiçbir şey sorulmayacak, sunucunun hızına göre 5 ile 15 dakika sürer."

# ---------------------------------------------------------------- 1: bellek
adim_bas 1 "Bellek denetleniyor"
if takas_alani_ayarla; then
    tamam "Bellek yeterli."
fi

# ---------------------------------------------------------------- 2: web portu
adim_bas 2 "Web portu hazırlanıyor"
if [ "${#KALDIRILACAK[@]}" -eq 0 ]; then
    tamam "80 ve 443 portları boş."
else
    for program in "${KALDIRILACAK[@]}"; do
        if web_sunucusu_kaldir "$program"; then
            tamam "$(web_sunucusu_adi "$program") durduruldu ve kaldırıldı."
        else
            hata "$(web_sunucusu_adi "$program") kaldırılamadı."
            exit 1
        fi
    done
fi

# ---------------------------------------------------------------- 3: paketler
adim_bas 3 "Sistem paketleri kuruluyor"
export DEBIAN_FRONTEND=noninteractive
calistir apt-get update
calistir apt-get install -y python3 python3-venv python3-dev build-essential postgresql redis-server nginx \
    certbot python3-certbot-nginx curl ca-certificates tar unzip openssl iproute2
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    hata "Python $(python3 -V 2>&1) bulundu, en az 3.10 gerekiyor."
    exit 1
fi
tamam "Paketler kuruldu."

# ---------------------------------------------------------------- 4: dosyalar
adim_bas 4 "Dosyalar yerleştiriliyor"
if ! id "$KULLANICI" >/dev/null 2>&1; then
    calistir useradd --system --home-dir "$VERI" --shell /usr/sbin/nologin --user-group "$KULLANICI"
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
izinleri_duzelt
tamam "Dosyalar $KOD klasörüne yerleştirildi."

# ---------------------------------------------------------------- 5: Python
adim_bas 5 "Python ortamı kuruluyor"
if [ ! -x "$SANAL/bin/python" ]; then
    calistir python3 -m venv "$SANAL"
fi
calistir "$SANAL/bin/pip" install --upgrade pip wheel
calistir "$SANAL/bin/pip" install -r "$KOD/requirements.txt"
tamam "Python paketleri kuruldu."

# ---------------------------------------------------------------- 6: veritabanı
adim_bas 6 "Veritabanı hazırlanıyor"
calistir systemctl enable --now postgresql
calistir systemctl enable --now redis-server

DB_SIFRE="$(ortam_oku RM_DB_SIFRE)"
[ -z "$DB_SIFRE" ] && DB_SIFRE="$(rastgele 32)"
if su - postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='radyo'\"" | grep -q 1; then
    calistir su - postgres -c "psql -c \"ALTER ROLE radyo WITH LOGIN PASSWORD '$DB_SIFRE';\""
else
    calistir su - postgres -c "psql -c \"CREATE ROLE radyo WITH LOGIN PASSWORD '$DB_SIFRE';\""
fi
if ! su - postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname='radyo'\"" | grep -q 1; then
    calistir su - postgres -c "createdb -O radyo -E UTF8 -T template0 radyo"
fi
tamam "PostgreSQL ve Redis çalışıyor."

# ---------------------------------------------------------------- 7: ayar dosyası
adim_bas 7 "Ayar dosyası yazılıyor"
GIZLI="$(ortam_oku RM_SECRET_KEY)"; [ -z "$GIZLI" ] && GIZLI="$(rastgele 64)"
VAPID_OZEL="$(ortam_oku RM_VAPID_OZEL)"
VAPID_ACIK="$(ortam_oku RM_VAPID_ACIK)"
SIFRELEME="$(ortam_oku RM_SIFRELEME_ANAHTARI)"
HTTPS_DURUMU="$(ortam_oku RM_HTTPS)"; [ -z "$HTTPS_DURUMU" ] && HTTPS_DURUMU=0

ortam_yaz() {
    mkdir -p "$AYAR_KLASORU"
    umask 027
    cat >"$ORTAM.yeni" <<ORTAMSONU
# Radyo Master Django ayarları. Bu dosyayı kimseyle paylaşma.
RM_SECRET_KEY=$GIZLI
RM_DEBUG=0
RM_ALAN_ADLARI=$ALAN_LISTESI
RM_HTTPS=$HTTPS_DURUMU
RM_SSL_EPOSTA=$EPOSTA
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
tamam "Ayar dosyası yazıldı, bildirim anahtarları üretildi."

# ---------------------------------------------------------------- 8: tasarım ve tablolar
adim_bas 8 "Tasarım derleniyor ve tablolar kuruluyor"
if tasarimi_derle; then
    bilgi "Tasarım derlendi."
else
    uyari "Tailwind indirilemedi. Paketle gelen hazır stil dosyası kullanılacak, görünüş aynıdır."
fi
calistir django migrate --noinput
calistir django collectstatic --noinput --clear
if [ "$YENIDEN" = 0 ]; then
    RM_KUR_SITE_ADI="$SITE_ADI" RM_KUR_AD="$YONETICI_AD" RM_KUR_KULLANICI="$YONETICI_KADI" \
        RM_KUR_SIFRE="$YONETICI_SIFRE" RM_KUR_EPOSTA="$EPOSTA" \
        bash -c "cd '$KOD' && runuser -u '$KULLANICI' --preserve-environment -- '$SANAL/bin/python' manage.py ilk_kurulum" >>"$KAYIT" 2>&1
fi
YONETICI_SIFRE=""
tamam "Tablolar ve yönetici hesabı hazır."

# ---------------------------------------------------------------- 9: servisler ve Nginx
adim_bas 9 "Servisler ve web sunucusu ayarlanıyor"
servis_dosyalarini_yaz
calistir systemctl enable --now radyo-master-web.service radyo-master-isci.service radyo-master-zamanlayici.timer
calistir systemctl restart radyo-master-web.service radyo-master-isci.service
nginx_ayarini_yaz
if ! nginx -t >>"$KAYIT" 2>&1; then
    hata "Nginx ayarı denetimden geçmedi."
    tail -n 10 "$KAYIT" >&2
    exit 1
fi
calistir systemctl enable nginx
calistir systemctl reload-or-restart nginx
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
    calistir ufw allow 'Nginx Full'
fi
tamam "Site, panel ve Nginx çalışıyor."

# ---------------------------------------------------------------- 10: SSL
adim_bas 10 "SSL sertifikası alınıyor"
bilgi "Let's Encrypt'in kullanım koşulları senin adına kabul ediliyor."
SSL_SONUC=1
for deneme in 1 2 3; do
    SSL_SONUC=0
    ssl_al || SSL_SONUC=$?
    if [ "$SSL_SONUC" -ne 2 ] || [ "$deneme" -eq 3 ]; then
        break
    fi
    bilgi "Alan adı henüz bu sunucuya ulaşmıyor. 2 dakika sonra yeniden denenecek (deneme $deneme / 3)."
    sleep 120
done
ADRES="http://$ALAN"
if [ "$SSL_SONUC" -eq 0 ]; then
    ADRES="https://$ALAN"
    ssl_zamanlayici kapat
    tamam "SSL sertifikası alındı, site https ile açılıyor."
else
    ssl_zamanlayici ac
    [ "$(ortam_oku RM_HTTPS)" = "1" ] && ADRES="https://$ALAN"
    uyari "Sertifika şimdilik tamamlanamadı, site http ile açık. Sunucu her saat kendisi yeniden deneyecek, alınca https kendiliğinden açılır. Senin bir şey yapman gerekmiyor."
    if [ "$SSL_SONUC" -eq 2 ]; then
        bilgi "Alan adının A kaydının bu sunucunun IP adresini gösterdiğinden emin ol."
    fi
fi

# ---------------------------------------------------------------- bitti
adim "Kurulum tamamlandı"
bilgi "Site: $ADRES"
bilgi "Panel: $ADRES/dj"
if [ "$YENIDEN" = 0 ]; then
    bilgi "Kullanıcı adın: $YONETICI_KADI"
fi
bilgi "Yayın adresini, iletişim bilgilerini ve diğer ayarları panelde Site ayarları bölümünden gir."
bilgi "Bir şey ters giderse: radyo-master onar"
bilgi "Bütün sunucu komutları: radyo-master yardim"
bilgi "Kurulum kaydı: $KAYIT"

# Kurulum betiği işini bitirince kendini siler; kurulu kopya $KOD/kurulum içinde durur.
if [ "$BETIK_YOLU" != "$KOD/kurulum/kur.sh" ]; then
    rm -f "$BETIK_YOLU"
fi
