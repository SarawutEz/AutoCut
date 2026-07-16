"""
gui.py — Premium Desktop GUI for AutoCut using CustomTkinter
Modern dark theme with timeline preview and smooth animations.
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.audio_analyzer import (
    check_ffmpeg, get_video_info, get_speech_segments, calculate_stats
)
from src.capcut_builder import create_capcut_project
from src.utils import format_time, format_file_size, get_file_size, get_capcut_projects_dir


# ──────────────────────────────────────────────────
#  Color Palette & Theme
# ──────────────────────────────────────────────────
COLORS = {
    "bg_dark":       "#0D0D0D",
    "bg_card":       "#1A1A2E",
    "bg_card_hover": "#1F1F3A",
    "bg_input":      "#16213E",
    "accent":        "#6C63FF",
    "accent_hover":  "#5A52D5",
    "accent_glow":   "#7B73FF",
    "success":       "#00D68F",
    "warning":       "#FFB800",
    "danger":        "#FF3D71",
    "text_primary":  "#EAEAEA",
    "text_secondary":"#8892B0",
    "text_muted":    "#4A5568",
    "border":        "#2D2D4A",
    "timeline_speech": "#6C63FF",
    "timeline_silence": "#1A1A2E",
    "timeline_bg":   "#0F0F1A",
}


class TimelineCanvas(ctk.CTkFrame):
    """Custom timeline visualization showing speech vs silence segments."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLORS["timeline_bg"],
                         corner_radius=12, height=100, **kwargs)
        self.segments = []
        self.duration = 0
        self.canvas = None
        self._build()

    def _build(self):
        from tkinter import Canvas
        self.canvas = Canvas(
            self, bg=COLORS["timeline_bg"],
            highlightthickness=0, height=80
        )
        self.canvas.pack(fill="x", padx=12, pady=10)
        self.canvas.bind("<Configure>", self._on_resize)

        # Label
        self.info_label = ctk.CTkLabel(
            self, text="ลากไฟล์วิดีโอมาวาง หรือกดปุ่มเลือกไฟล์",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"]
        )
        self.info_label.place(relx=0.5, rely=0.5, anchor="center")

    def _on_resize(self, event=None):
        self.draw()

    def set_data(self, segments, duration):
        """Set speech segments and total duration for visualization."""
        self.segments = segments
        self.duration = duration
        self.info_label.place_forget()
        self.draw()

    def clear(self):
        """Clear the timeline."""
        self.segments = []
        self.duration = 0
        if self.canvas:
            self.canvas.delete("all")
        self.info_label.place(relx=0.5, rely=0.5, anchor="center")

    def draw(self):
        """Draw the timeline visualization."""
        if not self.canvas or not self.segments or self.duration <= 0:
            return

        self.canvas.delete("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        if w < 10:
            return

        padding = 8
        bar_y = 10
        bar_h = h - 20
        usable_w = w - (padding * 2)

        # Draw background bar (silence)
        self.canvas.create_rectangle(
            padding, bar_y, w - padding, bar_y + bar_h,
            fill=COLORS["timeline_silence"],
            outline=COLORS["border"],
            width=1
        )

        # Draw speech segments
        for start, end in self.segments:
            x1 = padding + (start / self.duration) * usable_w
            x2 = padding + (end / self.duration) * usable_w
            # Gradient-like effect with rounded corners
            self.canvas.create_rectangle(
                x1, bar_y + 2, x2, bar_y + bar_h - 2,
                fill=COLORS["timeline_speech"],
                outline="",
                width=0
            )
            # Glow effect on top
            self.canvas.create_rectangle(
                x1, bar_y + 2, x2, bar_y + 6,
                fill=COLORS["accent_glow"],
                outline="",
                width=0
            )

        # Time markers
        num_markers = min(10, max(2, int(w / 100)))
        for i in range(num_markers + 1):
            t = (self.duration / num_markers) * i
            x = padding + (t / self.duration) * usable_w
            self.canvas.create_line(
                x, bar_y + bar_h, x, bar_y + bar_h + 4,
                fill=COLORS["text_muted"], width=1
            )
            self.canvas.create_text(
                x, bar_y + bar_h + 12,
                text=format_time(t)[:8],
                fill=COLORS["text_muted"],
                font=("Consolas", 7),
                anchor="n"
            )


class StatCard(ctk.CTkFrame):
    """Small card showing a single statistic."""

    def __init__(self, master, icon, label, value="—", **kwargs):
        super().__init__(master, fg_color=COLORS["bg_card"],
                         corner_radius=10, **kwargs)

        self.icon_label = ctk.CTkLabel(
            self, text=icon, font=ctk.CTkFont(size=20),
            text_color=COLORS["accent"]
        )
        self.icon_label.pack(pady=(10, 2))

        self.value_label = ctk.CTkLabel(
            self, text=value,
            font=ctk.CTkFont(family="Consolas", size=16, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        self.value_label.pack()

        self.desc_label = ctk.CTkLabel(
            self, text=label,
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_secondary"]
        )
        self.desc_label.pack(pady=(0, 10))

    def set_value(self, value):
        self.value_label.configure(text=str(value))


class AutoCutApp(ctk.CTk):
    """Main application window for AutoCut."""

    def __init__(self):
        super().__init__()

        # ── Window Setup ──
        self.title("✂️ AutoCut — ตัดวิดีโออัตโนมัติสำหรับ CapCut")
        self.geometry("920x780")
        self.minsize(800, 700)
        self.configure(fg_color=COLORS["bg_dark"])

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # State
        self.video_path = None
        self.video_info = None
        self.speech_segments = None
        self.is_processing = False

        self._build_ui()
        self._check_dependencies()

    # ──────────────────────────────────────────
    #  UI Construction
    # ──────────────────────────────────────────
    def _build_ui(self):
        # Scrollable main container
        self.main_frame = ctk.CTkScrollableFrame(
            self, fg_color=COLORS["bg_dark"],
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["accent"]
        )
        self.main_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self._build_header()
        self._build_file_section()
        self._build_parameters_section()
        self._build_timeline_section()
        self._build_stats_section()
        self._build_action_section()
        self._build_status_bar()

    def _build_header(self):
        """App header with title and subtitle."""
        header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        title = ctk.CTkLabel(
            header,
            text="✂️  AutoCut",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        title.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            header,
            text="ตัดช่วงเงียบอัตโนมัติ → สร้างโปรเจกต์ CapCut พร้อมใช้งาน",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(anchor="w", pady=(2, 0))

    def _build_file_section(self):
        """File selection area."""
        card = ctk.CTkFrame(self.main_frame, fg_color=COLORS["bg_card"], corner_radius=14)
        card.pack(fill="x", padx=24, pady=(12, 6))

        label = ctk.CTkLabel(
            card, text="📁  เลือกไฟล์วิดีโอ",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        label.pack(anchor="w", padx=16, pady=(14, 6))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(0, 14))

        self.file_entry = ctk.CTkEntry(
            row, placeholder_text="เลือกไฟล์วิดีโอ (.mp4, .mov, .avi, .mkv) ...",
            font=ctk.CTkFont(size=12),
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            height=40,
            corner_radius=8
        )
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.browse_btn = ctk.CTkButton(
            row, text="เลือกไฟล์",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            height=40, width=110,
            corner_radius=8,
            command=self._browse_file
        )
        self.browse_btn.pack(side="right")

        # File info label
        self.file_info_label = ctk.CTkLabel(
            card, text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self.file_info_label.pack(anchor="w", padx=16, pady=(0, 10))

    def _build_parameters_section(self):
        """Parameter sliders for silence detection."""
        card = ctk.CTkFrame(self.main_frame, fg_color=COLORS["bg_card"], corner_radius=14)
        card.pack(fill="x", padx=24, pady=6)

        label = ctk.CTkLabel(
            card, text="⚙️  ตั้งค่าพารามิเตอร์",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        label.pack(anchor="w", padx=16, pady=(14, 10))

        # Threshold slider
        self.threshold_var = ctk.DoubleVar(value=-30)
        self._make_slider(
            card,
            "🔊  Silence Threshold (dB)",
            "ระดับเสียงที่ต่ำกว่านี้จะถือว่าเงียบ",
            self.threshold_var, -60, -10, "{:.0f} dB"
        )

        # Min silence duration
        self.min_silence_var = ctk.DoubleVar(value=0.5)
        self._make_slider(
            card,
            "⏱️  ระยะเวลาเงียบขั้นต่ำ (วินาที)",
            "ช่วงเงียบที่สั้นกว่านี้จะไม่ถูกตัด",
            self.min_silence_var, 0.1, 3.0, "{:.1f} วินาที"
        )

        # Padding
        self.padding_var = ctk.DoubleVar(value=0.15)
        self._make_slider(
            card,
            "↔️  Padding (วินาที)",
            "ระยะห่างก่อน/หลังจุดตัด ป้องกันเสียงถูกตัดขาด",
            self.padding_var, 0.0, 1.0, "{:.2f} วินาที"
        )

        # Bottom padding
        spacer = ctk.CTkFrame(card, fg_color="transparent", height=6)
        spacer.pack()

    def _make_slider(self, parent, title, description, variable, from_, to_, fmt):
        """Create a labeled slider with live value display."""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=16, pady=(0, 10))

        top_row = ctk.CTkFrame(frame, fg_color="transparent")
        top_row.pack(fill="x")

        lbl = ctk.CTkLabel(
            top_row, text=title,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        lbl.pack(side="left")

        val_label = ctk.CTkLabel(
            top_row, text=fmt.format(variable.get()),
            font=ctk.CTkFont(family="Consolas", size=12, weight="bold"),
            text_color=COLORS["accent"]
        )
        val_label.pack(side="right")

        desc = ctk.CTkLabel(
            frame, text=description,
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_muted"]
        )
        desc.pack(anchor="w", pady=(0, 4))

        slider = ctk.CTkSlider(
            frame,
            from_=from_, to=to_,
            variable=variable,
            fg_color=COLORS["bg_input"],
            progress_color=COLORS["accent"],
            button_color=COLORS["accent_glow"],
            button_hover_color=COLORS["accent_hover"],
            height=16,
            corner_radius=8,
            command=lambda v, vl=val_label, f=fmt: vl.configure(text=f.format(v))
        )
        slider.pack(fill="x")

    def _build_timeline_section(self):
        """Timeline preview area."""
        card = ctk.CTkFrame(self.main_frame, fg_color=COLORS["bg_card"], corner_radius=14)
        card.pack(fill="x", padx=24, pady=6)

        label = ctk.CTkLabel(
            card, text="📊  Timeline Preview",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        label.pack(anchor="w", padx=16, pady=(14, 6))

        legend = ctk.CTkFrame(card, fg_color="transparent")
        legend.pack(anchor="w", padx=16, pady=(0, 4))

        # Speech legend
        ctk.CTkFrame(legend, fg_color=COLORS["timeline_speech"],
                      width=12, height=12, corner_radius=3).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(legend, text="เสียงพูด", font=ctk.CTkFont(size=10),
                      text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 12))

        # Silence legend
        ctk.CTkFrame(legend, fg_color=COLORS["timeline_silence"],
                      width=12, height=12, corner_radius=3).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(legend, text="ช่วงเงียบ (ตัดออก)", font=ctk.CTkFont(size=10),
                      text_color=COLORS["text_secondary"]).pack(side="left")

        self.timeline = TimelineCanvas(card)
        self.timeline.pack(fill="x", padx=12, pady=(4, 14))

    def _build_stats_section(self):
        """Statistics cards row."""
        stats_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        stats_frame.pack(fill="x", padx=24, pady=6)

        stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.stat_original = StatCard(stats_frame, "🎬", "ต้นฉบับ")
        self.stat_original.grid(row=0, column=0, padx=4, sticky="ew")

        self.stat_final = StatCard(stats_frame, "✂️", "หลังตัด")
        self.stat_final.grid(row=0, column=1, padx=4, sticky="ew")

        self.stat_removed = StatCard(stats_frame, "🗑️", "ตัดออก")
        self.stat_removed.grid(row=0, column=2, padx=4, sticky="ew")

        self.stat_segments = StatCard(stats_frame, "📌", "จำนวนคลิป")
        self.stat_segments.grid(row=0, column=3, padx=4, sticky="ew")

    def _build_action_section(self):
        """Action buttons — Analyze and Generate."""
        card = ctk.CTkFrame(self.main_frame, fg_color=COLORS["bg_card"], corner_radius=14)
        card.pack(fill="x", padx=24, pady=6)

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=14)

        self.analyze_btn = ctk.CTkButton(
            btn_row,
            text="🔍  วิเคราะห์เสียง",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["bg_input"],
            hover_color=COLORS["accent_hover"],
            border_color=COLORS["accent"],
            border_width=2,
            height=48,
            corner_radius=10,
            command=self._analyze
        )
        self.analyze_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.generate_btn = ctk.CTkButton(
            btn_row,
            text="🚀  สร้างโปรเจกต์ CapCut",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            height=48,
            corner_radius=10,
            state="disabled",
            command=self._generate
        )
        self.generate_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        # Progress bar
        self.progress = ctk.CTkProgressBar(
            card,
            fg_color=COLORS["bg_input"],
            progress_color=COLORS["accent"],
            height=6,
            corner_radius=3
        )
        self.progress.pack(fill="x", padx=16, pady=(0, 14))
        self.progress.set(0)

    def _build_status_bar(self):
        """Bottom status bar."""
        status_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        status_frame.pack(fill="x", padx=24, pady=(6, 20))

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="พร้อมใช้งาน",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self.status_label.pack(side="left")

        self.ffmpeg_label = ctk.CTkLabel(
            status_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"]
        )
        self.ffmpeg_label.pack(side="right")

    # ──────────────────────────────────────────
    #  Logic
    # ──────────────────────────────────────────
    def _check_dependencies(self):
        """Check if FFmpeg is installed."""
        if check_ffmpeg():
            self.ffmpeg_label.configure(
                text="✅ FFmpeg พร้อมใช้งาน",
                text_color=COLORS["success"]
            )
        else:
            self.ffmpeg_label.configure(
                text="❌ FFmpeg ไม่พบ — กรุณาติดตั้ง",
                text_color=COLORS["danger"]
            )
            self.analyze_btn.configure(state="disabled")

    def _browse_file(self):
        """Open file dialog to select a video file."""
        filetypes = [
            ("วิดีโอ", "*.mp4 *.mov *.avi *.mkv *.webm *.flv *.wmv"),
            ("ไฟล์ทั้งหมด", "*.*")
        ]
        path = filedialog.askopenfilename(
            title="เลือกไฟล์วิดีโอ",
            filetypes=filetypes
        )
        if path:
            self.video_path = path
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, path)

            # Show file info
            size = format_file_size(get_file_size(path))
            name = os.path.basename(path)
            self.file_info_label.configure(
                text=f"📄 {name}  •  {size}",
                text_color=COLORS["text_secondary"]
            )

            # Reset state
            self.speech_segments = None
            self.generate_btn.configure(state="disabled")
            self.timeline.clear()
            self._reset_stats()
            self._set_status("ไฟล์พร้อมวิเคราะห์", COLORS["text_secondary"])

    def _analyze(self):
        """Start silence analysis in a background thread."""
        path = self.file_entry.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("⚠️ แจ้งเตือน", "กรุณาเลือกไฟล์วิดีโอก่อน")
            return

        if self.is_processing:
            return

        self.video_path = path
        self.is_processing = True
        self.analyze_btn.configure(state="disabled", text="⏳  กำลังวิเคราะห์...")
        self.generate_btn.configure(state="disabled")
        self.progress.set(0)
        self._set_status("กำลังวิเคราะห์เสียง...", COLORS["warning"])

        thread = threading.Thread(target=self._analyze_worker, daemon=True)
        thread.start()

    def _analyze_worker(self):
        """Background worker for silence analysis."""
        try:
            # Get video info
            self.video_info = get_video_info(self.video_path)

            # Detect speech segments
            threshold = self.threshold_var.get()
            min_silence = self.min_silence_var.get()
            padding = self.padding_var.get()

            def on_progress(pct):
                self.after(0, lambda: self.progress.set(pct / 100))

            self.speech_segments = get_speech_segments(
                self.video_path,
                threshold_db=threshold,
                min_silence_duration=min_silence,
                padding=padding,
                progress_callback=on_progress
            )

            # Calculate stats
            stats = calculate_stats(self.video_path, self.speech_segments)

            # Update UI on main thread
            self.after(0, lambda: self._on_analysis_complete(stats))

        except Exception as e:
            self.after(0, lambda: self._on_analysis_error(str(e)))

    def _on_analysis_complete(self, stats):
        """Called when analysis completes successfully."""
        self.is_processing = False
        self.analyze_btn.configure(state="normal", text="🔍  วิเคราะห์เสียง")
        self.generate_btn.configure(state="normal")
        self.progress.set(1.0)

        # Update timeline
        self.timeline.set_data(self.speech_segments, stats['original_duration'])

        # Update stats
        self.stat_original.set_value(format_time(stats['original_duration'])[:8])
        self.stat_final.set_value(format_time(stats['final_duration'])[:8])
        self.stat_removed.set_value(f"{stats['removed_percent']}%")
        self.stat_segments.set_value(str(stats['segment_count']))

        self._set_status(
            f"✅ วิเคราะห์เสร็จสิ้น — ตัดออก {stats['removed_percent']}% ({stats['segment_count']} คลิป)",
            COLORS["success"]
        )

    def _on_analysis_error(self, error_msg):
        """Called when analysis fails."""
        self.is_processing = False
        self.analyze_btn.configure(state="normal", text="🔍  วิเคราะห์เสียง")
        self.progress.set(0)
        self._set_status(f"❌ เกิดข้อผิดพลาด: {error_msg}", COLORS["danger"])
        messagebox.showerror("❌ ข้อผิดพลาด", error_msg)

    def _generate(self):
        """Generate CapCut project."""
        if not self.speech_segments:
            messagebox.showwarning("⚠️ แจ้งเตือน", "กรุณาวิเคราะห์เสียงก่อน")
            return

        if self.is_processing:
            return

        # Ask user where to save (CapCut default dir or custom)
        output_dir = self._ask_output_dir()
        if not output_dir:
            return

        self.is_processing = True
        self.generate_btn.configure(state="disabled", text="⏳  กำลังสร้าง...")
        self._set_status("กำลังสร้างโปรเจกต์ CapCut...", COLORS["warning"])

        thread = threading.Thread(
            target=self._generate_worker,
            args=(output_dir,),
            daemon=True
        )
        thread.start()

    def _ask_output_dir(self):
        """Ask user where to save the CapCut project."""
        capcut_dir = get_capcut_projects_dir()

        if os.path.exists(capcut_dir):
            result = messagebox.askyesnocancel(
                "📂 เลือกตำแหน่งบันทึก",
                f"พบ CapCut Projects ที่:\n{capcut_dir}\n\n"
                "• กด 'Yes' เพื่อบันทึกใน CapCut (เปิดได้โดยตรง)\n"
                "• กด 'No' เพื่อเลือก folder เอง\n"
                "• กด 'Cancel' เพื่อยกเลิก"
            )
            if result is None:
                return None
            elif result:
                return capcut_dir
            else:
                return filedialog.askdirectory(title="เลือก folder สำหรับบันทึกโปรเจกต์")
        else:
            path = filedialog.askdirectory(title="เลือก folder สำหรับบันทึกโปรเจกต์")
            return path if path else None

    def _generate_worker(self, output_dir):
        """Background worker for project generation."""
        try:
            project_path = create_capcut_project(
                video_path=self.video_path,
                speech_segments=self.speech_segments,
                output_dir=output_dir,
                video_info=self.video_info
            )
            self.after(0, lambda: self._on_generate_complete(project_path))
        except Exception as e:
            self.after(0, lambda: self._on_generate_error(str(e)))

    def _on_generate_complete(self, project_path):
        """Called when project generation completes."""
        self.is_processing = False
        self.generate_btn.configure(state="normal", text="🚀  สร้างโปรเจกต์ CapCut")

        self._set_status(
            f"✅ สร้างโปรเจกต์สำเร็จ! → {project_path}",
            COLORS["success"]
        )

        result = messagebox.askyesno(
            "✅ สำเร็จ!",
            f"สร้างโปรเจกต์ CapCut เรียบร้อยแล้ว!\n\n"
            f"📂 {project_path}\n\n"
            "ต้องการเปิด folder หรือไม่?"
        )
        if result:
            os.startfile(project_path)

    def _on_generate_error(self, error_msg):
        """Called when project generation fails."""
        self.is_processing = False
        self.generate_btn.configure(state="normal", text="🚀  สร้างโปรเจกต์ CapCut")
        self._set_status(f"❌ เกิดข้อผิดพลาด: {error_msg}", COLORS["danger"])
        messagebox.showerror("❌ ข้อผิดพลาด", f"ไม่สามารถสร้างโปรเจกต์ได้:\n{error_msg}")

    def _set_status(self, text, color=None):
        """Update the status bar text."""
        self.status_label.configure(
            text=text,
            text_color=color or COLORS["text_muted"]
        )

    def _reset_stats(self):
        """Reset all stat cards to default."""
        self.stat_original.set_value("—")
        self.stat_final.set_value("—")
        self.stat_removed.set_value("—")
        self.stat_segments.set_value("—")


def run_gui():
    """Launch the AutoCut GUI application."""
    app = AutoCutApp()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
