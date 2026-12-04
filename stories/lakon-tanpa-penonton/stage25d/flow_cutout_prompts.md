# Flow Asset Kit (Opsi 2b: Hybrid Cutout Layering 2.5D) - Lakon Tanpa Penonton

Total hanya **17 gambar Google Flow** (6 background 16:9 + 11 cutout di latar putih polos).
Lebih hemat kuota daripada 24 scene penuh, wajah/jaket tokoh 100% konsisten antar beat, dan tiap layer bisa gerak independen di panggung 2.5D (parallax, kabut lewat di belakang/depan tokoh & menembus lubang *tatah*, siluet wayang bergerak di balik layar kelir, bayangan merunduk di belakang bahu, dan freeze 1,5 detik hening total).

Simpan hasil download ke:
- Background plates: `stories/lakon-tanpa-penonton/stage25d/raw/bg/`
- Cutout mentah (latar putih polos): `stories/lakon-tanpa-penonton/stage25d/raw/cutouts/`

Lalu jalankan extractor transparan:
```bash
python3 stories/lakon-tanpa-penonton/stage25d/cutout.py
```
Hasil PNG transparan (termasuk lubang ukiran *tatah* yang tembus cahaya/kabut) otomatis masuk ke `stories/lakon-tanpa-penonton/stage25d/layers/`.

---

## Bagian A - 6 Background Plates (Rasio 16:9, TANPA tokoh, TANPA wayang di kelir)

### 1. `bg_makam_kabut.png` (dipakai di: b001, b005, b021)
```text
Wide layered shadow-theater establishing background of a misty Javanese village field bordering an old graveyard at dead midnight; weathered stone kijing graves and small stone nisan markers in the midground, dark moss-green banyan trees and bamboo silhouettes framing the left and right edges, bare damp charcoal earth in the center, pale desaturated full moon behind lacy clouds, no people, no figures. Main subject centered in the middle third of the frame, important details away from the left and right edges, atmospheric empty space on both sides, headroom above. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic, intricate lacy light-perforated leather cutouts and hand-painted muted leather textures. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, dark moss-green foliage, pale desaturated moonlight glow, no warm orange light. Flat layered shadow-theater depth with eerie mist. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame. Rural Central Java folk-horror setting, no European elements, no readable text.
```

### 2. `bg_pendopo_desa.png` (dipakai di: b002)
```text
Medium-wide layered Wayang Kulit background of a dark empty traditional Javanese wooden pendopo pavilion and silent village houses in cold slate-blue midnight fog; ornate perforated carved joglo roof silhouettes centered in the middle third, dark moss-green bamboo foliage flanking left and right edges, all windows pitch dark, completely empty and deserted, no people. Main subject centered in the middle third of the frame, important details away from the left and right edges, atmospheric empty space on both sides, headroom above. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic, intricate lacy light-perforated leather cutouts and hand-painted muted leather textures. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, dark moss-green foliage, pale desaturated moonlight glow, no warm orange light. Flat layered shadow-theater depth with eerie mist. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame. Rural Central Java folk-horror setting, no European elements, no readable text.
```

### 3. `bg_dalam_rumah.png` (dipakai di: b003, b004)
```text
Medium interior background of a dark traditional Javanese wooden village house at midnight; carved wooden lattice window centered in the middle third with pale desaturated cold slate-blue moonlight streaming inward through the perforated lattice, shadowy timber wall planks flanking both sides, completely empty room, no people. Main subject centered in the middle third of the frame, important details away from the left and right edges, atmospheric empty space on both sides, headroom above. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic, intricate lacy light-perforated leather cutouts and hand-painted muted leather textures. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, dark moss-green foliage, pale desaturated moonlight glow, no warm orange light. Flat layered shadow-theater depth with eerie mist. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame. Rural Central Java folk-horror setting, no European elements, no readable text.
```

### 4. `bg_lapangan_kelir_jauh.png` (dipakai di: b006, b007, b008, b009, b010, b011, b012, b014)
```text
Wide dramatic shadow-theater background of a dark misty Javanese graveyard field at midnight; centered in the middle third stands a taut blank white linen kelir screen glowing softly with eerie cold pale slate-blue backlight suspended alone in midnight fog, completely BLANK screen with zero shadows or silhouettes on the cloth yet, giant dark moss-green banyan silhouettes flanking left and right edges, damp charcoal earth below, no people. Main subject centered in the middle third of the frame, important details away from the left and right edges, atmospheric empty space on both sides, headroom above. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic, intricate lacy light-perforated leather cutouts and hand-painted muted leather textures. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, dark moss-green foliage, pale desaturated moonlight glow, no warm orange light. Flat layered shadow-theater depth with eerie mist. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame. Rural Central Java folk-horror setting, no European elements, no readable text.
```

### 5. `bg_kelir_dekat.png` (dipakai di: b015, b016, b017, b019, b020)
```text
Close-up texture background of a stretched blank translucent white linen kelir cloth backlit with cold pale desaturated slate-blue moonlight glow in the center fading softly into deep charcoal vignette at the edges; subtle woven linen grain and eerie cold atmospheric haze, completely BLANK screen with NO figures and NO shadows on the cloth yet. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, pale desaturated moonlight glow, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame, no readable text.
```

### 6. `bg_pagi_kosong.png` (dipakai di: b022, b023, b024)
```text
Wide layered Wayang Kulit establishing background in pale desaturated cold early morning mist; an empty barren damp dirt field with untouched dark moss-green grass beside weathered Javanese stone kijing graves and dark banyan trees on both flanks, cold grey-blue overcast dawn sky, completely empty field with no screen, no crowd, no people. Main subject centered in the middle third of the frame, important details away from the left and right edges, atmospheric empty space on both sides, headroom above. Authentic Javanese Wayang Kulit carved buffalo-leather shadow puppetry (tatah sungging) horror aesthetic, intricate lacy light-perforated leather cutouts and hand-painted muted leather textures. Exact cold midnight folk-horror color palette: deep charcoal shadows, cold slate-blue night mist, dark moss-green foliage, pale desaturated moonlight glow, no warm orange light. Flat layered shadow-theater depth with eerie mist. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame. Rural Central Java folk-horror setting, no European elements, no readable text.
```

---

## Bagian B - 11 Cutout Layers (Rasio 1:1 atau 9:16, LATAR PUTIH POLOS `#FFFFFF`)

> **Kenapa latar putih polos?** Supaya `cutout.py` bisa otomatis melubangi background luar **sekaligus semua lubang ukiran *tatah* kecil-kecil** di dalam tokoh kulit kerbau jadi transparan murni. Saat dipasang di atas background berkabut/kelir, kabut bergerak dan cahaya bulan dingin bakal beneran tembus lewat lubang ukirannya.

### 7. `char_bagas_side.png` (dipakai di: b003, b004, b009, b010) - mode `all`
```text
Single isolated character asset centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A slender Javanese young man rendered as a flat carved buffalo-leather Wayang Kulit figure (tatah sungging) standing in three-quarter side profile, intricate lacy light-perforated leather cutouts along the clothing folds, angular side-profile jawline, short dark hair, tense closed-mouth expression, wearing a dark charcoal-grey hooded canvas jacket with a clearly visible jagged tear cut out on the left sleeve, dark trousers, hand-painted muted charcoal and cold slate-blue leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 8. `char_bagas_back.png` (dipakai di: b005, b021) - mode `all`
```text
Single isolated character asset centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A slender Javanese young man rendered as a flat carved buffalo-leather Wayang Kulit figure (tatah sungging) seen from behind in mid-stride walking/running posture, intricate lacy light-perforated leather cutouts, wearing a dark charcoal-grey hooded canvas jacket with a distinct jagged tear on the left sleeve and dark trousers, muted charcoal and cold slate-blue hand-painted leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 9. `char_bagas_shock.png` (dipakai di: b012, b018) - mode `all`
```text
Single isolated waist-up character asset centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A slender Javanese young man rendered as a flat carved buffalo-leather Wayang Kulit figure (tatah sungging) turning his head sharply in tense shock, wide alert eyes, tightly closed mouth, short dark hair, wearing a dark charcoal-grey hooded canvas jacket with intricate lacy perforated leather cutouts and muted charcoal and cold slate-blue hand-painted leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 10. `char_bagas_crouch.png` (dipakai di: b023) - mode `all`
```text
Single isolated character asset centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A slender Javanese young man rendered as a flat carved buffalo-leather Wayang Kulit figure (tatah sungging) crouching down in side profile looking intently toward the ground in front of his knees, wearing a dark charcoal-grey hooded canvas jacket with a jagged tear on the left sleeve and dark trousers, intricate lacy perforated leather cutouts, muted charcoal and cold slate-blue hand-painted leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 11. `char_bapak_side.png` (dipakai di: b009, b010, b011, b012) - mode `all`
```text
Single isolated character asset centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A gaunt middle-aged Javanese village man rendered as a flat carved buffalo-leather Wayang Kulit figure (tatah sungging) sitting cross-legged in rigid side profile, wearing a black peci cap, faded dark moss-green batik shirt with intricate lacy light-perforated cutouts, and dark checkered sarong, gaunt etched cheek lines, hollow wide-open unblinking carved eye piercing cleanly through to the white background, muted charcoal and moss-green hand-painted leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 12. `char_bapak_closeup.png` (dipakai di: b013 - momen 1,5 detik hening total!) - mode `all`
```text
Single isolated close-up head-and-shoulders bust centered with white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. Extreme detailed carved buffalo-leather Wayang Kulit face (tatah sungging) of a gaunt middle-aged Javanese village man wearing a black peci in eerie three-quarter profile, deeply etched leather wrinkles, wide-open unblinking hollow perforated eyes cleanly cut through to white so pale backlight can shine inside the pupils, closed rigid mouth, muted charcoal-grey and cold slate-blue hand-painted leather textures, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 13. `sil_wayang_bagas.png` (dipakai di: b015, b016, b017, b019 - proyeksi siluet di layar kelir) - mode `all`
```text
Single isolated flat shadow-puppet silhouette centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. A stark deep charcoal-black carved buffalo-leather Wayang Kulit silhouette of a slender young man standing upright wearing a modern hooded jacket with raised hood collar and a prominent jagged torn gap cleanly perforated through the left sleeve so pure white light shines through the tear, delicate traditional tatah sungging lacy filigree cutouts along the torso and hem, floating completely unsupported. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 14. `sil_bayangan_dalang.png` (dipakai di: b018 merunduk di belakang bahu, b019-b020 di balik kelir) - mode `all`
```text
Single isolated towering shadow figure centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist, no ground shadow. An ominous elongated gaunt Javanese Wayang Kulit carved buffalo-leather shadow entity stooping slightly forward, deep charcoal-black silhouette packed with haunting intricate lacy tatah sungging filigree cutouts, elongated thin arms hanging eerily downward, two stark hollow perforated eye cutouts letting pure white shine through, floating completely unsupported, cold desaturated charcoal tones, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 15. `crowd_warga_siluet.png` (rasio 16:9, dipakai di: b008, b009, b014, b015) - mode `all`
```text
Wide horizontal silhouette strip positioned along the lower half against a completely flat solid pure white #FFFFFF upper background, no scenery, no mist, no sky. A dense motionless row of Javanese village spectators seen from behind sitting cross-legged side by side wearing black peci caps and traditional cloth, rendered as stark deep charcoal-black carved buffalo-leather Wayang Kulit silhouettes with delicate lacy perforated edges, completely still and rigid, no warm orange light. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO puppeteer hands, NO stage frame.
```

### 16. `prop_dupa_tangan.png` (dipakai di: b023, b024) - mode `flood`
```text
Single isolated close-up prop composition centered with generous white margin on a completely flat solid pure white #FFFFFF background, no scenery, no mist. Three burnt-down charred dark charcoal incense stubs planted upright in a small mound of dark damp earth and pale grey ash, with a carved buffalo-leather Wayang Kulit slender human hand descending from above hovering millimeters over the ash, intricate lacy leather texture on the fingers, strictly cold desaturated charcoal and grey-slate tones, no orange glow, no embers, no fire. NO puppet rods, NO wooden sticks, NO tuding, NO gapit, NO stage frame.
```

### 17. `fg_beringin_frame.png` (rasio 16:9, dipakai sebagai layer foreground parallax di b001, b005, b006, b008, b014, b021, b022) - mode `all`
```text
Wide foreground framing silhouette elements strictly along the far left edge, far right edge, and top corners, with the entire center area completely empty solid pure white #FFFFFF, no mist, no sky. Gnarled overhanging ancient Javanese banyan tree branches, hanging aerial roots, and dark moss-green foliage rendered as intricate carved buffalo-leather Wayang Kulit cutouts (tatah sungging) with lacy perforated leaf patterns, deep charcoal and dark moss-green muted leather tones, no warm orange light. NO puppet rods, NO wooden sticks, NO stage frame.
```
