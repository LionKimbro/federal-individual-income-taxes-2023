#!/usr/bin/env python3
"""
Who Pays U.S. Federal Individual Income Tax? — Tax Year 2023
Self-contained Tkinter/Canvas infographic. Run: python infographic.py
"""

import json
import math
import os
import tkinter as tk
from tkinter import font as tkfont

# ---------------------------------------------------------------------------
# Paths & data loading
# ---------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# IRS SOI tax-year-2023 AGI percentile cutoffs (90th / 50th; top 1% from dataset)
AGI_CUTOFF_90TH = 163_896
AGI_CUTOFF_50TH = 43_613

# Presidential eras for the historical chart (inauguration → next inauguration)
ADMIN_ERAS = [
    ("Bush", 2003, 2009, "#dbeafe"),
    ("Obama", 2009, 2017, "#e0e7ff"),
    ("Trump", 2017, 2021, "#fce7f3"),
    ("Biden", 2021, 2025, "#d1fae5"),
]


def load_json(filename: str) -> dict:
    path = os.path.join(SCRIPT_DIR, filename)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Formatting & enrichment
# ---------------------------------------------------------------------------

def fmt_dollars(amount: float) -> str:
    """Format a dollar amount for display."""
    if amount >= 1_000_000_000_000:
        return f"${amount / 1_000_000_000_000:.2f} trillion"
    if amount >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.1f} billion"
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.1f} million"
    return f"${amount:,.0f}"


def enrich_groups(groups: list[dict], total_revenue: float) -> list[dict]:
    """Add computed tax paid and AGI threshold range to each group."""
    thresholds = [
        ("$675,602+", "Top 1% floor (99th percentile)"),
        (f"${AGI_CUTOFF_90TH:,} – $675,601", "90th–99th percentile"),
        (f"${AGI_CUTOFF_50TH:,} – ${AGI_CUTOFF_90TH - 1:,}", "50th–90th percentile"),
        (f"Below ${AGI_CUTOFF_50TH:,}", "Below 50th percentile"),
    ]
    enriched = []
    for group, (threshold, threshold_note) in zip(groups, thresholds):
        g = dict(group)
        g["tax_paid"] = total_revenue * group["percent"] / 100.0
        g["tax_paid_str"] = fmt_dollars(g["tax_paid"])
        g["agi_threshold"] = threshold
        g["threshold_note"] = threshold_note
        enriched.append(g)
    return enriched


# ---------------------------------------------------------------------------
# Draggable items
# ---------------------------------------------------------------------------

def register_draggable(canvas: tk.Canvas, tag: str) -> None:
    """Enable mouse-drag on every canvas item sharing *tag*."""
    state = {"last_x": 0, "last_y": 0}

    def on_press(event):
        state["last_x"], state["last_y"] = event.x, event.y
        canvas.tag_raise(tag)

    def on_drag(event):
        canvas.move(tag, event.x - state["last_x"], event.y - state["last_y"])
        state["last_x"], state["last_y"] = event.x, event.y

    canvas.tag_bind(tag, "<ButtonPress-1>", on_press)
    canvas.tag_bind(tag, "<B1-Motion>", on_drag)
    canvas.tag_bind(tag, "<Enter>", lambda _e: canvas.config(cursor="fleur"))
    canvas.tag_bind(tag, "<Leave>", lambda _e: canvas.config(cursor=""))


class DraggableBox:
    """A call-out box that the user can drag with the mouse."""

    def __init__(
        self,
        canvas: tk.Canvas,
        x: int,
        y: int,
        width: int,
        height: int,
        title: str,
        body: str,
        *,
        fill: str = "#f8fafc",
        border: str = "#cbd5e1",
        title_color: str = "#0f172a",
        body_color: str = "#334155",
        title_size: int = 11,
        body_size: int = 10,
    ):
        self.tag = f"dragbox_{id(self)}"

        canvas.create_rectangle(
            x + 3, y + 3, x + width + 3, y + height + 3,
            fill="#e2e8f0", outline="", tags=(self.tag,),
        )
        canvas.create_rectangle(
            x, y, x + width, y + height,
            fill=fill, outline=border, width=1.5, tags=(self.tag,),
        )
        canvas.create_text(
            x + 12, y + 14,
            text=title, anchor="nw",
            font=("Segoe UI", title_size, "bold"),
            fill=title_color, tags=(self.tag,),
        )
        wrapped = _wrap_text(body, max_chars=36)
        canvas.create_text(
            x + 12, y + 34,
            text=wrapped, anchor="nw",
            font=("Segoe UI", body_size),
            fill=body_color, tags=(self.tag,),
        )
        canvas.create_rectangle(
            x, y, x + width, y + height,
            fill="", outline="", tags=(self.tag, "draghit"),
        )
        register_draggable(canvas, self.tag)
        canvas.tag_raise(self.tag)


class DraggableSliceLabel:
    """Draggable slice-% label; callout elbow stays fixed, horizontal arm follows."""

    GAP = 10

    def __init__(
        self,
        canvas: tk.Canvas,
        cx: int,
        cy: int,
        outer_r: int,
        mid_rad: float,
        percent: float,
        text_color: str,
    ):
        self.canvas = canvas
        self.pct_text = f"{percent:.1f}%"
        self.text_color = text_color
        self.tag = f"slice_lbl_{id(self)}"

        self.inner_x = cx + (outer_r - 4) * math.cos(mid_rad)
        self.inner_y = cy - (outer_r - 4) * math.sin(mid_rad)
        elbow_r = outer_r + 22
        self.elbow_x = cx + elbow_r * math.cos(mid_rad)
        self.elbow_y = cy - elbow_r * math.sin(mid_rad)

        # Default position: text to the right of the radial elbow
        text_x = self.elbow_x + 60 + self.GAP

        self.radial_id = canvas.create_line(
            self.inner_x, self.inner_y, self.elbow_x, self.elbow_y,
            fill="#64748b", width=1, tags=(self.tag,),
        )
        self.horiz_id = canvas.create_line(
            0, 0, 0, 0, fill="#64748b", width=1, tags=(self.tag,),
        )
        self.text_id = canvas.create_text(
            text_x, self.elbow_y, text=self.pct_text, anchor="w",
            font=("Segoe UI", 13, "bold"), fill=text_color, tags=(self.tag,),
        )
        self.hit_id = canvas.create_rectangle(
            0, 0, 0, 0, fill="", outline="", tags=(self.tag, "draghit"),
        )
        self._last_x = 0
        self._last_y = 0
        self._sync_hit_rect()
        self._update_lines()

        canvas.tag_bind(self.tag, "<ButtonPress-1>", self._on_press)
        canvas.tag_bind(self.tag, "<B1-Motion>", self._on_drag)
        canvas.tag_bind(self.tag, "<Enter>", lambda _e: canvas.config(cursor="fleur"))
        canvas.tag_bind(self.tag, "<Leave>", lambda _e: canvas.config(cursor=""))
        canvas.tag_raise(self.tag)

    def _sync_hit_rect(self) -> None:
        bbox = self.canvas.bbox(self.text_id)
        if not bbox:
            return
        x1, y1, x2, y2 = bbox
        pad = 6
        self.canvas.coords(self.hit_id, x1 - pad, y1 - pad, x2 + pad, y2 + pad)

    def _update_lines(self) -> None:
        bbox = self.canvas.bbox(self.text_id)
        if not bbox:
            return
        text_left, text_top, text_right, text_bottom = bbox
        text_cx = (text_left + text_right) / 2
        text_cy = (text_top + text_bottom) / 2

        if text_cx < self.elbow_x:
            horiz_end_x = text_right + self.GAP
        else:
            horiz_end_x = text_left - self.GAP

        self.canvas.coords(
            self.radial_id,
            self.inner_x, self.inner_y, self.elbow_x, self.elbow_y,
        )
        self.canvas.coords(
            self.horiz_id,
            self.elbow_x, self.elbow_y, horiz_end_x, text_cy,
        )

    def _on_press(self, event):
        self._last_x, self._last_y = event.x, event.y
        self.canvas.tag_raise(self.tag)

    def _on_drag(self, event):
        dx = event.x - self._last_x
        dy = event.y - self._last_y
        self.canvas.move(self.text_id, dx, dy)
        self._last_x, self._last_y = event.x, event.y
        self._sync_hit_rect()
        self._update_lines()


def _wrap_text(text: str, max_chars: int = 40) -> str:
    words = text.split()
    lines, current = [], []
    length = 0
    for word in words:
        if length + len(word) + (1 if current else 0) > max_chars:
            lines.append(" ".join(current))
            current, length = [word], len(word)
        else:
            current.append(word)
            length += len(word) + (1 if length else 0)
    if current:
        lines.append(" ".join(current))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _label_text_color(hex_color: str) -> str:
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return "#0f172a" if luminance > 155 else "white"


def draw_donut(
    canvas: tk.Canvas,
    cx: int,
    cy: int,
    outer_r: int,
    inner_r: int,
    groups: list[dict],
) -> None:
    """Draw a donut chart; segments sized by each group's percent."""
    start = 90
    small_slices: list[tuple[float, dict]] = []

    for group in groups:
        extent = -(group["percent"] / 100.0) * 360
        canvas.create_arc(
            cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r,
            start=start, extent=extent,
            fill=group["color"], outline="white", width=2,
            style=tk.PIESLICE,
        )
        mid = math.radians(start + extent / 2)
        pct = f'{group["percent"]:.1f}%'
        text_color = _label_text_color(group["color"])

        if group["percent"] < 8:
            small_slices.append((mid, group))
        else:
            label_r = (outer_r + inner_r) / 2
            lx = cx + label_r * math.cos(mid)
            ly = cy - label_r * math.sin(mid)
            canvas.create_text(
                lx, ly, text=pct,
                font=("Segoe UI", 13, "bold"), fill=text_color,
            )
        start += extent

    canvas.create_oval(
        cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r,
        fill="#fafafa", outline="#e2e8f0", width=1,
    )

    for mid, group in small_slices:
        DraggableSliceLabel(
            canvas, cx, cy, outer_r, mid,
            group["percent"], _label_text_color(group["color"]),
        )


def draw_line_chart(
    canvas: tk.Canvas,
    x: int,
    y: int,
    width: int,
    height: int,
    data: list[dict],
    *,
    title: str,
    tag: str,
) -> None:
    """Historical Top 1% share line chart (draggable via *tag*)."""
    pad_l, pad_r, pad_t, pad_b = 50, 18, 52, 68
    plot_x0 = x + pad_l
    plot_y0 = y + pad_t
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    year_min, year_max = data[0]["year"], data[-1]["year"]

    def scale_x_year(year: float) -> float:
        return plot_x0 + ((year - year_min) / (year_max - year_min)) * plot_w

    shares = [d["share"] for d in data]
    y_min = math.floor(min(shares) - 1)
    y_max = math.ceil(max(shares) + 1)

    def scale_y(val: float) -> float:
        return plot_y0 + plot_h - ((val - y_min) / (y_max - y_min)) * plot_h

    # Panel chrome
    canvas.create_rectangle(
        x, y, x + width, y + height,
        fill="#f8fafc", outline="#cbd5e1", width=1.5, tags=(tag,),
    )
    canvas.create_text(
        x + 14, y + 12, text=title, anchor="nw",
        font=("Segoe UI", 11, "bold"), fill="#0f172a", tags=(tag,),
    )

    # Presidential era bands
    for name, start_yr, end_yr, color in ADMIN_ERAS:
        x0 = scale_x_year(max(start_yr, year_min))
        x1 = scale_x_year(min(end_yr, year_max))
        canvas.create_rectangle(
            x0, plot_y0, x1, plot_y0 + plot_h,
            fill=color, outline="", stipple="gray12", tags=(tag,),
        )
        mid_x = (x0 + x1) / 2
        canvas.create_text(
            mid_x, plot_y0 + 8, text=name,
            font=("Segoe UI", 7, "bold"), fill="#64748b", tags=(tag,),
        )

    # Era boundary lines (inauguration years)
    for boundary in (2009, 2017, 2021):
        if year_min < boundary < year_max:
            bx = scale_x_year(boundary)
            canvas.create_line(
                bx, plot_y0, bx, plot_y0 + plot_h,
                fill="#94a3b8", width=1, dash=(4, 3), tags=(tag,),
            )

    # Grid + y-axis labels
    for tick in range(y_min, y_max + 1, 2):
        ty = scale_y(tick)
        canvas.create_line(
            plot_x0, ty, plot_x0 + plot_w, ty,
            fill="#e2e8f0", dash=(2, 4), tags=(tag,),
        )
        canvas.create_text(
            plot_x0 - 8, ty, text=f"{tick}%", anchor="e",
            font=("Segoe UI", 8), fill="#64748b", tags=(tag,),
        )

    canvas.create_line(
        plot_x0, plot_y0, plot_x0, plot_y0 + plot_h,
        fill="#94a3b8", width=1.5, tags=(tag,),
    )
    canvas.create_line(
        plot_x0, plot_y0 + plot_h, plot_x0 + plot_w, plot_y0 + plot_h,
        fill="#94a3b8", width=1.5, tags=(tag,),
    )

    # Straight-segment line (no smoothing — passes through every point exactly)
    for i in range(len(data) - 1):
        x1 = scale_x_year(data[i]["year"])
        y1 = scale_y(data[i]["share"])
        x2 = scale_x_year(data[i + 1]["year"])
        y2 = scale_y(data[i + 1]["share"])
        canvas.create_line(x1, y1, x2, y2, fill="#1e3a8a", width=2.5, tags=(tag,))

    for d in data:
        px = scale_x_year(d["year"])
        py = scale_y(d["share"])
        canvas.create_oval(
            px - 4, py - 4, px + 4, py + 4,
            fill="#1e3a8a", outline="white", width=1.5, tags=(tag,),
        )
        # Stagger crowded end-year labels onto separate rows
        year_rows = {2022: 1, 2023: 2}
        yr_y = plot_y0 + plot_h + 14 + year_rows.get(d["year"], 0) * 14
        canvas.create_text(
            px, yr_y, text=str(d["year"]),
            font=("Segoe UI", 8), fill="#475569", tags=(tag,),
        )
        # Offset peak label (2021) higher so it clears neighbors
        label_dy = -16 if d["share"] == max(shares) else -12
        canvas.create_text(
            px, py + label_dy, text=f'{d["share"]:.1f}%',
            font=("Segoe UI", 8, "bold"), fill="#1e3a8a", tags=(tag,),
        )

    # Trend callout — above plot, with pp explained
    first, last = data[0]["share"], data[-1]["share"]
    delta = last - first
    canvas.create_text(
        x + 14, y + 30, anchor="nw",
        text=(
            f"+{delta:.1f} pp since {data[0]['year']}  "
            f"(pp = percentage points, not percent change)"
        ),
        font=("Segoe UI", 8, "italic"), fill="#64748b", tags=(tag,),
    )

    # Drag hit area
    canvas.create_rectangle(
        x, y, x + width, y + height,
        fill="", outline="", tags=(tag, "draghit"),
    )


def draw_legend(
    canvas: tk.Canvas,
    x: int,
    y: int,
    width: int,
    groups: list[dict],
    *,
    tag: str,
) -> int:
    """Draggable legend/key with dollar amounts. Returns panel height."""
    row_h = 24
    panel_h = 20 + len(groups) * row_h + 12

    canvas.create_rectangle(
        x, y, x + width, y + panel_h,
        fill="#ffffff", outline="#cbd5e1", width=1.5, tags=(tag,),
    )
    canvas.create_text(
        x + 12, y + 10, text="Key", anchor="nw",
        font=("Segoe UI", 10, "bold"), fill="#0f172a", tags=(tag,),
    )

    for i, g in enumerate(groups):
        ly = y + 28 + i * row_h
        canvas.create_rectangle(
            x + 12, ly, x + 26, ly + 14,
            fill=g["color"], outline="", tags=(tag,),
        )
        canvas.create_text(
            x + 34, ly + 7,
            text=(
                f'{g["name"]}  —  {g["percent"]:.1f}%  '
                f'({g["tax_paid_str"]})'
            ),
            anchor="w", font=("Segoe UI", 9), fill="#334155",
            width=width - 46, tags=(tag,),
        )

    canvas.create_rectangle(
        x, y, x + width, y + panel_h,
        fill="", outline="", tags=(tag, "draghit"),
    )
    return panel_h


def draw_table(
    canvas: tk.Canvas,
    x: int,
    y: int,
    width: int,
    groups: list[dict],
    *,
    tag: str,
) -> int:
    """Draggable breakdown table with tax paid and AGI thresholds."""
    headers = ["Group", "% Rev.", "Tax Paid", "AGI Threshold", "Notes"]
    col_fracs = (0.22, 0.09, 0.13, 0.20, 0.36)
    col_widths = [int(width * f) for f in col_fracs]
    col_widths[-1] += width - sum(col_widths)
    row_h = 48
    header_fill, row_fill, alt_fill = "#1e293b", "#ffffff", "#f1f5f9"

    cx = x
    for hdr, cw in zip(headers, col_widths):
        canvas.create_rectangle(
            cx, y, cx + cw, y + row_h,
            fill=header_fill, outline="#e2e8f0", tags=(tag,),
        )
        canvas.create_text(
            cx + 8, y + row_h // 2, text=hdr, anchor="w",
            font=("Segoe UI", 9, "bold"), fill="white", tags=(tag,),
        )
        cx += cw

    cy = y + row_h
    for idx, group in enumerate(groups):
        fill = alt_fill if idx % 2 else row_fill
        cx = x
        notes = group["description"]
        if "agi_share" in group:
            notes += f'  AGI share: {group["agi_share"]}%.'
        notes += f'  ({group["threshold_note"]})'

        cells = [
            group["name"],
            f'{group["percent"]:.1f}%',
            group["tax_paid_str"],
            group["agi_threshold"],
            notes,
        ]
        for col_i, (cw, cell) in enumerate(zip(col_widths, cells)):
            canvas.create_rectangle(
                cx, cy, cx + cw, cy + row_h,
                fill=fill, outline="#e2e8f0", tags=(tag,),
            )
            tx = cx + 8
            if col_i == 0:
                canvas.create_rectangle(
                    tx, cy + 16, tx + 14, cy + 30,
                    fill=group["color"], outline="", tags=(tag,),
                )
                tx += 22
            canvas.create_text(
                tx, cy + row_h // 2, text=cell,
                anchor="w", font=("Segoe UI", 8), fill="#1e293b",
                width=cw - 16, tags=(tag,),
            )
            cx += cw
        cy += row_h

    panel_h = cy - y
    canvas.create_rectangle(
        x, y, x + width, y + panel_h,
        fill="", outline="", tags=(tag, "draghit"),
    )
    return cy


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

def main() -> None:
    main_data = load_json("main-breakdown-data.json")
    historical_data = load_json("historical-1-percent-trend.json")
    context_data = load_json("additional-context-table-data.json")

    total_revenue = main_data["total_revenue"]
    groups = enrich_groups(main_data["groups"], total_revenue)
    historical = historical_data["historical"]
    ctx = context_data["context"]

    top1 = groups[0]
    bottom = groups[-1]
    total_str = ctx["total_revenue_str"].title()

    root = tk.Tk()
    root.title("Who Pays U.S. Federal Individual Income Tax? — Tax Year 2023")
    root.configure(bg="#fafafa")
    root.geometry("1280x980")
    root.minsize(1200, 900)

    canvas = tk.Canvas(root, bg="#fafafa", highlightthickness=0)
    canvas.pack(fill=tk.BOTH, expand=True)

    W = 1280

    # ---- Header ----
    canvas.create_text(
        W // 2, 40,
        text=main_data["title"],
        font=("Segoe UI", 26, "bold"), fill="#0f172a",
    )
    canvas.create_text(
        W // 2, 74,
        text=main_data["subtitle"],
        font=("Segoe UI", 13), fill="#475569",
    )

    # Revenue badge — sized to text with generous padding
    badge_font = tkfont.Font(family="Segoe UI", size=15, weight="bold")
    badge_text = f"Total Revenue: {total_str}"
    badge_w = badge_font.measure(badge_text) + 56
    badge_h = 50
    bx = W // 2 - badge_w // 2
    by = 94
    canvas.create_rectangle(
        bx, by, bx + badge_w, by + badge_h,
        fill="#1e3a8a", outline="#1e40af", width=1,
    )
    canvas.create_text(
        W // 2, by + badge_h // 2,
        text=badge_text,
        font=badge_font, fill="white",
    )

    # ---- Donut chart (center, static) ----
    donut_cx, donut_cy = W // 2, 350
    canvas.create_text(
        donut_cx, 162,
        text="Share of total federal individual income tax revenue",
        font=("Segoe UI", 13, "bold"), fill="#0f172a",
    )
    draw_donut(canvas, donut_cx, donut_cy, outer_r=138, inner_r=76, groups=groups)

    # ---- Draggable legend (below donut) ----
    legend_tag = "legend_panel"
    legend_w = 310
    legend_x, legend_y = donut_cx - legend_w // 2, 518
    draw_legend(canvas, legend_x, legend_y, width=legend_w, groups=groups, tag=legend_tag)
    register_draggable(canvas, legend_tag)

    # ---- Draggable historical chart ----
    chart_tag = "chart_panel"
    chart_x, chart_y, chart_w, chart_h = 36, 590, 420, 250
    draw_line_chart(
        canvas, x=chart_x, y=chart_y, width=chart_w, height=chart_h,
        data=historical,
        title="Top 1% Share Over Time (2003–2023)",
        tag=chart_tag,
    )
    register_draggable(canvas, chart_tag)

    # ---- Draggable table ----
    table_tag = "table_panel"
    table_x, table_y, table_w = 470, 590, 774
    table_bottom = draw_table(
        canvas, x=table_x, y=table_y, width=table_w, groups=groups, tag=table_tag,
    )
    register_draggable(canvas, table_tag)

    # ---- Context strip ----
    context_y = max(table_bottom + 24, 860)
    canvas.create_rectangle(
        36, context_y, W - 36, context_y + 56,
        fill="#eff6ff", outline="#bfdbfe",
    )
    canvas.create_text(
        52, context_y + 12, anchor="nw",
        text=f'Note: {ctx["note"]}',
        font=("Segoe UI", 9), fill="#1e40af", width=W - 100,
    )
    canvas.create_text(
        52, context_y + 30, anchor="nw",
        text=(
            "Effective rates vary widely within each group. "
            f"AGI thresholds use IRS SOI TY2023 percentile cutoffs "
            f"(${AGI_CUTOFF_50TH:,} / ${AGI_CUTOFF_90TH:,} / $675,602)."
        ),
        font=("Segoe UI", 9, "italic"), fill="#3b82f6", width=W - 100,
    )

    foot_y = context_y + 72
    canvas.create_text(
        36, foot_y, anchor="nw",
        text=f'Source: {ctx["source"]}',
        font=("Segoe UI", 8), fill="#64748b", width=W - 80,
    )
    canvas.create_text(
        36, foot_y + 18, anchor="nw",
        text=(
            "Tax paid = group % × $2.18 trillion. "
            "Percentages may not sum to exactly 100% due to rounding."
        ),
        font=("Segoe UI", 8), fill="#94a3b8", width=W - 80,
    )

    # ---- Draggable call-out boxes ----
    DraggableBox(
        canvas, x=28, y=142, width=268, height=138,
        title="Top 1% — Key Facts",
        body=(
            f'Paid {top1["percent"]:.1f}% of all federal individual income '
            f'taxes — {top1["tax_paid_str"]} of {total_str}. '
            f'AGI threshold: ${top1["threshold"]:,}+. '
            f'Earned {top1["agi_share"]}% of total AGI.'
        ),
        fill="#eff6ff", border="#3b82f6", title_color="#1e3a8a",
    )

    DraggableBox(
        canvas, x=984, y=142, width=268, height=118,
        title="Bottom 50% — Key Facts",
        body=(
            f'Paid just {bottom["percent"]:.1f}% of taxes — '
            f'only {bottom["tax_paid_str"]} of {total_str}. '
            f'AGI below ${AGI_CUTOFF_50TH:,}. Many owe little '
            f'or no income tax after credits.'
        ),
        fill="#ecfdf5", border="#10b981", title_color="#065f46",
    )

    DraggableBox(
        canvas, x=984, y=272, width=268, height=198,
        title="AGI vs. Tax Share",
        body=(
            f'AGI (Adjusted Gross Income) is total income minus '
            f'specific deductions (retirement contributions, student loan '
            f'interest, etc.) — before itemized/standard deductions. '
            f'Top 1% earned {top1["agi_share"]}% of AGI but paid '
            f'{top1["percent"]:.1f}% of taxes ({top1["tax_paid_str"]}). '
            f'Bottom 50% paid only {bottom["percent"]:.1f}% '
            f'({bottom["tax_paid_str"]}).'
        ),
        fill="#f8fafc", border="#94a3b8",
    )

    canvas.tag_raise("draghit")
    canvas.config(scrollregion=(0, 0, W, foot_y + 48))

    root.mainloop()


if __name__ == "__main__":
    main()