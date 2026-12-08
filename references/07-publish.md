# 07 — Paket upload, caption & jadwal

| Platform | File | Catatan |
|----------|------|---------|
| YouTube Shorts, TikTok, IG Reels, FB Reels | `output/vertical/epXX_partN.mp4` | **file yang sama** di keempatnya; cover `epXX_partN_cover.jpg` (IG/FB: "Edit cover"; TikTok/Shorts: pilih frame/cover) |
| YouTube (video panjang) | `output/epXX.mp4`, `thumbnail/thumbnail_16x9.jpg`, `output/epXX.srt` (id) | judul = `youtube_title`; deskripsi dari `description.txt` (chapter = awal tiap part, 00:00 …) |
| Threads (opsional) | `output/threads/partN.md` + `images/` | diposting barengan Short part N; ganti `[LINK SHORTS PART N]` |

Upload IG/FB sebagai **Reels** (post video biasa di FB memotong 9:16 jadi 4:5). Di YouTube, isi "Related video"
tiap Short dengan part berikutnya; part terakhir → video panjang episode itu (setelah tayang).

## Jadwal mingguan (WIB), long dulu, baru part (keputusan Bil, 8 Des 2026; pola lama 22 Nov 2026 dipulihkan, menggantikan jadwal 28 Nov 2026)
Video panjang tayang **dulu**, baru part menyusul supaya penonton Shorts langsung diarahkan ke video lengkap.
Satu upload per hari supaya tiap video punya waktu cukup untuk didistribusikan dan ditonton.

| Hari | Upload | Platform |
|------|--------|----------|
| Senin | Part 1 (teaser, sebelum 18:00) + video panjang (18:00) | Shorts, TikTok, IG Reels, FB Reels + YouTube |
| Selasa | Part 2 | Shorts, TikTok, IG Reels, FB Reels |
| Rabu | Part 3 | idem |
| Kamis | Part 4 | idem |
| Jumat | Cerita sekali tamat #1 | idem |
| Sabtu | Cerita sekali tamat #2 | idem |
| Minggu | Istirahat / stok |, |

Part 1 Senin tayang **sebelum 18:00 sebagai teaser** (hook saja, diakhiri "cerita lengkapnya jam 6 sore di
YouTube"); Part 2-4 tayang setelah video panjang live (diakhiri "lanjutannya di YouTube, link di bio").
Link di bio (TikTok/IG), di caption atau pinned comment (FB).

Aturan:
- **Batas keras cadence (anti-kanibalisme, data Studio 3 Des 2026): maksimal 1 Shorts per hari dengan jarak minimal
  24 jam antar Shorts.** Jangan pernah upload 2 Shorts di hari yang sama atau terlalu berdekatan karena distribusi
  Shorts feed akan saling menindih (kasus Eps 1 Part 1: 62 views, Eps 3 Part 3: 73 views meski retensi >84%).
- Jam tayang: **18:00 WIB** untuk semua slot (default; Bil boleh mengganti jamnya, satu jam yang sama tiap hari).
- 1 episode cerita bersambung per minggu → jilid 4 episode selesai dalam 1 bulan.
- Episode yang cuma 3 part: Kamis diisi cerita sekali tamat tambahan atau dikosongkan; jangan pernah 2 upload sehari.
- **Satu file per slot.** Jangan batch-upload beberapa part sekaligus; pakai fitur jadwal platform, satu part per slot.
- Simpan minimal satu episode stok supaya jadwal tidak bolong.
- Format cerita sekali tamat: aturan lengkap di **13** (`references/13-one-shot-shorts.md`); slot Jumat/Sabtu
  boleh kosong kalau belum ada stok.
- Threads opsional: satu thread per part, diposting di slot yang sama dengan Short part itu (lihat bawah).

## Strategi Video Panjang (Long-form 16:9, diperbarui 3 Des 2026)
Data Studio membuktikan kompilasi 100% ulang dari Shorts Part 1-4 tidak ditonton ulang (Long Eps 1 AVD 1:24 / 12,9%;
Long Eps 2 AVD 0:18 / 3,5%). Mulai sekarang, video panjang wajib punya alasan klik sendiri:
- **Cold Open eksklusif (15-25 detik)** di awal video panjang (`long_only: true`), langsung buka di momen paling
  tegang episode itu.
- **Tanpa hook jembatan Shorts:** beat `h02`, `h03`, `h04` ditandai `shorts_only: true` agar tidak muncul sebagai
  recap berulang di video panjang.
- **Adegan/epilog eksklusif (1-2 menit)** di akhir video panjang (`long_only: true`) yang tidak tayang di Shorts.
  Sebutkan nilai tambah ini secara spesifik di caption & pinned comment Shorts Part 4 (mis. "Adegan setelah pintu
  itu terbuka cuma ada di versi lengkap YouTube").
- **Judul & thumbnail berdiri sendiri** untuk penonton baru di Browse/Search (lihat rumus judul di bawah dan format
  thumbnail baru di **11**).

## Judul & deskripsi per platform → `stories/<slug>/episodes/epXX/publish.md`
Tulis sendiri dari isi script (bukan dari `captions.txt` otomatis), satu file per episode, siap copy-paste: per part
satu blok per platform (YouTube Shorts, TikTok, IG Reels, FB Reels), lalu blok video panjang, jadwal, dan nama file cover.
Contoh jadi: `stories/juru-kunci/episodes/ep01/publish.md`.

**Aturan isi (semua platform)**
- Bahasa Indonesia santai, sudut pandang "aku". Tidak membocorkan cliffhanger part itu atau twist part sesudahnya
  (hook boleh dari tengah part). Tanpa huruf kapital semua, maks 1–2 emoji (🎧 ▶).
- Hook = situasi + rasa ganjil konkret ("menyisir rambut dengan sisir yang nggak ada"), bukan kata sifat kosong
  ("seram banget!").
- Label seri selalu ada: `🎧 <Judul> · Eps N · Part N/M`. Part terakhir: tambah keterangan adegan eksklusif di versi
  lengkap YouTube Kemenyan Malam.
- Hashtag lengkap (7): `#KemenyanMalam #JuruKunciWringinpitu #ceritahoror #horor #ceritahororjawa #kisahmistis
  #horrorindonesia` (ganti tag judul untuk cerita lain). Hashtag pendek (3) = tiga pertama.

**Per platform**
| | Judul | Deskripsi / caption | Link | Hashtag |
|---|---|---|---|---|
| YouTube Shorts | kolom judul, ≤ 70 huruf + ` #shorts` di akhir (maks 100) | 2–3 kalimat hook + label seri | **tanpa link** (tidak bisa diklik di Shorts) — pakai "Related video" (aturan di bawah) | 3 |
| TikTok | **tidak ada kolom judul**: baris pertama caption = judul (≤ 70 huruf) | baris kosong, 2–3 kalimat hook, label seri | tidak ada | 7 |
| IG Reels | **tidak ada kolom judul**: baris pertama caption = judul | baris kosong, hook, label seri, `▶ link di bio` | link di bio (caption tidak bisa diklik) | 7 |
| FB Reels | **tidak ada kolom judul**: baris pertama = judul | baris kosong, hook, label seri, `▶ [LINK YOUTUBE]` (bisa diklik) | link video panjang setelah tayang | 3 |
| YouTube (panjang) | `youtube_title` dari script.yaml (≤ 70 huruf terlihat penuh, maks 100) + 1 alternatif | 2 baris pertama = hook (yang terlihat sebelum "lainnya"), sinopsis 3–4 kalimat tanpa spoiler, keterangan adegan eksklusif, "Juru Kunci · Episode N: <judul>", ajakan subscribe, **Chapter** (salin dari `output/description.txt`, mulai 00:00), hashtag | link part/Shorts boleh | 5 di deskripsi + 10–15 tag di kolom Tag |

Format judul part: `<hook singkat> | <Judul> Eps N Part N/M`. Tiap part judul berbeda; jangan "Part 2" saja.

**Rumus hook judul** (diperbarui dari data Studio 20 Nov - 3 Des 2026): langsung premis atau misteri dari sudut
pandang "aku" yang membuat penonton bertanya *kenapa/siapa/apa*. Jangan membocorkan jawaban atau nama di judul,
dan jangan sekadar mendeskripsikan adegan datar.
- Jalan: "Sejak Hari Itu Semua Warga Memanggilku Juru Kunci" (5,3K, APV 100,67%), "Tiga Aturan Menjaga Makam Ini
  Nggak Boleh Dilanggar" (2,4K), "Tusuk Konde Itu Selalu Kembali ke Bantalku" (1,7K), "Yang Memakai Namanya Bukan
  Dia" (1,4K, 30 likes).
- Gagal: "Mbah Karto Akhirnya Menyebut Namanya: Sumirah" (Stayed 35,48%, membocorkan jawaban di judul dan tidak ada
  misteri untuk penonton baru), "Perempuan di Gerbang Makam Menyisir Rambut" (45 views, deskripsi adegan datar).

### Tag YouTube — wajib di setiap upload (Bil, 5 Des 2026)
- Setiap `publish.md` episode WAJIB memuat Tag YouTube: satu blok tag untuk video panjang DAN satu blok tag per part
  Short. Tanpa blok Tag, episode dianggap belum siap upload.
- Tag ditempel di kolom Tag YouTube Studio (bukan di deskripsi, bukan hashtag `#...`). Format: daftar dipisah koma,
  10–15 tag per video.
- Isi tag: tag channel/cerita yang tetap (`juru kunci, juru kunci wringinpitu, kemenyan malam, cerita horor,
  cerita horor jawa, horor indonesia, kisah mistis, cerita mistis desa, horor makam, cerita horor bersambung,
  horror story indonesia, malam jumat kliwon, urban legend jawa`) + 2–4 tag spesifik episode/part (kata kunci judul,
  nama tokoh/makhluk, momen kunci part itu, mis. `ayam berkokok, berjalan tidur` untuk Eps 3).
- Tag tiap Short: tag channel/cerita yang sama + 2–4 kata kunci hook part itu. Jangan samakan mentah-mentah tag
  video panjang ke semua part.

### Related video (YouTube Shorts) — dipasang Bil di YouTube Studio
Tiap Short diberi "Related video" supaya penonton baru menemukan awal cerita. Video panjang episode itu tayang
**dulu (Senin 18:00)**, jadi semua part episode itu mengarah ke video panjangnya sejak awal. Part 1 episode baru
tidak perlu mengarah ke video panjang episode sebelumnya.
publish.md wajib memuat checklist ini per part (judul tujuan), plus pengingat "ganti ke video panjang" untuk Minggu.

### Komentar pin & Engagement Trigger — 1 pemicu teori per part
Data Studio menunjukkan likes baru ~2,4% dari engaged views dan komentar masih sangat tipis. `publish.md` wajib
memuat satu pinned comment per part untuk YouTube, TikTok, IG, dan FB dengan pola pemicu diskusi/teori (bukan
ngemis like/subscribe, bukan pertanyaan terlalu umum):
- Beri **pilihan teori atau detail spesifik** dari adegan di part itu supaya penonton mudah membalas (<= 160 karakter).
- Tanpa spoiler part/episode berikutnya, tetap pakai nada tenang dan misterius khas Kemenyan Malam.
- Contoh kuat: "Menurut kalian, Sekar benar-benar kerasukan Sumirah, atau ada sesuatu lain yang cuma pakai namanya? 🕯️"
- Contoh lemah (hindari): "Seram nggak guys? Jangan lupa like dan komen ya!"

### Part yang sepi
Jangan upload ulang part yang views-nya rendah (konten duplikat bisa dianggap reupload). Arahkan penonton ke sana
lewat Related video / video panjang.
`[LINK YOUTUBE]` di FB diganti setelah video panjang tayang (caption yang sudah terbit boleh diedit).

## Threads (opsional) — 1 thread per part, barengan dengan Short-nya
`python horror.py threads <slug> <ep>` (sesudah `build --vertical`) → `output/threads/part<N>.md` + `images/`.
- **Jumlah thread = jumlah part video** (3–4). Thread part N diposting **di slot yang sama dengan Short part N**
  (18:00), tepat setelah Short-nya tayang.
- Post 1 = hook + 🧵 + label "<Judul> · Eps N · Part N/M" + cover part (`epXX_partN_cover.jpg`, sama dengan Short).
  Maks 2 gambar adegan 4:5 (`--thumb-only` tanpa gambar adegan). Post ≤ 480 karakter (emoji = byte UTF-8), putus di
  batas kalimat, maks 15 post.
- Post terakhir: cliffhanger utuh + "Bersambung ke Part N+1..." + `🎧 Versi videonya: [LINK SHORTS PART N]` +
  `#KemenyanMalam`. Ganti `[LINK SHORTS PART N]` dengan link Short yang baru diupload (YouTube Shorts atau TikTok).
- Part terakhir: "Bersambung..." + link Short + "Versi lengkap Episode N tayang di YouTube Kemenyan Malam."
  (link video panjang bisa ditambahkan sebagai balasan setelah tayang).
