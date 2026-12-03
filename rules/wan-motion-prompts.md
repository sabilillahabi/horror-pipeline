# Wan Motion Prompts — Wan 2.2 I2V (14B GGUF 4-step default, 5B fallback)

Rules for every motion prompt. Follow them for every clip.

Engine default: Wan 2.2 14B I2V GGUF Q4_K_M, 4 steps, CFG 1.0, ComfyUI-MultiGPU
(`workflows/wan22_14b_i2v_gguf_4step_api.json`); 480x832 81 frames = 5s, or 448x768
65 frames = 4s when speed is needed. Workflow 5B (`workflows/wan22_5b_i2v_api.json`)
is fallback only. Hard cap: max 4-5 seconds per clip — never chain last-frame
loops across 10-18 seconds (cumulative burn/warp/drift); split long beats into
separate angles instead.

- The input image already defines subject, style and composition. Do NOT re-describe it. Describe only what MOVES.
- One main action per clip, plus at most one small secondary motion. Never chain multiple actions.
- Structure: [subject motion, slow and specific] + [environment motion] + [one camera move] + [lighting/mood change]. 40-80 words, one paragraph, present tense, plain English.
- Horror pacing is slow and subtle. Good: slow push-in, breathing, hair/clothes moving in wind, mist drifting, candle or lamp flicker, a shadow slowly shifting, a head turning slowly.
- Camera: pick exactly one (static locked-off tripod, very slow steady dolly-in, slow pan). Never combine. Indoor dim rooms: lock to static locked-off tripod or very slow steady dolly-in — no handheld sway indoors (walls and furniture warp and shake).
- Avoid: fast or sudden movement, running, fighting, crowds, text or signs changing, face morphing, scene cuts.
- Avoid hand/finger choreography: no reaching, pointing, wiping the face, tracing shapes, or warming hands over a flame — the model invents extra or malformed hands and fingers.
- CFG 1.0 ignores negative prompts, so the positive prompt must carry the locks itself: always lock a somber, tense or fearful expression (never smiling, never showing teeth) and natural warm lighting (warm oil-lamp glow, thin pale-grey smoke) inside the positive prompt, or the character will randomly smile or the colors will shift.
- Match the painted/illustrated style of the source image. Do not ask for photorealism unless the image is photoreal.
- Use the default negative prompt from the workflow template. Do not invent a new one.
