# Panduan remaster Arch Linux dengan Sway, dari nol sampai terpasang

Panduan ini untuk proyek `arch-remaster` milik lu. Semua perubahan profil, command build, dan pengujian lu kerjakan sendiri. Dokumen ini tidak menjalankan perubahan tersebut.

Target pertama: ISO x86_64 yang bisa boot, login sebagai user biasa, menjalankan Sway, mengakses internet, dan memasang Arch lewat Archinstall. Setelah instalasi, konfigurasi desktop yang sama diterapkan ke user baru.

Kita mulai dari desktop minimal. Tidak memakai Hyprland, i3, display manager, installer GUI, atau instalasi offline. Sway adalah Wayland compositor; panel, terminal, launcher, jaringan, dan audio disiapkan terpisah.

> **Aturan praktik:** kerjakan berurutan. Berhenti pada checkpoint yang gagal. Jangan menyalin semua code block sekaligus ke terminal.

## Daftar isi

1. [Cara membaca instruksi](#1-cara-membaca-instruksi)
2. [Peta proses dan isi proyek](#2-peta-proses-dan-isi-proyek)
3. [Persiapan dan cadangan](#3-persiapan-dan-cadangan)
4. [Paket desktop minimal](#4-paket-desktop-minimal)
5. [Metadata dan kompresi ISO](#5-metadata-dan-kompresi-iso)
6. [Konfigurasi Sway dan desktop](#6-konfigurasi-sway-dan-desktop)
7. [User live, sudo, dan hook build](#7-user-live-sudo-dan-hook-build)
8. [Jaringan dan service live](#8-jaringan-dan-service-live)
9. [Pemeriksaan sebelum build](#9-pemeriksaan-sebelum-build)
10. [Build ISO dan rebuild](#10-build-iso-dan-rebuild)
11. [Pengujian live di QEMU](#11-pengujian-live-di-qemu)
12. [Instalasi lewat Archinstall](#12-instalasi-lewat-archinstall)
13. [Terapkan desktop ke sistem terpasang](#13-terapkan-desktop-ke-sistem-terpasang)
14. [Boot tanpa ISO dan verifikasi](#14-boot-tanpa-iso-dan-verifikasi)
15. [Checksum dan USB](#15-checksum-dan-usb)
16. [Troubleshooting](#16-troubleshooting)
17. [Tips kerja dan checklist akhir](#17-tips-kerja-dan-checklist-akhir)
18. [Referensi dan batas verifikasi](#18-referensi-dan-batas-verifikasi)

## 1. Cara membaca instruksi

### 1.1 Tempat menjalankan command

Setiap tahap menyebut salah satu lingkungan berikut:

| Lingkungan | Artinya | Contoh path |
| --- | --- | --- |
| **HOST** | CachyOS yang sekarang lu pakai | Folder proyek ini |
| **LIVE** | Arch yang berjalan dari ISO di VM | `/etc/skel` di dalam VM |
| **TARGET** | Arch yang baru dipasang ke disk virtual | Diakses dari LIVE melalui mount dan `arch-chroot` |
| **TERPASANG** | TARGET yang sudah boot tanpa ISO | `/home/tenyom` di dalam VM |

Command untuk LIVE atau TARGET **jangan dijalankan di HOST**. Path absolut seperti `/etc` merujuk sistem tempat command berjalan.

Khusus tahap TARGET, command tetap diketik dari terminal LIVE. Prefix `arch-chroot "$target_root"` mengarahkan command ke sistem terpasang yang sedang di-mount.

### 1.2 Command, isi file, dan komentar

- Blok `bash` adalah command terminal, kecuali dinyatakan sebagai isi script.
- Blok `conf`, `ini`, dan `text` adalah isi file atau contoh output. Jangan menjalankannya sebagai command.
- Jangan ketik tanda prompt `$` atau `#` dari tutorial lain.
- `#` pada script shell biasanya memulai komentar. `#` dalam warna Sway, seperti `"#111827"`, adalah bagian nilai warna.
- Teks `GANTI_...` wajib diganti sesuai keadaan lu sebelum command dijalankan.
- Command seperti `cat`, `ls`, dan `git diff` membaca data. `>`, `>>`, `cp`, `ln`, dan `nvim` bisa mengubah file.

Untuk contoh terminal dalam dokumen ini, gunakan **Bash**. Host lu memakai Zsh, tetapi ada command khusus Bash seperti `mapfile` pada tahap berikutnya.

Masuk Bash pada setiap terminal HOST atau LIVE yang dipakai mengikuti panduan:

```bash
bash
```

Ini membuka shell anak. Tidak mengubah default shell lu. Ketik `exit` untuk kembali ke shell sebelumnya.

### 1.3 Mengedit file dengan Neovim

Contoh:

```bash
nvim profiledef.sh
```

Tekan `i` untuk mengetik, `Esc` untuk kembali ke normal mode, lalu `:wq` untuk menyimpan dan keluar. `:q!` keluar tanpa menyimpan perubahan pada buffer itu.

Kalau instruksi meminta **menambah baris**, jangan mengganti seluruh file. Kalau meminta **membuat file baru**, isi lengkap yang disediakan memang ditujukan untuk file itu.

## 2. Peta proses dan isi proyek

### 2.1 Apa yang sebenarnya dibangun?

Urutannya:

1. Archiso membaca metadata, daftar paket, dan repository profil.
2. Isi `airootfs/` disalin ke filesystem kerja.
3. Paket dipasang ke filesystem kerja; hook build dijalankan saat transaksi paket.
4. Filesystem live dikemas, lalu digabung dengan kernel, initramfs, dan bootloader menjadi ISO.
5. VM boot dari ISO. Sesi live memakai writable overlay sementara.
6. Archinstall memasang sistem baru ke disk virtual.
7. Konfigurasi desktop diterapkan ke sistem baru sebelum reboot.

Mengubah live system setelah boot tidak otomatis memperbarui file ISO. Menambahkan paket ke ISO juga tidak otomatis memasang paket itu ke disk tujuan.

Urutan penyalinan overlay dan instalasi paket mengacu pada [dokumentasi profil Archiso](https://github.com/archlinux/archiso/blob/master/docs/README.profile.rst). File dari paket dapat memengaruhi hasil overlay; karena itu kita memakai path konfigurasi custom yang tidak bertabrakan dengan file utama paket.

### 2.2 Struktur proyek lu

Saat dokumen dibuat, profil ada langsung di root proyek:

```text
arch-remaster/
├── profiledef.sh
├── packages.x86_64
├── packages.aarch64
├── bootstrap_packages
├── pacman.conf
├── airootfs/
├── efiboot/
├── syslinux/
└── grub/
```

| Bagian | Kegunaan | Yang dilakukan sekarang |
| --- | --- | --- |
| `profiledef.sh` | Nama ISO, boot mode, kompresi, permission | Edit beberapa nilai dan tambah permission |
| `packages.x86_64` | Paket live x86_64 | Pertahankan paket dasar, ganti tambahan desktop |
| `pacman.conf` | Repository saat build | Pertahankan repo resmi dan pemeriksaan signature |
| `airootfs/` | Overlay filesystem live | Tambah konfigurasi, hook, dan file paket bersama |
| `efiboot/` | systemd-boot untuk UEFI | Pertahankan dulu |
| `syslinux/` | Boot BIOS | Pertahankan dulu |
| `grub/` | Konfigurasi untuk mode GRUB | Tidak diaktifkan oleh boot mode sekarang; tidak perlu dihapus |
| `packages.aarch64` | Daftar paket arsitektur ARM64 | Tidak dipakai untuk target ini |
| `bootstrap_packages` | Kebutuhan mode bootstrap | Tidak perlu diedit untuk build ISO biasa |

Contoh pemetaan overlay:

```text
HOST: airootfs/etc/hostname
LIVE: /etc/hostname

HOST: airootfs/etc/skel/.config/sway/config
LIVE: /etc/skel/.config/sway/config
```

`/etc/skel` adalah template home untuk user baru. Perubahan di sana tidak otomatis memperbarui home user yang sudah ada.

**Checkpoint:** lu bisa menjelaskan perbedaan HOST, LIVE, TARGET, dan fungsi empat file/direktori utama sebelum lanjut.

## 3. Persiapan dan cadangan

**Lingkungan: HOST.**

### 3.1 Pastikan lokasi dan lihat perubahan yang sudah ada

```bash
cd /home/tenyom/SMT3/SO/UAS/arch-remaster
pwd
ls -la
git status --short
```

Saat pemeriksaan awal, Git menunjukkan file `profile/` terhapus dan file yang sama muncul di root proyek sebagai untracked. Ini sesuai perpindahan profil. Jangan menjalankan `git reset --hard`, `git clean`, atau menghapus file bertanda `D` untuk membuat status terlihat bersih.

Tidak perlu menyalin ulang releng ke proyek ini. Profilnya sudah ada. Menyalin ulang bisa menimpa pekerjaan lu.

### 3.2 Simpan cadangan di luar proyek

```bash
backup_file="../arch-remaster-before-sway-$(date +%Y%m%d-%H%M%S).tar.gz"
tar --exclude='./.git' --exclude='./work' --exclude='./out' --exclude='./build' \
    -czf "$backup_file" .
tar -tzf "$backup_file" | head -30
```

Alasannya:

- Path `../` menyimpan arsip di luar folder yang sedang diarsipkan.
- Timestamp menghindari menimpa cadangan sebelumnya.
- `.git` dan output build dikecualikan agar arsip fokus ke file proyek, termasuk file untracked.
- `tar -tzf` membaca daftar isi, tidak mengekstraknya.

Jangan langsung mengekstrak cadangan ke proyek untuk mencoba restore. Ekstrak ke folder lain, periksa, lalu bandingkan file yang diperlukan.

### 3.3 Periksa alat, RAM, disk, dan firmware

```bash
uname -m
pacman -Q archiso squashfs-tools qemu-desktop edk2-ovmf
free -h
df -h . /tmp
ls -l /dev/kvm
ls /usr/share/edk2/x64/
```

Target arsitektur: `x86_64`. Pemeriksaan dokumen menemukan Archiso 92, QEMU, dan OVMF sudah terpasang; periksa lagi karena paket rolling release bisa berubah.

Untuk awal, sediakan kira-kira 20–30 GiB ruang kosong sebagai anggaran kerja, bukan jaminan ukuran build. Disk virtual nanti punya kapasitas maksimum 40 GiB dan tumbuh seiring pemakaian. Pantau ruang aktual.

Jika alat belum terpasang, atau host memang perlu diperbarui:

```bash
sudo pacman -Syu --needed archiso squashfs-tools qemu-desktop edk2-ovmf
```

`-Syu` memperbarui database dan paket sistem bersama-sama. Jangan memakai `pacman -Sy` lalu memasang paket pada host yang belum di-upgrade; itu dapat menghasilkan partial upgrade.

Jangan mengulang instalasi alat kalau sudah tersedia dan berfungsi. Jika update mengganti kernel, reboot sebelum pengujian KVM bila diperlukan.

**Tips RAM 8 GB:** tutup browser berat saat build. Jangan build dan menjalankan VM bersamaan. `/tmp` sebelumnya berupa tmpfs sekitar 3,8 GB; gunakan direktori kerja di disk proyek.

**Checkpoint:** cadangan bisa dibaca, alat tersedia, ruang disk cukup, dan lu tahu apakah `/tmp` menggunakan RAM.

## 4. Paket desktop minimal

**Lingkungan: HOST, root proyek.**

### 4.1 Bedakan paket dasar dan tambahan lu

```bash
nl -ba packages.x86_64
diff -u /usr/share/archiso/configs/releng/packages.x86_64 packages.x86_64
```

`diff` exit status `1` berarti ada perbedaan, bukan otomatis kerusakan. Template yang terpasang bisa lebih baru daripada proyek; jangan menimpanya secara membabi buta.

Pada kondisi proyek saat dokumen dibuat, daftar bawaan berakhir di `zsh`, lalu tambahan lu dimulai dari `zip` hingga font terakhir. Buka:

```bash
nvim packages.x86_64
```

Hapus **blok tambahan tersebut saja**, mulai `zip` sampai `ttf-segoe-ui-variable`. Pertahankan semua paket dasar sampai `zsh`.

Mengapa tidak menghapus daftar bawaan dan menyisakan `base` serta `sway`?

- ISO memerlukan kernel, firmware, initramfs, hook Archiso, dan komponen boot.
- `base` tidak berarti seluruh kebutuhan live ISO sudah terpenuhi.
- Kita belum sedang mengoptimalkan seluruh releng. Desktop minimal dan ISO minimal adalah pekerjaan berbeda.
- `mkinitcpio` dan `mkinitcpio-archiso` harus tetap tersedia untuk profil ini.

Mengapa tambahan ditunda?

- `hyprland` bukan desktop target lagi.
- `sddm` belum diperlukan karena kita memulai sesi dari TTY.
- Go, Java, PostgreSQL, dan tool development menambah ukuran serta waktu build tanpa membantu pembuktian boot.
- Banyak font tidak diperlukan untuk membuktikan desktop bekerja.
- `yay` dan `ttf-segoe-ui-variable` tidak ditemukan dalam database repo profil saat diperiksa. Menulis nama paket AUR di daftar ini tidak membuat Archiso membangunnya dari AUR.

Nanti aplikasi ditambahkan setelah fondasi lulus uji. Paket AUR memerlukan proses build dan distribusi paket tersendiri; jangan mematikan signature checking untuk melewatinya.

### 4.2 Buat daftar aplikasi desktop bersama

```bash
mkdir -p airootfs/usr/share/arch-sway
nvim airootfs/usr/share/arch-sway/desktop-packages.txt
```

Isi **file baru** berikut, satu paket per baris, tanpa komentar:

```text
sway
swaybg
foot
wmenu
i3status
mesa
networkmanager
pipewire
pipewire-audio
pipewire-alsa
pipewire-pulse
wireplumber
xdg-desktop-portal
xdg-desktop-portal-wlr
xdg-desktop-portal-gtk
polkit
polkit-gnome
ttf-dejavu
xorg-xwayland
```

Alasan setiap paket:

| Paket | Mengapa ada | Mengapa tidak diganti/ditambah sekarang |
| --- | --- | --- |
| `sway` | Compositor, `swaymsg`, swaybar, dan swaynag | Tidak perlu i3 atau Hyprland |
| `swaybg` | Backend background yang dipakai konfigurasi Sway | Belum memerlukan wallpaper manager lain |
| `foot` | Terminal Wayland native | Satu terminal cukup untuk awal |
| `wmenu` | Menyediakan launcher `wmenu-run` | Tidak perlu beberapa launcher |
| `i3status` | Menghasilkan teks/status untuk swaybar | Namanya i3status, tetapi dapat dipakai swaybar tanpa menjalankan i3/Xorg |
| `mesa` | Driver rendering userspace, termasuk kebutuhan VM/Intel | Jangan menyalin driver khusus CachyOS secara acak |
| `networkmanager` | Ethernet/Wi-Fi dan `nmcli`/`nmtui` | Tidak memakai networkd dan iwd sebagai pengelola interface yang bersaing |
| `pipewire` | Dasar server media | Tidak perlu server audio lain secara paralel |
| `pipewire-audio` | Komponen audio PipeWire | PipeWire inti saja bukan penjelasan lengkap stack audio |
| `pipewire-alsa` | Integrasi aplikasi ALSA dengan PipeWire | Jangan membuat `.asoundrc` custom sebelum ada kebutuhan |
| `pipewire-pulse` | Kompatibilitas aplikasi protokol PulseAudio | Ini bukan alasan memasang daemon PulseAudio terpisah |
| `wireplumber` | Mengelola device, routing, dan policy PipeWire | Menjalankan PipeWire tanpa session manager sering belum cukup |
| `xdg-desktop-portal` | Antarmuka portal untuk aplikasi | Backend portal saja bukan frontend portal |
| `xdg-desktop-portal-wlr` | Backend screenshot/screencast untuk compositor wlroots | Bukan backend untuk semua kebutuhan portal |
| `xdg-desktop-portal-gtk` | Menangani portal umum seperti file chooser | Tidak berarti memasang desktop GNOME penuh |
| `polkit` | Framework otorisasi tindakan sistem | Jangan menggantinya dengan sudo tanpa password untuk semua tindakan |
| `polkit-gnome` | Agen autentikasi grafis yang dijalankan di Sway | Nama GNOME tidak berarti perlu menjalankan GNOME |
| `ttf-dejavu` | Font teks desktop yang mudah diprediksi | Nerd Font dapat ditambahkan setelah font dasar bekerja |
| `xorg-xwayland` | Kompatibilitas aplikasi X11 di sesi Wayland | Tidak memasang sesi Xorg atau mengubah Sway menjadi desktop X11 |

XWayland sengaja dipertahankan untuk kompatibilitas. Kalau nanti ingin Wayland-only, audit aplikasi terlebih dahulu sebelum menghapusnya.

Daftar ini disimpan di dalam overlay agar LIVE membawanya sebagai `/usr/share/arch-sway/desktop-packages.txt`. Nanti daftar yang sama dipakai memasang aplikasi ke TARGET.

### 4.3 Tambahkan daftar tadi ke paket ISO

Setelah blok tambahan lama dihapus, jalankan **satu kali**:

```bash
cat airootfs/usr/share/arch-sway/desktop-packages.txt >> packages.x86_64
```

`>>` menambahkan isi ke akhir file. Jangan memakai `>` karena itu menimpa seluruh daftar paket ISO.

Periksa:

```bash
tail -25 packages.x86_64
awk 'NF && $1 !~ /^#/ { print $1 }' packages.x86_64 | sort | uniq -d
mapfile -t desktop_packages < airootfs/usr/share/arch-sway/desktop-packages.txt
pacman --config ./pacman.conf -Si "${desktop_packages[@]}"
```

`mapfile` membaca setiap baris menjadi elemen array Bash. `"${desktop_packages[@]}"` meneruskan setiap elemen sebagai satu argumen. Command `-Si` memeriksa database paket yang sudah ada; ia tidak menyegarkan database atau memasang paket.

Kalau paket tidak ditemukan, periksa ejaan, repo profil, dan umur database. Jangan mengubah `SigLevel` atau mengganti paket sembarangan. Jika database host memang usang, lakukan full update sesuai tahap 3 sebelum memeriksa ulang.

### 4.4 Repository build

```bash
nvim pacman.conf
```

Pertahankan:

```ini
SigLevel = Required DatabaseOptional

[core]
Include = /etc/pacman.d/mirrorlist

[extra]
Include = /etc/pacman.d/mirrorlist
```

Tidak perlu mengganti seluruh isi file. `SigLevel` mempertahankan verifikasi paket. `core` dan `extra` menyediakan paket dasar serta desktop.

`multilib` yang sudah aktif boleh dibiarkan; desktop awal ini tidak membutuhkannya. Jangan menambahkan repository CachyOS hanya karena HOST memakai CachyOS. Target kita Arch dengan paket resmi.

`pacman.conf` di root profil mengatur **build**. Mengubahnya tidak otomatis mengubah `/etc/pacman.conf` dalam LIVE atau TARGET.

**Checkpoint:** tidak ada nama paket duplikat, semua paket desktop terdeteksi, paket boot bawaan tetap ada, dan tidak ada Hyprland dalam daftar aktif.

## 5. Metadata dan kompresi ISO

**Lingkungan: HOST.**

```bash
nvim profiledef.sh
```

### 5.1 Ganti identitas secukupnya

Ganti nilai yang sudah ada menjadi:

```bash
iso_name="arch-sway"
iso_publisher="Tenyom"
iso_application="Arch Sway Live and Installation Media"
```

- `iso_name` membedakan hasil custom dari nama ISO resmi.
- `iso_publisher` menjelaskan pembuat custom image.
- `iso_application` adalah deskripsi media, bukan nama aplikasi yang dijalankan saat boot.

Pertahankan ekspresi `iso_label` dan `iso_version` bawaan untuk awal. Label boot dan metadata sudah memakai mekanisme template Archiso. Mengubah nama file ISO tidak mengharuskan mengubah label volume.

### 5.2 Pertahankan boot mode dan path internal

```bash
install_dir="arch"
bootmodes=('bios.syslinux'
           'uefi.systemd-boot')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
```

- `install_dir` adalah direktori internal media, bukan tujuan instalasi ke disk.
- Dua `bootmodes` mempertahankan pengujian BIOS dan UEFI untuk live ISO.
- `pacman_conf` menunjuk konfigurasi repo profil.
- `squashfs` mengemas filesystem live agar ringkas dan read-only; perubahan saat sesi live berada di overlay sementara.

Jangan mengganti `install_dir` menjadi path seperti `/mnt` atau nama dengan spasi. Jangan menghapus kernel parameter, hook initramfs Archiso, atau template boot untuk mengganti branding.

### 5.3 Batasi pekerjaan kompresi

Ganti **seluruh baris** `airootfs_image_tool_options=...` menjadi:

```bash
airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '6' '-b' '1M' '-processors' '2')
```

| Bagian | Alasan |
| --- | --- |
| `-comp zstd` | Pilihan kompresi untuk mempercepat siklus eksperimen dibanding mengejar ukuran terkecil dengan xz |
| `-Xcompression-level 6` | Level moderat; ukuran dan waktu nyata tetap perlu diukur |
| `-b 1M` | Ukuran blok filesystem terkompresi |
| `-processors 2` | Membatasi thread kompresi agar laptop masih bisa dipakai |

Jangan menyisakan `-Xbcj` atau `-Xdict-size` dari opsi xz saat berpindah ke zstd. Opsi compressor berbeda tidak bisa dicampur sembarangan.

Ini tidak membatasi seluruh proses build dan bukan jaminan batas RAM. Kompresi initramfs masih mengikuti konfigurasi mkinitcpio bawaan; jangan mengubahnya sebelum ada kebutuhan terukur.

Pertahankan `bootstrap_tarball_compression` dan `kernel_params_aarch64`. Keduanya bukan fokus build ISO x86_64 ini.

### 5.4 Jangan menghapus permission bawaan

Nanti kita menambahkan dua entri ke array `file_permissions`, bukan mengganti seluruh array. Permission dari `chmod` pada source overlay tidak otomatis dipertahankan oleh Archiso.

**Checkpoint:** metadata jelas, boot mode tetap dua, dan `bash -n profiledef.sh` tidak mengeluarkan syntax error.

## 6. Konfigurasi Sway dan desktop

**Lingkungan: HOST.**

### 6.1 Buat direktori template user

```bash
mkdir -p airootfs/etc/skel/.config/sway
mkdir -p airootfs/etc/skel/.config/i3status
mkdir -p airootfs/etc/skel/.config/xdg-desktop-portal
```

Jangan menaruh konfigurasi desktop hanya di `airootfs/root/.config`. Sway akan dijalankan user biasa, bukan root.

### 6.2 Buat konfigurasi Sway

```bash
nvim airootfs/etc/skel/.config/sway/config
```

Isi **file baru**:

```conf
set $mod Mod4
set $term foot
set $menu wmenu-run

font pango:DejaVu Sans Mono 10
output * bg "#111827" solid_color

input type:keyboard {
    xkb_layout us
}

input type:touchpad {
    tap enabled
    natural_scroll enabled
}

bindsym $mod+Return exec $term
bindsym $mod+d exec $menu
bindsym $mod+Shift+q kill
bindsym $mod+Shift+c reload
bindsym $mod+Shift+e exec swaynag -t warning -m 'Keluar dari sesi Sway?' -B 'Keluar' 'swaymsg exit'

bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right

bindsym $mod+Shift+h move left
bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+l move right

bindsym $mod+1 workspace number 1
bindsym $mod+2 workspace number 2
bindsym $mod+3 workspace number 3
bindsym $mod+Shift+1 move container to workspace number 1
bindsym $mod+Shift+2 move container to workspace number 2
bindsym $mod+Shift+3 move container to workspace number 3

bindsym $mod+b splith
bindsym $mod+v splitv
bindsym $mod+f fullscreen toggle
bindsym $mod+Shift+space floating toggle
floating_modifier $mod normal

bindsym XF86AudioRaiseVolume exec wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+
bindsym XF86AudioLowerVolume exec wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-
bindsym XF86AudioMute exec wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle

bar {
    position top
    status_command i3status
    colors {
        background #111827
        statusline #e5e7eb
        focused_workspace #2563eb #2563eb #ffffff
    }
}

exec /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1

include /etc/sway/config.d/*
```

Penjelasan setiap kelompok baris:

| Baris/kelompok | Mengapa ditambahkan | Mengapa tidak memakai alternatif sekarang |
| --- | --- | --- |
| `set $mod Mod4` | Menjadikan tombol Super/Windows sebagai modifier | Tidak hardcode `Mod4` di setiap shortcut agar mudah diganti |
| `$term`, `$menu` | Menunjuk aplikasi yang memang dipasang | Jangan menunjuk Kitty atau Rofi jika paketnya sudah dihapus |
| `font pango:...` | Menggunakan font yang tersedia | Ikon Nerd Font belum diperlukan |
| `output * ... solid_color` | Background sederhana untuk semua output tanpa file gambar | Tidak mengunci nama monitor HOST yang berbeda dari VM |
| `input type:keyboard` | Layout keyboard eksplisit | Tidak menyalin nama device keyboard dari host |
| `input type:touchpad` | Tap dan natural scrolling saat di laptop | VM tanpa touchpad tidak harus mempunyai device ini |
| `bindsym ... exec` | Menjalankan aplikasi atau command | Perintah aplikasi perlu `exec`; perintah internal Sway tidak |
| `kill` | Menutup window fokus | Ini command Sway, bukan shell `kill` dengan PID |
| `reload` | Menerapkan edit konfigurasi tanpa menutup semua aplikasi | Tidak perlu restart seluruh sesi untuk setiap edit |
| `swaynag ...` | Meminta konfirmasi sebelum sesi berakhir | Shortcut exit langsung mudah membuat pekerjaan hilang |
| `focus`, `move` | Navigasi dan memindahkan window | Satu pola tombol cukup untuk awal |
| Workspace 1–3 | Latihan multi-workspace dan pemindahan window | Sepuluh workspace belum diperlukan untuk memahami mekanismenya |
| `splith`, `splitv` | Mengatur arah pembagian window berikutnya | Jangan mengira desktop macet ketika arah split berbeda |
| `fullscreen`, `floating` | Mode window yang umum dibutuhkan | Tidak memerlukan window rule khusus aplikasi dulu |
| `floating_modifier` | Memindahkan floating window dengan modifier dan mouse | Tidak perlu script mouse custom |
| `wpctl` | Mengontrol audio WirePlumber/PipeWire | Batas `-l 1.0` pada kenaikan volume mencegah naik melewati 100% |
| `bar` dan `status_command` | Menampilkan workspace serta status dari i3status | Swaybar sudah tersedia; Waybar belum diperlukan |
| `colors` | Warna panel dan workspace aktif | Perubahan visual kecil, tidak perlu theme framework |
| `exec ...authentication-agent-1` | Memunculkan dialog autentikasi polkit | Gunakan `exec`, bukan `exec_always`, agar reload tidak memulai agen berulang kali |
| `include /etc/sway/config.d/*` | Memuat integrasi paket Arch, termasuk environment sesi | Jangan menghapus integrasi distro saat membuat config minimal |

Konfigurasi ini sengaja ditulis baru dan pendek. Referensi sintaks serta command tersedia di `man 5 sway`; lokasi config dan opsi validasi dijelaskan pada [manual Sway](https://man.archlinux.org/man/sway.1.en).

**Kenapa tidak memakai `startx`?** `startx` memulai X server. Sway dijalankan langsung dari login TTY sebagai user biasa.

**Kenapa tidak `sudo sway`?** Sesi desktop harus berjalan dengan identitas user, akses sesi logind, dan runtime directory user yang benar.

### 6.3 Konfigurasi i3status

```bash
nvim airootfs/etc/skel/.config/i3status/config
```

Isi file baru:

```conf
general {
    output_format = "i3bar"
    colors = true
    interval = 5
}

order += "cpu_usage"
order += "memory"
order += "tztime local"

cpu_usage {
    format = "CPU %usage"
}

memory {
    format = "RAM %used / %total"
}

tztime local {
    format = "%Y-%m-%d %H:%M"
}
```

- `output_format` membuat output yang dimengerti swaybar.
- `interval = 5` memperbarui status tiap lima detik, bukan melakukan polling sangat rapat.
- `order` menentukan urutan modul; blok berikutnya mengatur tampilan masing-masing.
- Tidak memasukkan nama interface atau baterai HOST karena VM dapat memiliki nama dan device berbeda.
- Jam mengikuti timezone sistem. Jangan menambal selisih waktu dengan mengubah format jam.

### 6.4 Pemilihan backend portal

```bash
nvim airootfs/etc/skel/.config/xdg-desktop-portal/portals.conf
```

Isi file baru:

```ini
[preferred]
default=gtk
org.freedesktop.impl.portal.ScreenCast=wlr
org.freedesktop.impl.portal.Screenshot=wlr
```

`default=gtk` memilih backend umum. Dua baris berikutnya mengarahkan screen sharing dan screenshot ke backend wlroots. Jangan mengarahkan semua portal ke `wlr`: backend itu tidak mengimplementasikan semua fitur. Lihat [README portal wlroots](https://github.com/emersion/xdg-desktop-portal-wlr#running).

File ini memilih backend; tidak menyalakan daemon secara manual. Aktivasi portal melalui D-Bus tetap memerlukan environment sesi yang benar. Karena itu baris `include` pada konfigurasi Sway dipertahankan.

### 6.5 Branding ringan dan timezone

Edit `airootfs/etc/hostname` menjadi satu baris:

```text
arch-sway-live
```

Ini hostname **live**, bukan hostname sistem terpasang nanti.

Untuk timezone live:

```bash
ln -sfn /usr/share/zoneinfo/Asia/Jakarta airootfs/etc/localtime
```

Target symlink absolut tersebut akan dibaca di filesystem LIVE. Jangan mengganti `/etc/localtime` HOST untuk menyesuaikan ISO.

Pertahankan `LANG=C.UTF-8` pada `airootfs/etc/locale.conf` untuk tahap awal. Mengubah `LANG` ke locale lain tanpa menyiapkan locale tersebut bukan konfigurasi lengkap. Locale sistem terpasang dipilih lewat installer.

**Checkpoint:** tiga file konfigurasi desktop tersedia, command di shortcut sesuai paket, dan konfigurasi tidak menyebut username atau monitor HOST.

## 7. User live, sudo, dan hook build

**Lingkungan: HOST.**

Kita memakai akun `live` dengan password demonstrasi `live`. Akun ini hanya untuk live ISO. Sistem terpasang nanti memakai akun dan password baru dari Archinstall.

> Password ini publik, bukan secret. Jangan memakai password pribadi untuk akun live. SSH live akan dinonaktifkan. Jangan menerapkan kebijakan akun live ke sistem utama.

### 7.1 Script pembentukan akun

```bash
nvim airootfs/root/setup-live-user.sh
```

Isi file baru:

```bash
#!/usr/bin/env bash
set -euo pipefail

if ! id -u live >/dev/null 2>&1; then
    useradd --create-home --user-group --groups wheel --shell /bin/bash live
fi

printf '%s\n' 'live:live' | chpasswd
chmod 0750 /home/live
passwd --lock root
```

**Jangan menjalankan script ini di HOST.** Ia ditujukan untuk filesystem live saat build. Menjalankannya sebagai root di HOST akan mengubah akun HOST.

Penjelasan baris:

| Baris | Mengapa ada |
| --- | --- |
| `#!/usr/bin/env bash` | Menentukan interpreter script |
| `set -euo pipefail` | Menghentikan script pada kegagalan yang tidak ditangani, variabel tak terisi, atau pipeline gagal |
| `if ! id -u live ...` | Membuat akun hanya jika belum ada; exit status dipakai sebagai kondisi, bukan parsing teks |
| `>/dev/null 2>&1` | Menyembunyikan output pemeriksaan akun yang memang dapat belum ada |
| `--create-home` | Membuat home sekaligus menyalin template `/etc/skel` |
| `--user-group` | Membuat primary group bernama `live` |
| `--groups wheel` | Memberikan keanggotaan grup untuk aturan sudo berikutnya |
| `--shell /bin/bash` | Shell login user live konsisten dengan instruksi |
| `printf ... \| chpasswd` | Menetapkan password demo melalui input standar |
| `chmod 0750` | Membatasi akses home live untuk user dan grupnya |
| `passwd --lock root` | Mengunci autentikasi password root; administrasi dilakukan melalui sudo user live |

Kondisi akun membuat pembuatan akun tidak berulang, tetapi script tetap mereset password demo jika dijalankan lagi. Jangan memakainya sebagai script provisioning sistem terpasang.

### 7.2 Hook pacman untuk menjalankan script di filesystem build

```bash
nvim airootfs/etc/pacman.d/hooks/90-live-user.hook
```

Isi file baru:

```ini
# remove from airootfs!
[Trigger]
Operation = Install
Type = Package
Target = filesystem

[Action]
Description = Preparing the live user account...
When = PostTransaction
Depends = bash
Depends = shadow
Exec = /usr/bin/bash /root/setup-live-user.sh
```

| Baris | Mengapa ada / mengapa tidak memakai cara lain |
| --- | --- |
| Komentar `remove from airootfs!` | Hook cleanup bawaan proyek mencari marker ini lalu menghapus hook build dari hasil live |
| `[Trigger]` | Memulai aturan pemicu hook |
| `Operation = Install` | Diperlukan saat pemasangan awal, bukan setiap upgrade paket di sesi live |
| `Type = Package` | Mencocokkan nama paket, bukan nama file |
| `Target = filesystem` | Paket dasar yang dipasang pada filesystem live baru |
| `[Action]` | Memulai aksi yang dijalankan |
| `Description` | Pesan log agar mudah menemukan tahap pembentukan user |
| `When = PostTransaction` | Semua paket dalam transaksi sudah dipasang sebelum script memakai `useradd` |
| `Depends` | Menyatakan alat yang diperlukan aksi hook |
| `Exec` | Memakai Bash dan script di root filesystem build, bukan script HOST |

Nama `90-live-user.hook` menempatkannya sebelum hook cleanup `zzzz99-remove-custom-hooks-from-airootfs.hook`. Jangan menghapus hook cleanup bawaan; hook khusus build tidak boleh ikut memengaruhi instalasi paket dari live environment.

Script di `/root/setup-live-user.sh` tetap dapat ada dalam ISO, tetapi tidak dipanggil lagi setelah hook dihapus. Ia tidak disalin ke TARGET.

Tidak menggunakan `customize_airootfs.sh`: pada Archiso yang diperiksa, mekanisme itu sudah ditandai deprecated. Hook pacman dipakai untuk pekerjaan yang membutuhkan paket terpasang.

### 7.3 Aturan sudo

```bash
mkdir -p airootfs/etc/sudoers.d
nvim airootfs/etc/sudoers.d/10-live-wheel
```

Isi:

```conf
%wheel ALL=(ALL:ALL) ALL
```

- `%wheel` mencocokkan anggota grup wheel.
- `ALL=(ALL:ALL) ALL` mengizinkan menjalankan command sebagai user/grup lain melalui sudo.
- Tidak menambahkan `NOPASSWD`; user tetap mengetik password demo saat memakai sudo.

Jangan mengganti seluruh `/etc/sudoers`, dan jangan menambahkan izin untuk semua user.

### 7.4 Tambahkan permission khusus

Buka `profiledef.sh`. Tambahkan **di dalam** array `file_permissions=( ... )`, sebelum tanda `)` penutup:

```bash
  ["/root/setup-live-user.sh"]="0:0:700"
  ["/etc/sudoers.d/10-live-wheel"]="0:0:440"
```

`0:0` berarti owner root dan group root. `700` membatasi script ke root. `440` membuat aturan sudoers tidak writable oleh user biasa.

Jangan menambahkan pasangan tersebut setelah array ditutup. Jangan menghapus permission `/etc/shadow` atau file bawaan lain. Permission sumber overlay tidak cukup karena Archiso menormalisasi mode saat menyalin file.

### 7.5 Hapus autologin root bawaan

Periksa dulu:

```bash
cat airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf
```

Lalu hapus **file override dalam profil ini saja**:

```bash
unlink airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf
```

`unlink` menghapus file tersebut dari source profil, bukan dari HOST `/etc`. Tanpa override, getty normal meminta username dan password. Saat boot nanti, ketik `live` dan password `live`.

Mengunci password root saja bukan alasan mempertahankan `--autologin root`; autologin tidak melakukan pemeriksaan password biasa.

**Checkpoint:** script lolos `bash -n`, aturan sudo tidak memakai `NOPASSWD`, permission ada di array, dan override root autologin sudah tidak ada.

## 8. Jaringan dan service live

**Lingkungan: HOST.**

Releng memakai systemd-networkd dan iwd. Desktop kita memakai NetworkManager. Kita mengganti aktivasi service live, bukan mengubah service HOST.

### 8.1 Lihat symlink yang akan diubah

```bash
find airootfs/etc/systemd/system -type l -printf '%p -> %l\n'
```

Symlink absolut ke `/usr/lib/systemd/system/...` bisa tampak broken dari HOST jika paketnya belum ada di HOST. Targetnya dimaksudkan untuk filesystem LIVE setelah paket dipasang. Jangan menjalankan penghapusan massal semua broken symlink.

### 8.2 Hapus aktivasi pengelola lama dan SSH

Jalankan satu per satu dari root proyek:

```bash
unlink airootfs/etc/systemd/system/multi-user.target.wants/systemd-networkd.service
unlink airootfs/etc/systemd/system/sockets.target.wants/systemd-networkd.socket
unlink airootfs/etc/systemd/system/network-online.target.wants/systemd-networkd-wait-online.service
unlink airootfs/etc/systemd/system/dbus-org.freedesktop.network1.service
unlink airootfs/etc/systemd/system/multi-user.target.wants/iwd.service
unlink airootfs/etc/systemd/system/multi-user.target.wants/sshd.service
```

Alasan:

- Menghapus service networkd saja belum cukup jika socket masih mengaktifkannya.
- Menghapus alias D-Bus networkd mencegah aktivasi melalui alias bawaan profil.
- Wait-online networkd tidak dipakai ketika networkd bukan pengelola jaringan.
- iwd standalone tidak diperlukan untuk rancangan NetworkManager default ini.
- SSH tidak dibutuhkan untuk latihan awal dan akun live memakai password publik.

Kalau command yang sudah pernah dijalankan menghasilkan `No such file or directory`, periksa path. File yang memang sudah dihapus tidak perlu dihapus lagi. Jangan mengganti dengan wildcard atau mengarahkannya ke HOST `/etc`.

Paket `iwd` dan `openssh` boleh tetap ada dalam daftar releng. Paket terpasang berbeda dengan service aktif. Kita mempertahankan paket bawaan dahulu.

### 8.3 Aktifkan NetworkManager lewat symlink profil

```bash
ln -sfn /usr/lib/systemd/system/NetworkManager.service \
    airootfs/etc/systemd/system/multi-user.target.wants/NetworkManager.service
```

Ini cara eksplisit mengaktifkan service pada image yang belum boot. Jangan menjalankan `sudo systemctl enable NetworkManager` tanpa target, karena itu akan mengubah HOST.

### 8.4 Pertahankan DNS systemd-resolved

Jangan menghapus aktivasi `systemd-resolved`, alias resolve1, atau symlink `airootfs/etc/resolv.conf` bawaan. Tambahkan:

```bash
mkdir -p airootfs/etc/NetworkManager/conf.d
nvim airootfs/etc/NetworkManager/conf.d/10-dns.conf
```

Isi:

```ini
[main]
dns=systemd-resolved
```

NetworkManager mengelola koneksi dan mengirim informasi DNS ke systemd-resolved. `/etc/resolv.conf` live sudah menunjuk stub resolver. Keduanya punya peran berbeda; ini bukan dua pengelola interface yang saling berebut.

Jangan menulis nameserver statis ke target symlink dari HOST. Cek symlink tanpa mengikutinya:

```bash
readlink airootfs/etc/resolv.conf
```

Hasil yang diharapkan:

```text
/run/systemd/resolve/stub-resolv.conf
```

File `.network` bawaan boleh tetap ada karena networkd tidak aktif. Jangan menghapus semua konfigurasi networking sebelum memahami penggunanya.

Pertahankan service inisialisasi keyring pacman, mirror, dan waktu bawaan releng. Menghapusnya untuk mengurangi daftar service bisa merusak instalasi paket dari live ISO.

**Checkpoint:** symlink NetworkManager ada; aktivasi networkd, iwd, dan SSH yang disebutkan sudah dihapus; resolved tetap diaktifkan.

## 9. Pemeriksaan sebelum build

**Lingkungan: HOST, root proyek, Bash.**

### 9.1 Syntax shell

```bash
bash -n profiledef.sh
bash -n airootfs/root/setup-live-user.sh
```

Tidak ada output biasanya berarti syntax valid. Ini tidak membuktikan command berhasil saat build.

Jika ShellCheck tersedia:

```bash
shellcheck airootfs/root/setup-live-user.sh
```

Jangan menjalankan script pembentukan user sebagai cara mengetesnya di HOST.

### 9.2 Periksa pasangan file, hook, dan service

```bash
cat airootfs/etc/pacman.d/hooks/90-live-user.hook
cat airootfs/etc/sudoers.d/10-live-wheel
readlink airootfs/etc/systemd/system/multi-user.target.wants/NetworkManager.service
test ! -e airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf
```

Command `test` tidak mencetak hasil. Segera jalankan `echo $?`: `0` berarti kondisi terpenuhi, selain `0` berarti tidak.

Gunakan pencarian untuk memastikan paket desktop lama tidak tertinggal:

```bash
grep -En '^(hyprland|sddm|yay|ttf-segoe-ui-variable)$' packages.x86_64
```

Tidak ada output diharapkan. `grep` mengembalikan status `1` jika tidak ada kecocokan; pada pemeriksaan ini itu normal. `grep` sudah termasuk kebutuhan sistem dasar, jadi tidak perlu memasang search tool tambahan.

### 9.3 Periksa isi yang akan masuk ke ISO

```bash
find airootfs -maxdepth 5 -type f
git diff -- profiledef.sh packages.x86_64 pacman.conf
git status --short
```

Karena file hasil perpindahan masih untracked, `git diff` mungkin tidak menampilkan isinya. Baca file langsung; jangan menganggap tidak ada perubahan hanya karena diff kosong.

Pastikan overlay tidak berisi private key, token, `.env`, riwayat shell pribadi, konfigurasi Wi-Fi pribadi, atau salinan seluruh home HOST. `.gitignore` tidak mencegah file dalam `airootfs` masuk ISO.

Konfigurasi Sway akan divalidasi dari LIVE setelah paket tersedia. Jangan memasang Sway ke HOST hanya untuk melewati langkah ini.

**Checkpoint:** syntax shell valid, file yang diperlukan ada, dan tidak ada data pribadi dalam overlay.

## 10. Build ISO dan rebuild

**Lingkungan: HOST. Tutup VM sebelum build.**

### 10.1 Siapkan direktori kerja baru

```bash
mkdir -p work out build
build_id="$(date +%Y%m%d-%H%M%S)"
build_work="$PWD/work/$build_id"
build_log="$PWD/build/$build_id.log"
```

- `work` menyimpan filesystem sementara selama build.
- `out` menyimpan ISO jadi.
- `build` menyimpan log.
- Variabel timestamp memberi direktori baru untuk setiap percobaan.
- `$PWD` membuat path absolut yang tidak bergantung pada pergantian direktori internal tool.

### 10.2 Jalankan build

Archiso 92 mendukung build sebagai user biasa jika user namespace dan mapping user tersedia. [Manual mkarchiso](https://man.archlinux.org/man/mkarchiso.1.en) menjelaskan kebutuhan tersebut.

```bash
set -o pipefail
mkarchiso -v -r -w "$build_work" -o "$PWD/out" "$PWD" 2>&1 | tee "$build_log"
echo "Exit status build: $?"
```

Penjelasan:

| Bagian | Mengapa ada |
| --- | --- |
| `set -o pipefail` | Membuat pipeline gagal jika build gagal, meski `tee` berhasil |
| `-v` | Menampilkan log rinci |
| `-r` | Membersihkan direktori kerja setelah build berhasil |
| `-w` | Menentukan direktori kerja di disk |
| `-o` | Menentukan folder hasil |
| Argumen terakhir `"$PWD"` | Menunjuk direktori profil, bukan file `profiledef.sh` |
| `2>&1` | Menggabungkan stderr dengan stdout agar pesan error masuk log |
| `tee` | Menampilkan sekaligus menyimpan log |
| `echo ... $?` | Membaca status pipeline yang baru selesai; harus langsung sesudah build |

Jangan melanjutkan jika exit status bukan `0`. ISO lama yang masih ada di `out` tidak membuktikan build terbaru berhasil.

Jika build berhenti karena user namespace/subuid/subgid tidak tersedia, baca error terlebih dahulu. Pilihan kompatibilitas adalah memakai root untuk **percobaan baru**, tanpa mengubah pengamanan sistem secara acak:

```bash
build_id="$(date +%Y%m%d-%H%M%S)"
build_work="$PWD/work/$build_id"
build_log="$PWD/build/$build_id.log"
sudo mkarchiso -v -r -w "$build_work" -o "$PWD/out" "$PWD" 2>&1 | tee "$build_log"
echo "Exit status build: $?"
```

Mode root memerlukan kepercayaan pada profil dan hook. Source profil jangan diunduh dari sumber yang tidak dipercaya lalu langsung dijalankan sebagai root. Root bukan solusi untuk paket tidak ditemukan, konfigurasi salah, atau disk penuh.

### 10.3 Pastikan ISO yang benar

```bash
ls -lh out/
```

Pilih nama ISO hasil build yang baru selesai. Contoh bentuk nama, bukan nama yang harus persis sama:

```text
arch-sway-2026.12.01-x86_64.iso
```

Set variabel memakai nama aktual:

```bash
iso_path="$PWD/out/GANTI_NAMA_ISO_HASIL_BUILD.iso"
test -f "$iso_path"
ls -lh "$iso_path"
```

Jangan memakai `out/*.iso` sebagai argumen jika ada lebih dari satu ISO. Wildcard dapat berkembang menjadi beberapa argumen.

### 10.4 Aturan rebuild

Kalau mengubah paket, file overlay, hook, atau metadata, ulangi tahap 10.1 dan 10.2 dengan direktori kerja baru.

Archiso memiliki penanda tahap yang sudah selesai. Memakai ulang work directory setelah mengedit profil dapat membuat tahap tertentu tidak dijalankan lagi. Jangan menyimpulkan edit gagal hanya karena boot dari hasil lama.

`-r` membersihkan build yang berhasil. Build gagal bisa meninggalkan direktori kerja dan mount. Sebelum menghapus direktori lama, periksa:

```bash
findmnt -R "$build_work"
```

Jangan menjalankan `rm -rf work` ketika ada proses build atau mount aktif. Kalau output mount belum dipahami, simpan log dan minta bantuan. Menghapus melalui mount dapat merusak data di luar direktori yang terlihat.

Untuk tahap belajar, tidak ada command penghapusan massal work directory dalam panduan ini.

**Checkpoint:** exit status build `0`, ISO baru ada, log tersimpan, dan variabel `iso_path` menunjuk file itu.

## 11. Pengujian live di QEMU

**Lingkungan: HOST untuk menjalankan QEMU; LIVE untuk semua command di dalam jendela VM.**

### 11.1 Periksa dukungan host

```bash
test -r /dev/kvm && test -w /dev/kvm
qemu-system-x86_64 -display help
qemu-system-x86_64 -audiodev help
qemu-system-x86_64 -device help | grep -E 'virtio-vga|hda-output|intel-hda'
```

Jika `/dev/kvm` tidak bisa diakses, periksa `id`, `ls -l /dev/kvm`, dan virtualisasi firmware. Jangan menyelesaikannya dengan `chmod 777 /dev/kvm` atau menjalankan GUI QEMU sebagai root.

### 11.2 Uji boot dasar

```bash
run_archiso -u -i "$iso_path"
```

Setelah mematikan VM pertama, uji BIOS:

```bash
run_archiso -b -i "$iso_path"
```

Ini cukup untuk pemeriksaan boot dasar. `run_archiso` yang diperiksa memakai virtual display sederhana; kegagalan rendering Sway di situ belum membuktikan desktop rusak.

Login `live` dengan password `live`. Password tidak menampilkan karakter saat diketik; itu normal.

### 11.3 Buat disk virtual dan salinan firmware UEFI

Matikan VM sebelumnya. Jalankan di HOST:

```bash
mkdir -p build/vm-sway
qemu-img create -f qcow2 build/vm-sway/system.qcow2 40G
cp /usr/share/edk2/x64/OVMF_VARS.4m.fd build/vm-sway/OVMF_VARS.4m.fd
```

**Lakukan pembuatan disk dan penyalinan VARS satu kali.** Jangan menjalankan ulang `qemu-img create` pada file disk yang sudah berisi instalasi. Jangan menyalin ulang VARS setiap boot; file itu menyimpan state firmware dan boot entry VM.

- `qcow2` adalah file disk virtual yang dapat tumbuh sesuai data yang ditulis.
- `40G` adalah kapasitas virtual maksimum awal, bukan jaminan file langsung memakai 40 GiB.
- Firmware CODE dibaca dari paket; firmware VARS memakai salinan writable khusus VM.

Nama file firmware berdasarkan paket HOST yang diperiksa. Jika berubah setelah update, periksa isi `/usr/share/edk2/x64/`; jangan mengganti file CODE dan VARS dengan ukuran yang tidak sesuai.

### 11.4 Jalankan VM dengan grafis yang sesuai Sway

Di HOST, gunakan Bash dan pastikan `iso_path` masih terisi. Jika memakai terminal baru, set lagi nama ISO dan jalankan dari root proyek.

```bash
qemu-system-x86_64 \
    -enable-kvm \
    -machine q35 \
    -cpu host \
    -smp 2 \
    -m 3072 \
    -drive if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/edk2/x64/OVMF_CODE.4m.fd \
    -drive if=pflash,format=raw,unit=1,file=build/vm-sway/OVMF_VARS.4m.fd \
    -drive file=build/vm-sway/system.qcow2,if=virtio,format=qcow2 \
    -cdrom "$iso_path" \
    -boot order=d,menu=on \
    -device virtio-vga-gl \
    -display gtk,gl=on \
    -device virtio-net-pci,netdev=net0 \
    -netdev user,id=net0 \
    -audiodev pipewire,id=audio0 \
    -device ich9-intel-hda \
    -device hda-output,audiodev=audio0
```

| Opsi | Mengapa ada |
| --- | --- |
| `-enable-kvm`, `-cpu host` | Memakai virtualisasi CPU host; tidak mengemulasi semua pekerjaan CPU dengan software |
| `-machine q35` | Model mesin virtual PC modern |
| `-smp 2`, `-m 3072` | Dua vCPU dan RAM 3 GiB sebagai titik awal untuk laptop 8 GB |
| Dua drive `pflash` | Menyediakan firmware UEFI dan penyimpanan state-nya |
| Drive `if=virtio` | Disk virtual biasanya terlihat sebagai `/dev/vda` di guest |
| `-cdrom` dan `order=d` | Boot ISO untuk instalasi |
| `virtio-vga-gl`, `gtk,gl=on` | GPU virtual dengan dukungan rendering virgl/OpenGL |
| Pasangan `netdev=net0` dan `id=net0` | Menghubungkan NIC virtual dengan jaringan user-mode QEMU |
| `-netdev user` | Koneksi keluar melalui host tanpa konfigurasi bridge atau port forwarding |
| Tiga opsi audio | Menghubungkan kartu audio guest ke PipeWire host |

Model virtual GPU dan renderer dijelaskan pada [dokumentasi VirtIO GPU QEMU](https://www.qemu.org/docs/master/system/devices/virtio/virtio-gpu.html). Dukungan host tetap perlu diuji; keberadaan opsi tidak menjamin rendering berfungsi pada semua kombinasi driver.

Gunakan satu VM saja. Jika host mulai swap berat, matikan VM dan tutup aplikasi host sebelum menambah resource. Tidak perlu memberikan seluruh core dan RAM ke guest.

### 11.5 Verifikasi login dan administrasi

**Di LIVE, login sebagai `live`:**

```bash
whoami
id
sudo -v
sudo visudo -c
systemctl is-active NetworkManager systemd-resolved
systemctl is-active systemd-networkd iwd sshd
```

Harapan:

- `whoami` mencetak `live` dan `id` menunjukkan grup wheel.
- `sudo` menerima password `live`.
- `visudo -c` melaporkan konfigurasi valid.
- NetworkManager dan resolved `active`.
- networkd, iwd, dan sshd tidak `active`; exit status nonzero untuk service inactive normal pada pemeriksaan ini.

### 11.6 Jaringan

```bash
nmcli device status
ip route
getent hosts archlinux.org
curl -I https://archlinux.org
```

Guest QEMU memakai Ethernet virtual melalui host. Guest tidak perlu login ke Wi-Fi host.

Saat nanti boot di perangkat fisik, gunakan:

```bash
nmtui
```

Pilih koneksi Wi-Fi atau Ethernet. Jangan mengetik password Wi-Fi sebagai argumen command yang akan masuk shell history. Jangan memasukkan profil Wi-Fi pribadi ke ISO.

### 11.7 Validasi dan mulai Sway

Masih sebagai user `live`, dari TTY login normal:

```bash
printf '%s\n' "$XDG_RUNTIME_DIR"
sway -C -c "$HOME/.config/sway/config"
sway
```

Runtime directory biasanya `/run/user/1000` untuk user UID 1000, tetapi angka tersebut mengikuti UID aktual. Jika kosong, jangan membuat direktori palsu atau memakai `chmod 777`; periksa sesi login/PAM/logind.

`sway -C` memeriksa konfigurasi, bukan membuktikan GPU, portal, dan audio sudah bekerja. `sway` memulai sesi Wayland dari TTY sebagai user biasa.

Di dalam Sway:

- Super+Enter: buka Foot.
- Super+d: launcher.
- Super+1/2/3: ganti workspace.
- Super+Shift+1/2/3: pindahkan window.
- Super+h/j/k/l: pindah fokus.
- Super+f: fullscreen.
- Super+Shift+c: reload config.
- Super+Shift+e: dialog keluar.

Jika host menangkap tombol Super lebih dulu, gunakan fitur grab keyboard QEMU. Jika masih bentrok, keluar dari Sway dan buka `nano ~/.config/sway/config` di TTY LIVE. Ubah `$mod` menjadi `Mod1` untuk memakai Alt, simpan dengan Ctrl+O lalu Enter, dan keluar dengan Ctrl+X. Mulai Sway lagi. Jika perubahan membantu, terapkan perubahan yang sama ke source profil sebelum rebuild. Nano sudah ada dalam paket releng; Neovim HOST belum tentu tersedia di LIVE.

### 11.8 Periksa audio dan environment desktop

Buka Foot di Sway:

```bash
printf 'Wayland: %s\n' "$WAYLAND_DISPLAY"
swaymsg -t get_outputs
systemctl --user show-environment | grep -E 'WAYLAND_DISPLAY|XDG_CURRENT_DESKTOP|SWAYSOCK'
systemctl --user status pipewire.socket pipewire-pulse.socket wireplumber.service --no-pager
wpctl status
```

PipeWire memakai service/socket **user**. Jangan menjalankannya dengan `sudo systemctl --user` atau sebagai system service root.

Untuk uji speaker, kecilkan volume HOST dan guest dulu:

```bash
wpctl set-volume @DEFAULT_AUDIO_SINK@ 20%
speaker-test -c 2 -t sine -l 1
```

Jangan memulai instance `pipewire` atau `wireplumber` secara manual jika service/socket user sudah mengelolanya.

Portal diaktifkan ketika aplikasi memerlukannya. Status inactive sebelum ada permintaan belum otomatis error. Uji screen sharing/file chooser nanti melalui aplikasi yang memang memakai portal; jangan mengklaim portal berfungsi hanya dari paket yang terpasang.

**Checkpoint:** Sway tampil, shortcut bekerja, panel muncul, internet/DNS berfungsi, audio terdeteksi dan terdengar. Catat kendala VM terpisah dari hasil hardware fisik.

## 12. Instalasi lewat Archinstall

**Lingkungan: LIVE dalam VM yang memiliki disk qcow2 tahap 11. Jangan menjalankannya di HOST.**

### 12.1 Pastikan VM benar-benar boot UEFI

```bash
test -d /sys/firmware/efi && echo 'Boot UEFI terdeteksi'
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL
```

Harapan: disk virtual sekitar 40 GiB bernama `vda` dan media ISO sebagai CD-ROM. Jangan memilih device berdasarkan hafalan jika hasil berbeda.

> **Peringatan penghapusan data:** installer akan membuat filesystem pada disk yang dipilih. Untuk latihan ini pilih hanya disk virtual kosong `/dev/vda`. Jangan meneruskan tahap ini pada disk fisik laptop atau disk berisi data.

### 12.2 Pastikan waktu dan koneksi

```bash
timedatectl status
getent hosts archlinux.org
sudo timedatectl set-ntp true
archinstall --version
archinstall --help
```

Jam yang jauh salah dapat menyebabkan masalah TLS atau signature. Archinstall tidak menggantikan persiapan koneksi internet live. Log installer tersedia di `/var/log/archinstall`; lihat [manual Archinstall](https://man.archlinux.org/man/extra/archinstall/archinstall.1.en).

### 12.3 Jalankan installer interaktif

```bash
sudo archinstall
```

Gunakan pilihan berikut. Nama menu dapat berubah; pilih berdasarkan fungsi dan periksa ringkasan akhir. Jangan menempel JSON contoh lama ke versi baru.

| Pengaturan | Pilihan latihan | Alasan |
| --- | --- | --- |
| Bahasa installer | English atau bahasa yang lu pahami | Memudahkan memahami peringatan dan log |
| Keyboard | `us` | Konsisten dengan konfigurasi Sway awal |
| Mirror | Mirror resmi yang dapat diakses, utamakan dekat lokasi | Kecepatan dan ketersediaan lebih penting daripada nama tertentu |
| Disk | Hanya `/dev/vda` virtual kosong | Membatasi perubahan ke disk latihan |
| Partition table | GPT | Pasangan untuk rancangan instalasi UEFI ini |
| EFI partition | FAT32 sekitar 1 GiB, mount `/boot`, flag ESP/boot | Tempat bootloader dan kernel untuk rancangan systemd-boot ini |
| Root partition | Sisa ruang, ext4, mount `/` | Sederhana untuk memahami mount dan recovery |
| Separate `/home` | Tidak | Satu root partition mengurangi cabang konfigurasi awal |
| Encryption/LVM | Tidak untuk VM latihan pertama | Pelajari instalasi dasar dahulu; ini bukan rekomendasi untuk semua perangkat pribadi |
| Bootloader | systemd-boot | Target pengujian instalasi ini UEFI |
| Kernel | `linux` | Konsisten dengan kernel standar Arch |
| Hostname | `arch-sway` | Berbeda dari hostname sesi live |
| User | `tenyom`, dengan izin sudo | Akun permanen, bukan akun `live` |
| Password | Password baru yang lu pilih | Jangan pakai password demo `live` |
| Profile | Minimal | Paket dan config Sway akan dipasang eksplisit dari daftar bersama |
| Display/login manager | Tidak ada | Login TTY lalu jalankan Sway |
| Network | NetworkManager | Sama dengan rancangan desktop live |
| Audio | None jika memakai profile Minimal | Stack PipeWire dipasang lewat daftar bersama pada tahap berikutnya |
| Additional packages | Kosong untuk tahap ini | Menghindari menulis ulang daftar desktop di menu |
| Timezone | `Asia/Jakarta` | Waktu lokal yang sesuai |
| Locale | Misalnya `en_US.UTF-8` | Installer menyiapkan locale yang dipilih |
| Swap | Zram jika opsi tersedia | Membantu guest saat RAM sempit tanpa membuat partisi tambahan |

Untuk disk layout, gunakan editor partisi manual dalam installer dan bentuk **dua partisi** di atas. Sisakan alignment awal sesuai saran editor, jangan membuat partisi tumpang tindih. Jika memilih layout otomatis, periksa bahwa hasilnya benar-benar dua partisi dengan mount point tersebut sebelum menyetujui.

Hasil yang menjadi acuan langkah berikutnya:

```text
/dev/vda1  FAT32  /boot  sekitar 1 GiB
/dev/vda2  ext4   /      sisa disk
```

Kalau installer menghasilkan layout berbeda, jangan memaksakan contoh mount tahap berikutnya. Sesuaikan berdasarkan `lsblk -f` dan ringkasan installer, atau berhenti untuk memeriksa bersama.

Sebelum menekan Install, baca lagi disk tujuan, filesystem, mount point, user sudo, dan bootloader. Jangan menyimpan password atau file credential installer ke Git.

### 12.4 Sesudah installer selesai

Jika ditawari chroot otomatis, pilih **No** untuk mengikuti jalur panduan ini. Kembali ke shell LIVE dan **jangan reboot dulu**.

Profile Minimal baru memasang fondasi sistem. Tahap 13 yang memasang aplikasi dan menerapkan desktop custom. Ini langkah manual yang disengaja, bukan klaim installer otomatis menyalin live ISO.

**Checkpoint:** installer melaporkan selesai, disk virtual berisi sistem, dan VM masih berjalan dari LIVE.

## 13. Terapkan desktop ke sistem terpasang

**Lingkungan: LIVE. Semua command TARGET diarahkan dengan mount path.**

### 13.1 Temukan mount root target

```bash
lsblk -f
findmnt -t ext4,vfat
```

Archinstall lazim memakai `/mnt/archinstall`. Jangan berasumsi `/mnt` adalah target jika root terpasang berada di path lain.

Jika `vda2` ter-mount di `/mnt/archinstall`, set:

```bash
target_root=/mnt/archinstall
```

Jika `vda2` sudah ter-mount di `/mnt`, set:

```bash
target_root=/mnt
```

**Hanya jika partisi target sudah tidak ter-mount sama sekali**, dan hasil `lsblk` sesuai layout dua partisi tahap 12, mount ulang:

```bash
target_root=/mnt
sudo mkdir -p "$target_root"
sudo mount /dev/vda2 "$target_root"
sudo mkdir -p "$target_root/boot"
sudo mount /dev/vda1 "$target_root/boot"
```

Jangan menjalankan mount ulang jika partisi sudah ter-mount di lokasi lain. Jangan mengganti path menjadi `/`.

Validasi sebelum meneruskan:

```bash
findmnt --mountpoint "$target_root" -no SOURCE,FSTYPE
findmnt --mountpoint "$target_root/boot" -no SOURCE,FSTYPE
test -f "$target_root/etc/arch-release"
sudo arch-chroot "$target_root" getent passwd tenyom
```

Harapan: root dari `/dev/vda2` bertipe ext4, `/boot` dari `/dev/vda1` bertipe vfat, dan user `tenyom` ada dengan home `/home/tenyom`. Jika berbeda, berhenti; jangan meneruskan command copy.

### 13.2 Pasang aplikasi yang sama

Gunakan Bash di LIVE:

```bash
mapfile -t desktop_packages < /usr/share/arch-sway/desktop-packages.txt
printf '%s\n' "${desktop_packages[@]}"
sudo arch-chroot "$target_root" pacman -Syu --needed "${desktop_packages[@]}"
```

- Daftar dibaca dari LIVE yang dibangun dari source manifest yang sama.
- `arch-chroot` menjalankan pacman di TARGET, bukan memperbarui LIVE.
- `--needed` melewati paket yang sudah terpasang pada versi yang dibutuhkan.
- `-Syu` menghindari partial upgrade target ketika mirror sudah lebih baru daripada paket hasil installer.

Internet diperlukan. LIVE memakai paket dari waktu build; TARGET mengambil versi tersedia saat instalasi. Daftar aplikasi dan config sama tidak berarti versinya selalu identik.

Jika update di TARGET mengubah kernel, pastikan `/boot` masih benar-benar ter-mount. Inilah alasan pemeriksaan mount sebelumnya wajib.

### 13.3 Salin konfigurasi desktop, bukan seluruh `/etc`

Set akun yang dibuat lewat installer:

```bash
target_user=tenyom
target_group="$(sudo arch-chroot "$target_root" id -gn "$target_user")"
sudo arch-chroot "$target_root" getent passwd "$target_user"
```

Jika lu memilih username lain, ubah variabel dan pastikan home-nya `/home/USERNAME` sebelum mengikuti command berikut. Jangan memakai `live` atau `root` sebagai akun permanen latihan ini.

Buat template untuk user berikutnya dan direktori config user sekarang:

```bash
sudo install -d -m 0755 "$target_root/etc/skel/.config"
sudo arch-chroot "$target_root" install -d -m 0755 \
    -o "$target_user" -g "$target_group" "/home/$target_user/.config"
```

Lalu salin tiga komponen yang memang milik desktop custom:

```bash
for component in sway i3status xdg-desktop-portal; do
    sudo cp -a "/etc/skel/.config/$component" "$target_root/etc/skel/.config/"
    sudo cp -a "/etc/skel/.config/$component" "$target_root/home/$target_user/.config/"
    sudo arch-chroot "$target_root" chown -R "$target_user:$target_group" \
        "/home/$target_user/.config/$component"
done
```

Alasannya:

- Template `/etc/skel` diperbarui agar user baru mendapat default desktop.
- User `tenyom` sudah dibuat sebelum config disalin, jadi home-nya harus diperbarui secara eksplisit.
- Hasil copy dari filesystem live bisa dimiliki root. `chown` mengembalikan ownership hanya pada folder custom yang disalin.
- `.config` induk juga dibuat dengan owner user, sehingga user dapat menambahkan konfigurasi lain.
- Tidak memakai `chown -R` pada seluruh `/home` atau seluruh sistem.

Jalankan pada akun baru latihan ini. Jika home target sudah memiliki config pribadi, bandingkan dan cadangkan dahulu; `cp -a` dapat mengganti file bernama sama.

Simpan manifest untuk catatan sistem terpasang:

```bash
sudo install -Dm644 /usr/share/arch-sway/desktop-packages.txt \
    "$target_root/usr/share/arch-sway/desktop-packages.txt"
```

Jangan menyalin `/home/live`, `/etc/passwd`, `/etc/shadow`, sudoers live, hook build, root autologin, atau seluruh `airootfs` ke TARGET. Isinya tidak cocok sebagai konfigurasi akun permanen.

### 13.4 Terapkan integrasi DNS dan service target

```bash
sudo install -Dm644 /etc/NetworkManager/conf.d/10-dns.conf \
    "$target_root/etc/NetworkManager/conf.d/10-dns.conf"
sudo arch-chroot "$target_root" ln -sfn /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
sudo systemctl --root "$target_root" enable NetworkManager.service systemd-resolved.service
sudo systemctl --root "$target_root" disable systemd-networkd.service systemd-networkd.socket systemd-networkd-wait-online.service
```

- `install -Dm644` membuat parent directory jika perlu dan menetapkan mode file konfigurasi.
- `ln` dijalankan di chroot, sehingga `/etc/resolv.conf` yang diganti adalah file TARGET.
- `systemctl --root` mengatur symlink enablement TARGET. Tidak mencoba menyalakan daemon di chroot.
- networkd dimatikan karena koneksi target dikelola NetworkManager.

Jangan menjalankan `systemctl start` dari dalam chroot untuk membuktikan service aktif. Bukti runtime diperiksa setelah boot TARGET.

Tidak perlu menyalin profil Wi-Fi live. Sambungkan jaringan lagi dari akun permanen setelah boot jika memakai hardware Wi-Fi fisik.

### 13.5 Pemeriksaan sebelum shutdown

```bash
sudo arch-chroot "$target_root" visudo -c
sudo arch-chroot "$target_root" id "$target_user"
sudo systemctl --root "$target_root" is-enabled NetworkManager.service systemd-resolved.service
sudo arch-chroot "$target_root" pacman -Q sway foot wmenu i3status wireplumber
sudo ls -ld "$target_root/home/$target_user/.config" "$target_root/home/$target_user/.config/sway"
sudo cat "$target_root/etc/fstab"
sudo ls "$target_root/boot/loader/entries/"
```

Pastikan user mendapat sudo dari pengaturan Archinstall; jangan mengatasi kegagalan dengan menyalin aturan live tanpa memahami hasil installer.

`fstab` harus mengacu filesystem target, umumnya menggunakan UUID. Boot entry dan kernel/initramfs harus tersedia di partisi boot. Jangan mengedit UUID atau menginstal ulang bootloader jika belum ada bukti masalah.

Konfigurasi live sengaja dipisah: TARGET tidak memerlukan `mkinitcpio-archiso` atau service keyring volatile khusus live. Jangan memaksakan seluruh paket ISO menjadi paket target.

**Checkpoint:** aplikasi terpasang di TARGET, config user dimiliki user yang benar, DNS konsisten, sudoers valid, dan partisi boot berisi file boot.

## 14. Boot tanpa ISO dan verifikasi

### 14.1 Matikan LIVE dengan benar

**Di LIVE:**

```bash
sudo poweroff
```

Tunggu VM mati sebelum mengubah command QEMU. Jangan menjalankan dua proses QEMU memakai file disk dan VARS yang sama.

### 14.2 Jalankan disk terpasang

**Di HOST, dari root proyek:**

```bash
qemu-system-x86_64 \
    -enable-kvm \
    -machine q35 \
    -cpu host \
    -smp 2 \
    -m 3072 \
    -drive if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/edk2/x64/OVMF_CODE.4m.fd \
    -drive if=pflash,format=raw,unit=1,file=build/vm-sway/OVMF_VARS.4m.fd \
    -drive file=build/vm-sway/system.qcow2,if=virtio,format=qcow2 \
    -boot order=c,menu=on \
    -device virtio-vga-gl \
    -display gtk,gl=on \
    -device virtio-net-pci,netdev=net0 \
    -netdev user,id=net0 \
    -audiodev pipewire,id=audio0 \
    -device ich9-intel-hda \
    -device hda-output,audiodev=audio0
```

Perbedaan penting: tidak ada `-cdrom`, dan urutan boot mengarah ke disk. Firmware VARS tetap file yang sama agar boot entry instalasi tetap tersedia.

### 14.3 Periksa sistem terpasang

**Di TERPASANG, login `tenyom` dengan password baru:**

```bash
whoami
hostname
findmnt /
findmnt /boot
sudo -v
systemctl is-active NetworkManager systemd-resolved
getent hosts archlinux.org
sway -C -c "$HOME/.config/sway/config"
sway
```

Di Foot, ulangi pemeriksaan `wpctl status`, shortcut, panel, dan audio dari tahap 11. Periksa bahwa account `live` tidak ada:

```bash
getent passwd live
```

Tidak ada output diharapkan. Sebaliknya, user permanen harus ada dan dapat memakai sudo dengan password barunya.

Saat ini menjalankan `sway` setelah login TTY adalah perilaku yang dirancang. Tidak adanya login grafis bukan kegagalan. Autostart dan greeter bisa dipelajari sesudah alur dasar terbukti.

**Checkpoint:** VM boot tanpa ISO, login permanen bekerja, desktop custom tampil, dan koneksi tetap berfungsi setelah reboot berikutnya.

## 15. Checksum dan USB

### 15.1 Buat checksum ISO

**Lingkungan: HOST.** Pilih satu ISO yang sudah lulus uji. Masuk `out` dan gunakan nama aktual:

```bash
cd /home/tenyom/SMT3/SO/UAS/arch-remaster/out
sha256sum GANTI_NAMA_ISO_HASIL_BUILD.iso > GANTI_NAMA_ISO_HASIL_BUILD.iso.sha256
sha256sum -c GANTI_NAMA_ISO_HASIL_BUILD.iso.sha256
```

Harapan: `OK`. File checksum memakai basename, sehingga dapat dipindahkan bersama ISO tanpa bergantung pada path home lu.

Checksum mendeteksi perubahan file. Ia tidak sendiri membuktikan siapa pembuat file atau apakah sumber unduhan dipercaya.

### 15.2 Tulis USB hanya setelah VM berhasil

> **Peringatan penghapusan data:** penulisan ISO menimpa isi USB tujuan, termasuk partition table. Salah memilih disk dapat menghapus OS atau data lain. Cabut disk eksternal lain bila memungkinkan. Cadangkan isi USB terlebih dahulu.

Di HOST, periksa sebelum dan sesudah memasang USB:

```bash
lsblk -dpno NAME,SIZE,MODEL,TRAN,TYPE
ls -l /dev/disk/by-id/usb-*
```

Pilih identitas disk USB **utuh**, bukan link `-part1`. Set variabel hanya setelah ukuran, model, dan identitas perangkat benar:

```bash
iso_path="/home/tenyom/SMT3/SO/UAS/arch-remaster/out/GANTI_NAMA_ISO_HASIL_BUILD.iso"
usb_disk="/dev/disk/by-id/usb-GANTI_IDENTITAS_DISK_USB"
readlink -f "$usb_disk"
test -f "$iso_path"
test -b "$usb_disk"
lsblk -o NAME,SIZE,MODEL,TRAN,TYPE,MOUNTPOINTS "$usb_disk"
```

Jika salah satu pemeriksaan gagal, berhenti. Pastikan device hasil resolusi bukan disk yang memuat `/`, `/home`, atau data lain yang ingin dipertahankan.

Unmount setiap partisi USB yang ter-mount menggunakan nama aktual dari `lsblk`. Contoh bentuk command, **bukan nama device yang harus disalin**:

```bash
sudo umount /dev/sdX1
```

Jangan memakai wildcard untuk unmount disk yang belum diverifikasi. Jika mount point sedang digunakan, tutup file manager/terminal yang membukanya; jangan langsung memakai force unmount.

Setelah yakin semua data USB boleh hilang, command penulisan adalah:

```bash
sudo dd if="$iso_path" of="$usb_disk" bs=4M status=progress conv=fsync
sync
```

- `if` adalah input ISO, `of` adalah disk USB yang ditimpa. Jangan tertukar.
- `bs=4M` menetapkan ukuran blok transfer.
- `status=progress` menampilkan kemajuan.
- `conv=fsync` meminta flush output sebelum selesai; `sync` memastikan penulisan yang masih tertunda diselesaikan.
- Tulis ke disk utuh, bukan partisi seperti `/dev/sdX1`.

Tidak perlu memformat FAT32 lalu menyalin file ISO sebagai file biasa untuk cara ini. ISO hybrid sudah membawa struktur boot sendiri.

Boot USB lewat boot menu perangkat. Panduan belum menyiapkan penandatanganan Secure Boot; jangan menganggap ISO custom otomatis dipercaya firmware. Pengujian pertama memakai mode tanpa Secure Boot, sesuai VM.

Jangan langsung menginstal ke SSD laptop setelah live USB berhasil. Uji keyboard, display, jaringan, audio, dan shutdown dahulu. Instalasi fisik memerlukan rencana disk serta backup tersendiri.

## 16. Troubleshooting

### 16.1 `target not found` saat build

**Kemungkinan:** ejaan salah, paket bukan dari repo profil, repository tidak aktif, atau database usang.

Di HOST:

```bash
pacman --config ./pacman.conf -Si GANTI_NAMA_PAKET
```

Periksa sumber paket. Jangan menambahkan `SigLevel = Never`. Jangan memakai daftar seluruh paket CachyOS sebagai daftar Arch tanpa audit.

### 16.2 Error mirror, DNS, TLS, atau signature

- Bedakan koneksi HOST saat build dengan koneksi LIVE saat instalasi.
- Periksa jam sistem, koneksi, mirror, dan pesan error lengkap.
- Update keyring melalui alur resmi/full update bila memang keyring usang.
- Jangan memakai `--overwrite '*'`, menghapus database, atau mematikan signature checking sebagai langkah pertama.

### 16.3 Akun `live` tidak ada atau password ditolak

Di HOST, cari log build yang benar:

```bash
grep -En 'Preparing the live user|useradd|chpasswd|error|failed' build/GANTI_BUILD_ID.log
```

Periksa urutan hook, marker cleanup, path script, paket `shadow`, dan apakah build memakai work directory baru. Pastikan ISO yang diboot adalah hasil terbaru.

Jangan menjalankan script pembentukan user di HOST untuk memperbaiki LIVE.

### 16.4 Sway tidak bisa mulai atau layar hitam

Di TTY LIVE sebagai user biasa:

```bash
sway -C -c "$HOME/.config/sway/config"
sway -d > "$HOME/sway-debug.log" 2>&1
```

Setelah sesi keluar atau gagal, baca:

```bash
tail -100 "$HOME/sway-debug.log"
journalctl -b -p warning --no-pager
```

Pisahkan masalah config, sesi login, dan renderer. Jangan langsung menambahkan banyak environment variable permanen.

Jika error menunjukkan EGL/virgl tidak tersedia, matikan VM. Pada command QEMU, ganti pasangan:

```text
-device virtio-vga-gl
-display gtk,gl=on
```

menjadi:

```text
-device virtio-vga
-display gtk
```

Boot ulang, lalu coba dari TTY user di dalam guest:

```bash
WLR_RENDERER=pixman sway
```

Ini percobaan software rendering khusus sesi itu, bukan konfigurasi ISO permanen. Lebih lambat dan tidak membuktikan akselerasi GPU bekerja. Jangan menambahkan `WLR_NO_HARDWARE_CURSORS`, `WLR_BACKENDS`, atau flag lain tanpa error yang mendukungnya.

### 16.5 Runtime directory kosong / error akses seat

- Login langsung lewat TTY sebagai `live` atau user permanen.
- Jangan mulai desktop dari `sudo`, `su`, SSH, atau shell root yang sekadar mengganti username.
- Periksa `loginctl session-status` dan `echo "$XDG_RUNTIME_DIR"`.
- Jangan membuat `/run/user/1000` manual atau mengubah permission device menjadi world-writable.

### 16.6 Terminal, launcher, atau panel tidak muncul

Di LIVE atau TERPASANG:

```bash
command -v foot wmenu-run i3status
pacman -Q sway foot wmenu i3status
```

Pastikan config menunjuk aplikasi yang terpasang. Menyalin config Hyprland atau i3 tidak otomatis menghasilkan config Sway yang benar.

Untuk i3status, jalankan `i3status` di terminal dan baca error; `Ctrl+C` menghentikannya. Output JSON yang terus muncul normal untuk format i3bar.

### 16.7 Internet ada tetapi DNS gagal

```bash
nmcli device status
ip route
readlink /etc/resolv.conf
resolvectl status
systemctl status NetworkManager systemd-resolved --no-pager
```

Periksa apakah networkd atau iwd diaktifkan lagi. Jangan menulis nameserver ke file acak sebelum mengetahui siapa pengelola DNS.

### 16.8 Audio tidak ada

Di terminal user dalam Sway:

```bash
wpctl status
systemctl --user status pipewire.socket pipewire-pulse.socket wireplumber.service --no-pager
aplay -l
```

Jika tidak ada sound card di VM, periksa perangkat audio QEMU. Jika card ada tetapi default sink salah/mute, perbaiki routing/volume. Jangan langsung menginstal PulseAudio berdampingan.

### 16.9 File chooser atau screen sharing gagal

```bash
systemctl --user show-environment | grep -E 'WAYLAND_DISPLAY|XDG_CURRENT_DESKTOP'
journalctl --user -b -u xdg-desktop-portal -u xdg-desktop-portal-wlr -u xdg-desktop-portal-gtk --no-pager
```

Periksa paket backend, `portals.conf`, dan `include /etc/sway/config.d/*`. Jika environment sesi baru diperbaiki, keluar dan login ulang sebelum menambah workaround. Pengujian screen sharing perlu aplikasi pemakai portal; status service saja belum membuktikannya.

### 16.10 Perubahan config tidak muncul

Tanyakan empat hal:

1. Apakah file source diedit pada profil yang benar?
2. Apakah build memakai work directory baru?
3. Apakah VM boot ISO terbaru?
4. Apakah config hanya diubah di `/etc/skel`, sementara home user sudah ada?

Perubahan di sesi live akan hilang setelah boot ulang kecuali diterapkan kembali ke source profil lalu dibuild.

### 16.11 Sistem terpasang kembali boot ke ISO atau masuk firmware

- Gunakan command tahap 14 tanpa `-cdrom`.
- Pastikan file disk dan VARS sama dengan saat instalasi.
- Jangan menyalin ulang VARS setelah installer membuat boot entry.
- Jika boot entry bermasalah, boot ISO UEFI lagi dan periksa mount root/boot, `/etc/fstab`, serta boot entry target.
- Jangan menjalankan `bootctl install` pada HOST sebagai percobaan memperbaiki guest.

### 16.12 VM terlalu berat atau build kehabisan ruang

- Jalankan build dan VM bergantian.
- Tutup browser dan aplikasi development yang tidak dipakai.
- Periksa `free -h`, `df -h .`, dan penggunaan `work`, `out`, serta disk qcow2.
- Jangan menaikkan RAM VM sampai host mulai swap terus-menerus.
- Jangan menghapus work directory ketika masih ada mount atau proses build aktif.

## 17. Tips kerja dan checklist akhir

### 17.1 Siklus perubahan yang mudah dipelajari

1. Ubah satu kelompok kecil, misalnya shortcut atau panel.
2. Catat alasan perubahan.
3. Validasi syntax yang tersedia.
4. Build dengan direktori kerja baru jika source ISO berubah.
5. Boot ISO yang tepat.
6. Catat hasil nyata, lalu lanjut ke perubahan berikutnya.

Jangan sekaligus mengganti kernel, bootloader, desktop, repository, kompresi, dan installer ketika sedang mencari satu error.

### 17.2 Kapan menambah aplikasi lain?

Setelah desktop minimal dan instalasi terpasang lulus, tambah aplikasi yang benar-benar dibutuhkan. Contoh berikutnya bisa browser, file manager, editor, screenshot tool, atau font pilihan.

Untuk aplikasi desktop bersama, lakukan dua hal: tambah ke manifest desktop dan tambah ke `packages.x86_64`. Setelah itu rebuild ISO dan terapkan instalasi paket ke TARGET/TERPASANG. Mengubah manifest saja tidak otomatis mengubah daftar paket yang dibaca Archiso.

Untuk shortcut baru, pastikan executable aplikasinya tersedia. Untuk aplikasi yang berjalan otomatis, bedakan `exec` saat awal sesi dengan `exec_always` yang juga berjalan saat reload. Jangan membuat proses ganda tanpa sengaja.

### 17.3 Git setelah perubahan diperiksa

```bash
git status --short
git diff --check
git diff --stat
```

File profil yang untracked tetap perlu dibaca langsung. Jangan memasukkan ISO, disk VM, log besar, credential, atau cache ke Git. Proyek sudah memiliki pola ignore untuk output umum; periksa hasilnya, jangan berasumsi.

Panduan ini tidak memerintahkan commit atau push. Lu bisa menentukan kapan membuat checkpoint Git setelah memahami perubahannya.

### 17.4 Checklist kelulusan

- [ ] Cadangan sebelum edit tersedia dan bisa dibaca.
- [ ] Paket boot releng tetap ada; tambahan Hyprland sudah diganti.
- [ ] Paket desktop tersedia di repository profil.
- [ ] Config dan hook lolos pemeriksaan syntax yang relevan.
- [ ] Akun live non-root terbentuk dan root autologin dihapus.
- [ ] NetworkManager aktif; networkd, iwd, dan SSH live tidak aktif.
- [ ] Build terbaru selesai dengan exit status `0`.
- [ ] Live ISO boot UEFI dan BIOS.
- [ ] Sway, terminal, launcher, panel, jaringan, DNS, dan audio bekerja di VM.
- [ ] Instalasi UEFI berhasil hanya pada disk virtual latihan.
- [ ] Sistem boot tanpa ISO dengan akun permanen.
- [ ] Config user terpasang dimiliki user yang benar; akun `live` tidak terbawa.
- [ ] Reboot kedua tetap berhasil.
- [ ] Checksum ISO tersimpan dan verifikasinya `OK`.
- [ ] Jika memakai USB, perangkat tujuan dan penghapusan datanya sudah dipastikan.

Boot BIOS pada checklist adalah pengujian **live ISO**. Instalasi ke disk dalam panduan ini diuji dengan UEFI; instalasi BIOS memerlukan rancangan bootloader/partisi berbeda dan belum dicakup.

## 18. Referensi dan batas verifikasi

Dokumen ditulis berdasarkan pemeriksaan proyek dan tool yang tersedia pada 1 Desember 2026. Proyek memakai profil releng di root, tambahan paket desktop lama, dan Archiso 92 pada host saat diperiksa.

Referensi utama untuk memeriksa opsi ketika versi berubah:

- Lokal: `/usr/share/doc/archiso/README.rst` dan `/usr/share/doc/archiso/README.profile.rst`.
- Lokal: `mkarchiso -h`, `run_archiso -h`, `man mkarchiso`.
- Di LIVE/TERPASANG: `man sway`, `man 5 sway`, `man i3status`, `man alpm-hooks`, dan `archinstall --help`.
- [Dokumentasi profil Archiso](https://github.com/archlinux/archiso/blob/master/docs/README.profile.rst).
- [Manual mkarchiso](https://man.archlinux.org/man/mkarchiso.1.en).
- [Manual Sway](https://man.archlinux.org/man/sway.1.en) dan [konfigurasi upstream](https://github.com/swaywm/sway/blob/master/config.in).
- [Portal wlroots](https://github.com/emersion/xdg-desktop-portal-wlr#running).
- [Manual Archinstall](https://man.archlinux.org/man/extra/archinstall/archinstall.1.en).
- [Dokumentasi VirtIO GPU QEMU](https://www.qemu.org/docs/master/system/devices/virtio/virtio-gpu.html).

Menyiapkan panduan bukan bukti ISO sudah bekerja. Build, boot VM, rendering Sway, audio, screen sharing, instalasi, dan boot hardware fisik perlu lu jalankan pada tahapnya. Dukungan hardware dan perubahan paket rolling release dapat memerlukan penyesuaian berdasarkan error nyata.

Hasil akhir baru disebut selesai setelah checklist runtime lulus, bukan setelah seluruh file konfigurasi selesai ditulis.
