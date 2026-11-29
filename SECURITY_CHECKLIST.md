# Security Checklist — Situs CBT Sekolah

> Ringkasan temuan pengujian manual (dilakukan oleh pemilik situs dari laptop) + rekomendasi untuk developer.
> Target saat pengujian: halaman login CodeIgniter-style (`POST /auth/cek_login`, AJAX, token CSRF) · Server: LiteSpeed · WAF aktif.

**Status notasi:** ✅ baik · ⚠️ perlu perbaikan · ❌ belum/belum bisa diverifikasi · ☐ rekomendasi tambahan

---

## A. Autentikasi & Sesi

- ✅ Session cookie `ci_session`: `Secure`, `HttpOnly`, `SameSite=Lax`.
- ⚠️ Cookie CSRF: `Secure` + `SameSite=Strict` tapi **tanpa `HttpOnly`** — jika memang cookie CSRF perlu dibaca JS, pertimbangkan pola double-submit dengan JS terbatas; kalau tidak, tambahkan `HttpOnly`.
- ✅ Respons login gagal tidak membocorkan detail ("Incorrect Login" / "no valid") — tidak ada perbedaan pesan username-vs-password.
- ⚠️ Tidak ada indikasi rate-limit/lockout terlihat dari sisi klien — konfirmasi di backend: batasi percobaan login (mis. 5×/menit per IP+username) dan catat ke audit log.
- ☐ Aktifkan reCAPTCHA/hidden challenge setelah N percobaan gagal.
- ☐ Log semua percobaan login (IP, user-agent, waktu) — mendukung proktor memantau kejadian "keluar aplikasi"/kecurangan.

## B. Injection (SQLi/XSS)

- ⚠️ **Tidak terbukti aman — hanya "belum ketemu".** Pola `'`, `'<b>`, dan 3 pola SQLi klasik ditolak dengan pesan normal tanpa error SQL, tetapi:
  - Query Builder/Active Record CodeIgniter dengan binding adalah pemicu utama — pastikan semua query manual (`$this->db->query()`) memakai **parameter binding**, bukan konkatenasi string.
  - Audit titik masuk lain: pencarian nilai, filter rapor, parameter `id=` di URL admin, dan **AJAX endpoint** (`/auth/cek_login` dan turunannya).
- ❌ XSS: uji semua sink output. Temuan awal menunjukkan sink `.html(data.failed)` di halaman login — **ganti ke `.text()`** (jQuery `.html()` mengeksekusi markup dari server; jika suatu saat `data.failed` memantulkan input, ini jadi XSS).
- ☐ Escape output di semua view (`htmlspecialchars` / `esc()` CI4) dan verifikasi header `Content-Type` respons AJAX.

## C. Header Keamanan (belum ada — tambahkan di server/LiteSpeed)

- ❌ `Strict-Transport-Security` (HSTS) — wajib jika sudah HTTPS.
- ❌ `Content-Security-Policy` — mulai dari `default-src 'self'`; izinkan CDN AdminLTE/jQuery secara eksplisit.
- ❌ `X-Frame-Options: DENY` (atau CSP `frame-ancestors 'none'`) — cegah clickjacking halaman login & soal.
- ❌ `X-Content-Type-Options: nosniff`.
- ☐ `Referrer-Policy: same-origin` dan `Permissions-Policy` minimal.

## D. Perangkat Keras & Klien (kaitan dengan APK RatuCBT)

- ⚠️ **Floating/overlay apps tidak terdeteksi** — deteksi berbasis `visibilitychange` hanya menyala saat tab tersembunyi; overlay melayang tidak mengubah visibility. Jika ini kebutuhan keamanan, deteksinya harus di sisi **APK/Android** (bukan web) — lihat `RATUCBT_ANALYSIS.md` (APK RatuCBT juga tidak memilikinya).
- ✅ Tab-switch/minimalkan aplikasi **terdeteksi** oleh web (`visibilitychange`) dan oleh APK (`OnAppPause`) → kejadian perlu dikirim ke server untuk ditampilkan ke proktor.
- ⚠️ Aplikasi Android RatuCBT memuat endpoint `http://192.168.7.9:2026` **tanpa TLS** — aktifkan HTTPS di server ujian LAN dan wajibkan TLS di APK (lihat laporan APK V-01).
- ☐ Server ujian LAN: matikan port layanan lain, sediakan sertifikat internal, dan pasang monitoring ARP/mitM.

## E. Infrastruktur

- ⚠️ Halaman `/assets/` yang muncul saat di-quote — kemungkinan `index.html` atau *honeypot/trap* developer. **Jangan diubah**; tanyakan maksudnya ke developer.
- ☐ Aktifkan logging WAF + review blokir yang terjadi saat pengujian (IP hotspot sempat terblokir — pastikan ada whitelist untuk lab uji internal).
- ☐ Cadangkan DB sebelum pengujian apa pun; jalankan pengujian invasif di **staging**, bukan produksi.

## F. SOP Pengujian (disepakati dengan pemilik situs)

1. Pengujian pasif/manual hanya pada halaman publik; semua uji aktif (SQLi/XSS/brute) **di staging atau akun uji**.
2. Jangan bypass WAF (VPN/Tor) — kalau IP terblokir itu memang perilaku yang diharapkan; laporkan ke developer untuk whitelist lab.
3. Semua temuan dicatat di file ini dan ditutup dengan verifikasi ulang setelah perbaikan.

---

*Tanggal terakhir diperbarui: 2026-11-29.*
