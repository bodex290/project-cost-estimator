import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, timedelta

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

    .metric-card.danger { border-left-color: #c0392b; background: #fdecea; }
    .metric-card.danger p { color: #c0392b; }
    .metric-card.warn { border-left-color: #d4a017; background: #fff8e1; }
    .metric-card.warn p { color: #9c6f00; }
    .metric-card.good { border-left-color: #2e8b57; background: #eafaf1; }
    .metric-card.good p { color: #1f6b41; }

    .info-box {
        background: #fffbea;
        border: 1px solid #f0c040;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 1rem;
        font-size: 0.9rem;
    }
    .formula-box {
        background: #eef4fb;
        border-radius: 8px;
        padding: 0.8rem 1.2rem;
        font-family: monospace;
        font-size: 0.95rem;
        color: #1e3a5f;
        margin-bottom: 1rem;
    }
    .critical-tag {
        background: #c0392b;
        color: white;
        padding: 0.1rem 0.5rem;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 600;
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
    <p>COCOMO estimation with CPM scheduling and Gantt visualisation</p>
</div>
""", unsafe_allow_html=True)

# ─── Estimation constants ──────────────────────────────────────────────────────
COCOMO_MODES = {
    "Organic":       {"a": 2.4, "b": 1.05, "c": 2.5, "d": 0.38},
    "Semi-detached": {"a": 3.0, "b": 1.12, "c": 2.5, "d": 0.35},
    "Embedded":      {"a": 3.6, "b": 1.20, "c": 2.5, "d": 0.32},
}

# ─── Estimation helpers ─────────────────────────────────────────────────────────
def cocomo_estimate(kloc, mode, cost_per_pm):
    coef = COCOMO_MODES[mode]
    effort = coef["a"] * (kloc ** coef["b"])
    time_months = coef["c"] * (effort ** coef["d"])
    avg_staff = effort / time_months if time_months > 0 else 0
    duration_days = round(time_months * 30)
    cost = effort * cost_per_pm
    return {
        "Effort (PM)": round(effort, 2),
        "Time (months)": round(time_months, 2),
        "Avg Staff": round(avg_staff, 2),
        "Duration (days)": max(1, duration_days),
        "Cost": round(cost, 2),
    }

# ─── CPM scheduler ───────────────────────────────────────────────────────────────
def compute_cpm(tasks, start_date):
    n = len(tasks)
    if n == 0:
        return [], 0
    name_to_idx = {t["Task"]: i for i, t in enumerate(tasks)}
    ES = [0] * n
    EF = [0] * n
    for i, t in enumerate(tasks):
        es = 0
        for p in t.get("Predecessors", []):
            if p in name_to_idx:
                es = max(es, EF[name_to_idx[p]])
        ES[i] = es
        EF[i] = es + t["Duration (days)"]

    project_duration = max(EF)
    succ = {i: [] for i in range(n)}
    for i, t in enumerate(tasks):
        for p in t.get("Predecessors", []):
            if p in name_to_idx:
                succ[name_to_idx[p]].append(i)

    LS = [0] * n
    LF = [0] * n
    for i in reversed(range(n)):
        LF[i] = min((LS[j] for j in succ[i]), default=project_duration)
        LS[i] = LF[i] - tasks[i]["Duration (days)"]

    results = []
    for i, t in enumerate(tasks):
        slack = LS[i] - ES[i]
        results.append({
            **t,
            "ES": ES[i], "EF": EF[i], "LS": LS[i], "LF": LF[i],
            "Slack": slack, "Critical": slack == 0,
            "Start Date": start_date + timedelta(days=ES[i]),
            "End Date": start_date + timedelta(days=EF[i]),
        })
    return results, project_duration

# ─── Multi-project session state ───────────────────────────────────────────────
def new_project(currency="£ GBP", contingency=15, budget=0.0, start=None):
    return {
        "tasks": [],
        "currency": currency,
        "contingency": contingency,
        "budget": budget,
        "start_date": start or date.today(),
    }

if "projects" not in st.session_state:
    st.session_state.projects = {"New Digital Project": new_project()}
if "current_project" not in st.session_state:
    st.session_state.current_project = "New Digital Project"

# ─── Sidebar – Project management ──────────────────────────────────────────────
with st.sidebar:
    st.header("📁 Projects")

    project_names = list(st.session_state.projects.keys())
    current = st.selectbox(
        "Active Project",
        project_names,
        index=project_names.index(st.session_state.current_project)
        if st.session_state.current_project in project_names else 0,
    )
    st.session_state.current_project = current

    with st.expander("➕ Add New Project"):
        new_name = st.text_input("New Project Name", key="new_project_name")
        if st.button("Create Project"):
            if not new_name.strip():
                st.error("Please enter a project name.")
            elif new_name.strip() in st.session_state.projects:
                st.error("A project with that name already exists.")
            else:
                st.session_state.projects[new_name.strip()] = new_project()
                st.session_state.current_project = new_name.strip()
                st.success(f"Project '{new_name.strip()}' created!")
                st.rerun()

    if len(st.session_state.projects) > 1:
        if st.button("🗑️ Delete Active Project"):
            del st.session_state.projects[current]
            st.session_state.current_project = list(st.session_state.projects.keys())[0]
            st.rerun()

    st.divider()
    st.header("⚙️ Project Settings")

    project = st.session_state.projects[st.session_state.current_project]
    project_name = st.session_state.current_project

    currency = st.selectbox("Currency", ["£ GBP", "$ USD", "€ EUR"],
                             index=["£ GBP", "$ USD", "€ EUR"].index(project["currency"]))
    project["currency"] = currency
    symbol = currency.split()[0]

    budget = st.number_input(f"Project Budget ({symbol})", min_value=0.0,
                              value=float(project["budget"]), step=1000.0)
    project["budget"] = budget

    contingency = st.slider(
        "Contingency / Risk Buffer (%)",
        min_value=0, max_value=50, value=project["contingency"], step=5,
        help="Industry standard is 10–20% for most digital projects."
    )
    project["contingency"] = contingency

    project_start = st.date_input("Project Start Date", value=project["start_date"])
    project["start_date"] = project_start

    st.divider()
    st.subheader("📋 COCOMO")
    st.markdown("""
    Effort and schedule are estimated from code size (KLOC):
    > *Effort = a × KLOC^b* (person-months)
    > *Time = c × Effort^d* (months)

    | Type | a | b | c | d |
    |---|---|---|---|---|
    | Organic | 2.4 | 1.05 | 2.5 | 0.38 |
    | Semi-detached | 3.0 | 1.12 | 2.5 | 0.35 |
    | Embedded | 3.6 | 1.20 | 2.5 | 0.32 |
    """)

tasks = project["tasks"]

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab_dash, tab_add, tab_costs, tab_schedule, tab_gantt, tab_summary = st.tabs(
    ["🏠 Dashboard", "➕ Add Task", "📋 Cost & Effort", "📅 Schedule (CPM)", "📈 Gantt Chart", "📄 Summary & Export"]
)

# ══════════════════════════════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════════════════════════════
with tab_dash:
    st.subheader(f"Overview — {project_name}")

    if not tasks:
        st.info("No tasks yet. Add a task in the '➕ Add Task' tab to populate the dashboard.")
    else:
        df = pd.DataFrame(tasks)
        total_cost = df["Cost"].sum()
        total_effort = df["Effort (PM)"].sum()
        contingency_amt = total_cost * (contingency / 100)
        total_with_risk = total_cost + contingency_amt
        remaining = budget - total_with_risk
        pct_used = (total_with_risk / budget * 100) if budget > 0 else None

        schedule, project_duration = compute_cpm(tasks, project_start)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"""<div class="metric-card"><h3>Total Tasks</h3><p>{len(df)}</p></div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""<div class="metric-card"><h3>Total Effort</h3><p>{total_effort:.1f} PM</p></div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""<div class="metric-card"><h3>Cost (incl. {contingency}%)</h3><p>{symbol}{total_with_risk:,.0f}</p></div>""", unsafe_allow_html=True)
        with c4:
            if budget <= 0:
                st.markdown(f"""<div class="metric-card warn"><h3>Budget Remaining</h3><p>No budget set</p></div>""", unsafe_allow_html=True)
            elif remaining < 0:
                st.markdown(f"""<div class="metric-card danger"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>""", unsafe_allow_html=True)
            elif pct_used >= 80:
                st.markdown(f"""<div class="metric-card warn"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""<div class="metric-card good"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>""", unsafe_allow_html=True)

        if budget > 0:
            st.progress(min(pct_used / 100, 1.0), text=f"{pct_used:.1f}% of budget used")

        st.markdown(f"""<div class="info-box">📅 Project schedule: <strong>{project_duration} days</strong>
        ({project_start} → {project_start + timedelta(days=project_duration)}) based on the critical path below.</div>""",
        unsafe_allow_html=True)

        st.divider()

        # ── Alerts ──────────────────────────────────────────────────
        st.subheader("🔔 Risk & Budget Alerts")
        alerts = []
        if budget > 0 and total_with_risk > budget:
            alerts.append(("error", f"Project is **over budget** by {symbol}{abs(remaining):,.0f}."))
        elif budget > 0 and pct_used >= 80:
            alerts.append(("warning", f"Budget is **{pct_used:.0f}% used** — getting close to the limit."))
        elif budget <= 0:
            alerts.append(("info", "No project budget set — add one in the sidebar to track remaining budget."))

        critical_tasks = [s for s in schedule if s["Critical"]]
        if critical_tasks:
            names = ", ".join(t["Task"] for t in critical_tasks)
            alerts.append(("warning", f"**{len(critical_tasks)} task(s) on the critical path** have zero slack — any delay pushes the project end date: {names}."))

        large_tasks = df[df["Cost"] > total_cost * 0.4]
        for _, row in large_tasks.iterrows():
            alerts.append(("warning", f"Task **'{row['Task']}'** accounts for over 40% of total cost — concentrated cost risk."))

        if not alerts:
            st.success("✅ No alerts — project looks healthy.")
        else:
            for level, msg in alerts:
                getattr(st, level)(msg)

        st.divider()

        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Cost per Task")
            fig_task_bar = px.bar(
                df.sort_values("Cost", ascending=True),
                x="Cost", y="Task", orientation="h",
                labels={"Cost": f"Cost ({symbol})", "Task": ""},
                color_discrete_sequence=["#2d6a9f"], text_auto=".0f",
            )
            fig_task_bar.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_task_bar, use_container_width=True, key="dash_task_bar")

        with col_b:
            st.subheader("Budget vs Estimated Cost")
            fig_budget = go.Figure(go.Bar(
                x=["Budget", "Estimated Cost"],
                y=[budget, total_with_risk],
                marker_color=["#2d6a9f", "#c0392b" if budget > 0 and total_with_risk > budget else "#2e8b57"],
                text=[f"{symbol}{budget:,.0f}", f"{symbol}{total_with_risk:,.0f}"],
                textposition="auto",
            ))
            fig_budget.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_budget, use_container_width=True, key="dash_budget_bar")

# ══════════════════════════════════════════════════════════════════
# ADD TASK
# ══════════════════════════════════════════════════════════════════
with tab_add:
    st.subheader("Add a Project Task")
    st.markdown("""
    <div class="info-box">
    Fill in the COCOMO inputs for each task and click Add. Repeat for every task in the project —
    the dashboard, schedule, and Gantt chart rebuild automatically.
    </div>
    """, unsafe_allow_html=True)

    task_name = st.text_input("Task Name", placeholder="e.g. Student Attendance Module")
    predecessors = st.multiselect(
        "Predecessors (tasks that must finish first)",
        options=[t["Task"] for t in tasks],
        help="Used to build the CPM schedule. Leave empty if this task can start immediately."
    )

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        kloc = st.number_input("Estimated Size (KLOC)", min_value=0.1, value=32.0, step=1.0)
        mode = st.selectbox("Project Type", list(COCOMO_MODES.keys()))
    with col2:
        cost_per_pm = st.number_input(f"Cost per Person-Month ({symbol})", min_value=0.0, value=5000.0, step=500.0)

    coef = COCOMO_MODES[mode]
    result = cocomo_estimate(kloc, mode, cost_per_pm)
    st.markdown(f"""
    <div class="formula-box">
    a={coef['a']}, b={coef['b']}, c={coef['c']}, d={coef['d']} ({mode})<br>
    Effort = {coef['a']} × {kloc}^{coef['b']} = <strong>{result['Effort (PM)']} person-months</strong><br>
    Time = {coef['c']} × Effort^{coef['d']} = <strong>{result['Time (months)']} months</strong><br>
    Average Staff ≈ <strong>{result['Avg Staff']} people</strong><br>
    Estimated Cost = <strong>{symbol}{result['Cost']:,.2f}</strong>
    </div>
    """, unsafe_allow_html=True)

    if st.button("➕ Add Task to Project"):
        if not task_name.strip():
            st.error("Please enter a task name.")
        else:
            tasks.append({
                "Task": task_name.strip(),
                "Method": "COCOMO",
                "Predecessors": predecessors,
                "Effort (PM)": result["Effort (PM)"],
                "Duration (days)": result["Duration (days)"],
                "Cost": result["Cost"],
                "Details": f"KLOC={kloc}, Type={mode}, Time={result['Time (months)']}mo, Avg Staff={result['Avg Staff']}",
            })
            st.success(f"✅ '{task_name}' added!")
            st.rerun()

    st.divider()

    if tasks:
        st.subheader("Current Tasks")
        df = pd.DataFrame(tasks)
        display_df = df[["Task", "Method", "Effort (PM)", "Duration (days)", "Cost", "Predecessors", "Details"]].copy()
        display_df["Cost"] = display_df["Cost"].apply(lambda x: f"{symbol}{x:,.2f}")
        display_df["Predecessors"] = display_df["Predecessors"].apply(lambda x: ", ".join(x) if x else "—")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        col_del, _ = st.columns([1, 3])
        with col_del:
            del_idx = st.number_input("Delete task # (1-based)", min_value=1,
                                      max_value=len(tasks), step=1, value=1)
            if st.button("🗑️ Delete Selected Task"):
                removed = tasks.pop(del_idx - 1)
                st.warning(f"Removed: {removed['Task']}")
                st.rerun()

        if st.button("🔄 Clear All Tasks"):
            project["tasks"] = []
            st.rerun()
    else:
        st.info("No tasks added yet.")

# ══════════════════════════════════════════════════════════════════
# COST & EFFORT
# ══════════════════════════════════════════════════════════════════
with tab_costs:
    if not tasks:
        st.info("Add tasks in the '➕ Add Task' tab to see cost & effort details.")
    else:
        df = pd.DataFrame(tasks)
        total_cost = df["Cost"].sum()
        total_effort = df["Effort (PM)"].sum()
        contingency_amt = total_cost * (contingency / 100)
        total_with_risk = total_cost + contingency_amt

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"""<div class="metric-card"><h3>Total Tasks</h3><p>{len(df)}</p></div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""<div class="metric-card"><h3>Total Effort</h3><p>{total_effort:.1f} PM</p></div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""<div class="metric-card"><h3>Base Cost</h3><p>{symbol}{total_cost:,.0f}</p></div>""", unsafe_allow_html=True)
        with c4:
            st.markdown(f"""<div class="metric-card"><h3>Cost incl. {contingency}% Buffer</h3><p>{symbol}{total_with_risk:,.0f}</p></div>""", unsafe_allow_html=True)

        st.divider()

        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Cost per Task")
            fig_bar = px.bar(
                df.sort_values("Cost", ascending=True),
                x="Cost", y="Task", orientation="h",
                labels={"Cost": f"Cost ({symbol})", "Task": ""},
                color_discrete_sequence=["#2d6a9f"], text_auto=".0f",
            )
            fig_bar.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_bar, use_container_width=True, key="costs_task_bar")

        with col_b:
            st.subheader("Effort per Task (Person-Months)")
            fig_effort = px.bar(
                df.sort_values("Effort (PM)", ascending=True),
                x="Effort (PM)", y="Task", orientation="h",
                color_discrete_sequence=["#2d6a9f"], text_auto=".1f",
            )
            fig_effort.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_effort, use_container_width=True, key="costs_effort_bar")

        st.divider()
        st.subheader("Task Detail Table")
        display_df = df[["Task", "Method", "Effort (PM)", "Duration (days)", "Cost", "Details"]].copy()
        display_df["Cost"] = display_df["Cost"].apply(lambda x: f"{symbol}{x:,.2f}")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════════
# SCHEDULE (CPM)
# ══════════════════════════════════════════════════════════════════
with tab_schedule:
    st.subheader("📅 Schedule — Critical Path Method (CPM)")
    if not tasks:
        st.info("Add tasks (with predecessors) in the '➕ Add Task' tab to build the schedule.")
    else:
        schedule, project_duration = compute_cpm(tasks, project_start)
        sched_df = pd.DataFrame(schedule)

        st.markdown(f"""<div class="info-box">Total project duration: <strong>{project_duration} days</strong>
        ({project_start} → {project_start + timedelta(days=project_duration)}). Tasks with <strong>0 slack</strong>
        are on the critical path — any delay to them delays the whole project.</div>""", unsafe_allow_html=True)

        display_cols = ["Task", "Duration (days)", "ES", "EF", "LS", "LF", "Slack", "Critical", "Start Date", "End Date"]
        sched_display = sched_df[display_cols].copy()
        sched_display["Critical"] = sched_display["Critical"].apply(lambda x: "🔴 Critical" if x else "—")

        def highlight_critical(row):
            return ["background-color: #fdecea" if row["Critical"] == "🔴 Critical" else "" for _ in row]

        st.dataframe(sched_display.style.apply(highlight_critical, axis=1), use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════════
# GANTT CHART
# ══════════════════════════════════════════════════════════════════
with tab_gantt:
    st.subheader("📈 Project Timeline — Gantt Chart")
    if not tasks:
        st.info("Add tasks in the '➕ Add Task' tab to see the project timeline.")
    else:
        schedule, project_duration = compute_cpm(tasks, project_start)
        sched_df = pd.DataFrame(schedule)
        sched_df["Status"] = sched_df["Critical"].apply(lambda x: "Critical Path" if x else "Has Slack")

        fig_gantt = px.timeline(
            sched_df, x_start="Start Date", x_end="End Date", y="Task",
            color="Status",
            color_discrete_map={"Critical Path": "#c0392b", "Has Slack": "#2d6a9f"},
            hover_data={"Method": True, "Effort (PM)": True, "Cost": True, "Slack": True},
        )
        fig_gantt.update_yaxes(autorange="reversed")
        fig_gantt.update_layout(
            margin=dict(l=0, r=0, t=20, b=0),
            plot_bgcolor="white", paper_bgcolor="white",
            height=max(300, len(sched_df) * 45),
        )
        st.plotly_chart(fig_gantt, use_container_width=True, key="gantt_chart")

        st.markdown(f"""
        <div class="info-box">
        Project timeline: <strong>{project_start}</strong> → <strong>{project_start + timedelta(days=project_duration)}</strong>
        ({project_duration} days). Red bars are on the <strong>critical path</strong> — they have zero slack and
        directly determine the project end date.
        </div>
        """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════
# SUMMARY & EXPORT
# ══════════════════════════════════════════════════════════════════
with tab_summary:
    if not tasks:
        st.info("Add tasks first to generate a project summary.")
    else:
        df = pd.DataFrame(tasks)
        total_cost = df["Cost"].sum()
        total_effort = df["Effort (PM)"].sum()
        contingency_amt = total_cost * (contingency / 100)
        total_with_risk = total_cost + contingency_amt
        remaining = budget - total_with_risk
        schedule, project_duration = compute_cpm(tasks, project_start)

        st.subheader(f"📄 Project Summary — {project_name}")

        st.markdown(f"""
        | Field | Value |
        |---|---|
        | **Project** | {project_name} |
        | **Total Tasks** | {len(df)} |
        | **Total Effort** | {total_effort:.1f} person-months |
        | **Base Cost Estimate** | {symbol}{total_cost:,.2f} |
        | **Risk Contingency ({contingency}%)** | {symbol}{contingency_amt:,.2f} |
        | **Total Budget Recommendation** | **{symbol}{total_with_risk:,.2f}** |
        | **Project Budget** | {symbol}{budget:,.2f} |
        | **Budget Remaining** | {symbol}{remaining:,.2f} |
        | **Project Duration (CPM)** | {project_duration} days |
        | **Project Dates** | {project_start} → {project_start + timedelta(days=project_duration)} |
        """)

        st.divider()
        st.subheader("📥 Export Data")

        sched_df = pd.DataFrame(schedule)
        export_df = sched_df[["Task", "Method", "Effort (PM)", "Duration (days)", "Cost",
                               "Predecessors", "ES", "EF", "LS", "LF", "Slack", "Critical",
                               "Start Date", "End Date", "Details"]].copy()
        export_df["Predecessors"] = export_df["Predecessors"].apply(lambda x: ", ".join(x) if x else "")

        summary_row = pd.DataFrame([{
            "Task": "TOTAL", "Method": "", "Effort (PM)": round(total_effort, 2),
            "Duration (days)": project_duration, "Cost": round(total_cost, 2),
            "Predecessors": "", "ES": "", "EF": "", "LS": "", "LF": "", "Slack": "", "Critical": "",
            "Start Date": "", "End Date": "", "Details": "",
        }])
        total_row = pd.DataFrame([{
            "Task": "TOTAL INCL. CONTINGENCY", "Method": "", "Effort (PM)": "",
            "Duration (days)": "", "Cost": round(total_with_risk, 2),
            "Predecessors": "", "ES": "", "EF": "", "LS": "", "LF": "", "Slack": "", "Critical": "",
            "Start Date": "", "End Date": "", "Details": "",
        }])
        full_export = pd.concat([export_df, summary_row, total_row], ignore_index=True)

        csv = full_export.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv,
            file_name=f"{project_name.replace(' ', '_')}_cost_estimate.csv",
            mime="text/csv",
        )

        st.dataframe(full_export, use_container_width=True, hide_index=True)
