# UAS-SO

Profil Archiso untuk membuat live ISO Arch Linux x86_64 dengan desktop Sway.

## Build ISO

Jalankan dari root repository pada Arch Linux atau CachyOS. Gunakan Bash atau Zsh.

Pasang kebutuhan build jika belum tersedia:

```bash
sudo pacman -Syu --needed archiso squashfs-tools
```

Siapkan folder:

```bash
mkdir -p .cache/pacman/pkg work out build
```

Di `pacman.conf`, sesuaikan `CacheDir` ke **path absolut** folder `.cache/pacman/pkg/` pada checkout ini. Jangan menggunakan `$PWD` atau `~` sebagai nilai konfigurasi.

Build:

```bash
set -o pipefail
build_id="$(date +%Y%m%d-%H%M%S)"
mkarchiso -v -r -w "$PWD/work/$build_id" -o "$PWD/out" "$PWD" 2>&1 | tee "$PWD/build/$build_id.log"
echo "Exit status build: $?"
```

- ISO: `out/UAS-SO-YYYY.MM.DD-x86_64.iso`.
- Log: `build/<build_id>.log`. Exit status `0` berarti command berhasil.
- Setiap build memakai work directory baru. Opsi `-r` menghapusnya setelah berhasil; hapus opsi tersebut jika ingin menyimpan filesystem kerja.
- Cache paket tetap disimpan untuk build berikutnya. ISO dengan nama yang sama dapat ditimpa.

Ubah paket di `packages.x86_64`, konfigurasi live di `airootfs/`, dan metadata ISO di `profiledef.sh`.
