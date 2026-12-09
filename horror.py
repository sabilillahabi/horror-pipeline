#!/usr/bin/env python3
"""Pipeline video cerita horor bersambung.

Contoh:
  python horror.py prompts tester ep01
  python horror.py check tester ep01
  python horror.py tts tester ep01
  python horror.py build tester ep01
  python horror.py shorts tester ep01 --beats 3-6
  python horror.py thumbnail tester ep01 --beat 5 --text "JANGAN DIBUKA"
"""
from __future__ import annotations

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles: keep ✔/⚠ printable
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pipeline.common import Episode, PipelineError, ok, step  # noqa: E402


def cmd_placeholders(ep: Episode, args) -> None:
    from pipeline import visuals as V

    step(f"Placeholder {ep.slug} {ep.ep}")
    n = 0
    for b in ep.missing_images():
        V.placeholder(ep.images / f"{b.key}.png", b.key, b.scene, b.chars)
        n += 1
    for name, c in ep.characters.items():
        if name == "narrator":
            continue
        p = ep.reference_image(c.name)
        if not p.exists():
            V.reference_placeholder(p, c.name, c.block)
            n += 1
    ok(f"{n} placeholder dibuat (gambar yang sudah ada tidak disentuh).")


def cmd_all(ep: Episode, args) -> None:
    from pipeline.prompts import cmd_check
    from pipeline.render import cmd_build
    from pipeline.review import LAYER_TECHNICAL, qc_gate, review
    from pipeline.tts import cmd_tts

    if cmd_check(ep, args):
        raise PipelineError("Lengkapi gambar dulu.")
    cmd_tts(ep, args)
    cmd_build(ep, args)
    # P0-5 (plan §G): cmd_all exit non-zero pada Technical NEEDS_FIX. Review sudah jalan
    # di dalam build (kecuali --no-review); bila belum ada QC, jalankan review sekarang.
    res = qc_gate(ep)
    if res.get("missing_qc"):
        review(ep)
        res = qc_gate(ep)
    tech = res["layers"].get(LAYER_TECHNICAL)
    if tech == "NEEDS_FIX":
        raise PipelineError("Technical NEEDS_FIX — build tidak lolos QC, perbaiki dulu. "
                            "Lihat review_report.md.")
    ok(f"Gate publish: Technical {tech} · Creative {res['layers'].get('creative')} · "
       f"Market {res['layers'].get('market')}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="horror.py", description="Pipeline video cerita horor (edge-tts + ffmpeg)")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("story", help="slug cerita (nama folder di stories/)")
        sp.add_argument("ep", help="episode, mis. ep01 atau 1")
        sp.add_argument("--engine", choices=["edge", "gemini"],
                        help="mesin TTS (default: tts_engine di story.yaml, atau edge)")
        return sp

    sp = add("prompts", "tulis output/flow_prompts.md untuk Google Flow")
    sp.add_argument("--missing-only", action="store_true", help="hanya beat yang gambarnya belum ada")

    add("check", "daftar gambar yang belum ada")
    sp = add("import-flow", "salin gambar Flow bernama '[b018a] ...' ke images/<id>.png")
    sp.add_argument("source", nargs="?", help="zip/folder hasil download Flow "
                    "(default: download Flow terbaru di ~/Downloads: zip, folder, atau file [bXXX] lepas)")
    sp.add_argument("--force", action="store_true",
                    help="timpa gambar lokal walau sumbernya lebih lama (yang lama tetap dibackup)")
    add("placeholders", "buat gambar placeholder untuk tes (hanya yang belum ada)")

    def tts_args(sp):
        sp.add_argument("--force", action="store_true", help="buat ulang semua audio")
        sp.add_argument("--workers", type=int, default=3, help="jumlah request edge-tts paralel")
        sp.add_argument("--proxy", help="proxy HTTP untuk edge-tts (opsional)")
        sp.add_argument("--dummy", action="store_true",
                        help="audio dummy offline (nada) untuk tes tanpa internet")

    def build_args(sp):
        sp.add_argument("--bgm", help="nama file musik di assets/bgm (default: file pertama)")
        sp.add_argument("--no-bgm", action="store_true", help="tanpa musik latar")
        sp.add_argument("--clean", action="store_true", help="hapus cache grup setelah selesai")
        sp.add_argument("--no-sound", action="store_true",
                        help="tanpa lapisan suara sound.yaml (musik/ambience/sfx)")
        sp.add_argument("--no-review", action="store_true", help="lewati review otomatis setelah render")

    sp = add("tts", "buat audio per beat + SRT")
    tts_args(sp)
    sp.add_argument("--beats", help="hanya beat ini, mis. b008,b011 (untuk tes; SRT tidak dibuat)")
    sp.add_argument("--plan", action="store_true",
                    help="Gemini: tampilkan rencana request (beat yang digabung) tanpa memanggil API")
    sp = add("build", "render video episode 1920x1080")
    sp.add_argument("--force", action="store_true", help="render ulang semua klip")
    sp.add_argument("--beats", help="preview sebagian, mis. b001-b027 → output/preview_b001-b027.mp4")
    sp.add_argument("--full", action="store_true",
                    help="dengan --vertical: render juga episode vertikal penuh (default: hanya part)")
    sp.add_argument("--vertical", action="store_true",
                    help="part vertikal 1080x1920 (satu file per part di script.yaml, <= 2:55) + cover + captions")
    build_args(sp)

    sp = add("review", "cek teknis render terakhir → output/review_report.md + contact sheet")
    sp.add_argument("--reviewer", help="nama reviewer independen (default: pipeline/otomatis)")
    sp = add("qc-gate", "gate publish dari review_report.json terbaru (P0-5: gagal bila diblokir)")
    sp = add("qc-decide", "catat keputusan Sabil atas satu finding QC (P0-5)")
    sp.add_argument("finding", help="id finding, mis. a1b2c3d4 (lihat review_report.md)")
    sp.add_argument("--decision", required=True, help="keputusan, mis. 'diterima apa adanya'")
    sp.add_argument("--by", default="Sabil", help="yang memutuskan (default: Sabil)")
    sp = add("verify-tts", "P0-1: verifikasi klip narasi vs naskah (Whisper) — gagal bila ada klip di-flag")
    sp.add_argument("--beats", help="hanya beat ini, mis. b008,b011")
    sp = add("blocking", "P0-8: rakit klip 3D-blocking ke part vertikal (split/cover, tanpa freeze/replay)")
    sp.add_argument("--part", default="1", help="nomor part (1-4), all, full, atau full16x9 (long 16:9)")
    sp.add_argument("--plan-only", action="store_true", help="hanya validasi rencana shot, tanpa render")
    sp.add_argument("--verify-only", action="store_true", help="hanya verifikasi output yang sudah ada")
    sp.add_argument("--mix", help="file mix episode (default: mix di blocking.yaml)")
    sp.add_argument("--work-dir", help="folder kerja (default: work_dir di blocking.yaml)")
    sp.add_argument("--force", action="store_true", help="render ulang semua segmen")
    sp.add_argument("--allow-cover", action="store_true",
                    help="izinkan cover Ken Burns untuk beat yang klipnya lebih pendek dari slot "
                         "(fail-closed default, Wave 2 W2-04; wajib disertai --cover-justification)")
    sp.add_argument("--cover-justification", default="",
                    help="alasan kreatif kenapa cover diperlukan (wajib bila --allow-cover)")
    sp = sub.add_parser("oneshot-gate", help="Wave 2 W2-01: gate QC assembly one-shot dari work dir "
                                             "driver (timeline + seg plan + manifest + record QC + founder) - "
                                             "tanpa story/ep, bekerja langsung dari folder kerja driver")
    sp.add_argument("work_dir", help="folder kerja one-shot (berisi timeline.json, segments/)")
    sp.add_argument("output", help="file MP4 final one-shot")
    sp.add_argument("--srt", help="file SRT final (default: <output>.srt bila ada)")
    sp.add_argument("--record-dir", help="folder record QC/founder (default: work_dir)")
    sp.add_argument("--guideline", type=float, help="override durasi guideline detik (default: dari config)")
    sp.add_argument("--platform-limit", type=float, help="override durasi platform limit detik")
    sp.add_argument("--reviewer", help="nama reviewer independen (default: pipeline/otomatis)")
    sp.add_argument("--verify-only", action="store_true",
                    help="hanya verifikasi stored oneshot_gate.json terhadap file saat ini, "
                         "tanpa validasi penuh ulang (F-W2-02)")
    sp = add("repace", "percepat klip TTS yang sudah ada (atempo, pitch tetap) tanpa request TTS baru")
    sp.add_argument("--tempo", type=float, default=1.2, help="faktor kecepatan (setelan ep01 final: 1.2)")
    sp.add_argument("--max-gap", type=float, default=0.8,
                    help="jeda di dalam klip yang lebih panjang dari ini dipendekkan (detik, 0 = mati)")
    sp.add_argument("--beats", help="hanya beat ini, mis. b041,b042")
    sp.add_argument("--sample", help="buat satu contoh (output/repace_sample_*.wav) tanpa mengubah klip")
    sp = add("threads", "thread Threads per bab → output/threads/bab<N>.md + gambar")
    sp.add_argument("--thumb-only", action="store_true",
                    help="hanya thumbnail di post 1, tanpa gambar adegan 4:5")

    add("covers", "cover per part IG/FB dari covers.yaml, langsung dipasang ke video part")

    sp = add("channel-tts", "buat klip intro/outro channel (Gemini, sekali untuk semua episode)")
    sp.add_argument("--force", action="store_true", help="buat ulang intro.wav/outro.wav")

    sp = add("sound-import", "salin aset suara dari sound_assets.yaml ke assets/sound/")
    sp.add_argument("source", nargs="?", help="folder sumber (default: ~/Downloads)")
    sp.add_argument("--force", action="store_true", help="proses ulang aset yang sudah ada")

    sp = add("all", "check → tts → build sekaligus")
    tts_args(sp)
    build_args(sp)

    sp = add("shorts", "potongan vertikal 1080x1920 (<60 detik)")
    sp.add_argument("--beats", required=True, help="rentang beat, mis. 12-18 (atau 3,5,6)")
    sp.add_argument("--title", help="teks judul di atas (opsional)")
    sp.add_argument("--hold", type=float, default=1.2, help="detik jeda di beat cliffhanger terakhir")
    sp.add_argument("--fg-scale", type=float, default=1.15, help="ukuran gambar utama (1.0 = selebar layar)")
    sp.add_argument("--sub-size", type=int, default=68, help="ukuran font subtitle")
    sp.add_argument("--auto-trim", action="store_true", help="buang beat dari awal jika > 60 detik")
    sp.add_argument("--force", action="store_true")
    build_args(sp)

    sp = add("thumbnail", "thumbnail 1280x720")
    sp.add_argument("--beat", help="id beat sumber gambar (default: thumbnail.beat di script.yaml)")
    sp.add_argument("--text", help="teks maks 4 kata (default: thumbnail.text di script.yaml)")
    sp.add_argument("--generate", action="store_true",
                    help="buat dari beat walau thumbnail Flow (thumbnail/thumbnail_16x9.jpg) sudah ada")
    sp.add_argument("--position", default="left", choices=["left", "right", "center", "top", "bottom"])
    sp.add_argument("--color", default="#FFFFFF", help="warna teks utama")
    sp.add_argument("--accent", default="#FF2B2B", help="warna baris terakhir")
    sp.add_argument("--crop", choices=["wide", "closeup_face", "detail"], help="crop gambar")
    sp.add_argument("--out", help="nama file output (default thumbnail_epXX.png)")

    args = p.parse_args(argv)
    if args.cmd == "oneshot-gate":
        # Tanpa story/ep: gate bekerja langsung dari folder kerja driver.
        from pipeline.review import cmd_oneshot_gate
        try:
            cmd_oneshot_gate(args)
        except PipelineError as e:
            print(f"✗ {e}", file=sys.stderr)
            return 1
        return 0
    try:
        ep = Episode(args.story, args.ep)
        if getattr(args, "engine", None):
            ep.tts_engine = args.engine
        if args.cmd == "prompts":
            from pipeline.prompts import cmd_prompts
            cmd_prompts(ep, args)
        elif args.cmd == "check":
            from pipeline.prompts import cmd_check
            return cmd_check(ep, args)
        elif args.cmd == "import-flow":
            from pipeline.importer import cmd_import
            return cmd_import(ep, args)
        elif args.cmd == "placeholders":
            cmd_placeholders(ep, args)
        elif args.cmd == "tts":
            from pipeline.tts import cmd_tts
            cmd_tts(ep, args)
        elif args.cmd == "build":
            from pipeline.render import cmd_build
            cmd_build(ep, args)
        elif args.cmd == "all":
            cmd_all(ep, args)
        elif args.cmd == "threads":
            from pipeline.threads import cmd_threads
            cmd_threads(ep, args)
        elif args.cmd == "repace":
            from pipeline.repace import cmd_repace
            cmd_repace(ep, args)
        elif args.cmd == "review":
            from pipeline.review import cmd_review
            cmd_review(ep, args)
        elif args.cmd == "qc-gate":
            from pipeline.review import cmd_gate
            cmd_gate(ep, args)
        elif args.cmd == "qc-decide":
            from pipeline.review import cmd_decide
            cmd_decide(ep, args)
        elif args.cmd == "verify-tts":
            from pipeline.tts import cmd_verify_tts
            cmd_verify_tts(ep, args)
        elif args.cmd == "blocking":
            from pipeline.blocking import cmd_blocking
            cmd_blocking(ep, args)
        elif args.cmd == "covers":
            from pipeline.covers import cmd_covers
            cmd_covers(ep, args)
        elif args.cmd == "channel-tts":
            from pipeline.channel import cmd_channel_tts
            cmd_channel_tts(ep, args)
        elif args.cmd == "sound-import":
            from pipeline.sound import cmd_sound_import
            return cmd_sound_import(ep, args)
        elif args.cmd == "shorts":
            from pipeline.shorts import cmd_shorts
            cmd_shorts(ep, args)
        elif args.cmd == "thumbnail":
            from pipeline.thumbnail import cmd_thumbnail
            cmd_thumbnail(ep, args)
    except PipelineError as e:
        print(f"\n✗ {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDibatalkan. Jalankan lagi untuk melanjutkan (file yang sudah jadi dilewati).")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
