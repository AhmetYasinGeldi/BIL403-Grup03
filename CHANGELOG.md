# Değişiklik günlüğü

Bu projedeki önemli değişiklikler bu dosyada tutulur.

## [Yayınlanmadı]

### Eklendi
- Proje iskeleti: Flask uygulaması, ortam değişkenleriyle ayarlar, pytest ve flake8 kurulumu
- Gereksinim ve plan belgesi (docs/BIL403_Grup03_Gereksinim_Plan.pdf), kullanım durumu diyagramı
- Veritabanı modelleri: Kullanici, Esya, Talep, Teslim; kategori ve durum sabitleri
- H1: rol seçerek kayıt olma, giriş ve çıkış; görevli kaydı için davet kodu
- Rol yetkisi için `rol_gerekli` dekoratörü ve bütün görevli uçlarını tarayan 403 testi
- Güvenlik: parola özeti (hash), CSRF koruması (Flask-WTF), oturum süresi, açık yönlendirme önlemi
- Ortak sayfa şablonu (Bootstrap 5) ve form makroları
- H2: görevlinin bulunan eşyayı kaydetmesi (gelecek tarih reddedilir) ve durum filtreli eşya listesi; gizli detay yalnızca görevli ekranlarında
- H10: teslim edilmemiş eşyanın bilgilerini kayıttaki doğrulama kurallarıyla düzenleme

### Değişti
- Uygulama, `.env.example` içindeki örnek SECRET_KEY ya da davet koduyla başlamaz
- Hata ayıklayıcı yalnızca `FLASK_DEBUG=1` iken açılır
