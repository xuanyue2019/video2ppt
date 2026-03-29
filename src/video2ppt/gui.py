from __future__ import annotations

import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from .core import ConversionOptions, convert_video


class Video2PPTApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Video2PPT Studio")
        self.root.geometry("920x700")
        self.root.minsize(860, 620)

        self.event_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.format_var = tk.StringVar(value="pptx")
        self.similarity_var = tk.DoubleVar(value=0.60)
        self.timestamp_var = tk.BooleanVar(value=False)
        self.last_output_file: Path | None = None

        self._configure_style()
        self._build_ui()
        self.root.after(120, self._poll_events)

    def _configure_style(self) -> None:
        self.root.configure(bg="#eef3fb")
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("App.TFrame", background="#eef3fb")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", background="#eef3fb", foreground="#22304a", font=("SF Pro Display", 28, "bold"))
        style.configure("Subtitle.TLabel", background="#eef3fb", foreground="#5c6a83", font=("SF Pro Text", 12))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#22304a", font=("SF Pro Text", 14, "bold"))
        style.configure("Body.TLabel", background="#ffffff", foreground="#31415f", font=("SF Pro Text", 11))
        style.configure("Status.TLabel", background="#ffffff", foreground="#165dff", font=("SF Pro Text", 11, "bold"))
        style.configure("Primary.TButton", font=("SF Pro Text", 11, "bold"))

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=24, style="App.TFrame")
        outer.pack(fill=tk.BOTH, expand=True)

        ttk.Label(outer, text="Video2PPT Studio", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            outer,
            text="Standalone source version with a buildable desktop GUI and reusable conversion backend.",
            style="Subtitle.TLabel",
        ).pack(anchor=tk.W, pady=(4, 18))

        card = ttk.Frame(outer, padding=20, style="Card.TFrame")
        card.pack(fill=tk.BOTH, expand=True)

        ttk.Label(card, text="Project Settings", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=3, sticky="w")

        self._path_row(card, "Input video", self.input_var, 1, self.choose_input)
        self._path_row(card, "Output folder", self.output_var, 2, self.choose_output)

        ttk.Label(card, text="Export format", style="Body.TLabel").grid(row=3, column=0, sticky="w", pady=(16, 8))
        format_row = ttk.Frame(card, style="Card.TFrame")
        format_row.grid(row=3, column=1, columnspan=2, sticky="w", pady=(16, 8))
        ttk.Radiobutton(format_row, text="PPTX", variable=self.format_var, value="pptx").pack(side=tk.LEFT, padx=(0, 18))
        ttk.Radiobutton(format_row, text="PDF", variable=self.format_var, value="pdf").pack(side=tk.LEFT)

        ttk.Label(card, text="Similarity threshold", style="Body.TLabel").grid(row=4, column=0, sticky="w", pady=(8, 8))
        similarity_row = ttk.Frame(card, style="Card.TFrame")
        similarity_row.grid(row=4, column=1, columnspan=2, sticky="ew", pady=(8, 8))
        ttk.Scale(similarity_row, from_=0.1, to=0.95, variable=self.similarity_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.similarity_value = ttk.Label(similarity_row, text="0.60", style="Body.TLabel")
        self.similarity_value.pack(side=tk.LEFT, padx=(12, 0))
        self.similarity_var.trace_add("write", self._refresh_similarity_label)

        ttk.Checkbutton(
            card,
            text="Append timestamp to output filename",
            variable=self.timestamp_var,
        ).grid(row=5, column=1, columnspan=2, sticky="w", pady=(4, 0))

        button_row = ttk.Frame(card, style="Card.TFrame")
        button_row.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(22, 10))
        self.convert_button = ttk.Button(button_row, text="Convert", style="Primary.TButton", command=self.start_conversion)
        self.convert_button.pack(side=tk.LEFT)
        self.open_button = ttk.Button(button_row, text="Open Output Folder", command=self.open_output)
        self.open_button.pack(side=tk.LEFT, padx=(10, 0))

        self.progress = ttk.Progressbar(card, mode="indeterminate")
        self.progress.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(8, 10))

        self.status_label = ttk.Label(card, text="Ready", style="Status.TLabel")
        self.status_label.grid(row=8, column=0, columnspan=3, sticky="w")

        ttk.Label(card, text="Live log", style="CardTitle.TLabel").grid(row=9, column=0, columnspan=3, sticky="w", pady=(22, 8))
        self.log_box = ScrolledText(card, height=16, font=("SF Mono", 11), wrap=tk.WORD, relief=tk.FLAT, bd=1)
        self.log_box.grid(row=10, column=0, columnspan=3, sticky="nsew")
        self.log_box.insert(tk.END, "Video2PPT GUI initialized.\n")
        self.log_box.configure(state=tk.DISABLED)

        card.columnconfigure(1, weight=1)
        card.columnconfigure(2, weight=0)
        card.rowconfigure(10, weight=1)

    def _path_row(self, parent: ttk.Frame, label: str, variable: tk.StringVar, row: int, browse_command) -> None:
        ttk.Label(parent, text=label, style="Body.TLabel").grid(row=row, column=0, sticky="w", pady=(16, 0))
        entry = ttk.Entry(parent, textvariable=variable, width=80)
        entry.grid(row=row, column=1, sticky="ew", pady=(16, 0), padx=(0, 10))
        ttk.Button(parent, text="Browse", command=browse_command).grid(row=row, column=2, sticky="ew", pady=(16, 0))

    def _refresh_similarity_label(self, *_args) -> None:
        self.similarity_value.configure(text=f"{self.similarity_var.get():.2f}")

    def choose_input(self) -> None:
        path = filedialog.askopenfilename(
            title="Select a video",
            filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv *.webm *.m4v"), ("All files", "*.*")],
        )
        if path:
            self.input_var.set(path)
            if not self.output_var.get():
                self.output_var.set(str(Path(path).resolve().parent / "video2ppt_output"))

    def choose_output(self) -> None:
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_var.set(path)

    def start_conversion(self) -> None:
        if self.worker and self.worker.is_alive():
            return

        input_path = Path(self.input_var.get()).expanduser()
        output_dir = Path(self.output_var.get()).expanduser()

        if not input_path.exists():
            messagebox.showerror("Invalid input", "Select an existing video file first.")
            return
        if not output_dir.as_posix():
            messagebox.showerror("Invalid output", "Choose an output folder first.")
            return

        mode = "pdf" if self.format_var.get() == "pdf" else "png"
        options = ConversionOptions(
            input_path=input_path,
            output_dir=output_dir,
            mode=mode,
            similarity=self.similarity_var.get(),
            add_timestamp=self.timestamp_var.get(),
        )

        self.last_output_file = None
        self.convert_button.state(["disabled"])
        self.progress.start(12)
        self._set_status("Converting...", "#165dff")
        self._append_log(f"Starting conversion for {input_path.name}")

        self.worker = threading.Thread(target=self._run_conversion, args=(options,), daemon=True)
        self.worker.start()

    def _run_conversion(self, options: ConversionOptions) -> None:
        try:
            result = convert_video(
                options,
                progress=lambda stage, message, current, total: self.event_queue.put(
                    ("progress", (stage, message, current, total))
                ),
                log=lambda message: self.event_queue.put(("log", message)),
            )
            self.event_queue.put(("done", result.output_file))
        except Exception as exc:
            self.event_queue.put(("error", str(exc)))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.event_queue.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                elif kind == "progress":
                    _stage, message, current, total = payload
                    self._set_status(message, "#165dff")
                    if total:
                        self._append_log(f"{message} ({current}/{total})")
                    else:
                        self._append_log(message)
                elif kind == "done":
                    self.last_output_file = Path(payload)
                    self.progress.stop()
                    self.convert_button.state(["!disabled"])
                    self._set_status(f"Done: {self.last_output_file.name}", "#1f8f4d")
                    self._append_log(f"Output ready: {self.last_output_file}")
                    messagebox.showinfo("Conversion completed", f"Created:\n{self.last_output_file}")
                elif kind == "error":
                    self.progress.stop()
                    self.convert_button.state(["!disabled"])
                    self._set_status("Conversion failed", "#c53b37")
                    self._append_log(f"ERROR: {payload}")
                    messagebox.showerror("Conversion failed", str(payload))
        except queue.Empty:
            pass
        self.root.after(120, self._poll_events)

    def _append_log(self, line: str) -> None:
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.insert(tk.END, f"{line}\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _set_status(self, text: str, color: str) -> None:
        self.status_label.configure(text=text, foreground=color)

    def open_output(self) -> None:
        target = self.last_output_file.parent if self.last_output_file else Path(self.output_var.get() or ".")
        target = target.expanduser().resolve()
        if not target.exists():
            messagebox.showerror("Missing folder", f"Folder does not exist:\n{target}")
            return

        if sys.platform == "darwin":
            subprocess.run(["open", str(target)], check=False)
        elif sys.platform.startswith("win"):
            subprocess.run(["explorer", str(target)], check=False)
        else:
            subprocess.run(["xdg-open", str(target)], check=False)


def main() -> int:
    root = tk.Tk()
    app = Video2PPTApp(root)
    app._refresh_similarity_label()
    root.mainloop()
    return 0
