# Continuity Locks Template (Wave 1)

Episode: _______________  Story: _______________  Maker: _______________
Date: _______________  Status: draft / approved
Diisi SEBELUM generasi klip pertama. Hero-frame dibuat dan disetujui dulu,
baru generasi jalan (16 §2).

## 1. Character lock (IMP-P0-01)

Satu baris per karakter. Target: satu coherent character identity.

| Field | Isi |
|---|---|
| character ID | Nama di `story.yaml` (mis. `darman`) |
| approved facial identity | Deskripsi wajah yang disetujui (bentuk wajah, mata, hidung, mulut) |
| apparent age | Usia tampak (mis. ~50 tahun) |
| hair | Gaya, warna, garis rambut |
| facial hair | Kumis/jenggot (ada/tidak, bentuk) |
| body proportions | Tinggi, badan |
| skin characteristics | Tekstur kulit, kerutan |
| hand characteristics | Tangan (muda/tua, kerutan) |
| wardrobe states | Daftar wardrobe per narrative day (lihat §3) |
| accessories | Aksesori yang dipakai |
| reference angles | Angle hero-frame yang tersedia (depan, profil, tangan) |

### Hero-frame registry

| File | Sumber (klip + timestamp) | Reference ID | Status | Generation attempts |
|---|---|---|---|---|
| `hero_<nama>.png` | frame t=__ klip __ | HF-__ | approved / pending | |
| `hero_<nama>_face.png` | crop wajah dari `hero_<nama>.png` | HF-__-F | verification only | |

Catatan: file `*_face.png` adalah referensi verifikasi visual (mata manusia)
saja, BUKAN image input ke generator video (16 §16). Hero-frame baru dibuat
dari klip yang sudah disetujui: pilih frame yang wajahnya paling jelas,
kepala utuh, tanpa teks/HP di frame. Hero-frame netral (bukan menangis);
hindari kata pemicu emosi ekstrem di prompt.

### Side-by-side gate (diisi per klip wajah)

| Klip | Hero-frame ID | Same person? | Catatan | Verdict |
|---|---|---|---|---|
| | | ya / tidak | | terima / reject + regenerate |

Aturan: reject dan regenerate dengan hero-frame yang SAMA, jangan ganti
referensi. Master reference bukan jaminan otomatis; QC terhadap actual
generated output tetap wajib.

## 2. Hero prop lock (IMP-P0-02)

Satu baris per prop utama. Target: satu coherent hero prop identity.
State prop memakai field `props` di `script.yaml` (15 §2.3).

| Field | Isi |
|---|---|
| prop ID | Nama prop (mis. `kebaya_hijau`) |
| master design | Deskripsi desain yang disetujui |
| material | Bahan (mis. katun, bordir) |
| color palette | Warna (mis. hijau gelap, bordir cokelat) |
| shape / dimensions | Bentuk dan ukuran |
| key visual details | Bordir, pola, saku, kelim, detail struktural |
| hero-frame file | File hero-frame prop + reference ID |
| wadah / display | Manekin/rak/wadah bila ada (bentuk, posisi) |

### Prop states (perubahan karena cerita)

| State | Beat pemicu | Kondisi | Catatan |
|---|---|---|---|
| 1. kain awal | | | |
| 2. | | | |

## 3. Wardrobe lock (IMP-P0-03)

Satu baris per karakter per narrative day.

| Karakter | Narrative day / scene | Wardrobe | Alasan perubahan (bila ganti) |
|---|---|---|---|
| | | | |

Aturan: validasi memakai narrative time dan continuous scene, bukan hanya
batas beat. Perubahan dalam satu continuous scene tanpa alasan naratif
tercatat = FAIL.

## 4. Environment lock (IMP-P1-01)

Satu baris per lokasi.

| Field | Isi |
|---|---|
| environment ID | Nama lokasi (mis. `toko_jahit`) |
| master visual reference | File wide hero-frame (2 angle) + reference ID |
| spatial layout | Denah sederhana (file atau deskripsi) |
| lighting state | Arah dan jenis cahaya per waktu cerita |
| time-of-day state | Pagi / siang / senja / malam / fajar |

### Fixed objects (ID tetap)

| Object ID | Objek | Desain yang dikunci | Posisi |
|---|---|---|---|
| L1 | lampu | | |
| D1 | pintu | | |
| W1 | jendela | | |

Aturan: tidak perlu sistem spatial yang kompleks apabila reference sheet
sudah mencukupi. Perubahan karena cerita dicatat sebagai state dengan beat
pemicunya.

## 5. Style lock (IMP-P1-02)

| Field | Isi |
|---|---|
| style lock | "Dark semi-realistic digital painting, muted colors, cinematic lighting." |
| style reference image | File + reference ID (bila ada) |
| perubahan gaya yang disengaja | (kosong = tidak ada; bila ada, tulis justification + approval founder) |

Aturan: jangan otomatis berpindah ke fotorealistis untuk mengakomodasi
keterbatasan generator. Eksperimen style baru butuh creative justification
dan founder approval.
