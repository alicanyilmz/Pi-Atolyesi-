# Linux başlatıcılarını derleme

İki küçük ELF başlatıcısı kendi dizinindeki `Pi-Atolyesi.sh` dosyasını
`/bin/sh` ile açar. Tüm komut satırı seçeneklerini uygulamaya iletir.
Python sürümünü yanındaki betik kontrol eder.

Aşağıdaki komutları `Linux/kaynak` dizininde çalıştır. x86-64 Linux'ta GNU
Binutils kullanılır. ARM64 sürümünü x86-64 bilgisayarda derlemek için ayrıca
`binutils-aarch64-linux-gnu` gerekir.

```sh
as --64 -o /tmp/pi-x86_64.o linux-x86_64.S
ld -s -z noexecstack -o ../Pi-Atolyesi-x86_64 /tmp/pi-x86_64.o
aarch64-linux-gnu-as -o /tmp/pi-arm64.o linux-arm64.S
aarch64-linux-gnu-ld -s -z noexecstack -o ../Pi-Atolyesi-arm64 /tmp/pi-arm64.o
```

ARM64 Linux üzerinde son iki komutu yerel `as` ve `ld` ile çalıştırabilirsin.
