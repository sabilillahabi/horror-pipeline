# 15 — Shared Schema (LOCKED, V3)

Status: **LOCKED** — disetujui Sabil dalam Master Improvement Plan V3 (7 Des 2026, APPROVED WITH CONDITIONS, direview Jepeng).
Audit Jepeng 7 Des 2026 ~17:20 WIB (Discord #general, pesan 1579443619662794853 dan 1579443659307491381): APPROVED WITH MINOR CORRECTIONS - LANJUT IMPLEMENTASI. Koreksi audit diterapkan di dokumen ini: §1.2 (gate), §1.4 baru (QC binding), §2 intro (missing data + fallback), §2.9 (intent wajib), §2.10 (reveal terstruktur), §4 baru (casing/enum/severity lock).
Sumber keputusan: V3 Part 1/2 poin 4 (selaraskan schema QC, character, wardrobe, props/state/owner/location, posture, location_time, action/transition, shot_type, eyeline, intent, reveal) dan Part 2/2 (kunci shared schema sebelum coding).
Dokumen ini adalah kontrak bersama horror-pipeline dan PCHKM. Perubahan field, nama, atau nilai status hanya lewat decision log di `IMPROVEMENT_PLAN.md` dengan approval Sabil. Jangan ubah skema ini saat implementasi tanpa keputusan itu.

Ruang lingkup: dokumen ini mendefinisikan field dan nilai yang dipakai **kedua repo**. Detail yang hanya milik satu repo (mis. B01–B05 PCHKM: action_events, stride, multi-camera) TIDAK didefinisikan di sini — itu urusan repo tersebut (Agoy untuk PCHKM). Jangan menambah field PCHKM-side ke dokumen ini.

## 1. QC report schema

Satu laporan review per build/publish, tiga section independen. Format penyimpanan: output `review.py` (horror-pipeline) atau ekuivalen PCHKM; Market dicatat di `publish.md` atau `qc_market.md` episode.

### 1.1 Sections

| Section | Isi | Kapan dinilai |
|---|---|---|
| Technical | Integritas media, durasi dan coverage AV, speaker/timing, unintended freeze/silence, FPS/CFR/encoding, resolusi/orientasi, audio loudness/peak (A08), subtitle overlap/duplikasi/readability/timing (A06), mapping beat/asset, render integrity. | Setiap build; wajib sebelum publish. |
| Creative | Story, hook/payoff, pacing, variasi shot, staging, acting, character/style lock, wardrobe, prop state, plot continuity, narrative-visual alignment, camera reveal timing, atmosfer. | Setiap build; wajib sebelum publish. Review frame dan playback pada beat relevan — contact sheet saja tidak cukup. |
| Market | Hipotesis audience dan packaging (pre-publish); CTR, retention, average view duration, completion, engagement, returning viewers, komentar (post-publish, dengan format, sumber data, periode, ukuran sampel). | Hipotesis sebelum publish; metrik setelah publish. |

### 1.2 Status values (locked)

| Status | Arti | Memblokir publish? |
|---|---|---|
| `PASS` | Section lolos semua check / checklist. | Tidak. |
| `PENDING_REVIEW` | Ada temuan yang menunggu keputusan reviewer independen / Sabil. | **Ya** (bila di Technical atau Creative). |
| `NEEDS_FIX` | Ada temuan yang harus diperbaiki sebelum publish. | **Ya** (bila di Technical atau Creative). |
| `NOT_EVALUATED` | Belum ada data/penilaian (hanya valid untuk Market; untuk Technical/Creative berarti section belum dijalankan — perlakukan sebagai PENDING_REVIEW). | **Tidak** (Market saja). |

Aturan gate (V3 §B): Technical dan Creative wajib `PASS` sebelum publish. `PENDING_REVIEW`/`NEEDS_FIX` di Technical atau Creative memblokir publish. Technical `NEEDS_FIX` tidak punya override kecuali perbaikan. Creative `NEEDS_FIX` menunggu keputusan Sabil yang tercatat. Market `NOT_EVALUATED` tidak memblokir publish. Missing QC (section Technical/Creative tidak dijalankan atau tidak ada report-nya) dan status invalid juga memblokir publish. Jangan override kegagalan teknis (audit correction 4, Jepeng 7 Des 2026).

Catatan migrasi: status lama `PERINGATAN` di `review.py` dipetakan ke `PENDING_REVIEW` bila temuannya belum diputuskan; bila temuannya sudah diputuskan dan diterima, catat keputusannya dan tutup sebagai `PASS` dengan catatan.

### 1.3 Finding (temuan) — field wajib

Setiap temuan di setiap section wajib punya:

| Field | Arti |
|---|---|
| `timestamp` | Waktu di video (mis. `01:19` atau `mm:ss`, plus nomor beat bila ada). |
| `severity` | `critical` \| `major` \| `minor`. |
| `evidence` | Bukti: frame, pengukuran, transkrip, atau angka (mis. offset detik, nilai LUFS). Bukan opini tanpa bukti. |
| `decision` | Keputusan Sabil (tercatat; kosong = belum diputuskan → status section `PENDING_REVIEW`). Keputusan hanya dibaca dari store founder (`qc_decisions.json` atau founder exception scope `creative`); `decision` / `decided_by` yang ditulis di dalam QC record tidak punya pengaruh (F-W2-04). |
| `reviewer` | Nama reviewer. Reviewer bukan pembuat video (independent review). |
| `verdict` | (Wave 2) Hasil penilaian reviewer atas temuan ini: kosong (belum dinilai) \| `confirmed` (temuan benar) \| `accepted` (temuan benar, diterima apa adanya oleh founder) \| `rejected` (temuan tidak benar). Verdict tidak mengubah severity atau status section; ia mencatat hasil penilaiannya. `verdict: accepted` di record saja tidak menutup temuan (F-W2-04). |
| `resolution` | (Wave 2) Status tindak lanjut temuan: `open` (belum ditindaklanjuti) \| `fixed` (diperbaiki, perlu verifikasi ulang) \| `accepted` (diterima founder sebagai known limitation) \| `wontfix` (sengaja tidak diperbaiki, dengan alasan tercatat). Temuan material (`critical`/`major`) dengan resolution `open` memblokir publish. `resolution: fixed` tetap dihitung sampai ada record baru (re-review) yang tidak lagi mencantumkannya, atau ada keputusan founder; `resolution: accepted` hanya berlaku bila keputusan founder tercatat di store founder (F-W2-04). |

**Otoritas keputusan (F-W2-04).** Tiga status temuan: OPEN (belum diselesaikan),
RESOLVED (diperbaiki dan diverifikasi ulang lewat record baru yang tidak lagi
mencantumkannya), ACCEPTED (known limitation yang secara eksplisit diterima
founder). Yang menutup temuan hanya keputusan founder di `qc_decisions.json`
atau founder exception scope `creative` dengan `finding_ids` + `applies_to`
hash artefak yang cocok. Founder acceptance tidak mengubah original QC verdict,
tidak mengizinkan footage yang belum diperiksa, tidak mengabaikan platform
technical incompatibility, dan tidak berlaku lintas artefak. Rujukan final
untuk kombinasi verdict/resolution/keputusan: matriks 18.

Jangan klaim sudah menonton/mendengar jika belum.

### 1.4 QC binding to output version

QC PASS terikat pada versi/hash output final yang dinilai. Perubahan apa pun pada media, audio, subtitle, atau visual setelah QC membatalkan QC terkait - QC harus diulang pada output baru sebelum publish. QC report wajib mencatat versi/hash output yang dinilai (audit AC 1, Jepeng 7 Des 2026).

## 2. Continuity fields (per beat)

Field-field ini hidup di `script.yaml` (per beat) kecuali dinyatakan lain. Field opsional kecuali ditandai wajib; bila tidak diisi, berlaku default dari `story.yaml` (untuk character/wardrobe) atau dari beat sebelumnya (untuk props — state bertahan sampai dinyatakan berubah). Data kontinuitas yang relevan tapi hilang tidak boleh dianggap PASS - catat sebagai temuan (audit AC 2). Proportional subtitle fallback wajib diverifikasi sebelum publish, bukan hanya di-flag (audit AC 3; lihat A06 di `IMPROVEMENT_PLAN.md`).

### 2.1 character

- **Arti:** karakter yang ada di scene beat ini.
- **Lives in:** `script.yaml` beat field `characters_in_scene` (sudah ada) + `speaker` (sudah ada); definisi kanonik di `story.yaml` character blocks.
- **Allowed values:** nama karakter yang terdefinisi di `story.yaml` (mis. `bayu`, `sekar`, `mbah_karto`, `sumirah`, `pak_lurah`, `warga`). Karakter yang tidak ada di `story.yaml` adalah error di `check`.
- **Aturan:** setiap karakter di beat harus punya reference image file (error di `check` untuk episode baru).

### 2.2 wardrobe

- **Arti:** kostum yang dipakai karakter di beat ini.
- **Lives in:** `script.yaml` beat field `wardrobe` (opsional, per karakter); default dari `story.yaml` character block.
- **Allowed values:** deskripsi bebas singkat yang merujuk ke `story.yaml` (mis. `flannel navy pudar + kaos abu-abu` untuk Bayu) atau nilai `default` (= pakai `story.yaml`). Perubahan wardrobe antar beat tanpa alasan naratif adalah temuan Creative QC.
- **Contoh:** `wardrobe: {sekar: "mukena putih polos"}`.

### 2.3 props — state / owner / location

- **Arti:** properti yang relevan di beat ini, dengan keadaan, pemilik, dan lokasinya.
- **Lives in:** `script.yaml` beat field `props` (opsional; daftar item).
- **Allowed values:**
  - `name`: nama prop bebas (mis. `tusuk_konde_perak`, `buku_tua`, `sesaji`, `kunci_kuningan`, `senter`).
  - `state`: `in-hand` | `on-ground` | `on-table` | `worn` | `missing` | `hidden` | `offered` | `open` | `closed` | `lit` | `unlit` | `damaged` | `intact`. (Daftar dapat diperluas lewat decision log; jangan inventarisasi di luar kebutuhan cerita.)
  - `owner`: nama karakter (lihat §2.1) atau `none` / `unknown`.
  - `location`: lokasi dalam scene (mis. `tangan_bayu`, `tanah_makam`, `atas_meja`, `sanggul_sumirah`).
- **Aturan:** state prop bertahan antar beat sampai dinyatakan berubah. Perubahan state tanpa transition beat (atau catatan `transition: implied`) adalah temuan Creative QC (kasus regresi: tusuk konde masih di sanggul saat twist bilang hilang; sesaji pindah dari tanah ke tangan tanpa adegan mengambil).

### 2.4 posture

- **Arti:** postur/posisi tubuh karakter di beat ini.
- **Lives in:** `script.yaml` beat field `posture` (opsional, per karakter).
- **Allowed values:** `standing` | `sitting` | `walking` | `lying` | `crouching` | `kneeling` | `leaning` | `running` | `bowing` | `reaching` | `hugging`. (Daftar dapat diperluas lewat decision log.)
- **Catatan:** postur adalah data kontinuitas (apakah karakter masih duduk saat beat berikutnya bilang dia berdiri), bukan instruksi animasi.

### 2.5 location_time

- **Arti:** lokasi dan waktu cerita di beat ini.
- **Lives in:** `script.yaml` beat field `location_time` (opsional); lokasi dasar dari field `scene` beat.
- **Allowed values:**
  - `location`: nama lokasi dari cerita (mis. `gerbang_makam`, `rumah_mbah_karto`, `joglo`, `pos_ronda`). Harus konsisten dengan `scene`.
  - `time`: `day` | `dusk` | `night` | `dawn`.
- **Aturan:** klip reuse yang membawa `location_time` berbeda dari beat-nya (kasus regresi: klip pemakaman siang dipakai di scene malam) adalah temuan Creative QC. `image_from`/`reuse` tidak boleh dipakai lintas `location_time` tanpa alasan tercatat.

### 2.6 action / transition

- **Arti:** aksi yang terjadi di beat ini, dan bagaimana beat ini tersambung ke beat berikutnya.
- **Lives in:** `script.yaml` beat field `action` (opsional, frasa kerja) dan `transition` (opsional).
- **Allowed values:**
  - `action`: frasa kerja bebas singkat (mis. `membuka buku`, `mengambil sesaji dari tanah`, `menoleh dan tersenyum`).
  - `transition`: `cut` | `fade` | `dissolve` | `match-cut` | `implied` | `none`. `implied` berarti perubahan terjadi di luar layar dan dicatat sebagai pilihan sadar (bukan kelalaian).
- **Aturan:** perubahan state prop atau posisi karakter yang tidak punya `action` yang menjelaskannya dan tidak ditandai `transition: implied` adalah temuan Creative QC (kasus regresi: sesaji di tanah → di tangan Bayu tanpa adegan mengambil).

### 2.7 shot_type

- **Arti:** skala/framing shot untuk beat ini.
- **Lives in:** shot list (dan `script.yaml` beat field `shot_type`, opsional).
- **Allowed values:** `establishing` | `wide` | `medium` | `close-up` | `extreme-close-up` | `insert` | `over-the-shoulder`.
- **Catatan:** satu beat boleh dipecah menjadi beberapa shot (mis. wide → medium untuk beat panjang, per `render.py` split logic) — pecahan itu tetap satu beat, bukan reuse.

### 2.8 eyeline

- **Arti:** arah pandangan subjek utama relatif terhadap kamera.
- **Lives in:** shot list (dan `script.yaml` beat field `eyeline`, opsional).
- **Allowed values:** `camera` | `off-camera-left` | `off-camera-right` | `down` | `up` | `at-subject` | `away`.
- **Catatan:** eyeline adalah data kontinuitas percakapan (siapa menatap siapa) dan data reveal (menatap kamera = memecah dinding keempat — hanya bila disengaja).

### 2.9 intent

- **Arti:** maksud naratif shot ini — kenapa kamera ada di sini, sekarang.
- **Lives in:** shot list (dan `script.yaml` beat field `intent`, WAJIB per shot - audit correction 3).
- **Allowed values:** `establish` | `reveal` | `reaction` | `transition` | `suspense-hold` | `exposition` | `scare` | `callback`. (Daftar dapat diperluas lewat decision log.)
- **Aturan:** setiap shot harus punya intent; shot tanpa intent adalah temuan Creative QC (kamera tanpa maksud adalah filler). `suspense-hold` adalah intent yang sah untuk intentional hold (A04).

### 2.10 reveal (terstruktur - audit correction 3)

Reveal dipecah menjadi dua field terstruktur terpisah (menggantikan field tunggal `reveal`):

- **Arti:** informasi yang dibuka shot ini (`reveal_type`), dan kapan tepatnya dibuka (`reveal_timing`).
- **Lives in:** shot list (dan `script.yaml` beat fields `reveal_type` dan `reveal_timing`, opsional; wajib bila ada reveal).
- **Allowed values:**
  - `reveal_type`: `none` | `turn-and-smile` | `entrance` | `object-reveal` | `identity-reveal` | `name-reveal`.
  - `reveal_timing`: posisi beat / timestamp saat reveal terjadi (mis. `reveal_timing: "b018 @ 01:02"`).
- **Aturan:** `reveal_type` selain `none` wajib disertai `reveal_timing`. Kamera tidak boleh membocorkan informasi reveal sebelum waktunya (C03 - contoh kerja: Sumirah dishot dari belakang sampai menoleh dan senyum; jangan orbit sebelum reveal). Pelanggaran adalah temuan Creative QC.

## 3. Ringkasan lokasi field

| Field | Lives in | Wajib? |
|---|---|---|
| QC report (Technical/Creative/Market + status) | Output `review.py` / `publish.md` / `qc_market.md` | Ya (per build) |
| Finding (`timestamp`, `severity`, `evidence`, `decision`, `reviewer`) | QC report | Ya (per temuan) |
| `character` | `script.yaml` `characters_in_scene`/`speaker`; kanonik di `story.yaml` | Ya |
| `wardrobe` | `script.yaml` beat (default `story.yaml`) | Opsional |
| `props` (state/owner/location) | `script.yaml` beat | Opsional (wajib bila prop berubah state) |
| `posture` | `script.yaml` beat | Opsional |
| `location_time` | `script.yaml` beat | Opsional (wajib bila beat pindah waktu/lokasi) |
| `action` / `transition` | `script.yaml` beat | Opsional (wajib bila ada perubahan state/posisi) |
| `shot_type` | Shot list / `script.yaml` beat | Opsional |
| `eyeline` | Shot list / `script.yaml` beat | Opsional |
| `intent` | Shot list / `script.yaml` beat | WAJIB per shot (audit correction 3) |
| `reveal_type` | Shot list / `script.yaml` beat | Opsional (wajib bila ada reveal) |
| `reveal_timing` | Shot list / `script.yaml` beat | Wajib bila `reveal_type` bukan `none` |

Perubahan pada dokumen ini dicatat di decision log `IMPROVEMENT_PLAN.md` dengan approval Sabil.

## 4. Field casing, enum dan severity lock lintas repo

- **Casing field:** semua nama field memakai snake_case, lowercase (mis. `reveal_type`, `location_time`, `shot_type`). Jangan pakai camelCase atau PascalCase.
- **Enum:** nilai enum harus persis seperti yang tercantum di dokumen ini (mis. severity `critical` | `major` | `minor`; `reveal_type` `none` | `turn-and-smile` | `entrance` | `object-reveal` | `identity-reveal` | `name-reveal`). Nilai di luar daftar adalah error di `check`.
- **Severity:** dikunci ke `critical` | `major` | `minor` untuk kedua repo.
- **Perubahan:** perubahan field, enum, atau severity hanya lewat decision log di `IMPROVEMENT_PLAN.md` dengan approval Sabil.

Catatan: penyelarasan skala severity antara B03 PCHKM (impact sync <=0.15s) dan A05 horror-pipeline (duration/coverage drift) masih pending - disepakati saat masuk A02/P0-2 (per Agoy, Discord 1579442066512154654).
