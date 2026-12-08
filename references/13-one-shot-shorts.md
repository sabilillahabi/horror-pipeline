# 13 — Short sekali tamat (one-shot)

Keputusan Bil, 2 Des 2026. Berlaku untuk semua cerita sekali tamat Kemenyan Malam. Aturan lengkap ada di
sini; 01 (durasi), 02 1c (gambar 9:16), 03 (tempo/suara), 04 (sound), 12-B (narator/tokoh) tetap berlaku
kecuali disebut lain di bawah.

**FORMAT LOCK (Bil, 8 Des 2026): engine one-shot adalah 3D blocking (Blender) + generator video Muse,
sama seperti episode (14). ComfyUI/Kaggle PENSIUN dan tidak lagi dipakai di produksi.**
Kemenyan Menyala dan Jangan Jawab Panggilan Itu dulu di-render di ComfyUI (Wan 2.2, Kaggle); file dan
workflow lamanya (`workflows/wan22_*.json`) tinggal sebagai arsip, tidak direferensikan aturan mana pun.
Aturan cerita di dokumen ini (durasi, twist, no-label, gaya 1:1, makhluk diizinkan) TIDAK berubah,
yang ganti hanya mesin render.

## 1. Bentuk
- Satu cerita lengkap dalam SATU Short vertikal 9:16, tidak ada part 2. Mulai arahan Bil 8 Des 2026, one-shot juga dibuat versi long 16:9, tapi DIPRODUKSI ULANG dari awal untuk format long, termasuk naskah baru. Jangan pakai naskah yang sudah dipakai, baik vertikal maupun long, dan bukan diambil dari klip vertikal. Durasi long mengikuti long episode (kisaran 10-14 menit, estimasi). Vertikal tetap yang utama.
- Durasi mengikuti part biasa (01): estimasi 2:30–2:50 (guidance A01), BUKAN target. Durasi mengikuti naskah dan visual mengikuti narasi; tidak ada still/freeze untuk mengejar angka. Batas teknis ≤ 2:55 (keras, batas YouTube Shorts), ±280–320 kata
  (guidance A01) pada ±115 wpm. Bukan format Short Noir and Waffle (35–50 dtk).
- Tayang Jumat–Sabtu 19:00 WIB (07). Satu file per slot; file yang sama ke YouTube Shorts + TikTok + IG Reels
  + FB Reels. Profil one-shot vs serial vs long-form dibedakan di SKILL.md (Profil produksi).
- Baris pertama = hook (2–3 detik pertama), baris terakhir = akhir yang tajam (temuan/cliffhanger). Tidak ada
  "Bersambung", tidak ada kartu penutup/outro (outro channel hanya di video panjang, 03).
- Pinned comment dan Related video sama-sama mengarah ke Juru Kunci Part 1 — one-shot adalah pintu masuk
  ke serial.

## 2. Gambar: blocking still 9:16 langsung (14)
- Gambar scene adalah **blocking still Blender 9:16 (Workbench, 1080x1920)** per sudut/shot, beat narasi
  yang panjang dipecah jadi beberapa sudut (wide / medium / close-up), jadi satu one-shot 2:30–2:50 memakai
  satu klip 10 detik per beat/sudut (lihat §3), bukan ±9 gambar. Gambar scene TIDAK lagi dari Flow.
- Character design sheet tetap landscape (referensi verifikasi, bukan frame video dan bukan image input,
  image input utama adalah hero-frame, 14 §3).
- Subjek utama di tengah frame 9:16, headroom di atas, area atas/bawah aman dari subtitle.

## 2c. Judul atas (watermark)
- Judul channel "Kemenyan Malam" di atas memakai teks polos dengan drop shadow halus — tanpa kotak
  hitam transparan di belakangnya (kotak kelihatan kaku; drop shadow sudah terbukti terbaca jelas di
  atas jendela terang maupun langit fajar).
- Aturan no-label (Bil, 5 Des 2026): one-shot TIDAK memakai label atas (judul episode / eps / part)
  yang dibakar ke video - hanya watermark "Kemenyan Malam" di atas. Label "<Judul> · Eps N · Part N/M"
  hanya untuk part episode bersambung, bukan one-shot. Label lama pada video yang sudah jadi dihapus
  via `*_nolabel.ass`, tanpa re-render.

## 2b. Gaya visual: 1:1 sama dengan video Kemenyan Malam lain
- Gaya visual one-shot HARUS 1:1 sama dengan video Kemenyan Malam lain (episode Juru Kunci) — bukan gaya
  lain (bukan kartun terang, bukan fotorealistis, bukan anime).
- Pakai `style_block` yang SAMA persis dengan episode (dari `story.yaml` Juru Kunci / `style_kit.yaml`):
  *"Dark semi-realistic digital painting, muted colors, cinematic lighting."* Satu-satunya yang berubah
  adalah `composition_block` versi vertikal (02, 1c) — gaya lukisnya tidak berubah.
- Gaya dijaga lewat `style_block` verbatim di prompt generate + hero-frame karakter (14 §3), bukan
  lampiran Flow. Culture lock sama: pedesaan Jawa, gapura batu, kijing/nisan Jawa, tanpa elemen Eropa, tanpa teks di gambar.
- Culture lock sama: pedesaan Jawa, gapura batu, kijing/nisan Jawa, tanpa elemen Eropa, tanpa teks di gambar.
- Suara, tempo (±115 wpm), sound, dan loudness (−14 LUFS) juga sama dengan episode — yang beda hanya yang
  tertulis di 13 ini (9:16, 3D blocking + generator video Muse, makhluk diizinkan).
- Cek visual: bandingkan gambar one-shot berdampingan dengan gambar episode (b001 / character sheet) sebelum
  diterima — wajah, baju, gaya harus sama, bukan cuma komposisi.

## 3. Animasi: 3D blocking + generator video Muse, klip 10 detik, tanpa chaining (format lock, Bil 8 Des 2026)
- SEMUA beat dianimasikan dengan **generator video Muse**, bukan hanya hook/klimaks/final. Cara kerja sama
  seperti remake ep01 (14): scene di-blocking di Blender per lokasi, still Workbench 1080x1920 jadi start
  image, hero-frame jadi image input utama karakter, prompt gerak per beat. **Maks 6 klip per ronde.**
- Klip **bisu**: setiap prompt diakhiri *"No speech, no narration, no dialogue. Characters do not speak or
  lip-sync. Ambient sound only."* Narasi dipasang terpisah (Gemini TTS), bukan dari klip.
- Native **~704x1248, 24 fps, 10,0 detik** per klip; upscale ffmpeg lanczos ke 1080x1920; cek ffprobe +
  motion + frame t=1/5/9 sebelum acceptance. **Batas keras: satu klip 10 detik per beat/sudut.** Jangan
  pernah chaining last-frame ke klip berikutnya, tiap klip dibuat segar dari start image-nya sendiri.
  Beat narasi yang panjang dipecah jadi beberapa sudut terpisah (wide / medium / close-up), masing-masing
  satu klip 10 detik, lalu dipotong (hard cut) di editing. Satu one-shot 2:30–2:50 ≈ 15–25 klip
  (guidance, tergantung pecahan shot).
- Start image = blocking still 9:16 (atau reframe/crop dari blocking still untuk sudut close-up),
  tanpa crop yang mengubah komposisi. Hero-frame karakter dilampirkan sebagai image input utama (14 §3);
  character sheet hanya pembanding saat verifikasi, bukan input.
- Motion prompt mengikuti `rules/motion-prompts.md` (satu aksi utama + satu gerak kecil, satu gerakan
  kamera, 40–80 kata, pacing horor pelan). Jangan buka prompt dengan static lock, sebut satu gerakan
  kamera konkret + satu aksi karakter konkret; anti-warping di negative prompt.
- Prompt generate klip dalam BAHASA INGGRIS (Bil, 8 Des 2026): prompt detail berbahasa Inggris, deskripsi
  FULL state (karakter + pakaian + lokasi + properti + cahaya), gerakan kamera konkret + aksi karakter
  konkret, negative prompt dengan anti-warping. Kosakata Indonesia tidak lengkap dan bikin generator salah
  paham.
- TIDAK ADA cover freeze + zoom/pan (Bil, 8 Des 2026): slot beat yang lebih panjang dari 10 detik dipecah
  jadi DUA KLIP ASLI (split: klip + klip, hard cut), bukan klip + cover frame diam yang di-zoom/pan. Cover
  dari frame terakhir (meski frame lukisan, bukan still mentah) DILARANG dipakai di produksi baru.
- Aturan "Video Flow berbayar tidak dipakai" (12-A) tetap berlaku, generator Muse bukan Flow video.
- Klip yang gagal/render aneh: cek frame tengah vs blocking still / hero-frame (wajah/baju/komposisi);
  regenerate dengan prompt gerak yang lebih tegas, bukan ganti blocking still.

## 4. Sudut kamera: bervariasi, jangan monoton
- Ini animasi, jadi pakai sudut/framing dari berbagai sudut supaya visual terlihat rapih: variasikan gerakan
  kamera DAN skala shot antar beat.
- Gerakan kamera (pilih satu per klip, dari `rules/motion-prompts.md`): static locked-off tripod,
  slow dolly-in, slow pan. Ruangan dalam yang remang: kunci ke static tripod atau dolly-in pelan yang
  sangat stabil — jangan handheld sway di dalam ruangan (dinding/furnitur ikut goyang dan merusak
  ilusi).
- Jangan pakai gerakan kamera yang sama di dua beat berurutan. Variasikan juga skala shot: wide (establishing),
  medium (tokoh setengah badan), close-up (wajah/benda kunci) — minimal 1 close-up dan 1 wide per one-shot.
- Jangan kebanyakan over-the-shoulder (Bil, 8 Des 2026): angle dari belakang pundak tidak boleh jadi angle
  default. Variasikan ANGLE-nya juga, bukan cuma gerakan kamera: eye-level, low angle, high angle,
  over-shoulder, close-up, insert. Dua beat dengan aksi yang sama (mis. tokoh mengangkat foto) tidak boleh
  punya framing yang sama: bedakan angle, jarak, atau aksinya.
- Beat cermin harus terbaca sebagai CERMIN (Bil, 8 Des 2026): kaca reflektif dengan pantulan di dalamnya,
  punggung/bahu tokoh di foreground, bukan foto berbingkai di dinding (Foto Keluarga b12).
- Framing mengikuti narasi: beat tegang = close-up/static atau dolly-in pelan; beat suasana = wide/pan pelan.
- Aksi dan ekspresi karakter harus cocok dengan narasi dan nyambung dengan klip sebelumnya (Bil, 8 Des
  2026): saat sosok berdiri di belakang tokoh, tokoh harus kelihatan takut (bahu tegang, mata membelalak,
  flinch); pelukan/pegangan dari sosok harus nyambung posisi dan arah gerakannya dengan akhir klip beat
  sebelumnya.

## 5. Makhluk/setan lokal Indonesia sebagai tokoh (diizinkan)
- One-shot BOLEH memakai makhluk/setan lokal Indonesia sebagai tokoh (kuntilanak, pocong, genderuwo, tuyul,
  wewe gombel, dan sejenisnya) — cerita bersambung Juru Kunci tetap memakai tokoh yang sudah ditetapkan di
  outline.
- Syarat: tidak melanggar aturan platform (YouTube/IG/TikTok) — tanpa kekerasan grafis (darah berlebihan,
  penyiksaan, pembunuhan eksplisit), tanpa konten seksual, tanpa ujaran kebencian. Horor lewat suasana,
  sugesti, dan suara — bukan lewat gambar sadis.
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
   dengan SFX sendiri dan skala shot beda (wide -> medium -> close-up). **Wajib ada Midpoint Re-hook di menit
   1:00-1:20** (momen hening 1-2 detik diikuti scare/suara entitas atau perubahan aksi fisik mendadak) supaya APV
   tetap di atas 85%. Setiap maksimal 30-40 detik wajib ada aksi baru; hindari monolog datar yang panjang.
4. **Puncak dan twist (25-30 dtk):** putaran/temuan yang membalik arti cerita dari detail kecil di setup. Twist
   dijawab di dalam Short itu sendiri (bukan "tunggu part 2"), tetapi **dilarang keras over-explain** atau ceramah
   menjelaskan lore/mitos panjang lebar di paruh akhir (evaluasi *Jangan Jawab Panggilan Itu* vs *Kemenyan yang
   Menyala Sendiri*). Biarkan penonton menyambungkan petunjuknya sendiri supaya terpancing rewatch dan berteori di komentar.
5. **Penutup potong ketat (3-5 dtk):** satu kalimat dingin yang memukul, potong maksimal 0,5-0,8 detik setelah kata
   terakhir + SFX hit (tanpa ekor hening panjang, tanpa overlay). Pasangkan dengan 1 pinned comment berisi pilihan
   teori spesifik dari detail twist tadi untuk memicu komentar organik.
- Narasi orang pertama "aku", pacing natural/tegang tanpa jeda yang terlalu lambat (tempo ±115 wpm, 03).
- Tiap beat punya fungsi yang jelas (tidak ada beat pengisi).
- Judul relevan dengan isi, langsung premis/misteri tanpa membocorkan jawaban.
- Visual + narator + narasi satu paket: gambar scene, gerakan kamera, dan SFX mengikuti beat narasi (bukan
  hiasan lepas), dan nol `reuse` zoom/pan statis.

## 7. Suara narator (brand channel)
- Narator perempuan: **Aoede** (LOCKED, Bil 2026-12-02). Narator laki-laki: **Varo** (LOCKED, Bil 2026-12-08,
  menggantikan id-id-assistant-1; Bil: suaranya jelek). Dua suara ini adalah brand suara narator channel
  Kemenyan Malam. Cerita baru memakai salah satu dari keduanya, tidak sampling voice narator baru kecuali Bil
  yang memerintahkan. Dicatat juga di `channels/kemenyan-malam.yaml` (`narrator_voices`).
- Style + expression WAJIB di setiap generate TTS (Bil, 8 Des 2026): jangan generate dengan arahan tempo saja
  atau polos. Style file harus berisi arahan narator horor (tenang, terukur, tegang) dengan ekspresi mengikuti
  emosi tiap segmen (hook misterius/lirih, eskalasi makin tidak nyaman, klimaks mencekam, penutup pelan dan
  pasrah). Suara tetap konsisten; yang berubah hanya ekspresi penyampaiannya.
- Tokoh lain: satu voice satu tokoh dalam satu cerita (12-B); cek katalog voice dulu (03).

## 8. Produksi (urutan kerja)
- Tahap 0 (tanya Bil): cerita + narator (laki/perempuan), naskah sudah dikunci atau tulis dulu, blocking still
  sudah ada atau butuh dibuat, target upload + deadline.
- Naskah dikunci dulu (kirim teks lengkap + jumlah kata ke Bil, tunggu OK) → Blender blocking + hero-frame →
  TTS (Aoede / Varo) → generator video Muse semua beat (maks 6 klip/ronde) → sound → build
  (blocking, 14 §5) → review → upload package.
- SFX + ambience + music mengikuti 04 (music + ambience + ≥8 SFX; build menolak tanpa sound.yaml).

## 9. Scare / audio craft (menakutkan, bukan cuma sedih)
- Sisipkan **1–2 momen hening total 1–2 detik (BGM/drone dimatikan)** tepat sebelum beat scare:
  kontras hening ke suara keras bikin kagetnya jauh lebih keras daripada scare di atas musik terus-menerus.
  Tandai momen ini di `sound.yaml` (misal `mute_on_beats` + jeda hening sebelum SFX scare). Ini satu contoh
  intentional hold; hold yang disengaja diizinkan di beat mana pun selama dicatat lewat `intent` (aturan umum: 01, Guidance A01/A03/A04).
- Kalau hantu/tokoh berbicara atau membisikkan nama/kalimat, pakai **voice karakter yang berbeda dan
  jelas dari narator** (misal narator Aoede/Varo + satu voice bisik/serak untuk entitas).
  Jangan narator yang membacakan dialog hantu dengan suara yang sama. Daftarkan voice itu sebagai tokoh
  di `story.yaml` (12-B); maks 4 peran bersuara per one-shot.
- Ancaman harus nyata dan dekat: tokoh dalam bahaya langsung (bukan cuma sedih/melankolis), tapi tetap
  dalam aturan platform — tanpa kekerasan grafis, tanpa konten seksual, tanpa ujaran kebencian. Horor
  lewat suasana, sugesti, dan suara.
