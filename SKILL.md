---
name: "horror_serial"
description: "Produksi cerita horor bersambung di Muse AI: tiap episode = 3-4 part vertikal (<= 2:55, dipakai sama untuk YouTube Shorts/TikTok/IG Reels/FB Reels) + video panjang. Format TERKUNCI (Bil, 8 Des 2026): V3 + 3D blocking (Blender) + generator video Muse, ComfyUI/Kaggle pensiun. Dari script.yaml (parts) sampai file siap upload: blocking Blender per lokasi, hero-frame per karakter, klip video Muse 10 detik (maks 6/ronde), narasi Gemini TTS ±115 wpm, lapisan suara, assembly blocking di repo, outro channel (video panjang saja), cover per part, caption, jadwal 1 upload/hari (1 episode/minggu), review teknis + visual. Pakai saat user mau membuat / melanjutkan episode cerita horor (mis. Juru Kunci, channel Kemenyan Malam)."
---

# Horror Serial Pipeline (Muse AI)

Pipeline Python (`horror.py`) yang sudah dipakai untuk "Juru Kunci · Eps 1" (channel Kemenyan Malam).
Kamu (agen Muse) menjalankan perintahnya, memeriksa hasilnya, dan berhenti pada keputusan kreatif material dan approval publish; perbaikan rutin ditangani mandiri.
Semua path di bawah relatif ke folder skill ini (`$SKILL`), mis. `~/workspace/skills/horror-serial/`.

## Creative production standards — wajib dibaca (9 Des 2026)
Baca `rules/cinematography.md`, `rules/editorial-pacing.md`, `rules/motion-prompts.md` dan `references/06-review.md` sebelum shot planning. Production safeguards Wave 1 (lock, feasibility review, manifest, window validation, Maker QC content-based): `references/16-production-safeguards.md` + template di `references/templates/`. Kontrak produksi bersama (serial + one-shot) dan otoritas gate: `references/17-production-contract.md`; matriks keputusan gate (satu-satunya sumber keputusan publish): `references/18-qc-gate-decision-matrix.md`. Gate one-shot dijalankan dengan `horror.py oneshot-gate <work_dir> <output>`; periksa stored gate dengan `--verify-only`. Yang menutup temuan hanya keputusan founder tercatat (`qc_decisions.json` / founder exception scope `creative`); `resolution: accepted` di record tidak pernah meloloskan. Standar ini berlaku pada serial dan one-shot dan menggantikan aturan kreatif lama yang mekanis (satu beat/satu klip, gerakan kamera wajib, durasi/cut tetap, ekspresi seragam). Tidak mengubah brand, V3 release gate, format teknis, atau keputusan jadwal founder. Durasi source Muse sekitar 10 detik bukan durasi shot final. Validasi aksi kritis dan payoff sebelum generation massal; review playback aktual dan perbaiki masalah rutin sendiri. Brief per cerita hanya berlaku pada cerita tersebut; untuk Jahitan Terakhir baca `stories/jahitan-terakhir/production-brief.md`. Saat ini tugasnya one-shot Shorts saja; jangan restart remake Juru Kunci atau Foto Keluarga.

## Tahap 0 — Wajib sebelum apa pun
1. Setup sekali: ikuti `references/00-setup.md` (venv, ffmpeg, font, `.env` berisi `GEMINI_API_KEYS`).
   Pulihkan aset (gambar, audio, thumbnail, suara, font) dari branch `muse-assets`:
   `git fetch origin muse-assets && git checkout origin/muse-assets -- stories assets`.
   Jalankan `python horror.py check <story> <ep>`; semua error setup harus beres dulu.
2. Gunakan keputusan dan brief yang sudah tersedia; tanyakan hanya informasi material yang belum ada:
   - cerita (`stories/<slug>/`) dan episode (`ep01`, `ep02`, …); cerita baru atau lanjutan?
   - apakah `script.yaml` episode ini sudah ada/dikunci, atau perlu ditulis dulu (`references/01-story-and-script.md`)
   - blocking sudah ada atau perlu dibuat (Blender per lokasi + hero-frame per karakter, 14), bukan gambar Flow
   - target upload hari ini (YouTube saja, atau + TikTok/IG/FB/Threads) dan tenggat waktunya
3. `outline.yaml` ada dan episode yang dikerjakan tercantum di dalamnya (status approved sebelum TTS/render). Lihat `references/10-story-length.md`.
4. Thumbnail/cover mengikuti `references/11-thumbnails-and-folders.md` (contoh di `references/style/`); collection Flow dan folder Drive episode dibuat dulu.
   Narator perempuan/tokoh tambahan, dan multi-akun Flow + style kit: `references/12-poses-voices-flow-accounts.md`
   (character sheet + thumbnail; pose per beat adalah konsep mode stills yang pensiun, aksi karakter di mode
   blocking ada di shot list, 14 §4). Subtitle karaoke ditunda (05).
5. Output serial: part vertikal dan long 16:9 sesuai 14 §9 (blurred pillarbox, klip serial yang sama); one-shot Shorts sesuai brief, produksi long one-shot terpisah mengikuti 13 jika ditugaskan. Jangan mengarang jalur assembly.

## Mode produksi, TERKUNCI: 3D blocking + generator video Muse (`references/14-3d-blocking.md`)
**Satu-satunya mode produksi (Bil, 8 Des 2026).** Mode serial Flow-stills + Ken Burns PENSIUN;
ComfyUI/Kaggle PENSIUN. Alur: story/script → visual feasibility + character/style/spatial/prop lock → audio & beat timing →
storyboard/3D blocking → shot list & asset generation → scene animation (generator video Muse) →
assembly/sound (`pipeline/blocking.py` + `horror.py blocking`) → Technical + Creative QC. Detail lengkap +
aturan durable lessons ada di `references/14-3d-blocking.md`.
- Scene Blender per lokasi, kamera melihat sepanjang sumbu +Y/-Y (jangan
  +X); still Workbench 1080x1920 (EEVEE terlalu lambat di VM ini); tanpa
  label teks di still mana pun.
- Hero-frame adalah metode referensi standar: frame dari klip yang sudah
  disetujui jadi image input utama + blocking still; character sheet TIDAK
  dipakai sebagai image input di mode ini. Close-up ketat pakai hero-frame
  utuh sebagai image input; file crop-wajah hanya referensi verifikasi,
  bukan image input ke generator (16 §16, 14 §3).
- Generator video Muse: image-to-video dari blocking still + hero-frame + prompt gerak; **maks 6 klip
  per ronde**; klip bisu (*"No speech, no narration, no dialogue. Characters do not speak or lip-sync.
  Ambient sound only."*); native ~704x1248 24 fps 10,0 detik; upscale ffmpeg lanczos ke 1080x1920;
  cek ffprobe + motion + frame t=1/5/9. Prompt gerak: state lock, aksi yang relevan dan kamera termotivasi (static sah), anti-warping (`rules/motion-prompts.md`).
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
- Episode = **3-4 part** di `script.yaml` (`parts:`), tiap part 2:30-2:50 (guidance A01), **guideline internal <= 2:55** (batas platform 3:00, lihat 16 §8); 1.100-1.300 kata per
  episode (guidance A01). Gunakan kunci retensi (01) sebagai craft guidance: hook yang kuat, perkembangan tensi, ending tepat, engagement organik. Jangan paksa timestamp atau formula; ikuti durasi dan kebutuhan cerita.
- Tempo = **ep01 final, ±115 wpm** (target 110-130): style default + "tempo tenang, mengalir, tidak terburu-buru";
  klip lama yang lambat `repace --tempo 1.2 --max-gap 0.8`. Ikuti aturan keputusan di 03 (jangan tanya Bil soal tempo);
  maks 3 baris pelan per part; `pause_after` <= 0,6 s (0,5-0,8 s di akhir part Shorts); beat hitam <= 1,5 s dan hanya
  di video panjang (03).
- Batas episode: hanya `key_events` episode itu, berhenti di cliffhanger outline; naskah lengkap dikirim ke Bil dan
  di-OK sebelum TTS/render (10).
- **Coverage fleksibel (nol freeze/zoom-pan filler):** source Muse sekitar 10 detik; satu beat dapat memakai beberapa shot, satu shot boleh melintasi beat bila continuity mendukung. Pilih in/out dan durasi editorial berdasarkan aksi/emosi/reveal; jumlah klip hanya estimasi, bukan quota. Lihat `rules/editorial-pacing.md` dan gunakan workflow yang terbukti.
- Blocking still 1080x1920 dicek sendiri sebelum generate (posisi figur, kamera menembus figur, framing
  terlalu dekat/jauh); still yang rusak menghasilkan klip yang rusak (14 §2). Dua tokoh berdekatan di tengah
  frame; subjek utama mudah terbaca; komposisi mengikuti intent, bukan wajib di tengah.
- Part vertikal: tanpa kartu pembuka/penutup, tanpa outro, tanpa beat hitam/kartu di tengah (kartu = `long_only`);
  3 detik pertama selalu gambar; label kecil "<Judul> · Eps N · Part N/M"; cover part gaya minimal lewat `covers` (05, 11).
- **Diferensiasi Video Panjang (Long-form):** dilarang kompilasi 100% ulang dari Shorts. Hook jembatan (`h02`-`h04`)
  ditandai `shorts_only: true`, tambah **Cold Open baru 15-25 detik** + **adegan/epilog eksklusif 1-2 menit**
  (`long_only: true`), dan **thumbnail 16:9 berbasis konflik visual + 2-4 kata hook** (01, 07, 11).
- **Cadence upload (batas keras):** maksimal 1 Shorts per hari, jeda minimal 24 jam. Jadwal dan jam tayang terbaru mengikuti `references/07-publish.md`; jangan publish tanpa ACC.
  part 1-4 (berturut-turut), Jum & Sab cerita sekali tamat, Min video panjang YouTube (07). Jangan pernah 2 Shorts sehari.

## Profil produksi (A01, V3)
Profil dibedakan supaya batas teknis tidak tertukar dengan preferensi kreatif:
- **Serial** (Juru Kunci): 3D blocking + Muse; part vertikal + long 16:9 dari klip serial yang sama (14 §9).
- **One-shot**: satu cerita lengkap dalam SATU Short 9:16; Blender blocking + Muse, tanpa label atas. Long one-shot adalah penugasan terpisah sesuai 13, bukan kompilasi Short.
- **Long-form**: video panjang 16:9, bukan kompilasi 100% ulang Shorts; wajib cold open baru + adegan/epilog eksklusif (01).
- **Orientasi**: vertikal 1080x1920 (Shorts/TikTok/IG/FB) vs horizontal 1920x1080 (YouTube panjang). Klip mode blocking di-generate vertikal; one-shot dibuat 9:16 langsung.
- **Mode produksi**: TERKUNCI, 3D blocking (Blender blocking + generator video Muse, 14). Mode serial Flow-stills + Ken Burns dan ComfyUI/Kaggle PENSIUN (Bil, 8 Des 2026).

| Kelompok | Isi | Sifat |
|---|---|---|
| Batas teknis (keras) | part vertikal ≤ 2:55 (guideline internal; batas platform YouTube Shorts 3:00, lihat 16 §8); 1 Short per hari, jeda min 24 jam; format 1080x1920 / 1920x1080 | Wajib dipenuhi, bukan target naratif |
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
3. **Preview kritis dulu, penuh kemudian:** buktikan arah visual, aksi tersulit dan payoff sebelum bulk generation; maker self-review, eskalasi hanya keputusan material.
4. **Review wajib:** buka contact sheets dan critical frames, tonton final playback lengkap dengan audio/subtitle serta visual-only. Koreksi masalah teknis/kreatif rutin, catat bukti timestamp. Independent Technical/Creative PASS dan ACC Sabil wajib sebelum publish; lihat `references/06-review.md`.
5. **Jangan menimpa gambar user tanpa sengaja.** `import-flow` menolak sumber yang lebih lama dan membackup
   ke `images/_backup/`; `--force` hanya kalau user minta.
6. **Gaya visual yang sudah disetujui tidak diubah:** outro channel, layout subtitle vertikal, gaya cover part
   (judul dipotong dari thumbnail_9x16 + "PART N"). Perubahan gaya hanya atas permintaan user.
7. **Scene still dari Blender blocking; video klip dari Muse.** Flow hanya untuk referensi/thumbnail yang diizinkan, bukan scene still aktif; ComfyUI/Kaggle dan Flow video berbayar tidak dipakai. Culture/style lock tetap berlaku. Gunakan resource gratis yang diizinkan.
8. Angka yang kamu laporkan (durasi, wpm, LUFS, ukuran file, waktu render, jumlah request) harus dari output
   perintah atau ffprobe.
9. Bahasa ke user: ikuti user (biasanya Indonesia santai). Laporan singkat: apa yang jadi, path file, apa yang perlu user lakukan.
10. **Key Gemini hanya dipakai di Muse.** Jangan membuat task/penjadwal TTS di laptop; task lama sudah dimatikan (00).
11. **Upload satu file per slot**, tidak pernah batch beberapa part sekaligus (07).
