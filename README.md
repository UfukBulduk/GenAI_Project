# Türkiye Deprem Gözlem Merkezi

Kandilli ve USGS canlı deprem verilerini birleştiren, Python ile çalışan masaüstü web ve mobil deprem gözlem uygulaması.

## Ekran görüntüleri

Uygulamanın masaüstü ve mobil görünümleri ile mobil bildirim ayarları:

<p align="center">
  <img src="docs/screenshots/python-web-desktop.png" alt="Masaüstünde Türkiye Deprem Gözlem Merkezi" width="900">
</p>
<p align="center">
  <img src="docs/screenshots/python-mobile.png" alt="Mobilde Türkiye Deprem Gözlem Merkezi" width="320">
</p>
<p align="center">
  <img src="docs/screenshots/python-mobile-alert.png" alt="Mobilde konum bildirim ayarları" width="320">
</p>

## Özellikler

- Türkiye ve dünya için canlı deprem akışı (Kandilli ve USGS).
- Büyüklüğe göre renkli harita işaretçileri ve filtreler.
- Web ve mobil ekranlarda çalışan uyumlu arayüz; iOS'ta ana ekrana eklenebilir.
- Mobil ekranda konum tabanlı **Bildirim Aç** ayarı.
- Telefon konumuna 50 km uzaklıktaki M2.5+, M3+, M4+ veya M5+ depremler için yerel bildirim.
- Deprem verilerinin yaklaşık dakikada bir yenilenmesi.
- Python 3.9+ standart kütüphaneleriyle çalışan sunucu; Python bağımlılıklarını ayrıca kurmak gerekmez.

## Gereksinimler

- Windows, macOS veya Linux
- Python 3.9 veya üzeri
- İnternet bağlantısı
- Modern web tarayıcısı

## Kurulum ve çalıştırma

### GitHub'dan Windows masaüstüne indirme

PowerShell'de repo dosyasını kendi Windows kullanıcı klasörünüzün masaüstüne klonlayıp sunucuyu başlatın:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch main https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
python python/earthquake_server.py
```

repo dosyasını ZIP olarak indirdiyseniz veya önceden klonladıysanız, `cd` yolunu indirdiğiniz klasöre göre ayarlayın:

<span style="color:#d1242f"><strong>Not: Aşağıdaki yoldaki username bölümünü kendi Windows kullanıcı adınızla değiştirin. Örneğin kullanıcı adınız Ayşe ise C:\Users\Ayşe\Desktop\GenAI_Project yolunu kullanın.</strong></span>

```powershell
cd C:\Users\username\Desktop\GenAI_Project
python python/earthquake_server.py
```

PowerShell'deki `$env:USERPROFILE` değişkeni kullanıcı klasörünüzü otomatik bulur; GitHub'dan klonlama adımlarında kullanıcı adını değiştirmeniz gerekmez.

## Ekran adresleri

Sunucu tek komutla başlar ve aynı Python uygulamasını iki sabit portta sunar:

| Kullanım | Adres |
|---|---|
| Masaüstü web | `http://localhost:3000` |
| Mobil web | `http://localhost:3001` |

### Telefonda mobil ekranı açma

1. Bilgisayarda `python python/earthquake_server.py` komutunu çalıştırın. Sunucu penceresini açık bırakın.
2. Bilgisayarda yeni bir PowerShell penceresi açıp `ipconfig` yazın. Aktif **Wi-Fi** bölümündeki **IPv4 Address (IPv4 Adresi)** satırını bulun. Örneğin `192.168.1.88`. **Default Gateway** veya **IPv6 Address** satırını kullanmayın.
3. Telefonu bilgisayarla aynı Wi-Fi ağına bağlayın.
4. Telefonda Safari veya Chrome'u açıp şu adresi yazın: `http://192.168.1.88:3001`. Örnekteki `192.168.1.88` yerine bilgisayarınızda bulduğunuz IPv4 adresini yazın.

Örnek: IPv4 adresiniz `192.168.1.25` ise telefonda `http://192.168.1.25:3001` adresini açın. Sayfa açılmazsa sunucu penceresinin hâlâ açık olduğunu, telefon ve bilgisayarın aynı Wi-Fi'da olduğunu ve Windows Güvenlik Duvarı'nın 3001 portuna izin verdiğini kontrol edin. iPhone/iPad'de uygulamayı ana ekrana eklemek için Safari'de **Paylaş → Ana Ekrana Ekle**'yi seçin.

## Konum tabanlı mobil bildirimler

Mobil ekrandaki **Bildirimi Aç** düğmesini seçin; **Konumu Al** ile telefon konumunu, ardından büyüklük eşiğini belirleyin. Uyarılar cihazın bulunduğu noktaya 50 km yarıçap içinde gerçekleşen yeni depremler için oluşturulur. Konum ve tercihler tarayıcının güvenli depolamasında tutulur.

İOS'ta en iyi deneyim için uygulamayı Safari'den **Paylaş → Ana Ekrana Ekle** ile açın ve bildirim izni verin. Uygulama açıkken deprem akışı dakikada bir kontrol edilir. Uygulama tamamen kapalıyken işletim sistemi seviyesinde sürekli bildirimler için bağımsız iOS push altyapısı (HTTPS, VAPID/APNs veya Apple Developer hesabı) gerekir.

## Testler

```powershell
python -m unittest discover -s python -p "test_*.py"
```

## iOS build ve App Store hazırlığı

Capacitor tabanlı iOS proje iskeleti bu depoda `ios/` altında bulunur. Windows'ta Xcode veya gerçek IPA imzası yapılamaz; iOS Simulator ve imzalı Store derlemesi macOS'taki GitHub Actions runner veya Apple Developer üyeliği olan bir Mac'te yapılır.

Gerekli ön koşullar:

1. Apple Developer Program'a bireysel veya kuruluş hesabıyla kayıt olun; yıllık ücret güncel olarak Apple tarafından gösterilir.
2. HTTPS ile dağıtılmış canlı backend adresini `IOS_API_URL` olarak belirleyin.
3. App Store Connect'te `com.genai.depremgozlem` Bundle ID için uygulama kaydı açın.
4. macOS Xcode'da `ios/App/App.xcworkspace` dosyasını açın.
5. Signing & Capabilities bölümünde Apple Team, Distribution Certificate ve App Store provisioning profile seçin.
6. Ürün → Archive ile dağıtım arşivi oluşturup App Store Connect'e yükleyin.

GitHub Actions'daki **Build iOS** iş akışı iOS test derlemesini oluşturur. İş akışını çalıştırmadan önce GitHub deposunun Secrets bölümüne HTTPS backend adresini `IOS_API_URL` adıyla ekleyin.

## Codemagic ile App Store derlemesi

`codemagic.yaml`, paylaşımlı `App` Xcode şemasını kullanarak macOS üzerinde web varlıklarını üretir, iOS projesini eşitler, imzalı IPA oluşturur ve TestFlight'a yükler. Derleme numarası Codemagic'in `$BUILD_NUMBER` değişkeninden alınır; yeni sürüm yayımlarken `APP_VERSION` değerini artırın.

İlk derlemeden önce:

1. Apple Developer Program üyeliğini etkinleştirin.
2. Apple Developer portalında `com.genai.depremgozlem` için açık (explicit) App ID oluşturun ve **Push Notifications** capability'sini açın.
3. App Store Connect'te bu Bundle ID ile bir iOS uygulama kaydı oluşturun. İlk TestFlight yüklemesinden önce kayıt mevcut olmalıdır.
4. App Store Connect'te Codemagic için bir API key oluşturun; **App Manager** erişimi verin. `.p8` dosyasını indirin ve **Issuer ID** ile **Key ID** değerlerini not edin. `.p8` dosyasını depoya veya sohbete koymayın.
5. Codemagic'e GitHub deposunu ekleyin ve `codemagic.yaml` tabanlı yapılandırmayı seçin. Codemagic **Team integrations → Developer Portal** bölümünde API key'i ekleyin; entegrasyon adını `genai_appstore` yapın.
6. Codemagic uygulamasında şu environment groups'ları oluşturun:
   - `earthquake_backend`: `IOS_API_URL` = uygulamanın erişebildiği, geçerli TLS sertifikalı, herkese açık HTTPS backend adresi. `localhost` kullanmayın.
   - `ios_appstore`: `APP_VERSION=1.0` ile başlayın. App Store'a yeni sürüm göndermeden önce bu değeri artırın (ör. `1.0.1`).
   - Değer biçimleri için [`.codemagic.env.example`](.codemagic.env.example) dosyasına bakın. Bu örnek dosya gerçek API anahtarı veya parola içermez.
7. Codemagic'te **iOS App Store** workflow'unu başlatın. İş akışı App Store signing certificate ve provisioning profile'ı API entegrasyonuyla oluşturup IPA'yı arşivler ve TestFlight'a yükler. İmzalı `.ipa` ve `.xcarchive` dosyaları derleme artifact'lerinde bulunur.
8. App Store Connect'te build'in işlenmesini bekleyin; TestFlight test grubu, uygulama gizlilik bilgileri, destek/gizlilik URL'leri ve mağaza ekran görüntülerini tamamlayın.

Derleme başlamadan önce depodaki kontrolü `npm run preflight:codemagic` ile çalıştırabilirsiniz. Bu kontrol Bundle ID, paylaşımlı Xcode şeması, 1024×1024 uygulama ikonu, HTTPS API yapılandırması, sürüm numaraları ve APNs entitlement'ını doğrular.

**Not:** IPA'nın derlenmesi backend'i dağıtmaz. Canlı deprem verisi için backend HTTPS üzerinde çalışıyor olmalıdır. Hesap e-posta doğrulaması için backend SMTP ayarları; arka plan push bildirimleri için ayrıca backend'de APNs anahtarı/Team ID/Key ID ve Apple tarafında Push Notifications capability'si gerekir.

## APNs sunucu anahtarları

Apple Developer hesabında:

1. **Certificates, IDs & Profiles → Keys** bölümünden yeni bir **Apple Push Notifications service (APNs)** anahtarı oluşturun.
2. İndirilen `.p8` dosyasını sunucuda güvenli biçimde saklayın.
3. Anahtar ID ve Apple Team ID değerlerini not alın.
4. Sunucunun ortam değişkenlerini ayarlayın:

```bash
APNS_TEAM_ID="APPLE_TEAM_ID"
APNS_KEY_ID="PUSH_KEY_ID"
APNS_BUNDLE_ID="com.genai.depremgozlem"
APNS_KEY_P8_BASE64="BASE64_ENCODED_P8"
APNS_ENVIRONMENT="production"
```

Yerel testlerde `.p8` dosyasını doğrudan vermek için `APNS_KEY_PATH=/güvenli/yol/AuthKey.p8` kullanılabilir. Bu dosyayı Git'e veya Docker build bağlamına eklemeyin.

## Docker ile masaüstü ve mobil kullanım

Docker Desktop kurulu Windows bilgisayarda git klasöründe şu komutla en son imajı indirip uygulamayı başlatın; varsayılan tarayıcı otomatik açılır:

```powershell
powershell -ExecutionPolicy Bypass -File .\desktop\start.ps1
```

Masaüstü adresi `http://localhost:3000`'dir. Telefon ve bilgisayar aynı Wi-Fi'dayken bilgisayardaki `ipconfig` çıktısından Wi-Fi **IPv4 Address** adresini bulun ve telefonda `http://<IPv4>:3000` adresini açın. Örneğin bilgisayarın IPv4 adresi `192.168.1.25` ise `http://192.168.1.25:3000` kullanın. Windows Güvenlik Duvarı sorarsa yalnızca **özel ağlarda** erişime izin verin; bu bağlantı internet üzerinden herkese açık değildir.

Uygulamayı durdurmak için:

```powershell
powershell -ExecutionPolicy Bypass -File .\desktop\stop.ps1
```

Docker Hub'da herkese açık imaj: [`ufukb1903/earthquake_observation_center`](https://hub.docker.com/r/ufukb1903/earthquake_observation_center). `latest` etiketi `amd64` ve `arm64` mimarilerinde indirilebilir. Önce indirmek için:

```bash
docker pull ufukb1903/earthquake_observation_center:latest
```

Docker kurulu diğer bilgisayarlarda şu komut imajı indirip çalıştırır; ardından tarayıcıdan `http://localhost:3000` açın:

```bash
docker run -d --name turkiye-deprem-gozlem --restart unless-stopped -p 3000:8080 ufukb1903/earthquake_observation_center:latest
```

Container imajı tek başına bilgisayarın tarayıcısını açamaz; Windows başlatıcı betiği bu adımı yapar. Mobil erişim için telefon ve bilgisayar aynı yerel ağa bağlı olmalıdır.

## Proje yapısı

```text
GenAI_Project/
├── public/                 # Web/mobil arayüz ve PWA dosyaları
├── deploy/                 # VPS için Docker Compose, Caddy ve dağıtım kılavuzu
├── desktop/                # Yerel Docker başlatıcıları ve Docker Hub yayınlama betiği
├── Dockerfile
├── python/
│   ├── earthquake_server.py
│   ├── test_earthquake_server.py
│   └── README-PYTHON.md
├── docs/screenshots/       # README'deki gerçek masaüstü/mobil ekran görüntüleri
└── README.md
```
