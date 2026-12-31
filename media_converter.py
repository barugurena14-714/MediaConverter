import os
import sys
import re
import shutil
import subprocess
import threading
import queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Media Converter"
SUPPORTED_EXTS = {
    ".mp4", ".mov", ".m4v", ".mkv", ".avi", ".wmv", ".flv", ".webm",
    ".3gp", ".3g2", ".ts", ".mts", ".m2ts", ".mpg", ".mpeg", ".m2v",
    ".vob", ".ogv", ".asf", ".dv", ".mp3", ".wav", ".m4a", ".aac",
    ".flac", ".ogg", ".opus", ".wma", ".aiff", ".aif", ".amr", ".caf"
}

def app_dir():
    # PyInstaller --onefile extracts bundled files into _MEIPASS.
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent

def find_ffmpeg(name):
    local = app_dir() / "ffmpeg" / f"{name}.exe"
    if local.exists():
        return str(local)
    return shutil.which(name)

class ConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("820x590")
        self.root.minsize(700, 500)
        self.jobs = []
        self.running = False
        self.events = queue.Queue()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Videos" / "Converted"))
        self.format_var = tk.StringVar(value="MP4")
        self.mp3_bitrate = tk.StringVar(value="192k")
        self.wav_rate = tk.StringVar(value="44100")
        self.wav_depth = tk.StringVar(value="16")
        self.status = tk.StringVar(value="ファイルを追加してください。")
        self._build()
        self.root.after(100, self._poll_events)
        self._check_engine()

    def _build(self):
        style = ttk.Style()
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text="Media Converter", font=("Segoe UI", 19, "bold")).pack(side="left")
        ttk.Label(header, text="動画・音声変換", foreground="#666").pack(side="left", padx=12, pady=(8,0))

        toolbar = ttk.Frame(outer)
        toolbar.pack(fill="x", pady=(14, 8))
        ttk.Button(toolbar, text="ファイルを追加", command=self.add_files).pack(side="left")
        ttk.Button(toolbar, text="フォルダを追加", command=self.add_folder).pack(side="left", padx=6)
        ttk.Button(toolbar, text="選択項目を削除", command=self.remove_selected).pack(side="left", padx=6)
        ttk.Button(toolbar, text="一覧をクリア", command=self.clear).pack(side="left")

        columns = ("name", "size", "type", "state")
        self.tree = ttk.Treeview(outer, columns=columns, show="headings", selectmode="extended", height=13)
        self.tree.heading("name", text="ファイル名")
        self.tree.heading("size", text="サイズ")
        self.tree.heading("type", text="形式")
        self.tree.heading("state", text="状態")
        self.tree.column("name", width=390)
        self.tree.column("size", width=95, anchor="e")
        self.tree.column("type", width=85, anchor="center")
        self.tree.column("state", width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Delete>", lambda e: self.remove_selected())

        settings = ttk.LabelFrame(outer, text="変換設定", padding=10)
        settings.pack(fill="x", pady=(12, 8))
        row = ttk.Frame(settings)
        row.pack(fill="x")
        ttk.Label(row, text="出力形式").pack(side="left")
        for fmt in ("MP4", "MP3", "WAV"):
            ttk.Radiobutton(row, text=fmt, value=fmt, variable=self.format_var,
                            command=self._toggle_options).pack(side="left", padx=(12, 0))
        self.options = ttk.Frame(settings)
        self.options.pack(fill="x", pady=(8,0))
        self._toggle_options()

        dest = ttk.Frame(outer)
        dest.pack(fill="x", pady=(4, 8))
        ttk.Label(dest, text="保存先").pack(side="left")
        ttk.Entry(dest, textvariable=self.output_dir).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(dest, text="参照…", command=self.choose_output).pack(side="left")

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(4,0))
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=100)
        self.progress.pack(fill="x", expand=True)
        statusrow = ttk.Frame(bottom)
        statusrow.pack(fill="x", pady=(5,0))
        ttk.Label(statusrow, textvariable=self.status).pack(side="left")
        self.convert_btn = ttk.Button(statusrow, text="変換開始", command=self.start)
        self.convert_btn.pack(side="right")
        ttk.Label(outer, text="元ファイルは変更・削除されません。変換結果は指定した保存先に作成されます。",
                  foreground="#666", font=("Segoe UI", 9)).pack(anchor="w", pady=(8,0))

    def _toggle_options(self):
        for w in self.options.winfo_children():
            w.destroy()
        fmt = self.format_var.get()
        if fmt == "MP3":
            ttk.Label(self.options, text="ビットレート").pack(side="left")
            ttk.Combobox(self.options, textvariable=self.mp3_bitrate,
                         values=("128k","192k","256k","320k"), width=8, state="readonly").pack(side="left", padx=8)
        elif fmt == "WAV":
            ttk.Label(self.options, text="サンプリングレート").pack(side="left")
            ttk.Combobox(self.options, textvariable=self.wav_rate,
                         values=("44100","48000","96000"), width=9, state="readonly").pack(side="left", padx=8)
            ttk.Label(self.options, text="ビット深度").pack(side="left", padx=(14,0))
            ttk.Combobox(self.options, textvariable=self.wav_depth,
                         values=("16","24"), width=5, state="readonly").pack(side="left", padx=8)
        else:
            ttk.Label(self.options, text="H.264映像 + AAC音声（互換性重視）").pack(side="left")

    def _check_engine(self):
        if not find_ffmpeg("ffmpeg") or not find_ffmpeg("ffprobe"):
            self.status.set("FFmpegが見つかりません。READMEのセットアップ手順を確認してください。")
        else:
            self.status.set("準備完了。ファイルを追加してください。")

    def add_files(self):
        paths = filedialog.askopenfilenames(title="変換するファイルを選択")
        self._add_paths(paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title="ファイルを検索するフォルダ")
        if folder:
            paths = [str(p) for p in Path(folder).rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS]
            self._add_paths(paths)

    def _add_paths(self, paths):
        known = {j["path"] for j in self.jobs}
        added = 0
        for raw in paths:
            p = Path(raw)
            if not p.is_file() or p.suffix.lower() not in SUPPORTED_EXTS or str(p) in known:
                continue
            item = {"path": str(p), "iid": None}
            iid = self.tree.insert("", "end", values=(p.name, self._size(p.stat().st_size), p.suffix[1:].upper(), "待機中"))
            item["iid"] = iid
            self.jobs.append(item)
            known.add(str(p))
            added += 1
        self.status.set(f"{added} 件追加しました。" if added else "追加できる新しい対応ファイルはありません。")

    @staticmethod
    def _size(n):
        units = ("B","KB","MB","GB","TB")
        value = float(n)
        for unit in units:
            if value < 1024 or unit == "TB":
                return f"{value:.1f} {unit}"
            value /= 1024

    def remove_selected(self):
        if self.running:
            return
        selected = set(self.tree.selection())
        self.jobs = [j for j in self.jobs if j["iid"] not in selected]
        for iid in selected:
            self.tree.delete(iid)

    def clear(self):
        if self.running:
            return
        self.jobs.clear()
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self.progress["value"] = 0
        self.status.set("一覧をクリアしました。")

    def choose_output(self):
        folder = filedialog.askdirectory(title="保存先フォルダを選択")
        if folder:
            self.output_dir.set(folder)

    def start(self):
        if self.running:
            return
        if not self.jobs:
            messagebox.showinfo(APP_NAME, "先に変換するファイルを追加してください。")
            return
        if not find_ffmpeg("ffmpeg") or not find_ffmpeg("ffprobe"):
            messagebox.showerror(APP_NAME, "FFmpegが見つかりません。\nREADMEのセットアップ手順を確認してください。")
            return
        out = Path(self.output_dir.get()).expanduser()
        try:
            out.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"保存先を作成できません。\n{e}")
            return
        self.running = True
        self.convert_btn.configure(state="disabled")
        self.status.set("変換中…")
        settings = {
            "format": self.format_var.get().lower(),
            "mp3_bitrate": self.mp3_bitrate.get(),
            "wav_rate": self.wav_rate.get(),
            "wav_depth": self.wav_depth.get(),
        }
        threading.Thread(target=self._worker, args=(out, settings), daemon=True).start()

    def _worker(self, outdir, settings):
        ffmpeg = find_ffmpeg("ffmpeg")
        ffprobe = find_ffmpeg("ffprobe")
        total = len(self.jobs)
        successes = 0
        for index, job in enumerate(list(self.jobs), 1):
            src = Path(job["path"])
            fmt = settings["format"]
            target = outdir / f"{src.stem}.{fmt}"
            if target.resolve() == src.resolve():
                target = outdir / f"{src.stem}_converted.{fmt}"
            if target.exists():
                target = outdir / f"{src.stem}_converted{index}.{fmt}"
            self.events.put(("state", job["iid"], "変換中"))
            duration = self._duration(ffprobe, src)
            cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]
            if fmt == "mp4":
                cmd += ["-map", "0:v:0?", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(target)]
            elif fmt == "mp3":
                cmd += ["-vn", "-codec:a", "libmp3lame", "-b:a", settings["mp3_bitrate"], str(target)]
            else:
                codec = "pcm_s16le" if settings["wav_depth"] == "16" else "pcm_s24le"
                cmd += ["-vn", "-codec:a", codec, "-ar", settings["wav_rate"], str(target)]
            cmd[1:1] = ["-progress", "pipe:1", "-nostats"]
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        text=True, encoding="utf-8", errors="replace", bufsize=1)
                current = 0.0
                while True:
                    line = proc.stdout.readline()
                    if not line:
                        break
                    if line.startswith("out_time_ms="):
                        try:
                            current = int(line.split("=",1)[1].strip()) / 1_000_000
                            pct = min(99, current / duration * 100) if duration > 0 else 0
                            self.events.put(("progress", ((index-1)+pct/100)/total*100,
                                             f"{src.name} を変換中… ({index}/{total})"))
                        except ValueError:
                            pass
                code = proc.wait()
                stderr = ""
                if code == 0 and target.exists() and target.stat().st_size > 0:
                    successes += 1
                    self.events.put(("state", job["iid"], "完了"))
                else:
                    self.events.put(("state", job["iid"], "失敗"))
                    self.events.put(("error", src.name, stderr[-1200:] or "変換に失敗しました。"))
            except Exception as e:
                self.events.put(("state", job["iid"], "失敗"))
                self.events.put(("error", src.name, str(e)))
            self.events.put(("progress", index/total*100, f"処理中… ({index}/{total})"))
        self.events.put(("done", successes, total))

    @staticmethod
    def _duration(ffprobe, src):
        try:
            result = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration",
                                     "-of", "default=noprint_wrappers=1:nokey=1", str(src)],
                                    capture_output=True, text=True, timeout=30)
            return max(0.0, float(result.stdout.strip()))
        except Exception:
            return 0.0

    def _poll_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "state":
                    _, iid, value = event
                    if self.tree.exists(iid):
                        vals = list(self.tree.item(iid, "values"))
                        vals[3] = value
                        self.tree.item(iid, values=vals)
                elif kind == "progress":
                    _, value, msg = event
                    self.progress["value"] = value
                    self.status.set(msg)
                elif kind == "error":
                    _, name, detail = event
                    self.root.after(0, lambda n=name, d=detail: messagebox.showwarning(
                        "変換エラー", f"{n}\n\n{d[-1000:]}"))
                elif kind == "done":
                    _, ok, total = event
                    self.running = False
                    self.convert_btn.configure(state="normal")
                    self.progress["value"] = 100
                    self.status.set(f"完了：{ok}/{total} 件を変換しました。")
                    messagebox.showinfo(APP_NAME, f"変換が完了しました。\n成功：{ok} 件\n失敗：{total-ok} 件")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

if __name__ == "__main__":
    root = tk.Tk()
    app = ConverterApp(root)
    root.mainloop()
