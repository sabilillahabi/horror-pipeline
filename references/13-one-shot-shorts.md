# 13 — Short sekali tamat (one-shot)

Keputusan Bil, 2 Des 2026. Berlaku untuk semua cerita sekali tamat Kemenyan Malam. Aturan lengkap ada di
sini; 01 (durasi), 02 1c (gambar 9:16), 03 (tempo/suara), 04 (sound), 12-B (narator/tokoh) tetap berlaku
kecuali disebut lain di bawah.

## 1. Bentuk
- Satu cerita lengkap dalam SATU Short vertikal 9:16 — tidak ada part 2, tidak ada video panjang.
- Durasi mengikuti part biasa (01): target 2:30–2:50 (guidance A01), batas teknis ≤ 2:55 (keras, batas YouTube Shorts), ±280–320 kata
  (guidance A01) pada ±115 wpm. Bukan format Short Noir and Waffle (35–50 dtk).
- Tayang Jumat–Sabtu 19:00 WIB (07). Satu file per slot; file yang sama ke YouTube Shorts + TikTok + IG Reels
  + FB Reels. Profil one-shot vs serial vs long-form dibedakan di SKILL.md (Profil produksi).
- Baris pertama = hook (2–3 detik pertama), baris terakhir = akhir yang tajam (temuan/cliffhanger). Tidak ada
  "Bersambung", tidak ada kartu penutup/outro (outro channel hanya di video panjang, 03).
- Pinned comment dan Related video sama-sama mengarah ke Juru Kunci Part 1 — one-shot adalah pintu masuk
  ke serial.

## 2. Gambar: 9:16 langsung (02, 1c)
- Gambar scene di-generate langsung 9:16 di Flow (portrait), bukan 16:9. Satu gambar scene per
  sudut/shot — beat narasi yang panjang dipecah jadi beberapa sudut (wide / medium / close-up), jadi
  satu one-shot 2:30–2:50 memakai ±25–35 klip pendek, bukan ±9 gambar (aturan lama sudah tidak berlaku).
- Character design sheet tetap landscape (referensi, bukan frame video).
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
- Di Flow, lampirkan gambar referensi gaya dari episode (portrait Sekar / refs style kit) sebagai anchor —
  sama seperti yang dipakai untuk Ratih.
- Culture lock sama: pedesaan Jawa, gapura batu, kijing/nisan Jawa, tanpa elemen Eropa, tanpa teks di gambar.
- Suara, tempo (±115 wpm), sound, dan loudness (−14 LUFS) juga sama dengan episode — yang beda hanya yang
  tertulis di 13 ini (9:16, full ComfyUI, makhluk diizinkan).
- Cek visual: bandingkan gambar one-shot berdampingan dengan gambar episode (b001 / character sheet) sebelum
  diterima — wajah, baju, gaya harus sama, bukan cuma komposisi.

## 3. Animasi: FULL ComfyUI, potongan pendek, tanpa chaining (standar v5, terbukti)
- SEMUA beat dianimasikan dengan ComfyUI, bukan hanya hook/klimaks/final. Engine default: **Wan 2.2
  14B I2V GGUF Q4_K_M, 4-step, CFG 1.0, ComfyUI-MultiGPU** (High Noise di `cuda:0`, Low Noise +
  VAE `wan_2.1_vae` di `cuda:1`, CLIP di CPU, launch `--force-fp16` tanpa `--lowvram`) — workflow
  `workflows/wan22_14b_i2v_gguf_4step_api.json`. Ukuran default **480x832, 81 frame = 5 detik**;
  kalau butuh cepat, fallback **448x768, 65 frame = 4 detik**. Workflow lama
  `workflows/wan22_5b_i2v_api.json` (Wan 2.2 5B) tetap disimpan sebagai fallback.
- **Batas keras: maksimal 4–5 detik per klip AI.** Jangan pernah chaining last-frame ke I2V
  berulang sampai 10–18 detik — chaining menumpuk burn/warp/drift (wajah meleleh, baju berubah,
  warna gosong) setelah 4–5 detik. Beat narasi yang panjang dipecah jadi beberapa keyframe/sudut
  terpisah (wide / medium / close-up), masing-masing 4–5 detik, lalu dipotong (hard cut) di editing.
  Satu one-shot 2:30–2:50 = ±25–35 klip.
- Start image = gambar scene 9:16 (atau reframe/crop dari gambar scene untuk sudut close-up),
  tanpa crop yang mengubah komposisi.
- Motion prompt mengikuti `rules/wan-motion-prompts.md` (satu aksi utama + satu gerak kecil, satu gerakan
  kamera, 40–80 kata, pacing horor pelan).
- Aturan "Video Flow berbayar tidak dipakai" (12-A) tetap berlaku — ComfyUI bukan Flow video (server sendiri,
  bukan layanan berbayar Flow).
- Klip yang gagal/render aneh: cek frame tengah vs gambar scene (wajah/baju/komposisi); regenerate dengan
  prompt gerak yang lebih tegas, bukan ganti gambar scene.

## 4. Sudut kamera: bervariasi, jangan monoton
- Ini animasi, jadi pakai sudut/framing dari berbagai sudut supaya visual terlihat rapih: variasikan gerakan
  kamera DAN skala shot antar beat.
- Gerakan kamera (pilih satu per klip, dari `rules/wan-motion-prompts.md`): static locked-off tripod,
  slow dolly-in, slow pan. Ruangan dalam yang remang: kunci ke static tripod atau dolly-in pelan yang
  sangat stabil — jangan handheld sway di dalam ruangan (dinding/furnitur ikut goyang dan merusak
  ilusi).
- Jangan pakai gerakan kamera yang sama di dua beat berurutan. Variasikan juga skala shot: wide (establishing),
  medium (tokoh setengah badan), close-up (wajah/benda kunci) — minimal 1 close-up dan 1 wide per one-shot.
- Framing mengikuti narasi: beat tegang = close-up/static atau dolly-in pelan; beat suasana = wide/pan pelan.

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
Struktur naskah (durasi dipilih supaya total mendarat di target 2:30-2:50, ±280-320 kata; keduanya guidance A01).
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
- Narator perempuan: **Aoede** (LOCKED, Bil 2026-12-02). Narator laki-laki: **id-id-assistant-1** (LOCKED,
  Bil 2026-12-02). Dua suara ini adalah brand suara narator channel Kemenyan Malam — cerita baru memakai
  salah satu dari keduanya, tidak sampling voice narator baru kecuali Bil yang memerintahkan. Dicatat juga di
  `channels/kemenyan-malam.yaml` (`narrator_voices`).
- Tokoh lain: satu voice satu tokoh dalam satu cerita (12-B); cek katalog voice dulu (03).

## 8. Produksi (urutan kerja)
- Tahap 0 (tanya Bil): cerita + narator (laki/perempuan), naskah sudah dikunci atau tulis dulu, gambar Flow
  sudah ada atau butuh prompt, target upload + deadline.
- Naskah dikunci dulu (kirim teks lengkap + jumlah kata ke Bil, tunggu OK) → Flow gambar 9:16 → import →
  TTS (Aoede / id-id-assistant-1) → ComfyUI semua beat → sound → build → review → upload package.
- SFX + ambience + music mengikuti 04 (music + ambience + ≥8 SFX; build menolak tanpa sound.yaml).

## 9. Scare / audio craft (menakutkan, bukan cuma sedih)
- Sisipkan **1–2 momen hening total 1–2 detik (BGM/drone dimatikan)** tepat sebelum beat scare:
  kontras hening ke suara keras bikin kagetnya jauh lebih keras daripada scare di atas musik terus-menerus.
  Tandai momen ini di `sound.yaml` (misal `mute_on_beats` + jeda hening sebelum SFX scare). Ini satu contoh
  intentional hold; hold yang disengaja diizinkan di beat mana pun selama dicatat lewat `intent` (aturan umum: 01, Guidance A01/A03/A04).
- Kalau hantu/tokoh berbicara atau membisikkan nama/kalimat, pakai **voice karakter yang berbeda dan
  jelas dari narator** (misal narator Aoede/id-id-assistant-1 + satu voice bisik/serak untuk entitas) —
  jangan narator yang membacakan dialog hantu dengan suara yang sama. Daftarkan voice itu sebagai tokoh
  di `story.yaml` (12-B); maks 4 peran bersuara per one-shot.
- Ancaman harus nyata dan dekat: tokoh dalam bahaya langsung (bukan cuma sedih/melankolis), tapi tetap
  dalam aturan platform — tanpa kekerasan grafis, tanpa konten seksual, tanpa ujaran kebencian. Horor
  lewat suasana, sugesti, dan suara.
