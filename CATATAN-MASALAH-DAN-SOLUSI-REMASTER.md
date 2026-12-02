# Catatan Masalah dan Penyelesaian Remastering Arch Linux

Pembuatan ISO Arch Linux untuk tugas UAS Sistem Operasi mencakup penyiapan direktori build, konfigurasi repository, pengelolaan cache paket, serta pengaturan sesi desktop live. Dalam pelaksanaannya, ditemukan kendala pada durasi build, akses mirror, penggunaan ulang direktori kerja, dan alur masuk ke desktop setelah boot. Catatan ini menguraikan kondisi awal, kendala, tindakan penyelesaian, serta hasil setiap percobaan sebagai bahan pembahasan laporan UAS.

## 1. Durasi build yang lama dan pengaturan cache paket

### Kondisi awal

Lingkungan build disiapkan dengan memisahkan direktori berdasarkan fungsinya. Direktori `work` digunakan untuk filesystem kerja, `out` untuk hasil ISO, dan `build` untuk log. Lokasi direktori kerja ditetapkan melalui opsi `-w` pada perintah `mkarchiso`.

Pada konfigurasi awal, direktori cache paket belum ditetapkan secara eksplisit melalui `CacheDir` pada `pacman.conf`. Pengaturan direktori kerja dan cache paket merupakan dua pengaturan yang berbeda.

### Masalah yang dialami

Proses build membutuhkan waktu yang dinilai terlalu lama. Pada percobaan tersebut, teramati penggunaan direktori `/tmp` pada sistem host. Sebagai upaya perbaikan, lokasi cache paket ditetapkan secara eksplisit di dalam proyek agar penyimpanannya lebih mudah dikelola.

Hubungan antara penggunaan `/tmp` dan lamanya build belum dapat dipastikan karena belum dilakukan pengukuran durasi sebelum dan sesudah perubahan.

### Tindakan penyelesaian

Direktori `.cache/pacman/pkg/` disiapkan di dalam proyek, kemudian lokasi cache paket ditetapkan pada bagian `[options]` dalam `pacman.conf`:

```ini
CacheDir = /home/tenyom/SMT3/SO/UAS/arch-remaster/.cache/pacman/pkg/
```

Pengaturan ini menentukan lokasi cache paket yang digunakan saat build. Pengaturan tersebut tidak berarti seluruh penggunaan `/tmp` oleh proses build ikut dipindahkan.

### Hasil yang tercatat

Log `build/20261201-155304.log` memuat konfirmasi penggunaan direktori cache tersebut:

```text
[mkarchiso] INFO: Using pacman CacheDir: /home/tenyom/SMT3/SO/UAS/arch-remaster/.cache/pacman/pkg/
```

Konfirmasi tersebut membuktikan bahwa lokasi cache khusus telah digunakan. Peningkatan kecepatan build belum dapat disimpulkan karena durasi sebelum dan sesudah perubahan belum dicatat.

## 2. Kegagalan build akibat mirror bermasalah

### Kondisi awal

Pada konfigurasi awal, repository mengambil daftar mirror dari sistem host melalui baris berikut:

```ini
Include = /etc/pacman.d/mirrorlist
```

Dengan pengaturan tersebut, pengambilan paket saat build bergantung pada mirror yang tercantum dalam daftar tersebut.

### Masalah yang dialami

Proses build menampilkan indikasi keberhasilan, tetapi pemeriksaan exit status menghasilkan nilai `1`. Perbedaan tersebut menimbulkan kesan bahwa pembuatan ISO telah selesai, meskipun status keluar menunjukkan kegagalan.

Kendala mirror menjadi dugaan penyebab kegagalan yang ditangani pada percobaan ini. Namun, exit status `1` saja belum cukup untuk menentukan penyebabnya. Keluaran lengkap proses build diperlukan untuk memastikan sumber indikasi keberhasilan dan hubungannya dengan masalah mirror.

Perintah build menggunakan `set -o pipefail` agar kegagalan dalam pipeline tetap terdeteksi meskipun log disalurkan melalui `tee`. Exit status diperiksa segera setelah pipeline selesai. Nilai `1` menunjukkan bahwa proses belum berhasil, sehingga keluaran yang tampak menyatakan keberhasilan tidak dapat dijadikan satu-satunya acuan.

### Tindakan penyelesaian

Referensi ke daftar mirror host pada repository `core`, `extra`, dan `multilib` diganti dengan alamat server yang ditetapkan langsung pada `pacman.conf`:

```ini
[core]
Server = https://fastly.mirror.pkgbuild.com/$repo/os/$arch

[extra]
Server = https://fastly.mirror.pkgbuild.com/$repo/os/$arch

[multilib]
Server = https://fastly.mirror.pkgbuild.com/$repo/os/$arch
```

Pendekatan ini membuat pemilihan mirror untuk ketiga repository tersebut tidak lagi mengikuti `/etc/pacman.d/mirrorlist` milik host. Verifikasi signature paket tetap dipertahankan melalui pengaturan `SigLevel = Required DatabaseOptional`.

### Hasil yang tercatat

Alamat server langsung telah diterapkan pada `pacman.conf`. Setelah perubahan tersebut, build dijalankan kembali, tetapi proses masih gagal saat menggunakan direktori kerja yang sama dengan percobaan sebelumnya. Penanganan dilanjutkan dengan mengganti direktori kerja sebagaimana dijelaskan pada bagian 3.

Log awal percobaan dengan direktori kerja `work/percobaan3` mencatat proses hingga tahap `Retrieving packages...`. Pada perkembangan berikutnya, build berhasil diselesaikan dan ISO dapat di-boot. Kendala berikutnya muncul pada alur login sesi live sebagaimana dijelaskan pada bagian 4.

## 3. Kegagalan build ulang saat menggunakan direktori kerja sebelumnya

### Kondisi awal

Setelah alamat mirror ditetapkan langsung pada `pacman.conf`, build dijalankan kembali dengan direktori kerja yang sama. Direktori tersebut masih menyimpan keadaan proses dari percobaan sebelumnya.

### Masalah yang dialami

Build tetap gagal setelah penggantian mirror saat masih diarahkan ke direktori kerja percobaan sebelumnya.

Archiso menyimpan penanda tahap yang telah selesai pada direktori kerja. Penggunaan ulang direktori tersebut setelah perubahan profil berisiko membuat sebagian tahap tidak dijalankan kembali. Untuk menghindari penggunaan keadaan build sebelumnya, dipilih direktori kerja baru. Tahap spesifik yang menyebabkan kegagalan pada percobaan ini belum dipastikan melalui log.

### Tindakan penyelesaian

Direktori kerja diganti dengan direktori baru melalui opsi `-w` pada perintah `mkarchiso`. Tindakan ini memisahkan proses build berikutnya dari keadaan dan penanda tahap percobaan sebelumnya.

Direktori kerja tersebut berbeda fungsinya dari cache paket pada bagian 1. Penggantian direktori kerja tidak mengharuskan penggantian lokasi cache paket yang telah ditetapkan.

### Hasil yang tercatat

Setelah direktori kerja diganti dan proses build dilanjutkan, ISO berhasil dibuat dan dapat di-boot. Keberhasilan boot membuktikan bahwa pengujian dapat dilanjutkan ke sesi live, tetapi belum mencakup verifikasi seluruh fungsi desktop.

## 4. Permintaan login manual setelah boot ISO

### Kondisi awal

ISO hasil build berhasil di-boot, tetapi sistem masih menampilkan prompt login pada terminal virtual. Sesi live belum dikonfigurasi untuk masuk secara otomatis sebagai akun `live` dan langsung menjalankan Sway.

### Masalah yang dialami

Pengguna harus melakukan login secara manual sebelum masuk ke desktop. Perilaku tersebut tidak sesuai dengan alur sesi live yang diinginkan, yaitu menampilkan desktop Sway secara otomatis setelah boot. Kondisi ini merupakan kebutuhan penyesuaian alur masuk, bukan kegagalan boot ISO.

### Tindakan penyelesaian

Penyesuaian dilakukan pada dua bagian. Pertama, autologin akun `live` diaktifkan khusus pada `tty1` melalui file `airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf`:

```ini
[Service]
ExecStart=
ExecStart=-/usr/bin/agetty --noreset --noclear --autologin live - ${TERM}
```

Baris `ExecStart=` mengosongkan perintah bawaan service sebelum diganti dengan pemanggilan `agetty` yang menggunakan opsi `--autologin live`. Dengan pengaturan tersebut, login pada `tty1` diarahkan ke akun `live` tanpa meminta kredensial secara manual.

Kedua, script startup shell ditambahkan pada `airootfs/etc/profile.d/zz-live-sway.sh` untuk menjalankan Sway setelah login:

```sh
if [ "$(id -un)" = "live" ] &&
   [ "$(tty)" = "/dev/tty1" ] &&
   [ -z "${WAYLAND_DISPLAY:-}" ]; then
    exec sway
fi
```

Script membatasi peluncuran otomatis pada akun `live` yang masuk melalui `/dev/tty1` dan belum memiliki variabel `WAYLAND_DISPLAY`. Perintah `exec sway` menggantikan proses shell dengan Sway. Peluncuran otomatis ini diatur melalui startup shell, bukan melalui file konfigurasi internal Sway.

Autologin ditujukan untuk lingkungan live ISO. Pengaturan tersebut memberikan akses langsung ke akun `live` bagi pihak yang dapat menggunakan konsol `tty1`.

### Hasil yang tercatat

Setelah seluruh perubahan diterapkan dan ISO dibangun ulang, pengujian boot menunjukkan alur masuk berjalan sesuai harapan. Sistem masuk secara otomatis sebagai akun `live` pada `tty1` dan membuka desktop Sway tanpa login manual.

## 5. Penyesuaian password dan hak sudo akun live sebelum rebuild

### Kondisi awal

Setelah konfigurasi autologin dan peluncuran otomatis Sway ditambahkan, ISO belum dibangun ulang. Pada peninjauan konfigurasi akun, ditemukan bahwa akun `live` masih memiliki password dan penggunaan `sudo` masih memerlukan autentikasi password.

### Masalah yang diidentifikasi

Alur tersebut dinilai kurang praktis untuk lingkungan live yang ditujukan agar dapat langsung digunakan. Autologin hanya mengatur proses masuk pada konsol dan tidak secara otomatis menghilangkan permintaan password saat menjalankan `sudo`. Karena itu, pengaturan hak sudo dan password akun ditinjau secara terpisah sebelum rebuild.

### Tindakan penyelesaian

Pertama, aturan pada `airootfs/etc/sudoers.d/10-live-wheel` diubah menjadi:

```sudoers
live ALL=(ALL:ALL) NOPASSWD: ALL
```

Aturan tersebut memberikan izin kepada akun `live` untuk menjalankan seluruh perintah melalui `sudo` sebagai user dan grup mana pun tanpa memasukkan password.

Kedua, pengaturan password pada script `airootfs/root/setup-live-user.sh` diganti dengan:

```sh
passwd --delete live
```

Perintah tersebut menghapus password akun `live`, bukan menghapus akunnya. Perubahan ini terpisah dari aturan `NOPASSWD`: penghapusan password akun bukan syarat agar `sudo` dapat berjalan tanpa password. Script tetap mempertahankan penguncian password akun `root` melalui `passwd --lock root`.

Pengaturan ini ditujukan untuk lingkungan live ISO. Akses ke akun `live` memberikan kemampuan menjalankan perintah dengan hak administratif tanpa autentikasi tambahan. Perilaku login akun dengan password kosong tetap bergantung pada kebijakan autentikasi layanan yang digunakan.

### Hasil yang tercatat

ISO telah dibangun ulang setelah penerapan aturan sudo tanpa password, penghapusan password akun `live`, autologin, dan peluncuran otomatis Sway. Pengujian sesi live menunjukkan hasil sesuai harapan: desktop terbuka secara otomatis dan akun `live` dapat menggunakan `sudo` tanpa memasukkan password.

## 6. Penyesuaian identitas sistem pada tampilan awal boot

### Kondisi awal

Pada tampilan awal boot, sistem masih menampilkan pesan sambutan dengan nama Arch Linux. Identitas tersebut belum menggunakan nama hasil remaster, yaitu `uas-so`.

### Tindakan penyelesaian

File `airootfs/etc/os-release` ditambahkan pada profil ISO untuk menetapkan identitas sistem. Nilai nama sistem diatur sebagai berikut:

```ini
NAME="uas-so"
PRETTY_NAME="uas-so"
ID=arch
```

Nilai `NAME` dan `PRETTY_NAME` diubah untuk menampilkan nama hasil remaster, sedangkan `ID=arch` dipertahankan sebagai identitas distribusi dasar. File tersebut ditujukan menjadi `/etc/os-release` pada sistem live sehingga komponen yang membaca identitas sistem dapat menggunakan nama baru.

### Hasil yang tercatat

File identitas sistem telah ditambahkan ke source profil. Perubahan nama pada pesan sambutan boot masih perlu dikonfirmasi melalui pengujian ISO hasil rebuild terbaru.

## 7. Penyesuaian urutan inisialisasi locale sebelum Sway

### Masalah yang diidentifikasi

Script peluncuran otomatis Sway semula bernama `99-live-sway.sh` dan berada di `/etc/profile.d/`. Urutan pemrosesan script membuat peluncuran Sway terjadi sebelum inisialisasi locale. Karena script menggunakan `exec sway`, proses shell langsung digantikan oleh Sway sehingga script profil setelahnya tidak sempat dijalankan oleh shell tersebut.

### Tindakan penyelesaian

File `airootfs/etc/profile.d/99-live-sway.sh` diganti namanya menjadi `airootfs/etc/profile.d/zz-live-sway.sh`. Penamaan baru menempatkan script Sway setelah script locale dalam urutan pemrosesan file profil. Dengan demikian, pengaturan locale dapat diterapkan sebelum shell menjalankan `exec sway`.

Isi script peluncuran Sway tetap dipertahankan. Perubahan hanya dilakukan pada nama file untuk menyesuaikan urutan inisialisasi sesi.

### Hasil yang tercatat

Penggantian nama file telah diterapkan pada source profil. Pengujian sesi live setelah rebuild masih diperlukan untuk memastikan Sway menerima pengaturan locale yang diharapkan.

## 8. Terminal tidak terbuka otomatis saat Sway dimulai

Sway semula dianggap gagal berjalan karena terminal tidak muncul. Setelah diperiksa, sesi Sway sebenarnya sudah aktif, tetapi belum memiliki perintah untuk membuka terminal secara otomatis.

Penyelesaiannya adalah menambahkan baris berikut pada `airootfs/etc/skel/.config/sway/config`:

```conf
exec foot
```

Perintah tersebut membuka Foot saat sesi dimulai. Penggunaan `exec`, bukan `exec_always`, mencegah terminal dibuka kembali setiap konfigurasi di-reload. Konfigurasi dalam `/etc/skel` digunakan sebagai template home akun baru saat build.

## 9. Clipboard antara VM dan host belum terhubung

Menyalin teks dari Foot menggunakan `Ctrl+Shift+C` belum membuat clipboard tersedia pada host. Integrasi clipboard memerlukan dukungan dari perangkat virtual dan sesi desktop guest.

Penanganan yang dibahas mencakup display SPICE, channel `spicevmc` bernama `com.redhat.spice.0`, serta pemasangan `spice-vdagent` dan pengaktifan agent di guest. Kendala yang tersisa adalah perbedaan dukungan clipboard sesi X11 pada agent dengan sesi Sway dan Foot yang menggunakan Wayland.

**Status:** masih dalam tahap troubleshooting. Penghubung clipboard Wayland–X11 belum dibuat dalam proyek, dan keberhasilan copy-paste antara VM dan host belum dikonfirmasi.

## 10. Pengambilan file preset dari VM tanpa clipboard

Untuk memindahkan preset Archinstall ke host, file `user_configuration.json` disalin dari `/home/live/archinstall-preset/` ke direktori khusus `/tmp/share-preset/`. File credentials tidak disertakan. Direktori tersebut kemudian dilayani melalui server HTTP di VM:

```sh
python -m http.server 8000 --directory /tmp/share-preset
```

Alamat IPv4 VM diperiksa menggunakan `ip -4 -br addr` karena perintah `hostname` tidak tersedia. File diakses dari browser host melalui `http://IP_VM:8000/user_configuration.json`, dengan `IP_VM` diganti alamat aktual.

Saat muncul HTTP 404, nama file dan isi direktori yang dilayani diperiksa kembali. Transfer akhirnya berhasil setelah server dijalankan menggunakan `sudo`. Port 8000 tidak memerlukan hak root; penyebab perlunya `sudo` belum dipastikan karena permission file dan direktori belum diperiksa. Langkah transfer ini tidak mengubah source proyek.

## 11. Penambahan dialog pilihan sesi live atau instalasi

Untuk mempermudah akses installer dari desktop, dibuat launcher Bash `airootfs/usr/local/bin/arch-sway-welcome` menggunakan Zenity. Dialog menyediakan tombol **Coba live** dan **Buka installer**, serta hanya dijalankan untuk akun `live` dalam lingkungan Archiso.

Memilih Coba live atau menutup dialog mempertahankan sesi desktop. Buka installer memeriksa keterbacaan preset dan plugin, kemudian menjalankan Archinstall dalam Foot. Opsi `--hold` mempertahankan terminal setelah proses selesai agar hasil atau error dapat dibaca. Pengguna tetap menentukan akun, disk tujuan, dan konfirmasi instalasi melalui TUI Archinstall.

Integrasinya mencakup penambahan paket `zenity` ke `packages.x86_64`, permission executable `0:0:755` untuk launcher pada `profiledef.sh`, dan pemanggilan otomatis melalui konfigurasi Sway:

```conf
exec arch-sway-welcome
```

Preset dibundel pada `/usr/share/arch-sway/archinstall.json` sebagai konfigurasi awal installer. Implementasi tersedia pada source; hasil pengujian dialog pada ISO belum dikonfirmasi dalam catatan ini.

## 12. Penerapan konfigurasi desktop ke sistem hasil instalasi

Penggunaan preset melalui `--config` belum otomatis memindahkan konfigurasi desktop custom dari ISO ke sistem tujuan. Penyelesaiannya menggunakan plugin `airootfs/usr/share/arch-sway/installer-plugin.py` yang dimuat oleh launcher:

```sh
sudo archinstall \
  --config /usr/share/arch-sway/archinstall.json \
  --plugin /usr/share/arch-sway/installer-plugin.py
```

Integrasi disusun untuk Archinstall 4.5. Hook `on_install` mengisi `/etc/skel` sistem tujuan sebelum akun dibuat menggunakan `useradd -m`, sehingga konfigurasi dapat diterapkan tanpa menetapkan nama akun dalam kode.

Plugin memvalidasi target instalasi, menolak root `/` serta path konfigurasi yang tidak aman, dan memasang paket dari manifest `desktop-packages.txt`. Konfigurasi Sway, i3status, dan portal desktop disalin ke template home target. Pemanggilan `exec arch-sway-welcome` dihapus dari konfigurasi target karena dialog tersebut khusus sesi live; pemanggilan Foot dipertahankan.

Akun live, password, aturan sudo tanpa password, dan autologin tidak ikut disalin. Implementasi plugin tersedia pada source, tetapi keberhasilan penerapan konfigurasi pada sistem hasil instalasi masih perlu dikonfirmasi melalui pengujian instalasi.

## 13. Informasi untuk melengkapi laporan akhir

- Durasi build sebelum dan sesudah pengaturan cache khusus, jika tersedia, untuk menilai dampak perubahan terhadap waktu build.
- Teks keluaran yang menyatakan build berhasil pada percobaan dengan exit status `1`, jika masih tersedia.
- Tampilan pesan sambutan boot setelah penambahan identitas `uas-so` pada `os-release`.
- Hasil pemeriksaan locale pada sesi Sway setelah penggantian nama script startup.
- Hasil integrasi clipboard VM dan host jika troubleshooting dilanjutkan.
- Hasil pengujian dialog welcome dan penerapan konfigurasi desktop pada sistem hasil instalasi.

## 14. Bukti pendukung

- [Konfigurasi pacman untuk build](pacman.conf).
- [Konfigurasi autologin tty1](airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf).
- [Script peluncuran otomatis Sway](airootfs/etc/profile.d/zz-live-sway.sh).
- [Aturan sudo akun live](airootfs/etc/sudoers.d/10-live-wheel).
- [Script pembentukan akun live](airootfs/root/setup-live-user.sh).
- [Identitas sistem hasil remaster](airootfs/etc/os-release).
- [Konfigurasi Sway](airootfs/etc/skel/.config/sway/config).
- [Launcher pilihan live atau instalasi](airootfs/usr/local/bin/arch-sway-welcome).
- [Plugin integrasi desktop](airootfs/usr/share/arch-sway/installer-plugin.py).
- [Preset Archinstall](airootfs/usr/share/arch-sway/archinstall.json).
- Log lokal `build/20261201-155304.log`. Nama file log memuat waktu 15.53, sedangkan isi log yang diperiksa mencatat percobaan pada pukul 17.00 dengan direktori kerja `work/percobaan3`.
