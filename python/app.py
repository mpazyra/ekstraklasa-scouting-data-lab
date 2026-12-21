from pathlib import Path
import io
import re
import numpy as np
import pandas as pd
import streamlit as st

APP_TITLE = "PKO BP Ekstraklasa 26/27 — Data Lab"
ALL_TILE_LABEL = "All"
TARGET_WEIGHT_BUDGET = 100
SCOUTING_SCORE_LABEL = "⭐ Scouting score"

st.set_page_config(page_title=APP_TITLE, layout="wide")
st.title(APP_TITLE)

# (accent_hex, chip_bg_hex, chip_text_hex, cell_bg_hex, cell_text_hex)
SECTION_COLORS: dict[str, tuple[str, str, str, str, str]] = {
    "Top stats": ("#1d4ed8", "#dbeafe", "#0f172a", "#eff6ff", "#0f172a"),
    "Attack": ("#b91c1c", "#fee2e2", "#0f172a", "#fef2f2", "#0f172a"),
    "Passing": ("#0f766e", "#ccfbf1", "#0f172a", "#f0fdfa", "#0f172a"),
    "Defense": ("#b45309", "#fef3c7", "#0f172a", "#fffbeb", "#0f172a"),
    "Goalkeeping": ("#6d28d9", "#ede9fe", "#0f172a", "#f5f3ff", "#0f172a"),
    "Physical performance": ("#15803d", "#dcfce7", "#0f172a", "#f0fdf4", "#0f172a"),
    "Other metrics": ("#334155", "#e2e8f0", "#0f172a", "#f8fafc", "#0f172a"),
}
DEFAULT_SECTION_STYLE = SECTION_COLORS["Top stats"]

SCOUTING_SCORE_STYLE = (
    "background-color: #facc15; color: #111827; font-weight: 800; "
    "border-left: 2px solid #ca8a04; border-right: 2px solid #ca8a04;"
)

DISPLAY_COLUMN_NAMES: dict[str, str] = {
    "Rank": "Rank",
    "player_name": "Player name",
    "team_name": "Team name",
    "main position": "Main position",
    "alternative_positions": "Alternative positions",
    "Minutes played": "Minutes played",
    "position_details": "Position details",
    "scouting_score": SCOUTING_SCORE_LABEL,
    "Goals": "Goals",
}

BASE_DIR = Path(__file__).parent
CURR_FILE = BASE_DIR / "ekstraklasa_pilkarze.csv"
PREV_FILE = BASE_DIR / "ekstraklasa_pilkarze_25_26.csv"
LEGEND_FILES = [BASE_DIR / "fotmob pozycje_2.txt", BASE_DIR / "fotmob pozycje.txt"]

DEFAULT_POSITION_LEGEND_TEXT = """ST 104, 106, 105, 115
LW 88, 107, 87
AM 84, 85, 86, 95
RW 82, 83, 103
LM 78, 79
CM 73, 74, 75, 76, 77
RM 72, 71
LWB 59,68
DM 64, 65, 66
RWB 51, 62
LB 38
CB 36, 34, 33, 35, 37
RB 32, 41
GK 11"""

POSITION_ORDER_GK_TO_ST = [
    "GK", "RB", "CB", "LB", "RWB", "LWB", "DM",
    "CM", "RM", "LM", "AM", "RW", "LW", "ST",
]
POSITION_ORDER_ST_TO_GK = list(reversed(POSITION_ORDER_GK_TO_ST))

METRIC_ALIASES: dict[str, list[str]] = {
    "Goals": ["Goals", "goals", "G", "g", "Gole", "Top scorer", "Total goals", "Goals scored"],
    "Assists": ["Assists", "assists", "Asysty"],
    "Goals + Assists": ["Goals + Assists", "G+A"],
    "Goals per 90": ["Goals per 90", "Goals / 90"],
    "Assists per 90": ["Assists per 90", "Assists / 90"],
    "Goal contributions per 90": ["Goal contributions per 90", "G+A per 90", "G+A / 90"],
}

FOTMOB_METRIC_SECTIONS: list[tuple[str, list[str]]] = [
    ("Top stats", ["Goals", "Assists", "Goals + Assists", "xG + xA", "xG + xA per 90", "Goals per 90", "Assists per 90", "Goal contributions per 90"]),
    ("Attack", [
        "Expected goals (xG)", "Expected goals (xG) per 90", "Expected goals on target (xGOT)",
        "Expected goals on target (xGOT) per 90", "Shots", "Shots per 90", "Shots on target",
        "Shots on target per 90", "Big chances missed", "Penalties awarded", "Penalties won",
        "Touches in opposition box", "Touches in opposition box per 90", "Successful dribbles",
        "Successful dribbles per 90", "Dribbles succeeded", "Dribbles succeeded per 90", "Offsides",
    ]),
    ("Passing", [
        "Expected assist (xA)", "Expected assist (xA) per 90", "Expected assists (xA)",
        "Expected assists (xA) per 90", "Chances created", "Chances created per 90",
        "Big chances created", "Big chances created per 90", "Accurate passes", "Accurate passes per 90",
        "Pass accuracy", "Accurate long balls", "Accurate long balls per 90", "Long ball accuracy",
        "Line-breaking passes", "Line-breaking passes per 90", "Accurate crosses",
        "Accurate crosses per 90", "Cross accuracy", "Key passes", "Key passes per 90",
    ]),
    ("Defense", [
        "Tackles", "Tackles per 90", "Tackles won", "Tackles won per 90", "Interceptions",
        "Interceptions per 90", "Clearances", "Clearances per 90", "Blocks", "Blocks per 90",
        "Defensive actions", "Defensive actions per 90", "Defensive contributions",
        "Defensive contributions per 90", "Recoveries", "Recoveries per 90",
        "Possession won final 3rd", "Possession won final 3rd per 90", "Dribbled past",
        "Dribbled past per 90", "Penalties conceded", "Yellow cards", "Red cards",
        "Fouls committed", "Fouls committed per 90", "Fouls won", "Fouls won per 90",
        "Duels won", "Duels won per 90", "Aerial duels won", "Aerial duels won per 90",
    ]),
    ("Goalkeeping", [
        "Clean sheets", "Goals conceded", "Goals conceded per 90", "Goals prevented",
        "Saves", "Saves per 90", "Save percentage", "Penalty saves", "High claims",
        "High claims per 90", "Sweeper actions", "Sweeper actions per 90", "Punches", "Punches per 90",
    ]),
    ("Physical performance", ["Top speed", "Distance covered", "Distance per 90", "Number of sprints", "Sprints per 90"]),
]

ALWAYS_VISIBLE_CONTEXT_COLS = [
    "Rank", "player_name", "team_name", "main position", "alternative_positions", "Minutes played",
]

LOWER_IS_BETTER_DEFAULT = {
    "Yellow cards", "Red cards", "Fouls committed", "Fouls committed per 90",
    "Big chances missed", "Penalties conceded", "Dribbled past", "Dribbled past per 90",
    "Goals conceded", "Goals conceded per 90", "Offsides",
}

DIRECTION_OPTIONS = ["More = better", "Less = better"]
EXCLUDED_FROM_SCORING = {
    "main position", "main_position_code", "alternative_positions",
    "alternative_positions_raw", "position_details", "Minutes played",
    "FotMob rating", "import",
}
HIDDEN_COLUMNS = {"FotMob rating", "import"}
POS_FILTER_MODES = ["Main position only", "Main or alternative", "Alternative positions only"]

st.markdown(
    """
    <style>
    .top-disclaimer-banner {
        padding: 9px 14px; margin: 2px 0 12px; border-radius: 8px;
        background-color: rgba(15, 23, 42, 0.04); border: 1px solid rgba(15, 23, 42, 0.14);
        font-size: 0.86rem; line-height: 1.4; color: #1e293b;
    }
    .metric-section-header {
        display: flex; align-items: center; gap: 8px; margin: 2px 0 6px; padding-bottom: 4px;
        border-bottom: 1px solid rgba(128, 128, 128, 0.22); font-size: 0.98rem; font-weight: 700;
    }
    .table-sections-bar {
        display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 8px;
        padding: 8px 12px; border-radius: 8px; background-color: rgba(15, 23, 42, 0.04);
        border: 1px solid rgba(15, 23, 42, 0.1); font-size: 0.84rem;
    }
    .table-section-chip {
        display: inline-flex; align-items: center; gap: 7px; padding: 4px 10px;
        border-radius: 999px; font-weight: 700; border: 1.5px solid currentColor;
    }
    .table-section-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
    .scouting-legend-chip {
        display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
        border-radius: 999px; font-weight: 800; background-color: #facc15; color: #111827;
        border: 1.5px solid #ca8a04;
    }
    .breakdown-helper-box {
        padding: 10px 14px; margin-bottom: 10px; border-radius: 8px;
        background-color: rgba(29, 78, 216, 0.04); border: 1px solid rgba(29, 78, 216, 0.18);
        font-size: 0.88rem; line-height: 1.45;
    }
    [data-testid="stVerticalBlockBorderWrapper"] .stButton > button {
        background-color: #e2e8f0 !important; color: #0f172a !important;
        border: 1.5px solid #94a3b8 !important; border-radius: 999px !important;
        font-weight: 700 !important; padding: 0.2rem 0.85rem !important; min-height: 2rem !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] .stButton > button:hover {
        background-color: #cbd5e1 !important; border-color: #64748b !important;
    }
    </style>
    <div class="top-disclaimer-banner">
        <strong>Non-commercial use only</strong> — independent analytical &amp; scouting project.
        Player statistics come from <strong>FotMob</strong>.
    </div>
    """,
    unsafe_allow_html=True,
)


def norm_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()


def resolve_actual_column(df: pd.DataFrame, desired_label: str) -> str | None:
    if desired_label in df.columns:
        return desired_label
    norm_to_col = {norm_key(col): col for col in df.columns}
    for alias in [desired_label, *METRIC_ALIASES.get(desired_label, [])]:
        if alias in df.columns:
            return alias
        mapped = norm_to_col.get(norm_key(alias))
        if mapped:
            return mapped
    return None


def parse_metric_series(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    cleaned = (
        series.where(pd.notna(series), "")
        .astype(str)
        .str.strip()
        .str.replace(r"[\u00a0\s%]", "", regex=True)
        .replace({"": None, "-": None, "–": None, "—": None, "nan": None, "NaN": None, "None": None, "null": None})
    )
    has_dot = cleaned.dropna().str.contains(r"\.", regex=True).any() if cleaned.notna().any() else False
    sep_from, sep_to = (",", "") if has_dot else (",", ".")
    cleaned = cleaned.where(cleaned.isna(), cleaned.str.replace(sep_from, sep_to, regex=False))
    return pd.to_numeric(cleaned, errors="coerce")


def ensure_goals_column(df: pd.DataFrame) -> pd.DataFrame:
    existing_col = resolve_actual_column(df, "Goals")
    if existing_col and existing_col != "Goals":
        df["Goals"] = parse_metric_series(df[existing_col])
        return df

    if "Goals" in df.columns:
        parsed = parse_metric_series(df["Goals"])
        if parsed.notna().any():
            df["Goals"] = parsed
            return df

    goals_p90_col = resolve_actual_column(df, "Goals per 90")
    if goals_p90_col and "Minutes played" in df.columns:
        g90 = parse_metric_series(df[goals_p90_col])
        mins = parse_metric_series(df["Minutes played"])
        estimated = np.where(g90.notna() & mins.notna() & (mins > 0), np.rint(g90 * (mins / 90.0)), np.nan)
        df["Goals"] = pd.Series(estimated, index=df.index, dtype="float")
    return df


def get_goalkeeping_cols(df: pd.DataFrame) -> set[str]:
    gk_cols: set[str] = set()
    for sec_title, metrics in FOTMOB_METRIC_SECTIONS:
        if sec_title == "Goalkeeping":
            for m in metrics:
                gk_cols.add(m)
                if actual := resolve_actual_column(df, m):
                    gk_cols.add(actual)
    return gk_cols


def parse_position_legend(legend_path: str | None) -> tuple[dict[int, str], set[str], list[str]]:
    raw_text = (
        Path(legend_path).read_text(encoding="utf-8", errors="replace")
        if legend_path and Path(legend_path).exists()
        else DEFAULT_POSITION_LEGEND_TEXT
    )
    mapping: dict[int, str] = {}
    ordered: list[str] = []

    for line in raw_text.splitlines():
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        label = parts[0].strip()
        if label not in ordered:
            ordered.append(label)
        for token in " ".join(parts[1:]).split(","):
            if token.strip().isdigit():
                mapping[int(token.strip())] = label

    valid_labels = set(ordered)
    prioritized = [p for p in POSITION_ORDER_GK_TO_ST if p in valid_labels] + [
        p for p in ordered if p not in POSITION_ORDER_GK_TO_ST
    ]
    return mapping, valid_labels, prioritized


def clean_pos_series(series: pd.Series) -> pd.Series:
    null_tokens = {"none", "nan", "<na>", "null"}
    return (
        series.where(pd.notna(series), "")
        .astype(str)
        .str.strip()
        .apply(lambda v: "" if v.lower() in null_tokens else v)
    )


def map_positions_cell(val, code_to_label: dict[int, str], valid_labels: set[str], multi: bool) -> str:
    if val is None or pd.isna(val):
        return ""
    tokens = str(val).split(",") if multi else [str(val)]
    mapped: list[str] = []
    for token in tokens:
        t = token.strip()
        if not t or t.lower() in {"nan", "none", "<na>", "null"}:
            continue
        num = pd.to_numeric(t, errors="coerce")
        label = code_to_label.get(int(num), "") if pd.notna(num) else t
        if label in valid_labels and label not in mapped:
            mapped.append(label)
            if not multi:
                break
    return ", ".join(mapped)


def order_positions(present: set[str], legend_order: list[str], reverse: bool = False) -> list[str]:
    base_order = list(reversed(POSITION_ORDER_GK_TO_ST)) if reverse else POSITION_ORDER_GK_TO_ST
    fallback = list(reversed(legend_order)) if reverse else legend_order
    ordered = [p for p in base_order if p in present]
    for p in fallback:
        if p in present and p not in ordered:
            ordered.append(p)
    for p in sorted(present):
        if p not in ordered:
            ordered.append(p)
    return ordered


def build_position_mask(frame: pd.DataFrame, selected: list[str], mode: str) -> pd.Series:
    chosen = set(selected)
    main_s = frame.get("main position", pd.Series("", index=frame.index)).astype(str)
    alt_s = frame.get("alternative_positions", pd.Series("", index=frame.index)).astype(str)

    main_match = main_s.isin(chosen)
    alt_match = alt_s.apply(lambda txt: any(part.strip() in chosen for part in txt.split(",") if part.strip()))

    if mode == "Main position only":
        return main_match
    if mode == "Alternative positions only":
        return alt_match
    return main_match | alt_match


def group_metrics_by_sections(df: pd.DataFrame, numeric_cols: list[str]) -> tuple[list[tuple[str, list[str]]], dict[str, str]]:
    available = set(numeric_cols)
    used: set[str] = set()
    label_to_col: dict[str, str] = {}
    sections: list[tuple[str, list[str]]] = []

    for title, metrics in FOTMOB_METRIC_SECTIONS:
        matched: list[str] = []
        for desired in metrics:
            actual = resolve_actual_column(df, desired)
            if actual and actual not in used and (desired == "Goals" or actual in available):
                label = "Goals" if desired == "Goals" else actual
                matched.append(label)
                label_to_col[label] = actual
                used.add(actual)
        if matched:
            sections.append((title, matched))

    other = [c for c in numeric_cols if c not in used]
    if other:
        for c in other:
            label_to_col[c] = c
        sections.append(("Other metrics", other))
    return sections, label_to_col


def render_multi_tiles(label: str, options: list[str], key: str) -> list[str]:
    if not options:
        return []
    picked = st.pills(label, options=options, selection_mode="multi", label_visibility="collapsed", key=key)
    return list(picked) if picked else []


def render_section_card(section_label: str, sec_metrics: list[str], key_prefix: str, with_all: bool = True) -> list[str]:
    accent_hex, chip_bg, chip_text, _, _ = SECTION_COLORS.get(section_label, DEFAULT_SECTION_STYLE)
    with st.container(border=True):
        st.markdown(
            f'<div class="metric-section-header" style="border-left: 4px solid {accent_hex}; padding-left: 10px;">'
            f'<span style="color: {accent_hex};">{section_label}</span>'
            f'<span style="margin-left:auto; background:{chip_bg}; color:{chip_text}; '
            f'border:1px solid {accent_hex}; padding:1px 8px; border-radius:999px; font-size:0.75rem;">'
            f'{len(sec_metrics)}</span></div>',
            unsafe_allow_html=True,
        )
        if not with_all:
            return [m for m in render_multi_tiles(section_label, sec_metrics, key=key_prefix) if m in sec_metrics]

        dynamic_key = f"{key_prefix}_{'_'.join(sec_metrics)}"
        current = [m for m in (st.session_state.get(dynamic_key) or []) if m in sec_metrics]
        all_col, pills_col = st.columns([0.14, 0.86], vertical_alignment="center")
        with all_col:
            if st.button(ALL_TILE_LABEL, key=f"all_{dynamic_key}", help="Select or clear all metrics in this section"):
                st.session_state[dynamic_key] = [] if len(current) == len(sec_metrics) else list(sec_metrics)
                st.rerun()
        with pills_col:
            picked = render_multi_tiles(section_label, sec_metrics, key=dynamic_key)
        return [m for m in picked if m in sec_metrics]


def compute_equal_split_weights(n: int, budget: int = TARGET_WEIGHT_BUDGET) -> list[int]:
    if n <= 0:
        return []
    base, rem = divmod(budget, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def compute_group_percentile(player_vals: pd.Series, bench_vals: pd.Series, less_is_better: bool, impute_zero: bool) -> pd.Series:
    vals = parse_metric_series(player_vals)
    bench = parse_metric_series(bench_vals)
    if impute_zero:
        vals, bench = vals.fillna(0.0), bench.fillna(0.0)
    else:
        bench = bench.dropna()
    if bench.empty:
        return pd.Series(0.0, index=player_vals.index)

    sorted_bench = np.sort(bench.to_numpy())
    n_bench = len(sorted_bench)

    def _pct(v: float) -> float:
        if pd.isna(v):
            return 0.0
        less_cnt = int((sorted_bench < v).sum())
        eq_cnt = int((sorted_bench == v).sum())
        pct = (less_cnt / max(n_bench - 1, 1) if n_bench > 1 else 0.5) if eq_cnt == 0 else (less_cnt + 0.5 * eq_cnt) / n_bench
        pct = float(np.clip(pct, 0.0, 1.0))
        return (1.0 - pct) if less_is_better else pct

    return vals.apply(_pct).astype(float)


def prettify_col(col: str) -> str:
    if col in DISPLAY_COLUMN_NAMES:
        return DISPLAY_COLUMN_NAMES[col]
    cleaned = col.replace("_", " ").strip()
    return cleaned[0].upper() + cleaned[1:] if cleaned else col


def load_csv_safe(source) -> pd.DataFrame:
    try:
        return pd.read_csv(source, dtype=str, sep=None, engine="python")
    except Exception:
        if hasattr(source, "seek"):
            source.seek(0)
        return pd.read_csv(source, dtype=str, sep=None, engine="python", on_bad_lines="skip")


@st.cache_data
def build_combined_df(
    curr_path: str | None,
    prev_path: str | None,
    up_curr_bytes: bytes | None,
    up_prev_bytes: bytes | None,
    legend_path: str | None,
) -> tuple[pd.DataFrame, list[str], list[str]]:
    frames = []
    for up_bytes, path in ((up_curr_bytes, curr_path), (up_prev_bytes, prev_path)):
        if up_bytes is not None:
            frames.append(load_csv_safe(io.BytesIO(up_bytes)))
        elif path and Path(path).exists():
            frames.append(load_csv_safe(path))
    if not frames:
        return pd.DataFrame(), [], []

    cols = list(dict.fromkeys(c for f in frames for c in f.columns))
    df = pd.concat([f.reindex(columns=cols) for f in frames], ignore_index=True)

    drop_cols = [c for c in ["season", *HIDDEN_COLUMNS] if c in df.columns]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    if "Minutes played" in df.columns:
        df["Minutes played"] = parse_metric_series(df["Minutes played"]).fillna(0.0)
    df = ensure_goals_column(df)

    code_to_label, valid_labels, legend_order = parse_position_legend(legend_path)
    if "main position" in df.columns:
        df["main_position_code"] = pd.to_numeric(df["main position"], errors="coerce")
        df["main position"] = df["main position"].apply(lambda v: map_positions_cell(v, code_to_label, valid_labels, multi=False))
    if "alternative_positions" in df.columns:
        df["alternative_positions_raw"] = clean_pos_series(df["alternative_positions"])
        df["alternative_positions"] = df["alternative_positions"].apply(lambda v: map_positions_cell(v, code_to_label, valid_labels, multi=True))

    present = set()
    for col in ("main position", "alternative_positions"):
        if col in df.columns:
            for cell in df[col].dropna().unique():
                present.update(t.strip() for t in str(cell).split(",") if t.strip() in valid_labels)

    return df, order_positions(present, legend_order, reverse=False), order_positions(present, legend_order, reverse=True)


with st.expander("Add another league"):
    u1, u2 = st.columns(2)
    up_curr = u1.file_uploader("Primary CSV", type=["csv"], key="up_curr")
    up_prev = u2.file_uploader("Secondary CSV", type=["csv"], key="up_prev")

legend_file = next((p for p in LEGEND_FILES if p.exists()), None)
df, position_tiles, st_to_gk_order = build_combined_df(
    str(CURR_FILE) if CURR_FILE.exists() else None,
    str(PREV_FILE) if PREV_FILE.exists() else None,
    up_curr.getvalue() if up_curr else None,
    up_prev.getvalue() if up_prev else None,
    str(legend_file) if legend_file else None,
)
if df.empty:
    st.error("No CSV file found. Place `ekstraklasa_pilkarze.csv` next to `app.py` or upload a CSV.")
    st.stop()

# --- 1. Filters ---
st.subheader("Filters")
f1, f2 = st.columns(2)
teams = ["All"] + sorted(df["team_name"].dropna().unique().tolist()) if "team_name" in df.columns else ["All"]
selected_team = f1.selectbox("Team", options=teams)
search_name = f2.text_input("Search player", "")

p_tiles_col, p_mode_col = st.columns([3, 1.3])
with p_tiles_col:
    st.caption("Positions (GK to ST — click a tile to filter & set position benchmark group; none = all)")
    selected_positions = render_multi_tiles("Positions", position_tiles, key="position_tiles_ctrl")
pos_filter_mode = p_mode_col.radio("Position tile match mode", options=POS_FILTER_MODES, index=1, key="pos_filter_mode")

max_mins = max(int(df["Minutes played"].max()) if "Minutes played" in df.columns else 2000, 100)
min_minutes, max_minutes = st.slider(
    "Minutes played range (min – max)",
    min_value=0,
    max_value=max_mins,
    value=(min(450, max_mins), max_mins),
    step=50,
)

def apply_filters(frame: pd.DataFrame, include_team_and_name: bool) -> pd.DataFrame:
    out = frame.copy()
    if "Minutes played" in out.columns:
        out = out[out["Minutes played"].fillna(0).between(min_minutes, max_minutes)]
    if selected_positions:
        out = out[build_position_mask(out, selected_positions, pos_filter_mode)]
    if include_team_and_name:
        if selected_team != "All" and "team_name" in out.columns:
            out = out[out["team_name"] == selected_team]
        if search_name.strip() and "player_name" in out.columns:
            out = out[out["player_name"].astype(str).str.contains(search_name.strip(), case=False, na=False)]
    return out

benchmark_pool = apply_filters(df, include_team_and_name=False)
filtered = apply_filters(df, include_team_and_name=True)

# --- 2. Weighted Scouting Score ---
numeric_candidates = [
    c for c in df.columns
    if c not in EXCLUDED_FROM_SCORING and c not in HIDDEN_COLUMNS and parse_metric_series(df[c]).notna().any()
]
metric_sections, label_to_col = group_metrics_by_sections(df, numeric_candidates)
gk_metric_cols = get_goalkeeping_cols(df)

st.subheader("Weighted Scouting Score")
benchmark_desc = (
    f"Positions: {', '.join(selected_positions)} ({pos_filter_mode}, {min_minutes}–{max_minutes} min, n={len(benchmark_pool)})"
    if selected_positions
    else f"All positions ({min_minutes}–{max_minutes} min, n={len(benchmark_pool)})"
)
st.caption(
    f"Select metrics across FotMob sections, assign {TARGET_WEIGHT_BUDGET} points total, "
    f"and score using group percentiles (missing = 0 outside Goalkeeping) | Benchmark: {benchmark_desc}"
)

selected_metrics: list[str] = []
for idx, (sec_label, sec_metrics) in enumerate(metric_sections):
    for m in render_section_card(sec_label, sec_metrics, f"metrics_tiles_{idx}_{sec_label}"):
        if m not in selected_metrics:
            selected_metrics.append(m)

weights: dict[str, int] = {}
directions: dict[str, str] = {}
weight_budget_valid = False

if selected_metrics:
    st.markdown("**100-point budget & metric weight inputs**")
    for m in selected_metrics:
        st.session_state.setdefault(f"weight_box_{m}", 0)

    current_sum = sum(int(st.session_state.get(f"weight_box_{m}", 0) or 0) for m in selected_metrics)
    remaining = TARGET_WEIGHT_BUDGET - current_sum
    b1, b2, b3, b4 = st.columns([1.3, 1.3, 1.4, 1.2])
    b1.metric("Allocated budget", f"{current_sum} / {TARGET_WEIGHT_BUDGET} pts")
    b2.metric(
        "Remaining to assign" if remaining > 0 else ("Over budget by" if remaining < 0 else "Budget status"),
        f"{abs(remaining)} pts" if remaining != 0 else "Exact 100 pts ✓",
    )
    b3.caption(f"Enter integer points (0–{TARGET_WEIGHT_BUDGET}). Total must equal {TARGET_WEIGHT_BUDGET}.")
    if b4.button(f"Equal split ({TARGET_WEIGHT_BUDGET})", key="equal_split_100_btn"):
        for m, val in zip(selected_metrics, compute_equal_split_weights(len(selected_metrics))):
            st.session_state[f"weight_box_{m}"] = val
        st.rerun()

    current_sum = sum(int(st.session_state.get(f"weight_box_{m}", 0) or 0) for m in selected_metrics)
    remaining = TARGET_WEIGHT_BUDGET - current_sum
    weight_budget_valid = remaining == 0
    if remaining > 0:
        st.warning(f"Weight sum is **{current_sum} / {TARGET_WEIGHT_BUDGET}** — **{remaining} pts** remaining.")
    elif remaining < 0:
        st.error(f"Weight sum is **{current_sum} / {TARGET_WEIGHT_BUDGET}** — over budget by **{abs(remaining)} pts**.")
    else:
        st.success(f"Weight budget is exactly **{TARGET_WEIGHT_BUDGET} points** — scoring active.")

    for m in selected_metrics:
        with st.container(border=True):
            r_name, r_dir, r_pts, r_share = st.columns([2.2, 1.8, 1.2, 1.2], vertical_alignment="center")
            r_name.markdown(f"**{m}**")
            directions[m] = r_dir.radio(
                f"Direction for {m}",
                options=DIRECTION_OPTIONS,
                index=1 if m in LOWER_IS_BETTER_DEFAULT else 0,
                horizontal=True,
                label_visibility="collapsed",
                key=f"dir_{m}",
            )
            pts = int(r_pts.number_input(f"Points for {m}", min_value=0, max_value=TARGET_WEIGHT_BUDGET, step=1, label_visibility="collapsed", key=f"weight_box_{m}") or 0)
            weights[m] = pts
            share = (pts / current_sum * 100.0) if current_sum > 0 else 0.0
            r_share.caption(f"Weight: **{pts} pts** ({share:.1f}% of current)")

# --- 3. Table layout ---
st.subheader("Table layout")
st.caption("Click metric tiles to choose columns (core columns stay visible; empty = all available metrics)")
selected_layout_metrics: list[str] = []
for idx, (sec_label, sec_metrics) in enumerate(metric_sections):
    for m in render_section_card(sec_label, sec_metrics, f"layout_tiles_{idx}_{sec_label}"):
        if m not in selected_layout_metrics:
            selected_layout_metrics.append(m)

# --- 4. Scoring & Table ---
if filtered.empty:
    st.info("No players match the selected filters.")
    st.stop()

result_df = filtered.copy()
cols_to_parse = list(dict.fromkeys([*numeric_candidates, *label_to_col.values()]))
for c in cols_to_parse:
    if c in result_df.columns:
        parsed = parse_metric_series(result_df[c])
        result_df[c] = parsed if c in gk_metric_cols else parsed.fillna(0.0)

if "main position" in result_df.columns:
    result_df["main position"] = clean_pos_series(result_df["main position"])
    present_main = {p for p in result_df["main position"].unique() if p}
    cats = [*order_positions(present_main, st_to_gk_order, reverse=True), ""]
    result_df["main position"] = pd.Categorical(result_df["main position"], categories=cats, ordered=True)

can_score = bool(selected_metrics) and weight_budget_valid
active_scored: list[str] = []
contributions_df: pd.DataFrame | None = None

if can_score:
    active_scored = [m for m in selected_metrics if weights.get(m, 0) > 0]
    ref_source = benchmark_pool if not benchmark_pool.empty else result_df
    total_score = pd.Series(0.0, index=result_df.index)
    contrib_cols: dict[str, pd.Series] = {}
    pct_cols: dict[str, pd.Series] = {}

    for m in active_scored:
        col = label_to_col.get(m, m)
        w = float(weights[m])
        pct = compute_group_percentile(
            result_df[col],
            ref_source[col],
            less_is_better=(directions.get(m) == "Less = better"),
            impute_zero=(m not in gk_metric_cols and col not in gk_metric_cols),
        )
        total_score += (w / TARGET_WEIGHT_BUDGET) * pct * 100.0
        contrib_cols[m] = (w * pct).round(2)
        pct_cols[m] = (pct * 100.0).round(1)

    result_df["scouting_score"] = total_score.round(2)
    result_df = result_df.sort_values(by="scouting_score", ascending=False, na_position="last")

    contributions_df = pd.DataFrame({
        "Player name": result_df.get("player_name", result_df.index),
        "Team name": result_df.get("team_name", ""),
        "Main position": result_df["main position"].astype(str) if "main position" in result_df.columns else "",
        "Minutes played": result_df.get("Minutes played"),
        SCOUTING_SCORE_LABEL: result_df["scouting_score"],
    }, index=result_df.index)
    for m in active_scored:
        contributions_df[f"{m} (pts / {weights[m]})"] = contrib_cols[m].reindex(result_df.index)
        contributions_df[f"{m} (pct)"] = pct_cols[m].reindex(result_df.index)
else:
    sort_cols = [c for c in ("main position", "Minutes played") if c in result_df.columns]
    if sort_cols:
        asc = [c == "main position" for c in sort_cols]
        result_df = result_df.sort_values(by=sort_cols, ascending=asc, na_position="last")

result_df = result_df.reset_index(drop=True)
result_df.insert(0, "Rank", np.arange(1, len(result_df) + 1))
if contributions_df is not None:
    contributions_df = contributions_df.reset_index(drop=True)
    contributions_df.insert(0, "Rank", np.arange(1, len(contributions_df) + 1))

for pos_col in ("main position", "alternative_positions"):
    if pos_col in result_df.columns:
        result_df[pos_col] = clean_pos_series(result_df[pos_col])

sectioned_cols = list(dict.fromkeys(
    label_to_col.get(m, m) for _, ms in metric_sections for m in ms if label_to_col.get(m, m) in result_df.columns
))
all_metric_cols = list(dict.fromkeys([*sectioned_cols, *[c for c in numeric_candidates if c in result_df.columns and c not in sectioned_cols]]))

if selected_layout_metrics:
    chosen_set = {label_to_col.get(m, m) for m in selected_layout_metrics}
    visible_metrics = [c for c in all_metric_cols if c in chosen_set]
else:
    visible_metrics = all_metric_cols

context_cols = [c for c in [*ALWAYS_VISIBLE_CONTEXT_COLS, *(["scouting_score"] if can_score else [])] if c in result_df.columns]
ordered_cols = [
    c for c in dict.fromkeys([*context_cols, *visible_metrics])
    if c in ALWAYS_VISIBLE_CONTEXT_COLS or result_df[c].notna().any()
]

display_map = {
    c: ("Goals" if any(lbl == "Goals" and act == c for lbl, act in label_to_col.items()) else prettify_col(c))
    for c in ordered_cols
}

disp_to_css: dict[str, str] = {}
legend_chips: list[str] = []
if "scouting_score" in ordered_cols:
    disp_to_css[display_map["scouting_score"]] = SCOUTING_SCORE_STYLE
    legend_chips.append('<span class="scouting-legend-chip">⭐ Scouting score (0–100)</span>')

for sec_title, ms in metric_sections:
    sec_cols = [c for c in dict.fromkeys(label_to_col.get(m, m) for m in ms) if c in ordered_cols]
    if not sec_cols:
        continue
    accent_hex, chip_bg, chip_text, cell_bg, cell_text = SECTION_COLORS.get(sec_title, DEFAULT_SECTION_STYLE)
    for c in sec_cols:
        disp_to_css[display_map[c]] = f"background-color: {cell_bg}; color: {cell_text}; border-left: 1.5px solid {accent_hex};"
    legend_chips.append(
        f'<span class="table-section-chip" style="background-color:{chip_bg};color:{chip_text};border-color:{accent_hex};">'
        f'<span class="table-section-dot" style="background-color:{accent_hex};"></span>{sec_title} ({len(sec_cols)})</span>'
    )

if legend_chips:
    st.markdown(f'<div class="table-sections-bar"><strong>Legend:</strong> {"".join(legend_chips)}</div>', unsafe_allow_html=True)

layout_label = f"Custom metrics ({len(selected_layout_metrics)} selected)" if selected_layout_metrics else "All available metrics"
st.caption(f"Showing {len(result_df)} rows (out of {len(df)} total) | Columns: {len(ordered_cols)} | Layout: {layout_label}")

display_df = result_df[ordered_cols].rename(columns=display_map).copy()
fmt = {
    col: ("{:.0f}" if not display_df[col].dropna().empty and (display_df[col].dropna() % 1 == 0).all() else "{:.2f}")
    for col in display_df.columns
    if pd.api.types.is_numeric_dtype(display_df[col])
}
styled_df = display_df.style.apply(lambda s: [disp_to_css.get(s.name, "") for _ in s], axis=0).format(fmt, na_rep="")

col_cfg = {}
if "scouting_score" in ordered_cols:
    col_cfg[SCOUTING_SCORE_LABEL] = st.column_config.NumberColumn(
        SCOUTING_SCORE_LABEL,
        help=f"Percentile-based weighted scouting score (0–100) relative to: {benchmark_desc}",
        format="%.2f",
    )

st.dataframe(styled_df, width="stretch", hide_index=True, column_config=col_cfg)
st.download_button(
    "Download main table for Power BI (CSV)",
    data=display_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="ekstraklasa_scouting_main.csv",
    mime="text/csv",
    key="download_main_table_pbi",
)

if contributions_df is not None and not contributions_df.empty:
    active_txt = ", ".join(f"{m} ({weights[m]} pts)" for m in active_scored) if active_scored else "none (all weights set to 0)"
    st.subheader("Score breakdown by metric")
    st.markdown(
        f'<div class="breakdown-helper-box"><strong>How to read this table:</strong> Active metrics: '
        f'<strong>{active_txt}</strong>.<br>• <strong>(pts / w)</strong> — earned points toward <code>⭐ Scouting score</code>.<br>'
        f'• <strong>(pct)</strong> — percentile rank (<code>0–100%</code>) in <strong>{benchmark_desc}</strong>.</div>',
        unsafe_allow_html=True,
    )
    st.dataframe(contributions_df, width="stretch", hide_index=True)
    st.download_button(
        "Download score breakdown for Power BI (CSV)",
        data=contributions_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="ekstraklasa_scouting_breakdown.csv",
        mime="text/csv",
        key="download_breakdown_table_pbi",
    )
