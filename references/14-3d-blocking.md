# 14 - 3D Blocking Production Mode (V3, P0-7)

Status: **FORMAT PRODUKSI TERKUNCI (Bil, 8 Des 2026; tool blocking diganti Three.js, Bil 24 Des 2026)**, 3D blocking (Three.js)
+ generator video Muse adalah satu-satunya mode produksi untuk episode dan
one-shot (13). V3 (Three-Layer QC, continuity manifest, Whisper word timing,
TTS integrity, loudness −14 ±1 LUFS, TP ≤ −1,5 dBTP) berlaku penuh.
**ComfyUI/Kaggle PENSIUN** dan tidak lagi dipakai di produksi. Mode serial
Flow-stills + Ken Burns (`references/02`, `references/05`) PENSIUN sebagai
jalur produksi (tetap terdokumentasi sebagai arsip; episode stills yang
sudah jadi, ep02/ep03/ep04, tetap seperti adanya, tidak diubah).

**Urutan produksi (Bil, 8 Des 2026): remake ep04 dulu (3D blocking +
generator Muse, V3), baru lanjut ke ep05 dengan format yang sama.**
Rencana stills ep05 (`stories/juru-kunci/episodes/ep05/flow_plan.yaml`)
SUPERSEDED, 0 gambar di-generate.

Dokumen ini dulu dokumen kerja C01 yang mendeskripsikan workflow 3D blocking
seperti yang dipraktikkan di remake Juru Kunci Ep. 1 (Des 2026). Integrasi kode
ke repo SUDAH mendarat di P0-8 (`pipeline/blocking.py` / subcommand
`horror.py blocking`, lihat §5); script assembly eksternal SUPERSEDED.
Perubahan workflow dicatat lewat decision log `IMPROVEMENT_PLAN.md` dengan
approval Sabil.

Sumber praktik: `~/workspace/juru-kunci-ep01-3d-blocking/` (bukan checkout repo):
6 file `.blend`, script `build_blocking*.py`, `shot-list.md`,
`part2-blocking.md` / `part3-blocking.md` / `part4-blocking.md`, `stills/`
(termasuk hero-frame), 208 klip, `assembly/assemble_ep01_remake.py`.
Bukti kerja: 58 klip final (Part 1: 17, Part 2: 16, Part 3: 13, Part 4: 12),
4 part + full 851,90 detik, I=-14,54 LUFS, TP=-1,32 dBTP.

Mode ini adalah SATU-SATUNYA mode produksi. Jangan mencampur mode lain
dalam satu episode tanpa keputusan Bil tercatat. Episode stills lama
(ep02/ep03/ep04) tetap seperti adanya; remake adalah jalur produksi aktif.

**Standar aktif 9 Des 2026:** `rules/cinematography.md` dan `rules/editorial-pacing.md` mengatur keputusan shot dan editing. Source 10 detik bukan durasi editorial. Ketentuan lama tentang fixed motion, fixed beat/clip, overflow cover dan cut mekanis tunduk pada standar tersebut. Deskripsi teknis di §5 tetap sebagai catatan kemampuan kode, bukan izin memakai fallback cover.

## 1. Alur kerja (8 langkah)

| # | Langkah | Yang terjadi | Keluarannya |
|---|---|---|---|
| 1 | Story / script | `script.yaml` episode dikunci; beat, hook, dan cliffhanger mengikuti `references/01` dan `references/10`. | `script.yaml` approved |
| 2 | Character / style lock | Character block `story.yaml` + style block verbatim ("Dark semi-realistic digital painting, muted colors, cinematic lighting.") + hero-frame per karakter (§3). | Character block, style block, hero-frame |
| 3 | Audio & beat timing | Visual feasibility, master references, spatial dan prop lock sebelum audio lock; TTS Gemini per beat; durasi TTS nyata menjadi dasar coverage (`pipeline/timeline.py`). Jangan memaksa tempo narasi agar sesuai aset pendek (A05). | WAV narasi + `timeline` |
| 4 | Storyboard / 3D blocking | Scene Three.js per lokasi (§2), kamera per beat, still render canvas 1080x1920. | `blocking.html`/`blocking.js` + `stills/<beat>.png` |
| 5 | Shot list & asset generation | Shot list fleksibel (§4); prove critical actions/payoff sebelum bulk generation; generate video dari blocking still + hero-frame dengan generator video Muse (maks 6 klip/ronde, klip bisu, native ~704x1248 24 fps 10,0 dtk, upscale lanczos ke 1080x1920); ukur motion; verifikasi frame t=1/5/9. | Klip 1080x1920 24 fps |
| 6 | Scene animation | Generator video Muse. Prompt gerak: concise state lock, aksi relevan, camera/focus treatment yang termotivasi (static sah), anti-warping. | Klip native + final |
| 7 | Assembly / sound | Rakit klip ke slot beat + mix suara + subtitle dari Whisper word timing (A06) + watermark + encode (§5). | Part vertikal + long vertikal + long 16:9 (§9) |
| 8 | Technical + Creative QC | QC tiga lapis (§B `IMPROVEMENT_PLAN.md`); verifikasi side-by-side, source dan final playback dengan audio dan visual-only sebelum maker acceptance; independent QC + ACC founder. | Report review, 0 NEEDS FIX |

## 2. Three.js blocking (aturan aktif, Bil 24 Des 2026)

**Keputusan Bil 24 Des 2026: 3D blocking dipatenkan memakai Three.js
untuk produksi berikutnya, menggantikan Blender.** Alasan: scene blocking
adalah kode ringan (puluhan KB), jalan di browser tanpa install, gampang
dikirim dan dibuka semua bot produksi (termasuk junior bot), dan fungsi
blocking hanya mengunci posisi karakter, angle, komposisi, dan gerakan
kamera sebelum generate, bukan render final. Blender tetap arsip praktik
lama (remake ep01, ep05) dan tidak lagi jadi syarat tahap blocking.
Prinsip blocking di bawah ini sama seperti praktik Blender sebelumnya,
hanya tool-nya yang diganti.

- **Satu scene per lokasi.** Lokasi yang berdekatan boleh jadi cluster
  dalam satu scene Three.js dengan offset sumbu X. Tiap lokasi baru butuh
  scene/cluster baru; satu scene tidak bisa dipakai untuk semua lokasi.
- **Kode scene adalah sumber scene.** File `blocking.html`/`blocking.js`
  membangun scene dari nol tiap dibuka dan rerunnable; still PNG adalah
  hasil render canvas, bukan sumber. Fix memakai edit kode yang terlacak,
  bukan edit manual still yang tidak terlacak.
- **Figur stand-in kapsul.** Tanpa wajah, tanpa jari. Tinggi mengikuti
  karakter (mis. Bayu ~1,75 m, Mbah Karto ~1,60 m membungkuk, warga
  ~1,65 m). Stand-in hanya menandai posisi, skala, dan arah pandang,
  bukan identitas.
- **Kamera per beat dirancang eksplisit.** Posisi, target, FOV, dan
  gerakan kamera per shot ditulis di kode/shot list, bukan kira-kira.
  Variasi shot size/angle/movement wajib; OTS bukan default; locked-off
  hanya bila perubahan karakter/environment cukup; hindari push-in
  berulang; zero re-show.
- **Still render canvas 1080x1920.** Render still vertikal dari canvas
  Three.js (screenshot/`toDataURL`) per beat, material sederhana dan
  terbaca. Tidak perlu GPU atau install aplikasi 3D.
- **Tidak ada label teks/nama di still mana pun.** Label di still akan
  ikut kegenerate ke video. Label hanya di file overview terpisah
  (`stills/overview_labeled.png`), bukan di still shot.
- **Still dicek sendiri sebelum generate.** Setiap still dilihat dan
  diperbaiki dulu (posisi figur, kamera menembus figur, framing terlalu
  dekat/jauh). Still yang rusak menghasilkan klip yang rusak; jangan
  mengandalkan generator untuk memperbaiki komposisi.
- **Paket blocking ringan.** Kode scene puluhan KB, library Three.js
  dari CDN atau bundel ~600 KB minified, still PNG 100-500 KB per shot.
  Total paket blocking one-shot di bawah 5 MB, dikirim satu ZIP.

Catatan arsip Blender (praktik lama, bukan syarat aktif): scene `.blend`
per lokasi, script `build_blocking*.py`, still Workbench 1080x1920,
kamera melihat sepanjang sumbu +Y/-Y (pelajaran roll ~45 derajat di
b013), Blender 4.5.0 di `~/workspace/tools/blender/`. File `.blend`
one-shot lama berukuran 1,1-4,8 MB per judul.

## 3. Hero-frame (metode referensi standar)

Hero-frame adalah satu frame dari klip yang sudah disetujui, dipakai sebagai
image input UTAMA untuk semua klip karakter itu berikutnya. Character sheet
TIDAK dipakai sebagai image input di mode ini (sheet hanya pembanding saat
verifikasi). Ini keputusan dari bukti, bukan preferensi: face-swap
(InsightFace) GAGAL - wajah meleleh dari profil menunduk; GFPGAN GAGAL -
hasil fotorealistik, bentrok dengan gaya lukisan, ada garis sambungan,
~1 jam 50 menit per klip. Jangan coba keduanya lagi apa adanya.

Hero-frame yang berlaku (di `stills/` folder kerja, bukan di repo):

| File | Sumber | Untuk |
|---|---|---|
| `hero_bayu.png` (734.011 B) | frame t=5 `clips/b010.mp4` | Semua klip Bayu |
| `hero_bayu_face.png` (660x1180) | crop wajah dari `hero_bayu.png` | Verifikasi close-up Bayu (bukan image input) |
| `hero_sekar.png` (378x672) | frame t=5 `clips/b016_native.mp4` | Semua klip Sekar |
| `hero_sekar_face.png` (320x560) | crop wajah dari `hero_sekar.png` | Verifikasi close-up Sekar (bukan image input) |
| `hero_mbahkarto.png` (440x700) | frame t=5 `clips/b030_native.mp4` | Semua klip Mbah Karto |

Aturan hero-frame (durable lessons, sudah terbukti):

- **Sheet hanya mengunci ciri umum; wajah spesifik digambar ulang per klip.**
  Character sheet sebagai image input saja TIDAK cukup untuk konsistensi
  wajah. Bukti: v1 sheet-only - b011 tampak 35-40 tahun, b013 45-50 tahun;
  v2 hero-frame - keduanya ~25 tahun, orang yang sama di semua frame cek.
- **Hero-frame menangis membawa emosinya.** Frame yang menangis dipakai
  sebagai input akan menghasilkan karakter menangis meski prompt bilang
  tidak. Pilih hero-frame netral. Hindari kata pemicu emosi ekstrem di
  prompt ("sad", "crying", "exhausted" tanpa penahan) - kata "sad" di b008
  memicu tangisan; "exhausted" di b013 menua-kan Bayu ~10 tahun.
- **Penahan umur dan rambut selalu dipakai.** Bayu: "Same young face,
  25 years old, thin mustache, lean face, tired eyes". Sekar: "Same young
  face, 19 years old" + "long straight black hair worn loose, not
  braided" (rambut dikepang di b018/b018d v1 karena tidak ada penahan).
- **Pakai hero-frame VERTIKAL untuk klip vertikal.** Semua character sheet
  berukuran 1376x768 LANDSCAPE; sheet sebagai image input menarik output
  jadi landscape (b016/b018d v1 native 1216x672). Solusi: hero-frame
  vertikal sebagai input utama, sheet tidak dipakai sama sekali.
- **Close-up ketat: pakai hero-frame utuh sebagai image input, bukan
  crop-wajah.** Konfigurasi input referensi yang didukung didokumentasikan
  di 16 §16. Latar hero-frame utuh bisa bocor dan mendominasi awal klip
  (b026 v1: 3-4 detik pertama di kantor karena latar hero_bayu bocor).
  Di remake ep01, b026 v2 lolos dengan crop hero ke wajah saja + negasi
  latar eksplisit ("no office, no interior, no meeting room, no bulletin
  board, no desk"). Namun di Jahitan, face-crop sebagai image input kedua
  gagal dua kali (b12c/b13: output 800x960 dan wajah salah). Hasil tidak
  konsisten antar workflow; karena itu face-crop BUKAN konfigurasi default
  yang didukung. Face-crop hanya dipakai sebagai referensi verifikasi visual
  (mata manusia). Bila latar hero-frame utuh bocor, pakai blocking still
  close-up sebagai start image + hero-frame utuh sebagai image input, dan
  verifikasi frame t=1/5/9.
- **Tangan generator default tua/keriput.** Periksa tangan di frame cek;
  jangan terima tangan keriput untuk karakter muda tanpa keputusan tercatat.
- **Hero-frame baru dibuat dari klip yang sudah disetujui.** Pilih frame
  yang wajahnya paling jelas, kepala utuh, tanpa teks/HP di frame
  (contoh: b010 t=5 dipilih karena t=1 hanya belakang kepala dan t=7/t=9
  ada layar HP). Bila karakter belum punya hero-frame, deskripsikan lewat
  teks character_block dulu, lalu ekstrak hero-frame dari klip pertamanya
  yang lolos (praktik Mbah Karto: b030 teks saja, lalu
  `hero_mbahkarto.png` dari frame t=5 b030).

## 4. Shot list (spesifikasi field)

Tidak ada file template shot-list di repo. Shot list hidup sebagai field per
beat di `script.yaml` + log kerja per episode (`shot-list.md` di folder
kerja). Field kanonik didefinisikan di `references/15-shared-schema.md`
§2.7-2.10; tabel ini adalah spesifikasi shot-list untuk mode blocking.

| Field | Wajib? | Nilai |
|---|---|---|
| `beat` | Ya | ID beat dari `script.yaml` (mis. `b016`) |
| `shot_type` | Opsional | `establishing` \| `wide` \| `medium` \| `close-up` \| `extreme-close-up` \| `insert` \| `over-the-shoulder` |
| `eyeline` | Opsional | `camera` \| `off-camera-left` \| `off-camera-right` \| `down` \| `up` \| `at-subject` \| `away` |
| `intent` | **Ya, per shot** | `establish` \| `reveal` \| `reaction` \| `transition` \| `suspense-hold` \| `exposition` \| `scare` \| `callback`. Shot tanpa intent adalah temuan Creative QC. `suspense-hold` adalah intent yang sah untuk intentional hold (A04). |
| `reveal_type` | Wajib bila ada reveal | `none` \| `turn-and-smile` \| `entrance` \| `object-reveal` \| `identity-reveal` \| `name-reveal` |
| `reveal_timing` | Wajib bila `reveal_type` bukan `none` | Posisi beat / timestamp saat reveal terjadi (mis. `reveal_timing: "b018 @ 01:02"`) |
| `camera_move` | Ya | Satu treatment kamera/fokus konkret sesuai intent, termasuk static locked-off / hold. |
| `character_action` | Ya | Aksi konkret bila ada; prop/environment shot boleh tanpa karakter, intentional hold dicatat. |
| `inputs` | Ya | Blocking still + hero-frame yang dipakai (mis. `stills/b016.png` + `hero_sekar.png`) |
| `negative_prompt` | Ya | Anti-warping + negasi latar/teks yang relevan (mis. "no text on screen", "no office") |

Aturan shot-list:

- **Coverage fleksibel:** satu beat dapat memakai beberapa shot; satu shot boleh melintasi beberapa beat jika continuity mendukung. Catat source in/out, final interval, intent, reveal cue dan transition di shot list/edit log existing. Jangan mengarang field config baru.
- **Prompt gerak bahasa Inggris:** ikuti `rules/motion-prompts.md` untuk concise FULL state lock, aksi relevan, kamera/fokus termotivasi dan anti-warping.
- **Jangan monoton:** gunakan shot scale, angle dan camera treatment sesuai intent; OTS bukan default. Framing ulang sah untuk callback/perbandingan yang disengaja.
- **Beat cermin harus terbaca sebagai CERMIN (Bil, 8 Des 2026).** Kaca reflektif dengan pantulan di
  dalamnya, punggung/bahu tokoh di foreground, bukan foto berbingkai di dinding (Foto Keluarga b12).
- **Aksi dan ekspresi karakter harus cocok dengan narasi dan nyambung dengan klip sebelumnya
  (Bil, 8 Des 2026).** Saat sosok berdiri di belakang tokoh, tokoh harus kelihatan takut (bahu tegang, mata
  membelalak, flinch); pelukan/pegangan dari sosok harus nyambung posisi dan arah gerakannya dengan akhir
  klip beat sebelumnya (Foto Keluarga).
- **Reveal (C03): kamera tidak membocorkan informasi sebelum dramatic
  beat.** Contoh kerja: Sumirah dishot dari belakang sampai menoleh dan
  senyum (`reveal_type: turn-and-smile`); jangan orbit memperlihatkan
  wajah sebelum menoleh. Final Part 1 remake sudah mengeksekusi reveal
  ini (dipuji Agoy) - C03 adalah lock-in, bukan perbaikan.
- **Generator mengarang teks di layar meski prompt bilang "No text".**
  Kasus terbukti: "Ibu Sari" di layar HP b010 v1, "Jakarta" di b010 v2,
  "00:07" merah di b001. Untuk shot layar HP, pertimbangkan framing layar
  tidak terbaca / HP menghadap menjauh, atau terima teks kecil yang bukan
  nama orang hanya dengan keputusan Bil tercatat. Jangan pernah mengklaim
  "no text" tanpa memeriksa frame.
- **Ukur motion, jangan kira-kira.** Frame-diff central region, sampling
  0,5 detik; ambang stills ~10 gray/detik (pengalaman praktik: klip nyata
  8,5-55,2 gray/detik). Klip di bawah ambang adalah still, bukan animasi.
- **Verifikasi frame t=1/5/9 sebelum acceptance.** Bandingkan side-by-side
  dengan hero-frame/sheet untuk wajah, kostum, dan gaya. Klaim konsistensi
  wajah hanya dari character sheet saja tidak sah - buktikan per frame.

## 5. Assembly (repo, P0-8 — script eksternal SUPERSEDED)

Sejak P0-8 (Des 2026), assembly blocking tinggal di repo:
**`pipeline/blocking.py`** + subcommand **`horror.py blocking <story> <ep>
--part N|all|full`**, konfigurasi di **`<episode>/blocking.yaml`**
(`clips_dir`, `stills_dir`, `work_dir`, `mix`, `clips: {beat: file}`).
Script eksternal `assembly/assemble_ep01_remake.py` (439 baris) di folder
kerja **SUPERSEDED** dan tidak lagi dipakai — jangan jalankan, jangan
divergensikan darinya; ia hanya arsip reference implementation. Media tetap
di luar repo (§6); output acceptance run tinggal di `work_dir` (untuk ep01:
`assembly/work/acceptance/`), BUKAN menimpa file final yang sudah ada
(`assembly/out/ep01_remake_part*.mp4` + full tidak disentuh). Long 16:9
adalah varian dari long vertikal (`--part full16x9`, §9): segmen yang sama
di-pillarbox, selebihnya jalur yang sama.

Perbedaan perilaku vs script eksternal (keduanya cacat lama yang sudah
diungkapkan ke Bil, kini diperbaiki di repo):

- **Tidak ada freeze `tpad`.** Kode legacy dapat mengisi overflow dengan Ken Burns cover dari still/frame terakhir; lihat riwayat C01 dan fix 7a06f8c. **Fallback ini DILARANG untuk produksi baru** (Bil, 8 Des 2026). Rencanakan cukup motion footage, pilih trim/in/out dan pecahan shot sesuai intent, verifikasi nol cover. Split-only, arbitrary offsets, cross-beat coverage dan transisi fleksibel tidak diasumsikan sudah diimplementasi; gunakan workflow existing yang teruji atau selesaikan blocker secara minimal. Jangan memotong narasi, loop, freeze atau stretch agar muat.
- **Tidak ada replay klip identik.** Beat reuse memakai klip sumber dengan
  transform `crop` dari `script.yaml` (wide = full frame + jendela waktu
  akhir; closeup_face = jendela 9:16 atas 675x1200; detail = jendela tengah
  540x960) — sumbernya sendiri memakai jendela awal. Kalau slot reuse
  menutupi seluruh klip (jendela akhir mulai di 0 — frame yang sama dengan
  awal head sumber), crop wide yang tertulis diubah jadi close-up
  (`wide->closeup_face`, tercatat di note shot): b035, b058, b068. Rencana
  shot menolak dua beat dengan shot yang sama persis, dan `check_replay`
  memverifikasi pasangan berbagi-klip pada segmen hasil render
  (frame-hash): FAIL kalau seluruh rentang sama persis ATAU kalau ada run
  >= 4 detik gambar identik berurutan (run-2 lolos karena ekor cover-nya
  beda meski 10 detik awalnya verbatim sama).
- **Segmen seragam (warna + SAR).** Shot dirender per shot lalu digabung
  jadi segmen; gabung HARUS re-encode lewat concat filter + normalisasi
  warna `colorspace=iall=bt601-6-625:all=bt601-6-625:range=tv` dan
  `setsar=1` — BUKAN stream-copy. Trim klip itu tv limited-range,
  cover Ken Burns itu pc full-range (bt470bg) dari still JPEG, dan klip
  sumber membawa SAR frame 1935:1936. Stream-copy mempertahankan
  campuran itu di dalam satu file segmen; graph filter join lalu
  reconfigure di tengah jalan dan membuang frame (run 3: join berhenti di
  16,73 detik dari 193,33 detik; run 4: concat menolak SAR campuran).
  Normalisasi membuat tiap frame segmen seragam tv/bt470bg + SAR 1:1
  (frame tv tidak berubah nilainya, diff ~0,2; frame pc di-rescale ke tv,
  diff ~11 — sesuai yang dimaksud). Cache segmen berversi (v3); ubah
  normalisasi = naikkan versi supaya segmen lama di-build ulang.

Catatan implementasi lama: crossfade 0,5 detik antar segmen (bukan kewajiban kreatif; pilih hard cut atau transisi lain yang didukung dan tervalidasi sesuai intent);
subtitle dari measured Whisper word timing (A06, via `cues_report` P0-2,
bukan `whisper_cues` script eksternal); mix 34 track di -14 LUFS
(`part_audio` + `fix_true_peak`, P0-3); hook h02/h03/h04 di-voicing ulang
karena audio aslinya hilang; segment cache berbasis (rencana shot +
durasi) sehingga build bisa dilanjutkan setelah VM restart.

**Bukti acceptance run (P0-8, run 6 — 7 Des 2026 ~23:00 WIB, GREEN):**
Part 1 dirakit end-to-end dari fixture yang sudah ada (22 beat, 193,33
detik) + verifikasi freeze (frame-diff padat, ambang still-run 2 detik —
bukan ambang lama >= 5 detik), replay (frame-hash pasangan berbagi-klip),
subtitle (timed % + fallback), dan loudness file final. Hasil terukur:
`ep01_blocking_part1.mp4` 193,33 dtk, 305 kata, 94,7 wpm, 85,8 MB,
1080x1920 30 fps, video 5800 frame; loudness I -13,9 LUFS, TP -1,9 dBTP,
LRA 7,3 (cek independen ffmpeg loudnorm: -13,93 / -1,91 / 7,10);
subtitle 63 cue, 100% Whisper-timed, 0 fallback; freeze segmen 87 dicek,
max still-run 1,5 dtk; freeze file final 387 sampel, max run 0,5 dtk
(2 run intentional di black/card beat dimaafkan: b004, b009); replay 35
pasangan, 0 identik (max run 3 dtk, di bawah ambang 4 dtk). Ketujuh cek
`verify_piece` PASS, termasuk `video_frames_complete` — durasi dibaca
dari VIDEO stream, bukan container (run 3 lolos palsu karena container
193,33 dtk berisi video 16,73 dtk). Laporan:
`assembly/work/acceptance/acceptance_report.json`. File run 3 yang cacat
diawetkan sebagai `assembly/work/acceptance/defective_part1_run3.mp4`
(kontrol regresi test `verify_piece`).
Kontrol regresi: segmen lama `seg_b026b.mp4` (freeze `tpad` ~13 detik) dan
pasangan lama `seg_b018.mp4` vs `seg_b018c.mp4` (replay identik) HARUS
tertangkap detektor — keduanya diuji di `tests/test_blocking.py`.

## 6. Media tinggal di luar repo

- File `.blend`, build script, still, hero-frame, dan klip tinggal di
  folder kerja `~/workspace/juru-kunci-ep01-3d-blocking/` (dan Drive),
  direferensikan lewat path, JANGAN diimpor ke repo. Media besar bukan
  konten repo; jangan commit rahasia, token, atau file media besar yang
  tidak dibutuhkan.
- Folder Drive: klip `1e5C_FloFjrXDPm6YsTQMS6WgPFhA967L` (subfolder per
  part), hasil rakitan `1v2lq-3eycFNTXmt6JtWMBQenPN7fLBt9`.
- Eksperimen yang gagal tidak diimpor: folder `faceswap/` (InsightFace
  meleleh, GFPGAN bentrok gaya) tinggal di folder kerja sebagai arsip.

## 7. Peta file (folder kerja)

| File | Isi |
|---|---|
| `blocking_cold_open.blend`, `blocking_part1.blend`, `blocking_part1_remainder.blend`, `blocking_part2.blend`, `blocking_part3.blend`, `blocking_part4.blend` | Scene blocking per part/lokasi |
| `build_blocking*.py`, `fix*.py`, `render_b003_v2.py` | Script bpy build/fix (sumber scene) |
| `stills/<beat>.png` | Still Workbench 1080x1920 per beat |
| `stills/hero_*.png` | Hero-frame (§3) |
| `stills/overview_labeled.png` | Wide shot berlabel (bukan still shot) |
| `clips/<beat>.mp4`, `clips/*_native.mp4` | Klip final 1080x1920 + native 704x1248 |
| `assembly/assemble_ep01_remake.py` | Script rakitan eksternal (§5) |
| `shot-list.md` | Log kerja per shot + verifikasi (bukan template) |
| `part2-blocking.md`, `part3-blocking.md`, `part4-blocking.md` | Log blocking per part |
| `check_clip.py`, `frames_check/` | Tool cek motion/frame klip |

## 8. Bukan ruang lingkup dokumen ini

- Integrasi kode blocking ke repo (P0-8).
- Mode serial Flow-stills + Ken Burns (`references/02`, `references/05`), PENSIUN
  sebagai jalur produksi (format lock, Bil 8 Des 2026); dokumennya tetap sebagai arsip.
- Automated face-consistency scoring atau lip-sync otomatis - tidak ada
  tool-nya; hero-frame + verifikasi manusia adalah metode terbukti (P2-2).
- Perbaikan video test (Kopi Pahit Pos Ronda, Juru Kunci Ep. 1 Remake) -
  dilarang founder decision; keduanya hanya regression case.

## 9. Long 16:9 (keputusan Bil, 8 Des 2026 ~17:10 WIB)

**Keputusan: long remake dibuat 16:9 (1920x1080, 30 fps), dari klip 9:16 yang
sama.** Treatment default: **blurred pillarbox**, frame 9:16 di tengah
(608x1080), sisi kiri-kanan diisi salinan frame yang sama yang di-blur
(`gblur` sigma 40) dan digelapkan (brightness -0,18, saturasi 0,9).
Alasan: frame vertikal utuh dipertahankan, termasuk headroom dan kaki yang
sudah dikomposisi blocking; tidak ada yang terpotong. **Center-crop DITOLAK
sebagai default:** crop 16:9 dari frame 1080x1920 hanya memakai strip tengah
1080x608, kepala dan kaki karakter terpotong, framing blocking rusak.

Implementasi: `pipeline/blocking.py` (`build_piece_16x9`, `to_16x9`,
`--part full16x9`); timeline, mix, subtitle Whisper-timed, dan rantai
loudness SAMA dengan long vertikal, hanya tahap video yang beda (segmen
di-pillarbox dulu, lalu join crossfade yang sama). **BIL'S CONSTRAINT
(8 Des 2026 ~17:15 WIB): visual vertikal dan long harus IDENTIK (klip yang
sama).** Pillarbox memenuhi ini, frame yang sama persis, hanya diberi isi
samping yang di-blur; center-crop akan melanggarnya karena memotong frame.
ASS 16:9 memakai font
yang sama dengan vertikal (chunker mengukur baris pada ukuran itu), hanya
kanvas dan margin yang berubah (PlayRes 1920x1080, MarginV 120).
Watermark landscape (pojok kanan bawah, `channel.py`). Bukti: sampel cold
open ep01 (b001-b008) di `~/workspace/ai-circle/e2e-f8/ep01_remake_16x9_sample.mp4`,
checkpoint `~/workspace/ai-circle/p0-progress/ep04-16x9-assembly.md`.

**Klarifikasi urutan (Bil, 8 Des 2026): TIDAK ada aturan V3 yang mengharuskan
long dibuat dulu dalam produksi.** Urutan produksi fleksibel; praktik remake
ep01 (instruksi Bil): part vertikal dulu, review per part, baru full/long.
Untuk mode blocking: **produksi = part vertikal dulu (review per part), baru
long 16:9.** Urutan publish mengikuti 07 (keputusan Bil, 8 Des 2026 ~17:44 WIB, pola lama
22 Nov 2026 dipulihkan): video panjang dulu Senin 18:00, baru part menyusul (Part 1 teaser
Senin sebelum 18:00, Part 2-4 Selasa-Kamis). Jadwal 28 Nov 2026 (part Senin-Kamis 19:00,
long Minggu 19:00) sudah digantikan. Long tetap wajib punya
cold open + adegan/epilog eksklusif (`long_only: true`, 07): beat-beat itu
bagian dari script dan ikut di-blocking/di-generate seperti beat lain,
bukan ditempel belakangan.
