"""
YouTube Documentary PRO CapCut Draft Builder — Clean Safe-Zone Edition v2.2 (Team 5 x Team 12)
Fix triệt để bố cục CapCut 8.5 (kiểm chứng trực tiếp từ ảnh màn hình thật):
  1. Sửa bug pyCapCut hardcode `mat.font_size = 15.0` -> đồng bộ đúng `font_size = style.size` (4.8–7.2).
  2. Khóa VÙNG CẤM GIỮA MÀN HÌNH (`y in [-0.70, +0.70]`): 100% để trống cho nhân vật & cảnh quay!
  3. Gộp Hook + Chapter + Stat Callout vào ĐÚNG 1 Track mép trên (`TOP_BADGE`, `y = +0.82`, 1 dòng gọn không gãy chữ, 0 chồng chéo).
  4. Phụ đề đặt sát mép dưới (`SUB`, `y = -0.82`, `size = 4.8`, viền đen rõ + nền cực mỏng `alpha=0.38`).
  5. Tách sạch 2 dự án độc lập (`--lang en`, `--lang vi`, `--lang both`) chỉ 6 Track siêu gọn!
"""

import argparse
import datetime
import json
import os
import re
import shutil
import sys
import time
from PIL import Image
import pycapcut as cc

if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def ts_to_us(ts_str: str) -> int:
    h, m, s_ms = ts_str.strip().split(":")
    s, ms = s_ms.split(",")
    return ((int(h) * 3600 + int(m) * 60 + int(s)) * 1000 + int(ms)) * 1000


def parse_srt(path: str) -> list:
    with open(path, encoding="utf-8-sig") as f:
        txt = f.read().replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", txt.strip())
    cues = []
    for blk in blocks:
        lines = [l.strip() for l in blk.split("\n") if l.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d\d:\d\d:\d\d,\d\d\d)\s*-->\s*(\d\d:\d\d:\d\d,\d\d\d)", lines[1])
        if not m:
            continue
        cues.append({
            "idx": int(lines[0]) if lines[0].isdigit() else len(cues) + 1,
            "start_us": ts_to_us(m.group(1)),
            "end_us": ts_to_us(m.group(2)),
            "text": "\n".join(lines[2:]),
        })
    return cues


def build_single_lang_clean(
    ep_dir: str,
    lang: str,
    draft_root: str,
    draft_name: str,
    root_meta_path: str,
) -> dict:
    assert lang in ("en", "vi")
    is_vi = (lang == "vi")
    tag = "VI" if is_vi else "EN"

    vid_dir = os.path.join(ep_dir, "3 prompt video")
    voice_path = os.path.join(
        ep_dir,
        "5 srt",
        "05_When_Did_Humans_First_Start_Telling_Time_vi.mp3" if is_vi else "05_When_Did_Humans_First_Start_Telling_Time_en.mp3",
    )
    srt_path = os.path.join(
        ep_dir,
        "Video05_When_Did_Humans_First_Start_Telling_Time_VI_REVIEW.srt" if is_vi else "Video05_When_Did_Humans_First_Start_Telling_Time_EN_MASTER.srt",
    )
    bgm_path = os.path.join(ep_dir, "4 am nhac sfx", "00_Master_Documentary_BGM.mp3")
    sfx_dir = os.path.join(ep_dir, "4 am nhac sfx", "sfx_v3")
    thumb_src = os.path.join(ep_dir, "6 thumbnail va title", "THUMBNAIL_V2.png" if is_vi else "THUMBNAIL_V1.png")
    if not os.path.exists(thumb_src):
        thumb_src = os.path.join(ep_dir, "6 thumbnail va title", "THUMBNAIL_V1.png")

    cues = parse_srt(srt_path)
    assert len(cues) == 82, f"Expected 82 cues in {srt_path}, got {len(cues)}"
    total_us = cues[-1]["end_us"]

    # Unified single TOP_BADGE track (y = +0.82, ZERO center overlap, ZERO 2-layer collision!)
    # Format: (scene_idx, offset_s, dur_s, short_1line_text, rgb, size, is_hook)
    if not is_vi:
        top_badges = [
            (0,  0.20, 6.40, "30,000 YEARS BEFORE CLOCKS",                        (1.0, 0.88, 0.28), 7.2, True),
            (1,  0.30, 4.20, "5,000 YEARS?  THE FARMING CALENDAR MYTH",           (1.0, 0.55, 0.45), 5.6, False),
            (4,  0.30, 4.40, "10,000-YEAR SCOTTISH CALENDAR",                     (1.0, 0.88, 0.28), 5.8, False),
            (7,  0.30, 4.40, "CH. 02  •  NATURE'S SKY CLOCK (30,000 BP)",         (0.55, 0.90, 1.0), 5.5, False),
            (10, 0.30, 4.60, "ABRI BLANCHARD BONE  •  69 LUNAR PITS",             (1.0, 0.88, 0.28), 5.6, False),
            (15, 0.30, 4.60, "CH. 03  •  2023 LASCAUX CAVE CODE (13 MONTHS)",     (0.50, 0.94, 0.68), 5.5, False),
            (22, 0.30, 4.40, "CH. 04  •  THE 11-DAY LUNAR-SOLAR DRIFT",           (1.0, 0.65, 0.35), 5.5, False),
            (26, 0.30, 4.60, "CH. 05  •  WARREN FIELD, SCOTLAND (8000 BCE)",      (1.0, 0.88, 0.28), 5.5, False),
            (35, 0.30, 4.40, "CH. 06  •  NABTA PLAYA (5500 BCE)",                 (1.0, 0.88, 0.28), 5.5, False),
            (40, 0.30, 4.60, "CH. 07  •  WHY 24 HOURS? EGYPTIAN BASE-12",         (0.55, 0.90, 1.0), 5.5, False),
            (47, 0.30, 4.60, "CH. 08  •  KARNAK 70° WATER CLOCK (1400 BCE)",      (0.55, 0.90, 1.0), 5.5, False),
            (53, 0.30, 4.60, "CH. 09  •  BABYLONIAN BASE-60 (60 MIN / 60 SEC)",   (1.0, 0.88, 0.28), 5.5, False),
            (64, 0.30, 5.20, "CH. 10  •  30,000 YEARS OF TIME  |  SUBSCRIBE",     (1.0, 0.88, 0.28), 5.6, False),
        ]
    else:
        top_badges = [
            (0,  0.20, 6.20, "30.000 NĂM TRƯỚC KHI CÓ ĐỒNG HỒ",                   (1.0, 0.88, 0.28), 6.8, True),
            (1,  0.30, 4.00, "5.000 NĂM?  HIỂU LẦM VỀ LỊCH NÔNG NGHIỆP",          (1.0, 0.55, 0.45), 5.4, False),
            (4,  0.30, 4.20, "LỊCH SCOTLAND 10.000 NĂM TUỔI",                     (1.0, 0.88, 0.28), 5.6, False),
            (7,  0.30, 4.20, "CHƯƠNG 02  •  ĐỒNG HỒ MẶT TRĂNG (30.000 NĂM)",      (0.55, 0.90, 1.0), 5.4, False),
            (10, 0.30, 4.40, "XƯƠNG ABRI BLANCHARD  •  69 HỐ MẶT TRĂNG",          (1.0, 0.88, 0.28), 5.5, False),
            (15, 0.30, 4.40, "CHƯƠNG 03  •  GIẢI MÃ HANG LASCAUX (2023)",         (0.50, 0.94, 0.68), 5.4, False),
            (22, 0.30, 4.20, "CHƯƠNG 04  •  LỆCH 11 NGÀY ÂM – DƯƠNG LỊCH",        (1.0, 0.65, 0.35), 5.4, False),
            (26, 0.30, 4.40, "CHƯƠNG 05  •  WARREN FIELD, SCOTLAND (8000 TCN)",   (1.0, 0.88, 0.28), 5.4, False),
            (35, 0.30, 4.20, "CHƯƠNG 06  •  NABTA PLAYA (5500 TCN)",              (1.0, 0.88, 0.28), 5.4, False),
            (40, 0.30, 4.40, "CHƯƠNG 07  •  VÌ SAO CÓ 24 GIỜ? (AI CẬP)",          (0.55, 0.90, 1.0), 5.4, False),
            (47, 0.30, 4.40, "CHƯƠNG 08  •  ĐỒNG HỒ NƯỚC KARNAK 70° (1400 TCN)",  (0.55, 0.90, 1.0), 5.4, False),
            (53, 0.30, 4.40, "CHƯƠNG 09  •  TOÁN HỆ 60 BABYLON (60 PHÚT)",        (1.0, 0.88, 0.28), 5.4, False),
            (64, 0.30, 5.00, "CHƯƠNG 10  •  30.000 NĂM LÀM CHỦ THỜI GIAN",        (1.0, 0.88, 0.28), 5.5, False),
        ]

    chapter_scene_set = {7, 15, 22, 26, 35, 40, 47, 53, 64}

    sfx_by_scene = [
        (0,  0.10, "sfx_bass_drop.mp3",         0.40),
        (1,  0.10, "sfx_bass_drop.mp3",         0.32),
        (7,  0.00, "sfx_whoosh_transition.mp3", 0.36),
        (9,  0.10, "sfx_lab_scan.mp3",          0.32),
        (10, 0.10, "sfx_eureka_chime.mp3",      0.36),
        (15, 0.00, "sfx_bass_drop.mp3",         0.35),
        (22, 0.00, "sfx_whoosh_transition.mp3", 0.34),
        (26, 0.00, "sfx_eureka_chime.mp3",      0.36),
        (35, 0.00, "sfx_whoosh_transition.mp3", 0.34),
        (40, 0.00, "sfx_whoosh_transition.mp3", 0.34),
        (47, 0.00, "sfx_eureka_chime.mp3",      0.36),
        (53, 0.00, "sfx_bass_drop.mp3",         0.35),
        (64, 0.00, "sfx_whoosh_transition.mp3", 0.36),
    ]

    folder = cc.DraftFolder(draft_root)
    script = folder.create_draft(draft_name, 1920, 1080, fps=24, allow_replace=True)

    # 6 Ultra-Clean Tracks (Zero clutter, Zero center-screen overlap!)
    script.add_track(cc.TrackType.video, "VIDEO_82_SCENES",   relative_index=0)
    script.add_track(cc.TrackType.text,  f"SUB_{tag}",        relative_index=0, mute=False)
    script.add_track(cc.TrackType.text,  f"TOP_BADGE_{tag}",  relative_index=1, mute=False)
    script.add_track(cc.TrackType.audio, f"AUDIO_VOICE_{tag}", relative_index=0, mute=False)
    script.add_track(cc.TrackType.audio, "AUDIO_SFX_ACCENTS", relative_index=1, mute=False)
    script.add_track(cc.TrackType.audio, "AUDIO_BGM_SUNO",    relative_index=2, mute=False)

    # 1. VIDEO_82_SCENES + 9 Cross-Dissolve + 14 Subtle Ken Burns
    transitions_added = 0
    kenburns_added = 0
    for i in range(82):
        vp = os.path.join(vid_dir, f"SCENE_{i+1:02d}.mp4")
        assert os.path.exists(vp), f"Missing {vp}"
        slot_start = cues[i]["start_us"]
        slot_end = cues[i + 1]["start_us"] if i < 81 else cues[i]["end_us"]
        slot_dur = max(100_000, slot_end - slot_start)

        mat = cc.VideoMaterial(vp)
        src_dur = mat.duration
        if slot_dur <= src_dur:
            seg = cc.VideoSegment(mat, cc.trange(slot_start, slot_dur), source_timerange=cc.trange(0, slot_dur), volume=0.0)
        else:
            spd = max(0.5, src_dur / float(slot_dur))
            seg = cc.VideoSegment(mat, cc.trange(slot_start, slot_dur), source_timerange=cc.trange(0, src_dur), speed=spd, volume=0.0)

        if (i + 1) in chapter_scene_set:
            seg.add_transition(cc.TransitionType.叠化, duration=500_000)
            transitions_added += 1

        if i in (0, 1, 2, 3, 4) or i in chapter_scene_set:
            if i % 2 == 0:
                seg.add_keyframe(cc.KeyframeProperty.uniform_scale, 0, 1.00)
                seg.add_keyframe(cc.KeyframeProperty.uniform_scale, slot_dur, 1.05)
            else:
                seg.add_keyframe(cc.KeyframeProperty.uniform_scale, 0, 1.05)
                seg.add_keyframe(cc.KeyframeProperty.uniform_scale, slot_dur, 1.00)
            kenburns_added += 1

        script.add_segment(seg, "VIDEO_82_SCENES")

    # 2. TOP_BADGE (STRICTLY top bar y = +0.82, 1 clean line, compact size 5.4-7.2, ZERO center cover!)
    last_top_end = 0
    for sc_idx, off_s, dur_s, label, rgb, fsize, is_hook in top_badges:
        st_us = max(last_top_end + 150_000, cues[sc_idx]["start_us"] + int(round(off_s * 1_000_000)))
        du_us = int(round(dur_s * 1_000_000))
        if st_us + du_us > total_us:
            du_us = max(1_000_000, total_us - st_us)
        last_top_end = st_us + du_us

        seg = cc.TextSegment(
            label,
            cc.trange(st_us, du_us),
            font=None if is_vi else (cc.FontType.CINZEL if is_hook else cc.FontType.Montserrat),
            style=cc.TextStyle(
                size=fsize,
                bold=True,
                color=rgb,
                align=1,
                letter_spacing=1,
                auto_wrapping=False,  # Single crisp line, never breaks mid-word!
            ),
            clip_settings=cc.ClipSettings(transform_x=0.0, transform_y=0.82),
            border=cc.TextBorder(color=(0.0, 0.0, 0.0), width=32.0),
            background=cc.TextBackground(color="#0B0F18", style=1, alpha=0.62, round_radius=0.14, height=0.10, width=0.12),
        )
        seg.add_animation(cc.TextIntro.渐显 if not is_hook else cc.TextIntro.向上滑动, duration=400_000)
        seg.add_animation(cc.TextOutro.渐隐, duration=400_000)
        script.add_segment(seg, f"TOP_BADGE_{tag}")

    # 3. SUBTITLES (STRICTLY bottom bar y = -0.82, compact size 4.8, crisp border + subtle bar!)
    for i in range(82):
        slot_start = cues[i]["start_us"]
        slot_end = cues[i]["end_us"]
        if i < 81 and slot_end > cues[i + 1]["start_us"]:
            slot_end = cues[i + 1]["start_us"]
        dur = max(100_000, slot_end - slot_start)

        sub_seg = cc.TextSegment(
            cues[i]["text"],
            cc.trange(slot_start, dur),
            font=None if is_vi else cc.FontType.Montserrat,
            style=cc.TextStyle(
                size=4.8,
                bold=True,
                color=(1.0, 1.0, 1.0),
                align=1,
                auto_wrapping=True,
                max_line_width=0.78,
            ),
            clip_settings=cc.ClipSettings(transform_x=0.0, transform_y=-0.82),
            border=cc.TextBorder(color=(0.0, 0.0, 0.0), width=35.0),
            background=cc.TextBackground(color="#000000", style=1, alpha=0.40, round_radius=0.10, height=0.06, width=0.08),
        )
        script.add_segment(sub_seg, f"SUB_{tag}")

    # 4. VOICEOVER
    vmat = cc.AudioMaterial(voice_path)
    vdur = min(vmat.duration, total_us)
    script.add_segment(cc.AudioSegment(vmat, cc.trange(0, vdur), volume=1.0), f"AUDIO_VOICE_{tag}")

    # 5. SFX ACCENTS
    last_sfx_end = 0
    sfx_added = 0
    for sc_idx, off_s, sfx_file, sfx_vol in sfx_by_scene:
        sp = os.path.join(sfx_dir, sfx_file)
        assert os.path.exists(sp), f"Missing SFX: {sp}"
        smat = cc.AudioMaterial(sp)
        st_us = max(last_sfx_end + 80_000, cues[sc_idx]["start_us"] + int(round(off_s * 1_000_000)))
        if st_us + smat.duration <= total_us:
            script.add_segment(cc.AudioSegment(smat, cc.trange(st_us, smat.duration), volume=sfx_vol), "AUDIO_SFX_ACCENTS")
            last_sfx_end = st_us + smat.duration
            sfx_added += 1

    # 6. BGM SUNO
    bmat = cc.AudioMaterial(bgm_path)
    bdur = min(bmat.duration, total_us)
    bseg = cc.AudioSegment(bmat, cc.trange(0, bdur), source_timerange=cc.trange(0, bdur), volume=0.20)
    bseg.add_fade(1_500_000, 3_000_000)
    script.add_segment(bseg, "AUDIO_BGM_SUNO")

    script.save()

    # CRITICAL POST-PATCH: Fix pyCapCut's hardcoded `mat.font_size = 15.0` so CapCut 8.5 renders EXACT clean sizes!
    draft_dir = os.path.join(draft_root, draft_name)
    dc_path = os.path.join(draft_dir, "draft_content.json")
    with open(dc_path, "r", encoding="utf-8") as f:
        dc = json.load(f)

    max_fsize = 0.0
    for m in dc.get("materials", {}).get("texts", []):
        try:
            cj = json.loads(m.get("content", "{}"))
            styles = cj.get("styles") or []
            if styles and "size" in styles[0]:
                real_sz = float(styles[0]["size"])
                m["font_size"] = real_sz
                max_fsize = max(max_fsize, real_sz)
        except Exception:
            pass

    # Strict geometric QA assertion: ZERO text allowed in center character zone (-0.75 < y < +0.75)!
    center_violations = 0
    for tr in dc.get("tracks", []):
        if tr.get("type") == "text":
            for s in tr.get("segments", []):
                y = float((s.get("clip") or {}).get("transform", {}).get("y", 0.0))
                if abs(y) < 0.78:
                    center_violations += 1
    assert center_violations == 0, f"Center-screen text violations: {center_violations}"
    assert max_fsize <= 7.5, f"Font size too big: {max_fsize}"

    with open(dc_path, "w", encoding="utf-8") as f:
        json.dump(dc, f, ensure_ascii=False)

    # Cover + draft_meta_info.json
    cover_jpg = os.path.join(draft_dir, "draft_cover.jpg")
    if os.path.exists(thumb_src):
        Image.open(thumb_src).convert("RGB").save(cover_jpg, "JPEG", quality=90)

    now_us = int(time.time() * 1_000_000)
    dm_path = os.path.join(draft_dir, "draft_meta_info.json")
    with open(dm_path, "r", encoding="utf-8") as f:
        dm = json.load(f)
    dm["draft_name"] = draft_name
    dm["draft_fold_path"] = draft_dir.replace("\\", "/")
    dm["draft_root_path"] = draft_root
    dm["draft_cover"] = "draft_cover.jpg"
    dm["tm_draft_create"] = now_us
    dm["tm_draft_modified"] = now_us
    dm["tm_duration"] = total_us
    with open(dm_path, "w", encoding="utf-8") as f:
        json.dump(dm, f, ensure_ascii=False)

    mats = dc.get("materials", {})
    missing = [m.get("path") for m in (mats.get("videos", []) + mats.get("audios", [])) if not os.path.exists(m.get("path", ""))]
    assert len(missing) == 0, f"Missing media: {missing[:5]}"

    summary = {
        "lang": tag,
        "draft_name": draft_name,
        "draft_dir": draft_dir,
        "duration_sec": round(dc.get("duration", 0) / 1e6, 3),
        "tracks": len(dc.get("tracks", [])),
        "top_badges": len(top_badges),
        "subtitles": 82,
        "max_font_size": max_fsize,
        "center_zone_violations": center_violations,
        "transitions": transitions_added,
        "ken_burns": kenburns_added,
        "sfx": sfx_added,
        "missing_files": 0,
    }
    print(f"[PASS] {tag} CLEAN PRO => {json.dumps(summary, ensure_ascii=False)}")
    return summary


def register_in_root_meta(draft_root: str, draft_names: list, root_meta_path: str):
    if not os.path.exists(root_meta_path):
        return
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(root_meta_path, f"{root_meta_path}.bak_{ts}")
    with open(root_meta_path, "r", encoding="utf-8") as f:
        rm = json.load(f)
    store = [x for x in rm.get("all_draft_store", []) if x.get("draft_name") not in draft_names]
    now_us = int(time.time() * 1_000_000)
    new_entries = []
    for idx, name in enumerate(draft_names):
        ddir = os.path.join(draft_root, name)
        with open(os.path.join(ddir, "draft_meta_info.json"), encoding="utf-8") as f:
            dm = json.load(f)
        with open(os.path.join(ddir, "draft_content.json"), encoding="utf-8") as f:
            dc = json.load(f)
        mats = dc.get("materials", {})
        mbytes = sum(os.path.getsize(m["path"]) for m in (mats.get("videos", []) + mats.get("audios", [])) if os.path.exists(m.get("path", "")))
        fold_slash = ddir.replace("\\", "/")
        new_entries.append({
            "cloud_draft_cover": False,
            "cloud_draft_sync": False,
            "draft_cloud_last_action_download": False,
            "draft_cloud_purchase_info": "",
            "draft_cloud_template_id": "",
            "draft_cloud_tutorial_info": "",
            "draft_cloud_videocut_purchase_info": "",
            "draft_cover": f"{fold_slash}\\draft_cover.jpg",
            "draft_fold_path": fold_slash,
            "draft_id": dm.get("draft_id"),
            "draft_is_ai_shorts": False,
            "draft_is_cloud_temp_draft": False,
            "draft_is_infinite_canvas_draft": False,
            "draft_is_invisible": False,
            "draft_is_pippit_draft": False,
            "draft_is_web_article_video": False,
            "draft_json_file": f"{fold_slash}\\draft_content.json",
            "draft_name": name,
            "draft_new_version": "",
            "draft_root_path": draft_root,
            "draft_timeline_materials_size": mbytes,
            "draft_type": "",
            "draft_web_article_video_enter_from": "",
            "pippit_avatar_url": "",
            "pippit_extra_info": "",
            "pippit_id": "",
            "pippit_user_name": "",
            "streaming_edit_draft_ready": True,
            "tm_draft_cloud_completed": "",
            "tm_draft_cloud_entry_id": -1,
            "tm_draft_cloud_modified": 0,
            "tm_draft_cloud_parent_entry_id": -1,
            "tm_draft_cloud_space_id": -1,
            "tm_draft_cloud_user_id": -1,
            "tm_draft_create": now_us - idx * 1000,
            "tm_draft_modified": now_us - idx * 1000,
            "tm_draft_removed": 0,
            "tm_duration": dc.get("duration", 0),
        })
    rm["all_draft_store"] = new_entries + store
    with open(root_meta_path, "w", encoding="utf-8") as f:
        json.dump(rm, f, ensure_ascii=False)
    print(f"[META] Registered {draft_names} at positions #1..#{len(draft_names)}")


def main():
    p = argparse.ArgumentParser(description="Build Clean Safe-Zone EN & VI CapCut Drafts (Team 5 x Team 12)")
    p.add_argument("--ep-dir", required=True)
    p.add_argument("--lang", choices=["en", "vi", "both"], default="both")
    p.add_argument("--draft-root", default=r"J:\CapCut Drafts")
    p.add_argument("--en-name", default="EP05_EN_CLEAN")
    p.add_argument("--vi-name", default="EP05_VI_CLEAN")
    p.add_argument("--root-meta", default=r"J:\CapCut_UserData\Projects\com.lveditor.draft\root_meta_info.json")
    args = p.parse_args()

    built = []
    if args.lang in ("en", "both"):
        build_single_lang_clean(args.ep_dir, "en", args.draft_root, args.en_name, args.root_meta)
        built.append(args.en_name)
    if args.lang in ("vi", "both"):
        build_single_lang_clean(args.ep_dir, "vi", args.draft_root, args.vi_name, args.root_meta)
        built.append(args.vi_name)
    register_in_root_meta(args.draft_root, built, args.root_meta)


if __name__ == "__main__":
    main()
