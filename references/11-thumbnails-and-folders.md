# 11 — Thumbnail, cover part & kerapian folder

Keputusan Bil, 25 Nov 2026. Patuhi tanpa diminta. Contoh resmi ada di `references/style/`.

## A. Format thumbnail & cover (diperbarui 3 Des 2026)

| File | Contoh / Gaya | Isi |
|------|---------------|-----|
| `thumbnail/thumbnail_16x9.jpg` (YouTube long) | Konflik visual + hook singkat (lihat A1) | Satu adegan klimaks/anomali yang langsung bikin penasaran penonton baru di Browse + maksimal **2-4 kata hook** kontras tinggi; **jangan** jadikan `"JURU KUNCI / EPISODE N"` sebagai teks raksasa utama |
| `thumbnail/thumbnail_9x16.jpg` (sumber opsional) | `style/thumbnail_9x16_ep01.jpg` | Hanya dipakai kalau `covers.yaml` memakai `style: title` (gaya lama) |
| `publish/thumbnail_9x16.jpg` (Shorts 9:16) | gaya cover Juru Kunci, lukisan bersih tanpa teks, judul episode besar KAPITAL, Noto Serif Bold, tengah di 67% tinggi gambar (lihat A3) | Dibuat dengan image generator Muse di langkah publish.md; dibawa paket publish sejak 10 Des 2026 |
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

### A3. Thumbnail Shorts 9:16 via image generator Muse + teks judul manual (LOCK Bil, 10 Des 2026)

- **Image generator Muse, bukan Flow.** Lukisan thumbnail Shorts dibuat dengan image generator Muse. Google Flow keluar untuk thumbnail Shorts (keputusan Bil 10 Des 2026 setelah melihat perbandingan Flow vs Muse; versi Flow sudah dibuat tapi tidak dipakai). Thumbnail long 16:9 tetap dari Flow (A1). Produksi tetap V3 + Blender blocking + generator video Muse; gambar scene TIDAK dari Flow (13 §2).
- **Waktu:** dibuat di langkah publish.md, setelah assembly + Technical QC PASS + Maker Creative QC PASS (atau founder exception) dan Independent QC bila berlaku, sebelum Bil upload. Thumbnail baru bisa dibuat di langkah ini karena butuh satu key frame dari video final.
- **Cara:** ambil satu key frame dari video final (ffmpeg), jadikan reference di image generator Muse, generate 9:16 dengan gaya cover Juru Kunci (lukisan digital semi-realis gelap, minimal, medium shot, grade seragam, A2). Lukisan harus BERSIH tanpa teks yang dibakar generator: tanpa judul, tanpa huruf, tanpa subtitle, tanpa watermark.
- **Teks judul ditempel manual (PIL composite) di tinggi yang persis ditandai Bil.** Generator tidak bisa menaruh judul di posisi yang tepat: diukur di 12 versi, judul mendarat di sekitar 50% atau 78% tinggi gambar dan tidak pernah di 67% yang ditandai. Bil menyetujui penempelan manual pada 10 Des 2026. Ini pengecualian yang disetujui founder khusus untuk penempatan teks judul thumbnail: lukisan tetap hasil AI, hanya teks judul yang dikomposit. Jangan membuka lagi pertanyaan umum soal teks PIL; catat ini sebagai keputusan eksplisit Bil untuk alur ini.
- **Posisi judul (LOCK):** judul episode, besar, KAPITAL SEMUA, di tengah horizontal (margin kiri dan kanan sama), tengah judul di 67% tinggi gambar (tanda biru Bil: 66,5-67,9%), merentang sekitar 83% lebar gambar, duduk tepat di bawah tepi depan meja potong dengan kelim berlumpur, alas manekin, dan lantai di bawahnya, supaya tetap terlihat di TikTok di atas zona crop caption/tombol.
- **Judul dua baris (LOCK, Bil 11 Des 2026):** bila judul episode terlalu panjang untuk satu baris pada ukuran font Jahitan, judul dipecah dua baris, BUKAN dikecilin font-nya. Ukuran font SAMA dengan Jahitan Terakhir (84px, tinggi huruf ~60-62px). Blok dua baris berpusat di 67% tinggi gambar (baris 1 di atas garis 67%, baris 2 di bawahnya), tiap baris di tengah horizontal, supaya kedua baris tetap terlihat di TikTok di atas zona crop caption/tombol. Contoh acuan: thumbnail Sumur yang Mengembalikan (1152x2048, MD5 84a940989e058af3a92cb8ab86b918ec): "SUMUR YANG" / "MENGEMBANGKAN", 84px, emas fajar RGB (210, 152, 128), blok berpusat di 67%.
- **Font (LOCK):** Noto Serif Bold untuk semua thumbnail ke depan. Diuji DejaVu Serif Bold, Noto Serif Bold, dan Noto Serif Black; Noto Serif Bold paling cocok dengan judul hasil AI.
- **Warna:** warna menyesuaikan dengan gambar, yang penting cocok dengan gambar (Bil 10 Des 2026). Nilai RGB tidak di-lock. Emas antik kalem Jahitan Terakhir, RGB (193, 163, 112), diambil dari judul AI v11 karena cocok dengan lukisan gelap itu, dan nilainya hanya contoh, bukan nilai tetap. Ujiannya adalah apakah warna cocok dengan gambar.
- **Contoh acuan (LOCK v13):** `thumbnail_9x16.jpg` Jahitan Terakhir (1152x2048, MD5 c9f33756c41411fb49c1ce0fc000841b): lukisan bersih, Darman + kebaya hijau berlumpur di manekin, "JAHITAN TERAKHIR" besar, Noto Serif Bold, emas antik RGB (193, 163, 112), tengah judul terukur 66,7% tinggi gambar, tengah x 578 lawan tengah gambar 576. Versi strip bawah v5 sudah tidak dipakai, begitu juga iterasi teks kecil emas kiri bawah (v2/v3/v4).
- **Cek teks judul huruf per huruf sebelum diserahkan ke Bil.** Teks hasil AI bisa typo.
- **File:** simpan sebagai `thumbnail_9x16.jpg` di folder publish episode dan upload ke folder Drive episode (anyone-with-link reader).
- **Kenapa paket Shorts sekarang membawa thumbnail:** YouTube membuka custom thumbnail Shorts untuk semua kreator sejak 23 Nov 2026 (upload di YouTube Studio desktop/mobile, saat upload atau setelah tayang). TikTok juga menerima thumbnail kustom. Sebelumnya YouTube memilih frame otomatis, jadi paket Shorts tidak membawa file thumbnail.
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
