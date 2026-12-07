# 01 — Story & script

Kunci script dulu, baru generate apa pun. Mengubah teks/beat setelah TTS & gambar = generate ulang.
Episode harus tercantum di `stories/<slug>/outline.yaml` dan mengikutinya — lihat `10-story-length.md`.

## Format episode (sejak 23 Nov 2026)
- **1 episode = 3–4 part.** Tiap part target **2:30–2:50** (guidance A01, bukan kewajiban), batas teknis **≤ 2:55** (keras, batas YouTube Shorts). Part
  menggantikan bab: ditulis di `script.yaml` sebagai `parts:` (judul + beats). Chapter YouTube video panjang =
  awal tiap part.
- **Panjang script 1.100–1.300 kata per episode (guidance A01, bukan kewajiban)**: padat, detail, banyak dialog, semua suara tokoh tetap
  dipakai, narator "aku". Pada ±115 wpm (patokan ep01) itu ±10–11 menit = **4 part** (3 part kalau cerita selesai di ≤ ±950 kata).
- **Tiap part adalah unit sendiri:** baris pertama = hook (langsung masuk ke kejadian/pertanyaan, bukan
  pembukaan), baris terakhir = cliffhanger (kalimat menggantung/ancaman/temuan). Penonton Shorts bisa mulai dari
  part mana pun.
- **Hook 0-3 detik (wajib mandiri, keputusan 3 Des 2026):** kalimat pertama DAN visual pertama tiap part wajib
  langsung menyajikan konflik, ancaman, atau anomali konkret yang bisa dipahami penonton baru di Shorts feed
  tanpa harus menonton part sebelumnya.
  - **Dilarang:** eksposisi pasif ("Malam itu aku mendengar nama..."), backstory/dongeng masa lalu di 30 detik
    pertama, atau menyebut nama tokoh tanpa konteks bahaya (kasus gagal: Eps 2 Part 2, Stayed anjlok ke 35,48%).
  - **Patokan berhasil:** Eps 1 Part 2 ("Kakekku ditemukan bersujud di gerbang makam, menggenggam sesuatu yang
    warga rahasiakan.", Stayed 85,55%, APV 100,67%).
- **Part 2, 3, 4 dibuka dengan "hook jembatan" (`shorts_only: true`):** satu kalimat narator (±10-15 kata, 4-6 s)
  yang meringkas taruhan cliffhanger part sebelumnya *dengan kata baru* sekaligus memancing pertanyaan, bukan
  menyalin kalimatnya dan bukan "sebelumnya...". Gambarnya pakai sudut baru yang kuat (jangan `text_card`/hitam,
  jangan `reuse` zoom/pan). Tandai hook jembatan dengan `shorts_only: true` agar **tidak ikut masuk ke video
  panjang** (di video panjang, recap tiap 2,5 menit terasa seperti tempelan Shorts). Hitung durasinya dalam batas 2:55.
- **Midpoint Re-hook (menit 1:00-1:20) & perubahan aksi tiap 30-40 detik:** untuk Shorts 2-3 menit, wajib ada
  pergantian gelombang tensi di tengah part (menit 1:00-1:20) lewat dialog baru, kejadian fisik mendadak, atau
  momen hening 1-2 detik diikuti SFX scare (contoh berhasil: ketukan pintu jam 11 malam di Eps 1 Part 2).
  - Setiap maksimal 30-40 detik wajib ada perubahan aksi/status nyata (suara asing, benda berpindah, dialog
    mengancam, atau temuan fisik). **Dilarang** monolog jalan kaki panjang atau membaca catatan >25 detik tanpa
    kejadian baru (kasus drop: Eps 2 Part 3 AVD 1:16 dan Eps 3 Part 1 AVD 1:34).
- **Ending Shorts potong ketat & Engagement Trigger organik:** akhiri part maksimal 0,5-0,8 detik setelah kalimat
  terakhir + SFX hit (tanpa ekor hening panjang agar penonton mudah rewatch/loop). Sisakan satu detail ganjil
  yang belum dijelaskan tuntas di akhir part untuk memancing teori di komentar (tanpa gaya ngemis like/subscribe).
- **Diferensiasi Video Panjang (Long-form):** video panjang 16:9 tidak boleh 100% kompilasi ulang Shorts Part 1-4.
  Wajib tambahkan (1) **Cold Open baru** 15-25 detik di awal video panjang (`long_only: true`) yang langsung
  menampilkan momen paling tegang, dan (2) minimal **1 adegan/epilog eksklusif** 1-2 menit (`long_only: true`)
  yang tidak tayang di Shorts. Hook jembatan (`h02`-`h04`) ditandai `shorts_only: true`.
- Kalau part terlalu mepet 2:55: turunkan jeda default part itu (`pause_after: 0.2` di level part, di bawah
  `title`) sebelum memotong teks.
- **Tanpa beat `black` / `text_card` di dalam part** (keputusan Bil, 25 Nov 2026): layar hitam atau kartu di
  tengah Shorts/TikTok membuat penonton swipe. Lompatan waktu ("Keesokan paginya") ditulis di narasi dan diberi
  gambar baru. Kartu teks hanya boleh sebagai beat `long_only` (video panjang saja, mis. "Bersambung"). `check`
  memperingatkan setiap beat hitam/kartu yang bukan `long_only`.
- **Batas episode:** script hanya memakai `key_events` episode itu di outline. Jangan memakai kejadian, reveal, atau
  penyelesaian milik episode lain (contoh gagal: draf ep02 pertama sudah mengembalikan tusuk konde = ep03,
  membebaskan Sumirah = ep09, dan membuka aturan keempat = ep08). Cliffhanger = cliffhanger di outline; berhenti di situ.
- Tempo: ±115 wpm seperti ep01 final (target 110-130, lihat 03). `pause_after` maks 0,6 s; 0,5-0,8 s di akhir part
  Shorts (1,0 s hanya jika benar-benar butuh ekor SFX di video panjang); beat hitam (video panjang saja) maks 1,5 s.
  Nilai lebih besar dipotong otomatis dan `check` memperingatkan.
- **Gambar unik per beat (nol `reuse` zoom/pan, keputusan Bil 3 Des 2026):** target **60-80 gambar Flow baru per
  episode** (sekitar 15-20 sudut gambar baru per part, 16:9). **Hindari `reuse` + zoom/pan di gambar yang sama**
  (apalagi 2+ beat berurutan seperti kasus kertas `b035` di Eps 2 Part 3). Untuk adegan dialog di ruangan yang sama,
  generate sudut kamera berbeda (over-the-shoulder, close-up wajah tokoh A, close-up wajah tokoh B, close-up benda
  di meja). `prompts` dan `check` mencetak jumlah gambar baru dan memperingatkan jika masih ada `reuse`.

## Guidance, bukan kewajiban (A01/A03/A04, V3)
- **Durasi dan jumlah kata adalah guidance.** Target 2:30-2:50 per part, ±280-320 kata per part, dan 1.100-1.300 kata per episode membantu perencanaan, bukan syarat lulus. Yang keras hanya batas teknis format: part vertikal ≤ 2:55 (batas YouTube Shorts). Kalau cerita butuh lebih panjang, pilih format yang sesuai (mis. long-form), bukan memaksa narasi atau visual. Profil produksi (serial / one-shot / long-form / orientasi / mode produksi) dibedakan di SKILL.md.
- **Tidak ada formula naratif wajib (A03).** Tidak ada pola cerita yang harus dipakai semua naskah (mis. anomali-penyangkalan-eskalasi-double-twist hanya satu referensi). Pilih struktur sesuai cerita (slow-burn, mystery, psychological, folklore, tragedy, supernatural encounter, non-linear, open-ended, dll.). Struktur 5 bagian di 13 §6 adalah satu referensi di antara yang lain. 4 kunci retensi di atas (hook, midpoint re-hook, ending potong ketat, engagement trigger) adalah cek kerajinan berbasis data retensi, bukan formula cerita.
- **Tidak ada aturan ganti shot 3-4 detik (A04).** Target 3-4 detik adalah panduan pacing, bukan kewajiban. Yang dinilai adalah perubahan bermakna di dalam shot (aksi, ekspresi, informasi, framing). Shot yang diam lama bukan otomatis pelanggaran.
- **Intentional hold diizinkan di mana saja (A04, digeneralisasi).** Hold yang disengaja (hening, shot tertahan, momen pelan) boleh dipakai di beat mana pun, bukan hanya hold suspense dan bukan hanya 1-2 detik hening sebelum scare. Syaratnya dicatat lewat `intent` beat itu (mis. `suspense-hold` untuk hold tegang; hold lain dicatat lewat intent yang sesuai). Review membedakan hold yang dicatat (bukan temuan) dari freeze/hening yang tidak disengaja (temuan, lihat 06).

## One-shot Short (sekali tamat): durasi mengikuti part biasa
One-shot Short adalah satu cerita lengkap dalam SATU Short vertikal: durasinya mengikuti aturan part biasa di
atas, bukan format Short Noir and Waffle (35-50 dtk). Target **2:30-2:50** (guidance A01), batas teknis **<= 2:55**
(keras, batas YouTube Shorts), **±280-320 kata** (guidance A01) pada ±115 wpm. Baris pertama = hook mandiri 0-3 detik, menit 1:00-1:20 = midpoint re-hook, baris
terakhir = twist/akhir tajam tanpa over-explain, potong ketat 0,5-0,8 detik. Gambar scene 9:16 langsung (02, 1c).
Aturan lengkap one-shot: 13.

## story.yaml (sekali per cerita)
- `title`, `slug`, `hashtag`, `language: id`, `channel: kemenyan-malam`
- `style_block`: gaya gambar, **wajib** berisi culture lock, contoh:
  `"Dark semi-realistic digital painting, muted colors, cinematic lighting. Rural Central Java, Indonesia; Javanese architecture (joglo, gapura batu), Javanese graves (kijing, small stone or wooden nisan); no European elements, no readable text."`
- `tts_engine: gemini`, `gemini_language: id-ID`, `gemini_voices.<tokoh>: {voice, style}` — voice harus ada di
  katalog Gemini (pipeline memverifikasi dan berhenti kalau tidak ada). Voice outro channel tidak boleh dipakai tokoh.
- `characters.<tokoh>`: `name`, `block` (deskripsi visual sangat spesifik: umur, rambut, baju per item, warna), `reference` (path sheet, opsional)
- `render:` override opsional (`preset: medium` default; `veryfast` hanya untuk mengejar tenggat)

## script.yaml (per episode)
```yaml
episode: 1
title: "Pulang"
youtube_title: "…"
thumbnail: {beat: b008, text: "JANGAN DITERIMA"}   # fallback kalau thumbnail Flow/Muse tidak ada
tts: {locked: false}              # true = klip yang ada tidak pernah dibuat ulang (ep01, hasil repace)
parts:                            # 3-4 part, masing-masing <= 2:55; baris pertama hook, terakhir cliffhanger
  - title: "Gerbang"
    beats:
      - id: b001
        speaker: narrator            # narrator | <tokoh>
        text: "…"                    # teks yang dibacakan, apa adanya
        scene: "Close-up of …"       # prompt gambar (bahasa Inggris), tanpa nama tokoh
        characters_in_scene: [{name: bayu, position: right, view: from behind}]
        # opsional:
        visual: image | black | text_card
        card_text: "TIGA MINGGU SEBELUMNYA"   # untuk text_card
        reuse: b030                  # pakai ulang gambar beat lain - HANYA dengan alasan naratif tercatat (reuse_reason); tanpa alasan, generate gambar baru (SKILL.md: nol reuse zoom/pan)
        crop: closeup_face | detail | wide    # … dengan crop ini
        pause_after: 0.6             # maks 0.6; 1.0 hanya untuk beat terakhir part (default otomatis)
        long_only: true              # hanya di video panjang (mis. kartu "Bersambung" setelah cliffhanger)
        effect: phone | echo | whisper
        vertical_crop_x: 0.6         # 0 = jendela 9:16 di kiri, 1 = kanan (override crop vertikal)
        vertical_pan: left_to_right | right_to_left | none
        dialogue_mode: vo | direct | reaction   # cara dialog diliput (C05): vo = voice-over/monolog, tanpa gerak bibir; direct = dialog langsung, lip-sync hanya kalau meyakinkan; reaction = mulut diam, diliput OTS / reaction shot / insert
        threads_dialogue: true       # paksa baris narator jadi dialog di Threads
```
Aturan:
- `position` harus sesuai gambar sebenarnya (left/center/right, atau `center-left`/`center-right` untuk dua tokoh
  berdekatan) — crop 9:16 memusatkan ke situ. Adegan dua tokoh: tulis `center-left` + `center-right`, jangan
  `left` + `right` (lihat 02 bagian 1b). Salah tulis
  `center` padahal tokoh di kanan = tokoh terpotong di vertikal (kasus b071).
- Beat `reuse` mewarisi tokoh dari beat sumber; tetap isi `characters_in_scene` kalau komposisinya beda. Kebijakan: `reuse` hanya dengan alasan naratif tercatat di beat (`reuse_reason`); tanpa alasan, generate gambar baru (SKILL.md: nol `reuse` zoom/pan).
- **C04 klausul 1, beat card membenarkan kenapa adegannya tidak bisa dimainkan (keputusan V3).** Di script review, setiap beat `text_card` ditanya: kenapa adegan ini tidak bisa dimainkan sebagai gambar atau aksi? Kartu tanpa jawaban itu ditolak. Yang lolos: (a) penanda waktu, mis. lompat waktu, bukan adegan sehingga tidak ada yang bisa dimainkan; (b) teks yang isinya memang tulisan, mis. kalimat dari buku atau surat, kartu itu sendiri adalah isi tulisannya; (c) info meta, mis. kartu Bersambung + jadwal tayang. Kartu tidak boleh menggantikan adegan yang bisa dimainkan, adegan itu divisualisasikan. Pengecualian sempit: teks aturan atau kontrak yang harus dibaca penonton kata per kata boleh tampil sebagai kartu selama adegan penjelasannya tetap dimainkan di beat sekitarnya (tiga larangan ep01 b041/b042/b045, Mbah Karto menjelaskan di b040/b043/b044/b046).
- Kalimat yang juga muncul sebagai `text_card` TIDAK diberi subtitle duplikat di trek subtitle utama (keputusan V3, C04 klausul 2, menggantikan aturan lama). Aksesibilitas disediakan lewat trek subtitle terpisah.
- **C05, dialog dan lip-sync (keputusan V3).** Voice-over dan monolog internal TIDAK butuh bibir bergerak. Dialog langsung lip-sync hanya jika meyakinkan; kalau tidak, pilih mulut diam dengan OTS / reaction shot / insert framing yang masuk akal, bukan gerak bibir acak. Sinkronkan speaker, awal/akhir dialog, dan acting. Setiap beat dialog (speaker tokoh, bukan narator) wajib mencatat `dialogue_mode` di shot list: `vo` (voice-over/monolog), `direct` (dialog langsung, lip-sync), atau `reaction` (mulut diam, diliput OTS/reaction/insert). `horror.py check` memberi warning untuk beat dialog bergambar tanpa `dialogue_mode`; review Creative QC memeriksa cakupannya. Tidak ada kode lip-sync otomatis.

## File lain per episode
- `styles.yaml`: arahan delivery per beat untuk Gemini (`b008: "berbisik, suara bergetar"`). **Maks 3 baris
  pelan/dramatis per part** (kata seperti "pelan", "lambat", "jeda panjang", "berhenti sejenak"); baris lain
  tidak usah diberi style — beat berurutan dengan pembicara + style sama digabung jadi satu request (03).
- `sound.yaml`: musik, ambience per rentang beat, SFX per beat (lihat 04)
- `covers.yaml`: override gambar cover per part (`part3: {beat: b034}`), biasanya kosong
- `threads.yaml`: override hook/gambar Threads (biasanya kosong)

`python horror.py prompts <slug> <ep>` menulis `output/flow_prompts.md` (prompt per beat) — periksa sebelum generate.
`python horror.py check <slug> <ep>` memeriksa format dan memberi peringatan (bukan memblokir) kalau jumlah part
di luar 3–4, jumlah kata di luar 1.100–1.300 (guidance A01), baris pelan per part > 3, `pause_after` melebihi batas,
part yang mulai dengan hitam/kartu, atau jumlah gambar baru di bawah target 60-80.

## Memilih batas part
Hitung kata kumulatif; target ±280–320 kata per part (guidance A01). Potong tepat setelah kalimat menggantung (pertanyaan,
ancaman, temuan, SFX hit) dan pastikan beat berikutnya bisa jadi hook. Contoh ep01 (1.197 kata):
Gerbang b001–b018d (305) · Juru Kunci b018e–b038b (306) · Tiga Aturan b038c–b061 (301) · Tusuk Konde b061a–b077
(284, + kartu "Bersambung" b078 `long_only`).
