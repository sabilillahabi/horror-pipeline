# Motion Prompts — generator video Muse (3D blocking)

Engine locked (Bil, 8 Dec 2026): Muse image-to-video from Blender blocking still + hero-frame, max 6 clips per round. Native ~704x1248, 24 fps, ~10 s source footage; upscale Lanczos 1080x1920. Source duration is not editorial duration. Do not chain last-frame generations. See `rules/cinematography.md`, `rules/editorial-pacing.md` (9 Dec 2026).

- English prompt: concise FULL state lock (identity, wardrobe, prop, location/time, composition, light and approved painted style), then concrete action and camera/focus behavior. Do not redundantly re-invent details already fixed by the input reference. Keep locks consistent with the reference.
- One main action per source shot; a small secondary action if appropriate. Specific action, environment behavior, emotion and camera behavior; 40–80 words is a planning aid, not a cap.
- One motivated, stable camera treatment per shot. A locked-off frame is valid; no compulsory camera movement or character action for a prop/establishing/suspense insert. Slow push-in, pan, tilt, pull-back, tracking, etc. only if needed and feasible. Avoid indoor handheld sway and warping. Focus shifts may replace movement.
- Match pace, expression and motivated lighting to the narrative moment and previous shot. Not always slow, fearful, unsmiling or warm-lit. Preserve character identity and painted style; avoid photorealism drift.
- For complex physical interaction, use critical motion tests, macro inserts, controlled props/compositing or split coverage. Avoid invented hands, fingers, text, clothing, furnishings and unnecessary multiple actions. Fast action only when required and proven feasible.
- Negative prompt: anti-warping plus relevant identity, geometry, background/text constraints. Never claim these constraints worked without checking actual output.
- Source clips used silently: "No speech, no narration, no dialogue. Characters do not speak or lip-sync. Ambient sound only." Actual dialogue follows V3 C05; voice-over does not require mouth motion. Discard source audio where using the approved mix.
- Inspect source t=1/5/9 against hero-frame and sheet plus start/end and critical action frames; motion metrics are diagnostic, not creative approval. Inspect full used range and final assembly with audio; intentional stillness is acceptable, artificial freeze/filler is not.

Historical: Wan 2.2 / ComfyUI / Kaggle retired 8 Dec 2026. Old motion heuristics are not hard editorial rules.
