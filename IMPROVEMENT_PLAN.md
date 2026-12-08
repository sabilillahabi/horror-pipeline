# Master Improvement Plan V3 — Kemenyan Malam

Tanggal: 7 Desember 2026
Status: **APPROVED WITH MINOR CORRECTIONS - LANJUT IMPLEMENTASI** - keputusan Sabil, direview Jepeng.
Sumber: production test Kopi Pahit Pos Ronda (PCHKM), Juru Kunci Ep. 1 Remake Part 1–4 (horror-pipeline), feedback Sabil, Aboy, Agoy, dan Jepeng.
Keputusan V3: Discord #general, 7 Des 2026 ~16:10 WIB — pesan 1579424890891669595 (Part 1/2) dan 1579425140435853313 (Part 2/2).
Audit Jepeng: 7 Des 2026 ~17:20 WIB, Discord #general - pesan 1579443619662794853 (7 koreksi) dan 1579443659307491381 (8 acceptance criteria tambahan). Verdict: APPROVED WITH MINOR CORRECTIONS - LANJUT IMPLEMENTASI. Koreksi audit diterapkan di dokumen ini (decision log baris 11-19); final release tetap menunggu audit Jepeng + ACC Sabil.
Audit dasar: `~/workspace/ai-circle/assessments/horror-pipeline-assessment-draft.md` (Aboy, 7 Des 2026, audit repo di HEAD `e867808`).
Versi sebelumnya: V2 (7 Des 2026, backlog hasil konsolidasi Jepeng). V3 menggantikan V2 sebagai dokumen backlog yang berlaku.

## Decision log — apa yang berubah dari V2 ke V3

| # | Keputusan V3 | Dampak terhadap V2 |
|---|---|---|
| 1 | Status naik dari backlog yang didokumentasikan menjadi **APPROVED WITH CONDITIONS**. | Implementasi boleh dimulai bertahap, commit terpisah, dengan regression test, acceptance criteria, dan benchmark. Bukti implementasi, hasil tes, dan unresolved issues dilaporkan untuk audit Jepeng dan approval Sabil. |
| 2 | **A01–A04 menjadi guidance, bukan kewajiban.** Durasi, jumlah kata, dan formula mengikuti kebutuhan cerita. 2:55 tetap batas internal Shorts yang keras, bukan target naratif. Aturan perubahan visual 3–4 detik menjadi panduan; intentional hold diperbolehkan; sesuaikan per repo. | V2 sudah mengarah ke sini, tetapi assessment menemukan premis A03/A04 tidak ada di aturan aktif (tidak ada formula wajib anomali–penyangkalan–eskalasi–double-twist; tidak ada aturan 3–4 detik). V3 menetapkan reframing-nya: jangan mengadopsi formula wajib; catat sebagai rule note, bukan fitur kode. |
| 3 | **A05 ditegaskan:** shot coverage dari durasi TTS aktual; cegah freeze, loop, dan truncation yang tidak disengaja. | V2 sudah memuat A05; V3 menambahkan penekanan dan mengikatnya ke C01 (integrasi assembly harus menghilangkan freeze, bukan sekadar mendokumentasikannya). |
| 4 | **Shared P0 baru: A06–A09.** A06 Whisper word timing; A07 TTS integrity; A08 Final loudness validation; A09 Continuity Manifest. | Baru di V3. Assessment sudah mengusulkan ketiganya sebagai gap tanpa ID (M1, M2) dan C06/C08; V3 mengangkatnya menjadi shared P0 dan melipatnya: M1 → A06, C08 → A07, M2 → A08, C06 → A09 (lihat §Backlog). |
| 5 | **Aturan validasi A06–A09:** validasi WAV terhadap approved script sebelum lock; validasi mix final terhadap script; cache transkrip; flag fallback/error; jangan otomatis mengganti naskah; ukur LUFS −14 ±1 dan TP ≤ −1.5 dBTP pada file final setelah seluruh pemrosesan. | Baru di V3. Catatan: V3 memperketat ambang TP menjadi ≤ −1.5 dBTP — assessment (§6, P0-3) memakai ≤ −1.2 dBTP; V3 yang berlaku. |
| 6 | **Three-Layer QC dipermanenkan** dengan aturan yang mengikat (lihat §B). | V2 memuat A02 sebagai target operasional; V3 menjadikannya permanen dan mengikat, termasuk status PENDING_REVIEW dan NOT_EVALUATED. |
| 7 | **C04 klausul 2 DIPUTUSKAN (settled):** hindari subtitle duplikat; aksesibilitas via subtitle terpisah. Ini menggantikan `references/01:107`. | V2 mencatat C04 klausul 2 sebagai konflik yang menunggu keputusan Sabil (assessment §2.2 C04, §2.4 R8). Keputusan sudah ada: klausul 2 berlaku. Perubahan aturan di `references/01:107` dicatat sebagai required rule change di §D — file aturan itu sendiri TIDAK diubah oleh dokumen ini. |
| 8 | **C01–C08 disetujui dengan spesifikasi V3** (lihat §C). C01: integrasikan assembly tanpa freeze/replay identik — dokumentasi saja tidak cukup. | V2 memuat C01–C08 sebagai usulan; V3 menyetujui backlog-nya dan mewajibkan C01–C08 plus shared P0 (A06–A09) tuntas sebelum produksi 3D blocking berikutnya. |
| 9 | **Shared schema dikunci sebelum coding** (`references/15-shared-schema.md`). | Baru di V3. Skema mencakup QC, character, wardrobe, props/state/owner/location, posture, location_time, action/transition, shot_type, eyeline, intent, reveal. |
| 10 | **Alignment V3 poin 7** (dokumentasi, decision log, production profiles, reusable asset library, tracking waktu/biaya + jumlah revisi; gunakan fitur existing, hindari overengineering) dicatat sebagai adopted vs deferred di §D. | Baru di V3. |
| 11 | **Audit correction 1 (Jepeng, 7 Des 2026): C01 assembly integration + end-to-end acceptance run WAJIB selesai sebelum produksi 3D blocking berikutnya**, meski slice-nya tercatat P1/P2. | P0-8 baru ditambahkan di §F; P1-1 dipromosikan ke P0-8; P2-4 digabung ke P0-8. |
| 12 | **Audit correction 2: A07 - rasio word-count 0,6-1,6 bukan satu-satunya indikator.** Validasi isi (missing/extra words), false start, dan repetition; review transkrip Whisper yang ambigu. | Baris A07 di §A dan acceptance P0-1 di §G diamendemen. |
| 13 | **Audit correction 3: shared schema - intent wajib per shot; reveal type dan timing dipisah secara terstruktur; kunci casing field, enum, dan severity lintas repo.** | Perubahan skema di `references/15-shared-schema.md` (§2.9, §2.10, §4 baru). Keputusan dicatat di sini. |
| 14 | **Audit correction 4: release gate - Technical/Creative wajib PASS; missing QC, PENDING_REVIEW, NEEDS_FIX, dan invalid status memblokir publish; jangan override kegagalan teknis.** | Aturan gate §B dan acceptance P0-5 di §G diamendemen. |
| 15 | **Audit correction 5: regression - fixture lama yang cacat harus terdeteksi; fixture baru yang benar harus PASS.** | §H diamendemen. |
| 16 | **Audit correction 6: verifikasi subtitle timing pada setiap output final, termasuk vertical yang punya hook/edit berbeda.** | Baris A06 di §A, P0-2 di §F/§G diamendemen. |
| 17 | **Audit correction 7 (PCHKM-side): standar final FPS PCHKM berlaku sejak awal, bukan menunggu optimasi B05.** | Dicatat sebagai cross-repo alignment note di §I. |
| 18 | **8 acceptance criteria tambahan dari audit detail Jepeng** (QC binding ke versi/hash output, missing continuity data, verifikasi proportional subtitle fallback, deteksi freeze, reuse identik sepanjang video, loudness semua output final, integration test, tracking lead time). | Didaftar lengkap di §G sebagai "Audit acceptance criteria (Jepeng, 7 Des 2026)". |
| 19 | **Proses (audit Jepeng): tidak perlu assessment atau approval per commit lagi selama sesuai scope;** eskalasi hanya untuk blocker, perubahan arsitektur, perubahan founder decision, atau penurunan kualitas. Progress report: Completed / In Progress / Remaining + commit SHA + test results + blockers + production readiness. Prioritaskan kesiapan produksi; jangan memperluas scope R&D tanpa alasan kuat. Final audit Jepeng membedakan status Documented, Implemented, Unit Tested, Integration Tested, Output Verified. | Proses kerja diperbarui; tidak ada perubahan backlog dari baris ini. |
| 20 | **P1-4 re-check tiga larangan ep01 (8 Des 2026):** keenam beat `text_card` ep01 diperiksa ulang terhadap C04 klausul 1 dan semuanya lolos. b009 penanda lompat waktu (bukan adegan); b041/b042/b045 teks tiga larangan (kartu sebagai cetakan kata per kata, adegan Mbah Karto menjelaskan dimainkan di b040/b043/b044/b046); b061 kutipan kalimat dari buku (kartu itu sendiri isi tulisannya); b078 kartu Bersambung + jadwal (`long_only`, info meta). Tidak ada kartu yang menggantikan adegan yang bisa dimainkan; tidak ada temuan terbuka; naskah tidak diubah. | Aturan klausul 1 ditambahkan di `references/01-story-and-script.md` (bagian Aturan script.yaml, sebelum aturan klausul 2). |
| 21 | **FORMAT LOCK (Bil, 8 Des 2026 ~17:00 WIB): V3 + 3D blocking (Blender) + generator video Muse adalah satu-satunya mode produksi.** ComfyUI/Kaggle PENSIUN dan tidak lagi dipakai di produksi; mode serial Flow-stills + Ken Burns PENSIUN sebagai jalur produksi. Koreksi fakta: remake ep01 memakai Blender blocking + generator video Muse (bukan ComfyUI, native 704x1248 24 fps 10,0 dtk, maks 6 klip/ronde); ComfyUI/Wan di Kaggle hanya dipakai one-shot Kemenyan Menyala dan JJP. **Urutan produksi: remake ep04 dulu, baru ep05, format sama.** Rencana stills ep05 SUPERSEDED (0 gambar di-generate); versi stills ep04 tetap seperti adanya. Video panjang 16:9 untuk mode blocking masih pertanyaan terbuka (assembly blocking terbukti mengeluarkan part + full vertikal). | `references/13` (§2, §3, §8: engine one-shot jadi 3D blocking + generator Muse), `references/14` (status jadi format terkunci + urutan produksi), `SKILL.md` (deskripsi, Tahap 0, mode produksi, profil, aturan 7), `references/02` + `references/05` (catatan lock), `rules/motion-prompts.md` baru (ganti `rules/wan-motion-prompts.md`, dipertahankan sebagai stub penunjuk). Workflow ComfyUI (`workflows/wan22_*.json`) tinggal sebagai arsip, tidak direferensikan aturan mana pun. |
| 22 | **Creative production reset (Sabil, 9 Des 2026):** shot duration, camera language and editing serve story, not source generator duration; maker owns routine creative corrections; validate critical actions/reveal before bulk generation. Foto Keluarga remains an archived experiment; Jahitan Terakhir is the next one-shot Shorts pilot. | `rules/cinematography.md`, `rules/editorial-pacing.md`, `rules/motion-prompts.md`, `SKILL.md`, references 01/06/13/14, and story-specific `stories/jahitan-terakhir/production-brief.md`. Docs/policy only, not proof of new code capabilities or production quality; legacy overflow cover remains prohibited for new work, even while code may still offer it. V3 independent QC + founder release gate unchanged. |

## Keputusan founder (scope lock — tetap berlaku di V3)

- Kedua video adalah production test, bukan deliverable yang harus diperbaiki. Pertahankan versi yang ada sebagai baseline dan regression case. **Tidak ada regenerate, remake, re-render, atau revisi video test.** Kopi Pahit Pos Ronda dan Juru Kunci Ep. 1 Remake dilarang revisi, regenerate, remake, atau render ulang.
- Fokus pada root cause dan perbaikan permanen pipeline untuk produksi berikutnya. Pertahankan brand, karakter, art/style lock, voice lock, dan keputusan yang sudah disetujui.
- Audit kode dan aturan aktual dahulu. Gunakan modul yang sudah ada; hindari duplikasi, merger repo, refactoring besar, dan overengineering tanpa kebutuhan.
- Dokumen ini adalah backlog, bukan pengganti kontrak produksi aktif. Jika ada konflik dengan aturan aktif, ajukan perubahan yang eksplisit untuk approval Sabil.
- Prioritas P0 = fondasi/risiko kritis; P1 = kualitas dan efisiensi; P2 = optimasi lanjutan. Prioritas adalah usulan yang harus divalidasi berdasarkan kondisi aktual.
- Eksekusi V3: implementasi bertahap, commit terpisah, regression test, acceptance criteria, dan benchmark. Laporkan bukti implementasi, hasil tes, dan unresolved issues untuk audit Jepeng serta approval Sabil. Jangan ubah video test.

## A. Shared improvements (kedua repo)

| ID | Prioritas | Improvement | Acceptance criteria (V3) |
|---|---|---|---|
| A01 | P0 | Story-driven duration | Durasi one-shot dan jumlah kata/scene mengikuti cerita. Target 2:30–2:50 dan 280–320 kata adalah **guidance, bukan kewajiban**. Batas teknis format publikasi tetap dihormati: **≤2:55 adalah batas internal Shorts yang keras** (batas teknis YouTube Shorts), bukan target naratif. Jika cerita melampaui format, pilih format yang sesuai (misalnya long-form), bukan memaksa narasi atau visual. |
| A02 | P0 | Permanent Three-Layer QC | Lihat §B. Technical, Creative, Market QC memiliki status dan bukti terpisah; Technical PASS tidak menyiratkan Creative PASS. Technical dan Creative wajib PASS sebelum publish; independent review dan approval Sabil; Market setelah publish, dengan hipotesis audience/packaging sebelumnya. |
| A03 | P1 | Narrative formula variation — guidance | Formula anomali–penyangkalan–eskalasi–double-twist hanya referensi, bukan pola wajib. **Tidak ada formula naratif wajib di repo ini** (assessment: formula tersebut tidak ada di aturan aktif — jangan mengadopsi yang baru sebagai kewajiban). Pilih struktur sesuai cerita (slow-burn, mystery, psychological, folklore, tragedy, supernatural encounter, non-linear, open-ended, dll.). Hook, payoff, kausalitas, dan de-slop tetap dievaluasi tanpa menyeragamkan semua naskah. `references/13` §6 adalah satu struktur referensi di antara yang lain. |
| A04 | P1 | Visual pacing standard — guidance | Audit perubahan bermakna dalam shot (aksi, ekspresi, informasi, framing). **Tidak ada aturan hard cut 3–4 detik** (assessment: aturan itu tidak ada di repo aktif). Target 3–4 detik adalah panduan, bukan kewajiban. Hold suspense yang disengaja diperbolehkan dan dicatat (`intentional hold, logged`). Pilot 150 detik/14 shot (rata-rata ~10,7 detik) perlu dianalisis berdasarkan variasi internal, bukan dianggap otomatis melanggar. |
| A05 | P0 | Audio-visual synchronization | Rencanakan shot coverage dari **durasi TTS aktual**; seluruh beat tercakup tanpa audio terpotong, freeze akhir yang tidak disengaja, loop identik otomatis, atau truncation. Jeda/hold yang disengaja dicatat. Jangan memaksa tempo narasi agar sesuai aset pendek. Di repo ini, slot sudah dihitung dari durasi TTS nyata (`pipeline/timeline.py`); gap-nya ada di mode blocking (assembly eksternal memakai klip 10 detik + freeze) — diperbaiki lewat C01, bukan lewat pipeline serial. |
| A06 | P0 | **Whisper word timing (BARU V3)** | Subtitle dan verifikasi timing memakai **measured Whisper word timings** pada mix final, bukan penyebaran proporsional karakter atas durasi klip. Proportional spread hanya sebagai fallback per beat, dan harus di-flag di review. Cache transkrip; flag fallback/error; jangan otomatis mengganti naskah. Konfirmasi RMS untuk kata setelah jeda (kesalahan Whisper-after-pause ~0,6 detik, terbukti di remake Part 3: satu cue 0,26 detik lebih awal). Melipat temuan assessment M1 (subtitle timing dari proportional spread — mekanisme cacat di `timeline.py:185-198`, `vertical.py:314`, `shorts.py`; ep04 sampai 4,7 detik lebih awal). Audit correction 6 (Jepeng, 7 Des 2026): verifikasi timing subtitle berlaku pada setiap output final, termasuk vertical yang punya hook/edit berbeda dari long-form. |
| A07 | P0 | **TTS integrity (BARU V3)** | **Validasi setiap WAV narasi terhadap approved script sebelum lock.** Transkrip WAV (Whisper) dibandingkan dengan baris naskahnya: flag false start, pengulangan frasa dalam satu take, dan rasio word-count di luar 0,6–1,6. WAV yang di-flag gagal sebelum build, bukan warning — dan tidak pernah di-lock. Melipat temuan assessment C08 (kasus b026b: false start Gemini TTS "Batu n—" lolos semua check yang ada) dan koreksi assessment §3.4: frasa "di sekelilingnya" yang muncul di dua beat berbeda dalam naskah adalah sah; yang dicek adalah pengulangan di dalam satu WAV. Audit correction 2 (Jepeng, 7 Des 2026): rasio word-count 0,6-1,6 bukan satu-satunya indikator - validasi isi (missing/extra words), false start, dan repetition; transkrip Whisper yang ambigu harus di-review manusia, bukan auto-PASS. |
| A08 | P0 | **Final loudness validation (BARU V3)** | **Ukur LUFS −14 ±1 dan TP ≤ −1.5 dBTP pada file final setelah seluruh pemrosesan** (setelah `fix_true_peak` dan mux, bukan pada intermediate). `review.py` gagalkan part di luar pita itu. Melipat temuan assessment M2 (rantai `part_audio()` measure-only + static gain + alimiter menarik loudness ~1,2–1,4 dB di bawah target; fix terbukti: two-pass loudnorm linear, TP target −2,5 — remake Part 4: I=−14,28, TP=−1,67). Catatan V3: ambang TP ≤ −1.5 dBTP menggantikan ≤ −1.2 dBTP yang dipakai assessment §6 P0-3. |
| A09 | P0 | **Continuity Manifest (BARU V3)** | Satu manifest kontinuitas per episode/shot, dengan skema terkunci di `references/15-shared-schema.md`: character, wardrobe, props (state/owner/location), posture, location_time, action/transition, shot_type, eyeline, intent, reveal. `check` memverifikasi: setiap karakter di `characters_in_scene` ada di `story.yaml` dan punya reference image; perubahan state prop antar beat punya transition beat (atau catatan `transition: implied`); tidak ada klip/karakter asing, morph, atau plot contradiction. Melipat temuan assessment C06 (tidak ada manifest/checklist kontinuitas di repo). |

## B. Three-Layer QC — PERMANEN (V3)

Aturan mengikat, berlaku untuk semua produksi berikutnya:

1. **Technical QC**: integritas media, durasi dan coverage AV, speaker/timing, unintended freeze/silence, FPS/CFR/encoding, resolusi/orientasi, audio loudness/peak (A08), subtitle overlap/duplikasi/readability/timing (A06), mapping beat/asset dan render integrity. Gunakan tes deterministik yang sudah tersedia jika memungkinkan. **Wajib PASS sebelum publish.**
2. **Creative QC**: story, hook/payoff, pacing, variasi shot, staging, acting, character/style lock, wardrobe, prop state, plot continuity, narrative-visual alignment, camera reveal timing, atmosfer. Review frame dan playback pada beat relevan; contact sheet saja tidak cukup untuk menilai gerak/audio. **Wajib PASS sebelum publish.**
3. **Market QC**: hipotesis audience dan packaging sebelum publish; setelah publish evaluasi CTR bila tersedia, retention, average view duration, completion, engagement, returning viewers dan komentar. Catat format, sumber data, periode dan ukuran sampel. Status NOT_EVALUATED bila belum ada data. Data menjadi masukan produksi berikutnya, bukan skor AI pengganti pasar. **Market NOT_EVALUATED TIDAK memblokir publish.**

Aturan status dan gate:

- Status report per section: **PASS / PENDING_REVIEW / NEEDS_FIX / NOT_EVALUATED** (skema lengkap di `references/15-shared-schema.md`).
- **PENDING_REVIEW, NEEDS_FIX, missing QC, atau status invalid di Technical atau Creative memblokir publish.** Technical NEEDS_FIX tidak punya override kecuali perbaikan kode; Creative NEEDS_FIX menunggu keputusan Sabil yang tercatat. **Jangan override kegagalan teknis** (audit correction 4, Jepeng 7 Des 2026). Missing QC berarti section Technical/Creative tidak dijalankan atau tidak ada report-nya - perlakukan sebagai pemblokir, bukan sebagai PASS.
- **Independent reviewer bukan pembuat video.** Reviewer (Agoy/Jepeng untuk horror-pipeline) mencatat bukti timestamp, severity, alasan, dan keputusan Sabil untuk setiap temuan. Jangan klaim sudah menonton/mendengar jika belum.
- Setiap temuan wajib punya: timestamp, severity, bukti, dan approval Sabil.

## C. horror-pipeline-specific improvements

PIC: Aboy; independent review oleh Agoy atau Jepeng, final approval Sabil.
**C01–C08 dan shared P0 (A06–A09) wajib tuntas sebelum produksi 3D blocking berikutnya.**

| ID | Prioritas | Improvement | Acceptance criteria (V3) |
|---|---|---|---|
| C01 | P0 | Integrate 3D blocking production mode | Jadikan workflow resmi repo: story/script → character/style lock → audio & beat timing → storyboard/3D blocking → shot list & asset generation → scene animation → assembly/sound → Technical + Creative QC. **Integrasikan assembly-nya: tanpa freeze, tanpa replay identik. Dokumentasi saja tidak cukup.** Port orkestrasi assembly eksternal (`assemble_ep01_remake.py`) ke repo, ganti logika 10-detik + `tpad` freeze dengan split/cover logic repo (atau ekuivalen blocking-aware), dan ganti jalur subtitle-nya dengan A06. Pertahankan workflow lama yang masih berguna. Slice: (1) docs `references/14-3d-blocking.md` + langkah SKILL.md; (2) code `pipeline/blocking.py` atau subcommand `horror.py blocking`; (3) acceptance gate — episode mode blocking build end-to-end di repo dengan nol freeze tak disengaja, nol replay klip identik, dan subtitle A06. Jangan import `.blend`, stills, atau klip ke repo (media besar; workspace/Drive adalah rumahnya, referensikan lewat path). |
| C02 | P0 | Character and art style preservation | Gunakan karakter/aset video lama sebagai master reference; wajah, usia, proporsi, kostum, tekstur dan dark semi-realistic painting tetap konsisten. 3D blocking mengatur ruang/kamera, bukan mengganti identitas menjadi manusia fotorealistik. **Approved V3: hero-frame + character sheet + side-by-side QC.** Kodifikasi hero-frame sebagai metode referensi standar (dengan batas yang terdokumentasi: sheet hanya mengunci trait umum; wajah digambar ulang per klip; hero-frame menangis membawa emosinya; tangan generator default tua/keriput), checklist verifikasi side-by-side vs reference sebelum acceptance, dan perbaiki gap `warga.png`/`penunggu.png`. Jangan coba automated face-consistency scoring (tidak ada tool-nya; overengineering). |
| C03 | P1 | Cinematic storytelling/reveal | Kamera tidak membocorkan informasi sebelum dramatic beat. **Untuk Sumirah: kamera dari belakang, Sumirah menoleh lalu senyum sebagai reveal; jangan orbit memperlihatkan wajah sebelum menoleh.** Terapkan prinsip ke twist lainnya. Kunci sebagai aturan shot-list (fields `reveal_type` + `reveal_timing`) dengan Sumirah sebagai contoh kerja. Catatan: final Part 1 remake sudah mengeksekusi reveal ini (dipuji Agoy) — C03 adalah lock-in, bukan perbaikan. |
| C04 | P1 | Show, don't tell & text cards | Visualkan Mbah Karto menjelaskan aturan pada Bayu sampai selesai; Bayu membaca/membuka halaman buku, reaction/insert seperlunya. **Text card harus beralasan** (justified): sebuah beat text card harus membenarkan kenapa adegannya tidak bisa dimainkan — bukan pengganti adegan yang belum ada. Sekuens tiga larangan adalah kasus pertama yang diperiksa ulang di script review episode berikutnya. **Klausul 2 — DIPUTUSKAN V3: hindari subtitle duplikat; aksesibilitas via subtitle terpisah.** Kalimat text card tidak diberi subtitle yang sama di trek subtitle utama; aksesibilitas disediakan lewat trek subtitle terpisah. Keputusan ini **menggantikan `references/01-story-and-script.md:107`** ("tampil dua kali — sengaja, untuk aksesibilitas"). Perubahan aturan dicatat sebagai required rule change di §D; file `references/01` sendiri tidak diubah oleh dokumen ini. |
| C05 | P0 | Dialogue and lip-sync policy | Voice-over/internal monologue **tidak butuh bibir bergerak**; dialog langsung lip-sync hanya jika meyakinkan. Jika tidak, pilih mulut diam dengan OTS/reaction/insert/framing yang masuk akal, bukan gerak bibir acak. Sinkron speaker, start/end dialog, acting. Implementasi: paragraf aturan di `references/01` + field shot-list `dialogue_mode: vo|direct|reaction` + item checklist Creative QC. Tidak ada kode lip-sync otomatis. |
| C06 | P0 | Scene, character and prop continuity | Shot manifest/checklist meliputi character whitelist, wardrobe, lokasi/waktu, identity detail, prop ownership/location/state serta aksi transisi. **Validasi: wajah, kostum, tangan, karakter, properti, lokasi, dan transisi.** Tidak ada klip/karakter asing, morph, atau plot contradiction. Teks penting dibuat terkendali, bukan teks generator acak. Implementasi memakai skema A09 (`references/15-shared-schema.md`): field kontinuitas per beat di script schema + verifikasi `check` + checklist generasi Flow (sheet terpasang per beat, diverifikasi operator di picker — kegagalan verifikasi manusia di ep04 adalah akar masalahnya, bukan bug kode). |
| C07 | P1 | Scene reuse policy | **Reuse aset diperbolehkan; klip identik hanya sebagai intentional callback yang tercatat.** Sebisa mungkin tidak ada klip/scene identik berulang dalam satu Short/long-form, kecuali callback yang disengaja dan tercatat (`reuse_reason: callback` atau ekuivalen di beat). Reuse environment, model, prop dan lighting diperbolehkan; variasikan shot/aksi/framing sesuai cerita. Promosikan warning consecutive-same-source (`prompts.py:213-223`, `run_len == 2`) menjadi FAIL di `check` untuk episode baru. Intra-beat wide/medium split (`render.py:320-330`) bukan reuse — satu beat, satu gambar, by design. |
| C08 | P0 | Narration integrity | Cegah pengulangan kalimat tidak sengaja, audio cut, urutan dialog salah, delay visual dengan speaker audio. **Cek false start dan pengulangan, termasuk "di sekelilingnya".** Implementasi: langkah verifikasi output TTS (A07) + perbandingan transkrip mix terhadap script di `review.py` (memakai logika anchor/interpolate/positional dari assembly script — terbukti: 288 cue, 96/98 beat). Pengulangan yang disengaja dicatat. Koreksi bukti (assessment §3.4): cacat Part 2 01:19 adalah false start di WAV b026b, bukan pengulangan di naskah — naskah memang memuat frasa itu di dua beat berbeda secara sah. |

### Juru Kunci Ep. 1 production-test evidence (regression cases, bukan daftar revisi video)

Empat part, full assembly 14:12 menurut Aboy/Agoy; baseline visual Jepeng 14:10 dari empat file, bukan full assembly. Feedback gabungan:
- Part 1: Sumirah seharusnya dishot dari belakang sampai menoleh dan senyum (C03 — sudah dieksekusi di final, lock-in). Teks 'Jakarta' karangan di layar HP (C06). Text card yang sudah terbaca jangan diberi subtitle duplikat (C04 — kini diputuskan V3: aksesibilitas via subtitle terpisah).
- Part 2 01:19: audio terpotong — false start WAV b026b (A07/C08); 02:52 freeze 8 detik, 03:33–03:50 freeze 17 detik. Beat b038b audio 24,8 detik vs aset 10 detik; perlu shot coverage dari actual TTS, bukan still akhir (A05/C01). 03:01 klip pemakaman siang nyasar (C06/A09). Eksposisi terlalu repetitif; variasi reaction/insert (A04/C07).
- Part 3 01:10: kakek salah; b061 subtitle 0,26 detik (A06 — kesalahan Whisper-after-pause, bukan mekanisme pipeline). Tiga larangan: visual Mbah Karto menjelaskan ke Bayu, bukan rangkaian kartu teks (C04).
- Part 4 02:09: tusuk konde masih nancep ketika twist mengatakan hilang; sesaji tiba-tiba di tangan Bayu padahal di tanah, butuh aksi mengambil atau transisi jelas; 02:28–03:09 Sekar morph mukena (C06/A09).
- Lintas part: wajah Bayu/Sekar belum terkunci, style drift ke manusia fotorealistik, baju Mbah Karto berubah saat memberi kunci, bapak-bapak asing muncul saat Bayu hanya berdua dengan Mbah Karto, tangan Bayu saat mengeluarkan buku dari laci terlihat keriput (C02/C06).
- Lintas part: mulut kurang sinkron; Mbah Karto masih diam saat audio sudah mulai (C05). Banyak akhir shot still karena klip lebih pendek dari narasi (A05). Klip reuse identik (C07). Bayu membaca buku perlu visual baca/balik halaman dan close-up, bukan terus text card (C04).
- Minor: style jump, gibberish buku/kalender, jam stuck 11:00 (bila relevan untuk cerita), subtitle double (C04/A02).
- Pertahankan: hook makam, atmosfer, world building, tiga larangan, palette, voice acting Mbah Karto/Sekar dan subtitle secara umum. Full -14,54 LUFS dan audio aman dilaporkan Aboy/Agoy, bukan hasil pengukuran ulang Jepeng; ada masalah lokal audio cut meski loudness keseluruhan aman.

### Baseline repo yang perlu dipertahankan/diverifikasi

README dan SKILL pada main sudah mendokumentasikan review teknis/visual, approval, story.yaml character reference, Gemini TTS, review sheet, duration/subtitle checks, dan cache. README masih memuat panduan legacy (reuse/crop) sedangkan SKILL mengatur nol reuse identik; rapikan konflik, bedakan aset reuse dengan klip identik. Audit aturan orientasi one-shot/serial dan target durasi part; verifikasi apakah part blocking yang melebihi batas internal Shorts memang dimaksudkan untuk publikasi vertikal — dijawab oleh keputusan A01 V3 (part adalah Shorts, ≤2:55 tetap berlaku). 3D blocking belum terintegrasi menurut feedback Sabil; audit kode/branch terkait sebelum menyimpulkan gap final (assessment: nol hit Blender/3D blocking di seluruh repo dan `git log --all`). Jangan membuat ulang QC yang sudah ada; pisahkan technical dan creative status. Review dokumentasi sebelumnya bukan audit kode/test suite.

## D. Repository management, alignment & required rule changes

- Selaraskan README dengan aturan aktif (RULES/SKILL/references); tandai panduan legacy. Production profiles yang jelas untuk one-shot, serial, long-form, orientasi, dan production mode; bedakan batas teknis dari preferensi kreatif.
- Pertahankan sumber acuan brand, character bible/master reference, asset library dan voice lock; gunakan file yang sudah ada. Aset boleh reuse; hindari klip identik tanpa tujuan naratif.
- Dokumentasikan keputusan, lessons learned, regression cases, status QC, acceptance criteria, dan bukti verifikasi. Tidak perlu repo baru. Jangan commit rahasia, token atau file media besar yang tidak dibutuhkan.
- Ukur waktu/biaya produksi, jumlah revisi dan bottleneck. Prioritaskan fitur yang menjawab masalah nyata. Produce → Publish → Measure → Improve untuk produksi baru, bukan video test.
- Market validation belum terbukti; jangan menjadikan skor internal atau QA teknis sebagai bukti minat pasar.

### Required rule changes (dicatat di sini; file aturan diubah hanya lewat proses approval terpisah)

| # | Perubahan | Status V3 |
|---|---|---|
| R-C04 | `references/01-story-and-script.md:107` — card+subtitle duplication "sengaja, untuk aksesibilitas" diganti: hindari subtitle duplikat; aksesibilitas via subtitle terpisah. | **DIPUTUSKAN V3.** Implementasi: `timeline.py`/`vertical.py`/`shorts.py` mengecualikan beat `text_card` dari subtitle utama; trek subtitle aksesibilitas terpisah. |
| R-C07 | README §2/§6/§6e (`:118,144,215`), `references/09:27`, `references/01:92,106` — dokumentasi `reuse`+`crop` sebagai pemakaian normal, bertentangan dengan kebijakan zero-reuse identik. | Diselaraskan: field tetap didokumentasikan (kode mendukungnya), kebijakan menjadi "reuse butuh alasan naratif tercatat". Tandai bagian README sebagai legacy. |
| R-README | README legacy lainnya: vertical cards (`:332-334`), "part ≤ 3 menit" (`:332`), chapter cards (`:218,422`), recap card "SEBELUMNYA..." (`:102`), 60 s Shorts cutter (§7). | Tandai deprecated/legacy per-section; tambah header README yang menunjuk SKILL.md + `references/` sebagai kontrak aktif. |
| R-01-119 | `references/01:119` — image-count check "(≤ 30)" bertentangan dengan target 60–80 gambar/episode. | Koreksi angkanya atau hapus. |
| R-NOLABEL | Aturan no-label one-shot (Bil, 5 Des): one-shot tanpa label atas, hanya watermark "Kemenyan Malam" (label dihapus via `*_nolabel.ass`, tanpa re-render). | Masih belum tercatat di `references/13`; catat dalam pass dokumentasi yang sama. |

### Alignment notes — V3 poin 7 (adopted vs deferred)

Adopted (pakai yang sudah ada, tanpa tooling baru):
- **Decision log:** log ini, di dokumen ini; setiap keputusan V3+ berikutnya ditambahkan ke tabel di atas, bukan dokumen baru.
- **Production profiles:** one-shot / serial / long-form / orientasi / production mode dibedakan di dokumentasi (SKILL.md + `references/`); batas teknis (mis. ≤2:55 Shorts) dipisah dari preferensi kreatif. Implementasi lewat P0-6/P1-5 (docs).
- **Reusable asset library:** pakai file yang sudah ada — `story.yaml` character blocks, `characters/` + `style_kit/refs/`, Drive. Tidak ada library tooling baru.
- **Tracking waktu/biaya + jumlah revisi:** dicatat di build log, commit message, dan report review yang sudah ada. Tidak ada tracker baru. Audit AC 8 (Jepeng, 7 Des 2026): ukur total production lead time dari approved script sampai ready-to-publish, bukan hanya render time.

Deferred (jangan dibangun sekarang):
- Otomasi pengumpulan data Market QC (pull analitik channel, threshold alert) — tidak ada connector API channel; Market QC tetap catatan manual (P2-1).
- Automated face-consistency scoring / automated lip-sync (P2-2) — tidak ada tool-nya; hero-frame + verifikasi manusia adalah metode terbukti.
- A03/A04 sebagai fitur kode (P2-3) — premisnya tidak ada; rule note cukup.

## E. Assessment sebelum implementasi

PIC repo mengaudit kondisi aktual dan mengembalikan Current State Assessment, Gap Analysis, Root Cause Analysis, Proposed File/Module Changes, Prioritized Development Backlog, Acceptance Criteria, Regression Test Plan, Performance Benchmark Plan, risiko dan dependensi. Petakan tiap ID ke file/fungsi yang relevan dan status Already Implemented / Partial / Missing / Conflict / Not Applicable. Beri bukti commit/file/hasil tes. Jangan menerima rekomendasi tanpa verifikasi.

Urutan: audit & alignment → approval Sabil → P0 → P1/P2 berdasarkan dampak → regression check pada fixture/produksi baru → QC dan evaluasi pasar. **Jangan mengubah video test.** Tidak ada perubahan kode atau aturan aktif sebelum implementation plan disetujui Sabil.

Prinsip: Story drives duration. Emotion drives acting. Narrative drives visuals. Intention drives camera. Quality drives production.

## F. Prioritized Development Backlog (V3)

Urutan berdasarkan severity cacat × leverage, bukan berdasarkan section. Diambil dari assessment (§5), dianotasi dengan A06–A09 V3. Dependensi eksplisit; tidak ada penjadwalan tanggal (Sabil menetapkan kalender produksi).

### P0 — Wajib tuntas sebelum produksi 3D blocking berikutnya

| # | Item | IDs | Depends on | Size |
|---|---|---|---|---|
| P0-1 | **Narration-integrity check.** Verifikasi output TTS (transkrip Whisper vs script; flag frasa berulang dan rasio word-count) + perbandingan transkrip mix di `review.py`. | C08, **A07** | — | M |
| P0-2 | **Subtitle timing from measured word times.** Port `whisper_cues`/`word_times_for_beat` ke satu shared function; ganti proportional spread di `timeline.py`, `vertical.py`, `shorts.py`; konfirmasi RMS untuk kata setelah jeda. | A02, A05, **A06** (melipat M1) | P0-1 (berbagi langkah Whisper) | M |
| P0-3 | **Vertical loudness chain fix + final loudness validation.** True loudnorm pass di `part_audio()` (atau re-measurement + koreksi setelah `fix_true_peak`) + `review.py` loudness FAIL check pada file final. Ambang V3: LUFS −14 ±1, TP ≤ −1.5 dBTP. | A02, **A08** (melipat M2) | — | S |
| P0-4 | **Continuity Manifest.** Field kontinuitas di script schema + verifikasi `check` + checklist generasi Flow (termasuk verifikasi sheet terpasang, M3). Skema terkunci di `references/15-shared-schema.md`. | C06, C02, **A09** (melipat C06) | — | M |
| P0-5 | **Three-Layer QC: split report + blocking NEEDS_FIX.** Section Technical/Creative/Market, status independen, `cmd_all` gagal pada Technical NEEDS_FIX, Creative NEEDS_FIX memblokir publish menunggu Sabil. | A02 | — | M |
| P0-6 | **Docs: README legacy sweep + reuse alignment + required rule changes.** Deprecate bagian legacy, selaraskan `references/09:27` + `references/01:92,106`, perbaiki `references/01:119`, catat aturan no-label, terapkan perubahan aturan R-C04 (C04 klausul 2). | D, C07, C04 | Keputusan V3 (sudah ada) | S |
| P0-7 | **C01 slice 1: 3D-blocking doc.** `references/14-3d-blocking.md` + langkah workflow SKILL.md + fields shot-list `reveal_type`/`reveal_timing`; catat durable lessons sebagai aturan. | C01, C03 | — | S |
| P0-8 | **C01 slice 2+3: port blocking assembly + end-to-end acceptance run (audit correction 1).** Port `pipeline/blocking.py` / subcommand `horror.py` (dari P1-1) + acceptance run end-to-end (dari P2-4) dalam satu slice. Acceptance: lihat §G P0-8. | C01, A05 | P0-2, P0-7 | L |

### P1 — Kerjakan di siklus yang sama bila kapasitas memungkinkan

| # | Item | IDs | Depends on | Size |
|---|---|---|---|---|
| P1-1 | **C01 slice 2: port blocking assembly - PROMOTED TO P0-8 per audit correction 1.** Isi slice dipindah ke P0-8; baris ini dipertahankan sebagai penanda. | C01, A05 | P0-2, P0-7 | L |
| P1-2 | **Reuse gate (C07).** Warning consecutive-same-source → FAIL di `check`; reuse disengaja butuh `reuse_reason` tercatat. | C07 | P0-6 | S |
| P1-3 | **Dialogue policy (C05).** Paragraf aturan + field `dialogue_mode` + item checklist Creative QC + warning `check` untuk dialog langsung tanpa coverage. | C05 | — | S |
| P1-4 | **C04 klausul 1 (script-review rule).** Beat text card harus membenarkan kenapa adegannya tidak bisa dimainkan; periksa ulang sekuens tiga larangan di script review berikutnya. | C04 | — | S |
| P1-5 | **A01/A03/A04 rule notes.** Turunkan target durasi/kata ke guidance; nyatakan tidak ada formula wajib; catat tidak ada aturan 3–4 detik; generalisasi allowance intentional hold. | A01, A03, A04 | — | S |
| P1-6 | **C02 codification.** Hero-frame sebagai metode referensi standar (dengan batas terdokumentasi), item checklist verifikasi side-by-side, perbaiki gap `warga.png`/`penunggu.png`. | C02 | P0-7 | S |

### P2 — Tunda; jangan dibangun sekarang

| # | Item | IDs | Why deferred |
|---|---|---|---|
| P2-1 | Otomasi pengumpulan data Market QC (pull analitik channel, threshold alert). | A02 | Tidak ada connector API channel; Market QC adalah catatan manual sampai ada. Jangan bangun scraper. |
| P2-2 | Automated face-consistency scoring / automated lip-sync. | C02, C05 | Tidak ada tool-nya di pipeline; hero-frame + verifikasi manusia adalah metode terbukti. Overengineering. |
| P2-3 | A03/A04 sebagai fitur kode. | A03, A04 | Premisnya tidak ada; rule note (P1-5) cukup. |
| P2-4 | C01 slice 3 acceptance run - merged into P0-8 per audit correction 1. | C01 | Digabung ke P0-8; acceptance run dijalankan saat slice-nya mendarat. |

**Explicitly out of scope (per founder decisions):** re-cutting, re-rendering, re-timing, atau re-uploading Kopi Pahit Pos Ronda atau Ep. 1 Remake Parts 1–4 / full; membuka kembali eksperimen face-swap / GFPGAN yang gagal; mengadopsi formula naratif wajib; aturan shot-change 3–4 detik.

## G. Acceptance criteria (ringkasan — detail di assessment §6)

- **P0-1 (C08/A07):** WAV dengan frasa berulang dalam satu take (pola b026b) di-flag sebelum build. Rasio word-count transkrip Whisper vs baris script di luar 0,6–1,6 di-flag. Transkrip mix selaras dengan script pada ≥95% beat Whisper-timed; setiap beat fallback proporsional terdaftar di review. WAV yang di-flag menggagalkan build (non-zero exit), bukan warning. Audit correction 2 (Jepeng, 7 Des 2026): rasio word-count 0,6-1,6 bukan satu-satunya indikator - validasi isi: missing/extra words, false start, dan repetition; transkrip Whisper yang ambigu harus di-review manusia sebelum lock.
- **P0-2 (A06):** Cue subtitle dari measured word times pada mix final untuk setiap beat beraudio. Offset maksimum cue-start vs onset bicara yang dikonfirmasi RMS ≤0,15 detik pada fixture regresi (ep04 vertical: maks 0,05 detik; residual remake Part 3: 0,26 detik — kriteria baru harus mengalahkannya). Proportional spread hanya fallback per beat dan terdaftar di review. Tiga implementasi duplikat diganti satu shared function. Audit correction 6 (Jepeng, 7 Des 2026): verifikasi timing subtitle berlaku pada setiap output final, termasuk vertical yang punya hook/edit berbeda dari long-form - setiap output final diukur sendiri, bukan diasumsikan sama dengan long-form.
- **P0-3 (A08):** Setiap vertical part mengukur LUFS −14 ±1 **setelah** `fix_true_peak`, TP ≤ −1.5 dBTP (ambang V3). `review.py` menggagalkan part di luar pita itu. Fixture vertical ep04 (file yang sudah ada, tanpa re-render) lolos setelah fix diterapkan pada jalur pengukurannya. Audit AC 6 (Jepeng, 7 Des 2026): final loudness validation berlaku untuk seluruh output final - one-shot, vertical, long-form.
- **P0-4 (A09/C06):** `check` gagal pada beat yang `characters_in_scene`-nya tidak punya definisi `story.yaml` atau tidak punya reference image. Perubahan state prop tanpa transition beat (atau catatan `transition: implied` eksplisit) di-flag. Checklist generasi Flow (sheet terpasang per beat, diverifikasi di picker) ada di `references/02` dan dirujuk runbook build.
- **P0-5 (A02):** Report review punya tiga section dengan status independen. `cmd_all` exit non-zero pada Technical NEEDS_FIX. Creative NEEDS_FIX memblokir publish sampai keputusan Sabil tercatat. Reviewer bukan maker (tercatat di report). Market QC punya format catatan (hipotesis pre-publish; metrik post-publish; NOT_EVALUATED bila belum ada data). Audit correction 4 (Jepeng, 7 Des 2026): missing QC dan status invalid memblokir publish; jangan override kegagalan teknis.
- **P0-6 (D):** Setiap bagian README yang terdaftar di assessment §2.4 (R1–R7) ditandai deprecated/legacy atau dikoreksi. `references/09:27` dan `references/01:92,106` menyatakan kebijakan reuse konsisten dengan SKILL.md. Angka `references/01:119` dikoreksi. Aturan no-label one-shot tercatat di `references/13`. Perubahan aturan R-C04 diterapkan.
- **P0-7 (C01 docs):** `references/14-3d-blocking.md` ada dan mendeskripsikan workflow yang dipraktikkan dengan durable lessons sebagai aturan. Langkah workflow SKILL.md diperbarui. Template shot-list punya fields `reveal_type` dan `reveal_timing`.
- **P0-8 (C01 slice 2+3, audit correction 1):** Episode mode blocking build end-to-end di repo. Nol unintended freeze (deteksi freeze TIDAK hanya threshold >=5 detik - validasi shot coverage + Creative QC, audit AC 4). Nol replay klip identik di sepanjang video (audit AC 5). Subtitle memenuhi kriteria P0-2. Assembly script eksternal dipensiunkan atau didokumentasikan secara eksplisit sebagai superseded.
- **P1-1 (C01 code - SUPERSEDED BY P0-8 per audit correction 1; lihat kriteria P0-8 di atas. Threshold >=5 detik di bawah ini tidak lagi cukup, audit AC 4):** Episode mode blocking build end-to-end di repo. Nol unintended freeze (tidak ada `tpad` di jalur blocking; `video_gaps()` melaporkan 0 freeze ≥5 detik). Nol replay klip identik antar beat. Subtitle memenuhi kriteria P0-2. Assembly script eksternal dipensiunkan atau didokumentasikan secara eksplisit sebagai superseded.
- **P1-2 (C07):** `check` gagal pada reuse consecutive same-source yang tidak tercatat. `reuse_reason` yang tercatat lolos. Split wide/medium intra-beat tidak memicu check.
- **P1-3 (C05):** Paragraf aturan ada di `references/01`. Field `dialogue_mode` ada dan dipakai di shot list. `check` memberi warning pada dialog langsung tanpa coverage.
- **P1-4 (C04 klausul 1):** Checklist script-gate memuat "beat card membenarkan kenapa adegannya tidak bisa dimainkan". Sekuens tiga larangan diperiksa ulang di script review berikutnya dan keputusannya tercatat.

### Audit acceptance criteria (Jepeng, 7 Des 2026)

Kriteria tambahan dari audit detail Jepeng (Discord #general, pesan 1579443659307491381). Berlaku lintas backlog di atas; bila bertentangan dengan kriteria V3, kriteria audit ini yang dipakai:

1. **QC terikat pada versi/hash output final.** QC PASS terikat pada versi/hash output final; perubahan media, audio, subtitle, atau visual membatalkan QC terkait - QC harus diulang pada output baru.
2. **Missing continuity data yang relevan bukan PASS.** Data kontinuitas yang relevan tapi hilang tidak boleh dianggap PASS; catat sebagai temuan (lihat skema §2 di `references/15-shared-schema.md`).
3. **Proportional subtitle fallback wajib diverifikasi sebelum publish, bukan hanya di-flag.** Fallback proporsional harus diukur terhadap onset bicara (RMS) dan lolos ambang P0-2 sebelum publish.
4. **Deteksi unintended freeze tidak hanya mengandalkan threshold >=5 detik.** Validasi shot coverage (A05) dan Creative QC tetap wajib; freeze pendek yang merusak cerita tetap temuan.
5. **Identical clip reuse diperiksa sepanjang video, bukan hanya consecutive reuse.** Callback yang disengaja harus tercatat (`reuse_reason: callback`); reuse identik tak tercatat di mana pun di video adalah temuan.
6. **Final loudness validation berlaku untuk seluruh output final: one-shot, vertical, long-form.** (Lihat juga P0-3 di atas.)
7. **Unit test saja tidak cukup.** Gunakan integration test, regression fixtures, dan bukti visual/audio untuk acceptance fitur (lihat juga §H).
8. **Track total production lead time dari approved script sampai ready-to-publish, bukan hanya render time.** (Lihat juga §D tracking.)

## H. Regression test plan (ringkasan — detail di assessment §7)

**Prinsip.** Dua production test adalah fixture, bukan work item. Tidak ada file fixture yang diregenerasi, di-render ulang, di-cut ulang, atau di-upload ulang. Tes mengukur file yang sudah ada dan menjalankan kode baru terhadapnya.

**Audit correction 5 (Jepeng, 7 Des 2026):** fixture lama yang cacat harus terdeteksi oleh check baru - check yang meloloskan fixture cacat adalah check yang gagal. Fixture baru yang benar harus PASS.

**Audit AC 7:** unit test saja tidak cukup untuk acceptance fitur; gunakan integration test, regression fixtures, dan bukti visual/audio (frame, pengukuran, playback) sebagai bukti acceptance.

**Fixture.**
- F1 — Juru Kunci ep04 long + 4 vertical (file yang sudah ada, terverifikasi di Drive): regresi subtitle-timing (offset maks vs Whisper word times; vertical sudah di-retime ke ≤0,05 detik — jalur pipeline baru harus mereproduksi ≤0,15 detik tanpa intervensi manual), regresi loudness (post-mux −14 ±1 LU, TP ≤ −1.5 dBTP per V3).
- F2 — Ep. 1 Remake Parts 1–4 + full (file yang sudah ada, terverifikasi di Drive, 851,90 detik): regresi narration-integrity — check C08/A07 baru harus men-flag WAV b026b (false start) dan TIDAK men-flag 95 WAV bersih lainnya; regresi subtitle — jalur M1/A06 baru harus mereproduksi timing `cues.json` yang ada dalam 0,15 detik pada ≥95% cue; regresi freeze — `video_gaps()` pada part yang ada harus melaporkan freeze yang diketahui (b038b ~16 detik, ending Part 2 ~17 detik) agar detektor terbukti melihatnya sebelum C01 mengklaim menghilangkannya.
- F3 — Fixture script: ep01 `script.yaml` (98 beat, 6 text card, 5 black beat, reuse chain) dan ep04 `script.yaml` (56 beat). `check` harus lolos ep01 dengan reuse reason yang tercatat (setelah ditambahkan) dan harus gagal pada salinan yang sengaja dirusak (reference image hilang, perubahan state prop tak dideklarasi, reuse consecutive tak tercatat).
- F4 — WAV b026b yang cacat itu sendiri (`stories/juru-kunci/episodes/ep01/audio/gemini/b026b.wav`, 21,96 detik): check P0-1 harus men-flag-nya; take bersih yang direkam ulang (bila ada) harus lolos.

**Non-regression.** Perubahan apa pun yang mengubah byte file fixture (selain fixture yang sengaja diregenerasi dengan approval Sabil) adalah kegagalan tes, bukan perbaikan.

## I. Cross-repo coordination — horror-pipeline vs PCHKM

Bagian shared (header, founder decisions, A01–A05, target operasional Three-Layer QC, Section D, Section E) terverifikasi byte-identical antara kedua repo pada V2 (assessment §10). V3 menambahkan A06–A09 dan `references/15-shared-schema.md` sebagai artefak shared — kedua repo harus mengadopsinya dengan nama field dan nilai status yang sama, agar Agoy (PIC PCHKM) dan Aboy (PIC horror-pipeline) bisa me-review laporan satu sama lain tanpa translasi.

Yang harus selaras: format report Three-Layer QC (nama section + nilai status yang sama); skema Continuity Manifest (satu skema, dipakai kedua repo — inilah `references/15-shared-schema.md`); metode subtitle-timing (Whisper word times); audit pacing (meaningful-change) sebagai metode yang sama.

Yang boleh diverge (dan memang seharusnya): C01–C08 hanya horror-pipeline (serial, Flow stills + Ken Burns, 3D blocking); B01–B05 hanya PCHKM (single-film, multi-stage environment, multi-camera, render performance). Sisi PCHKM ditangani Agoy — bukan ruang lingkup dokumen ini; jangan mendefinisikan detail sisi PCHKM di sini. Satu konflik potensial yang harus diawasi: bila PCHKM menerapkan toleransi action-sync B03 0,5 detik sebagai FAIL keras sementara horror-pipeline menerapkan coverage A05 sebagai item checklist, kelas cacat yang sama akan punya severity berbeda antar repo. Sepakati skala severity di implementasi A02 bersama, bukan per repo.

**Sync PCHKM (Agoy, 7 Des 2026 ~17:15 WIB, Discord 1579442066512154654):** skema 100% in sync ke PCHKM (local commit `af70989`, belum di-push agar sesuai audit flow), check-repo pass (0 em dash, 20 YAML valid), pytest 8 passed. Skala severity antara B03 PCHKM (impact sync <=0.15s) dan A05 horror-pipeline (duration/coverage drift) masih pending - disepakati saat masuk A02/P0-2.

**Audit correction 7 (PCHKM-side, Jepeng, 7 Des 2026):** standar final FPS PCHKM berlaku sejak awal, bukan menunggu optimasi B05.
