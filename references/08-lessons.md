# 08 — Pelajaran dari Juru Kunci Eps 1 (semuanya pernah terjadi)

1. **Prompt tanpa "Jawa" = gambar Eropa.** b026b keluar kuburan Victoria, b001/b067c gerbang besi, b061a label
   bahasa Inggris. Culture lock di `style_block` dan cek visual setiap gambar.
2. **`position` salah = tokoh terpotong di 9:16.** b071 ditulis center padahal kanan. Tulis posisi sesuai gambar.
3. **Beat `reuse` + close-up sempat di-pan** (dianggap tanpa tokoh) dan memotong wajah. Sudah diperbaiki di kode
   (warisi tokoh dari sumber, close-up/detail tidak di-pan). Kalau muncul lagi: bug, bukan kreatif.
4. **Subtitle vertikal sempat miring ke kiri** karena margin kiri/kanan tidak simetris. Margin sekarang 150/150.
5. **Part IG/FB adalah potongan mix episode** — loudness tiap part berbeda (part 5 −17 LUFS). Normalisasi per part
   dengan gain + limiter; target peak −2.5 sebelum AAC karena AAC menaikkan puncak ±1 dB.
6. **Cache klip tidak tahu kodenya berubah.** Outro lama sempat terpakai setelah layout baru. Setiap perubahan
   tampilan kartu/cover harus ikut di kunci cache (`layout`, `vlayout`).
7. **Dua build bersamaan berbagi file cache audio** (`mix_channel.wav`) → PermissionError. Vertikal sekarang pakai
   nama sendiri (`_v`), tapi tetap jalankan satu per satu.
8. **Menghentikan tugas/terminal bisa ikut membunuh ffmpeg lain** (kode 0xC000013A di Windows) → render gagal di
   tahap gabung. Jangan kill; tunggu selesai.
9. **RAM habis** saat horizontal + vertikal + pre-render jalan bersamaan → tugas dihentikan. Satu per satu.
10. **Gabung akhir dengan grain lambat** (±0,2× realtime di `medium`). Sekarang default encoder hardware atau
    libx264 veryfast + CRF 22 + maxrate 6M (`pipeline/encode.py`); jangan kembali ke `medium`.
11. **Download lama bisa menimpa gambar baru.** `import-flow` kini menolak sumber lebih lama (tanggal entri zip,
    bukan mtime hasil ekstrak) + backup. Jangan pakai `--force` sembarangan.
12. **Kuota Gemini free tier kecil** (10/hari/key). Rencanakan: TTS selesai sehari sebelum tenggat render.
13. **Thumbnail/cover:** user menolak hook teks besar dan badge — gaya cover = judul thumbnail persis + "PART N".
14. **Review tanpa melihat gambar tidak cukup.** Banyak masalah (crop, gambar Eropa, jari) hanya terlihat di contact sheet.
15. **Hook caption jangan membocorkan ending** (hook part 6 otomatis sempat menyebut "dia menoleh… menghilang").
16. **Upload IG/FB sebagai Reels**; post video biasa di FB memotong 9:16 jadi 4:5 di feed.

## Dari peralihan ke format part (23 Nov 2026)
17. **Ep01 jalan ±85 wpm** — terlalu lambat untuk Shorts. Penyebab: style default "bercerita pelan", hampir semua
    baris di styles.yaml bilang "pelan"/"jeda panjang", dan pause 1–2 s. Sekarang: frasa tempo di semua style,
    maks 3 baris pelan per part, pause ≤ 0,6 s (1,0 s cliffhanger). Patokan akhirnya ±115 wpm (lihat 30).
18. **Jangan generate ulang hanya untuk mempercepat**: `repace` (atempo 1,2 + potong hening + pendekkan jeda
    dalam klip) memakai klip yang ada. Setelah itu `tts.locked: true` — tanpa itu, perubahan style default membuat
    `tts` menganggap semua klip usang dan menghabiskan kuota.
19. **Part ≤ 2:55 termasuk semuanya.** Kartu pembuka 1 s + "Lanjut ke Part" 1,5 s dulu memakan waktu dan membuat
    penonton swipe di detik pertama. Sekarang tanpa kartu; 3 detik pertama harus gambar (review FAIL kalau gelap).
20. **Batas part ditulis di script, bukan dicari otomatis.** Pemotong otomatis lama bisa memotong di tengah
    adegan; `parts:` memaksa hook di awal dan cliffhanger di akhir tiap part.
21. **Style yang unik per beat memboroskan request.** Beat berurutan dengan pembicara + style sama digabung jadi
    satu request (ep01: 95 → 56). Jangan memberi style ke baris biasa.
22. **ffmpeg 6 vs 7:** `-/filter_complex <file>` hanya ada di ffmpeg 7; di ffmpeg 6 (Linux/Muse) pipeline memakai
    `-filter_complex_script` otomatis. `silenceremove` (dipakai `repace`) berperilaku sama sejak 6.1.
23. **Mix audio dua kali = dua hasil berbeda + waktu terbuang.** Vertikal dulu me-mix ulang (`_v`). Sekarang satu
    `mix_story.wav` per episode untuk panjang dan semua part.
24. **Aset tidak ada di `main`.** Muse memulihkan dari branch `muse-assets` (00); setelah TTS/import gambar baru,
    push lagi dengan `scripts/push_assets.py`. Laptop tidak lagi menjalankan TTS terjadwal (key dipakai satu tempat).
25. **Grain menentukan ukuran file.** Dengan grain 8 dan maxrate 6M, part 2:30 jadi 118 MB dan video panjang 472 MB
    (selalu mentok di cap). Grain 2: 36–40 MB per part, 155 MB video panjang (diukur 23 Nov 2026).
26. **Vertikal cuma memakai ±⅓ lebar gambar.** Tokoh di ujung kiri + ujung kanan, atau benda kunci di pinggir, hilang
    di Shorts. Sejak 24 Nov 2026 setiap prompt Flow memuat kalimat komposisi tengah (`composition_block`) dan adegan
    dua tokoh memakai `center-left`/`center-right`; `check` memperingatkan posisi `left` + `right`.
27. **Part 2–4 ep01 awalnya tanpa hook** — kalimat pertamanya kelanjutan cerita ("Kata dokter puskesmas…"), jadi penonton
    yang mulai dari part itu langsung swipe. Ditambal 24 Nov 2026 dengan 3 hook jembatan (h02–h04, 3 request TTS,
    gambar reuse). Sejak itu hook jembatan wajib ditulis di script sejak awal (01).
28. **Watermark lupa dipasang di ep01** — sekarang otomatis di setiap render (channel yaml `watermark:`), jadi tidak
    bisa terlupa lagi. Rentang `--beats b001-b004` sempat ikut menangkap `h04` (nomor sama) — diperbaiki: akhiran
    rentang hanya mencocokkan beat dengan awalan huruf yang sama.
29. **Durasi part ditentukan audio asli, bukan perkiraan.** Hook h02 ep01 lebih panjang dari estimasi → part 2 jadi 2:55
    setelah render. Selalu: `tts` dulu (ringkasan di akhir mencetak durasi + wpm tiap part), pastikan tiap part
    **≤ 2:52** (sisakan ±3 s), baru `build`. Kalau mepet: `pause_after` level part (0,15–0,2) atau `repace` satu baris
    paling lambat. True peak di atas −1 dBTP sekarang dikoreksi otomatis setelah encode (part dan video panjang).
30. **Tempo final ep01 = patokan: ±115 wpm** (repace 1.2, max-gap 0.8). Versi 1.3 (±134 wpm) menurut Bil kecepatan.
    Target lama 130–150 wpm di dokumen membuat Muse menghitung tempo 1.43 dan bertanya ke Bil — sekarang target
    110–130, review menandai < 105 / > 135, dan aturan keputusan tempo di 03 tidak perlu konfirmasi.
31. **Episode tidak boleh memakan jatah episode lain.** Draf ep02 (Muse, 25 Nov 2026) part 4-nya sudah mengembalikan
    tusuk konde (ep03), membebaskan Sumirah (ep09), dan membuka aturan keempat (ep08) — seluruh ep02 dirombak. Tulis
    hanya `key_events` episode itu, berhenti di cliffhanger outline, dan kirim naskah ke Bil sebelum TTS (10).
32. **Tanpa layar hitam/kartu di tengah part.** Part 1 ep02 punya ±6 s hitam + kartu "KEESOKAN PAGINYA" + 6 s hitam
    lagi. Di Shorts/TikTok itu titik swipe. Semua beat part bergambar; kartu hanya `long_only` (01).
33. **Cover part dibuat sendiri = salah format.** Cover ep02 part 1 (Muse) memakai font judul lain dan layout lain dari
    ep01. Thumbnail selalu dengan contoh resmi sebagai referensi; cover hanya lewat `covers` (11).
34. **Aset jangan tersebar.** Buat collection Flow per episode sebelum generate, dan folder Drive per episode sebelum
    upload (11).
35. **Gerak tanpa video Flow.** Penonton minta "gambar bergerak" (26 Nov 2026). Solusinya variasi pose (maks 4
    gambar per beat) + gerak kamera (karaoke ditunda), bukan video Flow berbayar (12, 05).
36. **Tiap part didistribusikan sendiri-sendiri.** Views Eps 1–2 tidak turun berurutan (P1 Eps 1 = 45, P2 = 5,2K),
    dan komentar 0 di semua part. Kalimat pembuka tiap part menentukan; pasang Related video ke awal cerita,
    komentar pin berupa pertanyaan, dan judul berupa pernyataan misterius (07).
37. **Episode tanpa SFX.** ep03 (draf Muse, 29 Nov 2026) dirender tanpa `sound.yaml`, dan pipeline diam-diam memakai
    musik saja. Sekarang `build` menolak tanpa `sound.yaml` dan `check` mewajibkan music + ambience + ≥ 8 SFX (04).
38. **Suara yang belum ada dicari dulu, jangan di-skip — utamakan Pixabay, jangan pakai aset CC BY-SA.** Ayam berkokok (ep03 b141) awalnya di-skip karena tidak ada
    di library; yang benar: cari dari sumber berlisensi dan import. `sfx_rooster` pertama dari Wikimedia Commons
    (File:Rooster_crowing.ogg, CC BY-SA, wajib kredit penulis) diganti 30 Nov 2026 dengan versi Pixabay
    (lisensi Pixabay, tanpa atribusi). 'Do not invent' artinya jangan mengarang nama aset, bukan jangan mencari (04).
39. **Grid profil sesak.** Cover part bertulisan besar (judul diulang + close-up bibir/mata) membuat profil kurang
    estetik di semua platform. Cover part sekarang gaya minimal: lukisan shot medium + grade seragam + label kecil (11-A2).

## Dari audit data YouTube Studio (20 Nov - 3 Des 2026: 14 video, 19.452 views)
40. **Hook awal pasif + judul bocor bikin Stayed anjlok.** Eps 2 Part 2 ("Mbah Karto Akhirnya Menyebut Namanya: Sumirah")
    anjlok ke Stayed 35,48% dan APV 53,97% karena judul langsung memberi jawaban, kalimat pembuka pasif, dan 40-50 detik
    awal hanya backstory. Bandingkan dengan Eps 1 Part 2 (Stayed 85,55%, APV 100,67%, 5.355 views) yang langsung buka
    dengan kematian ganjil + rahasia warga (01, 07).
41. **Kendor di menit 1:00-1:35 karena visual statis dan monolog panjang.** Eps 2 Part 3 (AVD 1:16 dari 1:59) memakai
    4 beat `reuse: b035` berurutan di gambar kertas yang sama; Eps 3 Part 1 (AVD 1:34 dari 2:31) jatuh jadi 6 beat monolog
    jalan kaki tanpa dialog dan banyak `reuse` wide. Solusi: wajib Midpoint Re-hook di menit 1:00-1:20, perubahan aksi
    tiap 30-40 detik, dan nol `reuse` zoom/pan (target 60-80 gambar baru per episode) (01, 02, 06).
42. **Engagement terlalu tipis menahan distribusi di zona 1,2K-1,7K.** Total likes baru ~2,4% dari engaged views (255 likes,
    3 shares). Akhir Shorts harus dipotong ketat (0,5-0,8 detik) dengan detail ganjil yang belum dijelaskan tuntas, dipasangkan
    dengan pinned comment berupa pilihan teori spesifik agar penonton terpancing membalas (01, 07).
43. **Kanibalisme jadwal upload.** Eps 1 Part 1 (62 views, APV 93%) dan Eps 3 Part 3 (73 views, Stayed 86,27%) tidak dapat
    distribusi feed baru karena jadwal terlalu rapat / 2 Shorts dalam sehari. Kunci keras maksimal 1 Shorts per hari dengan
    jeda minimal 24 jam (07).
44. **Long-form kompilasi 100% dari Shorts tidak ditonton ulang.** Long Eps 1 AVD 1:24 (12,92%), Long Eps 2 AVD 0:18
    (3,53%). Penonton yang sudah tahu ending dari Shorts tidak punya alasan klik, dan thumbnail teks "JURU KUNCI EPISODE X"
    tidak menjual konflik ke penonton baru Browse. Solusi: buang hook jembatan (`shorts_only: true`), tambah Cold Open
    15-25 detik + adegan/epilog eksklusif 1-2 menit (`long_only: true`), dan rombak thumbnail 16:9 jadi berbasis konflik
    visual + 2-4 kata hook (01, 07, 11).
45. **Over-explain di akhir one-shot menurunkan rasa merinding.** Evaluasi one-shot *Jangan Jawab Panggilan Itu* (3 Des 2026)
    menunjukkan paruh akhir yang terlalu banyak menjelaskan lore membuat tensi turun dibanding episode dengan twist tajam
    (*Kemenyan yang Menyala Sendiri*). Kunci twist yang membalik makna cerita tanpa ceramah penjelasan di akhir (13).
46. **Flow gratis — generate bebas, jangan hemat-hemat.** Google Flow generate gambar TIDAK makan kredit (image gen
    gratis; yang makan kredit cuma video Flow). Jangan pelit generate; generate sesuai kebutuhan shot plan, bebas.
    (Bil, 5 Des 2026.)
47. **Kalau udah digenerate, dipake.** Setiap gambar yang udah digenerate di Flow HARUS ada tempatnya di video
    (clip/shot/pose). Jangan biarin gambar nganggur di koleksi. Solusi buat gambar nggak kepake bukan generate lebih
    sedikit — tapi pake semua yang udah digenerate. (Bil, 5 Des 2026.)
48. **Inisiatif — mikir duluan, jangan nunggu dikasih tau.** Aboy harus mikir ke depan dan bertindak dari fakta,
    aturan, dan konteks yang udah ada, antisipasi langkah berikutnya, dan cuma nanya kalau beneran mentok. Bil capek
    harus ngoreksi dan ngulang-ngulang hal yang sama. (Bil, 5 Des 2026.)

## Dari one-shot Delapan Orang di Foto Keluarga (8 Des 2026)
49. **Narator laki-laki = Varo, LOCKED (Bil, 8 Des 2026).** id-id-assistant-1 diganti karena menurut Bil suaranya
    jelek. Style + expression wajib di setiap generate TTS, bukan tempo saja (03, 13 §7).
50. **Prompt klip bahasa Inggris (Bil, 8 Des 2026).** Kosakata Indonesia tidak lengkap, generator salah paham.
    Prompt detail bahasa Inggris, FULL state, gerakan kamera + aksi konkret, negative prompt anti-warping
    (13 §3, 14 §4).
51. **Jangan ulang framing yang sama untuk aksi yang sama.** Raka mengangkat foto muncul berulang-ulang dengan
    framing nyaris sama (b01/b13). Variasikan angle, jarak, dan aksi tiap beat foto; jangan kebanyakan
    over-shoulder (13 §4, 14 §4).
52. **Cover freeze + zoom/pan DILARANG (Bil, 8 Des 2026).** 18 detik cover di b06/b08/b10/b13 bikin video terasa
    beku. Slot di atas 10 detik = klip kedua (split), bukan cover. Aturan ini menggantikan fallback cover di
    14 §5; implementasi split-only di pipeline adalah follow-up.
53. **Cermin harus terbaca sebagai cermin.** b12 malah tampil seperti foto berbingkai di dinding. Cermin butuh
    kaca reflektif + pantulan di dalamnya + punggung/bahu tokoh di foreground (13 §4, 14 §4).
54. **Ekspresi dan kontinuitas aksi harus cocok dengan narasi.** Saat sosok berdiri di belakang Raka, Raka harus
    kelihatan takut; pelukan sosok harus nyambung dengan klip sebelumnya. Cek visual lawan baris narasi per beat,
    bukan cuma frame t=1/5/9 klip sumber (13 §4, 14 §4).
55. **Slot assembly memotong dari t=0 bisa menghilangkan payoff yang lolos di klip t=9.** b12/b14: cermin 8
    bayangan dan senyum baru muncul di klip t=9, segmen final yang lebih pendek kehilangan keduanya. QC harus
    verifikasi frame final di detik cue narasi yang tepat, dan assembly harus mendukung offset segmen (klip[4-10],
    bukan klip[0-6]).

## Dari one-shot Jahitan Terakhir (Wave 1, 9-10 Des 2026)
56. **Jangan merekomendasikan naskah yang bergantung pada hitungan orang yang tepat dalam satu frame.**
    Generator paling lemah di hitungan orang yang tepat (Foto Keluarga: 7 vs 8 orang). Bila cerita butuh
    reveal hitungan, flag risikonya di depan atau ubah revealnya jadi wajah, bayangan, atau benda, bukan
    hitungan. Crowd yang jumlah pastinya tidak penting tetap boleh. (Bil, 9 Des 2026.)
57. **Hero-frame dulu, generasi kemudian.** Darman pecah jadi 7 varian wajah dalam 176 detik karena
    hero-frame dibuat dari b10 setelah klip awal selesai. Hero-frame wajah + profil + tangan dibuat dan
    disetujui SEBELUM generasi klip pertama; tiap klip wajah dibandingkan side-by-side dengan hero-frame
    dan klip sebelumnya (16 §3).
58. **Face-crop bukan image input ke generator video.** Face-crop sebagai image input kedua gagal dua
    kali (b12c/b13: output 800x960 dan wajah salah). Konfigurasi yang didukung: blocking still +
    hero-frame utuh 704x1248; blocking still saja sebagai fallback. Face-crop hanya referensi verifikasi
    visual (16 §16, 14 §3, 02 §6).
59. **Assembly tidak boleh memakai window di luar rentang validasi.** Jahitan memakai window di luar
    rentang "Pakai" pada 10 beat tanpa gate (b10 divalidasi 0-6 detik tetapi dipakai 0-10 detik).
    Manifest + window validation wajib sebelum assembly final (16 §14).
60. **Punch-in re-show bukan coverage.** 14,533 detik (8,2% runtime) tayang-ulang punch-in 2,0x di 6
    beat terasa seperti replay. Slot panjang direncanakan coverage distinct-nya sebelum generasi;
    punch-in hanya untuk detail yang memang tidak ada di wide (16 §13).

## Dari one-shot Sumur yang Mengembalikan (10 Des 2026)
61. **Generator membuka klip dari still blocking mentah, lalu morph ke lukis (0,15-0,9 dtk).**
    Window assembly yang mulai di 0,0 memasukkan frame mentah ke final — Sumur v1 bocor di 3 titik
    (b02 final 7,83-8,3; b11 103,96-104,4; b12 117,08-117,8, terpanjang 0,9 dtk, pas beat klimaks).
    Sampling t=1/5/9 BUTA terhadap defect ini karena semua leak selesai sebelum t=1,0. Edge-frame
    gate wajib (16 §15.1): cek 1 dtk pertama + terakhir tiap segmen, SEMUA FRAME (24 frame per
    detik pada 24 fps) — revisi Jepeng atas Sumur v2, 11 Des 2026: single-frame blockout (b06/b08
    v1, 1 frame) lolos sampling 0,1 dtk. Safe trimming point dari actual visual output, bukan
    hardcoded 0,5 dtk; default start 0,7 untuk klip yang belum dicek. (Independent QC Jepeng
    7,2/10 NEEDS_FIX; koreksi v2 Tier 0 + Tier 1; v2 7,8/10 PASS WITH ACCEPTED LIMITATIONS.)
62. **Urutan shot mengikuti urutan aksi naskah, bukan urutan generasi.** Sumur v1 menaruh reveal
    cincin (b12) sebelum tarik tali (b12a) karena mengikuti urutan generasi ronde 1 lalu ronde 2 —
    penonton merasakan urutan mundur meski zero exact footage reuse. Maker QC wajib memetakan urutan
    aksi final lawan urutan aksi naskah per beat; aksi sebelum penyebabnya adalah FAIL. Zero exact
    reuse tidak membuktikan zero semantic repetition (16 §15.1).
63. **Regen targeted bisa memperbaiki hero prop, tapi generator mengulang defect yang sama.**
    Regen b14 (1 generasi, ACC founder) memperbaiki cincin utama jadi plain thin band identik b12
    dan menghilangkan tangan kedua — tapi cincin kedua di jari tetap muncul meski prompt melarang
    eksplisit. Nilai regen apa adanya (PARTIAL bila masih ada defect), jangan retry tanpa batas;
    bila regen lebih buruk dari klip lama, pertahankan klip lama sebagai accepted limitation.
