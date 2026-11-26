# Pi Atölyesi

Pi Atölyesi, fiziksel bir Raspberry Pi’ye ihtiyaç duymadan kod denemek için hazırlanmış Türkçe bir masaüstü uygulamasıdır. Windows veya Linux bilgisayarında çalışır ve editörü tarayıcında açar. Kısa bir Python örneğini çevrimdışı çalıştırabilir, aynı kodu daha sonra seçtiğin işlemci ve bellek ayarlarıyla Debian ARM64 üzerinde deneyebilirsin.

## Hızlı başlangıç

**[Pi Atölyesi’ni ZIP olarak indir](https://github.com/alicanyilmz/Pi-Atolyesi-/archive/refs/heads/main.zip)** veya GitHub’da **Code → Download ZIP** seçeneğini kullan. Arşivin tamamını çıkar ve işletim sistemine uygun klasörü aç.

| İşletim sistemi | Nasıl başlatılır? |
| --- | --- |
| **Windows 10/11 (64 bit x64)** | `Windows` klasörünü aç ve `Pi-Atolyesi.exe` dosyasına çift tıkla. Python bu klasördeki `runtime` dizininde gelir. [Windows kurulum kılavuzu](Windows/KURULUM.md) |
| **Linux** | `Linux` klasöründe Intel/AMD 64 bit için `Pi-Atolyesi-x86_64`, ARM64 için `Pi-Atolyesi-arm64` dosyasını aç. Terminalden başlatmak için `sh Pi-Atolyesi.sh` kullan. Python 3.9 veya üzeri gerekir. [Linux kurulum kılavuzu](Linux/KURULUM.md) |

Tarayıcı otomatik açılır. Sekme açılmazsa başlatıcının yazdığı yerel adresi tarayıcına kopyala. Uygulamayı kapatmak için terminalde **Ctrl+C** kullan.

### İlk deneme — kartını koddan oku

**Kart modeli** menüsünden **Raspberry Pi 4 Model B**, **Bellek** menüsünden **4 GB** seç. Çalışma ortamını **Tarayıcı**, dili **Python** olarak ayarla. Editördeki kodu şu iki satırla değiştir ve **Ctrl+Enter** tuşlarına bas.

```python
from pi_profile import model, ram_gb
print(f"{model} | {ram_gb} GB")
```

Konsolda `Raspberry Pi 4 Model B | 4 GB` görünür. Belleği **8 GB** yapıp yeniden çalıştırdığında çıktının da değiştiğini görebilirsin. Kendi örneğinde `input()` kullanıyorsan **Program girdisi** alanına her yanıtı ayrı satıra yaz.

## Çalışma ortamları

| | Tarayıcı | ARM64 Linux · QEMU |
| --- | --- | --- |
| **Ne zaman kullanılır?** | Kısa alıştırmalar, SQL sorguları ve dil denemeleri. | ARM64 üzerinde derlemek, bir Linux komutu kullanmak veya bir programı Debian’da denemek için. |
| **Diller** | Python, Bash uyumlu kabuk, JavaScript, Lua ve SQL (SQLite). | Toplam 43 dil ve araç profili. C, C++, Go, Rust, Java ve ARM64 Assembly bunlardan bazılarıdır. [Tam dil listesi](Linux/web/languages.json) |
| **Kart ve bellek** | Kod, seçilen kart ve RAM bilgisini okuyabilir. Program tarayıcının kaynaklarını kullanır. | QEMU, seçilen işlemci modeliyle dört sanal çekirdek ve seçtiğin miktarda RAM kullanır. |
| **Çevrimdışı kullanım** | Beş çalışma zamanı pakettedir. İlk çalıştırma da çevrimdışı yapılabilir. | Debian imajı ve seçilen dilin ek araçları için ilk kurulumda internet gerekir. Hazırlık tamamlanınca programlar dış ağ bağlantısı kapalı olarak çalışır. |

### Seçilebilir kart profilleri

| Kart | İşlemci çekirdeği | Uygulamadaki RAM seçenekleri |
| --- | --- | --- |
| Raspberry Pi 4 Model B | Cortex-A72 | 1, 2, 3, 4 veya 8 GB |
| Raspberry Pi 5 | Cortex-A76 | 1, 2, 4, 8 veya 16 GB |

ARM64 modunda Debian, QEMU’nun genel amaçlı `virt` makinesinde açılır. GPIO pinleri, kamera, GPU, Raspberry Pi’ye özgü sürücüler ve gerçek kartın hızına bağlı davranışlar için fiziksel kart üzerinde test gerekir.

## ARM64 Linux ortamını hazırlama

1. Bilgisayarına AArch64 destekli QEMU ve ARM64 UEFI kur. Debian veya Ubuntu’da `sudo apt install qemu-system-arm qemu-efi-aarch64 qemu-utils` komutunu kullanabilirsin. Windows için [QEMU indirme sayfası](https://www.qemu.org/download/#windows).
2. Pi Atölyesi’nde **ARM64 Linux · QEMU** ortamını seç ve **Debian imajını indir** düğmesine bas. Uygulama Debian 13 ARM64 imajının SHA-512 özetini doğrular ve imajı varsayılan olarak kullanıcı klasöründeki `.pi-atolyesi` dizinine kaydeder.
3. Dilini seç. **Dil araçlarını kur** düğmesi görünürse bir kez çalıştır. Hazırlanan araçlar sonraki çalıştırmalarda da kullanılabilir.
4. Bilgisayarında ayırabileceğin bir RAM değeri seçip **Çalıştır** düğmesine bas. Her çalıştırma yeni bir sanal makine açar. Programın konuk diske yazdığı dosyalar o çalıştırma sona erdiğinde silinir.

## Kullanım notları

- **Hata satırına gitmek** için konsolda satır numarası bildirildiğinde **Editörde göster** düğmesine bas.
- **Kaldığın yerden devam etmek** için uygulamayı aynı tarayıcı ve yerel adresle aç. Editör her dilin kod taslağını tarayıcının yerel deposunda tutar.
- **Sabit bir adres kullanmak** için paketteki `Linux` klasöründe `python3 app.py --port 8181` çalıştır. Varsayılan port 8784’tür. Bu port doluysa başlatıcı boş bir port seçer.
- **QEMU veya UEFI algılanmıyorsa** dosya yollarını elle tanımlayabilirsin. QEMU ve UEFI ayarları için işletim sistemine uygun kılavuza bak. [Linux](Linux/KURULUM.md) · [Windows](Windows/KURULUM.md)

### Kendi dil profilini ekleme

Kullandığın platform klasöründe `app.py` dosyasının yanına UTF-8 biçiminde `dillerim.json` kaydet ve uygulamayı yeniden başlat. Aşağıdaki örnek, ARM64 ortamının dil listesine **Python (özel)** seçeneğini ekler.

```json
{
  "python-ozel": {
    "name": "Python (özel)",
    "file": "main.py",
    "packages": [],
    "build": null,
    "run": ["python3", "-u", "{file}"],
    "sample": "print(42)"
  }
}
```

Derleme gerektiren bir dil için mevcut ARM64 profillerinden birini örnek alabilirsin. [Dil ve araç tanımları](Linux/web/languages.json)

## Lisans

Pi Atölyesi’nin proje kodu [MIT Lisansı](LICENSE) ile yayımlanır. Paketle dağıtılan bileşenlerin lisans metinleri [Windows Python dağıtımında](Windows/runtime/LICENSE.txt) ve [tarayıcı çalışma zamanlarının klasörlerinde](Linux/web/vendor/) bulunur.
