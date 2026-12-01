---
name: antigravity-browser-controller
description: "Điều khiển trình duyệt (Cốc Cốc, Chrome) qua CDP/WebSocket: đa profile, nạp file ngầm, auto-post FB & chụp ảnh."
group: "Tự động hóa & Trình duyệt"
---

# Antigravity Omni-Browser Controller Skill

<!-- JAVIS_TRIGGER_ARCHIVE_START -->
## Khi nào dùng (Triggers & Ngữ cảnh kích hoạt đầy đủ)

> Điều khiển toàn năng mọi trình duyệt (Cốc Cốc, Chrome, Edge...) qua Omni-Browser Bridge (WebSocket & CDP). Hỗ trợ tự động hóa đa profile (default, profile_1, profile_2, work, marketing...), click, type, scroll, nạp file nhị phân ngầm qua CDP DOM.setFileInputFiles, tự động đăng bài viết kèm Ảnh/Video lên Facebook không cần Windows File Dialog, chụp ảnh màn hình bằng chứng, và duy trì kết nối 24/7 qua nhịp tim Keepalive. Kích hoạt khi người dùng muốn điều khiển trình duyệt, tự động hóa web, đăng bài Facebook, up video Facebook, hoặc thao tác đa profile.
<!-- JAVIS_TRIGGER_ARCHIVE_END -->

- **Nguồn gốc / Kho Git Upstream:** [ChromeDevTools/devtools-protocol & Puppeteer](https://github.com/ChromeDevTools/devtools-protocol) (`CDP & Browser Automation`)

Kỹ năng chuyên sâu điều khiển toàn diện mọi trình duyệt web (Cốc Cốc, Google Chrome, Microsoft Edge, Brave...) qua kiến trúc **Omni-Browser Bridge** (WebSocket Server `:8765` + REST API `:8766` + Chrome DevTools Protocol Native 1.3).

---

## 1. Năng Lực Cốt Lõi (Core Capabilities)

1. **Điều Phối Đa Profile & Đa Agent An Toàn (Multi-Agent Hybrid v3.0):**
   - **Tab Riêng Chống Ghi Đè (Isolated Agent Tab):** Khi Agent truyền `--agent <agent_id>` (hoặc biến môi trường `ANTIGRAVITY_AGENT_ID`), Bridge tự mở **tab nền riêng** (`active: false` ở chế độ `silent`) dành cho Agent đó — tuyệt đối KHÔNG ghi đè tab người dùng hay tab Agent khác (`409 TAB_OWNED_BY_OTHER_AGENT`).
   - **Hàng Đợi Tự Chờ FIFO Thông Minh:**
     - `silent` (chuột ẩn/CDP ngầm): tối đa **2 Agent chạy song song trên 2 tab riêng** trong cùng 1 profile; Agent thứ 3 trở lên **tự động dừng chờ theo hàng đợi FIFO** đến khi có slot trống.
     - `normal` (chuột thật/focus cửa sổ): **khóa độc quyền 1 Agent/profile**; mọi Agent khác tự động xếp hàng chờ cho tới khi `release` (hoặc hết `ttl=120s`).
   - **Tự Động Gỡ Debugger Chống Tràn RAM (`Auto-Detach Anti-OOM`):** Khi `release` hoặc hết `ttl`, Bridge tự gửi `cdp_detach` để tắt thanh *"started debugging this browser"*, tránh lỗi `Aw, Snap! Out of Memory`.
   - Nhận diện profile linh hoạt qua Popup Extension hoặc ánh xạ động trong `profile_map.json`.

2. **Nạp File Nhị Phân Ngầm Qua CDP Native (Bypass Sandbox):**
   - Nạp file Ảnh (`.jpg`, `.png`, `.webp`) hoặc Video (`.mp4`, `.mov`) trực tiếp từ ổ cứng vào `<input type="file">` của trang web qua lệnh CDP `DOM.setFileInputFiles`.
   - **Hoàn toàn không cần mở hộp thoại Windows File Chooser**, hoạt động trơn tru 100% kể cả khi cửa sổ thu nhỏ (minimize).

3. **Tự Động Đăng Bài Facebook 1 Chạm (Strict QA & Evidence Gate):**
   - Đăng bài viết kèm **ẢNH** hoặc **VIDEO** lên Facebook chỉ với 1 dòng lệnh.
   - Tự động định vị đúng Tab Facebook, lọc sạch các popup Messenger gây xung đột.
   - Cơ chế Strict QA: Quét DOM xác nhận sự xuất hiện của ảnh `blob:` hoặc thẻ `<video>` preview trước khi bấm nút "Đăng".
   - Tự động chụp ảnh màn hình nghiệm thu sau khi đăng bài xuất bản thành công.

4. **Duy Trì Kết Nối 24/7 (Keepalive):**
   - Vòng lặp Heartbeat 10 giây qua WebSocket kết hợp Chrome Alarms API đánh thức Service Worker của Extension, đảm bảo kết nối không bao giờ bị ngắt.

---

## 2. Cấu Trúc Thư Mục & Tài Nguyên Của Skill

```
%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\
├── SKILL.md                                 # Tài liệu định nghĩa kỹ năng (File này)
├── HUONG_DAN_KET_NOI_DA_PROFILE_CHROME.md   # Hướng dẫn chi tiết kết nối từng profile
│
├── extension\                               # Extension cài vào trình duyệt
│   ├── manifest.json                        # Manifest V3 (debugger, scripting, alarms...)
│   ├── background.js                        # Service Worker, CDP Bridge, Multi-Profile
│   ├── content.js                           # Content Script, DOM Inspector, Event Dispatch
│   ├── popup.html                           # Giao diện đặt tên Profile
│   ├── popup.js                             # Logic lưu Profile Name & Trạng thái Live
│   └── icons\                               # Bộ icon hiển thị trên trình duyệt
│
└── scripts\                                 # Bộ công cụ điều khiển & Server
    ├── server.py                            # Bridge Server đa luồng (WS :8765 + HTTP :8766)
    ├── profile_scanner.py                   # Dò mọi Profile Chrome/Cốc Cốc/Edge/Brave, bật Bridge & mở đúng Profile
    ├── session_recorder.py                  # Quay phim MP4 ngầm qua Silent CDP + FFmpeg & đẩy cửa sổ xuống nền
    ├── start_bridge.bat                     # File kích hoạt server nhanh
    ├── fb_auto_post.py                      # Tool tự động đăng Facebook (Ảnh/Video/Text)
    └── cli.py                               # Bộ lệnh điều khiển terminal đa năng
```

---

## 3. Hướng Dẫn Sử Dụng Nhanh (Dò & Kết Nối Mọi Profile)

### Bước 1: Tự động bật Bridge & Dò mọi Profile trên máy tính
```powershell
# Đảm bảo Bridge :8765/:8766 đang sống (chống lỗi trùng cổng 10048)
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\profile_scanner.py" --ensure-bridge

# Quét tất cả Profile Chrome / Cốc Cốc / Edge / Brave + trạng thái kết nối live
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\profile_scanner.py" --scan

# Mở & kết nối tự động bất kỳ Profile nào theo tên / email / thư mục (vd: "rjemma", "Profile 7")
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\profile_scanner.py" --open "rjemma"
```
*(Hoặc click đúp file `start_bridge.bat` để bật Bridge Server).*

### Bước 2: Nạp Extension vào Chrome / Cốc Cốc / Edge
1. Mở `chrome://extensions/` (hoặc `coccoc://extensions/`).
2. Bật **Developer mode** $\rightarrow$ Bấm **Load unpacked**.
3. Chọn thư mục `extension` của skill:  
   `%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\extension`
4. Bấm vào icon tiện ích trên thanh công cụ, đặt tên Profile (ví dụ: `default`, `profile_1`, `profile_2`, `work`) và bấm **Lưu Profile**.

---

## 4. Các Lệnh Đăng Bài Facebook Phổ Biến

### 1. Đăng bài kèm ẢNH trên Profile mặc định (`default`):
```powershell
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\fb_auto_post.py" `
  -p "default" `
  -i "C:\duong_dan_anh\banner_2026.jpg" `
  -c "Kiệt tác công nghệ Trí tuệ Nhân tạo 2026! 🚀🎨✨ #AI2026" `
  -o "ket_qua_anh.png"
```

### 2. Đăng bài kèm VIDEO trên Profile chỉ định (`profile_1`):
```powershell
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\fb_auto_post.py" `
  -p "profile_1" `
  -v "C:\duong_dan_video\video_demo.mp4" `
  -c "Trải nghiệm video hoạt cảnh AI Thế hệ mới! 🎬✨" `
  -o "ket_qua_video.png"
```

### 3. Đăng bài thuần VĂN BẢN (Text only):
```powershell
python "%USERPROFILE%\.gemini\config\skills\antigravity-browser-controller\scripts\fb_auto_post.py" `
  -p "default" `
  -c "Chúc mọi người một ngày làm việc tràn đầy năng lượng và hiệu quả!"
```

---

## 5. Các Lệnh Điều Khiển Trình Duyệt Qua CLI (`cli.py` v3.0 — Multi-Agent Safe)

```powershell
$PY  = "python"
$CLI = "$env:USERPROFILE\.gemini\config\skills\antigravity-browser-controller\scripts\cli.py"

# 1. Kiểm tra trạng thái & danh sách khóa/hàng đợi trên từng Profile
& $PY $CLI status
& $PY $CLI locks

# 2. Mở phiên Agent độc lập (tự mở tab nền riêng không đè tab người dùng / tự chờ hàng đợi FIFO nếu bận)
& $PY $CLI -p "infoasia" -a "qa_bot" --mode silent acquire --url "https://infoasia.vn"
& $PY $CLI -p "infoasia" -a "qa_bot" click -t "Liên hệ"
& $PY $CLI -p "infoasia" -a "qa_bot" screenshot -o "shot_qa.png"

# 3. Nhả khóa khi xong (TỰ ĐỘNG gỡ Chrome Debugger chống Aw, Snap! và gọi Agent kế tiếp)
& $PY $CLI -p "infoasia" -a "qa_bot" release              # Giữ tab, gỡ debugger
& $PY $CLI -p "infoasia" -a "qa_bot" release --close-tab  # Đóng luôn tab riêng của Agent

# 4. Hoặc gọi thẳng goto với --agent (tự acquire + mở tab riêng trong 1 bước)
& $PY $CLI -p "profile_2" -a "research_bot" goto "https://google.com"
& $PY $CLI -p "profile_2" -a "research_bot" release --close-tab

# 5. Xem danh sách tab kèm nhãn 🔒 [AGENT: ...] & gỡ debugger khẩn cấp
& $PY $CLI -p "infoasia" tabs
& $PY $CLI -p "infoasia" detach --all
```

---

## 6. Tài Liệu Tham Khảo Chi Tiết Đi Kèm

- [Hướng dẫn kết nối chi tiết từng Profile Chrome](./HUONG_DAN_KET_NOI_DA_PROFILE_CHROME.md)

---
*Kỹ năng Antigravity Omni-Browser Controller được đăng ký chính thức vào hệ thống Global Skills - 2026.*
