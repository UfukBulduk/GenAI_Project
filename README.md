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

Projeyi bilgisayarınıza klonladıktan sonra kök dizinde çalıştırın:

```powershell
cd C:\Users\Ufuk\Desktop\GenAI_Project
npm install
npm start
```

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
