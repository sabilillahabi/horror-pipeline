# Maker Creative QC Template (Wave 1)

Episode: _______________  Story: _______________  Maker: _______________
Date: _______________  Status: draft / PASS / NEEDS_FIX / PENDING_REVIEW
Output yang dinilai: file _______________  SHA-256: _______________
Durasi final: _______________  (QC PASS terikat pada hash output ini, 15 §1.4)

Aturan: Maker QC content-based dan manual. Inspeksi per shot (bukan sampling
16 frame). Tonton full-sequence playback lengkap dengan audio dan visual-only.
Periksa first/last frame dan boundary setiap transisi beat. File exists
bukan visually correct; technically valid bukan narratively appropriate.
Maker PASS bukan verdict final; Independent QC wajib sebelum publish.

## Checklist

Isi tiap item: PASS / FAIL / NOT_CHECKED + bukti (timestamp/frame) + catatan.
Item FAIL wajib masuk tabel temuan §2 dengan severity.

### Character

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| C1 | Facial identity: satu orang yang sama di semua shot (bandingkan side-by-side dengan hero-frame) | | | |
| C2 | Apparent age konsisten (tidak menua/memuda tanpa alasan naratif) | | | |
| C3 | Body proportions konsisten | | | |
| C4 | Hair dan facial hair konsisten (gaya, warna, garis rambut, kumis/jenggot) | | | |
| C5 | Wardrobe konsisten dalam continuous scene; perubahan tercatat (16 §5) | | | |
| C6 | Anatomy benar (tangan, jari, kontak fisik); tangan tidak keriput untuk karakter muda tanpa keputusan tercatat | | | |
| C7 | Expression dan eyeline cocok dengan situasi dan nyambung dengan shot sebelumnya | | | |
| C8 | Acting terbaca (takut saat sosok di belakang, dst.) | | | |

### Props

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| P1 | Hero prop identity: satu garmen/benda yang sama (bordir, material, bentuk, saku) | | | |
| P2 | Object continuity: state prop sesuai lock dan rantai lokasi lengkap | | | |
| P3 | Physical interaction: kontak dan pegangan nyambung posisi/arah dengan shot sebelumnya | | | |
| P4 | Object ownership dan location konsisten | | | |
| P5 | Perubahan state prop punya aksi atau catatan `transition: implied` | | | |

### Environment

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| E1 | Spatial continuity: layout dan posisi pintu/jendela/meja konsisten | | | |
| E2 | Furniture continuity: objek tetap sama desainnya di semua beat | | | |
| E3 | Lighting continuity: arah dan jenis cahaya konsisten per waktu cerita | | | |
| E4 | Time-of-day continuity: pagi/siang/malam/fajar terbaca berbeda dan konsisten | | | |
| E5 | Style consistency: satu gaya visual dalam satu beat dan satu episode | | | |
| E6 | Tidak ada teks karangan generator di frame (poster, layar, label) kecuali yang disetujui tercatat | | | |

### Storytelling

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| S1 | Opening hook: konflik/anomali langsung terbaca di 0-3 detik | | | |
| S2 | Narrative-visual alignment: elemen narasi material punya visual yang berimpit (aksi kunci mistiming maksimal 2 detik; absence yang disengaja tercatat) | | | |
| S3 | Critical action coverage: aksi penting divisualkan, bukan hanya diceritakan | | | |
| S4 | Narrative evidence: setiap bukti (gunting, buku, surat) terbaca di frame pada saat penyebutan | | | |
| S5 | Semantic repetition: setiap shot 8 detik atau lebih menunjukkan perkembangan (aksi/emosi/perspektif/bukti) | | | |
| S6 | Visual progression: informasi visual berkembang, bukan hanya framing berubah | | | |
| S7 | Visual pacing: tidak ada hold tanpa perkembangan yang tidak tercatat sebagai intentional hold | | | |
| S8 | Suspense escalation: tensi naik secara organik | | | |
| S9 | Reveal execution: kamera tidak membocorkan reveal sebelum waktunya | | | |
| S10 | Ending payoff: pengungkapan didukung visual; rantai objek lengkap; 0 perpindahan objek tanpa aksi | | | |

### Editing

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| D1 | Exact footage reuse: 0 replay identik sebagai filler | | | |
| D2 | Near-duplicate footage: 0 punch-in re-show / cropped replay sebagai filler | | | |
| D3 | Reverse playback: 0 (kecuali artistic dengan alasan tercatat) | | | |
| D4 | Looping: 0 artificial loop | | | |
| D5 | Freeze frames: 0 freeze-frame padding | | | |
| D6 | Artificial padding: 0 unmotivated slow motion / cosmetic crop untuk menyamarkan reuse | | | |
| D7 | Assembly windows: semua window di dalam approved window (atau pengecualian tercatat) | | | |
| D8 | Transition quality: hard cut / transisi sesuai intent; boundary first/last frame bersih | | | |
| D9 | Audio-visual synchronization: SFX dan hening tepat pada cue | | | |

### Edge-frame gate (Sumur v2 — wajib, 16 §15.1)

Gate dijalankan dengan skrip edge-frame gate (contact sheet + laporan JSON
direview manusia). Item FAIL wajib masuk tabel temuan §2.

| # | Item | Verdict | Bukti | Catatan |
|---|---|---|---|---|
| G1 | Frame buka tiap segmen (1 dtk pertama, sampling 0,1 dtk) terverifikasi painted — tidak ada yang cocok still blocking (RAW) | | | |
| G2 | Frame tutup tiap segmen (1 dtk terakhir, sampling 0,1 dtk) terverifikasi painted | | | |
| G3 | Safe trimming point dari actual visual output per klip (bukan hardcoded 0,5 dtk); tidak ada window mulai 0,0 kecuali t=0,05 DAN t=0,5 terverifikasi painted | | | |
| G4 | Chronological action continuity: urutan aksi di final mengikuti urutan aksi naskah (tarik dulu, reveal kemudian; sebab sebelum akibat) | | | |
| G5 | Semantic repetition: tidak ada aksi yang terasa diulang meski footage berbeda (cek per beat, bukan hanya replay check otomatis) | | | |

### Regression case (wajib diisi: defect yang pernah lolos ke final)

| # | Kasus regresi | Timestamp final lama | Verdict di final ini (bersih / masih ada) | Bukti |
|---|---|---|---|---|
| R1 | Sumur v1 blockout leak b02 (window mulai 0,0) | final v1 7,83-8,3 | | |
| R2 | Sumur v1 blockout leak b11 (window mulai 0,0) | final v1 103,96-104,4 | | |
| R3 | Sumur v1 blockout leak b12 (window mulai 0,0) | final v1 117,08-117,8 | | |
| R4 | (tambahkan kasus regresi episode ini bila ada) | | | |

## Temuan terstruktur (15 §1.3)

| Timestamp | Beat | Severity (critical/major/minor) | Evidence | Decision Sabil | Reviewer |
|---|---|---|---|---|---|
| | | | | | |

Catatan: kolom Decision Sabil diisi dari keputusan founder yang tercatat
(`qc_decisions.json` / founder exception), bukan ditulis maker di template
ini; `decision` yang ditulis maker di sini tidak punya pengaruh pada gate
(F-W2-04). `resolution: accepted` di template ini juga tidak meloloskan
temuan tanpa keputusan founder tercatat; `resolution: fixed` tetap
membutuhkan re-review yang tidak lagi mencantumkan temuan itu.

## Verdict

- Technical QC (terpisah, `verify_piece`): PASS / FAIL
- Maker Creative QC: PASS / NEEDS_FIX / PENDING_REVIEW
- Independent Creative QC: belum / PASS / NEEDS_FIX (reviewer: ____)
- Founder approval: belum / ACC / ACC dengan exception tercatat

Catatan: Maker QC yang PASS tetapi Independent NEEDS_FIX tercatat sebagai
kegagalan Maker QC, bukan sebagai PASS final. Target Maker menangkap minimal
80% temuan Independent (metrik improvement, bukan pembenaran untuk
melewatkan 20% material defects).

## Maker vs Independent comparison (diisi setelah Independent QC)

| Temuan Independent | Ditangkap Maker? | Catatan |
|---|---|---|
| | ya / tidak | |

Persentase ditangkap: ____% (target minimal 80%).
