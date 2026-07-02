import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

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
    .metric-card.warn   { border-left-color: #d4a017; background: #fff8e1; }
    .metric-card.warn p { color: #9c6f00; }
    .metric-card.good   { border-left-color: #2e8b57; background: #eafaf1; }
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
    <p>COCOMO-based automated cost estimation for software projects</p>
</div>
""", unsafe_allow_html=True)

# ─── COCOMO constants ──────────────────────────────────────────────────────────
COCOMO_MODES = {
    "Organic":       {"a": 2.4, "b": 1.05, "c": 2.5, "d": 0.38},
    "Semi-detached": {"a": 3.0, "b": 1.12, "c": 2.5, "d": 0.35},
    "Embedded":      {"a": 3.6, "b": 1.20, "c": 2.5, "d": 0.32},
}

# ─── COCOMO helper ─────────────────────────────────────────────────────────────
def cocomo_estimate(kloc, mode, cost_per_pm):
    coef = COCOMO_MODES[mode]
    effort      = coef["a"] * (kloc ** coef["b"])
    time_months = coef["c"] * (effort ** coef["d"])
    avg_staff   = effort / time_months if time_months > 0 else 0
    cost        = effort * cost_per_pm
    return {
        "Effort (PM)":    round(effort, 2),
        "Time (months)":  round(time_months, 2),
        "Avg Staff":      round(avg_staff, 2),
        "Cost":           round(cost, 2),
    }

# ─── Multi-project session state ───────────────────────────────────────────────
def new_project():
    return {"tasks": [], "currency": "£ GBP", "contingency": 15, "budget": 0.0}

if "projects" not in st.session_state:
    st.session_state.projects = {"New Project": new_project()}
if "current_project" not in st.session_state:
    st.session_state.current_project = "New Project"

# ─── Sidebar ───────────────────────────────────────────────────────────────────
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
        new_name = st.text_input("Project Name", key="new_project_name")
        if st.button("Create Project"):
            if not new_name.strip():
                st.error("Enter a project name.")
            elif new_name.strip() in st.session_state.projects:
                st.error("Name already exists.")
            else:
                st.session_state.projects[new_name.strip()] = new_project()
                st.session_state.current_project = new_name.strip()
                st.success(f"'{new_name.strip()}' created!")
                st.rerun()

    if len(st.session_state.projects) > 1:
        if st.button("🗑️ Delete Active Project"):
            del st.session_state.projects[current]
            st.session_state.current_project = list(st.session_state.projects.keys())[0]
            st.rerun()

    st.divider()
    st.header("⚙️ Project Settings")

    project      = st.session_state.projects[st.session_state.current_project]
    project_name = st.session_state.current_project

    currency = st.selectbox("Currency", ["£ GBP", "$ USD", "€ EUR"],
                             index=["£ GBP", "$ USD", "€ EUR"].index(project["currency"]))
    project["currency"] = currency
    symbol = currency.split()[0]

    budget = st.number_input(f"Project Budget ({symbol})", min_value=0.0,
                              value=float(project["budget"]), step=1000.0)
    project["budget"] = budget

    contingency = st.slider("Contingency / Risk Buffer (%)",
                             min_value=0, max_value=50, value=project["contingency"], step=5,
                             help="Industry standard: 10–20%.")
    project["contingency"] = contingency

    st.divider()
    st.subheader("📋 COCOMO Coefficients")
    st.markdown("""
    | Type | a | b | c | d |
    |---|---|---|---|---|
    | Organic | 2.4 | 1.05 | 2.5 | 0.38 |
    | Semi-detached | 3.0 | 1.12 | 2.5 | 0.35 |
    | Embedded | 3.6 | 1.20 | 2.5 | 0.32 |

    *Effort = a × KLOC^b (person-months)*
    *Time = c × Effort^d (months)*
    """)

tasks = project["tasks"]

# ─── Tabs ──────────────────────────────────────────────────────────────────────
tab_dash, tab_add, tab_costs, tab_summary = st.tabs(
    ["🏠 Dashboard", "➕ Add Task", "📊 Cost Breakdown", "📄 Summary & Export"]
)

# ══════════════════════════════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════════════════════════════
with tab_dash:
    st.subheader(f"Overview — {project_name}")

    if not tasks:
        st.info("No tasks yet. Add tasks in the '➕ Add Task' tab to populate the dashboard.")
    else:
        df = pd.DataFrame(tasks)
        total_cost       = df["Cost"].sum()
        total_effort     = df["Effort (PM)"].sum()
        contingency_amt  = total_cost * (contingency / 100)
        total_with_risk  = total_cost + contingency_amt
        remaining        = budget - total_with_risk
        pct_used         = (total_with_risk / budget * 100) if budget > 0 else None

        # ── KPI cards ────────────────────────────────────────────
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><h3>Total Tasks</h3><p>{len(df)}</p></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><h3>Total Effort</h3><p>{total_effort:.1f} PM</p></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><h3>Estimated Cost (incl. {contingency}%)</h3><p>{symbol}{total_with_risk:,.0f}</p></div>', unsafe_allow_html=True)
        with c4:
            if budget <= 0:
                st.markdown(f'<div class="metric-card warn"><h3>Budget Remaining</h3><p>No budget set</p></div>', unsafe_allow_html=True)
            elif remaining < 0:
                st.markdown(f'<div class="metric-card danger"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>', unsafe_allow_html=True)
            elif pct_used >= 80:
                st.markdown(f'<div class="metric-card warn"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="metric-card good"><h3>Budget Remaining</h3><p>{symbol}{remaining:,.0f}</p></div>', unsafe_allow_html=True)

        if budget > 0:
            st.progress(min(pct_used / 100, 1.0), text=f"{pct_used:.1f}% of budget used")

        st.divider()

        # ── Alerts ───────────────────────────────────────────────
        st.subheader("🔔 Risk & Budget Alerts")
        alerts = []

        if budget > 0 and total_with_risk > budget:
            alerts.append(("error", f"Project is **over budget** by {symbol}{abs(remaining):,.2f}."))
        elif budget > 0 and pct_used >= 80:
            alerts.append(("warning", f"Budget is **{pct_used:.0f}% used** — approaching the limit."))
        elif budget <= 0:
            alerts.append(("info", "No project budget set — add one in the sidebar to track remaining budget."))

        large_tasks = df[df["Cost"] > total_cost * 0.4]
        for _, row in large_tasks.iterrows():
            alerts.append(("warning", f"Task **'{row['Task']}'** accounts for over 40% of total cost — concentrated cost risk."))

        high_effort = df[df["Effort (PM)"] > 50]
        for _, row in high_effort.iterrows():
            alerts.append(("warning", f"Task **'{row['Task']}'** requires {row['Effort (PM)']} person-months — consider breaking it into sub-tasks."))

        if not alerts:
            st.success("✅ No alerts — project looks healthy.")
        else:
            for level, msg in alerts:
                getattr(st, level)(msg)

        st.divider()

        # ── Charts ───────────────────────────────────────────────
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
            st.plotly_chart(fig_bar, use_container_width=True, key="dash_cost_bar")

        with col_b:
            st.subheader("Budget vs Estimated Cost")
            fig_budget = go.Figure(go.Bar(
                x=["Project Budget", "Estimated Cost"],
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
    Enter a task name, estimated size in KLOC, project type, and cost per person-month.
    COCOMO calculates effort, schedule, and cost automatically.
    </div>
    """, unsafe_allow_html=True)

    task_name = st.text_input("Task Name", placeholder="e.g. Backend Development")

    col1, col2 = st.columns(2)
    with col1:
        kloc         = st.number_input("Estimated Size (KLOC)", min_value=0.1, value=5.0, step=0.5)
        mode         = st.selectbox("Project Type", list(COCOMO_MODES.keys()))
    with col2:
        cost_per_pm  = st.number_input(f"Cost per Person-Month ({symbol})", min_value=0.0, value=5000.0, step=500.0)

    coef   = COCOMO_MODES[mode]
    result = cocomo_estimate(kloc, mode, cost_per_pm)

    st.markdown(f"""
    <div class="formula-box">
    a={coef['a']}, b={coef['b']}, c={coef['c']}, d={coef['d']} &nbsp;|&nbsp; {mode}<br>
    Effort &nbsp;= {coef['a']} × {kloc}^{coef['b']} = <strong>{result['Effort (PM)']} person-months</strong><br>
    Time &nbsp;&nbsp;&nbsp;= {coef['c']} × Effort^{coef['d']} = <strong>{result['Time (months)']} months</strong><br>
    Avg Staff ≈ <strong>{result['Avg Staff']} people</strong><br>
    Estimated Cost = <strong>{symbol}{result['Cost']:,.2f}</strong>
    </div>
    """, unsafe_allow_html=True)

    if st.button("➕ Add Task to Project"):
        if not task_name.strip():
            st.error("Please enter a task name.")
        else:
            tasks.append({
                "Task":          task_name.strip(),
                "Project Type":  mode,
                "KLOC":          kloc,
                "Cost/PM":       cost_per_pm,
                "Effort (PM)":   result["Effort (PM)"],
                "Time (months)": result["Time (months)"],
                "Avg Staff":     result["Avg Staff"],
                "Cost":          result["Cost"],
            })
            st.success(f"✅ '{task_name.strip()}' added!")
            st.rerun()

    st.divider()

    if tasks:
        st.subheader("Current Task List")
        df = pd.DataFrame(tasks)
        display_df = df.copy()
        display_df["Cost"]    = display_df["Cost"].apply(lambda x: f"{symbol}{x:,.2f}")
        display_df["Cost/PM"] = display_df["Cost/PM"].apply(lambda x: f"{symbol}{x:,.0f}")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        col_del, _ = st.columns([1, 3])
        with col_del:
            del_idx = st.number_input("Delete task # (1-based)", min_value=1,
                                      max_value=len(tasks), step=1, value=1)
            if st.button("🗑️ Delete Task"):
                removed = tasks.pop(del_idx - 1)
                st.warning(f"Removed: {removed['Task']}")
                st.rerun()

        if st.button("🔄 Clear All Tasks"):
            project["tasks"] = []
            st.rerun()
    else:
        st.info("No tasks added yet.")

# ══════════════════════════════════════════════════════════════════
# COST BREAKDOWN
# ══════════════════════════════════════════════════════════════════
with tab_costs:
    if not tasks:
        st.info("Add tasks in the '➕ Add Task' tab to see the cost breakdown.")
    else:
        df = pd.DataFrame(tasks)
        total_cost      = df["Cost"].sum()
        total_effort    = df["Effort (PM)"].sum()
        contingency_amt = total_cost * (contingency / 100)
        total_with_risk = total_cost + contingency_amt

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><h3>Total Tasks</h3><p>{len(df)}</p></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><h3>Total Effort</h3><p>{total_effort:.1f} PM</p></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><h3>Base Cost</h3><p>{symbol}{total_cost:,.0f}</p></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><h3>Cost incl. {contingency}% Contingency</h3><p>{symbol}{total_with_risk:,.0f}</p></div>', unsafe_allow_html=True)

        st.divider()

        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Cost per Task")
            fig_cost = px.bar(
                df.sort_values("Cost", ascending=True),
                x="Cost", y="Task", orientation="h",
                color="Project Type",
                labels={"Cost": f"Cost ({symbol})", "Task": ""},
                color_discrete_sequence=px.colors.qualitative.Set2, text_auto=".0f",
            )
            fig_cost.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_cost, use_container_width=True, key="costs_task_bar")

        with col_b:
            st.subheader("Effort per Task (Person-Months)")
            fig_effort = px.bar(
                df.sort_values("Effort (PM)", ascending=True),
                x="Effort (PM)", y="Task", orientation="h",
                color="Project Type",
                color_discrete_sequence=px.colors.qualitative.Set2, text_auto=".1f",
            )
            fig_effort.update_layout(margin=dict(l=0, r=0, t=20, b=0), plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig_effort, use_container_width=True, key="costs_effort_bar")

        st.divider()
        st.subheader("Cost by Project Type")
        col_c, col_d = st.columns(2)
        with col_c:
            type_summary = df.groupby("Project Type")["Cost"].sum().reset_index()
            fig_pie = px.pie(type_summary, values="Cost", names="Project Type",
                              color_discrete_sequence=px.colors.qualitative.Set2, hole=0.4)
            fig_pie.update_traces(textinfo="percent+label")
            fig_pie.update_layout(margin=dict(l=0, r=0, t=20, b=0), paper_bgcolor="white")
            st.plotly_chart(fig_pie, use_container_width=True, key="costs_type_pie")

        with col_d:
            st.subheader("Full Cost Table")
            display_df = df[["Task", "Project Type", "KLOC", "Effort (PM)", "Time (months)", "Avg Staff", "Cost"]].copy()
            display_df["Cost"] = display_df["Cost"].apply(lambda x: f"{symbol}{x:,.2f}")
            st.dataframe(display_df, use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════════
# SUMMARY & EXPORT
# ══════════════════════════════════════════════════════════════════
with tab_summary:
    if not tasks:
        st.info("Add tasks first to generate a summary.")
    else:
        df = pd.DataFrame(tasks)
        total_cost      = df["Cost"].sum()
        total_effort    = df["Effort (PM)"].sum()
        contingency_amt = total_cost * (contingency / 100)
        total_with_risk = total_cost + contingency_amt
        remaining       = budget - total_with_risk

        st.subheader(f"📄 Project Summary — {project_name}")

        st.markdown(f"""
        | Field | Value |
        |---|---|
        | **Project** | {project_name} |
        | **Total Tasks** | {len(df)} |
        | **Total Effort** | {total_effort:.2f} person-months |
        | **Base Cost Estimate** | {symbol}{total_cost:,.2f} |
        | **Risk Contingency ({contingency}%)** | {symbol}{contingency_amt:,.2f} |
        | **Total Budget Recommendation** | **{symbol}{total_with_risk:,.2f}** |
        | **Project Budget** | {symbol}{budget:,.2f} |
        | **Budget Remaining** | {symbol}{remaining:,.2f} |
        """)

        st.divider()
        st.subheader("📥 Export")

        export_df = df[["Task", "Project Type", "KLOC", "Cost/PM",
                         "Effort (PM)", "Time (months)", "Avg Staff", "Cost"]].copy()

        nan = float("nan")
        totals = pd.DataFrame([{
            "Task": "TOTAL", "Project Type": "", "KLOC": round(df["KLOC"].sum(), 1),
            "Cost/PM": nan, "Effort (PM)": round(total_effort, 2),
            "Time (months)": nan, "Avg Staff": nan,
            "Cost": round(total_cost, 2),
        }])
        contingency_row = pd.DataFrame([{
            "Task": f"Contingency ({contingency}%)", "Project Type": "", "KLOC": nan,
            "Cost/PM": nan, "Effort (PM)": nan, "Time (months)": nan, "Avg Staff": nan,
            "Cost": round(contingency_amt, 2),
        }])
        total_row = pd.DataFrame([{
            "Task": "TOTAL INCL. CONTINGENCY", "Project Type": "", "KLOC": nan,
            "Cost/PM": nan, "Effort (PM)": nan, "Time (months)": nan, "Avg Staff": nan,
            "Cost": round(total_with_risk, 2),
        }])
        full_export = pd.concat([export_df, totals, contingency_row, total_row], ignore_index=True)

        csv = full_export.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download CSV",
            data=csv,
            file_name=f"{project_name.replace(' ', '_')}_cost_estimate.csv",
            mime="text/csv",
        )

        st.dataframe(full_export, use_container_width=True, hide_index=True)
