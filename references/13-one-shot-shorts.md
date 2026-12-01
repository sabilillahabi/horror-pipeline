# 13 — Short sekali tamat (one-shot)

Keputusan Bil, 2 Des 2026. Berlaku untuk semua cerita sekali tamat Kemenyan Malam. Aturan lengkap ada di
sini; 01 (durasi), 02 1c (gambar 9:16), 03 (tempo/suara), 04 (sound), 12-B (narator/tokoh) tetap berlaku
kecuali disebut lain di bawah.

## 1. Bentuk
- Satu cerita lengkap dalam SATU Short vertikal 9:16 — tidak ada part 2, tidak ada video panjang.
- Durasi mengikuti part biasa (01): target 2:30–2:50, wajib ≤ 2:55 (batas YouTube Shorts), ±280–320 kata
  pada ±115 wpm. Bukan format Short Noir and Waffle (35–50 dtk).
- Tayang Jumat–Sabtu 19:00 WIB (07). Satu file per slot; file yang sama ke YouTube Shorts + TikTok + IG Reels
  + FB Reels.
- Baris pertama = hook (2–3 detik pertama), baris terakhir = akhir yang tajam (temuan/cliffhanger). Tidak ada
  "Bersambung", tidak ada kartu penutup/outro (outro channel hanya di video panjang, 03).

## 2. Gambar: 9:16 langsung (02, 1c)
- Gambar scene di-generate langsung 9:16 di Flow (portrait), bukan 16:9. ±9 gambar scene (1 per beat).
- Character design sheet tetap landscape (referensi, bukan frame video).
- Subjek utama di tengah frame 9:16, headroom di atas, area atas/bawah aman dari subtitle.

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

## 3. Animasi: FULL ComfyUI (bukan cuma beat kunci)
- SEMUA beat dianimasikan dengan ComfyUI (Wan 2.2 TI2V 5B, server Kaggle Bil), bukan hanya hook/klimaks/
  final. Satu gambar scene = satu klip gerak (start image = gambar scene 9:16, tanpa crop).
- Motion prompt mengikuti `rules/wan-motion-prompts.md` (satu aksi utama + satu gerak kecil, satu gerakan
  kamera, 40–80 kata, pacing horor pelan).
- Aturan "Video Flow berbayar tidak dipakai" (12-A) tetap berlaku — ComfyUI bukan Flow video (server sendiri,
  bukan layanan berbayar Flow).
- Klip yang gagal/render aneh: cek frame tengah vs gambar scene (wajah/baju/komposisi); regenerate dengan
  prompt gerak yang lebih tegas, bukan ganti gambar scene.

## 4. Sudut kamera: bervariasi, jangan monoton
- Ini animasi, jadi pakai sudut/framing dari berbagai sudut supaya visual terlihat rapih: variasikan gerakan
  kamera DAN skala shot antar beat.
- Gerakan kamera (pilih satu per klip, dari `rules/wan-motion-prompts.md`): slow dolly-in, slow pan, static,
  slight handheld sway.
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

## 6. Naskah/narasi: pandu penonton dari awal sampai akhir + twist yang bikin rewatch
- Naskah memandu penonton dari awal sampai akhir: hook → eskalasi (ketegangan naik tiap beat) → twist →
  akhir tajam. Tiap beat punya fungsi yang jelas (tidak ada beat pengisi).
- Narasi orang pertama "aku", pacing natural/tegang tanpa jeda yang terlalu lambat (tempo ±115 wpm, 03).
- Twist: ada satu putaran/temuan yang mengubah arti cerita — dan detailnya sudah ditanam di beat awal, jadi
  penonton yang nonton ulang melihat petunjuk yang tadi terlewat (rewatchable). Twist harus dijawab di dalam
  Short itu sendiri (bukan "tunggu part 2").
- Visual + narator + narasi satu paket: gambar scene, gerakan kamera, dan SFX mengikuti beat narasi (bukan
  hiasan lepas).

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
