#!/usr/bin/env python3
"""
Suno Premier Official Direct Render & 5-Layer Copyright Evidence Archiver
Thuoc plugin: team-youtube-factory (Team 12 — Nha May San Xuat YouTube Da Ngach)

Chay bang Python313:
  python

Chuc nang chinh:
  1. Dam bao Workspace rieng theo ten kenh tren Suno Premier (Profile 99 / Tai suno).
  2. Dat ten bai nhac dung chuan: <TenKenh>_<TenVideo>_Canh<XX>_den_Canh<YY>.
  3. Mo dung https://suno.com/create?wid=<workspace_id>, nhap Advanced Styles + Title,
     de trong Lyrics (nhac khong loi 100% Instrumental) va bam Create.
  4. Poll studio-api.prod.suno.com qua suno_premier_api den khi status == "complete".
  5. Tai file MP3/WAV chinh thuc tu giao dien /song/<uuid> (mo khoa ban quyen + tai ve may)
     va kiem dinh bang ffprobe + ma bam SHA-256.
  6. Dong goi & luu BO CHUNG CU BAN QUYEN 5 LOP (raw clip JSON co ownership=subscribed,
     raw billing JSON co Premier Plan + commercial_rights, SHA-256 + ffprobe JSON,
     anh chup man hinh trang bai hat, thu khang cao Content ID dien san + ghi so log_suno_track.py).
"""

import argparse
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BRIDGE_BASE = "http://127.0.0.1:8766"
DEFAULT_PROFILE = "Tai suno"
DOWNLOADS_DIR = Path(r"%USERPROFILE%\Downloads")
VAULT_DIR = Path(r"E:\DIEN APP\Xây Kênh Youtube\_SUNO_PREMIER_COPYRIGHT_VAULT")
LOG_SCRIPT = VAULT_DIR / "log_suno_track.py"
MANIFEST_PATH = VAULT_DIR / "SUNO_PREMIER_LICENSE_MANIFEST.json"
PROFILE_SCANNER = Path(
    r"%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\profile_scanner.py"
)

ACCOUNT_META = {
    "account_email": "<YOUR_SUNO_EMAIL>",
    "suno_handle": "<YOUR_SUNO_HANDLE>",
    "chrome_profile": "Profile 99 (SUNO)",
    "bridge_key": "Tai suno",
    "plan": "Suno Premier Annual (Nov 28, 2026 - Nov 28, 2027)",
    "invoice_number": "<YOUR_SUNO_INVOICE_ID>",
    "receipt_number": "<YOUR_SUNO_RECEIPT_ID>",
    "invoice_pdf": str(VAULT_DIR / "Invoice-<YOUR_SUNO_INVOICE_ID>.pdf"),
    "receipt_pdf": str(VAULT_DIR / "Receipt-<YOUR_SUNO_RECEIPT_ID>.pdf"),
}


def slugify(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", text.strip())
    return s.strip("_")


def build_suno_title(channel: str, video: str, scene_start: int, scene_end: int) -> str:
    return f"{slugify(channel)}_{slugify(video)}_Canh{scene_start:02d}_den_Canh{scene_end:02d}"


def ensure_bridge() -> None:
    try:
        with urllib.request.urlopen(f"{BRIDGE_BASE}/status", timeout=3) as resp:
            if resp.status == 200:
                return
    except Exception:
        pass
    if PROFILE_SCANNER.exists():
        subprocess.run([sys.executable, str(PROFILE_SCANNER), "--ensure-bridge"], check=False)
        time.sleep(2.5)


def call_bridge(action: str, profile: str = DEFAULT_PROFILE, timeout: int = 35, **kwargs) -> dict:
    payload = {"action": action, "profile": profile, **kwargs}
    req = urllib.request.Request(
        f"{BRIDGE_BASE}/action",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_ffprobe(audio_path: Path) -> dict:
    pr = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size,bit_rate,format_name:stream=codec_name,sample_rate,channels",
            "-of",
            "json",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(pr.stdout)


def ensure_workspace(workspace_name: str, profile: str = DEFAULT_PROFILE) -> dict:
    """Tim hoac tao moi Suno Workspace theo ten kenh, tra ve {id, name, created}."""
    call_bridge("goto", profile=profile, url="https://suno.com/create")
    time.sleep(3.0)
    res = call_bridge("suno_premier_api", profile=profile, subop="list_workspaces")
    projects = ((res.get("result") or {}).get("projects")) or []
    for p in projects:
        if (p.get("name") or "").strip().lower() == workspace_name.strip().lower():
            return {"id": p["id"], "name": p["name"], "created": False}

    # Tao workspace moi qua API hoac UI fallback
    cr = call_bridge("suno_premier_api", profile=profile, subop="create_workspace", name=workspace_name)
    proj = (cr.get("result") or {}).get("project") or {}
    if proj.get("id"):
        return {"id": proj["id"], "name": proj.get("name", workspace_name), "created": True}

    # UI fallback tren https://suno.com/me/workspaces
    call_bridge("goto", profile=profile, url="https://suno.com/me/workspaces")
    time.sleep(3.0)
    call_bridge("click", profile=profile, text="New Workspace")
    time.sleep(1.0)
    call_bridge(
        "type",
        profile=profile,
        selector="input[aria-label='New workspace name']",
        text=workspace_name,
        clear=True,
        press_enter=True,
    )
    time.sleep(2.5)
    res2 = call_bridge("suno_premier_api", profile=profile, subop="list_workspaces")
    for p in ((res2.get("result") or {}).get("projects")) or []:
        if (p.get("name") or "").strip().lower() == workspace_name.strip().lower():
            return {"id": p["id"], "name": p["name"], "created": True}
    raise RuntimeError(f"Khong tao/tim thay workspace '{workspace_name}' tren Suno.")


def trigger_render_in_workspace(
    workspace_id: str,
    suno_title: str,
    styles_prompt: str,
    profile: str = DEFAULT_PROFILE,
    wait_timeout: int = 180,
) -> list:
    """Mo dung workspace, dien Advanced Styles + Title, bam Create va doi complete."""
    ws_url = f"https://suno.com/create?wid={workspace_id}"
    call_bridge("goto", profile=profile, url=ws_url)
    time.sleep(4.0)

    before_res = call_bridge("suno_premier_api", profile=profile, subop="list_feed", workspaceId=workspace_id)
    before_clips = ((before_res.get("result") or {}).get("clips")) or []
    already_done = [
        c for c in before_clips
        if (c.get("title") or "").strip().lower() == suno_title.strip().lower()
        and c.get("status") == "complete"
    ]
    if already_done:
        print(f"[+] Tai su dung {len(already_done)} clip da render san cho '{suno_title}' (0 credit ton them)!")
        return already_done
    before_ids = {c["id"] for c in before_clips if c.get("id")}

    # Chuyen sang che do Advanced/Custom (ho tro ca EN/VI)
    r_adv = call_bridge("click", profile=profile, text="Advanced")
    if r_adv.get("status") != "ok":
        call_bridge("click", profile=profile, text="Nâng cao")
    time.sleep(1.0)

    # Nhap Styles (luon dam bao instrumental, no vocals neu chua co)
    clean_styles = styles_prompt.strip()
    if "instrumental" not in clean_styles.lower():
        clean_styles += ", instrumental, no vocals"
    call_bridge(
        "type",
        profile=profile,
        selector="textarea[aria-label='Styles'], textarea[aria-label='Phong cách'], textarea[placeholder*='style' i], textarea[placeholder*='phong cách' i]",
        text=clean_styles,
        clear=True,
    )
    time.sleep(0.5)

    # Nhap Song Title chuan: <TenKenh>_<TenVideo>_Canh<XX>_den_Canh<YY>
    call_bridge(
        "type",
        profile=profile,
        selector="input[placeholder*='title' i], input[placeholder*='tiêu đề' i], input[placeholder*='tên' i], input[placeholder*='bài' i]",
        text=suno_title,
        clear=True,
    )
    time.sleep(0.5)

    # Bam nut Create / Tao (uu tien chinh xac nut Create song / Tao bai hat de khong bam nham icon/sidebar)
    r_cr = call_bridge("click", profile=profile, selector="button[aria-label='Create song'], button[aria-label='Tạo bài hát']")
    if r_cr.get("status") != "ok":
        r_cr = call_bridge("click", profile=profile, text="Create")
    if r_cr.get("status") != "ok":
        call_bridge("click", profile=profile, text="Tạo")
    print(f"[*] Da bam Create bai '{suno_title}' trong Workspace {workspace_id}. Dang doi render...")

    deadline = time.time() + wait_timeout
    while time.time() < deadline:
        time.sleep(6.0)
        feed_res = call_bridge("suno_premier_api", profile=profile, subop="list_feed", workspaceId=workspace_id)
        clips = ((feed_res.get("result") or {}).get("clips")) or []
        new_clips = [
            c
            for c in clips
            if c.get("id") not in before_ids
            and (c.get("title") or "").strip().lower() == suno_title.strip().lower()
        ]
        done = [c for c in new_clips if c.get("status") == "complete"]
        if done:
            print(f"[+] Render hoan tat {len(done)} phien ban cho '{suno_title}'!")
            return done
        print(f"    ...dang doi Suno v6 render ({len(new_clips)} clip dang tao)")
    raise TimeoutError(f"Qua {wait_timeout}s ma bai '{suno_title}' chua complete.")


def download_official_audio(
    song_id: str,
    dest_path: Path,
    audio_format: str = "mp3",
    profile: str = DEFAULT_PROFILE,
    wait_seconds: int = 35,
) -> Path:
    """Tai file MP3/WAV chinh thuc tu trang https://suno.com/song/<song_id>."""
    call_bridge("goto", profile=profile, url=f"https://suno.com/song/{song_id}")
    time.sleep(3.5)

    before_files = {p.name: p.stat().st_mtime for p in DOWNLOADS_DIR.glob("*") if p.is_file()}
    fmt_q = "wav" if audio_format.lower() == "wav" else "mp3"
    api_expr = (
        f"(async () => {{"
        f" let tok = null;"
        f" if (window.Clerk && window.Clerk.session && typeof window.Clerk.session.getToken === 'function') tok = await window.Clerk.session.getToken();"
        f" if (!tok) {{ const m = document.cookie.match(/(?:^|;\\s*)__session(?:_[^=]+)?=([^;]+)/); if (m) tok = decodeURIComponent(m[1]); }}"
        f" const r = await fetch('https://suno.com/a/api/download/clip/{song_id}?format={fmt_q}', {{ headers: {{ Authorization: 'Bearer ' + tok }} }});"
        f" return JSON.stringify({{ status: r.status, body: await r.text() }});"
        f"}})()"
    )

    def _query_suno_s3_url():
        try:
            ev = call_bridge(
                "cdp_send",
                profile=profile,
                method="Runtime.evaluate",
                params={"expression": api_expr, "awaitPromise": True, "returnByValue": True},
            )
            val = ((ev.get("result") or {}).get("result") or {}).get("value") or "{}"
            parsed = json.loads(val)
            if parsed.get("status") == 200:
                body = json.loads(parsed.get("body") or "{}")
                if body.get("ok") and body.get("download_url"):
                    return body["download_url"], body
                return None, body
        except Exception:
            pass
        return None, {}

    # 0. Check if song is ALREADY unlocked via official API (0 UI clicks needed!)
    s3_url, api_body = _query_suno_s3_url()
    if not s3_url:
        # Open Download dialog reliably via suno_ui_song_action (handles hover + Enter + format click)
        ui_action = "download_wav" if fmt_q == "wav" else "download_mp3"
        call_bridge("suno_ui_song_action", profile=profile, songId=song_id, uiAction=ui_action)
        time.sleep(1.5)
        # If song is locked, real CDP click on 'Mở khóa & tải xuống' / 'Unlock & Download'
        for btn_lbl in ("Mở khóa & tải xuống", "Unlock & Download", "Tải xuống", "Download"):
            r_sub = call_bridge("click", profile=profile, text=btn_lbl)
            if r_sub.get("status") == "ok" and r_sub.get("role") != "menuitem" and r_sub.get("x") and r_sub.get("y"):
                x, y = r_sub["x"], r_sub["y"]
                call_bridge("cdp_send", profile=profile, method="Input.dispatchMouseEvent", params={"type": "mouseMoved", "x": x, "y": y})
                call_bridge("cdp_send", profile=profile, method="Input.dispatchMouseEvent", params={"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
                call_bridge("cdp_send", profile=profile, method="Input.dispatchMouseEvent", params={"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})
                break

    found = None
    for tick in range(wait_seconds):
        if s3_url:
            break
        time.sleep(1.5)
        for p in DOWNLOADS_DIR.glob("*"):
            if not p.is_file() or p.suffix.lower() in (".crdownload", ".tmp"):
                continue
            prev = before_files.get(p.name)
            if prev is None or p.stat().st_mtime > prev + 0.5:
                if p.suffix.lower() in (".mp3", ".wav", ".m4a"):
                    found = p
                    break
        if found:
            break
        if tick >= 1 and tick % 2 == 1:
            s3_url, _ = _query_suno_s3_url()
            if s3_url:
                break

    try:
        call_bridge("cdp_detach", profile=profile)
    except Exception:
        pass

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if found:
        shutil.copy2(found, dest_path)
        return dest_path
    if s3_url:
        req = urllib.request.Request(s3_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(dest_path, "wb") as out_f:
            out_f.write(resp.read())
        if dest_path.exists() and dest_path.stat().st_size > 100_000:
            return dest_path
        raise RuntimeError(f"Tai S3 URL that bai hoac file qua nho: {dest_path}")

    raise TimeoutError(f"Khong thay file .{audio_format} trong {DOWNLOADS_DIR} hoac S3 URL sau {wait_seconds}s.")


def capture_5layer_evidence(
    song_id: str,
    suno_title: str,
    channel: str,
    video: str,
    scene_start: int,
    scene_end: int,
    workspace_name: str,
    workspace_id: str,
    audio_path: Path,
    episode_dir: Path | None = None,
    channel_evidence_root: Path | None = None,
    profile: str = DEFAULT_PROFILE,
    capture_screenshot: bool = True,
) -> dict:
    """
    Dong goi BO CHUNG CU BAN QUYEN 5 LOP:
      Lop 1: Tham chieu Invoice <YOUR_SUNO_INVOICE_ID>.pdf + Receipt <YOUR_SUNO_RECEIPT_ID>.pdf
      Lop 2: raw_clip_metadata.json (ownership.ownership_reason='subscribed', is_download_unlocked=true)
             + raw_billing_snapshot.json (Premier Plan, commercial_rights)
      Lop 3: audio_sha256_ffprobe.json (van tay SHA-256 + ffprobe chi tiet)
      Lop 4: suno_song_proof.png (anh chup man hinh trang bai hat tren Suno Premier)
      Lop 5: CONTENT_ID_DISPUTE_READY_EN.txt (thu khang cao dien san) + log_suno_track.py
    """
    clip_res = call_bridge("suno_premier_api", profile=profile, subop="get_clip_full", songId=song_id)
    raw_clip = (clip_res.get("result") or {}).get("raw") or {}
    billing_res = call_bridge("suno_premier_api", profile=profile, subop="get_billing_info")
    raw_billing = (billing_res.get("result") or {}).get("billing") or {}

    probe_data = run_ffprobe(audio_path)
    file_sha256 = sha256_file(audio_path)
    created_at = raw_clip.get("created_at") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ownership = raw_clip.get("ownership") or {}
    tags_prompt = (raw_clip.get("metadata") or {}).get("tags") or ""

    audio_proof = {
        "song_id": song_id,
        "suno_title": suno_title,
        "suno_url": f"https://suno.com/song/{song_id}",
        "workspace_name": workspace_name,
        "workspace_id": workspace_id,
        "local_audio_file": str(audio_path),
        "file_size_bytes": audio_path.stat().st_size,
        "sha256": file_sha256,
        "ownership": ownership,
        "is_download_unlocked": raw_clip.get("is_download_unlocked"),
        "suno_user_id": raw_clip.get("user_id"),
        "suno_handle": raw_clip.get("handle"),
        "created_at_utc": created_at,
        "major_model_version": raw_clip.get("major_model_version"),
        "make_instrumental": (raw_clip.get("metadata") or {}).get("make_instrumental"),
        "billing_plan": (raw_billing.get("plan") or {}).get("name"),
        "billing_active": raw_billing.get("is_active"),
        "billing_renews_on": raw_billing.get("renews_on"),
        "download_usage_snapshot": raw_billing.get("download_usage"),
        "account_legal_meta": ACCOUNT_META,
        "ffprobe": probe_data,
        "archived_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    dispute_letter = f"""Subject: Commercial License & Ownership Proof — Suno Premier Original AI Audio Track

Hello YouTube Copyright / Content ID Review Team,

The background music used in this video was originally generated directly by us under an active paid Suno Premier Annual Subscription (valid Nov 28, 2026 – Nov 28, 2027), which grants full commercial ownership and monetization rights for all songs created while subscribed under Suno's Terms of Service.

Ownership & Cryptographic Verification Details:
- Suno Account Email: {ACCOUNT_META['account_email']}
- Suno Creator Handle / User ID: @{raw_clip.get('handle') or ACCOUNT_META['suno_handle']} ({raw_clip.get('user_id') or 'verified'})
- Subscription Plan: Suno Premier Annual (Active: {raw_billing.get('is_active')}, Renews: {raw_billing.get('renews_on') or '2027-11-28'})
- Server Ownership Flag: ownership_reason = "{ownership.get('ownership_reason', 'subscribed')}" | is_download_unlocked = {raw_clip.get('is_download_unlocked')}
- Official Stripe Invoice #: {ACCOUNT_META['invoice_number']}
- Official Stripe Receipt #: {ACCOUNT_META['receipt_number']} (Paid $201.60 USD on Nov 28, 2026)
- Suno Workspace Name / ID: {workspace_name} ({workspace_id})
- Original Suno Track Title: {suno_title}
- Original Suno Track UUID: {song_id}
- Original Suno Track URL: https://suno.com/song/{song_id}
- Track Creation Timestamp (UTC): {created_at}
- Model Version: Suno {raw_clip.get('major_model_version', 'v6')} (Instrumental: {(raw_clip.get('metadata') or {}).get('make_instrumental', True)})
- Original Downloaded Audio SHA-256: {file_sha256}
- Duration / Size: {probe_data.get('format', {}).get('duration')}s / {audio_path.stat().st_size:,} bytes

Full PDF copies of Stripe Invoice {ACCOUNT_META['invoice_number']} and Payment Receipt {ACCOUNT_META['receipt_number']}, plus raw Suno API ownership records and account screenshots, are archived and available immediately upon request. Please release this Content ID claim promptly.

Thank you,
Channel Owner ({channel})
"""

    screenshot_bytes = None
    if capture_screenshot:
        try:
            call_bridge("goto", profile=profile, url=f"https://suno.com/song/{song_id}")
            time.sleep(3.0)
            sc = call_bridge("screenshot", profile=profile, timeout=18, focus=False, format="png")
            if sc.get("status") == "ok" and sc.get("screenshot"):
                _, b64 = sc["screenshot"].split(",", 1)
                screenshot_bytes = base64.b64decode(b64)
        except Exception as e:
            print(f"[!] Bo qua screenshot (khong chan luu chung cu JSON): {e}")

    target_dirs = [VAULT_DIR / "evidence" / song_id]
    if channel_evidence_root:
        target_dirs.append(channel_evidence_root / song_id)
    if episode_dir:
        target_dirs.append(episode_dir / "suno_copyright_evidence" / song_id)

    saved_dirs = []
    for tdir in target_dirs:
        tdir.mkdir(parents=True, exist_ok=True)
        (tdir / "raw_clip_metadata.json").write_text(
            json.dumps(raw_clip, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (tdir / "raw_billing_snapshot.json").write_text(
            json.dumps(raw_billing, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (tdir / "audio_sha256_ffprobe.json").write_text(
            json.dumps(audio_proof, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (tdir / "CONTENT_ID_DISPUTE_READY_EN.txt").write_text(dispute_letter, encoding="utf-8")
        if screenshot_bytes:
            (tdir / "suno_song_proof.png").write_bytes(screenshot_bytes)
        saved_dirs.append(str(tdir))

    # Ghi vao so tong qua log_suno_track.py
    if LOG_SCRIPT.exists():
        cmd = [
            sys.executable,
            str(LOG_SCRIPT),
            "--channel",
            channel,
            "--video",
            video,
            "--scene-start",
            str(scene_start),
            "--scene-end",
            str(scene_end),
            "--song-id",
            song_id,
            "--prompt",
            tags_prompt,
            "--audio-file",
            str(audio_path),
        ]
        if episode_dir:
            cmd += ["--episode-dir", str(episode_dir)]
        subprocess.run(cmd, check=True)

    return {
        "song_id": song_id,
        "suno_title": suno_title,
        "sha256": file_sha256,
        "ownership_reason": ownership.get("ownership_reason"),
        "is_download_unlocked": raw_clip.get("is_download_unlocked"),
        "has_screenshot": screenshot_bytes is not None,
        "evidence_dirs": saved_dirs,
    }


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Suno Premier Direct Render + Workspace-per-Channel + 5-Layer Copyright Evidence Archiver"
    )
    ap.add_argument("--profile", default=DEFAULT_PROFILE, help="Omni-Browser profile key (mac dinh: Tai suno)")
    ap.add_argument("--ensure-workspace", default="", help="Chi tim/tao Workspace theo ten kenh roi in JSON")
    ap.add_argument("--channel", default="", help="Ten kenh, vd: KosmosGeist")
    ap.add_argument("--workspace-name", default="", help="Ten Workspace tren Suno (mac dinh dung --channel)")
    ap.add_argument("--video", default="", help="Ten video/tap, vd: Ep01_EmptySpace")
    ap.add_argument("--scene-start", type=int, default=1, help="Canh bat dau")
    ap.add_argument("--scene-end", type=int, default=12, help="Canh ket thuc")
    ap.add_argument("--styles", default="", help="Prompt phong cach am nhac (Styles)")
    ap.add_argument("--format", choices=["mp3", "wav"], default="mp3", help="Dinh dang tai ve (mp3 hoac wav)")
    ap.add_argument("--out-dir", default="", help="Thu muc luu file MP3/WAV tai ve")
    ap.add_argument("--episode-dir", default="", help="Thu muc tap video de ghi kem chung cu ban quyen")
    ap.add_argument("--channel-evidence-dir", default="", help="Thu muc luu chung cu trong Channel_Branding kenh")
    ap.add_argument(
        "--archive-only-song-id",
        default="",
        help="Khong render moi; chi dong goi Chung Cu Ban Quyen 5 Lop cho 1 song_id da tai ve",
    )
    ap.add_argument("--existing-audio", default="", help="Duong dan file MP3/WAV da tai (dung cung --archive-only-song-id)")
    ap.add_argument("--no-screenshot", action="store_true", help="Bo qua buoc chup anh trang bai hat")
    args = ap.parse_args()

    ensure_bridge()

    if args.ensure_workspace:
        ws = ensure_workspace(args.ensure_workspace, profile=args.profile)
        print(json.dumps(ws, ensure_ascii=False, indent=2))
        return

    if not (args.channel and args.video):
        ap.error("Can truyen --channel va --video (hoac dung --ensure-workspace).")

    suno_title = build_suno_title(args.channel, args.video, args.scene_start, args.scene_end)
    ws_name = args.workspace_name.strip() or slugify(args.channel)
    ws = ensure_workspace(ws_name, profile=args.profile)
    print(f"[+] Workspace '{ws['name']}' -> wid={ws['id']} (created={ws['created']})")
    print(f"[+] Ten bai nhac chuan Suno: {suno_title}")

    if args.archive_only_song_id:
        if not args.existing_audio:
            ap.error("Can truyen --existing-audio khi dung --archive-only-song-id.")
        audio_path = Path(args.existing_audio)
        assert audio_path.exists(), f"Khong thay file audio: {audio_path}"
        summary = capture_5layer_evidence(
            song_id=args.archive_only_song_id,
            suno_title=suno_title,
            channel=args.channel,
            video=args.video,
            scene_start=args.scene_start,
            scene_end=args.scene_end,
            workspace_name=ws["name"],
            workspace_id=ws["id"],
            audio_path=audio_path,
            episode_dir=Path(args.episode_dir) if args.episode_dir else None,
            channel_evidence_root=Path(args.channel_evidence_dir) if args.channel_evidence_dir else None,
            profile=args.profile,
            capture_screenshot=not args.no_screenshot,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return

    if not (args.styles and args.out_dir):
        ap.error("Can truyen --styles va --out-dir de render va tai nhac.")

    done_clips = trigger_render_in_workspace(
        workspace_id=ws["id"],
        suno_title=suno_title,
        styles_prompt=args.styles,
        profile=args.profile,
    )
    chosen = done_clips[0]
    song_id = chosen["id"]
    out_file = Path(args.out_dir) / f"{suno_title}.{args.format}"
    download_official_audio(song_id=song_id, dest_path=out_file, audio_format=args.format, profile=args.profile)
    summary = capture_5layer_evidence(
        song_id=song_id,
        suno_title=suno_title,
        channel=args.channel,
        video=args.video,
        scene_start=args.scene_start,
        scene_end=args.scene_end,
        workspace_name=ws["name"],
        workspace_id=ws["id"],
        audio_path=out_file,
        episode_dir=Path(args.episode_dir) if args.episode_dir else None,
        channel_evidence_root=Path(args.channel_evidence_dir) if args.channel_evidence_dir else None,
        profile=args.profile,
        capture_screenshot=not args.no_screenshot,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
