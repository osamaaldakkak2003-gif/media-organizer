import os
import shutil
import csv
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Media Organizer | منظم الوسائط"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".m4v", ".webm", ".mts"}

class MediaOrganizer:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1050x650")
        self.root.minsize(800, 500)
        self.source = ""
        self.items = []
        self.build_ui()

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        header = ttk.Frame(self.root, padding=14)
        header.pack(fill="x")
        ttk.Label(header, text="منظّم الوسائط", font=("Arial", 20, "bold")).pack(anchor="e")
        ttk.Label(header, text="رتّب صورك وفيديوهاتك بأمان — لا يتم نقل أو حذف أي ملف أثناء الفحص.",
                  font=("Arial", 10)).pack(anchor="e", pady=(4, 0))

        controls = ttk.Frame(self.root, padding=(14, 4))
        controls.pack(fill="x")
        ttk.Button(controls, text="اختيار مجلد", command=self.choose_folder).pack(side="right", padx=4)
        ttk.Button(controls, text="فحص الملفات", command=self.scan).pack(side="right", padx=4)
        ttk.Button(controls, text="تصدير تقرير CSV", command=self.export_csv).pack(side="right", padx=4)
        self.folder_label = ttk.Label(controls, text="لم يتم اختيار مجلد", foreground="#555")
        self.folder_label.pack(side="left", padx=8)

        filters = ttk.Frame(self.root, padding=(14, 8))
        filters.pack(fill="x")
        ttk.Label(filters, text="نوع الملف:").pack(side="right", padx=5)
        self.kind = tk.StringVar(value="الكل")
        combo = ttk.Combobox(filters, textvariable=self.kind, values=["الكل", "صور", "فيديو"], state="readonly", width=12)
        combo.pack(side="right")
        combo.bind("<<ComboboxSelected>>", lambda _e: self.populate())
        self.search = tk.StringVar()
        ttk.Label(filters, text="بحث:").pack(side="right", padx=(18, 5))
        search_entry = ttk.Entry(filters, textvariable=self.search, width=28)
        search_entry.pack(side="right")
        search_entry.bind("<KeyRelease>", lambda _e: self.populate())

        columns = ("name", "type", "size", "date", "path")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings")
        headings = [("name", "اسم الملف", 230), ("type", "النوع", 80),
                    ("size", "الحجم", 100), ("date", "تاريخ التعديل", 150),
                    ("path", "المسار", 420)]
        for col, title, width in headings:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="e")
        self.tree.pack(fill="both", expand=True, padx=14, pady=8)

        self.status = ttk.Label(self.root, text="جاهز", anchor="e", padding=10)
        self.status.pack(fill="x")

    def choose_folder(self):
        folder = filedialog.askdirectory(title="اختر مجلد الصور والفيديوهات")
        if folder:
            self.source = folder
            self.folder_label.config(text=folder)
            self.status.config(text="تم اختيار المجلد. اضغط «فحص الملفات».")

    def scan(self):
        if not self.source:
            messagebox.showinfo("تنبيه", "اختر مجلداً أولاً.")
            return
        self.items = []
        for current, dirs, names in os.walk(self.source):
            # تجاهل مجلدات النظام الشائعة
            dirs[:] = [d for d in dirs if d not in {"$RECYCLE.BIN", "System Volume Information"}]
            for name in names:
                path = Path(current) / name
                ext = path.suffix.lower()
                if ext in IMAGE_EXTS or ext in VIDEO_EXTS:
                    try:
                        stat = path.stat()
                        kind = "صورة" if ext in IMAGE_EXTS else "فيديو"
                        self.items.append({
                            "name": name, "type": kind, "size": stat.st_size,
                            "date": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                            "path": str(path)
                        })
                    except (OSError, PermissionError):
                        continue
        self.populate()
        images = sum(1 for x in self.items if x["type"] == "صورة")
        videos = len(self.items) - images
        self.status.config(text=f"اكتمل الفحص: {len(self.items)} ملف — {images} صورة، {videos} فيديو. لم يتم تعديل أي ملف.")

    def populate(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        query = self.search.get().strip().lower()
        kind = self.kind.get()
        shown = 0
        for item in self.items:
            if kind != "الكل" and item["type"] != kind:
                continue
            if query and query not in item["name"].lower() and query not in item["path"].lower():
                continue
            size_mb = item["size"] / (1024 * 1024)
            self.tree.insert("", "end", values=(item["name"], item["type"], f"{size_mb:.2f} MB",
                                                item["date"], item["path"]))
            shown += 1
        self.status.config(text=f"المعروض: {shown} من أصل {len(self.items)} ملف")

    def export_csv(self):
        if not self.items:
            messagebox.showinfo("تنبيه", "افحص مجلداً أولاً.")
            return
        destination = filedialog.asksaveasfilename(
            title="حفظ التقرير", defaultextension=".csv",
            filetypes=[("CSV", "*.csv")], initialfile="media_report.csv")
        if not destination:
            return
        try:
            with open(destination, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["name", "type", "size", "date", "path"])
                writer.writeheader()
                writer.writerows(self.items)
            messagebox.showinfo("تم", f"تم حفظ التقرير في:\n{destination}")
        except OSError as exc:
            messagebox.showerror("خطأ", str(exc))

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaOrganizer(root)
    root.mainloop()
