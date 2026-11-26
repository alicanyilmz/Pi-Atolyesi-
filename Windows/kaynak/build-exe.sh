#!/bin/sh
# Linux x86-64 üzerinde GCC ve GNU binutils ile yeniden üretilebilir derleme.
set -eu
src=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

# Generate COFF import libraries solely from public Win32 function names.
# Stub DLLs are link-time scaffolding; Windows loads its system DLLs at runtime.
make_imports() {
    dll=$1
    shift
    {
        echo "LIBRARY $dll.dll"
        echo EXPORTS
        for fn do echo "$fn"; done
    } > "$dll.def"
    {
        echo .text
        for fn do echo ".globl $fn"; echo "$fn: ret"; done
    } > "$dll.s"
    as --64 "$dll.s" -o "$dll.elf"
    objcopy -O pe-x86-64 "$dll.elf" "$dll.o"
    ld -m i386pep --dll --entry 0 --no-insert-timestamp --out-implib "lib$dll.a" \
        "$dll.def" "$dll.o" -o "$dll.dll"
}
make_imports KERNEL32 GetModuleFileNameW GetFileAttributesW CreateProcessW WaitForSingleObject GetExitCodeProcess CloseHandle ExitProcess
make_imports USER32 MessageBoxW
gcc -std=c11 -O2 -m64 -mabi=ms -mno-red-zone -fshort-wchar -ffreestanding \
    -fno-stack-protector -fno-asynchronous-unwind-tables -fPIE -mcmodel=small \
    -fno-ident -fno-builtin -c "$src/launcher.c" -o launcher.o
ld -m i386pep --entry boot --subsystem console --no-insert-timestamp --image-base 0x400000 \
    --strip-all --dynamicbase --nxcompat launcher.o libKERNEL32.a libUSER32.a -o Pi-Atolyesi.exe
cp Pi-Atolyesi.exe "$src/"
