# 04 — Lapisan suara

`stories/<slug>/sound_assets.yaml` memetakan nama aset → file sumber berlisensi — utamakan Pixabay (cocok via ID numerik di nama file, lisensi Pixabay, tanpa atribusi); jangan pakai aset CC BY-SA (mis. Wikimedia Commons CC BY-SA) karena mensyaratkan ShareAlike + atribusi. YouTube Audio Library, cocok via judul, hanya bila tidak ada di Pixabay.
```bash
python horror.py sound-import <slug> <ep> <folder-upload>   # → assets/sound/<nama>.mp3, laporkan yang belum ada
```
Pemrosesan khusus otomatis: ambience di-loop mulus, kentongan dipola 3-3, humming di-pitch −2 st + reverb + lowpass.

`episodes/epXX/sound.yaml` (nilai yang sudah disetujui untuk ep01):
```yaml
music: {file: bgm_dark_ambient, vol: -18, duck_under_voice: -5, fade_in: 3, fade_out: 4,
        mute_on_beats: [b009, b020, b070]}
ambience:  # rentang beat inklusif, crossfade 1,5 s
  - {file: amb_night_village, from: b001, to: b008, vol: -14}
sfx:
  b008: {file: sfx_hit_big, at: end, vol: -6}      # at: start | end | detik dari awal beat
```
**Wajib per episode** (sejak 29 Nov 2026): `sound.yaml` dengan music, ambience, dan **minimal 8 SFX** (ep01/ep02
±15: benda dilempar/jatuh, pintu, langkah, kertas, kentongan, senandung, hit di setiap cliffhanger part). Tanpa
`sound.yaml`, `build` menolak (dulu diam-diam render musik saja); `check` error kalau kurang atau file suaranya
tidak ada di `assets/sound`. Mulai dari `sound.yaml` episode sebelumnya, sesuaikan beat id-nya.

Suara yang belum ada di library dicari dulu dari sumber berlisensi — utamakan Pixabay; jangan pakai aset CC BY-SA — di-import lewat `sound-import` dan didaftar di `sound_assets.yaml` beserta lisensinya — jangan di-skip diam-diam. 'Do not invent' artinya jangan mengarang nama file/aset, bukan jangan mencari.

Aturan mix (otomatis di `build`):
- musik+ambience selalu ≥ 6 dB di bawah suara; beat yang melanggar dibatasi (dilaporkan di log, mis. "b013 −2.5")
- loudness akhir −14 LUFS, true peak ≤ −1.5 dBTP; intro/outro channel tidak kena musik cerita
- `review` mengukur jarak bed di jeda vs suara (target 12–26 dB)
Ubah level hanya atas permintaan user; laporkan level relatif suara sebelum/sesudah.
