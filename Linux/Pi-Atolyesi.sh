#!/bin/sh
# Uygulamayı bu dosyanın yanından açar.
set -eu
app_dir=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
if [ ! -f "$app_dir/app.py" ]; then
    echo 'app.py bulunamadı. ZIP dosyasının tamamını aynı klasöre çıkarın.' >&2
    exit 1
fi
for python_bin in python3 python; do
    if command -v "$python_bin" >/dev/null 2>&1 &&
       "$python_bin" -c 'import sys; sys.exit(sys.version_info[:2] < (3, 9))' >/dev/null 2>&1; then
        cd "$app_dir"
        exec "$python_bin" "$app_dir/app.py" "$@"
    fi
done
echo 'Pi Atölyesi için Python 3.9 veya daha yeni bir sürüm gerekiyor. Dağıtımınızın paket yöneticisinden python3 kurup yeniden açın.' >&2
exit 1
