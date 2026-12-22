# Sürüm notları

## 1.0.0

Radyo Master 7.1 Django ile baştan yazıldı. Görünüş, oynatıcı, düğmeler ve yazılar 7.1 ile aynı
kaldı. 7.1'in bütün özellikleri bu sürümde de var.

### Yeni özellikler

- Ubuntu 22.04 ve 24.04 için tek komutla kurulum. Betik PostgreSQL, Redis, Nginx ve SSL
  sertifikasını kendisi kurar, işini bitirince kendini siler.
- Kurulum önce sunucuyu denetler: işletim sistemi, bellek, boş disk, daha önce kurulum yapılıp
  yapılmadığı ve web portunu tutan başka bir program olup olmadığı.
- Evet ya da hayır soruları (Y/n) biçiminde sorulur, Enter varsayılanı seçer. y, yes, e, evet ile
  n, no, h, hayır kabul edilir.
- Apache, Lighttpd ya da Caddy bulunursa kaldırılması sorulur, varsayılan evettir.
- Alan adı yazıldıktan hemen sonra alan adının sunucuyu gösterip göstermediği söylenir. www
  sorusu varsayılan olarak evettir.
- Sorular bitince bir özet gösterilir. Bilgiler yanlışsa sorular önceki cevaplar dolu olarak
  yeniden gelir.
- Let's Encrypt koşulları kurulum sırasında kendiliğinden kabul edilir. Alan adı henüz sunucuyu
  göstermiyorsa sertifika saatte bir kendiliğinden denenir, alınınca site https'e geçer.
- Bellek 2 GB'tan azsa kurulum kendiliğinden takas dosyası açar.
- Kurulum çıktısı ekran okuyucuyla rahat okunur: her adım "Adım 3 / 10" diye başlar, uyarılar
  UYARI, hatalar HATA sözcüğüyle başlar.
- Zip dosyasından ya da GitHub'dan kurulum.
- radyo-master onar komutu: port çakışmasını, durmuş servisleri, dosya izinlerini, tasarımı,
  Nginx ayarını ve sertifikayı denetleyip düzeltir.
- Önce yedek alan, hata olursa eski sürüme dönen tek komutluk güncelleme.
- Sunucu komutu: onarım, şifre sıfırlama, yedek, güncelleme, SSL, servis durumu ve kayıtlar.
- Panel ve yayıncı girişi tek adreste toplandı. Panel adresi sitenin hiçbir yerinde geçmez. Eski /yonetim adresi
  ve giriş yapmadan açılan panel sayfaları, var olmayan herhangi bir adresle aynı bulunamadı yanıtını verir.
- Yeni istek DJ ekranına ve panele anında düşer.
- Dinleyicinin isteği çalınınca, dinleyici hâlâ sitedeyse ekran okuyucusu "İsteğiniz çalındı" der.
- Tarayıcı bildirimleri: abonelik, hoş geldin bildirimi, yayın başladı bildirimi, programa
  hatırlatma ve panelden elle bildirim.
- SMTP ile e-posta: iletişim mesajları, panelden yanıt, DJ başvurusu, kabul ve red yanıtı,
  yeni tarayıcıdan yönetici girişi uyarısı. Deneme düğmesi var.
- DJ'lere kutucukla ek yetki verme ve yetkileri düz cümleyle anlatan özet.
- Erişilebilirlik araçları: yazı boyutu, yüksek kontrast, tema, satır ve harf aralığı, belirgin
  odak, bağlantı vurgusu, hareketleri durdurma, disleksi yazı tipi ve sıfırlama.
- Telefonun kilit ekranında radyo adı, çalan parça ve oynatma düğmeleri.
- Siteyi telefonda uygulama gibi ana ekrana ekleme.
- Her gece sunucuda kendiliğinden yedek, panelden indirme, silme ve geri yükleme.
- Ayarlara Bildirimler ve Erişilebilirlik sekmeleri eklendi.
- Mesajlı isteklerin kaç gün saklanacağı ayarlanabilir oldu.
- Tasarım Tailwind ile yeniden yazıldı, görünüş değişmedi.

### Düzeltmeler

- Yayına başlarken akıştaki program, esneme payı içinde de doğru bulunuyor.
- Aynı saate denk gelen programlarda en son başlayan program seçiliyor. Başlangıcı ve bitişi aynı
  olan program kabul edilmiyor.
- Birden çok açılır duyuru sırayla gösteriliyor. Düzenlenen duyuru, onu kapatan kişiye yeniden
  çıkmıyor.
- Duyuru düzenlenirken süresi korunabiliyor.
- Yayında olmayan DJ, istek uçlarına da erişemiyor. Çaldım işlemi oturum anahtarı istiyor.
- Bir DJ başkasının yayınını bitiremiyor.
- Ana sayfadaki sunan kişi, yayın yok yazısı, sıradaki program ve istek formu sayfa yenilenmeden
  güncelleniyor.
- DJ ekranı yayının kapandığını fark ediyor.
- Başvuru durumu değişince listede yerinde güncelleniyor.
- Dinleyici istatistiklerinde gün sayısı doğru hesaplanıyor.
- Temizlik, CSV dosyaları ve yedeklerde yerel saat kullanılıyor.
- Program düzenlenirken çakışma denetimi yapılıyor.
- Saat dilimi, başvuru seviyesi ve sosyal medya adresleri sunucuda denetleniyor.
- Giriş sayfasına deneme sınırı konuldu.
- Hesabı silinen yayıncının yayını kendiliğinden kapanıyor.
- Ziyaretçinin gerçek IP adresi Nginx arkasında da doğru alınıyor.
