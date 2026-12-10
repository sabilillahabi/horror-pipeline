# 11 — Thumbnail, cover part & kerapian folder

Keputusan Bil, 25 Nov 2026. Patuhi tanpa diminta. Contoh resmi ada di `references/style/`.

## A. Format thumbnail & cover (diperbarui 3 Des 2026)

| File | Contoh / Gaya | Isi |
|------|---------------|-----|
| `thumbnail/thumbnail_16x9.jpg` (YouTube long) | Konflik visual + hook singkat (lihat A1) | Satu adegan klimaks/anomali yang langsung bikin penasaran penonton baru di Browse + maksimal **2-4 kata hook** kontras tinggi; **jangan** jadikan `"JURU KUNCI / EPISODE N"` sebagai teks raksasa utama |
| `thumbnail/thumbnail_9x16.jpg` (sumber opsional) | `style/thumbnail_9x16_ep01.jpg` | Hanya dipakai kalau `covers.yaml` memakai `style: title` (gaya lama) |
| `publish/thumbnail_9x16.jpg` (Shorts 9:16) | gaya cover Juru Kunci, judul episode besar KAPITAL di tengah strip bawah (lihat A3) | Dibuat dengan image generator Muse di langkah publish.md; dibawa paket publish sejak 10 Des 2026 |
| `output/vertical/epXX_partN_cover.jpg` (IG/FB/TikTok/Shorts) | `style/part_cover_ep01_part1_minimal.jpg` | **Gaya minimal (default sejak 30 Nov 2026):** tanpa judul, lukisan shot medium + grade seragam + label kecil "E · P" (lihat A2) |

### A1. Thumbnail Video Panjang 16:9 — berbasis konflik visual (keputusan 3 Des 2026)
Data Studio menunjukkan thumbnail lama bertulisan `"JURU KUNCI / EPISODE N"` tidak menarik klik dari penonton baru
di Browse (Long Eps 1: 75 impressions; Long Eps 2: 8 impressions) karena tidak menjelaskan konflik ceritanya. Aturan baru:
- **Fokus visual (70-80% frame):** satu momen paling ganjil/tegang dari episode itu dengan pencahayaan kontras tinggi
  (misal ekspresi kaget + benda/sosok kunci yang langsung terbaca di layar HP kecil).
- **Teks hook (maksimal 2-4 kata, besar, kontras):** pakai serif/sans tebal warna krem/putih atau aksen merah gelap
  dengan bayangan kuat. Isi teks = pemicu rasa penasaran yang **tidak mengulang judul video** (contoh: `"BUKAN SUMIRAH"`,
  `"JANGAN DIBUKA"`, `"ATURAN KEEMPAT"`).
- **Tanpa label episode raksasa:** nomor episode cukup masuk di judul YouTube (`| Juru Kunci Eps N`), bukan memenuhi
  thumbnail. Jika butuh identitas seri, cukup label sangat kecil di sudut yang tidak mengganggu focal point.
- **Culture lock & gaya lukisan tetap sama:** gelap semi-realis pedesaan Jawa, 1:1 dengan isi video (bukan foto stok,
  bukan clickbait kartun).
- Tetap kirim preview thumbnail 16:9 ke Bil sebelum render/upload final untuk dicek keterbacaannya di ukuran kecil (HP).

## A2. Cover part — gaya "minimal" (keputusan Bil, 30 Nov 2026)

Cover bertulisan besar membuat grid profil sesak (judul yang sama diulang, close-up bibir/mata). Cover part sekarang:
- **Tanpa judul.** Lukisan saja, shot **medium** (tokoh minimal setengah badan, atau benda kunci seperti tusuk konde
  atau gerbang). Jangan close-up bibir/mata/keriput.
- **Satu grade untuk semua:** warna sedikit diredam + vinyet gelap, supaya grid terasa satu seri.
- **Label kecil emas "E · P"** (episode · part, mis. "3 · 1") di kiri bawah, di dalam area aman grid 3:4.
- Dibuat otomatis oleh `python horror.py covers <slug> <ep>` (default `style: minimal`); pilih gambar per part
  lewat `covers.yaml` (`part1: {beat: b005}`). `style: title` di covers.yaml mengembalikan gaya lama (jangan
  dipakai kecuali Bil minta).
- Urutan cerita dibantu fitur platform, bukan teks di cover: pin "Mulai dari sini" (Part 1 Eps 1) di profil,
  playlist "Juru Kunci" di YouTube dan TikTok, judul part di caption tetap "Juru Kunci Eps N Part N/M".
- **Thumbnail video panjang mengikuti aturan A1 di atas** (konflik visual + 2-4 kata hook).

### A3. Thumbnail Shorts 9:16 via image generator Muse (LOCK Bil, 10 Des 2026)

- **Image generator Muse, bukan Flow.** Thumbnail Shorts dibuat dengan image generator Muse. Google Flow keluar untuk thumbnail Shorts (keputusan Bil 10 Des 2026 setelah melihat perbandingan Flow vs Muse; versi Flow sudah dibuat tapi tidak dipakai). Thumbnail long 16:9 tetap dari Flow (A1). Produksi tetap V3 + Blender blocking + generator video Muse; gambar scene TIDAK dari Flow (13 §2).
- **Waktu:** dibuat di langkah publish.md, setelah assembly + Technical QC PASS + Maker Creative QC PASS (atau founder exception) dan Independent QC bila berlaku, sebelum Bil upload. Thumbnail baru bisa dibuat di langkah ini karena butuh satu key frame dari video final.
- **Cara:** ambil satu key frame dari video final (ffmpeg), jadikan reference di image generator Muse, generate 9:16 dengan gaya cover Juru Kunci (lukisan digital semi-realis gelap, minimal, medium shot, grade seragam, A2). Teks yang dibakar ke gambar HANYA judul episode, besar, KAPITAL SEMUA, di TENGAH strip bawah gambar (kira-kira 20 persen bawah, area lantai), merentang hampir selebar strip itu sampai memenuhi strip. Warna emas antik kalem kecokelatan yang menyatu dengan gambar (lantai gelap berlumpur), bukan emas terang yang mencolok. Font serif klasik tebal yang cocok dengan suasana gambar. TANPA kalimat hook dan tanpa teks lain.
- **Contoh acuan (LOCK):** `thumbnail_9x16.jpg` Jahitan Terakhir (1152x2048): lukisan bersih, Darman + kebaya hijau berlumpur di manekin, "JAHITAN TERAKHIR" besar di tengah strip lantai bawah, emas antik kalem, serif klasik tebal, tanpa teks lain. Iterasi lama dengan teks kecil emas kiri bawah (v2/v3/v4) sudah tidak dipakai.
- **Cek teks judul huruf per huruf sebelum diserahkan ke Bil.** Teks hasil AI bisa typo.
- **File:** simpan sebagai `thumbnail_9x16.jpg` di folder publish episode dan upload ke folder Drive episode (anyone-with-link reader).
- **Kenapa paket Shorts sekarang membawa thumbnail:** YouTube membuka custom thumbnail Shorts untuk semua kreator sejak 23 Nov 2026 (upload di YouTube Studio desktop/mobile, saat upload atau setelah tayang). Sebelumnya YouTube memilih frame otomatis, jadi paket Shorts tidak membawa file thumbnail.
- **Berlaku juga untuk Sumur yang Mengembalikan:** thumbnail 9:16 dibuat saat paket publish one-shot itu dibuat. Aturan yang sama berlaku untuk part serial bila Bil minta thumbnail kustom untuk part itu.

## B. Kerapian aset

**Google Flow**
- Satu project per cerita ("Juru Kunci"). **Sebelum generate apa pun untuk satu episode, buat dulu collection**
  `<Judul> - Eps NN` (mis. "Juru Kunci - Eps 03") dan generate/pindahkan semua hasil episode itu ke sana:
  gambar adegan, regenerasi, dan thumbnail. Tidak ada gambar episode yang tertinggal di luar collection.
- Download hanya lewat "Download collection" dari collection episode itu.

**Google Drive (kalau upload hasil)**
- Buat/pakai folder dulu, jangan upload ke root atau folder acak:
  `Kemenyan Malam/<Judul>/Eps NN/` dengan subfolder `vertical/` (part + cover), `long/` (video panjang +
  thumbnail 16x9 + srt), `publish/` (publish.md, caption, thumbnail_9x16.jpg).
- Cek folder sudah ada sebelum membuat (jangan buat duplikat "Eps 02 (1)"). Nama file tetap nama output pipeline
  (`ep02_part1.mp4`, `ep02_part1_cover.jpg`, `ep02.mp4`, …).
- Laporkan ke Bil link folder episode, bukan link per file.
