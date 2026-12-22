#!/usr/bin/env bash
# Radyo Master Django güncelleme betiği
# Tasarım ve kodlama: Semih Uzunoğlu
#
# Önce yedek alır, sonra yeni sürümü kurar. Bir adım başarısız olursa eski sürüme geri döner.
# Kullanım: radyo-master guncelle            (GitHub'daki en son sürüm)
#           radyo-master guncelle dosya.zip   (elle indirilmiş zip)

set -Eeuo pipefail

KOK="/opt/radyo-master"
KOD="$KOK/kod"
SANAL="$KOK/venv"
ORTAM="/etc/radyo-master/ortam"
KULLANICI="radyo"
KAYIT="/var/log/radyo-master-guncelleme.log"
TAILWIND_SURUMU="v4.3.5"
DAL="main"

if [ "$(id -u)" -ne 0 ]; then
    echo "HATA: Bu komut root olarak çalıştırılmalı. Önce sudo -i yazıp root ol, sonra komutu yeniden çalıştır." >&2
    exit 1
fi
DEPO="$(grep -E '^RM_DEPO=' "$ORTAM" | cut -d= -f2- || true)"
DEPO="${DEPO:-semihu35/Radyo-Master-Django}"

: >"$KAYIT"
chmod 600 "$KAYIT"

django() {
    (cd "$KOD" && runuser -u "$KULLANICI" -- "$SANAL/bin/python" manage.py "$@")
}

geri_al() {
    echo "HATA: Güncelleme yarıda kaldı, eski sürüme dönülüyor." >&2
    if [ -d "$KOD.eski" ]; then
        rm -rf "$KOD"
        mv "$KOD.eski" "$KOD"
        "$SANAL/bin/pip" install -r "$KOD/requirements.txt" >>"$KAYIT" 2>&1 || true
        systemctl restart radyo-master-web.service radyo-master-isci.service || true
    fi
    echo "Eski sürüm çalışıyor. Ayrıntılar: $KAYIT" >&2
    echo "Veritabanı değiştiyse güncellemeden önce alınan yedek panelde Sağlık ve yedek bölümünde duruyor." >&2
    exit 1
}


echo "Adım 1 / 6: Yeni sürüm hazırlanıyor"
GECICI="$(mktemp -d)"
trap 'rm -rf "$GECICI"' EXIT
if [ -n "${1:-}" ]; then
    ZIP="$(readlink -f "$1")"
    if [ ! -f "$ZIP" ]; then
        echo "HATA: Dosya bulunamadı: $1. Sunucuda hiçbir şey değişmedi." >&2
        exit 1
    fi
    if ! unzip -q "$ZIP" -d "$GECICI/acik" >>"$KAYIT" 2>&1; then
        echo "HATA: Zip dosyası açılamadı, dosya bozuk ya da eksik inmiş olabilir. Sunucuda hiçbir şey değişmedi." >&2
        exit 1
    fi
else
    if ! curl -fsSL "https://codeload.github.com/$DEPO/tar.gz/refs/heads/$DAL" -o "$GECICI/kaynak.tar.gz" 2>>"$KAYIT"; then
        echo "HATA: Yeni sürüm GitHub'dan indirilemedi. Sunucunun internet bağlantısını denetle. Sunucuda hiçbir şey değişmedi." >&2
        exit 1
    fi
    mkdir -p "$GECICI/acik"
    tar -xzf "$GECICI/kaynak.tar.gz" -C "$GECICI/acik"
fi
YENI="$(dirname "$(find "$GECICI/acik" -maxdepth 3 -name manage.py -type f | head -n 1)")"
if [ -z "$YENI" ] || [ ! -d "$YENI/cekirdek" ]; then
    echo "HATA: Verilen dosyalarda Radyo Master Django bulunamadı. Sunucuda hiçbir şey değişmedi." >&2
    exit 1
fi
ESKI_SURUM="$(grep -E "^SURUM *=" "$KOD/radyomaster/settings.py" | cut -d"'" -f2 || true)"
YENI_SURUM="$(grep -E "^SURUM *=" "$YENI/radyomaster/settings.py" | cut -d"'" -f2 || true)"
echo "Kurulu sürüm: ${ESKI_SURUM:-bilinmiyor}, yeni sürüm: ${YENI_SURUM:-bilinmiyor}"

echo "Adım 2 / 6: Yedek alınıyor"
if ! django yedek_al --neden guncelleme >>"$KAYIT" 2>&1; then
    echo "HATA: Yedek alınamadı, güncelleme başlamadan durdu. Sunucuda hiçbir şey değişmedi. Ayrıntı: $KAYIT" >&2
    exit 1
fi
echo "Tamam: Yedek alındı."

echo "Adım 3 / 6: Dosyalar değiştiriliyor"
rm -rf "$KOD.eski"
mv "$KOD" "$KOD.eski"
trap 'geri_al' ERR
mkdir -p "$KOD"
cp -a "$YENI/." "$KOD/"
rm -rf "$KOD/.git" "$KOD/veri"
chown -R root:root "$KOD"
find "$KOD" -type d -exec chmod 755 {} +
find "$KOD" -type f -exec chmod 644 {} +
chmod 755 "$KOD/manage.py" "$KOD"/kurulum/*.sh

echo "Adım 4 / 6: Python paketleri güncelleniyor"
"$SANAL/bin/pip" install -r "$KOD/requirements.txt" >>"$KAYIT" 2>&1

echo "Adım 5 / 6: Tablolar ve tasarım güncelleniyor"
django migrate --noinput >>"$KAYIT" 2>&1
TW="$KOK/araclar/tailwindcss"
case "$(uname -m)" in x86_64|amd64) M=x64 ;; aarch64|arm64) M=arm64 ;; *) M="" ;; esac
if [ -n "$M" ]; then
    curl -fsSL "https://github.com/tailwindlabs/tailwindcss/releases/download/$TAILWIND_SURUMU/tailwindcss-linux-$M" -o "$TW.yeni" 2>>"$KAYIT" \
        && mv "$TW.yeni" "$TW" && chmod 755 "$TW" || rm -f "$TW.yeni"
fi
if [ -x "$TW" ] && (cd "$KOD" && "$TW" -i tasarim/stil.css -o varliklar/css/stil.css.yeni --minify) >>"$KAYIT" 2>&1; then
    mv "$KOD/varliklar/css/stil.css.yeni" "$KOD/varliklar/css/stil.css"
    chmod 644 "$KOD/varliklar/css/stil.css"
else
    rm -f "$KOD/varliklar/css/stil.css.yeni"
fi
django collectstatic --noinput --clear >>"$KAYIT" 2>&1

echo "Adım 6 / 6: Servisler yeniden başlatılıyor"
for dosya in "$KOD"/kurulum/systemd/*; do
    sed -e "s#__KOD__#$KOD#g; s#__SANAL__#$SANAL#g; s#__VERI__#/var/lib/radyo-master#g; s#__KULLANICI__#$KULLANICI#g" \
        "$dosya" >"/etc/systemd/system/$(basename "$dosya")"
done
install -m 755 "$KOD/kurulum/radyo-master" /usr/local/bin/radyo-master
systemctl daemon-reload
systemctl restart radyo-master-web.service radyo-master-isci.service
systemctl enable --now radyo-master-zamanlayici.timer >/dev/null 2>&1
trap - ERR
rm -rf "$KOD.eski"
ANA_ALAN="$(grep -E '^RM_ALAN_ADLARI=' "$ORTAM" | cut -d= -f2- | cut -d, -f1 || true)"
SITE_DURUMU=""
for _ in $(seq 1 30); do
    SITE_DURUMU="$(curl -s -o /dev/null -w '%{http_code}' --noproxy '*' --max-time 5 -H "Host: $ANA_ALAN" http://127.0.0.1/ || true)"
    case "$SITE_DURUMU" in 200|301|302|308|503) break ;; esac
    sleep 1
done
case "$SITE_DURUMU" in
    200|301|302|308|503) echo "Tamam: Site yanıt veriyor." ;;
    *) echo "UYARI: Site henüz yanıt vermiyor (durum kodu: ${SITE_DURUMU:-yok}). Bir dakika sonra açılmazsa: radyo-master onar" ;;
esac
echo "Tamam: Güncelleme tamamlandı. Kurulu sürüm: ${YENI_SURUM:-bilinmiyor}"
echo "Bir şey ters giderse: radyo-master onar"
