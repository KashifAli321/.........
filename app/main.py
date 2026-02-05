import subprocess
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".wmv", ".webm"}


@dataclass
class TimeRange:
    start: str
    end: str


def is_video_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS


def run_ffmpeg(command: list[str]) -> tuple[int, str]:
    process = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return process.returncode, process.stdout


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


class VideoSplitterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Video Splitter & Merger")
        self.geometry("900x650")
        self.resizable(True, True)
        self._action_buttons: list[ttk.Button] = []
        self._set_theme()

        container = ttk.Frame(self, padding=10)
        container.pack(fill="both", expand=True)

        header = ttk.Label(
            container,
            text="Video Splitter & Merger",
            font=("Segoe UI", 16, "bold"),
        )
        header.pack(anchor="w")

        ttk.Label(
            container,
            text="Split and merge videos in bulk or by custom ranges. Requires FFmpeg on PATH.",
        ).pack(anchor="w", pady=(4, 10))

        self.notebook = ttk.Notebook(container)
        self.notebook.pack(fill="both", expand=True)

        self.bulk_split_tab = ttk.Frame(self.notebook)
        self.custom_split_tab = ttk.Frame(self.notebook)
        self.bulk_merge_tab = ttk.Frame(self.notebook)
        self.custom_merge_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.bulk_split_tab, text="Bulk Split")
        self.notebook.add(self.custom_split_tab, text="Custom Split")
        self.notebook.add(self.bulk_merge_tab, text="Bulk Merge")
        self.notebook.add(self.custom_merge_tab, text="Custom Merge")

        self._build_bulk_split_tab()
        self._build_custom_split_tab()
        self._build_bulk_merge_tab()
        self._build_custom_merge_tab()

        self.progress = ttk.Progressbar(container, mode="indeterminate")
        self.progress.pack(fill="x", pady=(8, 4))

        self.status_text = tk.StringVar(value="Ready.")
        ttk.Label(container, textvariable=self.status_text).pack(anchor="w")

        self.log_output = tk.Text(container, height=8, wrap="word")
        self.log_output.pack(fill="both", expand=False, pady=(6, 0))
        self._append_log("Ready.\n")
        self._check_ffmpeg()

    def _set_theme(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

    def _check_ffmpeg(self) -> None:
        try:
            process = subprocess.run(
                ["ffmpeg", "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
            if process.returncode != 0:
                self._set_status("FFmpeg not found. Please install FFmpeg and add it to PATH.")
                self._append_log(process.stdout)
            else:
                self._append_log("FFmpeg detected.\n")
        except FileNotFoundError:
            self._set_status("FFmpeg not found. Please install FFmpeg and add it to PATH.")
            self._append_log("FFmpeg not found. Please install it and ensure PATH is set.\n")

    def _build_bulk_split_tab(self) -> None:
        frame = self.bulk_split_tab
        frame.columnconfigure(1, weight=1)

        self.bulk_split_input = tk.StringVar()
        self.bulk_split_output = tk.StringVar()
        self.bulk_split_duration = tk.StringVar(value="00:05:00")

        ttk.Label(frame, text="Input Folder:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.bulk_split_input).grid(row=0, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_bulk_split_input).grid(row=0, column=2, padx=8)

        ttk.Label(frame, text="Output Folder:").grid(row=1, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.bulk_split_output).grid(row=1, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_bulk_split_output).grid(row=1, column=2, padx=8)

        ttk.Label(frame, text="Segment Duration (HH:MM:SS):").grid(
            row=2, column=0, sticky="w", padx=8, pady=6
        )
        ttk.Entry(frame, textvariable=self.bulk_split_duration, width=20).grid(row=2, column=1, sticky="w", padx=8)

        self._register_button(
            ttk.Button(frame, text="Start Bulk Split", command=self._start_bulk_split)
        ).grid(
            row=3, column=1, sticky="w", padx=8, pady=12
        )

    def _build_custom_split_tab(self) -> None:
        frame = self.custom_split_tab
        frame.columnconfigure(1, weight=1)

        self.custom_split_file = tk.StringVar()
        self.custom_split_output = tk.StringVar()
        self.custom_split_ranges = tk.Text(frame, width=80, height=12)

        ttk.Label(frame, text="Video File:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.custom_split_file).grid(row=0, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_custom_split_file).grid(row=0, column=2, padx=8)

        ttk.Label(frame, text="Output Folder:").grid(row=1, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.custom_split_output).grid(row=1, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_custom_split_output).grid(row=1, column=2, padx=8)

        ttk.Label(frame, text="Time Ranges (one per line, start,end):").grid(
            row=2, column=0, sticky="nw", padx=8, pady=6
        )
        self.custom_split_ranges.grid(row=2, column=1, columnspan=2, padx=8, pady=6, sticky="w")
        self.custom_split_ranges.insert("1.0", "00:00:00,00:01:30\n00:02:00,00:03:00")

        self._register_button(
            ttk.Button(frame, text="Start Custom Split", command=self._start_custom_split)
        ).grid(
            row=3, column=1, sticky="w", padx=8, pady=12
        )

    def _build_bulk_merge_tab(self) -> None:
        frame = self.bulk_merge_tab
        frame.columnconfigure(1, weight=1)

        self.bulk_merge_parent = tk.StringVar()
        self.bulk_merge_output = tk.StringVar()

        ttk.Label(frame, text="Parent Folder (subfolders to merge):").grid(
            row=0, column=0, sticky="w", padx=8, pady=6
        )
        ttk.Entry(frame, textvariable=self.bulk_merge_parent).grid(row=0, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_bulk_merge_parent).grid(row=0, column=2, padx=8)

        ttk.Label(frame, text="Output Folder:").grid(row=1, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.bulk_merge_output).grid(row=1, column=1, padx=8, pady=6, sticky="ew")
        ttk.Button(frame, text="Browse", command=self._pick_bulk_merge_output).grid(row=1, column=2, padx=8)

        self._register_button(
            ttk.Button(frame, text="Start Bulk Merge", command=self._start_bulk_merge)
        ).grid(
            row=2, column=1, sticky="w", padx=8, pady=12
        )

    def _build_custom_merge_tab(self) -> None:
        frame = self.custom_merge_tab
        frame.columnconfigure(1, weight=1)

        self.custom_merge_output = tk.StringVar()
        self.custom_merge_list = tk.Listbox(frame, width=80, height=12)

        ttk.Button(frame, text="Add Files", command=self._add_custom_merge_files).grid(
            row=0, column=0, sticky="w", padx=8, pady=6
        )
        ttk.Button(frame, text="Remove Selected", command=self._remove_custom_merge_files).grid(
            row=0, column=1, sticky="w", padx=8, pady=6
        )
        ttk.Button(frame, text="Move Up", command=self._move_custom_merge_up).grid(
            row=0, column=2, sticky="w", padx=8, pady=6
        )
        ttk.Button(frame, text="Move Down", command=self._move_custom_merge_down).grid(
            row=0, column=3, sticky="w", padx=8, pady=6
        )

        self.custom_merge_list.grid(row=1, column=0, columnspan=4, padx=8, pady=6, sticky="w")

        ttk.Label(frame, text="Output File:").grid(row=2, column=0, sticky="w", padx=8, pady=6)
        ttk.Entry(frame, textvariable=self.custom_merge_output).grid(
            row=2, column=1, columnspan=2, padx=8, sticky="ew"
        )
        ttk.Button(frame, text="Browse", command=self._pick_custom_merge_output).grid(row=2, column=3, padx=8)

        self._register_button(
            ttk.Button(frame, text="Start Custom Merge", command=self._start_custom_merge)
        ).grid(
            row=3, column=1, sticky="w", padx=8, pady=12
        )

    def _pick_bulk_split_input(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.bulk_split_input.set(directory)

    def _pick_bulk_split_output(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.bulk_split_output.set(directory)

    def _pick_custom_split_file(self) -> None:
        filename = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.mov *.mkv *.avi *.m4v *.wmv *.webm")])
        if filename:
            self.custom_split_file.set(filename)

    def _pick_custom_split_output(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.custom_split_output.set(directory)

    def _pick_bulk_merge_parent(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.bulk_merge_parent.set(directory)

    def _pick_bulk_merge_output(self) -> None:
        directory = filedialog.askdirectory()
        if directory:
            self.bulk_merge_output.set(directory)

    def _add_custom_merge_files(self) -> None:
        filenames = filedialog.askopenfilenames(filetypes=[("Video Files", "*.mp4 *.mov *.mkv *.avi *.m4v *.wmv *.webm")])
        for filename in filenames:
            self.custom_merge_list.insert(tk.END, filename)

    def _remove_custom_merge_files(self) -> None:
        selected = list(self.custom_merge_list.curselection())
        for index in reversed(selected):
            self.custom_merge_list.delete(index)

    def _move_custom_merge_up(self) -> None:
        selected = self.custom_merge_list.curselection()
        if not selected:
            return
        index = selected[0]
        if index == 0:
            return
        value = self.custom_merge_list.get(index)
        self.custom_merge_list.delete(index)
        self.custom_merge_list.insert(index - 1, value)
        self.custom_merge_list.selection_set(index - 1)

    def _move_custom_merge_down(self) -> None:
        selected = self.custom_merge_list.curselection()
        if not selected:
            return
        index = selected[0]
        if index == self.custom_merge_list.size() - 1:
            return
        value = self.custom_merge_list.get(index)
        self.custom_merge_list.delete(index)
        self.custom_merge_list.insert(index + 1, value)
        self.custom_merge_list.selection_set(index + 1)

    def _pick_custom_merge_output(self) -> None:
        filename = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4", "*.mp4")])
        if filename:
            self.custom_merge_output.set(filename)

    def _start_bulk_split(self) -> None:
        input_dir = Path(self.bulk_split_input.get())
        output_dir = Path(self.bulk_split_output.get())
        duration = self.bulk_split_duration.get().strip()

        if not input_dir.is_dir():
            messagebox.showerror("Error", "Please select a valid input folder.")
            return
        if not output_dir.exists():
            ensure_dir(output_dir)
        if not duration:
            messagebox.showerror("Error", "Please provide a segment duration.")
            return

        self._run_in_thread(self._bulk_split_worker, input_dir, output_dir, duration)

    def _start_custom_split(self) -> None:
        input_file = Path(self.custom_split_file.get())
        output_dir = Path(self.custom_split_output.get())
        if not is_video_file(input_file):
            messagebox.showerror("Error", "Please select a valid video file.")
            return
        if not output_dir.exists():
            ensure_dir(output_dir)

        ranges_text = self.custom_split_ranges.get("1.0", tk.END).strip()
        ranges = []
        for line in ranges_text.splitlines():
            if not line.strip():
                continue
            parts = [part.strip() for part in line.split(",")]
            if len(parts) != 2:
                messagebox.showerror("Error", f"Invalid range format: {line}")
                return
            ranges.append(TimeRange(parts[0], parts[1]))

        if not ranges:
            messagebox.showerror("Error", "Please provide at least one time range.")
            return

        self._run_in_thread(self._custom_split_worker, input_file, output_dir, ranges)

    def _start_bulk_merge(self) -> None:
        parent_dir = Path(self.bulk_merge_parent.get())
        output_dir = Path(self.bulk_merge_output.get())
        if not parent_dir.is_dir():
            messagebox.showerror("Error", "Please select a valid parent folder.")
            return
        if not output_dir.exists():
            ensure_dir(output_dir)

        self._run_in_thread(self._bulk_merge_worker, parent_dir, output_dir)

    def _start_custom_merge(self) -> None:
        output_file = Path(self.custom_merge_output.get())
        if not output_file.name:
            messagebox.showerror("Error", "Please select an output file.")
            return
        input_files = [Path(self.custom_merge_list.get(i)) for i in range(self.custom_merge_list.size())]
        if not input_files:
            messagebox.showerror("Error", "Please add video files to merge.")
            return

        self._run_in_thread(self._custom_merge_worker, input_files, output_file)

    def _run_in_thread(self, target, *args) -> None:
        self._set_busy(True)
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()

    def _bulk_split_worker(self, input_dir: Path, output_dir: Path, duration: str) -> None:
        self._set_status("Running bulk split...")
        self._append_log("Starting bulk split...\n")
        videos = [path for path in input_dir.iterdir() if is_video_file(path)]
        if not videos:
            self._set_status("No videos found in input folder.")
            self._append_log("No videos found in input folder.\n")
            self._set_busy(False)
            return

        for video in videos:
            video_output = output_dir / video.stem
            ensure_dir(video_output)
            output_pattern = video_output / f"{video.stem}_%03d{video.suffix}"
            command = [
                "ffmpeg",
                "-y",
                "-i",
                str(video),
                "-c",
                "copy",
                "-map",
                "0",
                "-f",
                "segment",
                "-segment_time",
                duration,
                str(output_pattern),
            ]
            code, output = run_ffmpeg(command)
            if code != 0:
                self._set_status(f"Error splitting {video.name}")
                self._append_log(output)
                self._set_busy(False)
                return
            self._append_log(f"Split completed: {video.name}\n")

        self._set_status("Bulk split completed.")
        self._append_log("Bulk split completed.\n")
        self._set_busy(False)

    def _custom_split_worker(self, input_file: Path, output_dir: Path, ranges: list[TimeRange]) -> None:
        self._set_status("Running custom split...")
        self._append_log("Starting custom split...\n")
        for index, time_range in enumerate(ranges, start=1):
            output_file = output_dir / f"{input_file.stem}_part_{index}{input_file.suffix}"
            command = [
                "ffmpeg",
                "-y",
                "-i",
                str(input_file),
                "-ss",
                time_range.start,
                "-to",
                time_range.end,
                "-c",
                "copy",
                str(output_file),
            ]
            code, output = run_ffmpeg(command)
            if code != 0:
                self._set_status(f"Error splitting range {index}")
                self._append_log(output)
                self._set_busy(False)
                return
            self._append_log(f"Saved: {output_file.name}\n")

        self._set_status("Custom split completed.")
        self._append_log("Custom split completed.\n")
        self._set_busy(False)

    def _bulk_merge_worker(self, parent_dir: Path, output_dir: Path) -> None:
        self._set_status("Running bulk merge...")
        self._append_log("Starting bulk merge...\n")
        subfolders = [path for path in parent_dir.iterdir() if path.is_dir()]
        if not subfolders:
            self._set_status("No subfolders found to merge.")
            self._append_log("No subfolders found to merge.\n")
            self._set_busy(False)
            return

        for folder in subfolders:
            files = sorted([path for path in folder.iterdir() if is_video_file(path)])
            if not files:
                continue
            list_file = output_dir / f"{folder.name}_inputs.txt"
            with list_file.open("w", encoding="utf-8") as handle:
                for file in files:
                    handle.write(f"file '{file.as_posix()}'\n")
            output_file = output_dir / f"{folder.name}_merged.mp4"
            command = [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c",
                "copy",
                str(output_file),
            ]
            code, output = run_ffmpeg(command)
            if code != 0:
                self._set_status(f"Error merging folder {folder.name}")
                self._append_log(output)
                self._set_busy(False)
                return
            self._append_log(f"Merged folder: {folder.name}\n")

        self._set_status("Bulk merge completed.")
        self._append_log("Bulk merge completed.\n")
        self._set_busy(False)

    def _custom_merge_worker(self, input_files: list[Path], output_file: Path) -> None:
        self._set_status("Running custom merge...")
        self._append_log("Starting custom merge...\n")
        ensure_dir(output_file.parent)
        list_file = output_file.with_suffix(".txt")
        with list_file.open("w", encoding="utf-8") as handle:
            for file in input_files:
                handle.write(f"file '{file.as_posix()}'\n")
        command = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c",
            "copy",
            str(output_file),
        ]
        code, output = run_ffmpeg(command)
        if code != 0:
            self._set_status("Error merging videos.")
            self._append_log(output)
            self._set_busy(False)
            return
        self._set_status("Custom merge completed.")
        self._append_log(f"Custom merge completed: {output_file.name}\n")
        self._set_busy(False)

    def _set_status(self, message: str) -> None:
        self.after(0, lambda: self.status_text.set(message))

    def _append_log(self, output: str) -> None:
        if not output:
            return

        def _update() -> None:
            self.log_output.insert(tk.END, output)
            self.log_output.see(tk.END)

        self.after(0, _update)

    def _set_busy(self, busy: bool) -> None:
        def _update() -> None:
            for button in self._action_buttons:
                button.configure(state="disabled" if busy else "normal")
            if busy:
                self.progress.start(10)
            else:
                self.progress.stop()

        self.after(0, _update)

    def _register_button(self, button: ttk.Button) -> ttk.Button:
        self._action_buttons.append(button)
        return button


if __name__ == "__main__":
    app = VideoSplitterApp()
    app.mainloop()
