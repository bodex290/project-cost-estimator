import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import math

# ─── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Project Cost Estimator",
    page_icon="💷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1e3a5f 0%, #2d6a9f 100%);
        padding: 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        text-align: center;
    }
    .main-header h1 { color: white; margin: 0; font-size: 2.2rem; }
    .main-header p  { color: #c8dff0; margin: 0.4rem 0 0; font-size: 1rem; }

    .metric-card {
        background: #f0f6ff;
        border-left: 4px solid #2d6a9f;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
    }
    .metric-card h3 { margin: 0; color: #1e3a5f; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.05em; }
    .metric-card p  { margin: 0.2rem 0 0; color: #2d6a9f; font-size: 1.7rem; font-weight: 700; }

    .info-box {
        background: #fffbea;
        border: 1px solid #f0c040;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 1rem;
        font-size: 0.9rem;
    }
    .pert-formula {
        background: #eef4fb;
        border-radius: 8px;
        padding: 0.8rem 1.2rem;
        font-family: monospace;
        font-size: 0.95rem;
        color: #1e3a5f;
        margin-bottom: 1rem;
    }
    .stButton > button {
        background: #2d6a9f;
        color: white;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1.2rem;
        font-weight: 600;
    }
    .stButton > button:hover { background: #1e3a5f; }
</style>
""", unsafe_allow_html=True)

# ─── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>💷 Project Cost Estimator</h1>
    <p>Automated cost estimation using PERT three-point analysis &amp; bottom-up budgeting</p>
</div>
""", unsafe_allow_html=True)

# ─── Session state ─────────────────────────────────────────────────────────────
if "tasks" not in st.session_state:
    st.session_state.tasks = []

# ─── Sidebar – Project settings ────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Project Settings")
    project_name = st.text_input("Project Name", value="New Digital Project")
    currency = st.selectbox("Currency", ["£ GBP", "$ USD", "€ EUR"])
    symbol = currency.split()[0]

    st.divider()

    st.subheader("📋 PERT Explained")
    st.markdown("""
    **PERT** (Program Evaluation and Review Technique) estimates task duration using three scenarios:

    - **Optimistic (O)** – best case
    - **Most Likely (M)** – realistic case
    - **Pessimistic (P)** – worst case

    **Expected Duration:**
    > *E = (O + 4M + P) ÷ 6*

    **Standard Deviation:**
    > *σ = (P − O) ÷ 6*

    This accounts for uncertainty — a core principle of K15 cost estimation.
    """)

    st.divider()
    contingency = st.slider(
        "Contingency / Risk Buffer (%)",
        min_value=0, max_value=50, value=15, step=5,
        help="Industry standard is 10–20% for most digital projects."
    )

# ─── PERT helper ───────────────────────────────────────────────────────────────
def pert_expected(o, m, p):
    return (o + 4 * m + p) / 6

def pert_std(o, p):
    return (p - o) / 6

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["➕ Add Tasks", "📊 Cost Breakdown", "📈 Summary & Export"])

# ══════════════════════════════════════════════════════════════════
# TAB 1 – Add Tasks
# ══════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("Add a Project Task")
    st.markdown("""
    <div class="info-box">
    Enter three time estimates for each task (in hours). PERT weighting reduces bias
    from overly optimistic or pessimistic single-point estimates.
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])

    with col1:
        task_name    = st.text_input("Task / Work Package Name", placeholder="e.g. Requirements Gathering")
        phase        = st.selectbox("Project Phase", ["Initiation", "Planning", "Execution", "Monitoring & Control", "Closure"])
        resource     = st.text_input("Assigned Resource / Role", placeholder="e.g. Business Analyst")
        hourly_rate  = st.number_input(f"Hourly Rate ({symbol})", min_value=1.0, value=50.0, step=5.0)

    with col2:
        st.markdown("**Three-Point Duration Estimates (hours)**")
        opt  = st.number_input("Optimistic (O) – Best case",    min_value=0.5, value=4.0,  step=0.5)
        most = st.number_input("Most Likely (M) – Realistic",   min_value=0.5, value=8.0,  step=0.5)
        pess = st.number_input("Pessimistic (P) – Worst case",  min_value=0.5, value=16.0, step=0.5)

        if most < opt or pess < most:
            st.warning("⚠️ Estimates should follow: Optimistic ≤ Most Likely ≤ Pessimistic")
        else:
            exp_hours = pert_expected(opt, most, pess)
            std_hours = pert_std(opt, pess)
            exp_cost  = exp_hours * hourly_rate
            st.markdown(f"""
            <div class="pert-formula">
            Expected hours : <strong>{exp_hours:.1f} h</strong><br>
            Std deviation  : <strong>± {std_hours:.1f} h</strong><br>
            Expected cost  : <strong>{symbol}{exp_cost:,.2f}</strong>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    if st.button("➕ Add Task to Project"):
        if not task_name.strip():
            st.error("Please enter a task name.")
        elif most < opt or pess < most:
            st.error("Fix estimate order before adding.")
        else:
            exp_h = pert_expected(opt, most, pess)
            st.session_state.tasks.append({
                "Task":        task_name.strip(),
                "Phase":       phase,
                "Resource":    resource or "Unassigned",
                "Rate":        hourly_rate,
                "Optimistic":  opt,
                "Most Likely": most,
                "Pessimistic": pess,
                "Exp Hours":   round(exp_h, 2),
                "Std Dev":     round(pert_std(opt, pess), 2),
                "Exp Cost":    round(exp_h * hourly_rate, 2),
            })
            st.success(f"✅ '{task_name}' added!")

    # ── Current task table ──────────────────────────────────────────
    if st.session_state.tasks:
        st.subheader("Current Task List")
        df = pd.DataFrame(st.session_state.tasks)

        display_df = df[["Task", "Phase", "Resource", "Rate", "Optimistic", "Most Likely",
                          "Pessimistic", "Exp Hours", "Std Dev", "Exp Cost"]].copy()
        display_df["Rate"]     = display_df["Rate"].apply(lambda x: f"{symbol}{x:,.0f}/h")
        display_df["Exp Cost"] = display_df["Exp Cost"].apply(lambda x: f"{symbol}{x:,.2f}")

        st.dataframe(display_df, use_container_width=True, hide_index=True)

        col_del, _ = st.columns([1, 3])
        with col_del:
            del_idx = st.number_input("Delete task # (1-based)", min_value=1,
                                      max_value=len(st.session_state.tasks), step=1, value=1)
            if st.button("🗑️ Delete Selected Task"):
                removed = st.session_state.tasks.pop(del_idx - 1)
                st.warning(f"Removed: {removed['Task']}")
                st.rerun()

        if st.button("🔄 Clear All Tasks"):
            st.session_state.tasks = []
            st.rerun()
    else:
        st.info("No tasks added yet. Fill in the form above to get started.")

    # ── Pre-load example ────────────────────────────────────────────
    st.divider()
    if st.button("📂 Load Example Project (Website Redesign)"):
        st.session_state.tasks = [
            {"Task": "Requirements Gathering", "Phase": "Initiation",  "Resource": "Business Analyst",  "Rate": 45,  "Optimistic": 4,  "Most Likely": 8,  "Pessimistic": 16, "Exp Hours": pert_expected(4,8,16),   "Std Dev": pert_std(4,16),   "Exp Cost": round(pert_expected(4,8,16)*45,2)},
            {"Task": "Project Planning",        "Phase": "Planning",    "Resource": "Project Manager",   "Rate": 55,  "Optimistic": 6,  "Most Likely": 10, "Pessimistic": 20, "Exp Hours": pert_expected(6,10,20),  "Std Dev": pert_std(6,20),   "Exp Cost": round(pert_expected(6,10,20)*55,2)},
            {"Task": "UI/UX Design",            "Phase": "Execution",   "Resource": "UX Designer",       "Rate": 60,  "Optimistic": 20, "Most Likely": 32, "Pessimistic": 50, "Exp Hours": pert_expected(20,32,50), "Std Dev": pert_std(20,50),  "Exp Cost": round(pert_expected(20,32,50)*60,2)},
            {"Task": "Front-End Development",   "Phase": "Execution",   "Resource": "Front-End Dev",     "Rate": 65,  "Optimistic": 30, "Most Likely": 50, "Pessimistic": 80, "Exp Hours": pert_expected(30,50,80), "Std Dev": pert_std(30,80),  "Exp Cost": round(pert_expected(30,50,80)*65,2)},
            {"Task": "Back-End Development",    "Phase": "Execution",   "Resource": "Back-End Dev",      "Rate": 70,  "Optimistic": 20, "Most Likely": 40, "Pessimistic": 70, "Exp Hours": pert_expected(20,40,70), "Std Dev": pert_std(20,70),  "Exp Cost": round(pert_expected(20,40,70)*70,2)},
            {"Task": "Testing & QA",            "Phase": "Monitoring & Control", "Resource": "QA Engineer", "Rate": 50, "Optimistic": 10, "Most Likely": 20, "Pessimistic": 35, "Exp Hours": pert_expected(10,20,35), "Std Dev": pert_std(10,35), "Exp Cost": round(pert_expected(10,20,35)*50,2)},
            {"Task": "Deployment & Handover",   "Phase": "Closure",     "Resource": "Project Manager",   "Rate": 55,  "Optimistic": 4,  "Most Likely": 8,  "Pessimistic": 14, "Exp Hours": pert_expected(4,8,14),   "Std Dev": pert_std(4,14),   "Exp Cost": round(pert_expected(4,8,14)*55,2)},
        ]
        st.success("Example project loaded!")
        st.rerun()


# ══════════════════════════════════════════════════════════════════
# TAB 2 – Cost Breakdown
# ══════════════════════════════════════════════════════════════════
with tab2:
    if not st.session_state.tasks:
        st.info("Add tasks in the '➕ Add Tasks' tab to see the breakdown.")
    else:
        df = pd.DataFrame(st.session_state.tasks)
        total_base = df["Exp Cost"].sum()
        total_hours = df["Exp Hours"].sum()
        contingency_amt = total_base * (contingency / 100)
        total_with_risk = total_base + contingency_amt

        # ── KPI row ─────────────────────────────────────────────────
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"""<div class="metric-card"><h3>Total Tasks</h3><p>{len(df)}</p></div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""<div class="metric-card"><h3>Total Expected Hours</h3><p>{total_hours:.1f} h</p></div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""<div class="metric-card"><h3>Base Cost Estimate</h3><p>{symbol}{total_base:,.0f}</p></div>""", unsafe_allow_html=True)
        with c4:
            st.markdown(f"""<div class="metric-card"><h3>Cost incl. {contingency}% Buffer</h3><p>{symbol}{total_with_risk:,.0f}</p></div>""", unsafe_allow_html=True)

        st.divider()

        # ── Charts ──────────────────────────────────────────────────
        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("Cost per Task")
            fig_bar = px.bar(
                df.sort_values("Exp Cost", ascending=True),
                x="Exp Cost", y="Task", orientation="h",
                color="Phase",
                labels={"Exp Cost": f"Expected Cost ({symbol})", "Task": ""},
                color_discrete_sequence=px.colors.qualitative.Set2,
                text_auto=".0f",
            )
            fig_bar.update_layout(showlegend=True, margin=dict(l=0, r=0, t=20, b=0),
                                  plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_bar, use_container_width=True)

        with col_b:
            st.subheader("Cost Distribution by Phase")
            phase_summary = df.groupby("Phase")["Exp Cost"].sum().reset_index()
            fig_pie = px.pie(
                phase_summary, values="Exp Cost", names="Phase",
                color_discrete_sequence=px.colors.qualitative.Set2,
                hole=0.4,
            )
            fig_pie.update_traces(textinfo="percent+label")
            fig_pie.update_layout(margin=dict(l=0, r=0, t=20, b=0),
                                  paper_bgcolor="white")
            st.plotly_chart(fig_pie, use_container_width=True)

        # ── Uncertainty / confidence range ──────────────────────────
        st.subheader("Cost Confidence Range per Task")
        st.markdown("""
        Using PERT standard deviation, we can express a **±1σ cost range** for each task.
        This reflects the uncertainty inherent in estimates — a key project management principle.
        """)

        df["Low Estimate"]  = ((df["Exp Hours"] - df["Std Dev"]) * df["Rate"]).clip(lower=0).round(2)
        df["High Estimate"] = ((df["Exp Hours"] + df["Std Dev"]) * df["Rate"]).round(2)

        fig_range = go.Figure()
        for _, row in df.iterrows():
            fig_range.add_trace(go.Scatter(
                x=[row["Low Estimate"], row["Exp Cost"], row["High Estimate"]],
                y=[row["Task"]] * 3,
                mode="lines+markers",
                marker=dict(size=[8, 12, 8], color=["#aac4e0", "#1e3a5f", "#aac4e0"]),
                line=dict(color="#2d6a9f", width=2),
                showlegend=False,
                hovertemplate=f"<b>{row['Task']}</b><br>Low: {symbol}{row['Low Estimate']:,.0f}<br>Expected: {symbol}{row['Exp Cost']:,.0f}<br>High: {symbol}{row['High Estimate']:,.0f}<extra></extra>",
            ))
        fig_range.update_layout(
            xaxis_title=f"Cost ({symbol})",
            yaxis_title="",
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=0, r=0, t=10, b=0),
            height=max(300, len(df) * 55),
        )
        st.plotly_chart(fig_range, use_container_width=True)

        # ── Resource cost breakdown ──────────────────────────────────
        st.subheader("Cost by Resource / Role")
        resource_df = df.groupby("Resource").agg(
            Tasks=("Task", "count"),
            Total_Hours=("Exp Hours", "sum"),
            Total_Cost=("Exp Cost", "sum"),
        ).reset_index().sort_values("Total_Cost", ascending=False)
        resource_df["Total_Cost_fmt"] = resource_df["Total_Cost"].apply(lambda x: f"{symbol}{x:,.2f}")
        resource_df["Total_Hours"]    = resource_df["Total_Hours"].apply(lambda x: f"{x:.1f} h")
        resource_df.columns           = ["Resource", "Tasks", "Total Hours", "Total Cost (fmt)", "Total Cost"]
        st.dataframe(resource_df[["Resource", "Tasks", "Total Hours", "Total Cost (fmt)"]],
                     use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════
# TAB 3 – Summary & Export
# ══════════════════════════════════════════════════════════════════
with tab3:
    if not st.session_state.tasks:
        st.info("Add tasks first to generate a project summary.")
    else:
        df = pd.DataFrame(st.session_state.tasks)
        total_base       = df["Exp Cost"].sum()
        total_hours      = df["Exp Hours"].sum()
        contingency_amt  = total_base * (contingency / 100)
        total_with_risk  = total_base + contingency_amt
        combined_std     = math.sqrt(sum((r["Std Dev"] * r["Rate"]) ** 2 for _, r in df.iterrows()))
        p80_cost         = total_base + 1.28 * combined_std
        p90_cost         = total_base + 1.65 * combined_std

        st.subheader(f"📄 Project Summary — {project_name}")

        st.markdown(f"""
        | Field | Value |
        |---|---|
        | **Project** | {project_name} |
        | **Total Tasks** | {len(df)} |
        | **Total Expected Hours** | {total_hours:.1f} h |
        | **Base Cost Estimate** | {symbol}{total_base:,.2f} |
        | **Risk Contingency ({contingency}%)** | {symbol}{contingency_amt:,.2f} |
        | **Total Budget Recommendation** | **{symbol}{total_with_risk:,.2f}** |
        | **80% Confidence Budget** | {symbol}{p80_cost:,.2f} |
        | **90% Confidence Budget** | {symbol}{p90_cost:,.2f} |
        """)

        st.markdown("""
        <div class="info-box">
        <strong>Interpretation:</strong> The base estimate reflects expected costs under realistic conditions.
        Adding a contingency buffer accounts for scope creep, resource availability, and estimation uncertainty.
        The confidence budgets (80% / 90%) use PERT variance to express statistical likelihood of staying within budget.
        </div>
        """, unsafe_allow_html=True)

        st.divider()
        st.subheader("🧮 Estimation Method — PERT Bottom-Up")
        st.markdown("""
        This tool applies **bottom-up cost estimation** — each task is estimated individually, then
        aggregated to produce the project total. This is recognised as one of the most accurate
        estimation methods (PMI, 2021) as it reduces reliance on analogous guesswork.

        Combined with **PERT three-point weighting**, it accounts for:
        - Optimism bias (common in early project estimates)
        - Risk and uncertainty in effort
        - Variable resource costs across roles

        **Reference:** Project Management Institute (2021). *A Guide to the Project Management Body of Knowledge (PMBOK® Guide)*, 7th edn. PMI.
        """)

        st.divider()
        st.subheader("📥 Export Data")

        export_df = df[["Task", "Phase", "Resource", "Rate", "Optimistic",
                         "Most Likely", "Pessimistic", "Exp Hours", "Std Dev", "Exp Cost"]].copy()

        summary_row = pd.DataFrame([{
            "Task": "TOTAL", "Phase": "", "Resource": "", "Rate": "",
            "Optimistic": "", "Most Likely": "", "Pessimistic": "",
            "Exp Hours": round(total_hours, 2), "Std Dev": "",
            "Exp Cost": round(total_base, 2),
        }])
        contingency_row = pd.DataFrame([{
            "Task": f"Contingency ({contingency}%)", "Phase": "", "Resource": "", "Rate": "",
            "Optimistic": "", "Most Likely": "", "Pessimistic": "",
            "Exp Hours": "", "Std Dev": "", "Exp Cost": round(contingency_amt, 2),
        }])
        total_row = pd.DataFrame([{
            "Task": "TOTAL INCL. CONTINGENCY", "Phase": "", "Resource": "", "Rate": "",
            "Optimistic": "", "Most Likely": "", "Pessimistic": "",
            "Exp Hours": "", "Std Dev": "", "Exp Cost": round(total_with_risk, 2),
        }])
        full_export = pd.concat([export_df, summary_row, contingency_row, total_row], ignore_index=True)

        csv = full_export.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv,
            file_name=f"{project_name.replace(' ', '_')}_cost_estimate.csv",
            mime="text/csv",
        )

        st.dataframe(full_export, use_container_width=True, hide_index=True)
