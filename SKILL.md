---
name: "horror_serial"
description: "Produksi cerita horor bersambung di Muse AI: tiap episode = 3-4 part vertikal (<= 2:55, dipakai sama untuk YouTube Shorts/TikTok/IG Reels/FB Reels) + satu video panjang YouTube 16:9. Dari script.yaml (parts) sampai file siap upload: prompt gambar Google Flow (user generate di Flow lalu diimport), narasi Gemini TTS ±115 wpm seperti ep01 final (request digabung), lapisan suara, render cepat (encoder hardware/veryfast, shot paralel), outro channel (video panjang saja), cover per part, caption, jadwal 1 upload/hari (1 episode/minggu), review teknis + visual. Pakai saat user mau membuat / melanjutkan episode cerita horor (mis. Juru Kunci, channel Kemenyan Malam)."
---

# Horror Serial Pipeline (Muse AI)

Pipeline Python (`horror.py`) yang sudah dipakai untuk "Juru Kunci · Eps 1" (channel Kemenyan Malam).
Kamu (agen Muse) menjalankan perintahnya, memeriksa hasilnya, dan berhenti di setiap titik persetujuan.
Semua path di bawah relatif ke folder skill ini (`$SKILL`), mis. `~/workspace/skills/horror-serial/`.

## Tahap 0 — Wajib sebelum apa pun
1. Setup sekali: ikuti `references/00-setup.md` (venv, ffmpeg, font, `.env` berisi `GEMINI_API_KEYS`).
   Pulihkan aset (gambar, audio, thumbnail, suara, font) dari branch `muse-assets`:
   `git fetch origin muse-assets && git checkout origin/muse-assets -- stories assets`.
   Jalankan `python horror.py check <story> <ep>`; semua error setup harus beres dulu.
2. Tanyakan ke user (jangan menebak):
   - cerita (`stories/<slug>/`) dan episode (`ep01`, `ep02`, …); cerita baru atau lanjutan?
   - apakah `script.yaml` episode ini sudah ada/dikunci, atau perlu ditulis dulu (`references/01-story-and-script.md`)
   - gambar dibuat **user di Google Flow** (bukan di Muse): sudah ada yang diunggah, atau perlu prompt dulu?
   - target upload hari ini (YouTube saja, atau + TikTok/IG/FB/Threads) dan tenggat waktunya
3. `outline.yaml` ada dan episode yang dikerjakan tercantum di dalamnya (status approved sebelum TTS/render). Lihat `references/10-story-length.md`.
4. Thumbnail/cover mengikuti `references/11-thumbnails-and-folders.md` (contoh di `references/style/`); collection Flow dan folder Drive episode dibuat dulu.
   Pose (maks 4 gambar per beat), narator perempuan/tokoh tambahan, dan multi-akun Flow + style kit: `references/12-poses-voices-flow-accounts.md`. Subtitle karaoke ditunda (05).
5. Output selalu dua orientasi dari gambar 16:9 yang sama: part vertikal 1080x1920 dan video panjang 1920x1080.
   Jangan pernah generate gambar 9:16 terpisah — versi vertikal dipotong dari 16:9 secara otomatis.

## Mode 3D blocking (`references/14-3d-blocking.md`)
Dipakai untuk episode yang diproduksi dengan Blender blocking + video
generate (mode blocking), bukan mode serial Flow-stills + Ken Burns di atas.
Alur: story/script → character/style lock → audio & beat timing →
storyboard/3D blocking → shot list & asset generation → scene animation →
assembly/sound → Technical + Creative QC. Detail lengkap + aturan durable
lessons ada di `references/14-3d-blocking.md`.
- Scene Blender per lokasi, kamera melihat sepanjang sumbu +Y/-Y (jangan
  +X); still Workbench 1080x1920 (EEVEE terlalu lambat di VM ini); tanpa
  label teks di still mana pun.
- Hero-frame adalah metode referensi standar: frame dari klip yang sudah
  disetujui jadi image input utama + blocking still; character sheet TIDAK
  dipakai sebagai image input di mode ini. Close-up ketat selalu pakai
  hero-frame versi crop-wajah + negasi latar eksplisit.
- Shot list: `intent` wajib per shot; `reveal_type`/`reveal_timing` wajib
  bila ada reveal (C03, contoh kerja Sumirah menoleh dan senyum).
- Rakitannya sudah di repo: `pipeline/blocking.py` + `horror.py blocking`
  (P0-8, DONE); script eksternal `assembly/assemble_ep01_remake.py` SUPERSEDED
  (klip 10 detik + freeze `tpad` dan replay klip penuh sudah diperbaiki di repo).
- File `.blend`, still, hero-frame, dan klip tinggal di folder kerja
  (`~/workspace/juru-kunci-ep01-3d-blocking/`) dan Drive, direferensikan
  lewat path, JANGAN diimpor ke repo.

## Format (diperbarui 3 Des 2026) — patuhi tanpa diminta
- Panjang cerita: 1 jilid = 4 episode (1 bulan; Juru Kunci jilid 1 = 6), nomor episode mulai lagi dari 1 tiap jilid (jilid baru = folder `stories/<slug>-jilid2/`), penonton tidak pernah diberi
  tahu posisi dalam jilid (hanya "Eps N" dan "Part N/M"); outline wajib di `stories/<slug>/outline.yaml` (10).
- Episode = **3-4 part** di `script.yaml` (`parts:`), tiap part 2:30-2:50 (guidance A01), **batas teknis <= 2:55**; 1.100-1.300 kata per
  episode (guidance A01). Wajib penuhi 4 kunci retensi (01): **Hook 0-3 detik mandiri** (langsung konflik/anomali, tanpa eksposisi
  pasif/backstory di 30 detik awal), **Midpoint Re-hook di menit 1:00-1:20** + perubahan aksi tiap 30-40 detik,
  **ending Shorts potong ketat 0,5-0,8 detik**, dan **Engagement Trigger organik** (detail ganjil + pinned comment
  pilihan teori spesifik).
- Tempo = **ep01 final, ±115 wpm** (target 110-130): style default + "tempo tenang, mengalir, tidak terburu-buru";
  klip lama yang lambat `repace --tempo 1.2 --max-gap 0.8`. Ikuti aturan keputusan di 03 (jangan tanya Bil soal tempo);
  maks 3 baris pelan per part; `pause_after` <= 0,6 s (0,5-0,8 s di akhir part Shorts); beat hitam <= 1,5 s dan hanya
  di video panjang (03).
- Batas episode: hanya `key_events` episode itu, berhenti di cliffhanger outline; naskah lengkap dikirim ke Bil dan
  di-OK sebelum TTS/render (10).
- **Gambar unik per beat (nol `reuse` zoom/pan):** target **60-80 gambar Flow baru per episode** (15-20 per part)
  untuk serial 16:9, atau ±25-35 gambar 9:16 untuk one-shot (01, 02, 13). Adegan dialog pakai sudut kamera berbeda,
  bukan crop ulang gambar yang sama.
- Satu gambar 16:9 harus bagus di landscape dan vertikal: subjek di sepertiga tengah, pinggir = suasana, dua tokoh
  berdekatan (`center-left`/`center-right`). `prompts` menambahkan kalimat komposisinya otomatis (02 bagian 1b).
- Part vertikal: tanpa kartu pembuka/penutup, tanpa outro, tanpa beat hitam/kartu di tengah (kartu = `long_only`);
  3 detik pertama selalu gambar; label kecil "<Judul> · Eps N · Part N/M"; cover part gaya minimal lewat `covers` (05, 11).
- **Diferensiasi Video Panjang (Long-form):** dilarang kompilasi 100% ulang dari Shorts. Hook jembatan (`h02`-`h04`)
  ditandai `shorts_only: true`, tambah **Cold Open baru 15-25 detik** + **adegan/epilog eksklusif 1-2 menit**
  (`long_only: true`), dan **thumbnail 16:9 berbasis konflik visual + 2-4 kata hook** (01, 07, 11).
- **Cadence upload (batas keras):** maksimal **1 Shorts per hari (jeda minimal 24 jam)** di jam 19:00 WIB: Sen-Kam
  part 1-4 (berturut-turut), Jum & Sab cerita sekali tamat, Min video panjang YouTube (07). Jangan pernah 2 Shorts sehari.

## Profil produksi (A01, V3)
Profil dibedakan supaya batas teknis tidak tertukar dengan preferensi kreatif:
- **Serial** (Juru Kunci): gambar Flow 16:9, mode Flow-stills + Ken Burns; satu episode = 3-4 part vertikal 1080x1920 + 1 video panjang 1920x1080 dari gambar yang sama.
- **One-shot**: satu cerita lengkap dalam SATU Short 9:16; gambar scene 9:16 langsung, full ComfyUI, tanpa video panjang, tanpa label atas (13).
- **Long-form**: video panjang 16:9, bukan kompilasi 100% ulang Shorts; wajib cold open baru + adegan/epilog eksklusif (01).
- **Orientasi**: vertikal 1080x1920 (Shorts/TikTok/IG/FB) vs horizontal 1920x1080 (YouTube panjang). Gambar serial dibuat 16:9 lalu dipotong vertikal otomatis; one-shot dibuat 9:16 langsung.
- **Mode produksi**: serial (Flow stills + Ken Burns) vs 3D blocking (Blender blocking + video generate, 14).

| Kelompok | Isi | Sifat |
|---|---|---|
| Batas teknis (keras) | part vertikal ≤ 2:55 (batas YouTube Shorts); 1 Short per hari, jeda min 24 jam; format 1080x1920 / 1920x1080 | Wajib dipenuhi, bukan target naratif |
| Standar yang diputuskan Bil | tempo 105-135 wpm (target 110-130, patokan ep01 ±115); 4 kunci retensi (01); culture lock pedesaan Jawa | Diputuskan, dievaluasi di review; bukan preferensi bebas |
| Preferensi kreatif (guidance) | target 2:30-2:50 per part; ±280-320 kata per part; 1.100-1.300 kata per episode; target 60-80 gambar baru per episode; pacing 3-4 detik; pilihan struktur cerita | Mengikuti kebutuhan cerita (A01/A03/A04) |

- `output/vertical/epXX_partN.mp4` — 3-4 part, masing-masing <= 2:55, 105-135 wpm, −14 LUFS / <= −1.5 dBTP,
  ±20-40 MB, 3 detik pertama gambar (bukan hitam/kartu), tanpa kartu penutup; sama untuk Shorts/TikTok/IG/FB
- `output/vertical/covers/epXX_partN_cover.jpg` + `covers_sheet.png`; `first_frames.png`; `captions.txt`
- `output/epXX.mp4` (YouTube, 1920x1080, < 300 MB, −14 LUFS ±1, true peak ≤ −1 dBTP, outro channel di akhir)
  + `epXX.srt` + `description.txt` (chapter = awal tiap part)
- `thumbnail/thumbnail_16x9.jpg` (1280x720, < 2 MB) dan `thumbnail_9x16.jpg` (1080x1920)
- (opsional) `output/threads/babN.md` + `images/`; (hanya kalau diminta) `output/vertical/epXX.mp4` via `--full`
- `output/review_report.md` dan `output/vertical/review_report.md` dengan **0 NEEDS FIX** dan bagian
  "Cek visual" terisi (`review_visual_<nama>.md`)

## Aturan operasi
1. **Rahasia:** jangan pernah mencetak isi `.env` atau API key. Pipeline sudah menyamarkan key di log.
2. **Satu render berat pada satu waktu.** Jangan menjalankan dua `build` bersamaan dan jangan menghentikan
   proses ffmpeg/render yang sedang berjalan dengan sinyal (Ctrl+C/kill) — itu yang merusak render kita.
3. **Preview dulu, penuh kemudian:** render bab 1 (`--beats`), minta user OK, baru episode penuh.
4. **Review wajib, dan kamu harus melihat gambarnya.** Setelah tiap render buka semua `review_sheet_*.png`
   (dan `review_crops_*.png` untuk vertikal) dengan tool baca gambar, tulis temuan per timestamp di
   `review_visual_<nama>.md`, jalankan `review` lagi. Bug teknis → perbaiki; masalah kreatif → laporkan saja.
5. **Jangan menimpa gambar user tanpa sengaja.** `import-flow` menolak sumber yang lebih lama dan membackup
   ke `images/_backup/`; `--force` hanya kalau user minta.
6. **Gaya visual yang sudah disetujui tidak diubah:** outro channel, layout subtitle vertikal, gaya cover part
   (judul dipotong dari thumbnail_9x16 + "PART N"). Perubahan gaya hanya atas permintaan user.
7. **Gambar dari Google Flow, bukan Muse.** Jangan memakai media-generation untuk gambar cerita/thumbnail.
   Culture lock (pedesaan Jawa) wajib ada di prompt Flow; gambar Flow dengan kuburan/gerbang gaya Eropa atau
   teks bahasa Inggris → minta user regenerate beat itu di Flow.
8. Angka yang kamu laporkan (durasi, wpm, LUFS, ukuran file, waktu render, jumlah request) harus dari output
   perintah atau ffprobe.
9. Bahasa ke user: ikuti user (biasanya Indonesia santai). Laporan singkat: apa yang jadi, path file, apa yang perlu user lakukan.
10. **Key Gemini hanya dipakai di Muse.** Jangan membuat task/penjadwal TTS di laptop; task lama sudah dimatikan (00).
11. **Upload satu file per slot**, tidak pernah batch beberapa part sekaligus (07).
