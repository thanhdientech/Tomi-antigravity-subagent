# SOP RENDER NHẠC NỀN TRỰC TIẾP TRÊN SUNO PREMIER CHÍNH CHỦ & LƯU CHỨNG CỨ BẢN QUYỀN 5 LỚP

> **Áp dụng bắt buộc cho 100% các kênh thuộc `team-youtube-factory` (Team 12).**
> **Cấm tuyệt đối** tạo nhạc nền qua dịch vụ Suno bên thứ 3 (relay/unofficial API) vì không có giấy phép sở hữu thương mại đứng tên chủ kênh khi xảy ra tranh chấp Content ID hoặc xét duyệt YPP.

---

## 1. Tài Khoản Suno Premier Chính Chủ & Hạn Mức Thực Tế

- **Gói đã thanh toán:** **Suno Premier (Annual)** — Hiệu lực **`28/11/2026 – 28/11/2027`** (`$201.60 USD` thanh toán ngày `28/11/2026`, quyền sở hữu thương mại 100%: `usage_plan_features: commercial_rights`).
- **Tài khoản sở hữu:** `<YOUR_SUNO_EMAIL>` · Suno Handle: `@<YOUR_SUNO_HANDLE>` · User ID: `8a138248-5a7c-46b4-a592-461dd2605355`.
- **Trình duyệt & Cầu kết nối cố định:** Chrome **`Profile 99`** (`SUNO`) · Khóa Omni-Browser Bridge (`http://127.0.0.1:8766`): **`Tai suno`**.
- **Chứng từ Stripe gốc (Kho tổng):** `E:\DIEN APP\Xây Kênh Youtube\_SUNO_PREMIER_COPYRIGHT_VAULT\`
  - Hóa đơn: `Invoice-<YOUR_SUNO_INVOICE_ID>.pdf` (`<YOUR_SUNO_INVOICE_ID>`)
  - Biên lai: `Receipt-<YOUR_SUNO_RECEIPT_ID>.pdf` (`<YOUR_SUNO_RECEIPT_ID>`)
- **Lưu ý hạn mức Suno v6 Premier (đã xác minh live qua API):**
  - Tạo nhạc: **10,000 credits/tháng** (~2,000 bài hát).
  - **Hạn mức mở khóa tải xuống (`download_usage`):** **`60` bài mở khóa/tháng** (`current_period_downloads_limit: 60`). Khi bài hát đã mở khóa (`is_download_unlocked: true`), có thể tải lại không giới hạn định dạng (`MP3`, `WAV`, `M4A`, `MP4`) bất cứ lúc nào mà không tốn thêm lượt.
  - **Mẹo tối ưu hạn mức 60 bài/tháng cho 6 kênh:** Mỗi lần Suno tạo sẽ ra 2 biến thể (~3–4 phút/bài) — chỉ bấm tải xuống (mở khóa) **1 biến thể hay nhất** cho mỗi phân đoạn cảnh, và ưu tiên bài dài `3:30–4:00` để 1 tập video 10–15 phút chỉ tốn `2–3` lượt tải (6 kênh × 12 tập/tháng ≈ 25–35 lượt, hoàn toàn dư sức trong trần 60 lượt/tháng).

---

## 2. Hai Quy Chuẩn Bắt Buộc Để Tra Cứu Bản Quyền Trong 1 Giây

### 2.1. Quy chuẩn Workspace riêng theo tên kênh (`1 Kênh = 1 Workspace`)
Trước khi bấm **Create**, **BẮT BUỘC** mở đúng Workspace của kênh đó qua URL `https://suno.com/create?wid=<workspace_id>` để bài hát sinh ra nằm gọn trong thư mục kênh:

| Kênh | Tên Suno Workspace | Workspace ID (`wid`) |
|---|---|---|
| KosmosGeist — Sleep Science | `KosmosGeist_Sleep_Science` | `361010c7-2284-426d-ba07-04e91995914c` |
| Every Myth Explained | `Every Myth Explained` | *(tra bằng `suno_premier_render.py --ensure-workspace "Every Myth Explained"`)* |
| Before Us Decoded | `Before_Us_Decoded` | *(tra bằng `--ensure-workspace "Before_Us_Decoded"`)* |
| Relics & Myths Forensics | `Relics & Myths Forensics` | *(tra bằng `--ensure-workspace "Relics & Myths Forensics"`)* |
| Kênh mới khác | `<Ten_Kenh_Sach>` | Tự động tạo bằng `--ensure-workspace "<Ten_Kenh_Sach>"` |

### 2.2. Quy chuẩn đặt tên bài nhạc trực tiếp trên Suno (`Song Title`)
Đặt thẳng vào ô **Title** trên Suno (không dấu hoặc gạch dưới sạch):
```text
<TenKenh>_<TenVideo>_Canh<XX>_den_Canh<YY>
```
**Ví dụ chuẩn:**
- `KosmosGeist_Ep01_EmptySpace_Canh01_den_Canh12`
- `EveryMythExplained_Ep09_RainedAllWeek_Canh01_den_Canh15`
- `BeforeUsDecoded_Ep04_IceAge_Canh16_den_Canh32`

---

## 3. Quy Trình Render & Tải Tự Động 1 Lệnh (`suno_premier_render.py`)

Dùng **Python313** (`python`):

```powershell
$PY = "python"
$SUNO = "%USERPROFILE%\.gemini\config\plugins\team-youtube-factory\scripts\suno_premier_render.py"

# 1. Đảm bảo Workspace theo tên kênh (tự tìm hoặc tạo mới)
& $PY $SUNO --ensure-workspace "KosmosGeist_Sleep_Science"

# 2. Render mới + tự đặt tên + tự tải MP3/WAV + tự kiểm ffprobe + tự đóng gói Chứng Cứ Bản Quyền 5 Lớp
& $PY $SUNO `
  --channel "KosmosGeist" `
  --workspace-name "KosmosGeist_Sleep_Science" `
  --video "Ep06_QuantumVacuum" `
  --scene-start 1 --scene-end 15 `
  --styles "54 BPM deep cosmic sleep ambient, warm analog synth pad, soft felt piano, low cello drone, instrumental, no vocals, no drums" `
  --format mp3 `
  --out-dir "E:\DIEN APP\...\4 am nhac sfx" `
  --episode-dir "E:\DIEN APP\...\src\Video\06_..." `
  --channel-evidence-dir "E:\DIEN APP\...\Channel_Branding\suno_commercial_license\evidence"

# 3. Đóng gói lại Chứng Cứ Bản Quyền 5 Lớp cho bài đã render & tải sẵn
& $PY $SUNO `
  --channel "KosmosGeist" `
  --workspace-name "KosmosGeist_Sleep_Science" `
  --video "Ep01_EmptySpace" `
  --scene-start 1 --scene-end 12 `
  --archive-only-song-id "7c68e1f8-13c1-4b16-a6ff-a0528a28eceb" `
  --existing-audio "E:\...\KosmosGeist_Ep01_EmptySpace_Canh01_den_Canh12.mp3"
```

### Selectors & Kỹ thuật lõi đã xác minh trên Suno v6 (`antigravity-browser-controller`):
1. **Chế độ Custom/Advanced:** Click `"Advanced"` / `"Nâng cao"`.
2. **Nhạc không lời 100% Instrumental:** Để trống hoàn toàn `div[aria-label='Lyrics editor']` + chèn `"instrumental, no vocals"` vào Styles (**KHÔNG** click lỏng chữ `"Instrumental"` vì dễ bấm nhầm thẻ Suno Studio).
3. **API nội bộ không bị CSP chặn:** Dùng `chrome.scripting.executeScript({ world: "MAIN" })` qua op `suno_premier_api` (`list_workspaces`, `create_workspace`, `list_feed`, `get_clip_full`, `get_billing_info`) lấy Clerk JWT hợp lệ trực tiếp từ phiên đăng nhập `Tai suno`.
4. **Tải file MP3/WAV gốc không mã hóa:** Luồng `.m4a` trên CloudFront bị Suno v6 mã hóa — **BẮT BUỘC** tải qua hộp thoại chính thức của trang `https://suno.com/song/<song_id>` bằng op `suno_ui_song_action` (`Tùy chọn khác` / `More Options` → `Tải xuống` / `Download` → chọn `MP3` hoặc `WAV` → bấm `Tải xuống` / `Download`), rồi luôn chạy `ffprobe` kiểm chứng `Exit code 0`.

---

## 4. Bộ Hồ Sơ Chứng Cứ Bản Quyền 5 Lớp (Tự Động Lưu Cho Mọi Bài Nhạc)

Mỗi khi tải xong 1 bài nhạc, `suno_premier_render.py` tự động lưu **3 bản sao đồng bộ** tại:
1. Kho tổng: `E:\DIEN APP\Xây Kênh Youtube\_SUNO_PREMIER_COPYRIGHT_VAULT\evidence\<song_id>\`
2. Kho bản quyền riêng của kênh: `<Kenh_Dir>\Channel_Branding\suno_commercial_license\evidence\<song_id>\`
3. Thư mục tập video dùng bài nhạc đó: `<Episode_Dir>\suno_copyright_evidence\<song_id>\`

**Gồm đủ 5 lớp chứng cứ pháp lý + kỹ thuật chặt chẽ (kháng cáo Content ID / duyệt YPP trong 30 giây):**

| Lớp | File chứng cứ | Bằng chứng pháp lý & kỹ thuật chứng minh |
|---|---|---|
| **Lớp 1** | `Invoice-<YOUR_SUNO_INVOICE_ID>.pdf` + `Receipt-<YOUR_SUNO_RECEIPT_ID>.pdf` | Chứng từ Stripe gốc xác nhận đã thanh toán gói **Suno Premier Annual** (`28/11/2026 – 28/11/2027`, `$201.60 USD`) đứng tên `<YOUR_SUNO_EMAIL>`. |
| **Lớp 2** | `raw_clip_metadata.json` + `raw_billing_snapshot.json` | Phản hồi JSON gốc từ server `studio-api.prod.suno.com` ghi rõ **`"ownership": {"ownership_reason": "subscribed"}`**, `"is_download_unlocked": true`, `"user_id"`, `"handle": "<YOUR_SUNO_HANDLE>"`, `"created_at"` nằm trong kỳ Premier, và `"usage_plan_features": ["commercial_rights"]`. |
| **Lớp 3** | `audio_sha256_ffprobe.json` | Mã băm mật mã **`SHA-256`** + thông số `ffprobe` (duration, `48000 Hz`, bitrate, dung lượng) của đúng file `.mp3`/`.wav` gốc tải từ Suno — khóa đối chứng bit-for-bit với âm thanh trong video YouTube. |
| **Lớp 4** | `suno_song_proof.png` | Ảnh chụp màn hình trực tiếp trang `https://suno.com/song/<song_id>` hiển thị tên bài hát chuẩn, tài khoản `@<YOUR_SUNO_HANDLE>` và giao diện Suno chính chủ. |
| **Lớp 5** | `CONTENT_ID_DISPUTE_READY_EN.txt` + `SUNO_PREMIER_LICENSE_MANIFEST.json` | Thư kháng cáo YouTube Content ID tiếng Anh **đã điền sẵn 100% mọi mã số** (Invoice, Receipt, Song UUID, URL, Creation UTC, SHA-256) — gặp khiếu nại là copy-paste gửi ngay, kèm sổ tra cứu tổng toàn nhà máy. |
