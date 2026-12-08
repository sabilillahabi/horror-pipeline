# Motion Prompts, generator video Muse (3D blocking)

Rules for every motion prompt. Follow them for every clip.

Engine (LOCKED, Bil 2026-12-08): **generator video Muse**, image-to-video
dari blocking still Blender + hero-frame. **Maks 6 klip per ronde.**
Klip bisu: setiap prompt diakhiri *"No speech, no narration, no dialogue.
Characters do not speak or lip-sync. Ambient sound only."* Native
**~704x1248, 24 fps, 10,0 detik**; upscale ffmpeg lanczos ke 1080x1920;
cek ffprobe + motion + frame t=1/5/9. Satu klip = 10 detik native,
jangan chaining last-frame ke klip berikutnya; tiap klip dibuat segar dari
start image-nya sendiri. Beat panjang dipecah jadi beberapa sudut terpisah
(wide / medium / close-up), masing-masing satu klip 10 detik, lalu dipotong
(hard cut) di editing.

- The input image already defines subject, style and composition. Do NOT re-describe it. Describe only what MOVES.
- One main action per clip, plus at most one small secondary motion. Never chain multiple actions.
- Structure: [subject motion, slow and specific] + [environment motion] + [one camera move] + [lighting/mood change]. 40-80 words, one paragraph, present tense, plain English.
- Never open with a static lock. Name one concrete camera move AND one concrete character action (motion rule, 3 Des 2026).
- Horror pacing is slow and subtle. Good: slow push-in, breathing, hair/clothes moving in wind, mist drifting, candle or lamp flicker, a shadow slowly shifting, a head turning slowly.
- Camera: pick exactly one (static locked-off tripod, very slow steady dolly-in, slow pan). Never combine. Indoor dim rooms: lock to static locked-off tripod or very slow steady dolly-in, no handheld sway indoors (walls and furniture warp and shake).
- Avoid: fast or sudden movement, running, fighting, crowds, text or signs changing, face morphing, scene cuts.
- Avoid hand/finger choreography: no reaching, pointing, wiping the face, tracing shapes, or warming hands over a flame, the model invents extra or malformed hands and fingers.
- Lock expression and lighting inside the positive prompt: always lock a somber, tense or fearful expression (never smiling, never showing teeth) and natural warm lighting (warm oil-lamp glow, thin pale-grey smoke), or the character will randomly smile or the colors will shift.
- Negative prompt (wajib, lihat `references/14` §4 `negative_prompt`): anti-warping + negasi latar/teks yang relevan (mis. "no text on screen", "no office, no interior" untuk latar hero-frame yang bocor).
- Match the painted/illustrated style of the source image. Do not ask for photorealism unless the image is photoreal.
- Verify every clip: frame t=1/5/9 vs hero-frame/sheet (wajah, kostum, gaya); ukur motion (frame-diff central region, sampling 0,5 detik; ambang stills ~10 gray/detik, klip di bawah ambang adalah still, bukan animasi).

## Riwayat
File ini dulu `rules/wan-motion-prompts.md` (Wan 2.2 di ComfyUI/Kaggle).
Engine itu PENSIUN 8 Des 2026 (format lock, Bil): ComfyUI dan Kaggle tidak
lagi dipakai di produksi. Disiplin gerak di atas dipertahankan karena
terbukti di remake ep01 (58 klip, Des 2026); hanya engine-nya yang ganti.
