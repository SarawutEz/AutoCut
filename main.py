"""
AutoCut — ตัดวิดีโออัตโนมัติสำหรับ CapCut
Automatically cut silence from videos and generate CapCut projects.

Usage:
    GUI Mode:  python main.py
    CLI Mode:  python main.py --cli -i video.mp4

Author: AutoCut Team
"""
import argparse
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_cli(args):
    """Run AutoCut in CLI mode."""
    from src.audio_analyzer import (
        check_ffmpeg, get_video_info, get_speech_segments, calculate_stats
    )
    from src.capcut_builder import create_capcut_project
    from src.utils import format_time

    # Check FFmpeg
    if not check_ffmpeg():
        print("❌ FFmpeg ไม่พบในระบบ กรุณาติดตั้ง FFmpeg ก่อนใช้งาน")
        print("   ดาวน์โหลดได้ที่: https://ffmpeg.org/download.html")
        sys.exit(1)

    # Check input file
    if not os.path.exists(args.input):
        print(f"❌ ไม่พบไฟล์: {args.input}")
        sys.exit(1)

    print("=" * 60)
    print("  ✂️  AutoCut — ตัดวิดีโออัตโนมัติสำหรับ CapCut")
    print("=" * 60)
    print()

    # Get video info
    print(f"📁 ไฟล์: {args.input}")
    video_info = get_video_info(args.input)
    print(f"📐 ขนาด: {video_info['width']}x{video_info['height']}")
    print(f"🎞️  FPS: {video_info['fps']}")
    print(f"⏱️  ความยาว: {format_time(video_info['duration'])}")
    print(f"🔊 มีเสียง: {'ใช่' if video_info['has_audio'] else 'ไม่มี'}")
    print()

    # Analyze silence
    print(f"🔍 กำลังวิเคราะห์เสียง...")
    print(f"   Threshold: {args.threshold} dB")
    print(f"   Min silence: {args.min_silence} วินาที")
    print(f"   Padding: {args.padding} วินาที")
    print()

    def on_progress(pct):
        bar_len = 40
        filled = int(bar_len * pct / 100)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"\r   [{bar}] {pct:.0f}%", end="", flush=True)

    segments = get_speech_segments(
        args.input,
        threshold_db=args.threshold,
        min_silence_duration=args.min_silence,
        padding=args.padding,
        progress_callback=on_progress
    )
    print()
    print()

    # Show stats
    stats = calculate_stats(args.input, segments)
    print(f"📊 ผลการวิเคราะห์:")
    print(f"   ความยาวเดิม:    {format_time(stats['original_duration'])}")
    print(f"   ความยาวหลังตัด: {format_time(stats['final_duration'])}")
    print(f"   ตัดออก:         {format_time(stats['removed_duration'])} ({stats['removed_percent']}%)")
    print(f"   จำนวนคลิป:     {stats['segment_count']}")
    print()

    # Generate project
    print("🚀 กำลังสร้างโปรเจกต์ CapCut...")
    output_dir = args.output if args.output else None
    project_path = create_capcut_project(
        video_path=args.input,
        speech_segments=segments,
        project_name=args.name,
        output_dir=output_dir,
        video_info=video_info
    )

    print(f"✅ สร้างโปรเจกต์สำเร็จ!")
    print(f"📂 ตำแหน่ง: {project_path}")
    print()
    print("💡 เปิด CapCut แล้วจะเห็นโปรเจกต์ใหม่ในหน้า Projects")
    print("=" * 60)


def run_gui():
    """Run AutoCut in GUI mode."""
    from src.gui import AutoCutApp
    app = AutoCutApp()
    app.mainloop()


def main():
    parser = argparse.ArgumentParser(
        description="✂️ AutoCut — ตัดวิดีโออัตโนมัติสำหรับ CapCut",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
ตัวอย่างการใช้งาน:
  python main.py                           # เปิด GUI
  python main.py --cli -i video.mp4        # CLI mode
  python main.py --cli -i video.mp4 -t -25 # ปรับ threshold
        """
    )

    parser.add_argument("--cli", action="store_true",
                        help="ใช้งานแบบ command line (ไม่เปิด GUI)")
    parser.add_argument("-i", "--input", type=str,
                        help="ไฟล์วิดีโอที่ต้องการตัด")
    parser.add_argument("-o", "--output", type=str, default=None,
                        help="ตำแหน่งบันทึกโปรเจกต์ (default: CapCut projects dir)")
    parser.add_argument("-n", "--name", type=str, default=None,
                        help="ชื่อโปรเจกต์ (default: AutoCut - <filename>)")
    parser.add_argument("-t", "--threshold", type=float, default=-30,
                        help="Silence threshold ใน dB (default: -30)")
    parser.add_argument("-s", "--min-silence", type=float, default=0.5,
                        help="ระยะเวลาเงียบขั้นต่ำเป็นวินาที (default: 0.5)")
    parser.add_argument("-p", "--padding", type=float, default=0.15,
                        help="Padding ก่อน/หลังจุดตัดเป็นวินาที (default: 0.15)")

    args = parser.parse_args()

    if args.cli:
        if not args.input:
            parser.error("CLI mode ต้องระบุไฟล์ input (-i)")
        run_cli(args)
    else:
        run_gui()


if __name__ == "__main__":
    main()
