# Footage Manifest Template (Wave 1)

Episode: _______________  Story: _______________  Maker: _______________
Date: _______________  Status: draft / approved
Wajib lengkap 100% shot SEBELUM assembly final (16 §14). Kolom source video,
in/out, transform, dan target duration diambil dari `seg_*.plan.json` dan
`blocking.yaml` yang sudah ada; isi manual hanya kolom naratif (fungsi,
alasan reuse, pengecualian).

## Manifest (satu baris per shot final)

| Kolom | Isi |
|---|---|
| beat ID | ID beat dari `script.yaml` |
| shot ID | ID shot dari shot list |
| timestamp final | Timestamp di video final (mm:ss) |
| source image ID | Blocking still yang dipakai (file) |
| source video ID | File klip sumber (mis. `media-generation-b01-0-....mp4`) |
| reference IDs | Hero-frame ID + style reference ID yang dipakai |
| source duration | Durasi klip sumber (detik) |
| approved source in/out | Rentang "Pakai" tervalidasi (mis. `0-6 detik`) |
| actual assembly in/out | Rentang yang benar-benar dipakai di assembly |
| editing operation | `none` / `trim` / `crop` / `punch-in detail` / `speed` / lain (jelaskan) |
| playback speed | 1.0 (atau nilai lain + alasan) |
| reuse status | `unique` / `reused` (sumber sama dipakai di shot lain) / `re-show` |
| narrative function | Fungsi shot ini (new information / action progression / emotional development / narrative evidence / spatial information / perspective change / suspense escalation / setup / payoff / intentional dramatic hold) |
| reason for reuse | Wajib diisi bila reuse status bukan `unique` |

## Window validation

| Shot | Approved window | Assembly window | Di dalam? | Pengecualian (bila di luar) |
|---|---|---|---|---|
| | | | ya / tidak | |

Aturan: assembly TIDAK boleh memakai footage di luar approved source window
tanpa review dan validasi ulang terhadap rentang tersebut. Founder exception
bukan pengganti validasi footage yang belum diperiksa.

## Exception records

| Shot | Jenis pengecualian | Alasan | Disetujui oleh | Tanggal |
|---|---|---|---|---|
| | window / reuse / durasi | | | |

## Reuse summary (diisi setelah assembly)

| Metrik | Nilai |
|---|---|
| Total source seconds (generated) | |
| Validated usable seconds | |
| Rejected seconds | |
| Unique source seconds actually used | |
| Re-show seconds | |
| Final timeline seconds | |
| Transition and title duration | |

Catatan: unique source duration + replay duration tidak otomatis sama dengan
final runtime. Jelaskan basis perhitungan dan editing operations di sini.
Jangan menyimpulkan seluruh unused footage adalah pemborosan; sebagian
trimming adalah editing normal.
