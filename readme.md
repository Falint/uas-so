# UAS-SO

Profil Archiso untuk membuat live ISO Arch Linux x86_64 dengan desktop Sway.

## Pilihan sesi live

Saat akun `live` masuk ke Sway, dialog pembuka menyediakan dua tombol:

- **Coba live** menutup dialog dan melanjutkan desktop live tanpa menjalankan installer.
- **Buka installer** membuka Foot dan menjalankan Archinstall secara interaktif dengan preset dan plugin desktop remaster.

Menutup dialog sama dengan memilih **Coba live**. Untuk membuka lagi, jalankan `arch-sway-welcome` dari terminal sesi live. Dialog tidak muncul melalui reload konfigurasi Sway atau pada sistem terinstal.

Preset sumber berada di `airootfs/usr/share/arch-sway/archinstall.json`. Pengguna harus memilih akun dan disk tujuan, lalu meninjau konfigurasi sebelum instalasi. Internet diperlukan. Membuka installer belum memformat disk; menyetujui instalasi dapat menghapus data pada disk yang dipilih.

Plugin memasang paket dari `desktop-packages.txt` dan menyalin konfigurasi Sway, Waybar, Fastfetch, portal, serta logo Slyux ke sistem tujuan sebelum Archinstall membuat akun. Setiap akun yang dibuat pengguna otomatis mendapat konfigurasi melalui `/etc/skel` saat `useradd -m`. Baris welcome khusus live dihapus dari konfigurasi Sway target. Password, sudoers, dan autologin live tidak disalin.

Shell live dan akun baru memakai Zsh. Template `/etc/skel/.zshrc` memberi keybind vi, history, completion, plugin syntax highlighting/autosuggestions, serta integrasi fzf dan zoxide bila tersedia. Config tidak mengunduh plugin saat startup.

Untuk alur otomatis dari terminal, gunakan perintah yang sama dengan tombol GUI:

```bash
sudo archinstall --config /usr/share/arch-sway/archinstall.json --plugin /usr/share/arch-sway/installer-plugin.py
```

Menjalankan dengan `--config` saja tidak memuat plugin penyalin desktop. Integrasi menggunakan hook `on_install` Archinstall 4.5; urutan hook perlu diperiksa ulang saat versi installer diperbarui. Bagian 13 panduan merupakan alternatif manual untuk instalasi tanpa plugin.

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
