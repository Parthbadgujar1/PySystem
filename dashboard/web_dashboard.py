"""Local Streamlit UI. Start it with python main.py web."""

import sys
from collections import deque
from pathlib import Path

# Streamlit adds dashboard/ to sys.path when it runs this file directly.
root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

import plotly.graph_objects as go
import psutil
import streamlit as st

from services.alert_engine import AlertEngine
from services.background_monitor import snapshot
from services.report_generator import as_csv, as_json
from utils.helpers import human_bytes as size
from utils.logger import get_logger
from utils.validators import load_config

st.set_page_config(
    page_title="PySystem | Local monitor", layout="wide", initial_sidebar_state="collapsed"
)
st.markdown(
    """
<style>
.block-container {max-width:1450px; padding-top:3.8rem; padding-bottom:2rem}
[data-testid="stHeader"] {background:transparent}
[data-testid="stMetric"] {background:white; border:1px solid #DCE5EA; border-radius:14px; padding:16px 20px}
[data-testid="stMetricLabel"] p {font-weight:600;color:#47606D}
[data-testid="stMetricValue"] {font-size:1.85rem;letter-spacing:-0.04em}
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stLayoutWrapper"]:has(> [data-testid="stVerticalBlock"][style*="border: 1px"]) {background:white}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color:#496575}
h1,h2,h3 {letter-spacing:-0.035em}
</style>""",
    unsafe_allow_html=True,
)

try:
    settings, limits = load_config()
    logger = get_logger(settings["log_level"])
except (ValueError, OSError) as error:
    st.error(str(error))
    st.stop()

state = st.session_state
if "history" not in state:
    state.history = deque(maxlen=settings["history_length"])
    state.engine = AlertEngine(logger)
    state.events = deque(maxlen=30)

brand, live_col, refresh_col = st.columns([6, 1.2, 1.6], vertical_alignment="center")
brand.markdown("## PySystem")
live = live_col.toggle("Live", value=True)
refresh = refresh_col.button("Refresh", width="stretch")
view = (
    st.segmented_control(
        "Workspace",
        ["Overview", "Hardware", "Processes", "Reports"],
        default="Overview",
        label_visibility="collapsed",
    )
    or "Overview"
)
sort = st.radio("Rank by", ["CPU", "Memory"], horizontal=True) if view == "Processes" else "CPU"


def trend(history):
    graph = go.Figure()
    for key, title, color in [("cpu", "CPU", "#087A70"), ("ram", "RAM", "#6155BD")]:
        graph.add_trace(
            go.Scatter(
                x=[s["time"] for s in history],
                y=[s[key] for s in history],
                name=title,
                mode="lines+markers",
                line=dict(width=2.5, color=color),
                marker=dict(size=5),
                hovertemplate="%{y:.1f}%<extra>" + title + "</extra>",
            )
        )
    graph.update_layout(
        height=262,
        margin=dict(l=0, r=8, t=18, b=0),
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#486372"),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
        yaxis=dict(range=[0, 102], ticksuffix="%", gridcolor="#DDE7EC", zeroline=False, dtick=25),
        xaxis=dict(tickformat="%H:%M:%S", type="date", nticks=5, showgrid=False),
    )
    st.plotly_chart(graph, width="stretch", theme=None, config={"displayModeBar": False})


def process_table(rows):
    st.dataframe(
        [
            {
                "Process": row["name"],
                "PID": row["pid"],
                "CPU %": row["cpu_percent"],
                "RAM MiB": round(row["rss"] / 2**20, 1),
                "State": row["status"],
            }
            for row in rows
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption("CPU is per logical core. RAM shows resident memory.")


def overview(data):
    cpu, ram, net = data["cpu"], data["memory"], data["network"]
    busiest = max(data["disk"]["volumes"], key=lambda v: v["percent"], default=None)
    cards = st.columns(4)
    cards[0].metric("CPU load", f"{cpu['percent']:.1f}%")
    cards[0].caption(f"{cpu['logical_cores']} logical cores")
    cards[1].metric("Memory", f"{ram['percent']:.1f}%")
    cards[1].caption(f"{size(ram['available'])} available")
    cards[2].metric("Fullest disk", f"{busiest['percent']:.1f}%" if busiest else "N/A")
    cards[2].caption(
        f"{busiest['mount']} · {size(busiest['free'])} free" if busiest else "No readable volumes"
    )
    cards[3].metric("Download", size(net["download_Bps"]) + "/s")
    cards[3].caption("Upload · " + size(net["upload_Bps"]) + "/s")
    left, right = st.columns([1.2, 1])
    with left.container(border=True):
        st.markdown("#### Resource history")
        trend(state.history)
        st.caption(
            f"Last {len(state.history)} samples · {settings['sample_seconds']} s measurement window"
        )
    with right.container(border=True):
        st.markdown("#### Top processes")
        process_table(data["processes"][:6])
    with st.expander("Recent alert changes"):
        if not state.events:
            st.caption("No threshold changes in this session.")
        for message in state.events:
            st.text(message)


def hardware(data):
    cpu, ram = data["cpu"], data["memory"]
    left, right = st.columns(2)
    with left.container(border=True):
        st.markdown("#### Processor")
        st.text(
            f"{cpu['physical_cores'] or 'N/A'} physical cores  ·  {cpu['current_mhz'] or 'N/A'} MHz"
        )
        st.dataframe(
            [{"Core": i, "Load": value} for i, value in enumerate(cpu["per_core_percent"])],
            column_config={
                "Load": st.column_config.ProgressColumn(
                    "Load", min_value=0, max_value=100, format="%.1f%%"
                )
            },
            hide_index=True,
            width="stretch",
        )
        st.markdown("#### Memory")
        st.text(f"RAM   {size(ram['used'])} used of {size(ram['total'])}")
        st.text(f"Swap  {size(ram['swap']['used'])} used of {size(ram['swap']['total'])}")
    with right.container(border=True):
        st.markdown("#### Storage")
        for disk in data["disk"]["volumes"]:
            st.progress(
                min(1.0, max(0.0, disk["percent"] / 100)),
                text=f"{disk['mount']} · {disk['percent']}% used · {size(disk['free'])} free",
            )
        st.markdown("#### Network interfaces")
        st.dataframe(data["network"]["interfaces"], hide_index=True, width="stretch")
    with st.expander("System details"):
        st.json(data["system"])


@st.fragment(run_every=settings["interval_seconds"] if live else None)
def panel():
    ranking = sort.lower()
    if live or refresh or "data" not in state or state.get("ranking") != ranking:
        try:
            data = snapshot(settings, limits, sort=ranking)
        except (OSError, psutil.Error) as exc:
            st.error(f"Could not read this sample. {exc}")
            return
        state.data = data
        state.ranking = ranking
        stamp = data["system"]["current_time"]
        state.history.append(
            {"time": stamp, "cpu": data["cpu"]["percent"], "ram": data["memory"]["percent"]}
        )
        for event in state.engine.update(data["health"]):
            state.events.appendleft(stamp[11:19] + "   " + event)
    data = state.data
    system, health = data["system"], data["health"]
    st.caption(
        f"{system['operating_system']} {system['os_release']}  ·  Uptime {system['uptime']}  ·  Sampled {system['current_time'][11:19]}  ·  {health['status'].upper()}"
    )
    for alert in health["alerts"]:
        show = st.error if alert["level"] == "critical" else st.warning
        show(
            f"{alert['resource']} at {alert['percent']}% exceeds or meets the {alert['threshold']}% {alert['level']} threshold."
        )
    if health["unreadable_volumes"]:
        st.warning("Some volumes could not be read.")
    if view == "Overview":
        overview(data)
    elif view == "Hardware":
        hardware(data)
    elif view == "Processes":
        st.markdown("#### Running processes")
        process_table(data["processes"])
    else:
        st.markdown("#### Export the current snapshot")
        st.write(
            "Reports contain the hostname, volume paths, interfaces and process names. Review them before sharing."
        )
        a, b = st.columns(2)
        a.download_button(
            "Download JSON",
            as_json(data),
            "system_report.json",
            "application/json",
            width="stretch",
            on_click="ignore",
        )
        b.download_button(
            "Download CSV",
            as_csv(data),
            "system_report.csv",
            "text/csv",
            width="stretch",
            on_click="ignore",
        )
        st.json(data, expanded=1)


panel()
