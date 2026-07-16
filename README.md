# ✂️ AutoCut — ตัดวิดีโออัตโนมัติสำหรับ CapCut

เครื่องมือ Python ที่วิเคราะห์เสียงในวิดีโอเพื่อตรวจจับช่วงเงียบ แล้วสร้างโปรเจกต์ CapCut ที่ตัดช่วงเงียบออกโดยอัตโนมัติ

## ✨ ฟีเจอร์

- 🔊 **ตรวจจับช่วงเงียบอัตโนมัติ** — ใช้ FFmpeg วิเคราะห์ระดับเสียง
- ✂️ **สร้างโปรเจกต์ CapCut** — สร้าง `draft_content.json` พร้อมเปิดใน CapCut
- 🎛️ **ปรับค่าได้** — Threshold, ระยะเวลาเงียบขั้นต่ำ, Padding
- 📊 **Timeline Preview** — ดูตัวอย่าง timeline ก่อนสร้างโปรเจกต์
- 🖥️ **GUI สวยงาม** — Dark mode ด้วย CustomTkinter
- ⌨️ **CLI Mode** — ใช้งานผ่าน command line ได้

## 📋 ความต้องการ

- **Python** 3.9+
- **FFmpeg** ติดตั้งในระบบ ([ดาวน์โหลด](https://ffmpeg.org/download.html))
- **CapCut Desktop** (International version)

## 🚀 การติดตั้ง

```bash
# Clone โปรเจกต์
git clone <repository-url>
cd AutoCut

# ติดตั้ง dependencies
pip install -r requirements.txt
```

### ติดตั้ง FFmpeg (Windows)
```bash
# ใช้ winget
winget install FFmpeg

# หรือใช้ choco
choco install ffmpeg
```

## 📖 วิธีใช้งาน

### GUI Mode (แนะนำ)
```bash
python main.py
```
1. กดปุ่ม **"เลือกไฟล์"** เพื่อเลือกวิดีโอ
2. ปรับ **พารามิเตอร์** ตามต้องการ
3. กดปุ่ม **"🔍 วิเคราะห์เสียง"**
4. ดู Timeline Preview และสถิติ
5. กดปุ่ม **"🚀 สร้างโปรเจกต์ CapCut"**
6. เปิด CapCut → โปรเจกต์จะปรากฏในหน้า Projects

### CLI Mode
```bash
# ใช้ค่า default
python main.py --cli -i video.mp4

# ปรับค่า threshold
python main.py --cli -i video.mp4 -t -25

# กำหนด output directory
python main.py --cli -i video.mp4 -o ./output

# ดู help
python main.py --help
```

## ⚙️ พารามิเตอร์

| พารามิเตอร์ | ค่า Default | คำอธิบาย |
|-------------|------------|----------|
| Threshold | -30 dB | ระดับเสียงที่ต่ำกว่านี้จะถือว่าเงียบ |
| Min Silence | 0.5 วินาที | ช่วงเงียบที่สั้นกว่านี้จะไม่ถูกตัด |
| Padding | 0.15 วินาที | ระยะห่างก่อน/หลังจุดตัด |

### คำแนะนำในการปรับค่า

- **วิดีโอพูดคนเดียว**: Threshold `-30dB`, Min Silence `0.5s`
- **สัมภาษณ์/พอดแคสต์**: Threshold `-35dB`, Min Silence `0.8s`
- **Gaming/มีเสียง background**: Threshold `-40dB`, Min Silence `1.0s`

## 📁 โครงสร้างโปรเจกต์

```
AutoCut/
├── main.py                  ← Entry point
├── requirements.txt         ← Dependencies
├── README.md               ← เอกสารนี้
└── src/
    ├── __init__.py
    ├── audio_analyzer.py    ← FFmpeg silence detection
    ├── capcut_builder.py    ← CapCut project JSON builder
    ├── gui.py               ← CustomTkinter GUI
    └── utils.py             ← Utility functions
```

## ⚠️ ข้อควรระวัง

- ใช้ได้กับ **CapCut International** (เวอร์ชันสากล) เท่านั้น
- **สำรองโปรเจกต์** CapCut ที่สำคัญก่อนใช้งาน
- Schema ของ CapCut อาจเปลี่ยนแปลงในเวอร์ชันใหม่

## 📄 License

MIT License
