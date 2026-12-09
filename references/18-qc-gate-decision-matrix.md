# 18 - QC Gate Decision Matrix (Wave 2, W2-02)

Matriks ini adalah satu-satunya sumber keputusan gate publish untuk kedua
mode produksi (serial dan one-shot). Gate dijalankan oleh `qc_gate()` untuk
serial (`horror.py qc-gate <story> <ep>`) dan oleh
`validate_oneshot_assembly()` untuk one-shot
(`horror.py oneshot-gate <work_dir> <output>`). Keduanya memakai aturan yang
sama; yang berbeda hanya sumber datanya (serial: `review_report.json` +
manifest render; one-shot: `timeline.json` + `seg_*.plan.json` + manifest +
record QC di work dir). Kontrak produksi bersama ada di
`references/17-production-contract.md`.

## 1. Prinsip

- Publish butuh **semua** baris di bawah ini lolos. Satu baris memblokir
  berarti publish DIBLOKIR, apa pun status baris lain.
- Technical dan Creative dinilai terpisah; Technical PASS tidak menyiratkan
  Creative PASS, dan sebaliknya.
- Keputusan founder adalah section gate tersendiri: ia **tidak mengubah**
  verdict QC asli. Technical/Creative yang NEEDS_FIX tetap NEEDS_FIX di
  laporan walau founder menyetujui publish dengan accepted limitations.
- **Otoritas keputusan (F-W2-04).** Yang menutup temuan hanya keputusan
  founder yang tercatat di `qc_decisions.json` (via `qc-decide`) atau
  founder exception scope `creative` (`finding_ids` + hash artefak cocok).
  `decision` / `decided_by` yang ditulis di dalam QC record, dan
  `resolution: accepted` / `verdict: accepted` di record, tidak pernah
  menutup temuan. `resolution: fixed` tidak menutup temuan sampai ada
  re-review baru yang tidak lagi mencantumkannya, atau keputusan founder.
- **Exception fail closed (F-W2-01).** Exception yang butuh artifact
  binding tidak berlaku bila hash artefak tidak tersedia atau tidak cocok.
- **Segment plan integrity (F-W2-02).** Perubahan `seg_*.plan.json` setelah
  QC membatalkan approval lama; aggregate SHA-256 plan terikat di binding
  gate (`seg_plans_sha256`).
- File exists atau review note exists **tidak pernah** menghasilkan PASS.
  Yang dihitung: record terstruktur yang terikat pada hash artifact saat
  ini, dengan reviewer tercatat dan verdict eksplisit.
- Market QC tidak memblokir publish; ia dijalankan setelah publish.

## 2. Matriks keputusan

| # | Input | Kondisi | Keputusan gate |
|---|---|---|---|
| 1 | Technical QC | `PASS`, semua temuan minor atau sudah diperbaiki | LOLOS (baris ini) |
| 2 | Technical QC | `PENDING_REVIEW` (ada temuan major yang belum diputuskan) | DIBLOKIR |
| 3 | Technical QC | `NEEDS_FIX` (ada temuan critical, atau major yang belum diperbaiki) | DIBLOKIR |
| 4 | Technical QC | Keputusan Sabil tercatat atas temuan Technical | **Tetap DIBLOKIR** (keputusan tidak pernah membuka blokir Technical; temuan hanya hilang bila diperbaiki lalu QC ulang) |
| 5 | Technical QC | Section tidak dijalankan / tidak ada report | DIBLOKIR (missing QC) |
| 6 | Technical QC | Status tersimpan invalid atau field `status`/`ran`/`findings` hilang | DIBLOKIR (laporan rusak/tamper, QC harus diulang) |
| 7 | Creative QC (Maker) | Record `qc_creative_maker.json` ada, verdict `PASS`, terikat pada hash output saat ini | LOLOS (baris ini) |
| 8 | Creative QC (Maker) | Record hilang, rusak, atau stale (terikat pada output lain) | DIBLOKIR |
| 9 | Creative QC (Maker) | Verdict `NEEDS_FIX` atau `PENDING_REVIEW` | DIBLOKIR |
| 10 | Creative QC (Independent) | Record `qc_creative_independent.json` ada, verdict `PASS`, reviewer bukan maker, terikat pada hash output saat ini | LOLOS (baris ini) |
| 11 | Creative QC (Independent) | Record hilang, rusak, atau stale | DIBLOKIR |
| 12 | Creative QC (Independent) | Verdict `NEEDS_FIX` atau `PENDING_REVIEW` | DIBLOKIR |
| 13 | Creative finding | Temuan `critical`/`major` dengan `resolution: open` di record yang valid | DIBLOKIR (status layer `PENDING_REVIEW`/`NEEDS_FIX`) |
| 14 | Creative finding | Temuan `critical`/`major` dengan keputusan founder tercatat di `qc_decisions.json` untuk temuan itu (BUKAN `decision` yang ditulis di dalam record) | LOLOS (baris ini) - keputusan membuka blokir Creative saja, bukan Technical |
| 15 | Creative finding | Temuan dengan `verdict: rejected` (temuan tidak benar menurut reviewer) | DIBLOKIR - verdict tidak mengubah status section (15 §1.3); temuan tetap dihitung sampai re-review baru tidak lagi mencantumkannya, atau keputusan founder menutupnya |
| 16 | Creative finding | Temuan dengan `resolution: accepted` + `verdict: accepted` di record saja, tanpa keputusan founder tercatat | DIBLOKIR - resolution/verdict di record tidak pernah meloloskan baris ini; hanya keputusan founder tercatat (qc_decisions.json, atau founder exception scope `creative` dengan `finding_ids` + hash artefak cocok) yang meloloskan (F-W2-04) |
| 17 | Founder decision | `founder_decision.json` hilang | DIBLOKIR (`PENDING_REVIEW` - publish butuh ACC founder tercatat) |
| 18 | Founder decision | `decision: REJECTED` | DIBLOKIR |
| 19 | Founder decision | `decision: APPROVED` atau `APPROVED_WITH_ACCEPTED_LIMITATIONS`, `applies_to` cocok dengan hash output saat ini | LOLOS (baris ini) |
| 20 | Founder decision | `applies_to` tidak cocok dengan hash output saat ini (stale) | DIBLOKIR (keputusan harus dicatat ulang pada artifact baru) |
| 21 | Founder decision | File rusak (bukan JSON valid / field wajib hilang) | DIBLOKIR |
| 22 | Founder exception (durasi) | Durasi di atas guideline tapi di bawah platform limit, exception scope `duration` tercatat, `applies_to` cocok | LOLOS (baris ini) - durasi dicatat `guideline_accepted`, original verdict tetap tercatat terpisah |
| 23 | Founder exception (durasi) | Durasi di atas guideline tanpa exception yang berlaku | DIBLOKIR (major) |
| 24 | Founder exception (durasi) | Durasi di atas platform limit, dengan exception apa pun | **Tetap DIBLOKIR** (critical - exception tidak bisa mengubah platform incompatibility menjadi PASS) |
| 25 | Founder exception (window) | Window di luar approved range, exception scope `window` **tanpa** `revalidation` tercatat | **Tetap DIBLOKIR** (exception bukan pengganti pemeriksaan footage, F-W1-04) |
| 26 | Founder exception (window) | Window di luar approved range, `revalidation` tercatat (approved range yang sudah diperiksa + reviewer) | LOLOS (baris ini) - setelah approved range di manifest diperbarui |
| 27 | Footage manifest | `footage_manifest.json` hilang | DIBLOKIR (major - manifest wajib sebelum assembly final) |
| 28 | Footage manifest | Manifest rusak / baris bukan object | DIBLOKIR (critical) |
| 29 | Footage manifest | Baris tanpa `approved_in`/`approved_out` (missing provenance) | DIBLOKIR (critical per baris) |
| 30 | Footage manifest | Assembly window di luar approved range | DIBLOKIR (critical per baris, status awal FAIL) |
| 31 | Footage manifest | Op tidak dikenal | DIBLOKIR (major per baris) |
| 32 | Footage manifest | Filler terdeteksi dari op: identical/reframed/punch-in/reverse replay, loop, freeze, cover tanpa justification | DIBLOKIR (critical/major per baris, lihat §3) |
| 33 | Footage manifest | Repetisi artistik yang disengaja **dengan** justification tercatat | LOLOS (baris ini) - bukan filler |
| 34 | Release integrity | Output final / SRT / manifest render berubah setelah QC (hash tidak cocok) | DIBLOKIR (binding tidak cocok, QC harus diulang) |
| 35 | Release integrity | File terikat QC (record Maker/Independent, founder decision/exception, footage manifest) berubah atau hilang setelah QC | DIBLOKIR (binding tidak cocok, QC harus diulang) |
| 36 | Release integrity | File baru muncul setelah QC tanpa terikat (mis. SRT muncul setelah QC) | DIBLOKIR (QC harus diulang) |
| 37 | Market QC | `NOT_EVALUATED` / `PENDING_REVIEW` / `NEEDS_FIX` | **Tidak memblokir** (dijalankan setelah publish; dicatat terpisah) |
| 38 | Creative finding | Temuan dengan `resolution: fixed` (diperbaiki, belum verifikasi ulang) | DIBLOKIR - status temuan tetap OPEN sampai re-review baru tidak lagi mencantumkannya, atau keputusan founder menutupnya; perbaikan tanpa verifikasi ulang tidak cukup (F-W2-04) |
| 39 | Creative finding | Founder exception scope `creative` dengan `finding_ids` terdaftar + `applies_to` hash artefak cocok | LOLOS (baris ini) - exception menutup temuan yang terdaftar saja; temuan lain tetap memblokir; original QC verdict tidak berubah (F-W2-04) |
| 40 | Creative finding | Founder exception scope `creative` tanpa `finding_ids`, atau hash artefak tidak cocok / tidak tersedia | DIBLOKIR - exception yang tidak terikat temuan + artefak tidak menutup apa pun (F-W2-01, F-W2-04) |
| 41 | Segment plan | `seg_*.plan.json` berubah setelah QC (aggregate SHA-256 tidak cocok dengan stored `oneshot_gate.json`) | DIBLOKIR - approval lama tidak berlaku; QC ulang / gate ulang atas plan baru (`horror.py oneshot-gate --verify-only` untuk memeriksa) (F-W2-02) |
| 42 | Exception | Exception butuh artifact binding, hash artefak tidak tersedia (None) | DIBLOKIR - `exception_covers()` fail closed: matching hash = eligible, missing/mismatched hash = BLOCK (F-W2-01) |

## 3. Filler: objective vs subjective

Deteksi di Wave 2 hanya memakai **operasi editing yang tercatat di
manifest** (objective): op `reverse`, `loop`, `freeze`, `cover` tanpa
justification; window + source + crop yang sama persis (identical replay);
window sama dengan crop berbeda (reframed replay); window tumpang tindih
dengan crop detail tanpa justification (punch-in replay). Tidak ada sistem
AI visual similarity di Wave 2.

Repetisi **semantik** (adegan terasa mengulang walau operasinya berbeda)
tetap dinilai manual di Maker QC content-based (16 §15) dan Independent QC.
Checklist 38 item Maker QC mencakup klaster itu; checklist coverage bukan
bukti deteksi otomatis (F-W1-05).

## 4. Status yang dipakai laporan

| Status | Arti | Memblokir |
|---|---|---|
| `PASS` | Semua cek lolos / temuan sudah diputuskan atau diperbaiki | Tidak |
| `PENDING_REVIEW` | Ada temuan major yang belum diputuskan, atau section belum dijalankan | Ya |
| `NEEDS_FIX` | Ada temuan critical, atau temuan major yang belum diperbaiki | Ya |
| `NOT_EVALUATED` | Market QC belum dijalankan (hanya untuk Market) | Tidak |

`IMPLEMENTED`, `TESTED`, dan `PRODUCTION_VALIDATED` adalah status
implementasi (bukan status QC): sebuah item bisa IMPLEMENTED + TESTED tanpa
PRODUCTION_VALIDATED sampai episode berikutnya tayang dan diaudit.

## 5. Cara membaca hasil gate

- `horror.py qc-gate` / `oneshot-gate` mencetak per-layer status, status
  founder, dan status binding, lalu daftar alasan bila diblokir.
- Alasan selalu menyebut **apa** yang memblokir dan **apa yang harus
  dilakukan** (perbaiki + QC ulang, catat keputusan, atau catat ulang
  keputusan pada artifact baru). Tidak ada alasan yang berbunyi "gagal"
  tanpa tindakan lanjut.
- `review_report.json` menyimpan `layers`, `founder`, `gate`, dan
  `binding` dalam satu file supaya audit bisa membaca keputusan gate tanpa
  menebak dari file lain.
