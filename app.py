import streamlit as st
import pandas as pd
from agent_core import DroneSecurityAgent
from sample_data import SAMPLE_MISSION

st.set_page_config(
    page_title="SkyWatch · Tactical Drone Ops",
    page_icon="🛸",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- Tactical Drone Ops Styling (Google Fonts + Glass HUD + Animations) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
    }
    .stApp {
        background-color: #060b14;
        background-image:
            linear-gradient(rgba(56, 189, 248, 0.035) 1px, transparent 1px),
            linear-gradient(90deg, rgba(56, 189, 248, 0.035) 1px, transparent 1px);
        background-size: 36px 36px;
    }
    .block-container { padding-top: 1.1rem; padding-bottom: 2.5rem; max-width: 1360px; }
    .mono { font-family: 'JetBrains Mono', monospace !important; }

    /* Top Command Bar */
    .cmd-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
        padding: 0.9rem 1.35rem;
        background: linear-gradient(90deg, rgba(11,18,32,0.95) 0%, rgba(15,29,51,0.92) 100%);
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-radius: 14px;
        box-shadow: 0 0 32px rgba(14, 165, 233, 0.08);
        margin-bottom: 1rem;
    }
    .brand-title {
        font-size: 1.45rem;
        font-weight: 700;
        color: #f8fafc;
        letter-spacing: -0.02em;
        line-height: 1.1;
    }
    .brand-accent { color: #38bdf8; }
    .brand-sub { font-size: 0.78rem; color: #94a3b8; margin-top: 0.15rem; }
    .status-row { display: flex; gap: 0.6rem; flex-wrap: wrap; align-items: center; }
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.42rem;
        padding: 0.3rem 0.75rem;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        letter-spacing: 0.05em;
    }
    .pill-live { background: rgba(16,185,129,0.14); border: 1px solid rgba(16,185,129,0.45); color: #34d399; }
    .pill-bat  { background: rgba(245,158,11,0.14); border: 1px solid rgba(245,158,11,0.45); color: #fbbf24; }
    .pill-id   { background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.35); color: #7dd3fc; }
    .dot-live {
        width: 8px; height: 8px; border-radius: 50%; background: #10b981;
        animation: pulseG 1.6s infinite;
    }
    @keyframes pulseG {
        0% { box-shadow: 0 0 0 0 rgba(16,185,129,0.8); }
        70% { box-shadow: 0 0 0 8px rgba(16,185,129,0); }
        100% { box-shadow: 0 0 0 0 rgba(16,185,129,0); }
    }
    @keyframes blinkRec {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.25; }
    }
    @keyframes scanMove {
        0% { top: 0%; }
        100% { top: 96%; }
    }

    /* Simulated Optical Drone HUD Viewport */
    .hud-box {
        position: relative;
        height: 290px;
        border-radius: 14px;
        overflow: hidden;
        background:
            radial-gradient(circle at 50% 48%, rgba(14, 165, 233, 0.14) 0%, rgba(4, 9, 18, 0.96) 72%),
            linear-gradient(rgba(56,189,248,0.06) 1px, transparent 1px),
            linear-gradient(90deg, rgba(56,189,248,0.06) 1px, transparent 1px);
        background-size: 100% 100%, 28px 28px, 28px 28px;
        border: 1px solid rgba(56,189,248,0.35);
        box-shadow: inset 0 0 48px rgba(0,0,0,0.65);
        margin-bottom: 0.5rem;
    }
    .hud-crit { border-color: rgba(239,68,68,0.75); box-shadow: inset 0 0 48px rgba(239,68,68,0.18), 0 0 22px rgba(239,68,68,0.15); }
    .hud-high { border-color: rgba(245,158,11,0.7); box-shadow: inset 0 0 48px rgba(245,158,11,0.15); }
    .scanline {
        position: absolute; left: 0; right: 0; height: 2px;
        background: linear-gradient(90deg, transparent, rgba(56,189,248,0.75), transparent);
        animation: scanMove 4.2s linear infinite;
        pointer-events: none;
    }
    .hud-corner {
        position: absolute; width: 22px; height: 22px;
        border-color: rgba(56,189,248,0.85); border-style: solid; pointer-events: none;
    }
    .tl { top: 12px; left: 12px; border-width: 2px 0 0 2px; }
    .tr { top: 12px; right: 12px; border-width: 2px 2px 0 0; }
    .bl { bottom: 12px; left: 12px; border-width: 0 0 2px 2px; }
    .br { bottom: 12px; right: 12px; border-width: 0 2px 2px 0; }
    .hud-top {
        position: absolute; top: 16px; left: 26px; right: 26px;
        display: flex; justify-content: space-between; align-items: center;
        font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #bae6fd;
    }
    .rec-dot {
        display: inline-block; width: 8px; height: 8px; border-radius: 50%;
        background: #ef4444; margin-right: 6px; animation: blinkRec 1.1s infinite;
    }
    .hud-center {
        position: absolute; inset: 0; display: flex; flex-direction: column;
        align-items: center; justify-content: center; text-align: center; padding: 0 2rem;
    }
    .reticle {
        border: 1.5px dashed rgba(56,189,248,0.7);
        border-radius: 10px;
        padding: 0.9rem 1.4rem;
        background: rgba(6,11,20,0.68);
        backdrop-filter: blur(4px);
        max-width: 82%;
    }
    .reticle-crit { border-color: rgba(239,68,68,0.9); background: rgba(69,10,10,0.42); }
    .reticle-high { border-color: rgba(245,158,11,0.85); background: rgba(69,26,3,0.38); }
    .hud-tag {
        font-family: 'JetBrains Mono', monospace; font-size: 0.7rem;
        font-weight: 700; letter-spacing: 0.08em; margin-bottom: 0.35rem;
    }
    .hud-desc { color: #f8fafc; font-size: 1.02rem; font-weight: 600; line-height: 1.35; }
    .hud-objs {
        margin-top: 0.45rem; font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem; color: #94a3b8;
    }
    .hud-bottom {
        position: absolute; bottom: 16px; left: 26px; right: 26px;
        display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem;
        font-family: 'JetBrains Mono', monospace; font-size: 0.7rem; color: #94a3b8;
    }

    /* Zone Matrix Cards */
    .zone-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.55rem; margin-top: 0.4rem; }
    .zone-tile {
        background: rgba(15,23,42,0.9);
        border: 1px solid rgba(148,163,184,0.18);
        border-radius: 10px;
        padding: 0.65rem 0.8rem;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .zone-tile:hover { transform: translateY(-2px); border-color: rgba(56,189,248,0.45); }
    .zone-name { font-size: 0.8rem; font-weight: 600; color: #f1f5f9; }
    .zone-stat { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; margin-top: 0.2rem; }

    /* KPI Strip */
    .kpi-card {
        background: linear-gradient(180deg, rgba(15,23,42,0.96) 0%, rgba(9,14,26,0.96) 100%);
        border: 1px solid rgba(148,163,184,0.18);
        border-radius: 12px;
        padding: 0.9rem 1.05rem;
        transition: transform 0.16s ease, border-color 0.16s ease;
    }
    .kpi-card:hover { transform: translateY(-2px); border-color: rgba(56,189,248,0.5); }
    .kpi-label {
        font-family: 'JetBrains Mono', monospace; font-size: 0.68rem;
        text-transform: uppercase; letter-spacing: 0.08em; color: #94a3b8;
    }
    .kpi-val { font-size: 1.9rem; font-weight: 700; color: #f8fafc; line-height: 1.15; margin-top: 0.2rem; }
    .kpi-sub { font-size: 0.74rem; color: #64748b; margin-top: 0.15rem; }

    /* Summary Callout */
    .summary-strip {
        background: linear-gradient(90deg, rgba(14,165,233,0.12) 0%, rgba(15,23,42,0.75) 100%);
        border-left: 4px solid #38bdf8;
        border-radius: 8px;
        padding: 0.8rem 1.1rem;
        margin: 0.85rem 0 1.05rem 0;
        color: #e2e8f0;
        font-size: 0.92rem;
    }

    /* Alert Cards */
    .alert-card {
        background: rgba(15,23,42,0.92);
        border: 1px solid rgba(148,163,184,0.16);
        border-radius: 10px;
        padding: 0.95rem 1.15rem;
        margin-bottom: 0.65rem;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .alert-card:hover { transform: translateX(3px); }
    .a-crit { border-left: 4px solid #ef4444; }
    .a-high { border-left: 4px solid #f59e0b; }
    .a-med  { border-left: 4px solid #eab308; }
    .a-head { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .a-msg  { font-weight: 600; color: #f8fafc; font-size: 0.96rem; }
    .a-badge {
        font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; font-weight: 700;
        padding: 0.18rem 0.55rem; border-radius: 6px; letter-spacing: 0.06em;
    }
    .b-crit { background: rgba(239,68,68,0.2); color: #fca5a5; }
    .b-high { background: rgba(245,158,11,0.2); color: #fcd34d; }
    .b-med  { background: rgba(234,179,8,0.2); color: #fde047; }
    .a-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #94a3b8; margin: 0.35rem 0; }
    .a-rec  { font-size: 0.86rem; color: #cbd5e1; }

    /* Chat bubbles */
    .chat-q {
        background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.3);
        border-radius: 12px 12px 2px 12px; padding: 0.65rem 0.95rem;
        color: #e0f2fe; font-size: 0.9rem; margin-bottom: 0.45rem; margin-left: 15%;
    }
    .chat-a {
        background: rgba(15,23,42,0.95); border: 1px solid rgba(148,163,184,0.22);
        border-radius: 12px 12px 12px 2px; padding: 0.75rem 1rem;
        color: #f1f5f9; font-size: 0.9rem; margin-bottom: 0.85rem; margin-right: 12%;
        white-space: pre-line;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Session State ---
if "agent" not in st.session_state:
    agent = DroneSecurityAgent()
    agent.process_batch(SAMPLE_MISSION)
    st.session_state.agent = agent
    st.session_state.next_frame_id = len(SAMPLE_MISSION) + 1
    st.session_state.chat_history = [
        (
            "Give me a quick mission briefing.",
            agent.generate_video_summary(),
        )
    ]

agent: DroneSecurityAgent = st.session_state.agent
frames = agent.get_all_frames()
alerts = agent.get_all_alerts()

crit_alerts = sum(1 for a in alerts if a["severity"] == "CRITICAL")
high_alerts = sum(1 for a in alerts if a["severity"] == "HIGH")
unique_objs = len({o for f in frames for o in f["objects"].split(",") if o})
latest_bat = int(frames[-1]["battery_pct"]) if frames else 100

# --- Top Command Bar ---
st.markdown(
    f"""
    <div class="cmd-bar">
      <div>
        <div class="brand-title">SKYWATCH <span class="brand-accent">//</span> DRONE OPS</div>
        <div class="brand-sub">Autonomous Perimeter Security · Real-Time Telemetry & Video Frame Analyst</div>
      </div>
      <div class="status-row">
        <span class="pill pill-id">UNIT: FB-PATROL-01</span>
        <span class="pill pill-bat">BAT: {latest_bat}%</span>
        <span class="pill pill-live"><span class="dot-live"></span>AGENT ONLINE</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Sidebar Controls ---
with st.sidebar:
    st.markdown("### 🛸 Patrol Controls")
    st.caption(f"Frames indexed: **{len(frames)}** · Alerts: **{len(alerts)}**")
    st.progress(max(0, min(100, latest_bat)) / 100.0, text=f"Drone Battery: {latest_bat}%")
    if latest_bat <= 20:
        st.error("RTD threshold reached (≤ 20%)")
    else:
        st.success("Nominal battery envelope")
    st.divider()
    if st.button("↺ Reset Default 24h Mission", use_container_width=True):
        agent.reset()
        agent.process_batch(SAMPLE_MISSION)
        st.session_state.next_frame_id = len(SAMPLE_MISSION) + 1
        st.session_state.chat_history = [
            ("Give me a quick mission briefing.", agent.generate_video_summary())
        ]
        st.rerun()

# --- KPI Row ---
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Indexed Frames</div>'
        f'<div class="kpi-val">{len(frames)}</div>'
        f'<div class="kpi-sub">SQLite frame-by-frame index</div></div>',
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Active Alerts</div>'
        f'<div class="kpi-val">{len(alerts)}</div>'
        f'<div class="kpi-sub">{high_alerts} telemetry safety alert(s)</div></div>',
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Critical Threats</div>'
        f'<div class="kpi-val" style="color:#f87171;">{crit_alerts}</div>'
        f'<div class="kpi-sub">Night loitering & breach</div></div>',
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Object Classes</div>'
        f'<div class="kpi-val" style="color:#38bdf8;">{unique_objs}</div>'
        f'<div class="kpi-sub">Multi-frame repeat tracking</div></div>',
        unsafe_allow_html=True,
    )

st.markdown(
    f'<div class="summary-strip"><strong>AI Mission Summary:</strong> {agent.generate_video_summary()}</div>',
    unsafe_allow_html=True,
)

# --- Live Command Deck: Optical HUD + Zone Threat Matrix ---
if frames:
    deck_left, deck_right = st.columns([1.65, 1])

    with deck_left:
        frame_idx = st.slider(
            "Scrub patrol timeline (Frame Feed)",
            min_value=1,
            max_value=len(frames),
            value=1,
            format="Frame %d",
        )
        cur_f = frames[frame_idx - 1]
        cur_alerts = [a for a in alerts if a["frame_id"] == cur_f["frame_id"]]
        sev_list = [a["severity"] for a in cur_alerts]

        if "CRITICAL" in sev_list:
            hud_cls, ret_cls, tag_color, tag_text = "hud-crit", "reticle-crit", "#f87171", "⚠ CRITICAL THREAT LOCKED"
        elif "HIGH" in sev_list:
            hud_cls, ret_cls, tag_color, tag_text = "hud-high", "reticle-high", "#fbbf24", "⚡ SAFETY WARNING"
        elif "MEDIUM" in sev_list:
            hud_cls, ret_cls, tag_color, tag_text = "hud-high", "reticle-high", "#fde047", "◉ REPEAT VEHICLE TRACK"
        else:
            hud_cls, ret_cls, tag_color, tag_text = "", "", "#38bdf8", "● NOMINAL OBSERVATION"

        zone_label = cur_f["zone"].replace("_", " ").upper()
        objs_label = cur_f["objects"].upper() if cur_f["objects"] else "NONE"

        st.markdown(
            f"""
            <div class="hud-box {hud_cls}">
              <div class="scanline"></div>
              <div class="hud-corner tl"></div><div class="hud-corner tr"></div>
              <div class="hud-corner bl"></div><div class="hud-corner br"></div>
              <div class="hud-top">
                <span><span class="rec-dot"></span>REC · FRAME #{cur_f['frame_id']:02d}</span>
                <span>ZONE: {zone_label}</span>
                <span>{cur_f['timestamp']} IST</span>
              </div>
              <div class="hud-center">
                <div class="reticle {ret_cls}">
                  <div class="hud-tag" style="color:{tag_color};">{tag_text}</div>
                  <div class="hud-desc">{cur_f['description']}</div>
                  <div class="hud-objs">DETECTED: {objs_label} &nbsp;|&nbsp; LOGGED</div>
                </div>
              </div>
              <div class="hud-bottom">
                <span>GPS: {cur_f['lat']:.4f}°N, {cur_f['lon']:.4f}°E</span>
                <span>ALT: {cur_f['altitude_m']:.1f} m</span>
                <span>BAT: {int(cur_f['battery_pct'])}%</span>
                <span>ALERTS ON FRAME: {len(cur_alerts)}</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with deck_right:
        st.markdown("#### Zone Threat Matrix")
        zone_alerts = {}
        for a in alerts:
            z = a["zone"]
            prev = zone_alerts.get(z)
            rank = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1}
            if prev is None or rank.get(a["severity"], 0) > rank.get(prev, 0):
                zone_alerts[z] = a["severity"]

        tiles_html = '<div class="zone-grid">'
        for z in sorted({f["zone"] for f in frames}):
            sev = zone_alerts.get(z)
            z_count = sum(1 for f in frames if f["zone"] == z)
            if sev == "CRITICAL":
                col, label = "#f87171", f"CRITICAL · {z_count} frames"
            elif sev == "HIGH":
                col, label = "#fbbf24", f"HIGH · {z_count} frames"
            elif sev == "MEDIUM":
                col, label = "#fde047", f"REPEAT · {z_count} frames"
            else:
                col, label = "#34d399", f"CLEAR · {z_count} frames"
            tiles_html += (
                f'<div class="zone-tile">'
                f'<div class="zone-name">{z.replace("_", " ").title()}</div>'
                f'<div class="zone-stat" style="color:{col};">● {label}</div>'
                f'</div>'
            )
        tiles_html += "</div>"
        st.markdown(tiles_html, unsafe_allow_html=True)

        st.markdown("#### Quick Reset")
        if st.button("↺ Restore Clean 10-Frame Mission", use_container_width=True):
            agent.reset()
            agent.process_batch(SAMPLE_MISSION)
            st.session_state.next_frame_id = len(SAMPLE_MISSION) + 1
            st.session_state.chat_history = [
                ("Give me a quick mission briefing.", agent.generate_video_summary())
            ]
            st.rerun()

# --- Main Workspace Tabs ---
tab_alerts, tab_telemetry, tab_index, tab_qa, tab_sim = st.tabs(
    [
        "🚨 Alerts & Actions",
        "🗺️ Telemetry & Map",
        "🔎 Frame Index",
        "💬 Agent Q&A",
        "➕ Inject Live Frame",
    ]
)

with tab_alerts:
    if not alerts:
        st.success("All clear — no active security or safety alerts.")
    else:
        sev_filter = st.radio(
            "Severity",
            ["ALL", "CRITICAL", "HIGH", "MEDIUM"],
            horizontal=True,
            label_visibility="collapsed",
        )
        shown = alerts if sev_filter == "ALL" else [a for a in alerts if a["severity"] == sev_filter]
        for a in shown:
            sev = a["severity"]
            a_cls = "a-crit" if sev == "CRITICAL" else "a-high" if sev == "HIGH" else "a-med"
            b_cls = "b-crit" if sev == "CRITICAL" else "b-high" if sev == "HIGH" else "b-med"
            st.markdown(
                f"""
                <div class="alert-card {a_cls}">
                  <div class="a-head">
                    <span class="a-msg">{a['message']}</span>
                    <span class="a-badge {b_cls}">{sev}</span>
                  </div>
                  <div class="a-meta">RULE: {a['rule_name']} &nbsp;|&nbsp; ZONE: {a['zone']} &nbsp;|&nbsp; TIME: {a['timestamp']}</div>
                  <div class="a-rec"><strong>Recommended Action:</strong> {a['recommendation']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

with tab_telemetry:
    if frames:
        tdf = pd.DataFrame(frames)
        left, right = st.columns([1.2, 1])
        with left:
            st.markdown("#### Property GPS Detections")
            st.map(tdf[["lat", "lon"]].dropna(), zoom=16)
        with right:
            st.markdown("#### Activity by Zone")
            st.bar_chart(tdf["zone"].value_counts(), color="#38bdf8")

        st.markdown("#### Battery & Altitude Flight Profile")
        chart_df = tdf.set_index("timestamp")[["battery_pct", "altitude_m"]].rename(
            columns={"battery_pct": "Battery (%)", "altitude_m": "Altitude (m)"}
        )
        st.line_chart(chart_df, color=["#10b981", "#f59e0b"])

with tab_index:
    c1, c2, c3, c4 = st.columns([1.1, 1.2, 1.5, 2])
    obj_opt = c1.selectbox("Object", ["all", "person", "truck", "van", "car", "bicycle", "animal"])
    zone_opt = c2.selectbox("Zone", ["all"] + sorted({f["zone"] for f in frames}))
    hr_range = c3.slider("Hour Range", 0, 23, (0, 23))
    kw = c4.text_input("Keyword", placeholder="e.g. Ford F150, flashlight, gate")

    results = agent.query_index(
        object_filter=obj_opt,
        zone_filter=zone_opt,
        start_hour=hr_range[0],
        end_hour=hr_range[1],
        keyword=kw,
    )
    st.caption(f"Matched **{len(results)}** frame(s)")
    if results:
        st.dataframe(
            pd.DataFrame(results)[
                ["frame_id", "timestamp", "zone", "altitude_m", "battery_pct", "objects", "log_entry"]
            ],
            use_container_width=True,
            hide_index=True,
        )

with tab_qa:
    qcols = st.columns(3)
    preset = None
    if qcols[0].button("What objects were in the video?", use_container_width=True):
        preset = "What objects were in the video?"
    if qcols[1].button("Show all critical alerts", use_container_width=True):
        preset = "Show all critical alerts"
    if qcols[2].button("How many times did Ford F150 appear?", use_container_width=True):
        preset = "How many times did the blue Ford F150 appear?"

    user_q = st.text_input("Ask the Drone Analyst Agent", placeholder="e.g. What happened at midnight?")
    ask_clicked = st.button("Send Question", type="primary")
    active_q = preset or (user_q.strip() if ask_clicked and user_q.strip() else None)
    if active_q:
        st.session_state.chat_history.append((active_q, agent.answer_question(active_q)))

    for q_txt, a_txt in reversed(st.session_state.chat_history):
        st.markdown(f'<div class="chat-q">{q_txt}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chat-a">{a_txt}</div>', unsafe_allow_html=True)

with tab_sim:
    st.markdown("Simulate a live incoming telemetry + video frame packet:")
    with st.form("live_frame_form"):
        fc1, fc2, fc3 = st.columns(3)
        f_time = fc1.text_input("Timestamp (HH:MM:SS)", value="02:15:00")
        f_zone = fc2.selectbox("Zone", ["main_gate", "garage", "driveway", "perimeter_east", "backyard"])
        f_alt = fc3.number_input("Altitude (m)", min_value=1.0, max_value=120.0, value=16.0)
        f_bat = st.slider("Drone Battery (%)", 0, 100, 15)
        f_desc = st.text_input("Frame Description", value="Person loitering near main gate holding a bag")
        if st.form_submit_button("Ingest & Analyze Frame", type="primary"):
            hour_val = int(f_time.split(":")[0]) if ":" in f_time else 0
            out = agent.process_frame(
                {
                    "frame_id": st.session_state.next_frame_id,
                    "timestamp": f_time,
                    "hour": hour_val,
                    "zone": f_zone,
                    "lat": 26.1445,
                    "lon": 91.7362,
                    "altitude_m": f_alt,
                    "battery_pct": f_bat,
                    "description": f_desc,
                }
            )
            st.session_state.next_frame_id += 1
            st.success(f"Logged: {out['log_entry']} ({len(out['alerts'])} alert(s) triggered)")
            st.rerun()