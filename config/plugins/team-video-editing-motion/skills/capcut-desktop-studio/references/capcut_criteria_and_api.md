# Tiêu Chí & Đặc Tả API CapCut Desktop + Web (`capcut-desktop-studio`)

Tổng hợp chuẩn hóa từ `sun-guannan/VectCutAPI` (`Apache-2.0`), `GuanYixuan/pyCapCut`, và `juliang8507/cli-anything-capcut` (`MIT`) cho Team 5 (`team-video-editing-motion`).

---

## 1. Tiêu Chí 11 Năng Lực Cốt Lõi (Chuẩn `VectCutAPI`)

| # | Năng lực | Tham số chuẩn | Ghi chú thực chiến |
| :-: | :--- | :--- | :--- |
| 1 | `create_draft` | `name`, `width`, `height`, `fps` | `1920x1080` (YouTube) hoặc `1080x1920` (Shorts/Reels), `30fps` |
| 2 | `add_video` | `path`, `start_sec`, `duration_sec`, `volume`, `speed` | Dùng `sec_to_us()` đổi sang microsecond nguyên |
| 3 | `add_image` | `path`, `start_sec`, `duration_sec`, `scale` | Hỗ trợ ghép ảnh tĩnh kèm keyframe Ken Burns |
| 4 | `add_audio` | `path`, `start_sec`, `duration_sec`, `volume`, `fade_in_sec`, `fade_out_sec` | Voice `1.0`, BGM Suno `0.18–0.25` + fade `1s/2s` |
| 5 | `add_subtitle` | `srt_path`, `font_size`, `color`, `transform_y` | File `.SRT` bắt buộc `utf-8` / `utf-8-sig` |
| 6 | `add_text` | `text`, `start_sec`, `duration_sec`, `font_size`, `color`, `transform_y` | Chữ tiêu đề / Hook 0–5s đầu |
| 7 | `add_transition` | `type`, `duration_sec` | Gắn vào segment đứng **trước** điểm chuyển cảnh |
| 8 | `add_keyframe` | `property`, `time_sec`, `value` | `scale_x`, `scale_y`, `position_x`, `position_y`, `alpha` |
| 9 | `add_effect` | `effect_id`, `start_sec`, `duration_sec` | Chỉ dùng ID hiệu ứng đã kiểm chứng trong CapCut |
| 10 | `add_sticker` | `resource_id`, `start_sec`, `duration_sec` | Không lạm dụng che phụ đề Safe-Zone |
| 11 | `save_draft` | `draft_root` | Lưu `draft_content.json` + kiểm định JSON hợp lệ |

---

## 2. Mẫu File Đặc Tả `project_spec.json` Cho `capcut_draft_cli.py build`

```json
{
  "name": "Demo_CapCut_Auto_01",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "allow_replace": true,
  "videos": [
    {
      "path": "E:/Du_An/clip_01.mp4",
      "start_sec": 0.0,
      "duration_sec": 5.0,
      "volume": 0.0
    },
    {
      "path": "E:/Du_An/clip_02.mp4",
      "start_sec": 5.0,
      "duration_sec": 5.0,
      "volume": 0.0
    }
  ],
  "audios": [
    {
      "track": "voice",
      "path": "E:/Du_An/voice.mp3",
      "start_sec": 0.0,
      "duration_sec": 10.0,
      "volume": 1.0
    },
    {
      "track": "bgm",
      "path": "E:/Du_An/suno_bgm.mp3",
      "start_sec": 0.0,
      "duration_sec": 10.0,
      "volume": 0.2,
      "fade_in_sec": 1.0,
      "fade_out_sec": 2.0
    }
  ],
  "srt": {
    "path": "E:/Du_An/sub.srt",
    "font_size": 7.0,
    "transform_y": -0.65
  },
  "texts": [
    {
      "text": "HOOK 3 GIÂY ĐẦU",
      "start_sec": 0.0,
      "duration_sec": 3.0,
      "font_size": 10.0,
      "color": [1.0, 0.9, 0.0],
      "transform_y": 0.55
    }
  ]
}
```

---

## 3. Các Lỗi Kinh Điển Của `pyCapCut` Cần Chặn Từ Đầu
1. **Lỗi `tim("3000000")` trả về `0`:** Không truyền chuỗi số trần vào `tim()`; luôn dùng microsecond nguyên `int(round(sec * 1_000_000))` và `cc.trange(start_us, dur_us)`.
2. **Lỗi thiếu track khi thêm segment:** Luôn gọi `script.add_track(cc.TrackType.video, "video_main")`, `script.add_track(cc.TrackType.audio, "voice")`, `script.add_track(cc.TrackType.audio, "bgm")`, `script.add_track(cc.TrackType.text, "text_main")` tường minh trước khi `add_segment`.
3. **Lỗi xung đột file khi CapCut đang mở:** Đóng CapCut Desktop trước khi ghi đè Draft cùng tên, hoặc tạo Draft với tên mới rồi mở lại CapCut.
4. **Lỗi phình ổ `C:\`:** Luôn kiểm tra `capcut_draft_cli.py check-env` xác nhận Junction `User Data -> J:\CapCut_UserData` còn sống.

---

## 4. Phối Hợp CapCut Web (Seedance 2.5) Qua Omni-Browser v3.0
```powershell
$PY  = "python"
$CLI = "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\cli.py"

# Mở phiên Agent riêng trên Profile 7 (không đè tab đang làm việc)
& $PY $CLI -p "7" -a "capcut_seedance_bot" --mode silent acquire --url "https://www.capcut.com/ai-creator-home"
# ... nhập prompt / upload ảnh tham chiếu / tải clip MP4 ...
& $PY $CLI -p "7" -a "capcut_seedance_bot" release
```
