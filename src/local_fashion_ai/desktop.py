"""Offline-first Tk rendering and controls for the desktop session."""

import tkinter as tk
from base64 import b64encode
from math import ceil
from pathlib import Path
from tkinter import filedialog, font, messagebox, ttk

from local_fashion_ai.backend import BackendError, Color, FashionOptions, Preset
from local_fashion_ai.desktop_session import DesktopSession, Preview, Stroke
from local_fashion_ai.engines.base import JobStatus
from local_fashion_ai.ui_state import Language, controls_for, parse_options, status_text

_BACKGROUND = "#111820"
_CARD = "#1b2530"
_CANVAS = "#10161e"
_FIELD = "#293748"
_TEXT = "#f2f6fa"
_MUTED = "#b9c6d4"
_ACCENT = "#78e1c0"
_MASK = "#56daa9"
_ACTIVE = {JobStatus.PENDING, JobStatus.RUNNING}
_MAX_STROKES = 64
_MAX_POINTS = 256
_MAX_MASK_POINTS = 4096
_VIETNAMESE_GLYPHS = "Ảậểộỵ"

_COPY = {
    "language": ("English", "Tiếng Việt"),
    "options": ("Tùy chọn", "Settings"),
    "open": ("Mở ảnh", "Open image"),
    "source": ("Ảnh nguồn", "Source"),
    "result": ("Kết quả", "Result"),
    "empty_source": ("Chọn ảnh PNG, JPEG hoặc WebP", "Choose a PNG, JPEG or WebP image"),
    "empty_result": ("Kết quả sẽ hiển thị ở đây", "The result will appear here"),
    "mask": ("Xem mask", "View mask"),
    "overlay": ("Xem ảnh và mask", "View image and mask"),
    "clear_mask": ("Xóa mask", "Clear mask"),
    "brush": ("Cỡ cọ", "Brush size"),
    "preset": ("Trang phục", "Outfit"),
    "color": ("Màu", "Color"),
    "seed": ("Seed", "Seed"),
    "generate": ("Tạo ảnh", "Generate"),
    "permission_required": ("Xác nhận quyền sử dụng ảnh.", "Confirm permission to use the image."),
    "permission_prompt": (
        "Bạn có quyền sử dụng ảnh, đã có sự đồng thuận cần thiết và chỉ chỉnh trang phục?",
        "Do you have permission, any required consent, and intend only to edit clothing?",
    ),
    "cancel": ("Hủy", "Cancel"),
    "export": ("Lưu PNG", "Save PNG"),
    "delete": ("Xóa kết quả", "Clear result"),
    "confirm_delete": ("Xóa kết quả khỏi phiên này?", "Clear the result from this session?"),
    "engine_pending": ("Engine · Chưa xác minh", "Engine · Not verified"),
    "engine_ready": ("Engine · Đã xác minh", "Engine · Verified"),
    "gpu": ("GPU · Chưa xác minh", "GPU · Not verified"),
    "busy": ("Đang thực hiện…", "Working…"),
    "invalid_options": ("Seed phải là số nguyên từ 0 đến 2⁶⁴−1.",
                        "Enter an integer seed from 0 to 2⁶⁴−1."),
    "preview_failed": ("Không thể hiển thị ảnh xem trước.", "Could not display the preview."),
    "stroke_limit": ("Đã đạt giới hạn nét vẽ.", "The mask stroke limit has been reached."),
    "source_failed": ("Không thể mở ảnh này.", "Could not open this image."),
    "generate_failed": ("Không thể tạo tác vụ.", "Could not start the job."),
    "status_failed": ("Không thể kiểm tra trạng thái tác vụ.", "Could not check job status."),
    "result_failed": ("Không thể lấy ảnh kết quả.", "Could not retrieve the result."),
    "close_failed": ("Job chưa được dọn. Hãy thử lại.", "Job cleanup is pending. Try again."),
    "close_timeout": ("Đã hết hạn chờ dọn job.", "Job cleanup timed out."),
    "cancel_failed": ("Engine chưa xác nhận hủy.", "The engine did not confirm cancellation."),
    "cleanup_failed": ("Không thể dọn tài nguyên tác vụ.", "Could not clean up the job."),
    "export_failed": ("Không thể lưu ảnh PNG.", "Could not save the PNG."),
    "job_timeout": ("Tác vụ đã quá thời hạn chờ.", "The job deadline has elapsed."),
    "inconsistent_state": ("Tác vụ cần được đối chiếu lại.", "The job needs reconciliation."),
}

_PRESETS = {
    Preset.CASUAL: ("Áo khoác thường ngày", "Casual jacket"),
    Preset.OFFICE: ("Áo khoác công sở", "Office blazer"),
    Preset.EVENING: ("Trang phục dạ hội", "Evening outfit"),
    Preset.SPORT: ("Trang phục thể thao", "Sportswear"),
}
_COLORS = {
    Color.BLACK: ("Đen", "Black"),
    Color.BLUE: ("Xanh dương", "Blue"),
    Color.GREEN: ("Xanh lá", "Green"),
    Color.WHITE: ("Trắng", "White"),
}


class DesktopApp:
    """Run dialogs, paint previews and poll the session on Tk's main thread."""

    def __init__(self, root: tk.Tk, session: DesktopSession) -> None:
        self._root = root
        self._session = session
        self._language = Language.VI
        self._source: Preview | None = None
        self._result: Preview | None = None
        self._source_photo: tk.PhotoImage | None = None
        self._result_photo: tk.PhotoImage | None = None
        self._scaled_photos: dict[tk.Canvas, tuple[tk.PhotoImage, int, tk.PhotoImage]] = {}
        self._strokes: list[Stroke] = []
        self._points: list[tuple[int, int]] = []
        self._stroke_radius = 1
        self._source_box: tuple[int, int, int, int, int] | None = None
        self._mask_only = False
        self._notice: str | None = None
        self._labels: dict[str, tk.Widget] = {}
        self._seed = tk.StringVar(root, "0")
        self._brush = tk.DoubleVar(root, 20)
        self._job_text = tk.StringVar(root)
        self._engine_text = tk.StringVar(root)
        self._closing = False

        root.title("Local Fashion AI")
        root.configure(background=_BACKGROUND)
        root.geometry("1280x760")
        root.minsize(920, 580)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self._configure_theme()
        self._build_layout()
        self._localize()
        self._refresh_controls()
        root.protocol("WM_DELETE_WINDOW", self._close)
        root.after(100, self._tick)

    def _configure_theme(self) -> None:
        style = ttk.Style(self._root)
        style.theme_use("clam")
        heading_family = self._configure_vietnamese_fonts()
        style.configure("TFrame", background=_BACKGROUND)
        style.configure("Card.TFrame", background=_CARD)
        style.configure("TLabel", background=_BACKGROUND, foreground=_TEXT)
        style.configure("Title.TLabel", font=(heading_family, 22, "bold"))
        style.configure("Card.TLabel", background=_CARD, foreground=_TEXT)
        style.configure("Heading.TLabel", background=_CARD, foreground=_TEXT,
                        font=(heading_family, 14, "bold"))
        style.configure("Status.TLabel", foreground=_MUTED)
        style.configure("TButton", background=_FIELD, foreground=_TEXT, padding=(10, 7))
        style.map("TButton", background=[("active", "#3a4d60")],
                  foreground=[("disabled", "#9aa9b9")])
        style.configure("Primary.TButton", background=_ACCENT, foreground=_BACKGROUND)
        style.map("Primary.TButton",
                  background=[("disabled", _FIELD), ("active", "#a4f1d9")],
                  foreground=[("disabled", _MUTED)])
        style.configure("TCombobox", background=_FIELD, fieldbackground=_FIELD,
                        foreground=_TEXT, arrowcolor=_TEXT, padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", _FIELD)],
                  selectbackground=[("readonly", _FIELD)],
                  selectforeground=[("readonly", _TEXT)])
        style.configure("TEntry", fieldbackground=_FIELD, foreground=_TEXT,
                        insertcolor=_TEXT, padding=4)
        style.configure("Horizontal.TScale", background=_FIELD, troughcolor=_CANVAS)

    def _configure_vietnamese_fonts(self) -> str:
        """Use the installed Unicode bitmap font when core X11 fonts lack Vietnamese."""
        if self._root.tk.call("tk", "windowingsystem") != "x11":
            return "Segoe UI"
        default = font.nametofont("TkDefaultFont", root=self._root)
        if all(default.measure(char) > 0 for char in _VIETNAMESE_GLYPHS):
            return default.actual("family")
        families = {family.casefold(): family for family in font.families(self._root)}
        if "unifont" not in families:
            return default.actual("family")
        family = families["unifont"]
        probe = font.Font(root=self._root, family=family, size=12)
        if all(probe.measure(char) > 0 for char in _VIETNAMESE_GLYPHS):
            for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                         "TkCaptionFont", "TkSmallCaptionFont"):
                font.nametofont(name, root=self._root).configure(family=family)
            self._root.option_add("*TCombobox*Listbox.font", "TkTextFont")
            return family
        return default.actual("family")

    def _label(self, parent: ttk.Frame, key: str, *, style: str = "Card.TLabel") -> ttk.Label:
        label = ttk.Label(parent, style=style)
        self._labels[key] = label
        return label

    def _button(
        self, parent: ttk.Frame, key: str, command, *, style: str = "TButton"
    ) -> ttk.Button:
        button = ttk.Button(parent, command=command, style=style, takefocus=True)
        self._labels[key] = button
        return button

    def _build_layout(self) -> None:
        header = ttk.Frame(self._root, padding=(22, 14))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Local Fashion AI", style="Title.TLabel").grid(sticky="w")
        ttk.Label(header, textvariable=self._engine_text, style="Status.TLabel").grid(
            row=0, column=1, padx=12
        )
        self._label(header, "gpu", style="Status.TLabel").grid(row=0, column=2, padx=12)
        self._button(header, "language", self._switch_language).grid(row=0, column=3)

        body = ttk.Frame(self._root, padding=(22, 4, 22, 12))
        body.grid(row=1, column=0, sticky="nsew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure((1, 2), weight=1, uniform="preview")
        sidebar = ttk.Frame(body, style="Card.TFrame", padding=12)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        sidebar.columnconfigure(0, weight=1)
        self._label(sidebar, "options", style="Heading.TLabel").grid(sticky="w", pady=(0, 12))
        self._label(sidebar, "preset").grid(row=1, sticky="w")
        self._preset = ttk.Combobox(sidebar, state="readonly", width=20)
        self._preset.grid(row=2, sticky="ew", pady=(3, 12))
        self._label(sidebar, "color").grid(row=3, sticky="w")
        self._color = ttk.Combobox(sidebar, state="readonly", width=20)
        self._color.grid(row=4, sticky="ew", pady=(3, 12))
        self._label(sidebar, "seed").grid(row=5, sticky="w")
        ttk.Entry(sidebar, textvariable=self._seed, width=20).grid(
            row=6, sticky="ew", pady=(3, 14)
        )
        self._button(sidebar, "generate", self._generate, style="Primary.TButton").grid(
            row=7, sticky="ew", pady=(4, 6)
        )
        self._button(sidebar, "cancel", self._cancel).grid(row=8, sticky="ew")

        source = ttk.Frame(body, style="Card.TFrame", padding=12)
        source.grid(row=0, column=1, sticky="nsew", padx=(0, 6))
        source.rowconfigure(1, weight=1)
        source.columnconfigure(0, weight=1)
        self._label(source, "source", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        self._button(source, "open", self._open).grid(row=0, column=1, sticky="e")
        self._source_canvas = tk.Canvas(
            source, background=_CANVAS, highlightthickness=0, cursor="crosshair", width=260,
            height=250,
        )
        self._source_canvas.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=10)
        mask_actions = ttk.Frame(source, style="Card.TFrame")
        mask_actions.grid(row=2, column=0, columnspan=2, sticky="ew")
        self._button(mask_actions, "mask", self._toggle_mask).pack(side="left", padx=(0, 5))
        self._button(mask_actions, "clear_mask", self._clear_mask).pack(side="left")
        brush_controls = ttk.Frame(source, style="Card.TFrame")
        brush_controls.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(9, 0))
        self._label(brush_controls, "brush").pack(side="left", padx=(0, 10))
        ttk.Scale(
            brush_controls, from_=2, to=48, variable=self._brush, orient="horizontal"
        ).pack(side="left", fill="x", expand=True)

        result = ttk.Frame(body, style="Card.TFrame", padding=12)
        result.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        result.rowconfigure(1, weight=1)
        result.columnconfigure(0, weight=1)
        self._label(result, "result", style="Heading.TLabel").grid(row=0, sticky="w")
        self._result_canvas = tk.Canvas(
            result, background=_CANVAS, highlightthickness=0, width=260, height=270
        )
        self._result_canvas.grid(row=1, sticky="nsew", pady=10)
        result_actions = ttk.Frame(result, style="Card.TFrame")
        result_actions.grid(row=2, sticky="ew")
        self._button(result_actions, "export", self._export).pack(side="left", padx=(0, 5))
        self._button(result_actions, "delete", self._delete).pack(side="left")

        ttk.Label(self._root, textvariable=self._job_text, style="Status.TLabel",
                  padding=(22, 0, 22, 14)).grid(row=2, column=0, sticky="ew")
        self._source_canvas.bind("<Configure>", lambda _event: self._render_source())
        self._result_canvas.bind("<Configure>", lambda _event: self._render_result())
        self._source_canvas.bind("<ButtonPress-1>", self._begin_stroke)
        self._source_canvas.bind("<B1-Motion>", self._extend_stroke)
        self._source_canvas.bind("<ButtonRelease-1>", self._end_stroke)

    def _translation(self, messages: tuple[str, str]) -> str:
        return messages[int(self._language == Language.EN)]

    def _text(self, key: str) -> str:
        return self._translation(_COPY[key])

    def _switch_language(self) -> None:
        self._language = Language.EN if self._language == Language.VI else Language.VI
        self._localize()

    def _localize(self) -> None:
        preset_index = max(0, self._preset.current())
        color_index = max(0, self._color.current())
        for key, widget in self._labels.items():
            widget.configure(text=self._text(key))
        self._preset.configure(values=tuple(map(self._translation, _PRESETS.values())))
        self._color.configure(values=tuple(map(self._translation, _COLORS.values())))
        self._preset.current(preset_index)
        self._color.current(color_index)
        self._labels["mask"].configure(text=self._text("overlay" if self._mask_only else "mask"))
        self._render_source()
        self._render_result()
        self._refresh_controls()

    def _load_preview(self, preview: Preview | None) -> tk.PhotoImage | None:
        if preview is None:
            return None
        try:
            photo = tk.PhotoImage(
                master=self._root, data=b64encode(preview.png).decode("ascii"), format="png"
            )
            if (photo.width(), photo.height()) == (preview.width, preview.height):
                return photo
        except tk.TclError:
            pass
        self._notice = "preview_failed"
        return None

    def _render_preview(
        self, canvas: tk.Canvas, photo: tk.PhotoImage | None, placeholder: str
    ) -> tuple[int, int, int, int, int] | None:
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        if photo is None:
            canvas.create_text(width // 2, height // 2, text=self._text(placeholder),
                               fill=_MUTED, width=max(1, width - 16), justify="center")
            self._scaled_photos.pop(canvas, None)
            return None
        stride = max(1, ceil(photo.width() / width), ceil(photo.height() / height))
        previous = self._scaled_photos.get(canvas)
        if previous is not None and previous[0] is photo and previous[1] == stride:
            shown = previous[2]
        else:
            shown = photo if stride == 1 else photo.subsample(stride)
            self._scaled_photos[canvas] = (photo, stride, shown)
        left = (width - shown.width()) // 2
        top = (height - shown.height()) // 2
        canvas.create_image(left, top, image=shown, anchor="nw", tags="photo")
        return left, top, shown.width(), shown.height(), stride

    def _render_source(self) -> None:
        self._source_box = self._render_preview(
            self._source_canvas, self._source_photo, "empty_source"
        )
        self._render_mask()

    def _render_result(self) -> None:
        self._render_preview(self._result_canvas, self._result_photo, "empty_result")

    def _render_mask(self) -> None:
        canvas = self._source_canvas
        canvas.delete("mask_art")
        if self._source_box is None:
            return
        left, top, width, height, stride = self._source_box
        right, bottom = left + width, top + height
        if self._mask_only:
            canvas.create_rectangle(left, top, right, bottom, fill="#000000",
                                    outline="", tags="mask_art")
        for stroke in self._strokes + ([Stroke(tuple(self._points), self._stroke_radius)]
                                       if self._points else []):
            points = [coordinate for x, y in stroke.points
                      for coordinate in (left + x / stride, top + y / stride)]
            color = "#ffffff" if self._mask_only else _MASK
            radius = max(0.5, stroke.radius / stride)
            style = {
                "fill": color, "tags": "mask_art", "stipple": "" if self._mask_only else "gray50",
            }
            if len(points) == 2:
                x, y = points
                canvas.create_oval(x - radius, y - radius, x + radius, y + radius,
                                   outline="", **style)
            else:
                canvas.create_line(*points, width=radius * 2, capstyle=tk.ROUND,
                                   joinstyle=tk.ROUND, **style)
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        for bounds in (
            (0, 0, left, canvas_height), (right, 0, canvas_width, canvas_height),
            (left, 0, right, top), (left, bottom, right, canvas_height),
        ):
            canvas.create_rectangle(*bounds, fill=_CANVAS, outline="", tags="mask_art")

    def _point(self, event: tk.Event) -> tuple[int, int] | None:
        if self._source_box is None:
            return None
        left, top, width, height, stride = self._source_box
        x, y = event.x - left, event.y - top
        if 0 <= x < width and 0 <= y < height:
            return x * stride, y * stride
        return None

    def _begin_stroke(self, event: tk.Event) -> None:
        if not self._can_edit():
            return
        point = self._point(event)
        if point is None:
            return
        if len(self._strokes) >= _MAX_STROKES or self._mask_point_count() >= _MAX_MASK_POINTS:
            self._notice = "stroke_limit"
            self._refresh_controls()
            return
        self._notice = None
        self._points = [point]
        self._stroke_radius = round(self._brush.get())
        self._render_mask()

    def _extend_stroke(self, event: tk.Event) -> None:
        if (
            not self._points or len(self._points) >= _MAX_POINTS
            or self._mask_point_count() >= _MAX_MASK_POINTS
        ):
            return
        point = self._point(event)
        if point is not None and point != self._points[-1]:
            self._points.append(point)
            self._render_mask()

    def _end_stroke(self, event: tk.Event) -> None:
        self._extend_stroke(event)
        if self._points:
            self._strokes.append(Stroke(tuple(self._points), self._stroke_radius))
            self._points.clear()
            self._render_mask()
            self._refresh_controls()

    def _mask_point_count(self) -> int:
        return len(self._points) + sum(len(stroke.points) for stroke in self._strokes)

    def _can_edit(self) -> bool:
        return (
            self._source_photo is not None and not self._session.busy
            and self._session.status not in _ACTIVE and not self._closing
        )

    def _toggle_mask(self) -> None:
        self._mask_only = not self._mask_only
        self._labels["mask"].configure(text=self._text("overlay" if self._mask_only else "mask"))
        self._render_mask()

    def _clear_mask(self) -> None:
        self._strokes.clear()
        self._points.clear()
        self._notice = None
        self._render_mask()
        self._refresh_controls()

    def _open(self) -> None:
        path = filedialog.askopenfilename(
            parent=self._root, title=self._text("open"),
            filetypes=(("PNG, JPEG, WebP", "*.png *.jpg *.jpeg *.webp"),)
        )
        if path:
            self._notice = None
            self._session.open_source(Path(path))
            self._refresh_controls()

    def _form_options(self) -> FashionOptions:
        preset = tuple(_PRESETS)[self._preset.current()]
        color = tuple(_COLORS)[self._color.current()]
        return parse_options(preset.name, color.name, self._seed.get())

    def _generate(self) -> None:
        try:
            options = self._form_options()
        except BackendError:
            self._notice = "invalid_options"
        else:
            self._notice = None
            if messagebox.askyesno(
                self._text("permission_required"),
                self._text("permission_prompt"),
                parent=self._root,
                default=messagebox.NO,
            ):
                self._session.generate(tuple(self._strokes), options, permission_confirmed=True)
        self._refresh_controls()

    def _cancel(self) -> None:
        self._notice = None
        self._session.cancel()
        self._refresh_controls()

    def _export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self._root, title=self._text("export"), defaultextension=".png",
            initialfile="local-fashion-result.png", filetypes=(("PNG", "*.png"),)
        )
        if path:
            self._notice = None
            self._session.export_result(Path(path))
            self._refresh_controls()

    def _delete(self) -> None:
        if messagebox.askyesno(
            self._text("delete"), self._text("confirm_delete"), parent=self._root
        ):
            self._notice = None
            self._session.clear_result()
            self._refresh_controls()

    def _refresh_controls(self) -> None:
        session = self._session
        idle = not session.busy and not self._closing
        controls = controls_for(
            session.status, verified=session.verified,
            has_valid_inputs=self._source_photo is not None and bool(self._strokes),
            has_valid_result=session.result_preview is not None,
        )
        for key, enabled in (
            ("open", session.status not in _ACTIVE),
            ("generate", controls.generate and session.status is None),
            ("cancel", controls.cancel),
            ("mask", self._source_photo is not None),
            ("clear_mask", self._can_edit() and bool(self._strokes)),
            ("export", controls.download),
            ("delete", session.status is not None and session.status not in _ACTIVE),
        ):
            self._labels[key].configure(state="normal" if enabled and idle else "disabled")
        self._engine_text.set(self._text("engine_ready" if session.verified else "engine_pending"))
        notice = self._notice or session.error
        if notice:
            self._job_text.set(self._text(notice if notice in _COPY else "inconsistent_state"))
        elif session.busy:
            self._job_text.set(self._text("busy"))
        else:
            self._job_text.set(
                status_text(self._language, session.status, verified=session.verified)
            )

    def _tick(self) -> None:
        session = self._session
        session.poll()
        if session.closed:
            self._root.destroy()
            return
        if self._closing and session.error == "close_failed":
            self._closing = False
            self._notice = None
        if self._source is not session.source:
            self._source = session.source
            self._source_photo = self._load_preview(self._source)
            self._strokes.clear()
            self._points.clear()
            self._render_source()
        if self._result is not session.result_preview:
            self._result = session.result_preview
            self._result_photo = self._load_preview(self._result)
            self._render_result()
        self._refresh_controls()
        self._root.after(100, self._tick)

    def _close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._notice = None
        self._session.close()
        self._refresh_controls()
        self._root.after(2000, self._close_timeout)

    def _close_timeout(self) -> None:
        if self._closing:
            self._notice = "close_timeout"
            self._refresh_controls()


def main() -> int:
    try:
        root = tk.Tk()
    except tk.TclError:
        print("Local Fashion AI desktop requires a usable Tcl/Tk display.")
        return 2
    DesktopApp(root, DesktopSession())
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
