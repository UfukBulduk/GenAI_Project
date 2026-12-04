# Deprem Gözlem Merkezi for iOS

Türkiye ve dünya genelindeki depremleri harita ve canlı liste üzerinden izleyin; bulunduğunuz konuma yakın yeni depremler için bildirim alın. Bu dizin, Capacitor tabanlı iOS uygulama kabuğunu ve Xcode projesini içerir.

<p align="center">
  <img src="../public/icon.svg" alt="Deprem Gözlem Merkezi uygulama simgesi" width="72">
</p>

## Ekran görüntüleri

<p align="center">
  <img src="../docs/screenshots/ios-readme-home-light.png" alt="Açık temada Türkiye deprem haritası ve hareketler listesi" width="220">
  <img src="../docs/screenshots/ios-readme-home-dark.png" alt="Koyu temada Türkiye deprem haritası ve hareketler listesi" width="220">
</p>
<p align="center">
  <img src="../docs/screenshots/ios-readme-alert-settings.png" alt="Konum ve büyüklük eşiği bildirim ayarları" width="220">
  <img src="../docs/screenshots/ios-readme-account.png" alt="E-posta ve parola ile hesap oluşturma ekranı" width="220">
</p>

## Özellikler

- **Canlı deprem akışı:** Kandilli ve USGS kaynaklarından Türkiye ve dünya deprem verileri; yaklaşık dakikada bir yenileme.
- **Harita ve hareketler listesi:** Türkiye/dünya görünümü, büyüklüğe göre renkli harita işaretçileri ve M3+, M4+, M5+ filtreleri. Liste; büyüklük, konum, kaynak, derinlik ve zaman bilgilerini gösterir.
- **Konum tabanlı bildirimler:** Cihaz konumuna en fazla 50 km uzaklıktaki depremler için M2.5+, M3+, M4+ veya M5+ eşiği seçilebilir.
- **Türkçe ve İngilizce:** Ekran metinleri, doğrulama e-postaları ve bildirimler seçilen dile göre gösterilir.
- **Otomatik tema:** Tema, cihazın yerel saatine göre 07.00–18.59 arasında açık; diğer saatlerde koyu olur. Kullanıcıdan tema seçmesi istenmez.
- **E-posta doğrulamalı hesap:** E-posta ve parola ile kayıt, e-postaya gönderilen 6 haneli kodla doğrulama ve giriş. Kod 24 saat geçerlidir; doğrulanmayan hesap etkinleşmez.
- **DGM kimliği:** Deprem dalgası motifli monogram, iOS uygulama simgesinde ve arayüz markasında kullanılır.
- **iOS entegrasyonu:** Capacitor iOS kabuğu, konum izni, APNs cihaz kaydı ve ana ekrana eklenebilir web uygulaması.

> [!IMPORTANT]
> Uygulama açıkken yeni depremler yaklaşık dakikada bir kontrol edilir. Uygulama kapalıyken bildirim alabilmek için Apple Push Notification service (APNs) sunucu anahtarlarının ve uygulama imzalama ayarlarının tamamlanmış olması gerekir. E-posta hesabı doğrulaması için ayrıca sunucuda SMTP yapılandırılmalıdır.

## Proje bileşenleri

| Yol | İçerik |
|---|---|
| `ios/App/` | Xcode projesi, uygulama simgesi, gizlilik manifesti ve yerel iOS eklentileri |
| `../public/` | Uygulama arayüzü, harita, stiller ve PWA dosyaları |
| `../python/` | Deprem API'si, hesap/doğrulama uçları ve APNs gönderimi |
| `../codemagic.yaml` | Codemagic macOS App Store/TestFlight iş akışı |

## Derleme

Web varlıklarını üretip Capacitor iOS projesini eşitlemek için depo kök dizininde:

```bash
npm ci
IOS_API_URL="https://api.example.com" npm run build:ios
```

`IOS_API_URL`, uygulamanın erişebildiği canlı HTTPS backend adresi olmalıdır; `localhost` kullanmayın. `npm run build:ios` web varlıklarını ve iOS projesini hazırlar, ancak IPA imzalamaz. Xcode ile gerçek iOS derlemesi için macOS ve CocoaPods gerekir. Xcode çalışma alanı:

```text
ios/App/App.xcworkspace
```

### Codemagic ile App Store/TestFlight

1. Apple Developer Program üyeliğini etkinleştirin.
2. Apple Developer portalında `com.genai.depremgozlem` için explicit App ID oluşturup **Push Notifications** capability'sini açın.
3. App Store Connect'te bu Bundle ID ile uygulama kaydı oluşturun.
4. App Store Connect'te **App Manager** erişimli API key üretin. Codemagic **Team integrations → Developer Portal** bölümünde ekleyip entegrasyon adını `genai_appstore` yapın. `.p8` anahtarını depoya koymayın.
5. Codemagic'te `earthquake_backend` grubuna herkese açık HTTPS `IOS_API_URL`; `ios_appstore` grubuna `APP_VERSION=1.0` ekleyin. Biçimler için [`../.codemagic.env.example`](../.codemagic.env.example) dosyasına bakın.
6. `codemagic.yaml` içindeki **iOS App Store** workflow'unu çalıştırın. Workflow imzalı IPA'yı üretip TestFlight'a yükler.

Backend'i Codemagic ayrıca dağıtmaz. E-posta doğrulaması için backend'de SMTP; uygulama kapalıyken APNs bildirimi için APNs Team ID, Key ID ve özel anahtar yapılandırılmalıdır. Gizli anahtarları Git'e eklemeyin.

## Gizlilik ve destek

- [Gizlilik politikası](../public/privacy.html)
- [Destek bilgileri](../public/support.html)

## Kontroller

Depo kök dizininden:

```bash
npm run preflight:codemagic
npm run build:ios
python -m unittest discover -s python -p "test_*.py"
```

`npm run build:ios` Windows'ta Capacitor eşitlemesini ve proje kontrollerini yapabilir; imzalı IPA veya iOS Simulator derlemesi için macOS/Xcode gerekir.
