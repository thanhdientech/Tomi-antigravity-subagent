---
name: capcut-desktop-studio
description: "Dựng & tự động hóa CapCut Desktop (pyCapCut/VectCutAPI JSON Draft, J:\\CapCut Drafts) & CapCut Web Seedance 2.5 qua Omni-Browser v3.0."
---

# CapCut Desktop & Web Automation Studio (`capcut-desktop-studio`)

- **Phòng ban chủ quản:** Team 5 (`team-video-editing-motion`) — phối hợp `video-editor-ffmpeg` (LEADER) & `video-qa-verifier` (QA độc lập).
- **Nguồn gốc / Upstream Repos (đã kiểm định bảo mật Cổng 1):**
  - [sun-guannan/VectCutAPI](https://github.com/sun-guannan/VectCutAPI) (`Apache-2.0`, 11-tool CapCut MCP/API spec)
  - [GuanYixuan/pyCapCut](https://github.com/GuanYixuan/pyCapCut) (thư viện lõi Python dựng `draft_content.json` CapCut quốc tế)
  - [juliang8507/cli-anything-capcut](https://github.com/juliang8507/cli-anything-capcut) (`MIT`, khuôn mẫu CLI & 22 bug-fix cho `pyCapCut`)

---

## 1. Kiến Trúc & Tiêu Chí Thực Chiến Trên Máy INFOASIA

1. **Đường dẫn chuẩn đã tối ưu chống đầy ổ `C:\`:**
   - Thư mục Dự án (Drafts): `J:\CapCut Drafts\` (đã xác nhận `draft_content.json` là **JSON thuần không mã hóa** — `plain_json=True`).
   - Dữ liệu người dùng / Cache (`User Data`): đã gắn NTFS Junction `%USERPROFILE%\AppData\Local\CapCut\User Data` `<<===>>` `J:\CapCut_UserData` (`0 MB` phình vào `C:\`).
   - Thư mục cài đặt CapCut: `J:\Capcut\`.
2. **2 Đường Tự Động Hóa Bổ Trợ Nhau:**
   - **Đường A — CapCut Desktop (Dựng Project Draft JSON qua `pycapcut`):**
     - Dùng cho mọi nhu cầu dựng timeline chuyên nghiệp: ghép chuỗi clip/ảnh theo đúng giây, tách track giọng đọc TTS + nhạc nền Suno (tự hạ volume BGM & fade-in/out), nạp phụ đề `.SRT` đúng Safe-Zone, thêm chuyển cảnh/keyframe.
     - **Tuyệt đối không dùng chuột/phím cắt ghép timeline**; chỉ mở CapCut Desktop sau khi dựng xong Draft để xem trước hoặc bấm Export.
   - **Đường B — CapCut Web (`capcut.com/ai-creator-home` — Seedance 2.5 / Audio AI):**
     - Dùng **Omni-Browser Controller v3.0** (`--agent <ten_agent> --mode silent`) để bơm prompt tạo video Seedance 2.5 hàng loạt, nạp ảnh tham chiếu ngầm (`DOM.setFileInputFiles`), tải clip MP4 về máy rồi đưa vào Đường A hoặc FFmpeg ghép hoàn chỉnh.
     - Bắt buộc `release` ngay sau khi xong để gỡ Chrome Debugger (chống `Aw, Snap! Out of Memory`).

---

## 2. Công Cụ Thực Thi (`scripts/capcut_draft_cli.py`)

Luôn chạy bằng **Python313** (`python`):

```powershell
$PY  = "python"
$CLI = "%USERPROFILE%\.gemini\config\plugins\team-video-editing-motion\skills\capcut-desktop-studio\scripts\capcut_draft_cli.py"

# 1. Kiểm tra môi trường (pycapcut, Junction J:\CapCut_UserData, J:\CapCut Drafts, Bridge :8766)
& $PY $CLI check-env

# 2. Liệt kê các Project Draft đang có (kèm dung lượng, ngày sửa, trạng thái plain_json)
& $PY $CLI list-drafts

# 3. Dựng Project CapCut Desktop hoàn chỉnh từ file đặc tả JSON (video/ảnh + TTS + BGM + SRT)
& $PY $CLI build --spec "duong_dan\project_spec.json" --draft-root "J:\CapCut Drafts"

# 4. Dựng trọn bộ 2 Project YouTube PRO tách riêng EN & VI (Safe-Zone y=±0.82, 6 tracks, 0 che mặt)
$PRO = "%USERPROFILE%\.gemini\config\plugins\team-video-editing-motion\skills\capcut-desktop-studio\scripts\build_yt_bilingual_pro_draft.py"
& $PY $PRO --ep-dir "<Thu_Muc_Tap_Video>" --lang both

# 5. Xuất MP4 thẳng vào đúng thư mục FINAL chuẩn SEO (tự đặt tên <slug>.mp4 / <slug>-vi-review.mp4 & cất bản cũ vào FINAL\_ARCHIVE_BAN_CU_YYYYMMDD\)
& $PY $CLI export-ffmpeg --draft "J:\CapCut Drafts\EP05_EN_CLEAN" --final-dir "E:\...\FINAL\GOI_UPLOAD_YOUTUBE_CHUAN_SEO_2026\05_..." --lang en
& $PY $CLI export-ffmpeg --draft "J:\CapCut Drafts\EP05_VI_CLEAN" --final-dir "E:\...\FINAL\GOI_UPLOAD_YOUTUBE_CHUAN_SEO_2026\05_..." --lang vi

# 6. Tự kiểm định hoạt động tạo Draft sạch (không chạm vào Draft thật)
& $PY $CLI self-test --out-dir "C:\Temp\capcut_test"
```

> **Quy tắc hậu kỳ & xuất file (`CapCut-First, FFmpeg-Fallback` + `Strict FINAL Output Lock`):**
> - Luôn ưu tiên hoàn thiện hậu kỳ bằng **CapCut Desktop** trước (tách riêng EN/VI, mép trên `y = +0.82` cỡ `5.4–7.2`, mép dưới `y = -0.82` cỡ `4.8`, vá `mat.font_size = style.size`, **0 chữ ở vùng giữa `-0.78..+0.78`**). Chỉ fallback sang **FFmpeg** khi CapCut gặp sự cố kỹ thuật hoặc chạy batch tự động 100%.
> - **Bắt buộc xuất thành phẩm vào đúng thư mục `FINAL` của kênh/dự án** đúng tên file SEO (`<slug>.mp4` / `<slug>-vi-review.mp4`); tự cất bản cũ ra `FINAL\_ARCHIVE_BAN_CU_YYYYMMDD\` để giữ sạch gói upload SEO.

---

## 3. Quy Trình 4 Bước & Tiêu Chí Chống Lỗi (`pyCapCut` + `VectCutAPI`)

1. **Bước 1 — Kiểm tra môi trường & đầu vào (`check-env`):**
   - Xác nhận toàn bộ file media (`.mp4`, `.png`, `.mp3`, `.wav`, `.srt`) tồn tại, đường dẫn tuyệt đối rõ ràng, không dùng file `.srt` sai encoding (bắt buộc `utf-8` / `utf-8-sig`).
   - Xác nhận `J:\CapCut Drafts` còn tối thiểu `>= 5 GB` trống và Junction `User Data -> J:\CapCut_UserData` đang hoạt động.
2. **Bước 2 — Soạn Spec JSON & Khóa Tiêu Chí 11 Công Cụ (`references/capcut_criteria_and_api.md`):**
   - Tỷ lệ khung hình chuẩn: `1920x1080` (`16:9` YouTube) hoặc `1080x1920` (`9:16` Reels/TikTok/Shorts), `30fps`.
   - Khóa thứ tự track tường minh (`add_track` trước `add_segment`): `video_main` → `audio_voice` (`volume=1.0`) → `audio_bgm` (`volume=0.18..0.25`, `fade_in=1s`, `fade_out=2s`) → `text_sub` (neo Safe-Zone `transform_y=-0.65` cho `9:16` hoặc `-0.78` cho `16:9`).
   - **Tránh bẫy `tim("3000000")` của `pyCapCut`:** Luôn quy đổi thời gian sang microsecond nguyên (`int(round(seconds * 1_000_000))`) qua hàm `sec_to_us()` — cấm truyền chuỗi số trần không đơn vị vào `tim()`.
3. **Bước 3 — Dựng Draft & Không Phá Dữ Liệu Cũ:**
   - Khi cập nhật `root_meta_info.json` (nếu cần), luôn sao lưu `.bak_YYYYMMDD_HHMMSS` trước; cấm ghi đè đứt project đang làm khi chưa có `--allow-replace`.
   - Đóng CapCut Desktop trước khi ghi trực tiếp Draft mới (hoặc khởi động lại CapCut sau khi `script.save()`) để ứng dụng nạp đúng danh sách project.
4. **Bước 4 — QA Độc Lập (`video-qa-verifier`):**
   - Kiểm tra `draft_content.json` đọc lại bằng `json.load` thành công (`Exit code 0`), đếm đủ số segment video/audio/subtitle khớp Spec.
   - Khi xuất MP4 cuối cùng từ CapCut, chạy `ffprobe` + trích 2–3 frame PNG mở đọc trực tiếp bằng `read_file` để kiểm tra font tiếng Việt, lệch phụ đề và âm thanh.

---

## 4. Tài Liệu Tham Chiếu Nội Bộ
- [capcut_criteria_and_api.md](./references/capcut_criteria_and_api.md) — Bảng 11 công cụ chuẩn `VectCutAPI`, cấu trúc `project_spec.json`, bảng fix lỗi `pyCapCut` và mẫu lệnh CapCut Web Seedance 2.5.
