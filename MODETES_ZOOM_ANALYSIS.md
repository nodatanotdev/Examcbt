# Analisis: Tombol Zoom Web Mati di CBTABM2_ModeTes (vs CBTABM2 Asli)

> Bedah statis instrumen-level (DEX disassembly) `CBTABM2.apk` vs `CBTABM2_ModeTes.apk`, package `com.coco.cbtabm2(.modetes)`.
> Tanggal: 2026-11-29 · targetSdk keduanya 36 (Android 16, edge-to-edge dipaksa).

## 1. Konfigurasi WebView — IDENTIK di Kedua Build

| Setting | CBTABM2 | ModeTes | RatuCBT (Kodular) |
|---|---|---|---|
| `setBuiltInZoomControls` | **true** | **true** | true (default field `zoomEnabled=1`) |
| `setDisplayZoomControls` | false | false | true (default `zoomControl=1`) |
| `setUseWideViewPort` | true | true | true |
| `setLoadWithOverviewMode` | true | true | true |
| `setJavaScriptEnabled` | true | true | true |
| `setDomStorageEnabled` | true | true | true |
| `setCacheMode` | LOAD_DEFAULT(-1) | sama | default |
| `addJavascriptInterface` | tidak ada | tidak ada | `AppInventor`,`Makeroid`,`Kodular` |

Kesimpulan: **patch Mode Tes tidak menyentuh satu pun API zoom.** Method `setupWebView` keduanya identik kecuali satu hal — lihat §2. Kalau tombol zoom di halaman web terasa mati di ModeTes, penyebabnya bukan setting zoom, melainkan perubahan lifecycle berikut.

## 2. Satu-satunya Perbedaan `setupWebView`: Pemanggilan `loadUrl` Dipindah

- **Asli:** `setupWebView()` = semua setting + **`webView.loadUrl(cbtUrl)`** di akhir (halaman mulai dimuat saat `onCreate`).
- **ModeTes:** `loadUrl` dihapus dari ekor `setupWebView` dan dipindah ke `onCreate$lambda$1` yang dijalankan **5 detik setelah launch** oleh `handler.postDelayed(..., 5000)` (intro "notif_nodata") — beserta sembunyikan overlay intro dan `webView.setVisibility(VISIBLE)`.

Alur ModeTes: `onCreate` → intro 5 detik → lambda$1 → **loadUrl**. Alur asli: halaman dimuat di detik ke-0.

## 3. Seluruh Permukaan Patch (12 method, di luar itu byte-identik)

| Method | Perubahan | Efek |
|---|---|---|
| `onCreate` | hapus `FLAG_SECURE (8192)` + `setHideOverlayWindows(true)`; sisanya sama | screenshot/overlay dibebaskan (by design) |
| `setupWebView` | hapus `loadUrl` di ekor | halaman dimuat 5 detik kemudian |
| `onCreate$lambda$1` | tambah: sembunyikan overlay `notif_nodata`, `setVisibility(VISIBLE)`, **`loadUrl`** | timer 5 detik + **tombol HOME kini me-RELOAD halaman** (asli hanya reset flag `isStartup`) |
| `securityCheckRunnable.run` | 186→31 instruksi: hapus `startLockTask`, cek `getLockTaskModeState`/`hasWindowFocus`, **pemanggilan `hideSystemUI()`**, alarm | tidak lagi kiosk/pinning |
| `onMultiWindowModeChanged` | dinetralkan (hapus warning split-screen + alarm) | splitscreen bebas (by design) |
| `initAlarm`/`playAlarm` | dinetralkan | tanpa alarm |
| `onPause` + `onPause$lambda$11` | hapus delay 1500ms + playAlarm | silent backgrounding |
| `handleOnBackPressed` | toast → **`webView.goBack()` + `moveTaskToBack`** | back = mundur riwayat web |
| `onKeyDown` | hapus penjaga volume-down/mute saat alarm berbunyi | volume normal |
| `playExitNotification` | suara keluar diganti | red-button-only exit sound |

## 4. Akar Masalah Tombol Zoom (paling mungkin → paling tidak)

1. **`hideSystemUI()` tidak pernah dipanggil lagi di ModeTes** (dulu dipanggil tiap 1 detik oleh security loop). Dengan **targetSdk 36, Android memaksa edge-to-edge**: bar status & navigasi **menggambar di atas konten aplikasi**. Versi asli menutupi ini dengan immersive mode, sehingga seluruh halaman terjangkau. Di ModeTes bar tetap tampil menutup tepi atas/bawah halaman — **elemen halaman di tepi bawah (termasuk tombol zoom) tertutup navigation bar sehingga tidak bisa diketuk**.
2. **Tombol HOME sekarang me-reload `cbtUrl` setiap ditekan** (patch lambda$1) → state zoom/scroll/JS halaman ter-reset. Asli tidak me-reload apa pun.
3. **Halaman baru dimuat di detik ke-5** — interaksi apa pun (termasuk zoom) sebelum itu memang tidak memungkinkan (WebView `GONE` di layout, sama seperti asli).

## 5. Resep Perbaikan (apktool di PC Anda — sandbox ini tidak punya Java/apktool)

**Fix A — pulihkan fullscreen (rekomendasi utama):** di smali `MainActivity;->onCreate$lambda$1`, sebelum `return-void`, tambahkan:
```smali
invoke-direct {v3}, Lcom/coco/cbtabm2/MainActivity;->hideSystemUI()V
```
(`v3` = instance `MainActivity` pada method tersebut; `hideSystemUI` memakai WindowInsetsControllerCompat, body-nya tidak berubah.)

**Fix B — stop reload saat tombol HOME:** pindahkan kembali blok `loadUrl` ke ekor `setupWebView` persis seperti asli (halaman memuat di detik ke-0 di belakang overlay intro — perilaku identik versi asli), sehingga `lambda$1` hanya: sembunyikan overlay + `setVisibility(VISIBLE)`. Blok asli yang direstorasi:
```smali
iget-object vX, p0, Lcom/coco/cbtabm2/MainActivity;->webView Landroid/webkit/WebView;
if-nez vX, :cond_null_check
invoke-static "webView", Lkotlin/jvm/internal/Intrinsics;->throwUninitializedPropertyAccessException(...)V
move-object vX, p0->cbtUrl
invoke-virtual {webView, vX}, Landroid/webkit/WebView;->loadUrl(Ljava/lang/String;)V
```
(label/offset disesuaikan otomatis oleh apktool saat decode ulang CBTABM2.apk asli).

**Rekomendasi praktis:** ulangi prosedur Mode Tes dari **CBTABM2.apk asli** dengan dua tambalan di atas; jangan patch berlapis di atas ModeTes lama.

## 6. Catatan RatuCBT (konteks)

Konfigurasi zoom RatuCBT juga aktif (pinch + tombol +/- bawaan Kodular `zoomEnabled=1, zoomControl=1, textZoom=100`), dan ia punya JS-bridge `window.Kodular/AppInventor/Makeroid`. Jika tombol zoom halaman juga mati di RatuCBT, bukan karena setting zoom — tersangka di sana adalah dialog `Notif_pausApp` / handler `WEBVIEW$OnAppPause` vendor yang menghalangi interaksi, atau masalah overlap edge-to-edge yang sama (memang bisa diperbaiki vendor langsung di proyek Kodular, tanpa oprek APK).
