"""
CapCut Desktop Studio CLI (Team 5 - Antigravity)
Dựng & kiểm định Project CapCut Desktop bằng pyCapCut (draft_content.json chuẩn),
tích hợp kiểm tra NTFS Junction chống đầy ổ C: và Omni-Browser CapCut Web.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_DRAFT_ROOT = r"J:\CapCut Drafts"
C_USER_DATA = r"%USERPROFILE%\AppData\Local\CapCut\User Data"
EXPECTED_JUNCTION_TARGET = r"J:\CapCut_UserData"
BRIDGE_STATUS_URL = "http://127.0.0.1:8766/status"


def sec_to_us(seconds: float) -> int:
    """Convert seconds to integer microseconds (avoids pyCapCut tim() string-bug)."""
    return max(0, int(round(float(seconds) * 1_000_000)))


def fmt_size(num_bytes: int) -> str:
    return f"{num_bytes / 1024**3:.2f} GB" if num_bytes >= 1024**3 else f"{num_bytes / 1024**2:.1f} MB"


def dir_size(path: str) -> int:
    total = 0
    stack = [path]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def cmd_check_env(args):
    ok = True
    print("=== CAPCUT DESKTOP STUDIO — ENVIRONMENT CHECK ===")

    # 1. pycapcut library
    try:
        import pycapcut as cc
        print(f"[OK]   pycapcut installed: {cc.__file__}")
    except ImportError:
        print("[FAIL] pycapcut NOT installed! Run Python313 -m pip install pycapcut")
        ok = False

    # 2. NTFS Junction check (C:\...\User Data -> J:\CapCut_UserData)
    real_ud = os.path.realpath(C_USER_DATA) if os.path.exists(C_USER_DATA) else ""
    is_redirected = real_ud.lower().rstrip("\\") == EXPECTED_JUNCTION_TARGET.lower().rstrip("\\")
    if is_redirected:
        print(f"[OK]   User Data Junction: {C_USER_DATA} -> {real_ud}")
    else:
        print(f"[WARN] User Data NOT redirected to {EXPECTED_JUNCTION_TARGET} (resolved: {real_ud or 'MISSING'})")

    # 3. Draft root & disk free space
    draft_root = args.draft_root
    if os.path.exists(draft_root):
        u = shutil.disk_usage(draft_root)
        projs = [d for d in os.listdir(draft_root) if os.path.isdir(os.path.join(draft_root, d)) and not d.startswith(".")]
        plain_ok = None
        for p in projs[:3]:
            dc = os.path.join(draft_root, p, "draft_content.json")
            if os.path.exists(dc):
                with open(dc, "rb") as _f:
                    plain_ok = _f.read(16).lstrip().startswith(b"{")
                break
        print(f"[OK]   Draft root: {draft_root} | Projects={len(projs)} | Free={u.free/1024**3:.2f} GB | plain_json={plain_ok}")
    else:
        print(f"[FAIL] Draft root not found: {draft_root}")
        ok = False

    # 4. Omni-Browser Bridge CapCut Web tab
    try:
        st = json.loads(urllib.request.urlopen(BRIDGE_STATUS_URL, timeout=3).read().decode("utf-8"))
        cap_profs = []
        for c in st.get("connections", []):
            if any("capcut" in (u or "").lower() for u in (c.get("urls") or [])):
                cap_profs.append(c.get("inferred_profile"))
        print(f"[OK]   Omni-Browser Bridge v{st.get('version', '?')} online | CapCut Web profiles={cap_profs}")
    except Exception as e:
        print(f"[INFO] Omni-Browser Bridge offline or unreachable: {e}")

    sys.exit(0 if ok else 1)


def cmd_list_drafts(args):
    droot = args.draft_root
    if not os.path.exists(droot):
        print(f"[-] Không tìm thấy thư mục Draft: {droot}")
        sys.exit(1)

    rows = []
    with os.scandir(droot) as it:
        for e in it:
            if not e.is_dir(follow_symlinks=False) or e.name.startswith("."):
                continue
            dc = os.path.join(e.path, "draft_content.json")
            plain = False
            if os.path.exists(dc):
                with open(dc, "rb") as _f:
                    plain = _f.read(16).lstrip().startswith(b"{")
            mt = e.stat(follow_symlinks=False).st_mtime
            dt = datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
            rows.append((mt, dt, dir_size(e.path), plain, e.name))

    rows.sort(key=lambda x: -x[0])
    total_sz = sum(r[2] for r in rows)
    print(f"[+] CapCut Drafts tại {droot}: {len(rows)} projects (tổng {fmt_size(total_sz)})")
    for idx, (_, dt, sz, plain, name) in enumerate(rows[: args.limit], 1):
        flag = "JSON" if plain else "RAW "
        print(f"  {idx:2d}. {dt} | {fmt_size(sz):>9} | {flag} | {name}")


def build_draft_from_spec(spec: dict, draft_root: str) -> dict:
    import pycapcut as cc

    name = str(spec.get("name") or "").strip()
    if not name:
        raise ValueError("Spec JSON thiếu trường 'name'!")

    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    fps = int(spec.get("fps", 30))
    allow_replace = bool(spec.get("allow_replace", False))

    os.makedirs(draft_root, exist_ok=True)
    folder = cc.DraftFolder(draft_root)
    script = folder.create_draft(name, width, height, fps=fps, allow_replace=allow_replace)

    counts = {"videos": 0, "audios": 0, "texts": 0, "srt_imported": False}

    # Video / Image track
    videos = spec.get("videos") or []
    if videos:
        script.add_track(cc.TrackType.video, "video_main")
        for item in videos:
            path = os.path.abspath(item["path"])
            if not os.path.exists(path):
                raise FileNotFoundError(f"Không tìm thấy media video/ảnh: {path}")
            start_us = sec_to_us(item.get("start_sec", 0.0))
            dur_us = sec_to_us(item["duration_sec"])
            vol = float(item.get("volume", 1.0))
            speed = float(item.get("speed", 1.0))
            seg = cc.VideoSegment(path, cc.trange(start_us, dur_us), volume=vol, speed=speed)
            script.add_segment(seg, "video_main")
            counts["videos"] += 1

    # Audio tracks (voice / bgm / sfx)
    audios = spec.get("audios") or []
    created_audio_tracks = set()
    for item in audios:
        path = os.path.abspath(item["path"])
        if not os.path.exists(path):
            raise FileNotFoundError(f"Không tìm thấy file audio: {path}")
        tname = str(item.get("track") or "audio_main")
        if tname not in created_audio_tracks:
            script.add_track(cc.TrackType.audio, tname)
            created_audio_tracks.add(tname)
        start_us = sec_to_us(item.get("start_sec", 0.0))
        dur_us = sec_to_us(item["duration_sec"])
        vol = float(item.get("volume", 1.0))
        seg = cc.AudioSegment(path, cc.trange(start_us, dur_us), volume=vol)
        fin = float(item.get("fade_in_sec", 0.0))
        fout = float(item.get("fade_out_sec", 0.0))
        if fin > 0 or fout > 0:
            seg.add_fade(sec_to_us(fin), sec_to_us(fout))
        script.add_segment(seg, tname)
        counts["audios"] += 1

    # Text overlays
    texts = spec.get("texts") or []
    if texts:
        script.add_track(cc.TrackType.text, "text_overlay")
        for item in texts:
            start_us = sec_to_us(item.get("start_sec", 0.0))
            dur_us = sec_to_us(item["duration_sec"])
            rgb = tuple(item.get("color", [1.0, 1.0, 1.0]))
            fsize = float(item.get("font_size", 8.0))
            ty = float(item.get("transform_y", 0.5))
            tx = float(item.get("transform_x", 0.0))
            tseg = cc.TextSegment(
                str(item["text"]),
                cc.trange(start_us, dur_us),
                style=cc.TextStyle(size=fsize, color=rgb),
                clip_settings=cc.ClipSettings(transform_x=tx, transform_y=ty),
            )
            script.add_segment(tseg, "text_overlay")
            counts["texts"] += 1

    # Optional SRT import
    srt_cfg = spec.get("srt")
    if srt_cfg and srt_cfg.get("path"):
        srt_path = os.path.abspath(srt_cfg["path"])
        if not os.path.exists(srt_path):
            raise FileNotFoundError(f"Không tìm thấy file SRT: {srt_path}")
        ty = float(srt_cfg.get("transform_y", -0.65))
        fsize = float(srt_cfg.get("font_size", 7.0))
        rgb = tuple(srt_cfg.get("color", [1.0, 1.0, 1.0]))
        style_ref = cc.TextSegment(
            "ref",
            cc.trange(0, sec_to_us(1.0)),
            style=cc.TextStyle(size=fsize, color=rgb),
            clip_settings=cc.ClipSettings(transform_y=ty),
        )
        script.import_srt(srt_path, track_name="subtitle_srt", style_reference=style_ref)
        counts["srt_imported"] = True

    script.save()

    draft_dir = os.path.join(draft_root, name)
    dc_path = os.path.join(draft_dir, "draft_content.json")
    with open(dc_path, "r", encoding="utf-8") as f:
        parsed = json.load(f)

    return {
        "status": "ok",
        "draft_dir": draft_dir,
        "draft_content_json": dc_path,
        "tracks_count": len(parsed.get("tracks", [])),
        "counts": counts,
    }


def cmd_build(args):
    with open(args.spec, "r", encoding="utf-8-sig") as f:
        spec = json.load(f)
    res = build_draft_from_spec(spec, args.draft_root)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_self_test(args):
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    srt_path = os.path.join(out_dir, "sample.srt")
    with open(srt_path, "w", encoding="utf-8-sig") as f:
        f.write("1\n00:00:00,000 --> 00:00:02,500\nXin chào từ CapCut Desktop Studio!\n\n")
        f.write("2\n00:00:02,500 --> 00:00:05,000\nDựng tự động chuẩn Team 5 Antigravity.\n")

    spec = {
        "name": "_selftest_capcut_v1",
        "width": 1080,
        "height": 1920,
        "fps": 30,
        "allow_replace": True,
        "texts": [
            {"text": "SELF TEST HOOK", "start_sec": 0.0, "duration_sec": 2.5, "font_size": 10.0, "transform_y": 0.55}
        ],
        "srt": {"path": srt_path, "font_size": 7.0, "transform_y": -0.65},
    }
    res = build_draft_from_spec(spec, out_dir)
    assert res["tracks_count"] >= 2, f"Expected >=2 tracks, got {res}"
    print("[PASS] CAPCUT SELF-TEST OK:")
    print(json.dumps(res, ensure_ascii=False, indent=2))


def resolve_seo_output_path(final_dir: str, lang: str = "en", slug: str | None = None) -> str:
    """Resolve exact SEO MP4 path inside FINAL/GOI_UPLOAD_YOUTUBE_CHUAN_SEO_2026/<Ep>/."""
    fdir = os.path.abspath(final_dir)
    if not slug:
        # Derive SEO slug from folder name: '05_When_Did_Humans_First_Start_Telling_Time' -> 'when-did-humans-first-start-telling-time'
        base = os.path.basename(fdir.rstrip("\\/"))
        base = re.sub(r"^\d+[_\-\s]+", "", base)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower() or "video-master"
    fname = f"{slug}-vi-review.mp4" if str(lang).lower() == "vi" else f"{slug}.mp4"
    return os.path.join(fdir, fname)


def archive_existing_final(out_mp4: str) -> str | None:
    """Safely archive existing FINAL MP4 into sibling FINAL/_ARCHIVE_BAN_CU_YYYYMMDD/<Ep>/ before overwrite."""
    if not os.path.exists(out_mp4):
        return None
    fdir = os.path.dirname(os.path.abspath(out_mp4))
    ep_folder = os.path.basename(fdir)
    # Place archive cleanly under channel's FINAL/_ARCHIVE_BAN_CU_YYYYMMDD/ (keeps SEO upload folder 100% clean!)
    parent = os.path.dirname(fdir)
    if os.path.basename(parent).upper().startswith("GOI_UPLOAD"):
        archive_base = os.path.dirname(parent)
    else:
        archive_base = fdir
    day = datetime.datetime.now().strftime("%Y%m%d")
    arch_dir = os.path.join(archive_base, f"_ARCHIVE_BAN_CU_{day}", ep_folder)
    os.makedirs(arch_dir, exist_ok=True)
    ts = datetime.datetime.now().strftime("%H%M%S")
    stem, ext = os.path.splitext(os.path.basename(out_mp4))
    dst = os.path.join(arch_dir, f"{stem}_bak_{ts}{ext}")
    shutil.move(out_mp4, dst)
    return dst


def cmd_export_ffmpeg(args):
    """Fallback exporter: render any CapCut Desktop draft_content.json directly to MP4 via FFmpeg."""
    draft_dir = os.path.abspath(args.draft)
    dc_path = os.path.join(draft_dir, "draft_content.json")
    if not os.path.exists(dc_path):
        print(f"[-] Không tìm thấy draft_content.json tại: {draft_dir}")
        sys.exit(1)

    if args.final_dir:
        out_mp4 = resolve_seo_output_path(args.final_dir, lang=args.lang, slug=args.slug)
    elif args.out:
        out_mp4 = os.path.abspath(args.out)
    else:
        print("[-] Bắt buộc truyền --final-dir <thư_mục_FINAL_kênh> (khuyên dùng) hoặc --out <file.mp4>!")
        sys.exit(1)

    if args.dry_run_path:
        print(json.dumps({"status": "ok", "resolved_out_mp4": out_mp4, "exists_now": os.path.exists(out_mp4)}, ensure_ascii=False))
        return

    with open(dc_path, "r", encoding="utf-8") as f:
        dc = json.load(f)

    canvas = dc.get("canvas_config") or {}
    W = int(canvas.get("width", 1920))
    H = int(canvas.get("height", 1080))
    FPS = int(dc.get("fps", 24))
    dur_s = float(args.max_sec) if args.max_sec else (dc.get("duration", 0) / 1e6)

    mats = dc.get("materials", {})
    vmap = {m["id"]: m for m in mats.get("videos", [])}
    amap = {m["id"]: m for m in mats.get("audios", [])}
    tmap = {m["id"]: m for m in mats.get("texts", [])}

    v_segs, a_segs, t_segs = [], [], []
    for tr in dc.get("tracks", []):
        if tr.get("attribute") == 1:
            continue
        ttype = tr.get("type")
        for s in tr.get("segments", []):
            trng = s.get("target_timerange") or {}
            st = trng.get("start", 0) / 1e6
            du = trng.get("duration", 0) / 1e6
            if st >= dur_s:
                continue
            du = min(du, dur_s - st)
            mid = s.get("material_id")
            if ttype == "video" and mid in vmap:
                srng = s.get("source_timerange") or {"start": 0, "duration": trng.get("duration", 0)}
                v_segs.append((st, du, srng["start"] / 1e6, min(srng["duration"] / 1e6, du if du < srng["duration"] / 1e6 else srng["duration"] / 1e6), vmap[mid]["path"]))
            elif ttype == "audio" and mid in amap:
                a_segs.append((st, du, float(s.get("volume", 1.0)), amap[mid]["path"]))
            elif ttype == "text" and mid in tmap:
                m = tmap[mid]
                cj = json.loads(m.get("content", "{}"))
                txt = cj.get("text", "")
                style0 = (cj.get("styles") or [{}])[0]
                fsize = float(m.get("font_size") or style0.get("size", 5.0))
                rgb = ((style0.get("fill") or {}).get("content") or {}).get("solid", {}).get("color", [1, 1, 1])
                y = float((s.get("clip") or {}).get("transform", {}).get("y", 0.0))
                t_segs.append((st, st + du, txt, fsize, rgb, y))

    if not v_segs:
        print("[-] Draft không có segment video nào để xuất!")
        sys.exit(1)
    v_segs.sort(key=lambda x: x[0])

    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    work_dir = out_mp4 + ".work_tmp"
    os.makedirs(work_dir, exist_ok=True)
    ass_path = os.path.join(work_dir, "overlay.ass")

    def _ass_ts(sec):
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = sec % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    def _rgb_ass(rgb):
        r, g, b = [max(0, min(255, int(round(c * 255)))) for c in rgb[:3]]
        return f"&H00{b:02X}{g:02X}{r:02X}"

    ass_lines = [
        "[Script Info]",
        f"PlayResX: {W}",
        f"PlayResY: {H}",
        "ScriptType: v4.00+",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: TopBadge,Arial,50,&H0047E0FF,&H000000FF,&H00000000,&H99180F0B,-1,0,0,0,100,100,1,0,3,8,0,8,60,60,42,1",
        "Style: SubBottom,Arial,42,&H00FFFFFF,&H000000FF,&H00000000,&H66000000,-1,0,0,0,100,100,0,0,3,6,0,2,80,80,42,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for st, en, txt, fsize, rgb, y in t_segs:
        clean_txt = txt.replace("\n", "\\N")
        sname = "TopBadge" if y > 0 else "SubBottom"
        px = int(round(fsize * 7.8))
        ass_lines.append(f"Dialogue: 0,{_ass_ts(st)},{_ass_ts(en)},{sname},,0,0,0,,{{\\fs{px}\\c{_rgb_ass(rgb)}}}{clean_txt}")
    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(ass_lines) + "\n")

    try:
        # Stage 1: Low-RAM sequential segment normalization + lossless concat (supports 80+ scenes without OOM/CLI limit!)
        if len(v_segs) == 1:
            st, du, sst, sdu, vpath = v_segs[0]
            joined_video = os.path.join(work_dir, "video_joined.mp4")
            pts_ratio = du / max(0.05, sdu)
            c1 = [
                "ffmpeg", "-y", "-ss", f"{sst:.3f}", "-t", f"{sdu:.3f}", "-i", vpath,
                "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setpts={pts_ratio:.6f}*(PTS-STARTPTS)",
                "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-t", f"{du:.3f}", joined_video,
            ]
            r1 = subprocess.run(c1, capture_output=True, text=True)
            if r1.returncode != 0:
                print(f"[-] Stage 1 failed:\n{r1.stderr[-800:]}")
                sys.exit(r1.returncode)
        else:
            list_path = os.path.join(work_dir, "concat_list.txt")
            seg_files = []
            for idx, (st, du, sst, sdu, vpath) in enumerate(v_segs):
                seg_out = os.path.join(work_dir, f"seg_{idx:03d}.ts")
                pts_ratio = du / max(0.05, sdu)
                c_seg = [
                    "ffmpeg", "-y", "-ss", f"{sst:.3f}", "-t", f"{sdu:.3f}", "-i", vpath,
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setpts={pts_ratio:.6f}*(PTS-STARTPTS)",
                    "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-t", f"{du:.3f}", "-f", "mpegts", seg_out,
                ]
                rs = subprocess.run(c_seg, capture_output=True, text=True)
                if rs.returncode != 0:
                    print(f"[-] Stage 1 seg {idx} failed:\n{rs.stderr[-600:]}")
                    sys.exit(rs.returncode)
                seg_files.append(seg_out)
                if (idx + 1) % 20 == 0 or idx + 1 == len(v_segs):
                    print(f"  [Stage 1/2] Normalized {idx+1}/{len(v_segs)} scenes...", flush=True)

            with open(list_path, "w", encoding="utf-8") as lf:
                for sf in seg_files:
                    sf_esc = sf.replace("\\", "/").replace("'", "'\\''")
                    lf.write(f"file '{sf_esc}'\n")
            joined_video = os.path.join(work_dir, "video_joined.mp4")
            rc = subprocess.run(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", "-movflags", "+faststart", joined_video],
                capture_output=True, text=True,
            )
            if rc.returncode != 0:
                print(f"[-] Stage 1 concat failed:\n{rc.stderr[-600:]}")
                sys.exit(rc.returncode)
            print(f"  [Stage 1/2] Joined {len(seg_files)} scenes cleanly.", flush=True)

        # Stage 2: Final burn-in ASS overlays + mix all active audio tracks (Voice + SFX + BGM with smooth fades)
        tmp_final_mp4 = os.path.join(work_dir, "final_rendered.mp4")
        cmd = ["ffmpeg", "-y", "-i", joined_video]
        for st, du, vol, apath in a_segs:
            cmd += ["-i", apath]

        ass_esc = ass_path.replace("\\", "/").replace(":", "\\:")
        fc = [f"[0:v]ass='{ass_esc}'[vout]"]
        a_labels = []
        for j, (st, du, vol, apath) in enumerate(a_segs):
            inp_idx = 1 + j
            delay_ms = int(round(st * 1000))
            fade_part = ""
            if vol <= 0.25 and du >= 10.0:  # BGM smooth fade-in/out
                fout_st = max(0.0, du - 3.0)
                fade_part = f",afade=t=in:st=0:d=1.5,afade=t=out:st={fout_st:.3f}:d=3.0"
            fc.append(f"[{inp_idx}:a]atrim=0:{du:.3f},asetpts=PTS-STARTPTS,volume={vol:.3f}{fade_part},adelay={delay_ms}|{delay_ms}[a{j}]")
            a_labels.append(f"[a{j}]")

        if a_labels:
            if len(a_labels) == 1:
                fc.append("[a0]aresample=48000[aout]")
            else:
                fc.append(f"{''.join(a_labels)}amix=inputs={len(a_labels)}:normalize=0,aresample=48000[aout]")

        fc_script = os.path.join(work_dir, "filter_complex.txt")
        with open(fc_script, "w", encoding="utf-8") as fcf:
            fcf.write(";\n".join(fc))

        cmd += ["-filter_complex_script", fc_script, "-map", "[vout]"]
        if a_labels:
            cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", f"{dur_s:.3f}", tmp_final_mp4]

        print("  [Stage 2/2] Rendering final 1080p MP4 + audio mix + subtitles...", flush=True)
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[-] Stage 2 FFmpeg export failed:\n{res.stderr[-800:]}")
            sys.exit(res.returncode)

        # Only archive old FINAL & move new file in AFTER render succeeded 100%!
        archived_old = archive_existing_final(out_mp4) if args.archive_old else None
        shutil.move(tmp_final_mp4, out_mp4)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)

    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,width,height,r_frame_rate,sample_rate", "-of", "json", out_mp4],
        capture_output=True, text=True,
    )
    print(json.dumps({"status": "ok", "out_mp4": out_mp4, "archived_old": archived_old, "ffprobe": json.loads(pr.stdout)}, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="CapCut Desktop Studio CLI (Team 5)")
    parser.add_argument("--draft-root", default=DEFAULT_DRAFT_ROOT, help=f"Thư mục CapCut Drafts (mặc định: {DEFAULT_DRAFT_ROOT})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check-env", help="Kiểm tra pycapcut, Junction J:\\CapCut_UserData, Drafts & Bridge")
    p_check.add_argument("--draft-root", default=argparse.SUPPRESS, help="Thư mục CapCut Drafts")

    p_list = sub.add_parser("list-drafts", help="Liệt kê các Draft CapCut đang có")
    p_list.add_argument("--limit", type=int, default=20, help="Số lượng tối đa hiển thị")
    p_list.add_argument("--draft-root", default=argparse.SUPPRESS, help="Thư mục CapCut Drafts")

    p_build = sub.add_parser("build", help="Dựng CapCut Desktop Draft từ file JSON spec")
    p_build.add_argument("--spec", required=True, help="Đường dẫn file project_spec.json")
    p_build.add_argument("--draft-root", default=argparse.SUPPRESS, help="Thư mục CapCut Drafts")

    p_exp = sub.add_parser("export-ffmpeg", help="Xuất thẳng CapCut Draft JSON sang MP4 vào đúng thư mục FINAL chuẩn SEO")
    p_exp.add_argument("--draft", required=True, help="Đường dẫn thư mục Project CapCut (chứa draft_content.json)")
    p_exp.add_argument("--final-dir", default=None, help="Thư mục FINAL\\GOI_UPLOAD_YOUTUBE_CHUAN_SEO_2026\\<Tap> (tự đặt tên file chuẩn SEO)")
    p_exp.add_argument("--lang", choices=["en", "vi"], default="en", help="Ngôn ngữ xuất SEO: en (<slug>.mp4) hoặc vi (<slug>-vi-review.mp4)")
    p_exp.add_argument("--slug", default=None, help="Tùy chọn ghi đè slug tên file SEO")
    p_exp.add_argument("--out", default=None, help="Đường dẫn file MP4 đầu ra thủ công (nếu không dùng --final-dir)")
    p_exp.add_argument("--no-archive", dest="archive_old", action="store_false", help="Không cất bản cũ vào _ARCHIVE_BAN_CU_YYYYMMDD")
    p_exp.add_argument("--dry-run-path", action="store_true", help="Chỉ kiểm tra đường dẫn & tên file SEO đầu ra, không render")
    p_exp.add_argument("--max-sec", type=float, default=None, help="Tùy chọn cắt thử N giây đầu để test nhanh")

    p_test = sub.add_parser("self-test", help="Chạy test tạo Draft + SRT vào thư mục tạm")
    p_test.add_argument("--out-dir", required=True, help="Thư mục tạm để tạo Draft test")

    args = parser.parse_args()
    if args.command == "check-env":
        cmd_check_env(args)
    elif args.command == "list-drafts":
        cmd_list_drafts(args)
    elif args.command == "build":
        cmd_build(args)
    elif args.command == "export-ffmpeg":
        cmd_export_ffmpeg(args)
    elif args.command == "self-test":
        cmd_self_test(args)


if __name__ == "__main__":
    main()
