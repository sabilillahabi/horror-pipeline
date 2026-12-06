# Master Improvement Plan V2 — Kemenyan Malam

Tanggal: 7 Desember 2026
Status: **Development backlog — disetujui untuk didokumentasikan, bukan persetujuan implementasi seluruh perubahan.**
Sumber: production test Kopi Pahit Pos Ronda (PCHKM), Juru Kunci Ep. 1 Remake Part 1–4 (horror-pipeline), feedback Sabil, Aboy, Agoy, dan Jepeng.

## Keputusan founder (scope lock)

- Kedua video adalah production test, bukan deliverable yang harus diperbaiki. Pertahankan versi yang ada sebagai baseline dan regression case. **Tidak ada regenerate, remake, re-render, atau revisi video test.**
- Fokus pada root cause dan perbaikan permanen pipeline untuk produksi berikutnya. Pertahankan brand, karakter, art/style lock, voice lock, dan keputusan yang sudah disetujui.
- Audit kode dan aturan aktual dahulu. Gunakan modul yang sudah ada; hindari duplikasi, merger repo, refactoring besar, dan overengineering tanpa kebutuhan.
- Dokumen ini adalah backlog, bukan pengganti kontrak produksi aktif. Jika ada konflik dengan aturan aktif, ajukan perubahan yang eksplisit untuk approval Sabil.
- Prioritas P0 = fondasi/risiko kritis; P1 = kualitas dan efisiensi; P2 = optimasi lanjutan. Prioritas adalah usulan yang harus divalidasi berdasarkan kondisi aktual.

## A. Shared improvements (kedua repo)

| ID | Prioritas | Improvement | Acceptance criteria |
|---|---|---|---|
| A01 | P0 | Story-driven duration | Durasi one-shot dan jumlah kata/scene mengikuti cerita, tanpa target minimum/maksimum editorial kaku 2:30–2:50. Batas teknis format publikasi tetap dihormati; jika cerita melampaui format, pilih format yang sesuai, bukan memaksa narasi atau visual. |
| A02 | P0 | Permanent Three-Layer QC | Technical, Creative, Market QC memiliki status dan bukti terpisah; Technical PASS tidak menyiratkan Creative PASS. Technical dan Creative sebelum publish, independent review dan approval Sabil; Market setelah publish, dengan hipotesis audience/packaging sebelumnya. |
| A03 | P1 | Narrative formula variation | Formula anomali–penyangkalan–eskalasi–double twist hanya referensi, bukan pola wajib. Pilih struktur sesuai cerita (slow-burn, mystery, psychological, folklore, tragedy, supernatural encounter, non-linear, open-ended, dll.). Hook, payoff, kausalitas, dan de-slop tetap dievaluasi tanpa menyeragamkan semua naskah. |
| A04 | P1 | Visual pacing standard | Audit perubahan bermakna dalam shot (aksi, ekspresi, informasi, framing). Target 3–4 detik bukan kewajiban hard cut. Hold suspense yang disengaja diperbolehkan. Pilot 150 detik/14 shot (rata-rata ~10,7 detik) perlu dianalisis berdasarkan variasi internal, bukan dianggap otomatis melanggar. |
| A05 | P0 | Audio-visual synchronization | Rencanakan shot coverage dari durasi audio aktual; seluruh beat tercakup tanpa audio terpotong, freeze akhir yang tidak disengaja, atau loop identik otomatis. Jeda/hold yang disengaja dicatat. Jangan memaksa tempo narasi agar sesuai aset pendek. |

### Three-Layer QC (target operasional bersama)

1. **Technical QC**: integritas media, durasi dan coverage AV, speaker/timing, unintended freeze/silence, FPS/CFR/encoding, resolusi/orientasi, audio loudness/peak, subtitle overlap/duplikasi/readability/timing, mapping beat/asset dan render integrity. Gunakan tes deterministik yang sudah tersedia jika memungkinkan.
2. **Creative QC**: story, hook/payoff, pacing, variasi shot, staging, acting, character/style lock, wardrobe, prop state, plot continuity, narrative-visual alignment, camera reveal timing, atmosfer. Review frame dan playback pada beat relevan; contact sheet saja tidak cukup untuk menilai gerak/audio. Independent reviewer bukan pembuat video; catat bukti timestamp, severity, alasan dan keputusan Sabil. Jangan klaim sudah menonton/mendengar jika belum.
3. **Market QC**: hipotesis audience dan packaging sebelum publish; setelah publish evaluasi CTR bila tersedia, retention, average view duration, completion, engagement, returning viewers dan komentar. Catat format, sumber data, periode dan ukuran sampel; status NOT EVALUATED bila belum ada data. Data menjadi masukan produksi berikutnya, bukan skor AI pengganti pasar.

## D. Repository management & continuous improvement

- Selaraskan README dengan aturan aktif (RULES/SKILL/references); tandai panduan legacy. Production profiles yang jelas untuk one-shot, serial, long-form, orientasi, dan production mode; bedakan batas teknis dari preferensi kreatif.
- Pertahankan sumber acuan brand, character bible/master reference, asset library dan voice lock; gunakan file yang sudah ada. Aset boleh reuse; hindari klip identik tanpa tujuan naratif.
- Dokumentasikan keputusan, lessons learned, regression cases, status QC, acceptance criteria, dan bukti verifikasi. Tidak perlu repo baru. Jangan commit rahasia, token atau file media besar yang tidak dibutuhkan.
- Ukur waktu/biaya produksi, jumlah revisi dan bottleneck. Prioritaskan fitur yang menjawab masalah nyata. Produce → Publish → Measure → Improve untuk produksi baru, bukan video test.
- Market validation belum terbukti; jangan menjadikan skor internal atau QA teknis sebagai bukti minat pasar.

## E. Assessment sebelum implementasi

PIC repo mengaudit kondisi aktual dan mengembalikan Current State Assessment, Gap Analysis, Root Cause Analysis, Proposed File/Module Changes, Prioritized Development Backlog, Acceptance Criteria, Regression Test Plan, Performance Benchmark Plan, risiko dan dependensi. Petakan tiap ID ke file/fungsi yang relevan dan status Already Implemented / Partial / Missing / Conflict / Not Applicable. Beri bukti commit/file/hasil tes. Jangan menerima rekomendasi tanpa verifikasi.

Urutan: audit & alignment → approval Sabil → P0 → P1/P2 berdasarkan dampak → regression check pada fixture/produksi baru → QC dan evaluasi pasar. **Jangan mengubah video test.** Tidak ada perubahan kode atau aturan aktif sebelum implementation plan disetujui Sabil.

Prinsip: Story drives duration. Emotion drives acting. Narrative drives visuals. Intention drives camera. Quality drives production.

## C. horror-pipeline-specific improvements

PIC usulan: Aboy; independent review oleh Agoy atau Jepeng, final approval Sabil.

| ID | Prioritas | Improvement | Acceptance criteria |
|---|---|---|---|
| C01 | P0 | Integrate 3D blocking production mode | Jadikan workflow resmi repo: story/script → character/style lock → audio & beat timing → storyboard/3D blocking → shot list & asset generation → scene animation → assembly/sound → Technical + Creative QC. Pertahankan workflow lama yang masih berguna. |
| C02 | P0 | Character and art style preservation | Gunakan karakter/aset video lama sebagai master reference; wajah, usia, proporsi, kostum, tekstur dan dark semi-realistic painting tetap konsisten. 3D blocking mengatur ruang/kamera, bukan mengganti identitas menjadi manusia fotorealistik. |
| C03 | P1 | Cinematic storytelling/reveal | Kamera tidak membocorkan informasi sebelum dramatic beat. Untuk Sumirah: kamera dari belakang, Sumirah menoleh lalu senyum sebagai reveal; jangan orbit memperlihatkan wajah sebelum menoleh. Terapkan prinsip ke twist lainnya. |
| C04 | P1 | Show, don't tell & text cards | Visualkan Mbah Karto menjelaskan aturan pada Bayu sampai selesai; Bayu membaca/membuka halaman buku, reaction/insert seperlunya. Text card untuk kebutuhan naratif sah, bukan pengganti adegan yang belum ada; jangan menduplikasi teks card lewat subtitle. |
| C05 | P0 | Dialogue and lip-sync policy | Voice-over/internal monologue tidak butuh bibir bergerak; dialog langsung lip-sync hanya jika meyakinkan. Jika tidak, pilih mulut diam dengan OTS/reaction/insert/framing yang masuk akal, bukan gerak bibir acak. Sinkron speaker, start/end dialog, acting. |
| C06 | P0 | Scene, character and prop continuity | Shot manifest/checklist meliputi character whitelist, wardrobe, lokasi/waktu, identity detail, prop ownership/location/state serta aksi transisi. Tidak ada klip/karakter asing, morph, atau plot contradiction. Teks penting dibuat terkendali, bukan teks generator acak. |
| C07 | P1 | Scene reuse policy | Sebisa mungkin tidak ada klip/scene identik berulang dalam satu Short/long-form, kecuali callback yang disengaja. Reuse environment, model, prop dan lighting diperbolehkan; variasikan shot/aksi/framing sesuai cerita. |
| C08 | P0 | Narration integrity | Cegah pengulangan kalimat tidak sengaja, audio cut, urutan dialog salah, delay visual dengan speaker audio. Cek naskah, TTS actual dan assembly; intentional repetition dicatat. |

### Juru Kunci Ep. 1 production-test evidence (regression cases, bukan daftar revisi video)

Empat part, full assembly 14:12 menurut Aboy/Agoy; baseline visual Jepeng 14:10 dari empat file, bukan full assembly. Feedback gabungan:
- Part 1: Sumirah seharusnya dishot dari belakang sampai menoleh dan senyum (C03). Teks 'Jakarta' karangan di layar HP (C06). Text card yang sudah terbaca jangan diberi subtitle duplikat (C04/A02).
- Part 2 01:19: audio terpotong; 02:52 freeze 8 detik, 03:33–03:50 freeze 17 detik. Beat b038b audio 24,8 detik vs aset 10 detik; perlu shot coverage dari actual TTS, bukan still akhir (A05/C08). 03:01 klip pemakaman siang nyasar (C06). Eksposisi terlalu repetitif; variasi reaction/insert (A04/C07).
- Part 3 01:10: kakek salah; b061 subtitle 0,26 detik (C06/A02). Tiga larangan: visual Mbah Karto menjelaskan ke Bayu, bukan rangkaian kartu teks (C04).
- Part 4 02:09: tusuk konde masih nancep ketika twist mengatakan hilang; sesaji tiba-tiba di tangan Bayu padahal di tanah, butuh aksi mengambil atau transisi jelas; 02:28–03:09 Sekar morph mukena (C06).
- Lintas part: wajah Bayu/Sekar belum terkunci, style drift ke manusia fotorealistik, baju Mbah Karto berubah saat memberi kunci, bapak-bapak asing muncul saat Bayu hanya berdua dengan Mbah Karto, tangan Bayu saat mengeluarkan buku dari laci terlihat keriput (C02/C06).
- Lintas part: mulut kurang sinkron; Mbah Karto masih diam saat audio sudah mulai (C05/C08). Narator mengulang 'di sekelilingnya' 2x (C08). Banyak akhir shot still karena klip lebih pendek dari narasi (A05). Klip reuse identik (C07). Bayu membaca buku perlu visual baca/balik halaman dan close-up, bukan terus text card (C04).
- Minor: style jump, gibberish buku/kalender, jam stuck 11:00 (bila relevan untuk cerita), subtitle double (C06/A02).
- Pertahankan: hook makam, atmosfer, world building, tiga larangan, palette, voice acting Mbah Karto/Sekar dan subtitle secara umum. Full -14,54 LUFS dan audio aman dilaporkan Aboy/Agoy, bukan hasil pengukuran ulang Jepeng; ada masalah lokal audio cut meski loudness keseluruhan aman.

### Baseline repo yang perlu dipertahankan/diverifikasi

README dan SKILL pada main sudah mendokumentasikan review teknis/visual, approval, story.yaml character reference, Gemini TTS, review sheet, duration/subtitle checks, dan cache. README masih memuat panduan legacy (reuse/crop) sedangkan SKILL mengatur nol reuse identik; rapikan konflik, bedakan aset reuse dengan klip identik. Audit aturan orientasi one-shot/serial dan target durasi part; verifikasi apakah part blocking yang melebihi batas internal Shorts memang dimaksudkan untuk publikasi vertikal. 3D blocking belum terintegrasi menurut feedback Sabil; audit kode/branch terkait sebelum menyimpulkan gap final. Jangan membuat ulang QC yang sudah ada; pisahkan technical dan creative status. Review dokumentasi sebelumnya bukan audit kode/test suite.
