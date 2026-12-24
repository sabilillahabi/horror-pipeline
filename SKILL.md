---
name: "horror_serial"
description: "Produksi cerita horor bersambung (YouTube 16:9 + TikTok/IG/FB 9:16 + Threads) dari script.yaml sampai file siap upload di Muse AI: prompt gambar untuk Google Flow (gambar dibuat user di Flow lalu diimport), narasi Gemini TTS, lapisan suara (musik/ambience/SFX), render horizontal & vertikal, outro channel, cover per part, caption, thread Threads, dan review teknis + visual. Pakai saat user mau membuat / melanjutkan episode cerita horor (mis. Juru Kunci, channel Kemenyan Malam)."
---

# Horror Serial Pipeline (Muse AI)

Pipeline Python (`horror.py`) yang sudah dipakai untuk "Juru Kunci · Eps 1" (channel Kemenyan Malam).
Kamu (agen Muse) menjalankan perintahnya, memeriksa hasilnya, dan berhenti di setiap titik persetujuan.
Semua path di bawah relatif ke folder skill ini (`$SKILL`), mis. `~/workspace/skills/horror-serial/`.

## Tahap 0 — Wajib sebelum apa pun
1. Setup sekali: ikuti `references/00-setup.md` (venv, ffmpeg, font, `.env` berisi `GEMINI_API_KEYS`).
   Jalankan `python horror.py check <story> <ep>`; semua error setup harus beres dulu.
2. Tanyakan ke user (jangan menebak):
   - cerita (`stories/<slug>/`) dan episode (`ep01`, `ep02`, …); cerita baru atau lanjutan?
   - apakah `script.yaml` episode ini sudah ada/dikunci, atau perlu ditulis dulu (`references/01-story-and-script.md`)
   - gambar dibuat **user di Google Flow** (bukan di Muse): sudah ada yang diunggah, atau perlu prompt dulu?
   - target upload hari ini (YouTube saja, atau + TikTok/IG/FB/Threads) dan tenggat waktunya
3. Output selalu dua orientasi dari gambar 16:9 yang sama: YouTube 1920x1080 dan vertikal 1080x1920.
   Jangan pernah generate gambar 9:16 terpisah — versi vertikal dipotong dari 16:9 secara otomatis.

## Alur kerja (urut, jangan lompat)
| # | Tahap | Perintah utama | Referensi |
|---|-------|----------------|-----------|
| 1 | Story & script dikunci | `prompts`, `check` | 01 |
| 2 | Prompt Flow → user generate di Google Flow → upload → import | `prompts`, `import-flow <zip/folder>`, `check` | 02 |
| 3 | Thumbnail episode (16:9 + 9:16), juga dari Flow | `import-flow <folder>` | 02 |
| 4 | Narasi + outro channel | `tts`, `channel-tts` | 03 |
| 5 | Lapisan suara | `sound-import <folder>` | 04 |
| 6 | Preview bab 1 → **persetujuan user** | `build --beats <bab1>` (+ `--vertical`) | 05 |
| 7 | Episode penuh | `build`, lalu `build --vertical` (satu per satu) | 05 |
| 8 | Cover part IG/FB + Threads | otomatis di `build --vertical`; `covers`, `threads` | 05, 07 |
| 9 | Review teknis + **cek visual oleh kamu** | otomatis setelah build; `review` | 06 |
| 10 | Paket upload + caption | lihat tabel di 07 | 07 |

Sebelum mulai baca `references/08-lessons.md` — semua bug di sana sudah pernah terjadi.

## Output Contract (per episode, di `stories/<slug>/episodes/epXX/`)
- `output/epXX.mp4` (YouTube, 1920x1080, −14 LUFS ±1, true peak ≤ −1 dBTP) + `epXX.srt` + `description.txt` (chapter)
- `thumbnail/thumbnail_16x9.jpg` (1280x720, < 2 MB) dan `thumbnail_9x16.jpg` (1080x1920)
- `output/vertical/epXX.mp4` (TikTok) + `epXX_partN.mp4` (IG/FB, ≤ 3 menit, tiap part −14 LUFS, ≤ −1.5 dBTP)
- `output/vertical/covers/epXX_partN_cover.jpg` + `covers_sheet.png`; `captions.txt`
- `output/threads/babN.md` + `images/`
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
8. Angka yang kamu laporkan (durasi, LUFS, ukuran file, jumlah beat) harus dari output perintah atau ffprobe.
9. Bahasa ke user: ikuti user (biasanya Indonesia santai). Laporan singkat: apa yang jadi, path file, apa yang perlu user lakukan.


## Permanent Production Direction (Founder ACC, 12 Des 2026)
1. Pertahankan Production V3: Three.js 3D blocking (Bil, 24 Des 2026, menggantikan Blender) → visual generation → animation → assembly.
2. Actual Jahitan/Sumur frames sebagai brand visual authority.
3. Konsistensi rendering, karakter, material, proporsi, properti dan environment sepanjang episode.
4. Karakter, objek dan environment harus terasa menyatu. Hindari kesan animasi tempelan, floating, sliding atau gerakan tidak natural.
5. Perhatikan contact shadow, interaksi fisik, arah cahaya, perspektif dan depth.
6. Hindari perubahan anime, painting dan photorealistic treatment antar-shot.
7. Camera movement harus punya fungsi naratif. Hindari excessive push-in.
8. QC source still sebelum animation.
9. QC motion, adjacent shots, dan film utuh setelah assembly.
10. Burned-in subtitle wajib untuk seluruh Shorts.
11. Jangan korbankan continuity dan storytelling demi koreksi style.

## Cinematography direction (Founder, 14 Des 2026, dari Pintu Belakang)
- Excessive push-in adalah recurring creative defect; wajib diperbaiki produksi berikutnya.
- Three.js 3D blocking untuk merancang posisi, angle, komposisi kamera, bukan hanya spatial continuity (Bil, 24 Des 2026).
- Storyboard menentukan shot size, angle, movement, subject action, narrative purpose per shot.
- Variasikan wide, medium, close-up, extreme close-up, POV, OTS, low angle, high angle, top-down, insert.
- Locked-off camera bila gerakan karakter/perubahan environment cukup membangun ketegangan. Kamera tidak harus bergerak tiap shot.
- Pan, tilt, lateral tracking, pull-back, push-in selektif. Hindari pengulangan medium-wide ke close-up via push-in.
- Evaluasi variasi kamera rangkaian film utuh, bukan per shot. Pertahankan visual consistency + spatial continuity.

## Retention direction (Founder, 14 Des 2026, dari data aktual semua platform)
Target tiap konten: stayed to watch minimal 90%, APV minimal 90%. Rekor channel 85,6% (Juru Kunci Eps 1 Part 2); rata-rata 69,2%. Klasifikasi tiap konten D+1 dari grafik retention asli: bad hook (jatuh di awal lalu datar), bad video (jatuh ke nyaris nol), bad value (jatuh di tengah), one bad moment (turun satu tangga di satu titik), bad CTA (sehat lalu jatuh di ujung), going viral (drop awal <10% lalu melandai). Diagnosis masuk ke naskah berikutnya.

### Pre-production (maksimalkan sebelum generate apa pun)
- Seleksi premis: anomali harus kebayang visual dalam 2 detik; judul orang pertama + benda konkret + anomali. Premis abstrak/imperatif tidak diproduksi (Jangan Jawab Panggilan stayed 20%).
- Uji "terus kenapa?" (Bil, 14 Des 2026): judul, kalimat hook, dan teks thumbnail harus kemustahilan, bukan kejadian. Kalau penonton bisa menjawabnya sendiri ("uangnya basah, paling keujanan"; "piringnya bersih, paling dicuci"; "pintu terbuka lagi, paling angin"), hook gagal dan tidak ada alasan klik/nonton. Kemustahilan hanya bisa diselesaikan dengan nonton: "PENUMPANGNYA HILANG", "PESANAN RUMAH KOSONG", "SUDAH DIPAKU TERBUKA LAGI", "DITEBANG MASIH ADA".
- Script breakdown per beat dengan fungsi retention: cold open anomali (0-2 dtk), janji judul terucap di kalimat pertama, eskalasi/informasi baru tiap 15-20 dtk, midpoint putaran, ending bayar janji + loop ke kalimat pertama. Tanpa pembuka biografi/lokasi.
- Durasi TIDAK dipatok minimal/target kaku (Bil, 14 Des 2026, setelah study retention/hook): durasi mengikuti kebutuhan cerita dan kekuatan hook-buildup-payoff, bukan angka. Data lama sebagai konteks saja: Tikar 110 dtk stayed 76,1% subs +9, Jejak micro 36 dtk APV 90,7% tapi stayed 54,1%, Jahitan 177 dtk stayed 81,2% APV 83%. Yang menentukan bukan panjang, tapi tidak ada detik mati: tiap 15-20 dtk informasi/eskalasi baru, potong biografi dan pengulangan. Cerita selesai lebih cepat = selesai, jangan dipanjangkan demi durasi; cerita butuh panjang = panjangkan asal retention dijaga.
- Bahan belajar Bil 14 Des 2026 malam (5 reel creator-education; catatan `~/workspace/ai-circle/retention-study/BAHAN-BELAJAR-14DES-MALAM.md`): story loop = stakes satu kalimat, pertanyaan eksplisit tertanam sebelum detik 5, twist mengganti penjelasan yang diduga, ending re-hook bukan penutupan penuh. Progress counter terlihat untuk cerita aturan/pertanda (pantangan 1/3 sampai 3/3). Cumulative repetition: pengulangan pola dengan satu elemen baru tiap putaran (malam pertama, malam kedua ditambah...). Caption baris pertama = lore ekstra/rehook yang tidak ada di video, bukan pengulangan judul; waktu baca caption adalah watch time saat loop. CTA satu aksi setelah payoff, pilihan biner; keyword-untuk-freebie dilarang kecuali ada lead magnet nyata. House grade konsisten (sickly green, crushed blacks, day-for-night, lifted blacks) supaya thumbnail dikenali sebelum teks terbaca.
- Storyboard/shot list: shot pertama close-up anomali (hero prop/wajah besar, kontras), bukan establishing wide. Tiap shot punya narrative purpose + alasan penonton tidak swipe.
- Casting suara per karakter + preview ACC tetap berlaku; tempo 110-130 wpm, tanpa jeda mati di awal.

### Production (maksimalkan saat generate)
- Clip pertama adalah hook: gerakan atau perubahan visual sejak frame pertama, subjek besar di frame, hero-frame sebagai input utama.
- Variasi kamera sesuai cinematography direction; locked-off hanya bila perubahan environment/karakter yang menahan.
- QC source still + motion seperti biasa, ditambah cek frame 0,5 dtk: anomali sudah kelihatan? Kalau belum, clip pertama diganti sebelum assembly.

### Post-production (maksimalkan di assembly)
- Narasi mulai 0,00 dtk, SFX/ambience masuk sejak frame pertama, tidak ada silence pembuka.
- Subtitle burned-in besar dan terbaca; kalimat hook tampil penuh di 2 detik pertama.
- Pacing: potong dead air antar beat, eskalasi visual/audio tiap 15-20 dtk, ending tanpa outro panjang, kalimat terakhir menyambung ke hook (loop).
- Loudness -14 LUFS ±1, TP <= -1,5 dBTP; publish.md format Jahitan/Sumur; Drive maks 4 file.
- Thumbnail (arah Bil, 14 Des 2026, dari study case Jahitan Terakhir; menggantikan kekakuan LOCK v13): dibuat di Google Flow supaya font, warna, dan lukisan menyatu (akun Kemenyan Malam boleh, generate gratis). Font bebas, jangan terpaku satu gaya; thumbnail long Juru Kunci hanya referensi rasa, bukan template/acuan. Dirancang per cerita dengan satu tujuan: penonton ngeklik. Prinsip tetap: teks kemustahilan lolos uji "terus kenapa?" (bukan kejadian, bukan judul penuh), besar dan terbaca di ukuran kecil, kontras, satu fokus, visual menunjukkan kontradiksinya dalam satu frame (mis. tunggul di luar jendela + bayangan utuh di dinding). Ejaan teks diverifikasi huruf per huruf dari gambar hasil, bukan dari prompt. Gaya penulisan judul mengikuti referensi Nirmala Project (Bil, 14 Des 2026): frasa pendek 2-3 kata, benda/konsep misterius, bukan kalimat lengkap (KELIM BERLUMPUR, PENUMPANG HILANG, RUMAH KOSONG, PINTU DIPAKU, BAYANGAN POHON, POS RONDA, JEJAK PLAFON); yang diikuti kalimatnya, BUKAN layout thumbnail referensi (tanpa nama channel kecil, tanpa subjudul, tanpa pita gradasi). Posisi teks prefer ATAS frame, bukan bawah (ketutup UI platform). Font bebas, tidak harus serif, tapi wajib berkarakter dan menyatu dengan lukisan: lettering lahir dari cerita (menetes lumpur, amber basah, enamel retak, papan berserpih, ranting, kuas lentera); font sans putih polos generik DITOLAK Bil ("Fontnya kenapa gitu", 14 Des 2026). Standar rasa disetujui Bil ("Boleh Boy", 14 Des 2026): contoh lolos `~/workspace/ai-circle/retention-study/thumbnail-recreate-flow-v4/` (7 thumbnail). Thumbnail konten yang sudah publish tidak diubah tanpa perintah Bil; recreate hanya untuk study. Posisi cover TikTok WAJIB diverifikasi di preview grid sebelum simpan (Bil, 16 Des 2026, setelah RUMAH KOSONG/PINTU DIPAKU/BAYANGAN kepotong di grid): zoom out/geser turun sampai seluruh teks terbaca utuh dengan margin atas, presisi sejajar thumbnail lain; jangan simpan cover yang teksnya kepotong.

### Distribution + measurement (maksimalkan setelah live)
- Semua platform tayang bareng 17:00 WIB: YouTube, TikTok, FB+IG+Threads via Meta Business Suite. Pengecualian tes sekali jalan yang di-ACC Bil 16 Des 2026: Absen Nomor Terakhir Sabtu 19 Des, FB+IG 19:00 WIB, YouTube+TikTok tetap 17:00, buat ngukur jam audiens FB paling aktif Sabtu. Bukan aturan permanen, jangan digeser tanpa ACC Bil. Pinned comment pertanyaan teori di semua platform, related video Juru Kunci Part 1, reply komentar yang masuk.
- D+1 dan D+3 ukur umur setara di semua platform: views, stayed, APV, AVD, subs/follows, likes/comments/shares/saves. Klasifikasikan ke enam kategori grafik di atas, catat di tracker, diagnosis jadi input pre-production berikutnya.
- Format selang-seling (keputusan Bil 16 Des 2026, dari brainstorm Page Assistant FB + Ask Studio YouTube; playbook `~/workspace/ai-circle/page-assistant/PLAYBOOK-MULTIPLATFORM-2026-12-16.md`): FB maunya reel 30-45 dtk dan jatuh di atas 1:50, YouTube Shorts terbukti menang 1:50-2:45. Satu durasi buat semua platform mengorbankan satu platform, jadi mulai setelah antrean Bayangan/Absen/Telepon (under-60), hari bergantian format pendek under-60 dtk (satu anomali satu aturan) dan format panjang 1:50-2:45 (part Juru Kunci eps5/eps6 masuk slot panjang). Market QC umur setara per platform per format, nilai mana yang worth it di platform mana dulu, baru kunci strategi durasi permanen dari data itu. Aturan lama micro maksimal 1x/minggu digantikan pola ini. Caption ramping dua platform: 2 kalimat + 1 pertanyaan biner + 3-5 hashtag, tanpa link YouTube di FB, tanpa kapital/emoji berlebihan.

## Pembelajaran terakhir wajib diterapkan (Bil, 16 Des 2026)
"Format terbaru kita udah bagus menurut gua. Kedepannya produksi apapun pake pembelajaran kita terakhir ya Boy. Percuma kita belajar tapi ga diterapin."
Setiap produksi Kemenyan Malam berikutnya, long maupun short, wajib menerapkan seluruh pembelajaran terakhir: satu anomali satu aturan satu payoff untuk under semenit, hook impossibility lolos tes "terus kenapa", premis visual 2 detik pertama, narasi 0,00, eskalasi 15-20 detik, ending payoff + loop, durasi mengikuti cerita tanpa padding, thumbnail Flow 2-3 kata menyatu lukisan, format 3D blocking Three.js untuk desain kamera/komposisi (Bil, 24 Des 2026), variasi shot tanpa push-in berulang, zero re-show, voice preview ACC, Visual Consistency QC, Maker QC defect apa adanya keep-vs-regenerate, Market QC D+1/D+3 klasifikasi retensi. Pembelajaran baru yang terbukti langsung masuk daftar ini, bukan berhenti di catatan.

## Studi Shorts 1K (video mq-lTGn-ykM, dipelajari 16 Des 2026)
77% sebaran views dijelaskan format/ide channel, bukan setting. Format harus dipahami 1 detik dan diulang dengan ide baru; topik acak/gaya berganti = kalah. QC wajib tes frame pertama tanpa suara: paham apa yang terjadi dan kenapa aneh sebelum narasi? Jam posting/hari/durasi ideal/hashtag pengaruhnya kecil, jangan jadikan kambing hitam. Hit beruntun: setelah hit 3-5x median channel, 5 video berikutnya format sama twist baru; flop beruntun ganti ide bukan jam. Baseline = median 20 Short terakhir, hit = 3x median, masuk Market QC. 20-30 video tanpa hit nyata = evaluasi ganti ide.

- Formula FB yang dipertahankan (feedback Facebook, Bil 17 Des 2026): misteri rumah tangga 1 kalimat + eskalasi 3 tahap + twist haru keluarga. Pintu Belakang 27,7 ribu views FB dalam <7 jam (durasi 153 dtk) jadi bukti awal formula ini jalan di FB dan melemahkan asumsi FB selalu jatuh di atas 1:50. Audit antrean 17 Des: Pohon/Bayangan/Telepon tes parsial (twist haru belum penuh), Absen kontrol (bukan rumah tangga/keluarga), jadi tes formula murni 3/3 wajib naskah baru setelah Telepon, ditulis memenuhi 3/3 sejak brief; jangan sebut antrean 17-20 Des tes formula penuh.
