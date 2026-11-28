# Türkiye Deprem Gözlem Merkezi

Kandilli ve USGS canlı deprem verilerini tek bir görüntüleme katmanında birleştiren, Türkiye odaklı ve dünya görünümüne geçebilen bir **localhost web ekranıdır**.

## Öne çıkan özellikler

- Kandilli API üzerinden son Türkiye deprem verilerini gösterir.
- USGS üzerinden son 24 saatteki dünya deprem akışını gösterir.
- Aynı konum ve yakın zaman aralığındaki kayıtları çift kayıt olarak tekrar göstermez.
- Türkiye ve dünya görünümü arasında geçiş yapılabilir.
- Büyüklük filtresi: tümü, M3+, M4+ ve M5+.
- Büyüklüğe göre sarı, turuncu ve kırmızı eşleştirme yapar.
- Canlı akış her 60 saniyede otomatik olarak yenilenir.
- Deprem konumuna tıklandığında harita ilgili bölgeye odaklanır.
- Masaüstü ve mobil ekranlara uyumlu arayüz sunar.

## Ekran görüntüleri

Python (`python-version`) sürümünde çalışan arayüz:

<p align="center">
  <img src="docs/screenshots/python-web-desktop.png" alt="Deprem Gözlem Merkezi masaüstü web ekranı" width="900">
</p>
<p align="center">
  <img src="docs/screenshots/python-mobile.png" alt="Deprem Gözlem Merkezi mobil ekranı" width="320">
</p>

## Harita ve veri kaynakları

| Kaynak | Veri | Kullanım |
|---|---|---|
| Kandilli/Orhan Aydoğdu API | Son deprem listesi | Türkiye ve çevresindeki kayıtlar |
| USGS Earthquake Feed | Son 24 saat | Dünya deprem akışı |
| OpenStreetMap | Harita görüntüsü | Türkiye ve dünya haritası |
| Leaflet | Harita bileşeni | İşaretçiler, yakınlaştırma, odaklama |

Uygulama, tarayıcıların CORS politikalarıyla uğraşmamak için API çağrılarını Node.js sunucusu üzerinden gerçekleştirir.

## Renk eşlemesi

| Büyüklük | Renk |
|---|---|
| M2.0–3.9 | Sarı |
| M4.0–4.9 | Turuncu |
| M5.0 ve üzeri | Kırmızı |

## Mimari

```text
GenAI_Project/
├── server.js          # HTTP sunucusu, veri API katmanı ve dosya sunumu
├── package.json       # Node.js betikleri ve proje bilgileri
├── public/
│   ├── index.html     # Ana ekran yapısı
│   ├── app.js         # Harita, işaretçiler, filtreler ve canlı yenileme
│   └── styles.css     # Arayüz ve responsive tasarım
└── README.md
```

### Çalışma akışı

1. Tarayıcı `http://localhost:3000` adresini açar.
2. `app.js`, `/api/earthquakes` uç noktasını çağırır.
3. `server.js` Kandilli ve USGS kaynaklarını paralel olarak sorgular.
4. Yanıtlar ortak veri biçimine normalize edilir.
5. Aynı konum ve zamanda tekrar eden kayıtlar kaldırılır.
6. Leaflet haritasına büyüklüğe göre renklendirilmiş işaretçiler eklenir.
7. Kullanıcı filtre veya görünüm değiştirdiğinde liste ve işaretçiler yeniden çizilir.

## Gereksinimler

- Windows, macOS veya Linux
- Node.js 18 veya üzeri
- İnternet bağlantısı
- Modern web tarayıcısı

## Kurulum

GitHub deposunu Windows masaüstünüze klonlayıp Node.js sürümünü başlatın:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone --branch main https://github.com/UfukBulduk/GenAI_Project.git GenAI_Project
Set-Location "$env:USERPROFILE\Desktop\GenAI_Project"
npm install
npm start
```

Depoyu önceden indirdiyseniz klasöre doğrudan geçebilirsiniz:

<span style="color:#d1242f"><strong>Not: Aşağıdaki yoldaki username bölümünü kendi Windows kullanıcı adınızla değiştirin. Örneğin kullanıcı adınız Ayşe ise C:\Users\Ayşe\Desktop\GenAI_Project yazın.</strong></span>

```powershell
cd C:\Users\username\Desktop\GenAI_Project
npm install
npm start
```

PowerShell'de `$env:USERPROFILE` kullanmak kullanıcı klasörünüzü otomatik bulur; bu nedenle yukarıdaki `git clone` adımları için kullanıcı adını değiştirmeniz gerekmez.

Alternatif olarak bağımlılık kurulmadan doğrudan çalıştırabilirsiniz:

```powershell
node server.js
```

Ekran adresi:

```text
http://localhost:3000
```

API yanıtını doğrudan kontrol etmek için:

```text
http://localhost:3000/api/earthquakes
```

## Port değiştirme

Varsayılan portu değiştirmek için ortam değişkeni kullanılabilir:

```powershell
$env:PORT=8080
npm start
```

## Canlı veri uç noktaları

- Kandilli: `https://api.orhanaydogdu.com.tr/deprem/kandilli/live`
- USGS: `https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson`

Veri kaynaklarından biri geçici olarak erişilemezse sunucu yanıtında ilgili kaynağın durumu raporlanır ve diğer kaynaktan gelen veriler ekranda gösterilmeye devam eder.

## Geliştirme notları

- Sunucu varsayılan olarak 10 saniye kaynak zaman aşımı kullanır.
- Deprem verileri sunucu tarafında kısa süreli önbelleğe alınmaz.
- Tarayıcı verileri 60 saniyede bir otomatik yeniler.
- USGS dünya akışında yalnızca M2.5 ve üzeri kayıtlar öne çıkarılır.
- Türkiye filtrelemesi yaklaşık enlem/boylam sınırlarıyla yapılır.

## GitHub'a gönderme

```powershell
git init
git add .
git commit -m "feat: add Turkey earthquake observation dashboard"
git branch -M main
git remote add origin https://github.com/ufukbulduk/GenAI_Project.git
git push -u origin main
```

## Lisans

Bu proje için lisans henüz seçilmemiştir.

## Python sürümü

Python ile yazılmış ayrı backend bu deposunda `python-version` dalında bulunmaktadır.
Python sürümü Node.js sürümünü değiştirmeden, mevcut harita arayüzünü standart Python HTTP kütüphanesiyle sunar.

Çalıştırmak için:

```powershell
python python/earthquake_server.py
```

Ayrıntılar: [Python sürümü README](python/README-PYTHON.md)

Python sürümünde iPhone/iPad ana ekran desteği ve M3+, M4+ veya M5+ eşiği seçilebilen e-posta uyarısı bulunur. E-posta gönderimi için SMTP ortam değişkenleri gerekir; yapılandırma ve iOS yerel ağ erişim adımları Python README dosyasında açıklanmıştır.

## API yanıtı

`GET /api/earthquakes` uç noktası aşağıdaki genel yapıda bir JSON nesnesi döndürür:

```json
{
  "updatedAt": "2026-11-28T16:59:35.729Z",
  "sources": {
    "kandilli": true,
    "usgs": true
  },
  "total": 78,
  "turkeyCount": 42,
  "data": [
    {
      "id": "tr-ornek",
      "mag": 2.9,
      "depth": 10,
      "lat": 38.7613,
      "lon": 44.4778,
      "place": "TÜRKIYE-IRAN SINIR BÖLGESİ",
      "time": 1795876093000,
      "source": "Kandilli",
      "country": "TR"
    }
  ]
}
```

### Deprem nesnesi

| Alan | Açıklama |
|---|---|
| `id` | Kaynak ve konum için oluşturulan benzersiz kayıt kimliği |
| `mag` | Moment/büyüklük değeri |
| `depth` | Depremin kilometre cinsinden derinliği |
| `lat` | Enlem |
| `lon` | Boylam |
| `place` | Konum veya yakın yer adı |
| `time` | Deprem zamanı, Unix milisaniye |
| `source` | Kandilli veya USGS |
| `country` | Türkiye için `TR`, diğerleri için `WORLD` |

## Bileşenler

### `server.js`

- Yerel HTTP sunucusunu başlatır.
- `/api/earthquakes` uç noktasını sunar.
- Kandilli ve USGS feedlerini paralel olarak sorgular.
- Kaynak verilerini aynı `earthquake` biçimine dönüştürür.
- Yakın konum ve zamanlarda yinelenen kayıtları temizler.
- `public` klasöründeki HTML, CSS ve JavaScript dosyalarını sunar.

### `public/app.js`

- Leaflet haritasını oluşturur.
- OpenStreetMap katmanını ekler.
- Türkiye ve dünya görünümünü yönetir.
- Büyüklüğe göre işaretçi rengini ve boyutunu hesaplar.
- Olay listesini, filtreleri ve canlı yenileme zamanlayıcısını çalıştırır.
- Harita üzerindeki işaretçilere konum, büyüklük ve derinlik bilgisi ekler.

### `public/styles.css`

- Üst bilgi, veri paneli, harita ve kaynak göstergelerinin düzenini sağlar.
- Masaüstü ve mobil görünüm için responsive davranış tanımlar.
- Sarı, turuncu ve kırmızı işaretçi sınıflarını ve canlı puls animasyonunu içerir.

## Kullanıcı deneyimi

- Varsayılan görünüm Türkiye haritasını gösterir.
- “Dünya” düğmesi dünya ölçekte son 24 saatlik USGS akışını açar.
- Tüm, M3+, M4+ ve M5+ filtreleri hem listeyi hem harita işaretçilerini etkiler.
- Liste öğesine veya harita işaretçisine tıklanması haritayı ilgili konuma odaklar.
- Sağ üstteki yenile düğmesi canlı verileri beklemeden yeniler.
- Otomatik yenileme 60 saniyede bir çalışır.

## Sorun giderme

### Port zaten kullanılıyor

Windows PowerShell'de başka bir port kullanın:

```powershell
$env:PORT=8080
npm start
```

### Harita görünmüyor

1. İnternet bağlantısını kontrol edin.
2. Tarayıcının `unpkg.com`, `tile.openstreetmap.org` ve harici API adreslerine erişebildiğinden emin olun.
3. Chrome geliştirici konsolunda ağ hataları olup olmadığını inceleyin.
4. `/api/earthquakes` adresinin JSON döndürdüğünü kontrol edin.

### Veriler gelmiyor

- `sources.kandilli` veya `sources.usgs` alanı `false` ise ilgili kaynak geçici olarak erişilemiyor olabilir.
- Her iki kaynaktan da veri gelmiyorsa internet erişimini ve kaynaktaki yanıt durumunu doğrulayın.

### Canlı veri kaynağı değişirse

Kaynak alanları veya JSON formatı değiştiğinde `normalizeTurkeyItem` ve `normalizeUsgsFeature` fonksiyonlarında dönüşüm güncellemesi gerekir.
