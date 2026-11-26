# Pi Atölyesi’ni Linux’ta çalıştırma

Sisteminde Python 3.9 veya üzeri ve güncel bir tarayıcı bulunmalı. Tarayıcı modunun çalışma zamanları paketle birlikte gelir.

1. GitHub’dan indirdiğin ZIP dosyasını çıkar. Dosya yöneticisinde `Pi-Atolyesi.sh` ve `app.py` dosyalarının yan yana bulunduğu `Linux` klasörünü aç.
2. Bu klasörde bir terminal aç ve şu komutu çalıştır.

   ```sh
   sh ./Pi-Atolyesi.sh
   ```

3. Açılan sekmede **Çalışma ortamı → Tarayıcı** ve **Kod dili → Python** seç. Editöre `print(6 * 7)` yaz ve **Çalıştır** düğmesine bas. Konsolda `42` görünür. Uygulamayı kapatmak için terminalde **Ctrl+C** kullan.

### Dosya yöneticisinden başlatma

Terminalde `uname -m` çalıştır ve çıktıya uygun başlatıcıyı seç. Her iki başlatıcı da aynı klasördeki `Pi-Atolyesi.sh` dosyasını kullanır.

| `uname -m` çıktısı | Seçilecek dosya | Çalıştırma izni vermek için |
| --- | --- | --- |
| `x86_64` | `Pi-Atolyesi-x86_64` | `chmod +x Pi-Atolyesi-x86_64` |
| `aarch64` veya `arm64` | `Pi-Atolyesi-arm64` | `chmod +x Pi-Atolyesi-arm64` |

Dosya yöneticisinde seçtiğin başlatıcıya çift tıkla. Bir eylem sorulursa **Terminalde çalıştır** seçeneği yerel adresi görmeni sağlar. Başlatıcı açılmazsa veya işlemci mimarin tabloda yoksa `sh ./Pi-Atolyesi.sh` komutunu kullan.

**Sekme açılmazsa** terminalde yazan yerel adresi tarayıcına kopyala. Varsayılan adres `http://127.0.0.1:8784/` olur. Bu bağlantı noktası doluysa uygulama boş bir tane seçer. Belirli bir bağlantı noktası seçmek ve tarayıcıyı kendin açmak için `sh ./Pi-Atolyesi.sh --no-browser --port 8181` kullan.

## İsteğe bağlı ARM64 Linux ortamı

Uygulama bu modda QEMU ile Debian 13 ARM64 çalıştırır. Debian veya Ubuntu üzerinde QEMU araçlarını ve ARM64 UEFI paketini kur.

```sh
sudo apt update
sudo apt install qemu-system-arm qemu-efi-aarch64 qemu-utils
```

1. Uygulamayı yeniden aç ve **ARM64 Linux · QEMU** seç. **Debian imajını indir** düğmesine bas. Uygulama indirilen dosyanın SHA-512 özetini doğrular.
2. Bir dil seç. **Dil araçlarını kur** düğmesi görünürse bir kez çalıştır. İmajı ve araçları indirirken internet bağlantısı gerekir. Hazırlandıktan sonra kodunu çevrimdışı çalıştırabilirsin.
3. Kart profilini ve bilgisayarında ayırabileceğin RAM miktarını seç. **Çalıştır** her seferinde yeni bir sanal makine başlatır. Programın bu makinede yazdığı dosyalar çalışma sonunda silinir. İmaj ve kurulan araçlar varsayılan olarak `~/.pi-atolyesi` altında saklanır.

**QEMU veya UEFI bulunamıyorsa** `PI_ATOLYESI_QEMU` ve `PI_ATOLYESI_EFI` ortam değişkenlerine sırasıyla yürütülebilir dosyanın ve ARM64 UEFI dosyasının tam yolunu ver. Kendi doğruladığın Debian 13 ARM64 genericcloud QCOW2 imajını `PI_ATOLYESI_IMAGE` ile seçebilirsin.

[Proje tanıtımı ve çalışma ortamları](../README.md) · [MIT lisansı](LICENSE)
