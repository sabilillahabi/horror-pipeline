# 16 - Production Safeguards (Wave 1, Jahitan Terakhir)

Status: **Wave 1 IMPLEMENTED (proses + dokumen)**. Disetujui Sabil 10 Des 2026
(ACC arah implementasi revisi Jepeng, "Assessment Review & Revised Implementation
Direction", 10 Des 2026 00:22 WIB). Assessment dasar: "Jahitan Terakhir Assessment
& Production Improvement Plan" (8,5/10, CONDITIONALLY APPROVED).
Sumber: `~/workspace/ai-circle/p0-progress/jahitan-terakhir-assessment-improvement-plan.md`.

Aturan kerja Wave 1: perbaikan proses dan existing structures dulu; tanpa major
refactoring; tanpa perubahan audio pipeline; kompatibilitas produksi serial
dipertahankan; Jahitan Terakhir TIDAK direvisi; tanpa biaya tambahan; Wave 2 dan
Wave 3 BELUM disetujui. Tidak ada perubahan kode di Wave 1. Perubahan kode
(C-01 sampai C-12 di assessment D13) masuk evaluasi Wave 2/3.

Dokumen ini adalah aturan produksi aktif untuk episode berikutnya. Bila ada
konflik dengan aturan lama, dokumen ini yang berlaku untuk item Wave 1, dan
konfliknya dicatat di decision log `IMPROVEMENT_PLAN.md`.

## 1. Prinsip

1. **Satu identitas utuh.** Target character lock dan hero prop lock adalah satu
   coherent identity, bukan "maksimal dua varian". Variasi ekspresi, angle,
   lighting, dan perubahan kondisi yang sesuai cerita diperbolehkan. Material
   identity drift tetap NEEDS_FIX meskipun overall score tinggi.
2. **Proses dulu, kode kemudian.** Wave 1 adalah safeguard produksi berupa
   lock, template, checklist, dan gate manual. Otomatisasi dan gate kode
   masuk Wave 2/3 setelah proses terbukti di produksi.
3. **Pakai yang sudah ada.** Prop state mechanism memakai 15 §2.3; manifest
   memakai field `plan.json`/`seg_*.plan.json` yang sudah ada; QC memakai
   skema temuan 15 §1.3 dan binding 15 §1.4. Jangan membuat sistem baru
   yang menduplikasi fungsi existing.
4. **Bukti, bukan klaim.** Status tiap improvement dibedakan: IMPLEMENTED
   (aturan/template sudah ada), TESTED (sudah diuji pada regression case),
   PRODUCTION_VALIDATED (sudah terbukti di episode baru yang tayang).
   Efektivitas kreatif TIDAK diklaim sebelum dibuktikan hasil produksi aktual.
5. **Pisahkan VERIFIED, HYPOTHESIS, NOT_VERIFIED.** Jangan mengubah dugaan
   mengenai generation input menjadi fakta tanpa log yang mendukung.

## 2. Urutan produksi Wave 1 (gate order)

| # | Langkah | Gate sebelum lanjut |
|---|---|---|
| 0 | Script dikunci (01, 10) | ACC Sabil atas naskah |
| 1 | Visual feasibility review (§9) | Verdict feasibility + daftar aksi sulit + alternatif cinematic |
| 2 | Continuity locks (§3-§7): character, hero prop, wardrobe, environment, style | Lock record diisi dan disetujui; hero-frame dibuat dan disetujui |
| 3 | Audio & beat timing (TTS) | WAV tervalidasi terhadap script (A07); durasi TTS nyata jadi dasar coverage |
| 4 | Storyboard / 3D blocking + shot list (§10) | Shot list memecah aksi per elemen narasi; coverage direncanakan per kebutuhan cerita |
| 5 | Critical previews + maker self-review sebelum bulk generation | Aksi kritis dan payoff terbukti dulu |
| 6 | Bulk generation (maks 6 klip/ronde) + side-by-side gate per klip | Setiap klip lolos perbandingan dengan hero-frame dan klip sebelumnya |
| 7 | Footage manifest (§14) | Manifest lengkap 100% shot sebelum assembly final |
| 8 | Assembly + window validation (§14) | 0 window di luar rentang validasi tanpa catatan pengecualian |
| 9 | Maker Creative QC content-based (§15) | Laporan terstruktur lengkap; temuan P0 ditutup atau diputuskan |
| 10 | Independent QC + founder approval | Technical PASS + Independent Creative PASS (atau founder exception tercatat) + ACC Sabil |

Urutan ini mempertegas 13 §8 dan 14 §1. Feasibility review dan lock (§9,
§3-§7) WAJIB sebelum audio lock. Maker QC (§15) WAJIB sebelum Independent QC.

## 3. Character reference lock (IMP-P0-01, revisi Jepeng)

Target: satu coherent character identity per karakter per episode.

- **Hero-frame dulu, generasi kemudian.** Hero-frame wajah + profil + tangan
  dibuat dan disetujui SEBELUM generasi klip pertama. Tidak ada klip wajah
  yang digenerate tanpa image input hero-frame yang sesuai.
- **Registry.** Setiap karakter dicatat di `continuity-locks-template.md`:
  character ID, approved facial identity, apparent age, hair, facial hair,
  body proportions, skin characteristics, hand characteristics, wardrobe
  states, accessories, reference angles, file hero-frame, reference ID.
- **Catat input aktual.** Setiap klip mencatat image input generasi yang
  benar-benar dipakai: hero-frame ID, blocking still, generation attempt,
  accepted source window. Klaim pemakaian hero-frame tanpa catatan sidecar
  tidak dihitung sebagai bukti.
- **Side-by-side gate.** Setiap klip wajah baru dibandingkan berdampingan
  dengan hero-frame dan klip wajah sebelumnya sebelum diterima. Penilaian
  "same person" dicatat per klip (ya/tidak + catatan). Generator tetap bisa
  drift meski ada hero-frame; mitigasi: reject dan regenerate dengan
  hero-frame yang SAMA, jangan ganti referensi.
- **Master reference bukan jaminan otomatis.** Pemakaian master reference
  tidak otomatis menjamin identity consistency. QC terhadap actual generated
  output tetap wajib.
- **Acceptance (target episode berikutnya):** minimal 90% shot wajah dinilai
  "same person" oleh independent reviewer; 0 face-change intra-beat;
  0 dua tangan beda usia dalam satu frame.
- **Regression case Jahitan:** 7 varian wajah Darman dalam 176 detik; tidak
  ada klip wajah yang cocok dengan hero-frame; hero-frame dibuat dari b10
  setelah klip awal selesai.

## 4. Hero prop lock (IMP-P0-02, revisi Jepeng)

Target: satu coherent hero prop identity per prop utama per episode.

- **Prop diperlakukan seperti karakter.** Hero prop utama (mis. kebaya hijau
  di Jahitan) mendapat hero-frame sendiri: tampak depan + detail bordir +
  hem + saku, dibuat dan disetujui sebelum generasi klip pertama.
- **Pakai prop state mechanism yang sudah ada.** State prop dicatat memakai
  field `props` di `script.yaml` sesuai 15 §2.3 (state, owner, location).
  State bertahan antar beat sampai dinyatakan berubah. Jangan membuat sistem
  state baru.
- **State naratif direncanakan.** Setiap perubahan kondisi prop karena cerita
  (mis. kebaya: kain awal, bersih, lumpur hem, dibersihkan, lumpur setinggi
  lutut, jahitan selesai, surat di saku, digantung) dicatat sebagai
  continuity state dengan beat pemicunya.
- **Manekin dan wadah prop termasuk lock.** Bila prop ditampilkan di manekin,
  rak, atau wadah, bentuk dan posisi wadah itu bagian dari lock yang sama.
- **Warna saja tidak cukup.** Continuity prop mencakup shape, dimensions,
  material, color palette, pattern, embroidery, structural details, pocket
  position, damage/dirt state, narrative transformation, ownership, physical
  location.
- **Acceptance (target):** minimal 90% shot prop dinilai "same garment" oleh
  independent reviewer; 0 perubahan bordir/material/bentuk tanpa alasan
  naratif; manekin konsisten (leher, torso, posisi).
- **Regression case Jahitan:** kebaya 6+ varian; manekin leher elongated
  ~1,5x (b10); torso dan posisi berubah; hanya warna hijau gelap yang stabil.

## 5. Wardrobe lock (IMP-P0-03)

- **Wardrobe per beat ditulis di shot list.** Setiap shot mencatat wardrobe
  karakter yang tampil, merujuk ke `story.yaml` character block atau nilai
  `wardrobe` di `script.yaml` (15 §2.2).
- **Validasi memakai narrative time dan continuous scene, bukan hanya batas
  beat.** Wardrobe shot N vs shot N-1 dalam satu continuous scene harus sama,
  kecuali ada perubahan naratif tercatat (mis. ganti hari).
- **Perubahan kostum antarhari dapat diterima** apabila sesuai cerita dan
  tercatat. Perubahan wajah, usia, rambut, dan kostum tanpa alasan naratif
  dalam satu continuous scene tidak dapat diterima.
- **Acceptance (target):** 0 perubahan wardrobe dalam satu beat/scene tanpa
  alasan naratif tercatat; 0 pakaian bermotif yang tidak ada di wardrobe lock.
- **Regression case Jahitan:** wardrobe flip intra-beat 3x (b05, b06, b15);
  baju gelap bermotif b14 tidak cocok dengan kemeja cokelat polos.

## 6. Environment lock (IMP-P1-01, dipercepat)

- **Master environment reference.** Untuk setiap lokasi berulang: satu wide
  hero-frame dari 2 angle + detail objek tetap (lampu, pintu, jendela),
  dibuat dari stills blocking dan dipakai sebagai image input setiap klip wide.
- **Denah sederhana + fixed object identity.** Tulis denah dan daftar objek
  tetap dengan ID (mis. lampu L1, pintu D1, jendela W1) di lock record.
  Tidak perlu sistem spatial yang kompleks apabila reference sheet sudah
  mencukupi.
- **Perubahan karena cerita dicatat.** Perubahan environment akibat peristiwa
  cerita (mis. lampu pecah, pintu terbuka) dicatat sebagai state dengan beat
  pemicunya, seperti prop state.
- **Bedakan sudut kamera dari defect.** Sebagian perbedaan tampilan berasal
  dari sudut kamera atau bagian ruangan berbeda. Audit master reference dan
  spatial layout dulu sebelum menetapkan setiap perbedaan sebagai defect.
- **Acceptance (target):** 0 perubahan desain lampu/pintu/jendela tanpa alasan
  naratif; 0 dinding digambar ulang yang mengubah layout.
- **Regression case Jahitan:** 3 model lampu, 2 desain pintu, 2 desain dan
  posisi jendela, dinding digambar ulang per klip.

## 7. Style lock (IMP-P1-02, revisi Jepeng)

- **Identitas visual Kemenyan Malam dikunci:** "Dark semi-realistic digital
  painting, muted colors, cinematic lighting." (13 §2b, 14 §2).
- **Jangan otomatis berpindah ke fotorealistis** untuk mengakomodasi
  keterbatasan generator. Realistic lighting dan cinematic depth
  diperbolehkan, tetapi karakter dan environment jangan sampai terlihat
  berasal dari film dengan art direction berbeda.
- **Eksperimen style baru membutuhkan creative justification dan founder
  approval.** Satu style lock per episode; tulis di lock record.
- **Item QC:** semua shot dalam satu beat bergaya sama.
- **Acceptance (target):** 0 pergantian gaya dalam satu beat; maksimal 1
  pergantian gaya yang disengaja dan tercatat dalam satu episode.
- **Regression case Jahitan:** gaya painted dan fotorealistis berganti antar
  shot, bahkan dalam satu beat (b09, b15).

## 8. Kebijakan durasi (IMP-P1-04, revisi Jepeng, Wave 2 W2-05)

Empat lapisan dipisahkan dan tidak boleh dicampur. Tiga lapisan yang
punya angka dikunci sebagai key konfigurasi berikut. Nama key JANGAN
diubah: kode Wave 2 membaca key ini persis seperti tertulis.

| Lapisan | Key | Default | Arti |
|---|---|---|---|
| Creative duration | (ditentukan cerita) | - | Durasi mengikuti naskah dan visual; bukan target yang dipaksakan |
| Creative target | `creative_target_s` | `(150.0, 170.0)` | Rentang target kreatif 2:30-2:50 (13 §1); guidance, BUKAN target yang dipaksakan dan BUKAN gate PASS/FAIL |
| Internal production guideline | `guideline_s` | `175.0` | Guideline produksi aktif (2:55); final di atas angka ini butuh exception tercatat |
| Platform technical limit | `platform_limit_s` | `180.0` | Batas YouTube Shorts (3:00); final tidak boleh melewatinya |
| Founder exception | (per episode, tercatat) | - | Pengecualian yang disetujui founder, berlaku satu episode, dengan alasan |

Di mana policy dikonfigurasi:

- **Default repo:** `channels/kemenyan-malam.yaml`, kunci
  `duration_policy` dengan ketiga key di atas. Nilai default repo
  sama dengan nilai pada tabel (guideline 175,0, limit 180,0,
  target 150,0-170,0).
- **Override per episode:** `script.yaml` episode, di bawah kunci
  `render.duration_policy` (sejajar `crossfade`). Override per
  episode hanya boleh mengubah `guideline_s` dan
  `creative_target_s`; `platform_limit_s` per episode TIDAK boleh
  melebihi default repo.
- **Urutan baca kode Wave 2:** override per episode dulu, lalu
  default repo, lalu nilai built-in pada tabel di atas. Bila tidak
  ada konfigurasi di mana pun, kode memakai nilai tabel. Key ini dibaca
  kode Wave 2 (`pipeline/common.py`: `channel_duration_policy()` +
  `episode_duration_policy()` + `duration_policy()`); nilai default repo
  di atas adalah nilai yang benar-benar terbaca dari
  `channels/kemenyan-malam.yaml`.

Aturan:

- **Jangan hardcode 175 detik** di dokumen atau kode sebelum active
  production policy dan applicable platform limit dikonfirmasi ulang.
  Validasi durasi di kode memakai nilai configurable (Wave 2).
- **Jangan memaksakan target durasi tertentu pada seluruh cerita.**
  Jangan memperpanjang footage untuk mengejar target durasi. Jangan
  mempercepat narasi secara tidak natural. Jangan mengorbankan dramatic
  silence tanpa alasan kreatif. `creative_target_s` adalah guidance
  kreatif, bukan gate: final di luar rentang target tapi di bawah
  guideline tetap PASS tanpa exception.
- **Guideline boleh dilanggar hanya dengan founder exception
  tercatat.** Final di atas `guideline_s` membutuhkan exception
  record sebelum publish: file `founder_exception.json` di folder
  episode, mengikuti template
  `references/templates/founder-exception-template.json` (field:
  `episode`, `scope`, `reason`, `known_limitations`, `approved_by`,
  `date`, `applies_to`, `original_verdict`, `exception_decision`).
  Template manusia (form isian) tetap ada di
  `references/templates/duration-exception-template.md`; file JSON
  adalah record yang dibaca kode. Exception berlaku satu episode
  saja dan terikat pada hash artefak di `applies_to`.
- **Platform limit TIDAK PERNAH bisa di-exception menjadi PASS.**
  Final di atas `platform_limit_s` adalah FAIL apa pun alasannya,
  siapa pun yang menyetujuinya. Tidak ada founder exception untuk
  platform limit. Final seperti itu harus dipendekkan sampai di
  bawah limit, lalu QC ulang.
- **Original QC verdict dan exception decision disimpan terpisah.**
  Verdict QC asli (mis. duration check FAIL karena di atas
  guideline) TETAP tercatat di laporan QC dan tidak ditimpa.
  Keputusan exception (`exception_decision`, mis.
  `APPROVED_WITH_ACCEPTED_LIMITATIONS`) dicatat di
  `founder_exception.json` sebagai record terpisah. Publish dengan
  exception berarti "FAIL guideline yang diterima founder", bukan
  "PASS guideline". Keduanya harus terbaca di paket publish.
- **Exception untuk window TIDAK menggantikan pemeriksaan footage**
  (lihat §14). Exception durasi dan exception window adalah dua hal
  berbeda; keduanya harus tercatat terpisah, masing-masing dengan
  `scope` sendiri (`"duration"` atau `"window"`; `"creative"`
  untuk exception kreatif lain). Exception window hanya mencatat
  bahwa window di luar rentang sudah diperiksa dan disetujui
  founder; footage yang belum diperiksa tetap tidak boleh dipakai,
  dengan atau tanpa exception.
- **Jahitan Terakhir adalah accepted historical exception:** 176,567 detik
  vs guideline 175 detik (+1,567 detik), berlaku satu kali, tidak mengubah
  guideline.
- **Definisi wpm dikunci:** wpm narasi = kata narasi / durasi narasi;
  wpm total = kata / durasi video. Laporkan keduanya, jangan campur.
  (Jahitan: 109,6 wpm narasi; 106,4 wpm total.)

## 9. Visual feasibility review

Dilakukan SEBELUM audio production lock. Template:
`references/templates/visual-feasibility-review-template.md`.

Evaluasi:

- Required character actions dan character interactions.
- Physical interaction (kontak, pegangan, benda berpindah tangan).
- Environment requirements dan hero props.
- Narrative evidence (bukti apa yang harus terlihat meyakinkan).
- Complex motion dan aksi yang sulit digenerate.
- Asset availability (hero-frame, blocking still, reference).
- Generative video limitations yang relevan.
- Estimated production complexity dan estimasi kuota generasi.
- Alternative cinematic techniques bila aksi sulit dihasilkan
  (implied action, off-screen, cutaway, insert, delayed reveal).

Feasibility review TIDAK boleh menjadi alasan untuk membatasi kreativitas
secara berlebihan. Gunakan penyutradaraan dan visual treatment untuk
mencari solusi. Output: verdict (feasible / feasible dengan alternatif /
perlu revisi shot plan) + daftar aksi sulit + alternatif yang dipilih.
Bila suatu aksi sulit dihasilkan, gunakan alternatif cinematic editing yang
tetap menyampaikan informasi naratif secara jelas; jangan mengandalkan
rear shot atau close-up wajah untuk menyembunyikan setiap aksi sulit.

## 10. Storyboard dan visual coverage planning

Sebelum generate footage, shot list menentukan per shot (template:
`references/templates/shot-list-template.md`):

- Narrative beat dan narrative intent (15 §2.9, wajib per shot).
- Required visual information dan visual action (dipecah per elemen narasi,
  bukan satu shot per beat).
- Shot composition (shot_type 15 §2.7, eyeline 15 §2.8, camera treatment).
- Character state, prop state, environment state (15 §2.1-§2.5).
- Target duration dan audio/SFX events.
- Required visual coverage dan continuity dependencies.
- Transition ke shot berikutnya dan reveal timing (15 §2.10 bila ada reveal).

Aturan coverage:

- **Jumlah dan variasi footage direncanakan berdasarkan kebutuhan cerita,**
  bukan berdasarkan jumlah klip yang kebetulan berhasil digenerate.
- **Slot panjang direncanakan, bukan ditambal.** Bila slot beat melebihi
  10 detik, rencanakan coverage distinct (klip kedua/ketiga dengan aksi
  atau sudut berbeda) SEBELUM generasi. Tidak ada mandatory second clip
  untuk setiap beat di atas 10 detik; keputusan coverage memakai planning,
  bukan aturan jumlah.
- **Punch-in hanya untuk detail yang memang tidak ada di wide**, bukan
  untuk mengisi durasi. Punch-in re-show (menayangkan ulang footage yang
  sama dengan crop) sebagai duration filler DILARANG.
- **Bila footage kurang:** evaluasi visual beat; evaluasi durasi shot;
  pertimbangkan alternatif cinematic editing; tambah visual coverage bila
  diperlukan; gunakan intentional dramatic hold bila sesuai; evaluasi
  pacing secara keseluruhan. Jangan otomatis replay atau memperpanjang
  klip sebagai solusi.

## 11. Narrative evidence planning (IMP-P0-04, revisi Jepeng)

- **Bukti narasi harus meyakinkan dan cukup jelas bagi penonton.**
  Setiap objek yang menjadi bukti utama pengungkapan misteri direncanakan
  sebagai evidence shot: apa buktinya, kapan muncul, berapa lama, seberapa
  terbaca.
- **Tidak semua angka, tulisan, dan isi surat wajib terbaca secara literal**
  apabila tidak diperlukan untuk memahami cerita. Yang wajib: catatan ukuran
  jahit terlihat meyakinkan dan sesuai konteks; surat terlihat sebagai surat
  yang sudah ditulis dan disimpan (tulisan tangan, lipatan, tekstur kertas,
  atau bagian tinta yang terlihat). Hindari generated text yang tidak masuk
  akal.
- **Durasi insert 2 detik adalah guideline, bukan hard rule.** Gunakan
  visual evidence sesuai dramatic intent. Jangan membuat aturan universal
  berdasarkan properti Jahitan Terakhir saja.
- **Insert bukti tepat pada penyebutan pertama.** Bukti harus tampil pada
  saat narasi pertama kali menyebutnya, bukan di ujung beat.
- **Item QC:** setiap bukti narasi yang disebut dalam VO harus terbaca di
  frame pada saat penyebutan (atau ada catatan sengaja yang disetujui).
- **Regression case Jahitan:** gunting di laci hadir tapi tidak terbaca
  (~1 detik, gelap, mistiming 10 detik); buku ukuran halaman kosong;
  surat kertas putih baru tanpa tulisan. Ketiganya adalah keputusan desain
  shot-list ("pages blank", "kertas kosong"), bukan accident generator.

## 12. Ending continuity (IMP-P1-03, revisi Jepeng)

- **Rantai objek.** Untuk setiap objek kunci (mis. surat, gunting, buku),
  tulis rantai lokasi per shot (di meja, dilipat, di saku, di gantungan)
  di shot list / manifest.
- **Object state dan location harus konsisten.** Setiap perpindahan objek
  harus punya aksi yang terlihat; bila objek muncul di tempat baru tanpa
  aksi, FAIL.
- **Tidak semua perpindahan objek harus diperlihatkan secara literal**
  apabila dapat dipahami melalui continuity editing. Yang dilarang adalah
  unexplained material teleportation atau contradiction.
- **Ending harus punya visual payoff** yang mendukung pengungkapan naratif.
- **Regression case Jahitan:** surat di saku, lalu kertas kembali ke tangan
  saat menggantung (t=166,5), lalu di saku lagi, lalu tidak terlihat di
  jendela; narator menyatakan surat sudah sampai tetapi visual confirmation
  belum cukup kuat.

## 13. Repetition prevention (IMP-P0-05, revisi Jepeng)

- **Hapus mandatory second clip** untuk setiap beat di atas 10 detik.
  Coverage diputuskan lewat planning (§10), bukan aturan jumlah.
- **Hold 8 detik adalah review trigger, bukan hard duration cap.** Setiap
  single shot yang mencapai 8 detik tanpa perkembangan informasi visual
  masuk daftar review Maker QC. Long take diperbolehkan bila mempunyai
  action progression, emotional development, suspense, spatial information,
  atau deliberate dramatic hold.
- **Yang dilarang sebagai duration filler:** exact replay, cropped replay,
  punch-in replay, reverse playback, artificial loop, freeze-frame padding,
  unmotivated slow motion, cosmetic crop/reframing untuk menyamarkan reuse.
- **Intentional artistic repetition diperbolehkan** dengan alasan kreatif
  yang jelas dan tercatat (flashback, visual callback, repetition sebagai
  motif, intentional dramatic hold, repeated action yang menunjukkan
  escalation atau perubahan keadaan).
- **Target:** zero unmotivated footage reuse and visual padding.
- **Item QC:** setiap shot berdurasi 8 detik atau lebih harus menunjukkan
  perkembangan (aksi, emosi, perspektif, bukti). Bila tidak, split atau
  tambah coverage.
- **Fail-closed di kode (Wave 2 W2-04).** `plan_shots` di `pipeline/blocking.py`
  tidak lagi mengisi cover Ken Burns otomatis bila klip lebih pendek dari
  slot: beat itu gagal dengan PipelineError. Cover hanya dibuat bila maker
  menjalankan `horror.py blocking ... --allow-cover --cover-justification
  "..."`; justification tercatat di note shot cover pertama supaya review
  manifest bisa melihat alasannya. Tanpa justification, command menolak
  berjalan. Aturan yang sama berlaku untuk jalur one-shot: cover tanpa
  justification di manifest adalah temuan filler (major) di review.
- **Regression case Jahitan:** 14,533 detik (8,2% runtime) tayang-ulang
  punch-in 2,0x di 6 beat; hold tanpa perkembangan b08 13,6 detik, b04
  8,7 detik, b09 ~8,5 detik. Analisis 1.059 frame TIDAK membuktikan exact
  replay; yang terbukti adalah semantic repetition.

## 14. Footage manifest dan approved source window validation (IMP-P0-06)

Critical safeguard sebelum produksi berikutnya. Template:
`references/templates/footage-manifest-template.md`.

- **Manifest wajib untuk setiap episode** sebelum assembly final. Satu baris
  per shot final, dengan kolom: beat ID, timestamp final, source image ID,
  source video ID, reference IDs, source duration, approved source in/out,
  actual assembly in/out, editing operation, playback speed, reuse status,
  narrative function, reason for reuse (bila ada).
- **Pakai struktur yang sudah ada.** Kolom source video, in/out, transform,
  dan target duration diambil dari `seg_*.plan.json` dan `blocking.yaml`
  yang sudah ada. Jangan minta maker mengisi manual data yang sudah
  tersedia; isi manual hanya kolom naratif (fungsi, alasan reuse,
  pengecualian).
- **Sidecar mencatat image input.** Setiap klip punya catatan image input
  generasi (hero-frame ID, blocking still, face-crop atau bukan).
  Sidecar yang tidak mencatat image input tidak dihitung sebagai bukti
  pemakaian hero-frame.
- **Approved source window validation: alur 4 langkah.** Window assembly
  harus berada dalam rentang "Pakai" yang tervalidasi (PROGRESS.md /
  shot-list). Bila assembly memakai footage di luar approved source window,
  ikuti alur ini; jangan langsung lanjut assembly.
  1. **Tandai status awal.** Shot yang window assembly-nya di luar approved
     source window mendapat status awal FAIL atau NOT_VALIDATED di manifest.
     Status ini berarti footage belum boleh dipakai, bukan berarti footage
     pasti buruk.
  2. **Review actual footage window.** Tonton rentang aktual yang dipakai
     assembly (bukan hanya rentang yang tervalidasi), dan nilai apakah ada
     defect, freeze, replay, atau perubahan identitas di rentang tambahan
     itu.
  3. **Catat hasil dan update approved range.** Tulis hasil review di
     manifest (rentang aktual yang diperiksa, temuan, keputusan) dan update
     approved source window bila rentang aktual lolos review.
  4. **Assembly baru diterima hanya bila rentang aktual sudah diperiksa.**
     Shot boleh masuk assembly final hanya setelah langkah 2 dan 3 selesai
     dan status berubah dari FAIL/NOT_VALIDATED menjadi tervalidasi.
- **Founder exception bukan pengganti pemeriksaan footage.** Founder
  exception tidak menghapus langkah 2 di atas: footage tetap harus
  ditonton dan dinilai sebelum dipakai. Exception durasi dan exception
  window adalah dua hal berbeda dan tercatat terpisah; exception durasi
  tidak otomatis memberi izin memakai window di luar approved range, dan
  sebaliknya.
- **Segment plan integrity (F-W2-02).** Aggregate SHA-256 seluruh
  `seg_*.plan.json` terikat di binding gate (`seg_plans_sha256`);
  perubahan plan setelah QC membatalkan approval lama. Periksa stored
  gate dengan `horror.py oneshot-gate --verify-only <work_dir> <output>`.
- **Acceptance (target):** manifest lengkap 100% shot; 0 window di luar
  rentang validasi tanpa catatan pengecualian; 100% klip punya sidecar
  dengan image input tercatat.
- **Regression case Jahitan:** assembly memakai window di luar rentang
  validasi pada 10 beat tanpa gate (mis. b10 divalidasi 0-6 detik tetapi
  dipakai 0-10 detik; b15b divalidasi 0-2,5 detik tetapi dipakai 0-5,293
  detik); tidak ada shot-level manifest; klaim pemakaian hero-frame
  NOT_EVIDENCED.

## 15. Manual content-based Maker QC (IMP-P0-08, dipercepat)

Wajib tersedia sebelum episode berikutnya. Jangan menunggu gelombang
implementasi kode terakhir. Checklist dan template laporan:
`references/templates/maker-creative-qc-template.md`.

Maker QC wajib mencakup:

- Per-shot inspection (bukan sampling 16 frame).
- Cross-shot continuity (karakter, prop, wardrobe, environment, style).
- Boundary checks di setiap transisi beat (first/last frame).
- Actual approved assembly windows (bukan hanya rentang validasi).
- Full-sequence review (playback lengkap dengan audio dan visual-only).
- Narrative progression dan visual pacing.
- Repetition (exact, near-duplicate, semantic).
- Critical actions dan narrative evidence.
- Ending payoff.
- Edge-frame gate (§15.1, wajib sejak koreksi Sumur v2): frame buka/tutup
  tiap segmen diperiksa pada 1 detik pertama dan terakhir, SEMUA FRAME
  (24 frame per detik pada 24 fps) — revisi Jepeng atas Sumur v2, 11 Des
  2026: single-frame blockout (b06/b08 v1, 1 frame) lolos sampling 0,1 dtk.
- Chronological action continuity: urutan aksi di final harus mengikuti
  urutan aksi naskah (tarik dulu, reveal kemudian; sebab sebelum akibat).

### 15.1 Edge-frame gate — wajib sejak koreksi Sumur v2 (10 Des 2026)

Latar: generator video membuka tiap klip dari still blocking Blender mentah
lalu morph ke gaya lukis dalam 0,15-0,9 dtk. Sumur v1 lolos 3 leak ke final
(b02 final 7,83-8,3; b11 103,96-104,4; b12 117,08-117,8) karena window
assembly mulai di 0,0 dan Maker QC hanya sampling t=1/5/9 — semua leak
selesai sebelum t=1,0. Aturan mulai >=0,5 dari ronde 5 hanya diterapkan
ke klip still-only; asumsi "klip hero-frame langsung membuka lukis" salah.

Aturan (mengikat untuk semua episode berikutnya):

- Setiap segmen assembly dicek frame 1 detik pertama (t=0,0-1,0) DAN
  1 detik terakhir, SEMUA FRAME (24 frame per detik pada 24 fps),
  untuk SEMUA jenis klip (hero-frame, still-only, coverage) — bukan
  hanya still-only, dan JANGAN hanya sampling 0,1 dtk (revisi Jepeng
  atas Sumur v2, 11 Des 2026).
- Safe trimming point ditentukan dari actual visual output per klip
  (frame buka terverifikasi painted), BUKAN hardcoded minimum 0,5 dtk.
  Window assembly tidak boleh mulai di 0,0 kecuali frame t=0,05 DAN
  t=0,5-nya terverifikasi painted. Default start 0,7 untuk klip yang
  belum dicek.
- Gate dijalankan sebagai langkah otomatis + review manusia: skrip
  edge-frame gate mengekstrak frame buka/tutup, membandingkan tiap frame
  buka dengan still blocking beat itu (mean abs diff; frame yang nyaris
  identik dengan still = RAW blockout), menulis contact sheet + laporan
  JSON. Gate GAGAL bila ada frame buka yang cocok still — window harus
  digeser dari actual visual output, rebuild, lalu gate ulang.
- Urutan aksi kronologis diperiksa eksplisit di Maker QC: petakan urutan
  aksi di final lawan urutan aksi naskah per beat; aksi yang tampil
  sebelum penyebabnya (mis. reveal cincin sebelum tarik tali) adalah
  FAIL, bukan soal selera edit. Zero exact footage reuse tidak membuktikan
  zero semantic repetition — periksa repetisi semantik (aksi yang sama
  terasa diulang meski footage berbeda).
- Regression case: setiap defect yang pernah lolos ke final menjadi kasus
  regresi bernama yang WAJIB diverifikasi bersih di final berikutnya
  (lihat di bawah).

Regression case Sumur (3 leak blockout, 10 Des 2026): (S1) window mulai
0,0 memasukkan frame still mentah ke final; (S2) aturan mulai >=0,5 hanya
untuk still-only, tidak diperluas ke hero-frame; (S3) sampling t=1/5/9
buta terhadap defect 0-0,9 dtk. Kasus regresi: final v1 7,83-8,3 (b02),
103,96-104,4 (b11), 117,08-117,8 (b12) — ketiganya harus terverifikasi
bersih (painted) di final v2 dan di episode berikutnya.

Aturan laporan:

- **Structured QC report** mencatat actual findings, severity (15 §1.3:
  critical/major/minor), timestamps, dan evidence (frame/file/angka).
- **Tidak boleh memberikan PASS hanya berdasarkan keberadaan file atau
  review notes.** File exists bukan visually correct; technically valid
  bukan narratively appropriate.
- **Maker PASS bukan verdict final.** Independent QC wajib sebelum publish;
  Maker QC yang PASS tetapi Independent NEEDS_FIX tercatat sebagai
  kegagalan Maker QC, bukan sebagai PASS final.
- **Target Maker menangkap minimal 80% temuan Independent** dipakai sebagai
  metrik improvement, bukan pembenaran untuk melewatkan 20% material defects.
- **QC binding (15 §1.4):** QC PASS terikat pada versi/hash output final
  yang dinilai. Perubahan apa pun pada media, audio, subtitle, atau visual
  setelah QC membatalkan QC terkait.

Regression case Jahitan (3 mekanisme kegagalan Maker QC): (M1) QC tidak
lewat repo gate sama sekali, hanya file MD manual; (M2) cek visual repo
presence-based, bukan content-based, tanpa item narrative/editorial QC;
(M3) sampling 16 frame (~1 per 11 detik) dan terima-di-klip tidak diuji
ulang di assembly.

**Pemisahan status bukti (lima jenis bukti dipisah).** Lima jenis bukti
berikut tidak boleh dicampur atau saling menggantikan:
1. checklist coverage: checklist menanyakan pemeriksaan yang benar;
2. negative-case walkthrough: kasus defect yang diketahui berperilaku
   sesuai harapan saat diuji di atas kertas;
3. automated test: suite unit/regression berjalan dan hasilnya tercatat
   (passed/skipped/failed terpisah);
4. production validation: safeguard terbukti menangkap atau mencegah
   defect di episode baru yang tayang;
5. independent creative assessment: penilaian Independent QC atas episode
   yang sudah diproduksi.
Checklist coverage 18/18 bukan bukti seluruh defect akan terdeteksi di
produksi nyata. Coverage hanya membuktikan checklist menanyakan hal yang
benar; apakah maker manusia menandai FAIL di bawah tekanan waktu dan
apakah defect sungguhan tertangkap, baru terbukti lewat production
validation (4) dan independent creative assessment (5).

**Otoritas penerimaan Creative (F-W2-04).** Yang menutup temuan hanya
keputusan founder di `qc_decisions.json` atau founder exception scope
`creative` (`finding_ids` + hash artefak cocok). `resolution: accepted` /
`verdict: accepted` / `decision` yang ditulis di dalam QC record tidak
pernah menutup temuan. `resolution: fixed` menutup temuan hanya lewat
re-review baru yang tidak lagi mencantumkannya (atau keputusan founder).
Lihat 15 §1.3 dan matriks 18 baris 14-16, 38-40.

**Skipped tests (F-W2-05).** Pelaporan suite selalu memisah
executed/passed/skipped/failed. 8 test di-skip karena fixture regression
yang butuh `HORROR_RUN_REGRESSION=1` + Whisper venv + cached transcripts
(ep01 3D-blocking): `test_narration.TestFixtureRegression` 2 test
(`test_b026b_flagged`, `test_clean_wavs_pass`) dan
`test_subtitles.TestFixtureRegression` 6 test
(`test_ep01_ass_cues_match_remake_cues`,
`test_ep01_b061_word_time_matches_rms_onset`,
`test_ep01_mix_words_path_fixes_b061`,
`test_ep01_accessibility_holds_text_cards`,
`test_ep04_vertical_parts_match_retimed_srts`,
`test_ep04_vertical_parts_per_wav_words`). Skip ini bukan PASS dan bukan
kegagalan; test fixture sintetis (mis. `tests/test_hardening.py`) tidak
boleh diklaim sebagai actual production validation.

## 16. Reference input configuration (IMP-P1-05, revisi Jepeng)

Dokumentasi konfigurasi input referensi yang didukung, berdasarkan hasil
pengujian. Bukan larangan universal untuk seluruh model dan provider.
Detail lengkap di 14 §3 dan 02 §6.

Konfigurasi yang didukung untuk generator video Muse (workflow blocking):

| Konfigurasi | Status | Bukti |
|---|---|---|
| Blocking still 1080x1920 sebagai start image + full hero-frame 704x1248 sebagai image input karakter | SUPPORTED (default) | Dipakai di remake ep01 dan Jahitan ronde 1-6 |
| Blocking still saja (tanpa image input karakter) | SUPPORTED (fallback) | b12c/b13 regen lolos dari blocking still saja |
| Face-crop sebagai image input kedua ke generator video | NOT RECOMMENDED | b12c/b13 gagal: output 800x960 (bukan 704x1248) dan wajah salah (pria keriting berkumis, bukan Darman) |
| Face-crop sebagai referensi verifikasi visual (mata manusia) | SUPPORTED | Face-crop hanya untuk membandingkan wajah saat QC, bukan input generasi |

Catatan: konfigurasi face-crop pernah lolos satu kali (b026 v2, remake ep01)
dan gagal dua kali (b12c/b13, Jahitan). Hasil tidak konsisten antar
workflow; karena itu face-crop bukan konfigurasi default yang didukung.
Bila dipakai di luar default, verifikasi aspect ratio dan identitas di
frame t=1/5/9 dan siapkan fallback ke blocking-still-only.

## 17. Jalur produksi one-shot yang didukung (IMP-P1-06, keputusan Wave 1)

Keputusan Wave 1: **opsi B:** driver one-shot yang ada didokumentasikan
melalui kontrak input/output, reusable configuration, dan shared QC
integration. Risiko regresi paling rendah. Opsi A (extend blocking.py)
dievaluasi di Wave 2; migrasi kode tidak dilakukan di Wave 1. Jangan
membuat driver ad-hoc baru untuk setiap episode.

Kontrak jalur one-shot (pola `build_jahitan.py`, 581 baris):

- **Input:** `script.yaml` + `sound.yaml` episode; `blocking.yaml`
  (peta klip: beat ke file, `clips_dir`, `stills_dir`, `work_dir`);
  shot plan kustom (multi-shot per beat, punch-in crop "detail" sebagai
  pengganti cover, jendela hening total, label kosong, fade-out);
  WAV narasi per beat; mix dan subtitle dari measured Whisper word timing
  pada mix final.
- **Stage:** audio, whisper, video, verify, report. Tiap stage menulis
  outputnya ke `work/` dan bisa diulang. Stage video memakai
  `build_segments`, `check_replay`, `detect_freeze`, `verify_piece` dari
  `pipeline/blocking.py` (shared code, bukan duplikat).
- **Output:** final MP4 + SRT + `assembly_report.json` +
  `verify_report.json` + `video_report.json` + contact sheet.
- **Gate yang mengikat jalur ini:** footage manifest (§14), window
  validation (§14), Maker QC content-based (§15), Independent QC,
  founder approval. QC tidak boleh dilewati lewat jalur produksi alternatif.
- **Serial compatibility:** jalur one-shot memakai fungsi shared dari
  `pipeline/blocking.py` dan tidak mengubah perilaku jalur serial.
  Perubahan apa pun pada shared code diuji terhadap E2E serial ep01
  sebelum dipakai.

Kontrak produksi bersama (serial dan one-shot) yang mengikat jalur ini
ada di `references/17-production-contract.md` (W2-01): production mode,
source manifest, actual timeline, approved source ranges, editing
operations, final artifact identity, integrasi QC dan founder approval,
serta larangan driver ad-hoc dan jalur produksi ketiga. Template
konfigurasi reusable driver one-shot ada di
`references/templates/oneshot-config-template.yaml`; loader-nya
(`load_oneshot_config()` di `pipeline/review.py`, F-W2-03) terbukti
bekerja untuk episode berbeda lewat fixture sintetis
(`tests/test_hardening.py`, TestFW203). Driver Jahitan masih hardcode
path; migrasi driver ke template tidak dilakukan di final hardening.

## 18. Yang TIDAK berubah di Wave 1 (defer ke Wave 2/3)

Yang di bawah ini didefer di Wave 1; sebagian selesai di Wave 2 (lihat §20),
sisanya tetap defer.

- Perubahan kode C-01 sampai C-12 (assessment D13). **Selesai di Wave 2:**
  flag `--allow-cover` dan fail-closed cover di `blocking.py`; cek durasi
  maksimum di `verify_piece`; dukungan artefak blocking/one-shot di
  `review.py` dan `qc-gate` (oneshot-gate). **Tetap defer ke Wave 3:**
  content-based parsing di `review.py`; editorial one-shot di
  `blocking.py`/`plan_shots`; jendela hening total di `sound.mix`; subtitle
  dari mix final; field `transition` di `blocking.py`; generator
  motion-prompt; validasi `characters_in_scene` / `props` / `location_time`
  di `check`; filter upscale; generate manifest otomatis dari `plan.json`.
- `references/15-shared-schema.md` tetap LOCKED; perubahan hanya lewat
  decision log dengan approval Sabil. **Wave 2 mengubahnya satu kali** (field
  `verdict` + `resolution` di §1.3) lewat decision log baris 24 di
  `IMPROVEMENT_PLAN.md` dengan ACC founder 10 Des 2026 01:17 WIB.
- Audio pipeline tidak diubah.
- `pipeline/blocking.py` masih berisi jalur cover Ken Burns yang dilarang
  untuk produksi baru. Larangan tetap docs-only di Wave 1; **fail-closed di
  kode masuk Wave 2 (selesai)** dan berlaku untuk produksi berikutnya.
- Tidak ada sistem duplikat yang dibuat di Wave 1.

## 19. Status implementasi Wave 1

| Improvement | Status Wave 1 | Bukti |
|---|---|---|
| IMP-P0-01 Character identity lock | IMPLEMENTED (proses + template) | 16 §3, continuity-locks template |
| IMP-P0-02 Hero prop lock | IMPLEMENTED (proses + template) | 16 §4, continuity-locks template, 15 §2.3 |
| IMP-P0-03 Wardrobe state lock | IMPLEMENTED (proses + template) | 16 §5, shot-list template |
| IMP-P0-04 Narrative evidence readable | IMPLEMENTED (proses + template) | 16 §11, shot-list template |
| IMP-P0-05 Repetition prevention | IMPLEMENTED (proses + checklist) | 16 §13, Maker QC template |
| IMP-P0-06 Manifest + window validation | IMPLEMENTED (proses + template) | 16 §14, footage-manifest template |
| IMP-P0-07 Alignment gate | IMPLEMENTED (proses + checklist) | 16 §10, §15, shot-list template |
| IMP-P0-08 Maker QC effectiveness | IMPLEMENTED (proses manual + template) | 16 §15, maker-creative-qc template |
| IMP-P1-01 Environment lock | IMPLEMENTED (proses + template) | 16 §6, continuity-locks template |
| IMP-P1-02 Style lock | IMPLEMENTED (proses + template) | 16 §7, continuity-locks template |
| IMP-P1-03 Ending continuity | IMPLEMENTED (proses + checklist) | 16 §12, shot-list + manifest template |
| IMP-P1-04 Duration policy | IMPLEMENTED (dokumen) | 16 §8, duration-exception template |
| IMP-P1-05 Face-crop policy | IMPLEMENTED (dokumen) | 16 §16, 14 §3, 02 §6, SKILL.md |
| IMP-P1-06 One-shot production path | IMPLEMENTED (kontrak dokumen) | 16 §17, 13 §10 |
| IMP-P2-01 Cover/filler guard | NOT_CHECKED di Wave 1 | Defer Wave 2 ("filler prevention"); larangan docs-only tetap berlaku |
| IMP-P2-02 Subtitle from final mix | NOT_CHECKED di Wave 1 | Defer Wave 3; pipeline audio/subtitle tidak diubah |
| IMP-P2-03 Upscale + artifact hygiene | NOT_CHECKED di Wave 1 | Defer Wave 3; tidak ada perubahan script upscale |

TESTED: regression test checklist Wave 1 diterapkan pada Jahitan Terakhir
sebagai baseline (lihat Wave 1 implementation report). PRODUCTION_VALIDATED:
belum ada (tidak ada episode baru yang diproduksi dengan safeguards ini);
status ini hanya bisa diisi setelah episode berikutnya tayang dan diaudit.

## 20. Status implementasi Wave 2 (Shared Pipeline Reliability)

| Item Wave 2 | Status | Bukti |
|---|---|---|
| F-W1-01 test reporting | IMPLEMENTED + TESTED | Laporan Wave 1 §5: 182 executed, 174 passed, 8 skipped, 0 failed; alasan skip + release validation coverage dicatat |
| F-W1-02 checklist count | IMPLEMENTED + TESTED | Template aktual 38 item (C8+P5+E6+S10+D9); laporan Wave 1 disinkronkan ke 38 |
| F-W1-03 working tree isolation | IMPLEMENTED + TESTED | `pipeline/sound.py` tetap staged, tidak disentuh dan tidak masuk commit Wave 2; baseline regresi dibedakan dari working tree |
| F-W1-04 approved window policy | IMPLEMENTED + TESTED | 16 §14 alur 4 langkah; exception window tanpa revalidation tidak berlaku (`exception_covers`, test_wave2 13) |
| F-W1-05 validation status separation | IMPLEMENTED + TESTED | Laporan Wave 1 §5/§7 dan 16 §15: 5 jenis bukti dipisah; 18/18 coverage bukan bukti deteksi di produksi |
| W2-01 one-shot production path (opsi B) | IMPLEMENTED + TESTED | `references/17-production-contract.md`, oneshot-config template, `validate_oneshot_assembly()` + `horror.py oneshot-gate`; 18 test Wave 2 |
| W2-02 shared QC gate | IMPLEMENTED + TESTED | `review.py` + `qc-gate` diperluas (Maker/Independent records, founder gate, verdict/resolution di 15 §1.3); decision matrix di `references/18-qc-gate-decision-matrix.md` |
| W2-03 assembly window enforcement | IMPLEMENTED + TESTED | `validate_windows()` di `review.py`; manifest hilang/rusak = blocking; test_wave2 03-06 |
| W2-04 filler prevention | IMPLEMENTED + TESTED | `detect_filler()` + cover fail-closed di `plan_shots`/`cmd_blocking`; test_wave2 07-08, test_blocking cover tests |
| W2-05 duration & exception mechanism | IMPLEMENTED + TESTED | `duration_policy()` di `common.py` (episode -> repo -> built-in), `check_duration()`; test_wave2 12/14/15 |
| Release integrity (§4 review) | IMPLEMENTED + TESTED | `qc_binding()`/`parts_binding()` extra (record QC, founder, manifest) + verifikasi di `qc_gate()`; test_wave2 16, test_qc founder tests |
| F-W2-01 exception fail closed | IMPLEMENTED + TESTED | `exception_covers()` di `pipeline/review.py`: missing/mismatched hash = BLOCK, invalid binding = BLOCK; test_hardening TestFW201 (6 test) |
| F-W2-02 segment plan integrity | IMPLEMENTED + TESTED | `seg_plans_hash()` (aggregate SHA-256) terikat di binding (`seg_plans_sha256`), stale check di `validate_oneshot_assembly`, `verify_oneshot_gate()` + `oneshot-gate --verify-only`; test_hardening TestFW202 (7 test) |
| F-W2-03 reusable one-shot driver | IMPLEMENTED + TESTED | `load_oneshot_config()` di `pipeline/review.py`; terbukti untuk episode berbeda lewat fixture sintetis; migrasi driver Jahitan ke template TIDAK dilakukan (bukan prerequisite) |
| F-W2-04 creative acceptance authority | IMPLEMENTED + TESTED | `creative_qc_findings()` tidak lagi membaca inline `decision`/`decided_by`; hanya founder decision di `qc_decisions.json` atau founder exception scope `creative` (`finding_ids` + hash cocok) yang menutup temuan; matriks 18 baris 14-16 dikoreksi + baris 38-40; 15 §1.3 diklarifikasi; test_hardening TestFW204 (11 test) |
| F-W2-05 regression integrity | IMPLEMENTED + TESTED | Pelaporan aktual dipertahankan (206 executed, 198 passed, 8 skipped, 0 failed); alasan 8 skip didokumentasikan di 16 §15; gated run dengan `HORROR_RUN_REGRESSION=1` dicoba di konsolidasi (lihat laporan final) |

PRODUCTION_VALIDATED: belum ada (tidak ada episode baru yang diproduksi
dengan Wave 2); status ini hanya bisa diisi setelah episode berikutnya
tayang dan diaudit. Wave 3 HOLD.
