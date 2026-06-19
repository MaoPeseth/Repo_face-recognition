"""
ui/theme.py
Central theme registry — Dark / Light.
All UI files import Theme.c(key) to read the current color.
Call Theme.toggle() then refresh_theme() on every widget to switch.
"""


class Theme:
    _DARK = {
        "bg":             "#080c14",
        "surface":        "#0d1220",
        "surface2":       "#141928",
        "header_bg":      "#0a0d14",
        "footer_bg":      "#090d18",
        "video_bg":       "#070a10",
        "border":         "#1a1f30",
        "border2":        "#242d42",

        "accent":         "#4fffb0",
        "accent_dim":     "#0e2420",
        "accent_border":  "#4fffb055",

        "warn":           "#ffb04f",
        "warn_dim":       "#2a2010",
        "warn_border":    "#ffb04f55",

        "error":          "#ff5252",
        "error_dim":      "#2a1010",
        "error_border":   "#ff525255",

        "info":           "#7c9cff",
        "info_dim":       "#10102a",
        "info_border":    "#7c9cff44",

        "text":           "#e8f0fe",
        "text2":          "#8ba3c7",
        "text3":          "#3a4a6a",
        "text_muted":     "#252840",

        "scrollbar":      "#1e2540",
        "btn_bg":         "#141928",
        "btn_hover":      "#1a2235",
    }

    _LIGHT = {
        "bg":             "#eef2f8",
        "surface":        "#ffffff",
        "surface2":       "#f4f7fc",
        "header_bg":      "#ffffff",
        "footer_bg":      "#f0f4fb",
        "video_bg":       "#dde6f5",
        "border":         "#ccd8ea",
        "border2":        "#b0c4dd",

        "accent":         "#009e6a",
        "accent_dim":     "#e0f7ef",
        "accent_border":  "#009e6a55",

        "warn":           "#c97000",
        "warn_dim":       "#fff3e0",
        "warn_border":    "#c9700055",

        "error":          "#c62828",
        "error_dim":      "#ffebee",
        "error_border":   "#c6282855",

        "info":           "#3a6fcc",
        "info_dim":       "#e8eeff",
        "info_border":    "#3a6fcc44",

        "text":           "#0d1b2e",
        "text2":          "#3d5a7a",
        "text3":          "#7a9dbf",
        "text_muted":     "#a0b4cc",

        "scrollbar":      "#b0c4dd",
        "btn_bg":         "#edf2fb",
        "btn_hover":      "#dce6f5",
    }

    _mode   = "dark"
    _colors = _DARK

    @classmethod
    def toggle(cls) -> None:
        cls._mode   = "light" if cls._mode == "dark" else "dark"
        cls._colors = cls._LIGHT if cls._mode == "light" else cls._DARK

    @classmethod
    def is_dark(cls) -> bool:
        return cls._mode == "dark"

    @classmethod
    def c(cls, key: str) -> str:
        return cls._colors[key]

    @classmethod
    def mode(cls) -> str:
        return cls._mode

    # ── Convenience: pre-built pill styles ────────────────────────────────
    @classmethod
    def pill_live(cls) -> str:
        return (
            f"background:{cls.c('accent_dim')}; color:{cls.c('accent')};"
            f"border:1px solid {cls.c('accent_border')}; border-radius:10px; padding:3px 14px;"
        )

    @classmethod
    def pill_warn(cls) -> str:
        return (
            f"background:{cls.c('warn_dim')}; color:{cls.c('warn')};"
            f"border:1px solid {cls.c('warn_border')}; border-radius:10px; padding:3px 14px;"
        )

    @classmethod
    def pill_off(cls) -> str:
        return (
            f"background:{cls.c('error_dim')}; color:{cls.c('error')};"
            f"border:1px solid {cls.c('error_border')}; border-radius:10px; padding:3px 14px;"
        )

    @classmethod
    def card_style(cls) -> str:
        return (
            f"QFrame {{ background:{cls.c('surface')};"
            f"border:1px solid {cls.c('border')}; border-radius:14px; }}"
        )
