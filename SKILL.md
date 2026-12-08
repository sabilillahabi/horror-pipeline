---
name: "horror_serial"
description: "Produksi cerita horor bersambung di Muse AI: tiap episode = 3-4 part vertikal (<= 2:55, dipakai sama untuk YouTube Shorts/TikTok/IG Reels/FB Reels) + video panjang. Format TERKUNCI (Bil, 8 Des 2026): V3 + 3D blocking (Blender) + generator video Muse, ComfyUI/Kaggle pensiun. Dari script.yaml (parts) sampai file siap upload: blocking Blender per lokasi, hero-frame per karakter, klip video Muse 10 detik (maks 6/ronde), narasi Gemini TTS ±115 wpm, lapisan suara, assembly blocking di repo, outro channel (video panjang saja), cover per part, caption, jadwal 1 upload/hari (1 episode/minggu), review teknis + visual. Pakai saat user mau membuat / melanjutkan episode cerita horor (mis. Juru Kunci, channel Kemenyan Malam)."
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
   - blocking sudah ada atau perlu dibuat (Blender per lokasi + hero-frame per karakter, 14), bukan gambar Flow
   - target upload hari ini (YouTube saja, atau + TikTok/IG/FB/Threads) dan tenggat waktunya
3. `outline.yaml` ada dan episode yang dikerjakan tercantum di dalamnya (status approved sebelum TTS/render). Lihat `references/10-story-length.md`.
4. Thumbnail/cover mengikuti `references/11-thumbnails-and-folders.md` (contoh di `references/style/`); collection Flow dan folder Drive episode dibuat dulu.
   Narator perempuan/tokoh tambahan, dan multi-akun Flow + style kit: `references/12-poses-voices-flow-accounts.md`
   (character sheet + thumbnail; pose per beat adalah konsep mode stills yang pensiun, aksi karakter di mode
   blocking ada di shot list, 14 §4). Subtitle karaoke ditunda (05).
5. Output mode blocking: part vertikal 1080x1920 + full vertikal dari klip yang sama (14 §5).
   Klip di-generate vertikal (native ~704x1248, upscale lanczos ke 1080x1920); video panjang 16:9
   untuk mode blocking masih pertanyaan terbuka (14 §8), jangan mengarang jalurnya.

## Mode produksi, TERKUNCI: 3D blocking + generator video Muse (`references/14-3d-blocking.md`)
**Satu-satunya mode produksi (Bil, 8 Des 2026).** Mode serial Flow-stills + Ken Burns PENSIUN;
ComfyUI/Kaggle PENSIUN. Alur: story/script → character/style lock → audio & beat timing →
storyboard/3D blocking → shot list & asset generation → scene animation (generator video Muse) →
assembly/sound (`pipeline/blocking.py` + `horror.py blocking`) → Technical + Creative QC. Detail lengkap +
aturan durable lessons ada di `references/14-3d-blocking.md`.
- Scene Blender per lokasi, kamera melihat sepanjang sumbu +Y/-Y (jangan
  +X); still Workbench 1080x1920 (EEVEE terlalu lambat di VM ini); tanpa
  label teks di still mana pun.
- Hero-frame adalah metode referensi standar: frame dari klip yang sudah
  disetujui jadi image input utama + blocking still; character sheet TIDAK
  dipakai sebagai image input di mode ini. Close-up ketat selalu pakai
  hero-frame versi crop-wajah + negasi latar eksplisit.
- Generator video Muse: image-to-video dari blocking still + hero-frame + prompt gerak; **maks 6 klip
  per ronde**; klip bisu (*"No speech, no narration, no dialogue. Characters do not speak or lip-sync.
  Ambient sound only."*); native ~704x1248 24 fps 10,0 detik; upscale ffmpeg lanczos ke 1080x1920;
  cek ffprobe + motion + frame t=1/5/9. Prompt gerak: satu gerakan kamera konkret + satu aksi karakter
  konkret, jangan buka dengan static lock, anti-warping di negative prompt (`rules/motion-prompts.md`).
- Shot list: `intent` wajib per shot; `reveal_type`/`reveal_timing` wajib
  bila ada reveal (C03, contoh kerja Sumirah menoleh dan senyum).
- Rakitannya sudah di repo: `pipeline/blocking.py` + `horror.py blocking`
  (P0-8, DONE); script eksternal `assembly/assemble_ep01_remake.py` SUPERSEDED
  (klip 10 detik + freeze `tpad` dan replay klip penuh sudah diperbaiki di repo).
- File `.blend`, still, hero-frame, dan klip tinggal di folder kerja
  (`~/workspace/juru-kunci-ep01-3d-blocking/` dan folder kerja per episode) dan Drive, direferensikan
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
- **Satu klip per beat (nol `reuse` zoom/pan):** target **±55–65 klip baru per episode** (patokan remake ep01:
  58 klip final, 4 part, 851,9 detik), atau ±15–25 klip untuk one-shot 2:30–2:50 (13 §3, guidance).
  Beat panjang dipecah jadi beberapa sudut (wide / medium / close-up), masing-masing satu klip 10 detik.
  Adegan dialog pakai sudut kamera berbeda, bukan crop ulang gambar yang sama.
- Blocking still 1080x1920 dicek sendiri sebelum generate (posisi figur, kamera menembus figur, framing
  terlalu dekat/jauh); still yang rusak menghasilkan klip yang rusak (14 §2). Dua tokoh berdekatan di tengah
  frame; subjek utama di tengah, pinggir = suasana.
- Part vertikal: tanpa kartu pembuka/penutup, tanpa outro, tanpa beat hitam/kartu di tengah (kartu = `long_only`);
  3 detik pertama selalu gambar; label kecil "<Judul> · Eps N · Part N/M"; cover part gaya minimal lewat `covers` (05, 11).
- **Diferensiasi Video Panjang (Long-form):** dilarang kompilasi 100% ulang dari Shorts. Hook jembatan (`h02`-`h04`)
  ditandai `shorts_only: true`, tambah **Cold Open baru 15-25 detik** + **adegan/epilog eksklusif 1-2 menit**
  (`long_only: true`), dan **thumbnail 16:9 berbasis konflik visual + 2-4 kata hook** (01, 07, 11).
- **Cadence upload (batas keras):** maksimal **1 Shorts per hari (jeda minimal 24 jam)** di jam 19:00 WIB: Sen-Kam
  part 1-4 (berturut-turut), Jum & Sab cerita sekali tamat, Min video panjang YouTube (07). Jangan pernah 2 Shorts sehari.

## Profil produksi (A01, V3)
Profil dibedakan supaya batas teknis tidak tertukar dengan preferensi kreatif:
- **Serial** (Juru Kunci): mode 3D blocking + generator video Muse (14); satu episode = 3-4 part vertikal 1080x1920 + full vertikal dari klip yang sama (video panjang 16:9 untuk mode blocking masih pertanyaan terbuka, 14 §8).
- **One-shot**: satu cerita lengkap dalam SATU Short 9:16; blocking still 9:16 langsung, 3D blocking + generator video Muse, tanpa video panjang, tanpa label atas (13).
- **Long-form**: video panjang 16:9, bukan kompilasi 100% ulang Shorts; wajib cold open baru + adegan/epilog eksklusif (01).
- **Orientasi**: vertikal 1080x1920 (Shorts/TikTok/IG/FB) vs horizontal 1920x1080 (YouTube panjang). Klip mode blocking di-generate vertikal; one-shot dibuat 9:16 langsung.
- **Mode produksi**: TERKUNCI, 3D blocking (Blender blocking + generator video Muse, 14). Mode serial Flow-stills + Ken Burns dan ComfyUI/Kaggle PENSIUN (Bil, 8 Des 2026).

| Kelompok | Isi | Sifat |
|---|---|---|
| Batas teknis (keras) | part vertikal ≤ 2:55 (batas YouTube Shorts); 1 Short per hari, jeda min 24 jam; format 1080x1920 / 1920x1080 | Wajib dipenuhi, bukan target naratif |
| Standar yang diputuskan Bil | tempo 105-135 wpm (target 110-130, patokan ep01 ±115); 4 kunci retensi (01); culture lock pedesaan Jawa | Diputuskan, dievaluasi di review; bukan preferensi bebas |
| Preferensi kreatif (guidance) | target 2:30-2:50 per part; ±280-320 kata per part; 1.100-1.300 kata per episode; target ±55–65 klip baru per episode; pacing 3-4 detik; pilihan struktur cerita | Mengikuti kebutuhan cerita (A01/A03/A04) |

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
7. **Gambar still dari Google Flow, video klip dari generator video Muse.** Jangan memakai media-generation
   Muse untuk gambar still cerita/thumbnail (itu dari Flow); jangan memakai Flow video atau ComfyUI untuk
   klip (itu dari generator Muse, 14). Culture lock (pedesaan Jawa) wajib ada di prompt Flow; gambar Flow dengan
   kuburan/gerbang gaya Eropa atau teks bahasa Inggris → minta user regenerate beat itu di Flow.
8. Angka yang kamu laporkan (durasi, wpm, LUFS, ukuran file, waktu render, jumlah request) harus dari output
   perintah atau ffprobe.
9. Bahasa ke user: ikuti user (biasanya Indonesia santai). Laporan singkat: apa yang jadi, path file, apa yang perlu user lakukan.
10. **Key Gemini hanya dipakai di Muse.** Jangan membuat task/penjadwal TTS di laptop; task lama sudah dimatikan (00).
11. **Upload satu file per slot**, tidak pernah batch beberapa part sekaligus (07).
