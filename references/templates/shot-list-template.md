# Shot List Template (Wave 1)

Episode: _______________  Story: _______________  Maker: _______________
Date: _______________  Status: draft / approved
Locks record: `continuity-locks-template.md` (isi dulu sebelum shot list)
Feasibility review: `visual-feasibility-review-template.md` (selesai sebelum audio lock)

Aturan: satu baris per shot final (bukan satu baris per beat). Satu beat boleh
dipecah jadi beberapa shot; satu shot boleh melintasi beat bila continuity
mendukung. Field `intent` WAJIB per shot (15 §2.9). Field dengan tanda *
adalah tambahan Wave 1 dari assessment Jahitan Terakhir.

## Per-shot fields

| Field | Isi |
|---|---|
| beat | ID beat dari `script.yaml` (mis. `b016`) |
| shot | ID shot (mis. `b03-1`, `b03-2`) |
| shot_type | `establishing` / `wide` / `medium` / `close-up` / `extreme-close-up` / `insert` / `over-the-shoulder` (15 §2.7) |
| eyeline | `camera` / `off-camera-left` / `off-camera-right` / `down` / `up` / `at-subject` / `away` (15 §2.8) |
| intent * | `establish` / `reveal` / `reaction` / `transition` / `suspense-hold` / `exposition` / `scare` / `callback` (15 §2.9). WAJIB. Shot tanpa intent adalah temuan Creative QC. |
| reveal_type / reveal_timing | Wajib bila ada reveal (15 §2.10) |
| camera_move | Satu treatment kamera/fokus konkret sesuai intent, termasuk static locked-off / hold |
| character_action | Aksi konkret bila ada; prop/environment shot boleh tanpa karakter; intentional hold dicatat |
| character_state * | Kondisi karakter di shot ini (emosi, postur, usia tampak) |
| wardrobe_state * | Wardrobe karakter di shot ini; rujuk lock record; perubahan antar shot dalam satu continuous scene harus punya alasan naratif tercatat |
| prop_state * | Prop yang tampil: nama, state, owner, location (15 §2.3); rantai lokasi objek kunci dilacak di tabel §3 |
| environment_state * | Lokasi, waktu cerita (15 §2.5), objek tetap yang tampil (ID dari lock record) |
| narrative_element * | Elemen narasi VO yang divisualkan shot ini (pecah per elemen, mis. b03: masuk, perhatikan, ukur, tunjuk saku, bayar, pergi) |
| required_visual_info * | Informasi visual yang HARUS terlihat di shot ini agar narasi dipahami |
| target_duration | Durasi editorial target (bukan durasi source 10 detik) |
| audio_sfx | SFX / ambience / music event di shot ini; jendela hening bila ada |
| inputs | Blocking still + hero-frame yang dipakai (file + reference ID) |
| image_input_record * | Image input generasi yang benar-benar dipakai per klip (hero-frame ID, blocking still, face-crop atau bukan) |
| negative_prompt | Anti-warping + negasi latar/teks yang relevan |
| transition | `cut` / `fade` / `dissolve` / `match-cut` / `implied` / `none` (15 §2.6) |
| approved_window * | Rentang source tervalidasi ("Pakai" dari PROGRESS.md), mis. `0-6 detik` |
| assembly_window * | Rentang yang benar-benar dipakai di assembly; harus di dalam approved window, atau ada catatan pengecualian |
| qc_verdict * | PASS / FAIL + catatan (diisi saat Maker QC) |

## Contoh worked (Jahitan Terakhir b03, sebagai contoh pemecahan elemen)

Beat b03 narasi punya 5 elemen: pelanggan masuk, Darman memperhatikan sosok,
pelanggan menyerahkan catatan ukuran, pelanggan menunjukkan posisi saku,
pelanggan membayar dan pergi. Di Jahitan, kelima elemen itu ditutup hampir
seluruhnya oleh visual transaksi uang (15,6 detik). Shot list Wave 1 memecahnya:

| shot | intent | narrative_element | required_visual_info |
|---|---|---|---|
| b03-1 | establish | pelanggan masuk toko | pintu terbuka, sosok masuk, Darman menoleh |
| b03-2 | reaction | Darman memperhatikan sosok | wajah Darman, sosok pelanggan dalam bayangan |
| b03-3 | exposition | pelanggan menyerahkan catatan ukuran | tangan menyerahkan catatan, Darman menerima |
| b03-4 | exposition | pelanggan menunjukkan posisi saku | jari menunjuk saku kebaya |
| b03-5 | transition | pelanggan membayar dan pergi | uang berpindah tangan, pelanggan keluar pintu |

## Coverage planning (slot panjang)

Isi SEBELUM generasi. Slot beat di atas 10 detik direncanakan coverage-nya di sini.

| beat | durasi audio (detik) | shot direncanakan | coverage distinct? | catatan |
|---|---|---|---|---|
| | | | ya / tidak (alasan) | |

Aturan: tidak ada mandatory second clip per beat di atas 10 detik (revisi
Jepeng). Keputusan coverage memakai planning ini. Punch-in hanya untuk detail
yang memang tidak ada di wide, bukan untuk mengisi durasi.

## Rantai objek kunci (ending continuity)

| objek | beat/shot | lokasi | aksi perpindahan | catatan |
|---|---|---|---|---|
| | | | | |

Aturan: setiap perpindahan objek harus punya aksi yang terlihat; bila objek
muncul di tempat baru tanpa aksi, FAIL (16 §12).

## Narrative evidence table

| bukti | beat/shot | penyebutan pertama (timestamp VO) | insert (timestamp visual) | terbaca? | catatan |
|---|---|---|---|---|---|
| | | | | ya / tidak | |

Aturan: bukti harus tampil pada saat narasi pertama kali menyebutnya.
Durasi insert 2 detik adalah guideline, bukan hard rule (16 §11).
