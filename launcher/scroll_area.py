"""Shared vertical scrolling frame for launcher windows."""
import tkinter as tk
from tkinter import ttk


class VScroll:
    """A frame (`inner`) that scrolls up and down inside `parent` when it is taller than the room it gets: the
    Settings tab at 133 % display scaling and more, or in a small window. The mouse wheel anywhere over it scrolls
    it, and a control that gets the focus (Tab, or anything else that moves it) is scrolled into view. Never
    sideways: `inner` is as wide as the visible area, and the area asks for `inner`'s natural width, so the window's
    usual width check still covers it."""

    def __init__(self, parent, px=int):
        bg = ttk.Style(parent).lookup("TFrame", "background") or parent.winfo_toplevel().cget("background")
        # (no yscrollincrement: with one, Tk keeps the view on whole steps and the last few pixels of the content
        # could never be scrolled to)
        self.canvas = tk.Canvas(parent, background=bg, highlightthickness=0, borderwidth=0, takefocus=0,
                                height=px(200))
        self.bar = ttk.Scrollbar(parent, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = ttk.Frame(self.canvas)
        self.item = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.margin = px(24)                 # what is shown above / below a control scrolled into view
        self.step = px(60)                   # one notch of the mouse wheel
        self.tag = f"VScroll{id(self)}"      # every widget in `inner` gets it (adopt): the wheel and the focus
        self.canvas.bind_class(self.tag, "<MouseWheel>", self._wheel)
        self.canvas.bind_class(self.tag, "<FocusIn>", self._focus, add="+")
        self.inner.bind("<Configure>", lambda _e: self.refresh(), add="+")
        self.canvas.bind("<Configure>", self._resized, add="+")
        for w in (self.canvas, self.bar):
            w.bindtags((self.tag,) + w.bindtags())

    def adopt(self, widget=None):
        """Give `widget` and everything in it (default: all of `inner`) the wheel and the focus handling; call it
        after building the content, and again for widgets added later."""
        w = self.inner if widget is None else widget
        if self.tag not in w.bindtags():
            w.bindtags((self.tag,) + w.bindtags())
        for c in w.winfo_children():
            self.adopt(c)

    def refresh(self):
        """The scrolled region from what `inner` asks for: all of its height can be scrolled to, and the area is as
        wide as `inner` wants to be."""
        w, h = self.inner.winfo_reqwidth(), self.inner.winfo_reqheight()
        self.canvas.configure(scrollregion=(0, 0, w, h), width=w)

    def _resized(self, e):
        self.canvas.itemconfigure(self.item, width=e.width)     # (as wide as the area: no sideways scrolling)

    def _wheel(self, e):
        if e.delta:
            notches = -e.delta // 120 if abs(e.delta) >= 120 else (-1 if e.delta > 0 else 1)
            self.scroll_to(self.canvas.canvasy(0) + notches * self.step)
        return "break"                       # (the page scrolls, not the small text box or table under the mouse)

    def scroll_to(self, y):
        """Put the content's pixel row `y` at the top of the view (as far as the content goes)."""
        content_h = self.inner.winfo_reqheight()
        if content_h > 0:
            self.canvas.yview_moveto(max(0.0, min(y, content_h - self.canvas.winfo_height())) / content_h)

    def _focus(self, e):
        try:
            self.see(e.widget)
        except (tk.TclError, AttributeError):
            pass

    def see(self, widget):
        """Scroll so that `widget` (in `inner`) is in view, with a little room around it; nothing if it is."""
        view_h = self.canvas.winfo_height()
        if view_h <= 1:
            return
        y = widget.winfo_rooty() - self.inner.winfo_rooty()
        h = widget.winfo_height()
        top = self.canvas.canvasy(0)
        if y - self.margin < top:
            self.scroll_to(y - self.margin)
        elif y + h + self.margin > top + view_h:
            self.scroll_to(y + h + self.margin - view_h)


