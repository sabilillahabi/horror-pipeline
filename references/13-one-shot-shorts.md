# 13 - Short sekali tamat (one-shot)

Keputusan Bil, 2 Des 2026. Berlaku untuk semua cerita sekali tamat Kemenyan Malam. Aturan lengkap ada di
sini; 01 (durasi), 02 1c (gambar 9:16), 03 (tempo/suara), 04 (sound), 12-B (narator/tokoh) tetap berlaku
kecuali disebut lain di bawah.

**FORMAT LOCK (Bil, 8 Des 2026): engine one-shot adalah 3D blocking (Blender) + generator video Muse,
sama seperti episode (14). ComfyUI/Kaggle PENSIUN dan tidak lagi dipakai di produksi.**
Kemenyan Menyala dan Jangan Jawab Panggilan Itu dulu di-render di ComfyUI (Wan 2.2, Kaggle); file dan
workflow lamanya (`workflows/wan22_*.json`) tinggal sebagai arsip, tidak direferensikan aturan mana pun.
Aturan cerita di dokumen ini (durasi, twist, no-label, gaya 1:1, makhluk diizinkan) TIDAK berubah,
yang ganti hanya mesin render.

**Standar kreatif aktif (9 Des 2026):** `rules/cinematography.md` dan `rules/editorial-pacing.md` wajib dibaca. Keduanya mengatur shot design, source vs editorial duration, intentional hold, visual feasibility dan maker QC. Tidak ada formula kamera, jumlah shot, atau durasi shot wajib.

## 1. Bentuk
- Satu cerita lengkap dalam SATU Short vertikal 9:16, tidak ada part 2. Mulai arahan Bil 8 Des 2026, one-shot juga dibuat versi long 16:9, tapi DIPRODUKSI ULANG dari awal untuk format long, termasuk naskah baru. Jangan pakai naskah yang sudah dipakai, baik vertikal maupun long, dan bukan diambil dari klip vertikal. Durasi long mengikuti long episode (kisaran 10-14 menit, estimasi). Vertikal tetap yang utama.
- Durasi mengikuti part biasa (01): estimasi 2:30–2:50 (guidance A01), BUKAN target. Durasi mengikuti naskah dan visual mengikuti narasi; tidak ada still/freeze untuk mengejar angka. Guideline internal ≤ 2:55; batas platform YouTube Shorts 3:00 (kebijakan durasi empat lapis, 16 §8), ±280–320 kata
  (guidance A01) pada ±115 wpm. Bukan format Short Noir and Waffle (35–50 dtk).
- Tayang Jumat–Sabtu 19:00 WIB (07). Satu file per slot; file yang sama ke YouTube Shorts + TikTok + IG Reels
  + FB Reels. Profil one-shot vs serial vs long-form dibedakan di SKILL.md (Profil produksi).
- Baris pertama = hook (2–3 detik pertama), baris terakhir = akhir yang tajam (temuan/cliffhanger). Tidak ada
  "Bersambung", tidak ada kartu penutup/outro (outro channel hanya di video panjang, 03).
- Pinned comment dan Related video sama-sama mengarah ke Juru Kunci Part 1 - one-shot adalah pintu masuk
  ke serial.

## 2. Gambar: blocking still 9:16 langsung (14)
- Gambar scene adalah **blocking still Blender 9:16 (Workbench, 1080x1920)** per sudut yang diperlukan oleh shot design. Coverage mengikuti narrative intent dan durasi audio aktual, bukan satu source 10 detik per beat. Gambar scene TIDAK lagi dari Flow.
- Character design sheet tetap landscape (referensi verifikasi, bukan frame video dan bukan image input,
  image input utama adalah hero-frame, 14 §3).
- Subjek utama terbaca di frame 9:16, headroom dan safe area subtitle terjaga; subject placement mengikuti komposisi.

## 2c. Judul atas (watermark)
- Judul channel "Kemenyan Malam" di atas memakai teks polos dengan drop shadow halus - tanpa kotak
  hitam transparan di belakangnya (kotak kelihatan kaku; drop shadow sudah terbukti terbaca jelas di
  atas jendela terang maupun langit fajar).
- Aturan no-label (Bil, 5 Des 2026): one-shot TIDAK memakai label atas (judul episode / eps / part)
  yang dibakar ke video - hanya watermark "Kemenyan Malam" di atas. Label "<Judul> · Eps N · Part N/M"
  hanya untuk part episode bersambung, bukan one-shot. Label lama pada video yang sudah jadi dihapus
  via `*_nolabel.ass`, tanpa re-render.

## 2b. Gaya visual: 1:1 sama dengan video Kemenyan Malam lain
- Gaya visual one-shot HARUS 1:1 sama dengan video Kemenyan Malam lain (episode Juru Kunci) - bukan gaya
  lain (bukan kartun terang, bukan fotorealistis, bukan anime).
- Pakai `style_block` yang SAMA persis dengan episode (dari `story.yaml` Juru Kunci / `style_kit.yaml`):
  *"Dark semi-realistic digital painting, muted colors, cinematic lighting."* Satu-satunya yang berubah
  adalah `composition_block` versi vertikal (02, 1c) - gaya lukisnya tidak berubah.
- Gaya dijaga lewat `style_block` verbatim di prompt generate + hero-frame karakter (14 §3), bukan
  lampiran Flow. Culture lock sama: pedesaan Jawa, gapura batu, kijing/nisan Jawa, tanpa elemen Eropa, tanpa teks di gambar.
- Culture lock sama: pedesaan Jawa, gapura batu, kijing/nisan Jawa, tanpa elemen Eropa, tanpa teks di gambar.
- Suara, tempo (±115 wpm), sound, dan loudness (−14 LUFS) juga sama dengan episode - yang beda hanya yang
  tertulis di 13 ini (9:16, 3D blocking + generator video Muse, makhluk diizinkan).
- Cek visual: bandingkan gambar one-shot berdampingan dengan gambar episode (b001 / character sheet) sebelum
  diterima - wajah, baju, gaya harus sama, bukan cuma komposisi.

## 3. Animasi: 3D blocking + generator video Muse, klip 10 detik, tanpa chaining (format lock, Bil 8 Des 2026)
- SEMUA beat dianimasikan dengan **generator video Muse**, bukan hanya hook/klimaks/final. Cara kerja sama
  seperti remake ep01 (14): scene di-blocking di Blender per lokasi, still Workbench 1080x1920 jadi start
  image, hero-frame jadi image input utama karakter, prompt gerak per beat. **Maks 6 klip per ronde.**
- Klip **bisu**: setiap prompt diakhiri *"No speech, no narration, no dialogue. Characters do not speak or
  lip-sync. Ambient sound only."* Narasi dipasang terpisah (Gemini TTS), bukan dari klip.
- Native **~704x1248, 24 fps, 10 detik** per source; upscale Lanczos ke 1080x1920. Periksa t=1/5/9, first/last, action/reveal, dan rentang yang benar-benar dipakai. **Edge-frame gate wajib (16 §15.1, sejak koreksi Sumur v2):** frame 1 detik pertama dan terakhir tiap segmen dicek tiap 0,1 detik — sampling t=1/5/9 saja BUTA terhadap blockout leakage 0-0,9 detik di awal klip (generator membuka dari still blocking mentah lalu morph ke lukis). Window tidak boleh mulai di 0,0 kecuali t=0,05 DAN t=0,5 terverifikasi painted; safe trimming point dari actual visual output, bukan hardcoded 0,5 detik. Jangan chaining last-frame. Satu beat boleh memakai beberapa shot, satu shot boleh melintasi beat bila kontinuitas mendukung. Source 10 detik bukan durasi editorial; gunakan in/out yang termotivasi. Jumlah generation hanya estimasi.
- Start image = blocking still 9:16 (atau reframe/crop dari blocking still untuk sudut close-up),
  tanpa crop yang mengubah komposisi. Hero-frame karakter dilampirkan sebagai image input utama (14 §3);
  character sheet hanya pembanding saat verifikasi, bukan input.
- Motion prompt bahasa Inggris mengikuti `rules/motion-prompts.md`: concise FULL state lock + aksi konkret yang relevan + kamera/fokus termotivasi (locked-off sah), anti-warping. Jangan mengulang atau mengubah identitas yang sudah dikunci input. Pace, expression dan light mengikuti adegan.
- **Tidak ada cover freeze/zoom-pan sebagai filler.** Cukupi slot audio dengan footage nyata yang usable dan editing termotivasi, jumlah shot sesuai kebutuhan. Painted last-frame cover juga dilarang untuk produksi baru. Jika assembly belum mendukung edit yang diinginkan, gunakan jalur existing yang terbukti atau eskalasi blocker; jangan mengklaim fitur tersedia.
- Aturan "Video Flow berbayar tidak dipakai" (12-A) tetap berlaku, generator Muse bukan Flow video.
- Klip gagal: inspeksi root cause (prompt, reference, blocking, action, framing, trimming). Koreksi yang diperlukan, jangan retry membabi buta.

## 4. Sudut kamera, acting dan editing
Gunakan `rules/cinematography.md` dan `rules/editorial-pacing.md` sebagai standar aktif. Pilih shot size, angle, movement atau locked-off, lighting dan composition berdasarkan fungsi dramatis. Hindari OTS/frontal/push-in yang monoton; framing yang diulang dengan tujuan perbandingan atau callback diperbolehkan. Tidak ada wajib satu wide, satu CU, atau gerakan berbeda di setiap beat. Cermin harus terbaca reflektif; properti naratif harus akurat; aksi, eyeline, ekspresi dan kontak fisik harus nyambung. Jangan membocorkan reveal; periksa exact cue pada hasil assembly. Pilih edit yang efektif, bukan formula mekanis.

## 5. Makhluk/setan lokal Indonesia sebagai tokoh (diizinkan)
- One-shot BOLEH memakai makhluk/setan lokal Indonesia sebagai tokoh (kuntilanak, pocong, genderuwo, tuyul,
  wewe gombel, dan sejenisnya) - cerita bersambung Juru Kunci tetap memakai tokoh yang sudah ditetapkan di
  outline.
- Syarat: tidak melanggar aturan platform (YouTube/IG/TikTok) - tanpa kekerasan grafis (darah berlebihan,
  penyiksaan, pembunuhan eksplisit), tanpa konten seksual, tanpa ujaran kebencian. Horor lewat suasana,
  sugesti, dan suara - bukan lewat gambar sadis.
- Makhluk baru = tokoh baru (12-B): tambah di `story.yaml` (character_block + voice + style, satu voice satu
  tokoh dalam satu cerita) + satu gambar referensi karakter di style kit. Maks 4 peran bersuara per one-shot
  (termasuk narator); tokoh tanpa dialog tidak dihitung.
- Culture lock tetap berlaku: pedesaan Jawa, tanpa elemen Eropa, tanpa teks di gambar.

## 6. Naskah/narasi: struktur 5 bagian (durasi) + twist yang bikin rewatch
Struktur naskah (durasi dipilih supaya total mendarat di estimasi 2:30-2:50, ±280-320 kata; keduanya guidance A01).
Struktur 5 bagian ini SATU referensi, bukan formula wajib (A03): cerita boleh memakai struktur lain selama hook,
payoff, dan kausalitas terjaga.
1. **Hook 0-3 detik (wajib mandiri):** kalimat pertama dan visual pertama langsung konflik/anomali konkret POV "aku"
   yang bikin penonton berhenti swipe. Dilarang eksposisi pasif atau backstory di 30 detik pertama, dan jangan
   membocorkan twist atau jawabannya di judul/kalimat awal.
2. **Setup (20-25 dtk):** siapa tokohnya, di mana, kenapa dia ada di situ, dan tanam satu detail kecil yang kelihatan
   sepele (akan dibalik maknanya di akhir).
3. **Eskalasi + Midpoint Re-hook (90-100 dtk):** tiga tanda yang makin parah (visual, suara, fisik), masing-masing
   dengan SFX dan visual yang mendukung. Midpoint re-hook, perubahan tensi, dan variasi shot dipilih menurut kebutuhan cerita. Rentang 1:00–1:20 dan 30–40 detik hanya contoh untuk cerita yang sesuai, bukan kewajiban.
4. **Puncak dan twist (25-30 dtk):** putaran/temuan yang membalik arti cerita dari detail kecil di setup. Twist
   dijawab di dalam Short itu sendiri (bukan "tunggu part 2"), tetapi **dilarang keras over-explain** atau ceramah
   menjelaskan lore/mitos panjang lebar di paruh akhir (evaluasi *Jangan Jawab Panggilan Itu* vs *Kemenyan yang
   Menyala Sendiri*). Biarkan penonton menyambungkan petunjuknya sendiri supaya terpancing rewatch dan berteori di komentar.
5. **Penutup potong ketat (3-5 dtk):** resolusi sesuai cerita; potongan 0,5–0,8 detik dan SFX hit hanya contoh jika tepat. Beri ruang bagi payoff emosional bila perlu; engagement organik tanpa memaksa formula.
- Narasi orang pertama "aku", pacing natural/tegang tanpa jeda yang terlalu lambat (tempo ±115 wpm, 03).
- Tiap beat punya fungsi yang jelas (tidak ada beat pengisi).
- Judul relevan dengan isi, langsung premis/misteri tanpa membocorkan jawaban.
- Visual + narator + narasi satu paket: gambar scene, gerakan kamera, dan SFX mengikuti beat narasi (bukan
  hiasan lepas), dan nol `reuse` zoom/pan statis.

## 7. Suara narator (character-based casting)
- **Character-based voice casting (Bil, 11 Des 2026; menggantikan LOCK
  Varo/Aoede, 2-8 Des 2026 — LOCK DITARIK).** Aboy berwenang memilih
  suara narator/tokoh dan TTS provider gratis berdasarkan usia,
  kepribadian, latar belakang, kondisi emosional karakter, genre dan
  atmosfer, sudut pandang narasi. Varo dan Aoede tetap boleh dipakai
  apabila cocok, tetapi bukan mandatory. Kunci identitas suara per
  karakter, bukan satu suara untuk seluruh channel. Narrator preview
  30-45 dtk + listening QC + founder ACC suara WAJIB sebelum full TTS
  generation. Technical Audio PASS tidak otomatis berarti Narrator
  Performance PASS. Storytelling Performance Standard: narator seperti
  storyteller profesional yang menceritakan pengalaman, bukan AI
  membaca teks; suara berat/lambat/berbisik bukan formula wajib horor.
- Style + expression WAJIB di setiap generate TTS (Bil, 8 Des 2026): jangan generate dengan arahan tempo saja
  atau polos. Style file harus berisi arahan narator horor (tenang, terukur, tegang) dengan ekspresi mengikuti
  emosi tiap segmen (hook misterius/lirih, eskalasi makin tidak nyaman, klimaks mencekam, penutup pelan dan
  pasrah). Suara tetap konsisten; yang berubah hanya ekspresi penyampaiannya.
- Tokoh lain: satu voice satu tokoh dalam satu cerita (12-B); cek katalog voice dulu (03).

## 7A. Visual Consistency QC (permanen, Bil 11 Des 2026)
- Periksa: character identity, facial features, usia, body proportions; wardrobe, footwear, accessories; hero prop design, material, warna, ukuran; environment + spatial continuity; art style, texture, tingkat detail; lighting sesuai waktu dan konteks adegan.
- Periksa konsistensi ANTAR-SHOT, ANTAR-BEAT, dan KESELURUHAN final assembly, bukan hanya kualitas tiap klip secara terpisah. Shot yang bagus secara individual belum tentu layak dipakai bila tidak konsisten dengan keseluruhan film.
- Acuan: reference sheet + hero-frame. Kategorikan inconsistency berdasarkan dampak terhadap immersion, narrative clarity, visual continuity. Material inconsistency WAJIB memblokir Maker Creative PASS.
- Kentongan: jangan perluas generation budget yang disepakati; optimalkan via unused clean footage + editing; catat residual inconsistencies secara jujur untuk keputusan founder. Berlaku penuh mulai Tetangga Baru + Siaran Besok Pagi.
- Pelajaran Kentongan V2 (Jepeng, Independent QC V2, 11 Des 2026): setelah penggantian TTS apa pun, periksa ulang sinkronisasi level aksi (aksi visual vs narasi per beat, bukan hanya subtitle timing dan durasi total beat) dan kontinuitas lighting kronologis (urutan waktu antar beat). Temuan V2 yang diterima sebagai limitasi episode-spesifik: B06 aksi visual tertinggal narasi, B07 ketukan narasi mendahului visual, B08 kedatangan warga mendahului visual aftermath, inkonsistensi lighting fajar-ke-malam sebelum B11.

## 8. Produksi (urutan kerja)
- Tahap 0 (tanya Bil): cerita + narator (laki/perempuan), naskah sudah dikunci atau tulis dulu, blocking still
  sudah ada atau butuh dibuat, target upload + deadline.
- Naskah disetujui → Visual Feasibility Review + master reference/spatial/prop lock sebelum audio lock → narrator preview (30-45 dtk) + founder ACC suara → TTS (suara terpilih per karakter) → critical motion/payoff previews + maker self-review sebelum bulk generation → Muse (maks 6 klip per ronde) → editing/sound → final maker playback QC → independent QC + founder approval. Gunakan workflow existing. Template dan checklist Wave 1: 16 dan `references/templates/`.
- Setelah QC lolos dan founder approval: tulis publish.md (07) + buat thumbnail Shorts 9:16: lukisan bersih dengan image generator Muse, judul episode ditempel manual (PIL) Noto Serif Bold di 67% tinggi gambar (11 A3, LOCK) — bila judul terlalu panjang untuk satu baris pada ukuran font Jahitan, pecah dua baris dengan font tetap 84px dan blok berpusat di 67% (11 A3, LOCK dua baris, Bil 11 Des 2026), sebelum Bil upload.
- SFX + ambience + music mengikuti 04 (music + ambience + ≥8 SFX; build menolak tanpa sound.yaml).

## 9. Scare / audio craft (menakutkan, bukan cuma sedih)
- Sisipkan **1–2 momen hening total 1–2 detik (BGM/drone dimatikan)** tepat sebelum beat scare:
  kontras hening ke suara keras bikin kagetnya jauh lebih keras daripada scare di atas musik terus-menerus.
  Tandai momen ini di `sound.yaml` (misal `mute_on_beats` + jeda hening sebelum SFX scare). Ini satu contoh
  intentional hold; hold yang disengaja diizinkan di beat mana pun selama dicatat lewat `intent` (aturan umum: 01, Guidance A01/A03/A04).
- Kalau hantu/tokoh berbicara atau membisikkan nama/kalimat, pakai
  **voice karakter yang berbeda dan jelas dari narator** (misal
  narator + satu voice bisik/serak untuk entitas). Jangan narator
  yang membacakan dialog hantu dengan suara yang sama. Daftarkan
  voice itu sebagai tokoh di `story.yaml` (12-B); maks 4 peran
  bersuara per one-shot.
- Ancaman harus nyata dan dekat: tokoh dalam bahaya langsung (bukan cuma sedih/melankolis), tapi tetap
  dalam aturan platform - tanpa kekerasan grafis, tanpa konten seksual, tanpa ujaran kebencian. Horor
  lewat suasana, sugesti, dan suara.

## 10. Jalur produksi one-shot yang didukung (Wave 1, 10 Des 2026)

Keputusan Wave 1: **opsi B:** driver one-shot yang ada didokumentasikan
melalui kontrak input/output, reusable configuration, dan shared QC
integration (16 §17). Risiko regresi paling rendah. Opsi A (extend
`blocking.py`) dievaluasi di Wave 2; migrasi kode tidak dilakukan di Wave 1.
Jangan membuat driver ad-hoc baru untuk setiap episode.

Kontrak jalur one-shot (pola `build_jahitan.py`, 581 baris, folder kerja
episode):

- **Input:** `script.yaml` + `sound.yaml` episode; `blocking.yaml` (peta
  klip: beat ke file, `clips_dir`, `stills_dir`, `work_dir`); shot plan
  kustom (multi-shot per beat, punch-in crop "detail" sebagai pengganti
  cover, jendela hening total, label kosong, fade-out); WAV narasi per beat;
  mix dan subtitle dari measured Whisper word timing pada mix final.
- **Stage:** audio, whisper, video, verify, report. Tiap stage menulis
  outputnya ke `work/` dan bisa diulang. Stage video memakai
  `build_segments`, `check_replay`, `detect_freeze`, `verify_piece` dari
  `pipeline/blocking.py` (shared code, bukan duplikat).
- **Output:** final MP4 + SRT + `assembly_report.json` +
  `verify_report.json` + `video_report.json` + contact sheet.
- **Gate yang mengikat jalur ini:** footage manifest (16 §14), window
  validation (16 §14), Maker QC content-based (16 §15), Independent QC,
  founder approval. QC tidak boleh dilewati lewat jalur produksi alternatif.
- **Serial compatibility:** jalur one-shot memakai fungsi shared dari
  `pipeline/blocking.py` dan tidak mengubah perilaku jalur serial. Perubahan
  apa pun pada shared code diuji terhadap E2E serial ep01 sebelum dipakai.

Kontrak produksi bersama (serial dan one-shot) yang mengikat jalur ini
ada di `references/17-production-contract.md`: production mode, source
manifest, actual timeline, approved source ranges, editing operations,
final artifact identity, integrasi QC dan founder approval, serta
larangan driver ad-hoc dan jalur produksi ketiga.
