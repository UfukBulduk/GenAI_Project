# VPS dağıtım paketi

Bu klasör, Türkiye Deprem Gözlem Merkezi'ni daha sonra küçük bir Linux VPS'e güvenli varsayılanlarla kurmak için hazırlanmıştır. **Paket henüz herhangi bir sunucuya dağıtılmadı.** Kurulum komutları yalnızca kullanıcı kendi VPS'inde çalıştırdığında hizmeti başlatır.

## Mimari ve güvenlik sınırları

- Python uygulaması Docker içinde root olmayan kullanıcıyla çalışır; konteyner dosya sistemi salt okunurdur.
- Uygulama portu internete yayımlanmaz. Dışarıya yalnızca Caddy üzerinden TCP 80/443 açılır; Caddy otomatik HTTPS sertifikası alıp yeniler.
- E-posta uyarıları, alıcı ayar uç noktası ve tarayıcıdaki **Uyarı Al** düğmesi herkese açık kurulumda kapalıdır. SMTP kimlik bilgileri paket içinde yoktur.
- CPU/bellek/PID sınırları, konteyner yetkilerinin düşürülmesi, HTTP güvenlik başlıkları, sağlık kontrolü ve kısa deprem verisi önbelleği yapılandırılmıştır.
- Bu önlemler saldırı riskini azaltır, fakat hiçbir internet hizmetinin tamamen saldırıya kapalı olduğunu garanti etmez. VPS sağlayıcısının güvenlik duvarı, işletim sistemi güncellemeleri ve hesap güvenliği de gereklidir.

## Maliyet ve gerekenler

- Küçük bir VPS: başlangıç için yaklaşık 1 vCPU, 2 GB RAM ve 20 GB veya üzeri disk. Önceki fiyat kontrolünde Hetzner Helsinki CPX12 yaklaşık **€9,99/ay + KDV** görünüyordu; fiyat ve stok değişebilir, sipariş öncesi sağlayıcıda doğrulayın.
- Ücretsiz DuckDNS alt alan adı: [duckdns.org](https://www.duckdns.org/). Alan adının DNS kaydını VPS'in genel IPv4 adresine yönlendirin. IPv6'yı yalnızca sunucuda doğru yapılandırdıysanız ekleyin.
- VPS yedekleme, trafik aşımı, vergi ve döviz maliyeti sağlayıcıya göre ayrıca ücretli olabilir.
- VPS'e SSH erişimi ve Docker Engine/Compose eklentisi. Docker'ı [resmi Ubuntu yönergeleriyle](https://docs.docker.com/engine/install/ubuntu/) kurun.

## Kurulum öncesi güvenlik kontrolü

1. VPS sağlayıcı hesabında çok faktörlü kimlik doğrulamayı etkinleştirin.
2. VPS'e SSH anahtarıyla erişimi kurup yeni bağlantıyla doğrulayın. Özel anahtarınızı paylaşmayın veya depoya koymayın.
3. Sağlayıcı güvenlik duvarında yalnızca SSH portunuzu ve TCP 80/443'ü izinli tutun. SSH için özel port kullanıyorsanız UFW'ye geçmeden önce o portu da izin listesine alın; aksi halde sunucuya erişiminizi kaybedebilirsiniz.
4. Sunucuda sistemi ve Docker'ı güncel tutun. Docker grubuna kullanıcı eklemek root seviyesinde yetki verir; gerekmedikçe `sudo docker ...` kullanın.

## İlk başlatma

Komutlar depo kök dizininde, sunucuya SSH ile bağlandıktan sonra çalıştırılmak üzere verilmiştir:

```bash
cp .env.example deploy/.env
nano deploy/.env
```

`deploy/.env` içindeki `DOMAIN` değerini DuckDNS alt alan adınızla değiştirin; örneğin `deprem-izleme.duckdns.org`. Bu dosya Git tarafından yok sayılır ve gizli/yerel yapılandırma olarak kalmalıdır.

DNS kaydının doğru sunucu IP'sini gösterdiğini ve sağlayıcı güvenlik duvarında 80/443'ün açık olduğunu doğrulayın. Sonra Compose yapılandırmasını kontrol edin ve uygulamayı başlatın:

```bash
sudo docker compose -f deploy/compose.yaml --env-file deploy/.env config --quiet
sudo docker compose -f deploy/compose.yaml --env-file deploy/.env up -d --build
sudo docker compose -f deploy/compose.yaml --env-file deploy/.env ps
```

Caddy sertifika alırken ilk açılış birkaç dakika sürebilir. Başlangıç ve sertifika hatalarını görmek için:

```bash
sudo docker compose -f deploy/compose.yaml --env-file deploy/.env logs --tail=100 app caddy
```

## Dağıtım sonrası doğrulama

`DOMAIN` yerine kendi alan adınızı yazın:

```bash
curl -fsS https://DOMAIN/healthz
curl -fsS https://DOMAIN/api/earthquakes
curl -I https://DOMAIN/
```

Sağlık yanıtı `{"status": "ok"}` olmalı; HTTPS yanıtında sertifika ve `Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options` başlıkları görünmelidir. **Uyarı Al** düğmesinin görünmemesi ve `GET /api/alerts/status` yanıtında `"alertsAvailable": false` dönmesi beklenen ilk sürüm davranışıdır.

Uygulama dış deprem API'lerinden veri çekebilmek için giden HTTPS bağlantısına ihtiyaç duyar. Harita kutucuklarını ziyaretçinin tarayıcısı OpenStreetMap sunucularından alır. Harici veri kaynaklarının kullanılabilirliği uygulamanın kontrolünde değildir.

## Günlük işletim

- Durum ve loglar: `sudo docker compose -f deploy/compose.yaml --env-file deploy/.env ps` ve `... logs --tail=100 app caddy`
- Yeniden başlatma: `sudo docker compose -f deploy/compose.yaml --env-file deploy/.env restart`
- Durdurma: `sudo docker compose -f deploy/compose.yaml --env-file deploy/.env down`
- Güncelleme: yeni kodu sunucuya aldıktan sonra `sudo docker compose -f deploy/compose.yaml --env-file deploy/.env up -d --build`
- Düzenli olarak VPS işletim sistemini ve container imajlarını güncelleyin; güncelleme sonrasında sağlık uç noktasını tekrar kontrol edin.

`down -v` kullanmayın: `-v`, HTTPS sertifikalarının saklandığı Docker volume'larını da siler. Bu uygulama e-posta kapalıyken kullanıcı verisi veya deprem verisi kalıcı olarak saklamaz; Caddy sertifikaları için sağlayıcı yedeklemesini ayrıca değerlendirin.

## Geri alma ve sorun giderme

- Yeni sürüm başlamazsa önce Compose loglarını inceleyin; değişiklik öncesi çalışan uygulama koduna geri dönüp `up -d --build` ile yeniden oluşturun.
- Sertifika alınamıyorsa DNS kaydını, sunucu saatini ve dışarıdan erişilen TCP 80/443'ü kontrol edin. `deploy/.env` alan adının DNS'teki adla birebir aynı olduğundan emin olun.
- `/healthz` başarısızsa `app` konteynerinin durumunu ve loglarını kontrol edin. Veriler yüklenmiyorsa VPS'in dış HTTPS erişimini ve deprem API kaynaklarının durumunu inceleyin.
- Geri alma sonrasında HTTPS sağlık kontrolünü ve ana sayfayı tekrar doğrulayın. Hata çözülene kadar yeni sürümü yeniden başlatmayın.

Bu depo güvenlik duvarı kurallarını veya VPS ayarlarını değiştirmez ve herhangi bir bulut sağlayıcısına otomatik dağıtım yapmaz.
