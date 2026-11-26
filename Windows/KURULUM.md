# Pi Atölyesi’ni Windows’ta çalıştırma

Paket Windows 10/11 x64 içindir. Gerekli Python yorumlayıcısı `runtime` klasöründe gelir. Güncel bir tarayıcı yeterlidir.

1. GitHub’dan indirdiğin ZIP dosyasına sağ tıkla ve **Tümünü ayıkla** seçeneğini kullan. Ayıkladığın dosyaların içindeki `Windows` klasörünü aç.
2. `Pi-Atolyesi.exe` dosyasına çift tıkla. Başlatıcının yanında `app.py`, `runtime` ve `web` bulunmalı. Uygulama çalışırken açılan terminal penceresini açık tut.
3. Açılan sekmede **Çalışma ortamı → Tarayıcı** ve **Kod dili → Python** seç. Editöre `print(6 * 7)` yazıp **Çalıştır** düğmesine bas. Konsolda `42` görünür. İşin bitince terminalde **Ctrl+C** kullan.

**Sekme açılmazsa** terminaldeki yerel adresi tarayıcına kopyala. Varsayılan adres `http://127.0.0.1:8784/` olur. Bağlantı noktası doluysa uygulama boş bir tane seçer. Belirli bir bağlantı noktası kullanmak için `Windows` klasöründe PowerShell açıp şu komutu çalıştır. Ardından tarayıcında `http://127.0.0.1:8181/` adresini aç.

```powershell
.\runtime\python.exe .\app.py --no-browser --port 8181
```

## İsteğe bağlı ARM64 Linux ortamı

1. Windows x64 için QEMU’yu kur. Uygulama `qemu-system-aarch64.exe` dosyasını PATH içinde ve `C:\Program Files\qemu` altında arar. QEMU kurulumunda ARM64 UEFI dosyası da bulunmalı. [QEMU’nun Windows indirme sayfası](https://www.qemu.org/download/#windows)
2. Pi Atölyesi’ni yeniden aç, **ARM64 Linux · QEMU** seç ve **Debian imajını indir** düğmesine bas. Uygulama indirilen Debian 13 ARM64 dosyasının SHA-512 özetini doğrular.
3. Dilini seç. **Dil araçlarını kur** düğmesi görünürse bir kez çalıştır. İmajı ve araçları indirirken internet bağlantısı gerekir. Hazırlandıktan sonra kodunu çevrimdışı çalıştırabilirsin.

ARM64 modunda seçtiğin RAM sanal makineye ayrılır. Windows için de yeterli bellek bırak. Her çalışma yeni bir sanal makinede başlar. Programın yazdığı dosyalar çalışma sonunda silinir. İmaj ve kurulan araçlar varsayılan olarak `%USERPROFILE%\.pi-atolyesi` altında saklanır.

**QEMU veya UEFI bulunamıyorsa** `PI_ATOLYESI_QEMU` ve `PI_ATOLYESI_EFI` ortam değişkenlerine sırasıyla yürütülebilir dosyanın ve ARM64 UEFI dosyasının tam yolunu ver. Kendi doğruladığın Debian 13 ARM64 genericcloud QCOW2 imajını `PI_ATOLYESI_IMAGE` ile seçebilirsin.

[Proje tanıtımı ve çalışma ortamları](../README.md) · [MIT lisansı](LICENSE) · [Paketle gelen Python’un lisansı](runtime/LICENSE.txt)
