import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import requests
import os
import time

class DownloadManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Fast Personal Download Manager")
        self.root.geometry("700x500")

        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=os.path.expanduser("~/Downloads"))
        self.status_var = tk.StringVar(value="Ready")

        # Top frame
        top_frame = ttk.Frame(root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Label(top_frame, text="URL:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(top_frame, textvariable=self.url_var, width=60).grid(row=0, column=1, padx=5, sticky=tk.EW)
        top_frame.columnconfigure(1, weight=1)

        ttk.Button(top_frame, text="Browse", command=self.browse_folder).grid(row=0, column=2, padx=5)

        btn_frame = ttk.Frame(top_frame)
        btn_frame.grid(row=1, column=1, pady=5, sticky=tk.W)
        ttk.Button(btn_frame, text="Download", command=self.start_download).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Pause", command=self.pause_download).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Resume", command=self.resume_download).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Cancel", command=self.cancel_download).pack(side=tk.LEFT, padx=2)

        # Progress
        prog_frame = ttk.Frame(root, padding=10)
        prog_frame.pack(fill=tk.X)
        self.progress = ttk.Progressbar(prog_frame, mode='determinate')
        self.progress.pack(fill=tk.X)
        ttk.Label(prog_frame, textvariable=self.status_var).pack(anchor=tk.W, pady=2)

        # Log
        log_frame = ttk.Frame(root, padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log = tk.Text(log_frame, height=15, state=tk.DISABLED)
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.pause_flag = threading.Event()
        self.cancel_flag = threading.Event()
        self.thread = None

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)

    def log_msg(self, msg):
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, msg + "")
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Warning", "Please enter a URL")
            return
        self.pause_flag.clear()
        self.cancel_flag.clear()
        self.thread = threading.Thread(target=self.download, args=(url,), daemon=True)
        self.thread.start()

    def pause_download(self):
        self.pause_flag.set()
        self.status_var.set("Paused")

    def resume_download(self):
        self.pause_flag.clear()
        self.status_var.set("Resuming...")

    def cancel_download(self):
        self.cancel_flag.set()
        self.pause_flag.clear()
        self.status_var.set("Cancelled")

    def download(self, url):
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            r = requests.get(url, headers=headers, stream=True)
            r.raise_for_status()

            total = int(r.headers.get('content-length', 0))
            filename = url.split('/')[-1].split('?')[0] or "downloaded_file"
            filepath = os.path.join(self.path_var.get(), filename)

            self.progress['maximum'] = total if total else 100
            downloaded = 0
            start_time = time.time()

            with open(filepath, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if self.cancel_flag.is_set():
                        self.status_var.set("Cancelled by user")
                        self.log_msg("Download cancelled.")
                        return
                    while self.pause_flag.is_set():
                        if self.cancel_flag.is_set():
                            return
                        time.sleep(0.2)
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        self.progress['value'] = downloaded
                        elapsed = time.time() - start_time
                        speed = downloaded / elapsed / 1024 if elapsed > 0 else 0
                        pct = (downloaded / total * 100) if total else 0
                        self.status_var.set(f"{pct:.1f}% - {speed:.1f} KB/s")

            self.status_var.set("Download complete!")
            self.log_msg(f"Saved to: {filepath}")
            messagebox.showinfo("Done", f"Downloaded: {filename}")

        except Exception as e:
            self.status_var.set("Error occurred")
            self.log_msg(f"Error: {str(e)}")
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = DownloadManager(root)
    root.mainloop()
