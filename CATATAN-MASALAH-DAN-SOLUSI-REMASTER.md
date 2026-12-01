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

Kedua, script startup shell ditambahkan pada `airootfs/etc/profile.d/99-live-sway.sh` untuk menjalankan Sway setelah login:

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

Konfigurasi autologin dan script peluncuran Sway telah ditambahkan ke profil ISO. Build dan boot sebelum perubahan telah berhasil. Pengujian ulang ISO setelah perubahan masih diperlukan untuk memastikan prompt login tidak muncul dan desktop Sway terbuka secara otomatis.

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

Aturan sudo tanpa password dan perintah penghapusan password telah diterapkan pada source profil. ISO belum dibangun ulang setelah perubahan ini maupun setelah penambahan autologin dan peluncuran otomatis Sway. Dengan demikian, perilaku login dan sudo pada ISO terbaru belum diuji.

## 6. Informasi untuk melengkapi laporan akhir

- Durasi build sebelum dan sesudah pengaturan cache khusus, jika tersedia, untuk menilai dampak perubahan terhadap waktu build.
- Teks keluaran yang menyatakan build berhasil pada percobaan dengan exit status `1`, jika masih tersedia.
- Hasil boot ISO setelah penambahan autologin dan script peluncuran Sway, termasuk apakah desktop terbuka tanpa login manual.
- Hasil pengujian akun `live` dan penggunaan sudo tanpa password setelah seluruh perubahan dibangun menjadi ISO baru.

## 7. Bukti pendukung

- [Konfigurasi pacman untuk build](pacman.conf).
- [Konfigurasi autologin tty1](airootfs/etc/systemd/system/getty@tty1.service.d/autologin.conf).
- [Script peluncuran otomatis Sway](airootfs/etc/profile.d/99-live-sway.sh).
- [Aturan sudo akun live](airootfs/etc/sudoers.d/10-live-wheel).
- [Script pembentukan akun live](airootfs/root/setup-live-user.sh).
- Log lokal `build/20261201-155304.log`. Nama file log memuat waktu 15.53, sedangkan isi log yang diperiksa mencatat percobaan pada pukul 17.00 dengan direktori kerja `work/percobaan3`.
