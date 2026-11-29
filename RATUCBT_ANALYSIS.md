# Laporan Analisis APK — RatuCBT Examb (ExamRatu)

> Analisis statis (tanpa emulasi) menggunakan androguard + ekstraksi string DEX.
> Tanggal: 2026-11-29 · File: `RatuCBT Examb.apk` (15.616.827 byte, sha256 `0f3673fa21ec058ee9e619da3aa7a9b48db95630fd9f00c7082e12139f3dc915`)

---

## 1. Identitas Aplikasi

| Properti | Nilai |
|---|---|
| Nama label | **RatuCBT Examb** |
| Package | `examratu.app.com` |
| versionName / versionCode | **2.4.1** / 4 |
| minSdk / targetSdk / compileSdk | **32 (Android 12L)** / 36 / 34 |
| Framework builder | **Kodular 2026.05.2** (creator `ekkywinata48`, project `5.71412723E17`) |
| Application class | `com.pairip.application.Application` (**Pairip protection**) |
| Distribusi | **Play Store build** — stamp `play.google.com`, Play App Signing (v2+v3), sertifikat Google berlaku 2026-08-20 → 2056 |
| Proteksi integritas | Pairip `licensecheck` + `com.android.vending.CHECK_LICENSE` |

**Kesimpulan provenance:** ini APK resmi dari Play Store (bukan build hasil repack). Aplikasi dibuat dengan Kodular (drag-and-drop builder) oleh vendor RatuCBT/ExamRatu — kode bisnis ada di blok Kodular yang terkompilasi ke `classes.dex`.

## 2. Komponen (Manifest)

- **Activities (semua layar utama `exported=true`):**
  - `io.kodular.ekkywinata48.ExamRatu.Screen1` (LAUNCHER)
  - `io.kodular.ekkywinata48.ExamRatu.MENU`
  - `io.kodular.ekkywinata48.ExamRatu.WEBVIEW`
  - `com.pairip.licensecheck.LicenseActivity` (exported=false)
- **Services / Receivers: 0** — tidak ada proses latar belakang pemantau.
- **Provider:** `androidx.core.content.FileProvider` (exported=false — aman).
- Atribut penting: `resizeableActivity=false`, `supportsPictureInPicture=false`, `usesCleartextTraffic=true`, `networkSecurityConfig` (cleartext diizinkan global), `requestLegacyExternalStorage=true`.
- **Permissions:** INTERNET, ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE, VIBRATE, READ_EXTERNAL_STORAGE, WRITE_EXTERNAL_STORAGE (≤SDK29), **READ_PHONE_STATE**, CHECK_LICENSE. Tidak ada permission berbahaya lain (kamera/lokasi/mikrofon tidak diminta).

## 3. Endpoint & Data Ter-hardcode (DEX strings)

| Nilai | Keterangan |
|---|---|
| `http://192.168.7.9:2026` | **Server ujian di-jaringan-LAN sekolah, protokol HTTP tanpa TLS** (port 2026) |
| `https://docs.google.com/spreadsheets/d/10KZHWT-owsRevKE8O70t3dKcrRgIVRHB_44BkMfFgEc/export?format=csv&gid=1428040935` | Google Sheets CSV — kemungkinan konfigurasi/data aplikasi yang diambil remote |
| `Aplikasi Ujian SMK RATU`, `ExambroRATU`, `Exambro`, `@2026 RatuCBT v2.4.1` | Nama internal & footer aplikasi |
| `Keluar Aplikasi`, `Notif_exitApp` | Dialog/notifikasi keluar aplikasi |
| `wrong-answer-126515.mp3` (asset) | Suara jawaban salah / feedback |

## 4. Model Anti-Curang (Jawaban Pertanyaan Inti)

String aturan ujian yang tampil di aplikasi (verbatim dari DEX):

> *"Layar tidak boleh mati / Terkunci — Tidak boleh membuka aplikasi lain — Tidak ada Splitscreen — Jika Menyalahi ketentuan, **Layar akan menutup otomatis dan Akun ujian terkunci** — Jika Layar Tertutup akan di arahkan ke proktor untuk minta RESET Masuk aplikasi."*

Mekanisme yang benar-benar ada di APK:

| Mekanisme | Ada? | Bukti |
|---|---|---|
| Layar tetap menyala (keep screen on) | ✅ | string `keepScreenOn`, `setShowWhenLocked` |
| Deteksi keluar/resume aplikasi | ✅ | blok Kodular `WEBVIEW$OnAppPause`, `OnAppResume` |
| Handle tombol back | ✅ | `WEBVIEW$BackPressed`, `MENU$BackPressed` |
| Blokir splitscreen/PiP | ✅ (manifest) | `resizeableActivity=false`, `supportsPictureInPicture=false` |
| **Screenshot/screen-capture blocker (FLAG_SECURE)** | ❌ | tidak ada di DEX |
| **Screen pinning / lock task (startLockTask)** | ❌ | tidak ada |
| **Deteksi overlay/floating apps (SYSTEM_ALERT_WINDOW/canDrawOverlays)** | ❌ | tidak ada |
| Deteksi app-switch via getRunningTasks/UsageStats | ❌ | tidak ada (permission UsageStats juga tidak diminta) |
| Service pemantau latar belakang | ❌ | 0 service |

**Konsekuensi praktis:**
1. **Keluar aplikasi (Home/pindah app) → terdeteksi** lewat `OnAppPause` (dan di sisi web lewat `visibilitychange`), dengan penanganan berupa tutup-otomatis + akun dikunci oleh **server/proktor** — bukan oleh APK itu sendiri.
2. **Floating/overlay app (kalkulator melayang, asisten AI overlay) → TIDAK terdeteksi** — activity tetap resumed dan `OnAppPause`/`visibilitychange` tidak terpicu.
3. **Screenshot & perekaman layar → bebas**, karena tidak ada `FLAG_SECURE`.
4. Splitscreen dengan aplikasi ini sebagian besar terhalang oleh manifest, tetapi **multi-window mode detection tidak dipakai secara aktif** (hanya handler bawaan runtime).
5. Kekuncian akun berada di **server (peran proktor me-reset)** — kepatuhan siswa tetap bergantung pada server, bukan pada keamanan APK.

## 5. Temuan Keamanan (Vulnerability Report)

| # | Temuan | Severity | Detail |
|---|---|---|---|
| V-01 | **Traffic ujian plaintext HTTP ke server LAN** (`http://192.168.7.9:2026`, `cleartextTrafficPermitted=true` global) | **Medium** | Kredensial login & soal ujian dapat disadap dalam jaringan sekolah (mitM/ARP spoofing/monitoring port). Tidak ada TLS, tidak ada certificate pinning. |
| V-02 | **Tidak ada penghalang screenshot/rekaman** (tanpa FLAG_SECURE) | **Medium (integritas ujian)** | Soal bisa difoto/direkam layar tanpa terdeteksi oleh APK. |
| V-03 | **Tidak ada deteksi overlay/floating apps** | **Medium (integritas ujian)** | Overlay asisten AI/kalkulator melayang tidak memicu OnAppPause/visibilitychange — lolos dari deteksi app maupun web. |
| V-04 | **Semua activity utama `exported=true`** | Low | Aplikasi lain bisa langsung meluncurkan `MENU`/`WEBVIEW`/`Screen1` melewati alur normal (efek terbatas karena state login di server). Standar default Kodular. |
| V-05 | **Konfigurasi remote via Google Sheets publik + endpoint hardcoded** | Low | Sheet CSV & IP server tertaar-hardcode; jika sheet publik, isi bisa dilihat/diubah siapa pun yang punya link. Perlu audit siapa yang bisa mengedit sheet `10KZHWT-…`. |
| V-06 | **READ_PHONE_STATE tanpa alasan jelas** | Low | Permission IMEI/nomor telepon sering dipakai device-fingerprinting; harus dijustifikasi (kebijakan Play juga menuntut). |
| V-07 | **CSRF cookie tanpa HttpOnly + JS public tua di sisi web** (AdminLTE 3.0.5, jQuery 3.4.1, Bootstrap 4.4.1) | Low–Medium | jQuery <3.5.0 punya CVE XSS (`CVE-2020-11022/11023`); perlu pemutakhiran di sisi server web (bukan bagian APK). |
| V-08 | **Pairip + Play App Signing** | Positif (anti-tamper) | Repack/signing ulang akan gagal check lisensi — mempersulit distribusi versi modifikasi, tapi juga berarti **pembaruan keamanan hanya lewat vendor**. |

## 6. Rekomendasi

**Untuk vendor RatuCBT (pengembang aplikasi):**
1. Aktifkan TLS pada server ujian (mis. reverse proxy dengan sertifikat internal) + `cleartextTrafficPermitted=false` pada rilis berikutnya.
2. Tambahkan `FLAG_SECURE` pada layar ujian (blokir screenshot) dan deteksi `onMultiWindowModeChanged`.
3. Ganti mekanisme konfigurasi dari Google Sheets publik ke endpoint ter-autentikasi; audit akses sheet yang sekarang.
4. Tinjau ulang kebutuhan `READ_PHONE_STATE`.
5. Upgrade jQuery ≥3.5.1 dan Bootstrap di sisi web sekolah.

**Untuk sekolah (penyelenggara ujian):**
1. Penegakan integritas yang ada (deteksi keluar app, kekuncian akun) berada di **server** — pastikan proktor punya dashboard kejadian "keluar aplikasi" dan audit log login/ujian.
2. Berhubungan langsung dengan vendor untuk kebutuhan "Mode Tes/uji coba" — jangan memodifikasi APK Play Store.

## 7. Feasibility Varian "Mode Tes" (CBTABM2-Style) — TIDAK DAPAT DILANJUTKAN

Tiga alasan berlapis:

1. **Teknis (blocker keras):** lingkungan kerja tidak punya Java/apktool, dan APK ini **Play-signed + Pairip license check** — build repack akan ditolak `LicenseActivity` saat berjalan dan gagal verifikasi signature.
2. **Hukum/kebijakan:** APK milik pihak ketiga (vendor RatuCBT, ditandatangani Google Play App Signing). Memodifikasi dan mendistribusikannya melanggar ketentuan Play Store & hak cipta vendor.
3. **Teknis-substansi:** hampir **tidak ada mekanisme anti-curang native untuk "dimatikan"** di APK ini (tanpa lock task, tanpa overlay-block). Deteksi keluar aplikasi ada di logika blok Kodular (`OnAppPause`) yang sumber proyeknya tidak tersedia, dan kekuncian akun ditegakkan server. Varian "Mode Tes" ala CBTABM2 tidak akan mengubah perilaku aplikasi ini.

**Jalan yang benar:** minta vendor RatuCBT membuat build "Mode Tes" resmi (mereka tinggal menonaktifkan blok `OnAppPause` dan aturan tutup-otomatis di proyek Kodular mereka), atau gunakan akun uji/proyek uji di server.

---

*Lampiran: hasil scan tersimpan di `ratucbt_analysis.txt`; skrip analisis `analyze_ratucbt.py`.*
