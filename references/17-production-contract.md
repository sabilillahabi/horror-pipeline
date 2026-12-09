# 17 - Production Contract (shared: serial dan one-shot)

Status: **Wave 2 W2-01 IMPLEMENTED (dokumen)**. Kontrak produksi bersama
untuk jalur serial dan jalur one-shot Kemenyan Malam. Dokumen ini mengikat
kedua jalur; tidak ada jalur produksi ketiga. Perubahan kontrak ini butuh
approval founder (Sabil) dan dicatat di decision log `IMPROVEMENT_PLAN.md`.

Sumber kontrak: driver one-shot aktual `build_jahitan.py` (581 baris,
folder kerja `~/workspace/jahitan-terakhir-3d-blocking/assembly/`) dan
`blocking.yaml` episode Jahitan Terakhir, dibaca langsung sebelum dokumen
ini ditulis. Nilai contoh di bawah diambil dari Jahitan Terakhir
(16 beat, final 176,567 detik, 313 kata, 106,4 wpm total,
SHA-256 `efaffcf5e02069db...`). Bila ada konflik dengan aturan lama,
dokumen ini yang berlaku untuk item kontrak, dan konfliknya dicatat.

Aturan terkait: 13 §10 (jalur one-shot), 16 §17 (jalur one-shot),
16 §14 (manifest dan window), 16 §15 (Maker QC), 16 §8 (durasi),
16 §2 (urutan gate). Dokumen 15 (`15-shared-schema.md`) tetap LOCKED.

## 1. Production mode

Setiap episode mendeklarasikan satu production mode, dan hanya satu:

| Mode | Arti | Jalur |
|---|---|---|
| `serial` | Episode bersambung, diproduksi per part (Part 1-4) lalu long | Pipeline serial (`pipeline/blocking.py`, plan per part) |
| `one-shot` | Cerita sekali tamat, satu Short vertikal 9:16 (plus long yang diproduksi ulang dari awal, 13 §1) | Driver one-shot terdokumentasi (pola `build_jahitan.py`) |

Cara mendeklarasikan:

- Tulis `production_mode: serial` atau `production_mode: one-shot` di
  `script.yaml` episode, di bawah kunci `episode` (sejajar `title`).
- Mode yang dideklarasikan harus cocok dengan artefak yang dihasilkan:
  one-shot menghasilkan SATU final MP4 vertikal; serial menghasilkan
  part-part plus long. Ketidakcocokan mode vs artefak adalah FAIL di
  Technical QC.
- Mode tidak boleh berubah di tengah produksi tanpa approval founder
  tercatat. Perubahan mode setelah audio lock berarti produksi diulang
  dari tahap storyboard (§4 urutan 16 §2).
- Tidak ada mode ketiga. Episode yang tidak mendeklarasikan mode
  diperlakukan sebagai `serial` (default repo) dan harus menambahkan
  deklarasi sebelum assembly final.

## 2. Source manifest

Manifest wajib untuk setiap episode sebelum assembly final (16 §14).
Satu baris per shot final, dengan kolom berikut. Kolom yang datanya
sudah tersedia di `seg_*.plan.json` / `blocking.yaml` diisi dari file
tersebut, bukan diketik ulang manual; isi manual hanya kolom naratif.

| Kolom | Isi | Sumber |
|---|---|---|
| beat | ID beat (mis. `b02`) | `script.yaml` |
| timestamp | Timestamp final shot di video (awal-akhir, detik) | Timeline assembly |
| source image ID | ID blocking still / start image yang dipakai | `blocking.yaml` `stills_dir` + sidecar klip |
| source video ID | ID klip sumber (nama file klip) | `blocking.yaml` `clips` |
| reference IDs | Hero-frame ID, character sheet, master reference yang dipakai saat generate | Sidecar klip |
| source duration | Durasi klip sumber (Jahitan: 10,0 detik per klip) | Probe klip sumber |
| approved source in/out | Rentang "Pakai" yang tervalidasi untuk klip itu | Shot list / PROGRESS.md |
| actual assembly in/out | Rentang yang benar-benar dipakai di assembly (`src_in` + `dur` dari plan) | `seg_*.plan.json` |
| editing operation | Operasi yang diterapkan (lihat §5) | Shot plan |
| playback speed | Kecepatan playback (1,0 = normal; driver Jahitan tidak mengubah speed) | Shot plan / manifest |
| reuse status | `unique`, `reuse-intentional`, atau `reuse-unmotivated` | Maker QC |
| narrative function | Fungsi naratif shot ini (apa informasi/bukti/aksi yang disampaikan) | Shot list |
| reason | Alasan reuse / pengecualian, bila ada; kosong bila shot unique tanpa pengecualian | Maker |

Template: `references/templates/footage-manifest-template.md`.

Aturan:

- Manifest lengkap 100% shot sebelum assembly final. Shot tanpa baris
  manifest tidak boleh masuk final.
- Setiap klip punya sidecar yang mencatat image input generasi
  (hero-frame ID, blocking still, face-crop atau bukan). Sidecar tanpa
  image input tercatat tidak dihitung sebagai bukti pemakaian hero-frame.
- Rantai objek kunci (mis. surat: di meja, dilipat, di saku, di
  gantungan) ditulis di shot list / manifest (16 §12).

## 3. Actual timeline: dari mana asalnya per mode

Timeline aktual adalah SATU sumber kebenaran durasi dan urutan, dan
berasal dari audio nyata, bukan dari estimasi naskah.

### 3a. One-shot (pola `build_jahitan.py`)

1. `build_timeline(ep, ep.beats, recap=False, cards=False)` dari
   `pipeline/timeline.py` membangun segmen per beat dari WAV narasi
   per beat di `audio/gemini/`. Slot tiap beat = durasi audio nyata
   beat itu. Total durasi = jumlah slot.
2. Driver menulis `work/timeline.json`: per beat `key`, `start`,
   `slot`, `audio_dur`, `text`, plus `silence_windows` dan
   `silence_checks` (jendela hening total).
3. Shot plan kustom per beat (`build_plan` di driver) menutup tiap
   slot dengan target `slot + crossfade` (crossfade default 0,5 detik
   dari `ep.render`, lihat `pipeline/common.py` `DEFAULT_RENDER`).
   Jumlah durasi shot per beat HARUS sama dengan target (toleransi
   0,01 detik), kalau tidak driver berhenti dengan `PipelineError`.
4. Subtitle diukur pada final mix: Whisper (model small, bahasa `id`,
   word timestamps) atas `work/mix.wav`, lalu `measured_cues` dari
   `pipeline/subtitles.py`. Target minimal 95% beat Whisper-timed.
5. `work/assembly_report.json` mencatat durasi final, kata, wpm,
   loudness, subtitle, dan SHA-256 final MP4.

### 3b. Serial

1. Timeline yang sama: `build_timeline` dari WAV narasi per beat,
   per part. Slot per beat = durasi audio nyata.
2. Shot plan per part berasal dari plan part (`plan.json` /
   `seg_*.plan.json`, format v3, lihat §4) dan fungsi shared
   `pipeline/blocking.py` (`build_segments`, `verify_piece`).
3. Timeline per part ditulis ke `work/` part yang bersangkutan dengan
   format yang sama seperti one-shot (`timeline.json` per part), dan
   long merakit part-part yang sudah lolos gate masing-masing.

### 3c. Aturan bersama

- Durasi final adalah durasi audio nyata + crossfade, bukan estimasi
  naskah. Estimasi durasi di `script.yaml` tidak boleh dipakai sebagai
  pengganti durasi terukur.
- Perubahan apa pun pada media, audio, subtitle, atau visual setelah
  QC membatalkan QC terkait (QC binding, 16 §15, 15 §1.4). Timeline
  baru berarti QC baru.
- `wpm` dilaporkan dua angka, jangan dicampur (16 §8): wpm narasi =
  kata narasi / durasi narasi; wpm total = kata / durasi video.

## 4. Approved source ranges dan aturan validasinya

- Setiap klip sumber punya rentang "Pakai" yang tervalidasi, dicatat
  di shot list / PROGRESS.md sebelum assembly. Rentang ini adalah
  hasil inspeksi visual klip (periksa t=1/5/9, first/last,
  action/reveal), bukan asumsi dari durasi file.
- Window assembly HARUS berada di dalam rentang "Pakai". Assembly
  tidak boleh memakai footage di luar approved source window tanpa
  review dan validasi ulang terhadap rentang tersebut.
- Validasi window memakai `actual assembly in/out` dari manifest (§2)
  dibandingkan dengan `approved source in/out`. Selisih apa pun di
  luar rentang adalah temuan; 0 window di luar rentang tanpa catatan
  pengecualian adalah syarat lolos gate assembly (16 §2 langkah 8).
- Batas teknis plan: satu shot tidak boleh keluar dari klip sumber.
  Driver Jahitan menegakkannya: `offset + dur` harus <= 10,0 detik
  (durasi klip sumber), kalau tidak driver berhenti.
- Format plan yang dipakai kedua jalur adalah `seg_*.plan.json`
  (versi 3), satu file per segmen/beat:

  ```json
  {
    "v": 3,
    "shots": [
      ["clip", "<path absolut klip sumber>", 0.0, 1.267, "detail", "", ""],
      ["clip", "<path absolut klip sumber>", 0.0, 10.0, "wide", "", ""]
    ],
    "target": 11.267
  }
  ```

  Kolom shot: `[kind, source_path, src_in, dur, crop, "", ""]`.
  `kind` selalu `"clip"` pada file Jahitan yang diperiksa; `crop`
  `"wide"` atau `"detail"` (punch-in, lihat §5). Dua kolom terakhir
  kosong pada semua file Jahitan yang diperiksa; arti kolom 6-7 belum
  diverifikasi dari `pipeline/blocking.py` dan TIDAK boleh diisi
  karangan. `target` = jumlah `dur` semua shot = slot + crossfade.
- Exception untuk window TIDAK menggantikan pemeriksaan footage
  (16 §8, §14). Exception window hanya mencatat bahwa window di luar
  rentang sudah diperiksa dan disetujui founder; footage yang belum
  diperiksa tetap tidak boleh dipakai, dengan atau tanpa exception.
  Exception durasi dan exception window adalah dua hal berbeda dan
  dicatat terpisah (lihat §8 dan template exception).

## 5. Editing operations yang diizinkan dan dicatat

Setiap shot mencatat SATU operasi utama di kolom `editing operation`
manifest. Operasi yang tidak tercatat dianggap tidak terjadi; operasi
yang terjadi tapi tidak tercatat adalah temuan Maker QC.

| Operasi | Arti | Status |
|---|---|---|
| `trim` | Potong in/out dari klip sumber (in/out termotivasi narasi) | Diizinkan, wajib dicatat in/out aktual |
| `speed` | Ubah playback speed (dicatat nilainya; 1,0 = normal) | Diizinkan bila termotivasi; slow motion artifisial sebagai filler DILARANG (16 §13) |
| `punch-in` | Crop `detail`: jendela 9:16 tengah, zoom 1,3x dari klip yang sama di window berbeda | Diizinkan hanya untuk detail yang memang tidak ada di wide; punch-in re-show sebagai duration filler DILARANG (16 §13) |
| `crop` | Crop `wide` / reframe dari blocking still untuk sudut close-up, tanpa mengubah komposisi | Diizinkan, dicatat |
| `reverse` | Putar balik footage | DILARANG sebagai filler; hanya boleh sebagai repetisi artistik yang disengaja dengan alasan kreatif tercatat (16 §13) |
| `reuse` | Pakai footage yang sama (klip atau window yang sama) lebih dari sekali | Wajib dicatat `reuse status` + `reason`; reuse tanpa tujuan naratif DILARANG; exact replay DILARANG (16 §13) |
| `cover` | Cover beku / freeze-frame / zoom-pan Ken Burns / painted last-frame | DILARANG untuk produksi baru (16 §18, 13 §3). Jalur cover di `blocking.py` masih ada tapi tidak boleh dipakai |

Aturan umum:

- Satu beat boleh memakai beberapa shot, satu shot boleh melintasi
  beat bila kontinuitas mendukung (13 §3). Source 10 detik bukan
  durasi editorial; gunakan in/out yang termotivasi.
- Setiap shot berdurasi 8 detik atau lebih tanpa perkembangan
  informasi visual masuk daftar review Maker QC (16 §13). Long take
  diperbolehkan bila punya action progression, emotional development,
  suspense, spatial information, atau deliberate dramatic hold.
- Repetisi artistik yang disengaja (flashback, visual callback,
  repetition sebagai motif, intentional dramatic hold) diperbolehkan
  dengan alasan kreatif yang jelas dan tercatat di manifest.
- Jendela hening total (1-2 detik, BGM/drone dimatikan) adalah
  intentional hold yang dicatat di `sound.yaml` (`mute_on_beats`)
  dan di `timeline.json` (`silence_windows`), lalu diverifikasi
  RMS < -60 dB di mix dan di file final (driver Jahitan:
  `SILENCE_RMS_DB = -60.0`, ramp 50 ms).

## 6. Final artifact identity

Satu episode final diidentifikasi oleh paket artefak berikut, diikat
SHA-256. QC terikat pada hash ini; file yang berubah hash-nya adalah
artefak yang berbeda dan butuh QC ulang.

| Artefak | One-shot (Jahitan) | Serial |
|---|---|---|
| Final MP4 | `output/<nama>.mp4` (1080x1920, 30 fps, -14 LUFS, TP <= -1,5 dBTP) | Per part + long, lokasi sama per part |
| Subtitle | `output/<nama>.srt` (+ sidecar report) | Per part + long |
| Source manifest | `references/templates/footage-manifest-template.md` terisi, satu baris per shot final | Sama, per part |
| Laporan QC | Technical QC + Maker Creative QC + Independent Creative QC (laporan terstruktur) | Sama, per part + long |
| Laporan assembly | `work/assembly_report.json` (durasi, kata, wpm, loudness, subtitle, SHA-256) + `verify_report.json` + `video_report.json` | Sama, per part |
| Contact sheet | `work/contact_sheet.png` (1 frame tiap 4 detik) + `frame_first.png` + `frame_last.png` | Sama, per part |

- SHA-256 final MP4 dicatat di `assembly_report.json` (`sha256`,
  via `pipeline/review.py` `file_hash`) dan di setiap laporan QC.
  Laporan QC yang tidak menyebut hash artefak yang dinilai dianggap
  tidak terikat dan tidak sah sebagai PASS.
- Artefak intermediate yang wajib tersimpan untuk audit: `work/`
  (`timeline.json`, `cues.json`, `whisper_report.json`,
  `seg_*.plan.json`, `seg_*.mp4`), `blocking.yaml`, `script.yaml`,
  `sound.yaml`.
- Nomor versi artefak: perubahan apa pun setelah QC (media, audio,
  subtitle, visual) menghasilkan hash baru dan membatalkan QC terkait.

## 7. Integrasi QC dan founder approval

Urutan gate mengikuti 16 §2. Tidak ada gate yang boleh dilewati lewat
jalur produksi alternatif; QC tidak boleh dilewati lewat driver lain.

| # | Gate | Siapa menandatangani | Bukti |
|---|---|---|---|
| 0 | Naskah dikunci | Founder (Sabil) ACC naskah | ACC tercatat + `script.yaml` |
| 1 | Visual feasibility review | Maker (verdict + daftar aksi sulit + alternatif) | Laporan feasibility (16 §9) |
| 2 | Continuity locks | Maker (lock record diisi dan disetujui) | `continuity-locks-template.md` terisi |
| 3 | Audio dan beat timing | Maker (WAV tervalidasi terhadap script, A07) | WAV + `timeline.json` |
| 4 | Storyboard / blocking + shot list | Maker | Shot list (16 §10) |
| 5 | Critical previews + maker self-review | Maker | Preview + self-review tercatat |
| 6 | Bulk generation + side-by-side gate | Maker (per klip: same person / same garment, ya/tidak + catatan) | Sidecar klip |
| 7 | Footage manifest | Maker (manifest lengkap 100% shot) | Manifest (§2) |
| 8 | Assembly + window validation | Maker (0 window di luar rentang tanpa catatan pengecualian) | `assembly_report.json` + manifest |
| 9 | Maker Creative QC (content-based) | Maker (laporan terstruktur, temuan + severity + timestamp + evidence) | `maker-creative-qc-template.md` terisi |
| 10a | Technical QC | Maker / technical reviewer (PASS/FAIL per check: geometri, durasi, loudness/TP, subtitle >=95%, freeze, replay) | Laporan Technical QC + hash artefak |
| 10b | Independent Creative QC | Independent reviewer, BUKAN maker episode itu (skor + verdict PASS / NEEDS_FIX + temuan) | Laporan Independent QC + hash artefak |
| 10c | Founder approval | Founder (Sabil): ACC publish, atau ACC WITH ACCEPTED LIMITATIONS, atau tolak | Keputusan tercatat + `founder_exception.json` bila ada exception |

Aturan penandatanganan:

- Maker tidak boleh memberi Independent Creative PASS atas karyanya
  sendiri. Maker PASS bukan verdict final; Maker QC yang PASS tetapi
  Independent NEEDS_FIX tercatat sebagai kegagalan Maker QC (16 §15).
- Publish butuh ketiganya: Technical PASS + Independent Creative PASS
  (atau founder exception tercatat) + ACC founder. Keputusan publish
  founder TIDAK mengubah verdict Independent QC menjadi PASS; verdict
  tetap tercatat apa adanya (preseden Jahitan: Independent 6,5
  NEEDS_FIX, founder APPROVED WITH ACCEPTED LIMITATIONS, tanpa revisi).
- Setiap laporan QC menyebut hash SHA-256 artefak yang dinilai.
  Laporan tanpa hash tidak mengikat artefak mana pun.
- **Otoritas penerimaan Creative (F-W2-04).** Yang menutup temuan hanya
  keputusan founder di `qc_decisions.json` atau founder exception scope
  `creative` (`finding_ids` + hash artefak cocok). `resolution: accepted`
  / `verdict: accepted` / `decision` yang ditulis di dalam QC record
  tidak pernah menutup temuan. `resolution: fixed` menutup temuan hanya
  lewat re-review baru yang tidak lagi mencantumkannya (atau keputusan
  founder). Founder acceptance tidak mengubah original QC verdict, tidak
  mengizinkan footage yang belum diperiksa, tidak mengabaikan platform
  technical incompatibility, dan tidak berlaku lintas artefak.
- **Segment plan integrity (F-W2-02).** Perubahan `seg_*.plan.json` setelah
  QC membatalkan approval lama: aggregate SHA-256 seluruh segment plan
  (`seg_plans_hash()`) terikat di binding gate (`seg_plans_sha256`) dan
  dicek ulang terhadap stored `oneshot_gate.json`. Periksa dengan
  `horror.py oneshot-gate --verify-only <work_dir> <output>`.
- **Exception fail closed (F-W2-01).** Exception yang butuh artifact
  binding tidak berlaku bila hash artefak tidak tersedia atau tidak cocok.
- Exception (durasi, window, creative) dicatat di
  `founder_exception.json` di folder episode (lihat §8 dan template
  `references/templates/founder-exception-template.json`). Verdict
  QC asli dan keputusan exception disimpan terpisah dan keduanya
  tetap terbaca; exception tidak menimpa verdict.

## 8. Larangan

- **Tidak ada driver ad-hoc per episode.** Driver one-shot adalah
  SATU pola bersama (kontrak ini + template konfigurasi
  `references/templates/oneshot-config-template.yaml`). Episode baru
  memakai pola yang sama dengan konfigurasi sendiri, bukan menyalin
  lalu mengubah driver per episode. Perubahan pada pola bersama butuh
  approval founder dan pengujian terhadap E2E serial ep01 sebelum
  dipakai (13 §10, 16 §17).
- **Driver tidak boleh melewati shared validation.** Jalur produksi
  apa pun (serial, one-shot, atau alat bantu lain) wajib melewati
  manifest (§2), window validation (§4), Maker QC content-based,
  Technical QC, Independent QC, dan founder approval (§7). Tidak ada
  jalan pintas assembly yang menghasilkan final tanpa gate ini.
- **Tidak ada jalur produksi ketiga.** Hanya `serial` dan `one-shot`
  yang didukung. Alat, script, atau workflow baru yang menghasilkan
  final video adalah jalur ketiga dan DILARANG sampai kontrak ini
  diubah dengan approval founder.
- **Tidak ada cover/filler.** Cover beku, freeze-frame padding,
  zoom-pan Ken Burns, painted last-frame, exact replay, dan
  unmotivated slow motion dilarang untuk produksi baru (§5, 16 §13).
- **Tidak ada klaim tanpa bukti.** Status dibedakan IMPLEMENTED /
  TESTED / PRODUCTION_VALIDATED (16 §1). Efektivitas kreatif tidak
  diklaim sebelum terbukti di produksi aktual. File exists bukan
  visually correct; technically valid bukan narratively appropriate.

## 9. Yang belum diverifikasi dari driver asli

Butir ini dicatat sebagai batas kontrak, bukan sebagai aturan:

- Arti kolom ke-6 dan ke-7 pada shot `seg_*.plan.json` (keduanya
  kosong di semua file Jahitan yang diperiksa) belum diverifikasi
  dari `pipeline/blocking.py`. Jangan diisi karangan.
- Jalur serial (plan per part, assembly long dari part) dirujuk ke
  14 dan 15; kontrak ini tidak menurunkan ulang detail serial dari
  driver one-shot.
- Template konfigurasi one-shot
  (`references/templates/oneshot-config-template.yaml`) adalah
  kontrak untuk driver reusable Wave 2. Loader-nya sudah ada
  (`load_oneshot_config()` di `pipeline/review.py`, F-W2-03) dan
  terbukti bekerja untuk episode berbeda lewat fixture sintetis
  (`tests/test_hardening.py`, TestFW203). Driver Jahitan saat ini
  masih hardcode path di badan script (ROOT, WORK, EP_DIR, CLIPS,
  WHISPER_BIN, NAME); migrasi driver ke template TIDAK dilakukan di
  final hardening (risiko regresi; bukan prerequisite produksi
  episode baru).
