"""
Instagram 自動投稿ツール - GUIアプリケーション
tkinter を使用した軽量UIで低スペックPCでも動作します
"""

import io
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, scrolledtext, ttk
from urllib.request import urlopen

from PIL import Image, ImageTk

import instagram_api as api

# ============================================================
# カラーパレット（Instagramブランドカラー）
# ============================================================
COLORS = {
    "bg": "#FAFAFA",
    "panel": "#FFFFFF",
    "accent": "#E1306C",
    "accent_dark": "#C13584",
    "accent_light": "#F77737",
    "border": "#DBDBDB",
    "text": "#262626",
    "subtext": "#8E8E8E",
    "success": "#58C322",
    "error": "#ED4956",
    "warning": "#FDCB58",
}

PREVIEW_SIZE = (300, 300)


class InstagramPosterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Instagram 自動投稿ツール")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self._preview_image_ref = None  # GC防止

        self._build_ui()
        self._center_window()

    # ----------------------------------------------------------
    # ウィンドウをスクリーン中央に配置
    # ----------------------------------------------------------
    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    # ----------------------------------------------------------
    # UI 構築
    # ----------------------------------------------------------
    def _build_ui(self):
        # ---- ヘッダー ----
        header = tk.Frame(self, bg=COLORS["accent"], height=56)
        header.pack(fill="x")
        title_font = tkfont.Font(family="Helvetica", size=16, weight="bold")
        tk.Label(
            header,
            text="📸  Instagram 自動投稿ツール",
            bg=COLORS["accent"],
            fg="white",
            font=title_font,
            pady=12,
        ).pack()

        # ---- メインコンテナ ----
        main = tk.Frame(self, bg=COLORS["bg"], padx=20, pady=16)
        main.pack(fill="both", expand=True)

        # 左カラム（入力フォーム）
        left = tk.Frame(main, bg=COLORS["bg"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        # 右カラム（プレビュー）
        right = tk.Frame(main, bg=COLORS["bg"])
        right.grid(row=0, column=1, sticky="nsew")

        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=0)

        self._build_form(left)
        self._build_preview(right)
        self._build_status_bar()

    def _section_label(self, parent: tk.Frame, text: str):
        f = tkfont.Font(family="Helvetica", size=10, weight="bold")
        tk.Label(parent, text=text, bg=COLORS["bg"], fg=COLORS["subtext"], font=f).pack(
            anchor="w", pady=(10, 2)
        )

    # ----------------------------------------------------------
    # 入力フォーム（左カラム）
    # ----------------------------------------------------------
    def _build_form(self, parent: tk.Frame):
        entry_style = {
            "relief": "solid",
            "bd": 1,
            "bg": COLORS["panel"],
            "fg": COLORS["text"],
            "insertbackground": COLORS["text"],
            "font": ("Helvetica", 10),
            "highlightthickness": 1,
            "highlightbackground": COLORS["border"],
            "highlightcolor": COLORS["accent"],
        }

        # 認証確認ボタン
        self._section_label(parent, "認証情報")
        auth_frame = tk.Frame(parent, bg=COLORS["bg"])
        auth_frame.pack(fill="x")
        self.auth_status_var = tk.StringVar(value="未確認")
        self.auth_label = tk.Label(
            auth_frame,
            textvariable=self.auth_status_var,
            bg=COLORS["bg"],
            fg=COLORS["subtext"],
            font=("Helvetica", 9),
        )
        self.auth_label.pack(side="left", pady=4)
        tk.Button(
            auth_frame,
            text="接続テスト",
            command=self._check_auth,
            bg=COLORS["border"],
            fg=COLORS["text"],
            relief="flat",
            padx=10,
            cursor="hand2",
        ).pack(side="right")

        # 画像URL
        self._section_label(parent, "画像URL（公開アクセス可能なURL）")
        url_row = tk.Frame(parent, bg=COLORS["bg"])
        url_row.pack(fill="x")
        self.url_entry = tk.Entry(url_row, width=38, **entry_style)
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))
        tk.Button(
            url_row,
            text="プレビュー",
            command=self._load_preview,
            bg=COLORS["accent"],
            fg="white",
            activebackground=COLORS["accent_dark"],
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

        # キャプション
        self._section_label(parent, "キャプション（絵文字・ハッシュタグ対応）")
        self.caption_text = scrolledtext.ScrolledText(
            parent,
            width=40,
            height=6,
            wrap="word",
            relief="solid",
            bd=1,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            font=("Helvetica", 10),
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        self.caption_text.pack(fill="x", pady=(0, 4))

        # 文字数カウンター
        char_row = tk.Frame(parent, bg=COLORS["bg"])
        char_row.pack(fill="x")
        self.char_count_var = tk.StringVar(value="0 / 2200 文字")
        tk.Label(
            char_row,
            textvariable=self.char_count_var,
            bg=COLORS["bg"],
            fg=COLORS["subtext"],
            font=("Helvetica", 8),
        ).pack(side="right")
        self.caption_text.bind("<KeyRelease>", self._update_char_count)

        # 投稿ボタン
        tk.Frame(parent, bg=COLORS["border"], height=1).pack(fill="x", pady=12)
        self.post_button = tk.Button(
            parent,
            text="▶  Instagramに投稿する",
            command=self._post,
            bg=COLORS["accent"],
            fg="white",
            activebackground=COLORS["accent_dark"],
            activeforeground="white",
            relief="flat",
            font=("Helvetica", 12, "bold"),
            pady=12,
            cursor="hand2",
        )
        self.post_button.pack(fill="x")

    # ----------------------------------------------------------
    # プレビューパネル（右カラム）
    # ----------------------------------------------------------
    def _build_preview(self, parent: tk.Frame):
        f = tkfont.Font(family="Helvetica", size=10, weight="bold")
        tk.Label(parent, text="プレビュー", bg=COLORS["bg"], fg=COLORS["subtext"], font=f).pack(
            anchor="w", pady=(10, 6)
        )

        # 画像表示エリア
        preview_outer = tk.Frame(
            parent,
            bg=COLORS["border"],
            width=PREVIEW_SIZE[0] + 2,
            height=PREVIEW_SIZE[1] + 2,
        )
        preview_outer.pack_propagate(False)
        preview_outer.pack()

        self.preview_label = tk.Label(
            preview_outer,
            bg="#EFEFEF",
            text="画像URLを入力して\n「プレビュー」をクリック",
            fg=COLORS["subtext"],
            font=("Helvetica", 10),
            width=PREVIEW_SIZE[0],
            height=PREVIEW_SIZE[1],
        )
        self.preview_label.pack(fill="both", expand=True)

        # プレビューキャプション
        self.preview_caption_var = tk.StringVar(value="")
        tk.Label(
            parent,
            textvariable=self.preview_caption_var,
            bg=COLORS["bg"],
            fg=COLORS["text"],
            font=("Helvetica", 9),
            wraplength=PREVIEW_SIZE[0],
            justify="left",
        ).pack(anchor="w", pady=(6, 0))

    # ----------------------------------------------------------
    # ステータスバー
    # ----------------------------------------------------------
    def _build_status_bar(self):
        bar = tk.Frame(self, bg=COLORS["border"], height=1)
        bar.pack(fill="x")
        self.status_var = tk.StringVar(value="準備完了")
        self.status_label = tk.Label(
            self,
            textvariable=self.status_var,
            bg=COLORS["bg"],
            fg=COLORS["subtext"],
            font=("Helvetica", 9),
            anchor="w",
            padx=20,
            pady=6,
        )
        self.status_label.pack(fill="x")

        self.progress = ttk.Progressbar(self, mode="indeterminate", length=200)

    # ----------------------------------------------------------
    # ロジック
    # ----------------------------------------------------------
    def _set_status(self, msg: str, color: str = COLORS["subtext"]):
        self.status_var.set(msg)
        self.status_label.configure(fg=color)

    def _update_char_count(self, _event=None):
        count = len(self.caption_text.get("1.0", "end-1c"))
        color = COLORS["error"] if count > 2200 else COLORS["subtext"]
        self.char_count_var.set(f"{count} / 2200 文字")
        # ラベルの色を変える
        for widget in self.status_label.master.winfo_children():
            if isinstance(widget, tk.Label) and widget.cget("textvariable") == str(
                self.char_count_var
            ):
                widget.configure(fg=color)

    def _check_auth(self):
        self.auth_status_var.set("確認中…")
        self.auth_label.configure(fg=COLORS["subtext"])
        self._set_status("認証情報を確認しています…")

        def _run():
            result = api.validate_credentials()
            self.after(0, lambda: self._on_auth_result(result))

        threading.Thread(target=_run, daemon=True).start()

    def _on_auth_result(self, result: dict):
        if result["success"]:
            self.auth_status_var.set(f"✔  {result['message']}")
            self.auth_label.configure(fg=COLORS["success"])
            self._set_status("認証OK", COLORS["success"])
        else:
            self.auth_status_var.set(f"✖  {result['message']}")
            self.auth_label.configure(fg=COLORS["error"])
            self._set_status(f"認証エラー: {result['message']}", COLORS["error"])

    def _load_preview(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("入力エラー", "画像URLを入力してください。")
            return
        self._set_status("画像を読み込んでいます…")
        self.preview_label.configure(text="読み込み中…", image="")

        def _run():
            try:
                with urlopen(url, timeout=10) as resp:
                    data = resp.read()
                img = Image.open(io.BytesIO(data))
                img.thumbnail(PREVIEW_SIZE, Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.after(0, lambda: self._show_preview(photo))
            except Exception as exc:
                self.after(0, lambda: self._preview_error(str(exc)))

        threading.Thread(target=_run, daemon=True).start()

    def _show_preview(self, photo):
        self._preview_image_ref = photo  # GC防止
        self.preview_label.configure(image=photo, text="")
        caption = self.caption_text.get("1.0", "end-1c").strip()
        preview_text = caption[:80] + ("…" if len(caption) > 80 else "")
        self.preview_caption_var.set(preview_text)
        self._set_status("プレビュー表示完了", COLORS["success"])

    def _preview_error(self, msg: str):
        self.preview_label.configure(text=f"読み込み失敗\n{msg}", image="")
        self._set_status(f"画像読み込みエラー: {msg}", COLORS["error"])

    def _post(self):
        url = self.url_entry.get().strip()
        caption = self.caption_text.get("1.0", "end-1c").strip()
        if not url:
            messagebox.showwarning("入力エラー", "画像URLを入力してください。")
            return
        if len(caption) > 2200:
            messagebox.showwarning("入力エラー", "キャプションは2200文字以内にしてください。")
            return

        if not messagebox.askyesno(
            "投稿確認",
            f"以下の内容でInstagramに投稿しますか？\n\n画像URL:\n{url[:60]}{'...' if len(url) > 60 else ''}\n\nキャプション:\n{caption[:100]}{'...' if len(caption) > 100 else ''}",
        ):
            return

        self.post_button.configure(state="disabled", text="投稿中…")
        self.progress.pack(fill="x", padx=20, pady=4)
        self.progress.start(10)
        self._set_status("Instagramに投稿しています…")

        def _run():
            result = api.post_to_instagram(url, caption)
            self.after(0, lambda: self._on_post_result(result))

        threading.Thread(target=_run, daemon=True).start()

    def _on_post_result(self, result: dict):
        self.progress.stop()
        self.progress.pack_forget()
        self.post_button.configure(state="normal", text="▶  Instagramに投稿する")

        if result["success"]:
            self._set_status(result["message"], COLORS["success"])
            messagebox.showinfo("投稿完了", result["message"])
        else:
            self._set_status(result["message"], COLORS["error"])
            messagebox.showerror("投稿失敗", result["message"])


# ============================================================
# エントリーポイント
# ============================================================
if __name__ == "__main__":
    app = InstagramPosterApp()
    app.mainloop()
