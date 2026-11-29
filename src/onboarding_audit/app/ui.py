"""Streamlit frontend for the onboarding-audit decision reliability console."""

from __future__ import annotations

import html
import json
from datetime import datetime
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .client import ApiClient, ApiError
from .config import api_url, demo_mode
from .demo import DemoClient

PAGES = ["Overview", "New evaluation", "Run history", "Run detail", "System"]

STATUS_ICON = {
    "strong": "✅",
    "moderate": "⚠️",
    "weak": "❌",
    "fragile": "❌",
    "unknown": "❓",
    "not available": "❓",
}


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def _fmt_dt(value: str | None) -> str:
    if not value:
        return "—"
    try:
        return (
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            .astimezone()
            .strftime("%Y-%m-%d %H:%M")
        )
    except ValueError:
        return value


def _fmt_duration(ms: int | None) -> str:
    if ms is None:
        return "—"
    if ms < 60_000:
        return f"{ms / 1000:.2f} s"
    return f"{ms / 60_000:.1f} min"


def _fmt_hash(value: str | None) -> str:
    if not value:
        return "—"
    return f"{value[:10]}…{value[-6:]}" if len(value) > 20 else value


def _as_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _fmt_num(value: Any, digits: int = 4) -> str:
    number = _as_float(value)
    if number is None:
        return "—" if value is None else str(value)
    return f"{number:,.{digits}f}"


def _fmt_pct(value: Any, digits: int = 1) -> str:
    if value is None:
        return "—"
    try:
        return f"{100 * float(value):.{digits}f}%"
    except (TypeError, ValueError):
        return str(value)


def _status_pill(status: str) -> str:
    safe = _esc(status.replace("_", " "))
    cls = {
        "completed": "ok",
        "running": "run",
        "queued": "queued",
        "failed": "bad",
    }.get(status, "queued")
    return f'<span class="oa-pill oa-{cls}">{safe}</span>'


def _hero(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="oa-hero">
          <div class="oa-kicker">DECISION RELIABILITY CONSOLE</div>
          <h1>{_esc(title)}</h1>
          <p>{_esc(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _make_client(url: str):
    if demo_mode():
        return DemoClient()
    return ApiClient(url)


def _clear_caches() -> None:
    _health_cached.clear()
    _stats_cached.clear()
    _runs_cached.clear()
    _configs_cached.clear()


def _client():
    return _make_client(st.session_state.get("api_url", api_url()))


@st.cache_data(ttl=5, show_spinner=False)
def _health_cached(url: str) -> dict:
    try:
        return ApiClient(url).health()
    except ApiError as exc:
        return {"status": "down", "error": str(exc)}


def _health(url: str) -> dict:
    if demo_mode():
        return DemoClient().health()
    return _health_cached(url)


@st.cache_data(ttl=5, show_spinner=False)
def _stats_cached(url: str) -> dict:
    return ApiClient(url).stats()


def _stats(url: str) -> dict:
    if demo_mode():
        return DemoClient().stats()
    return _stats_cached(url)


@st.cache_data(ttl=5, show_spinner=False)
def _runs_cached(url: str, limit: int) -> list[dict]:
    return ApiClient(url).list_runs(limit)


def _runs(url: str, limit: int) -> list[dict]:
    if demo_mode():
        return DemoClient().list_runs(limit)
    return _runs_cached(url, limit)


@st.cache_data(ttl=30, show_spinner=False)
def _configs_cached(url: str) -> list[str]:
    return ApiClient(url).configs()


def _configs(url: str) -> list[str]:
    if demo_mode():
        return DemoClient().configs()
    return _configs_cached(url)


def _nav_changed() -> None:
    st.session_state.page = st.session_state.nav


def _go(page: str) -> None:
    st.session_state.page = page
    st.session_state.pop("pending_run", None)
    if (
        page == "Run detail"
        and st.session_state.get("run_id")
        and st.query_params.get("run") != st.session_state.run_id
    ):
        st.query_params["run"] = st.session_state.run_id
    elif page != "Run detail" and st.query_params.get("run"):
        st.query_params.pop("run", None)
    st.rerun()


def _sidebar() -> str:
    st.sidebar.markdown(
        '<div class="oa-brand">onboarding<span>audit</span></div>',
        unsafe_allow_html=True,
    )
    st.sidebar.caption("Selective-label policy evaluation")
    demo = demo_mode()
    if demo:
        st.session_state.api_url = "demo"
        st.sidebar.caption("Cloud demo \u00b7 in-process")
    else:
        if "api_url" not in st.session_state:
            st.session_state.api_url = api_url()
        current_url = st.session_state.api_url
        new_url = st.sidebar.text_input(
            "API URL",
            value=current_url,
            help="FastAPI backend. Start it with uvicorn on this URL.",
        ).rstrip("/")
        if new_url and new_url != current_url:
            st.session_state.api_url = new_url
            st.cache_data.clear()
            st.rerun()

    health = _health(st.session_state.api_url)
    if health.get("status") == "ok":
        st.sidebar.success("Demo ready" if demo else "API connected")
        if demo:
            st.sidebar.caption("Session-only runs \u00b7 no database")
        else:
            schema = "schema ready" if health.get("schema") else "schema missing"
            version = health.get("schema_version")
            st.sidebar.caption(
                f"PostgreSQL \u00b7 {schema}"
                + (f" \u00b7 {version}" if version else "")
            )
    else:
        st.sidebar.error("API unavailable")
        st.sidebar.caption(str(health.get("error", "start the backend"))[:220])

    if "page" not in st.session_state:
        st.session_state.page = "Overview"
    if "nav" not in st.session_state or st.session_state.nav != st.session_state.page:
        st.session_state.nav = st.session_state.page
    page = st.sidebar.radio("Workspace", PAGES, key="nav", on_change=_nav_changed)
    st.session_state.page = page
    if page != "Run detail" and st.query_params.get("run"):
        st.query_params.pop("run", None)
    st.sidebar.divider()
    st.sidebar.markdown(
        """
        <div class="oa-side-note">
          Research decision support. Not a credit decision system. Demo data are
          synthetic; BAF data are CC BY-NC-SA 4.0 and non-commercial.
        </div>
        """,
        unsafe_allow_html=True,
    )
    return page


def _load_css() -> None:
    st.markdown(
        """
        <style>
        :root { --oa-ink:#0b1f3a; --oa-teal:#0e7c66; --oa-muted:#5b6b7c; }
        .oa-hero {
            background: linear-gradient(120deg,#0b1f3a 0%,#123b5c 60%,#0e7c66 100%);
            color:#fff; padding:1.4rem 1.6rem; border-radius:14px; margin-bottom:1rem;
        }
        .oa-hero h1 { color:#fff; margin:.15rem 0 .25rem 0; font-size:1.75rem; letter-spacing:-.02em; }
        .oa-hero p { color:#d8e6ee; margin:0; max-width:62rem; }
        .oa-kicker { color:#8fd8c8; font-size:.72rem; letter-spacing:.16em; font-weight:700; }
        .oa-brand { font-size:1.45rem; font-weight:800; color:var(--oa-ink); letter-spacing:-.03em; }
        .oa-brand span { color:var(--oa-teal); }
        .oa-pill { display:inline-block; padding:.12rem .55rem; border-radius:999px; font-size:.76rem; font-weight:700; }
        .oa-ok { background:#dcfce7; color:#166534; }
        .oa-run { background:#dbeafe; color:#1d4ed8; }
        .oa-queued { background:#f1f5f9; color:#475569; }
        .oa-bad { background:#fee2e2; color:#991b1b; }
        .oa-side-note { color:var(--oa-muted); font-size:.78rem; line-height:1.45; }
        .oa-muted { color:var(--oa-muted); font-size:.86rem; }
        div[data-testid="stMetric"] { border:1px solid #e2e8f0; border-radius:10px; padding:.55rem .75rem; }
        .stTabs [data-baseweb="tab-list"] { gap:1rem; }
        @media (max-width: 1100px) {
          div[data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
          div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            flex: 1 1 10rem !important;
            min-width: 10rem !important;
          }
          div[data-testid="stHorizontalBlock"]:has(
            > div[data-testid="stColumn"]:nth-child(2):last-child
          ) > div[data-testid="stColumn"] {
            flex: 1 1 100% !important;
          }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _run_frame(runs: list[dict]) -> pd.DataFrame:
    rows = []
    for run in runs:
        rows.append(
            {
                "created": _fmt_dt(run.get("created_at")),
                "run": run.get("id", "")[:8],
                "status": run.get("status"),
                "source": run.get("source"),
                "decision": run.get("decision") or "—",
                "grade": (run.get("grade") or "—").split(" — ")[0],
                "rows": run.get("n_rows"),
                "duration": _fmt_duration(run.get("duration_ms")),
            }
        )
    return pd.DataFrame(rows)


def _select_run(runs: list[dict], key: str) -> None:
    if not runs:
        return
    frame = _run_frame(runs)
    event = st.dataframe(
        frame[["created", "run", "status", "decision", "grade"]],
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        key=key,
    )
    selected_rows = event.selection.rows if event and event.selection else []
    if selected_rows:
        selected = runs[selected_rows[0]]
        st.session_state["pending_run"] = selected["id"]
    pending = st.session_state.get("pending_run")
    if pending and st.button("Open selected run", type="primary"):
        st.session_state.run_id = pending
        st.session_state.pop("pending_run", None)
        _go("Run detail")


def _overview() -> None:
    _hero(
        "Reliable decisions, not confident errors",
        "Evaluate an account-opening fraud policy against selective and delayed "
        "labels, then see whether the decision survives the uncertainty the log "
        "cannot eliminate.",
    )
    url = st.session_state.api_url
    try:
        stats = _stats(url)
        runs = _runs(url, 8)
    except ApiError as exc:
        st.error(str(exc))
        return

    cols = st.columns(4)
    cols[0].metric("Total runs", stats.get("total", 0))
    by_status = stats.get("by_status", {})
    cols[1].metric("Completed", by_status.get("completed", 0))
    cols[2].metric("Failed", by_status.get("failed", 0))
    cols[3].metric("Avg time", _fmt_duration(stats.get("avg_duration_ms")))

    left, right = st.columns([1.1, 1])
    with left:
        st.subheader("Run an evaluation")
        store = (
            "keeps it only in this browser session"
            if demo_mode()
            else "persists the full result in PostgreSQL"
        )
        st.write(
            "Upload a decision log and a candidate score file. The engine runs "
            f"the committed report pipeline, {store}, and returns a "
            "decision-reliability profile."
        )
        c1, c2 = st.columns(2)
        if c1.button("New run", type="primary", width="stretch"):
            _go("New evaluation")
        if c2.button(
            "Run demo", width="stretch", help="Run the committed synthetic case study"
        ):
            try:
                run = _client().create_demo()
            except ApiError as exc:
                st.error(str(exc))
            else:
                st.session_state.run_id = run["id"]
                _clear_caches()
                st.toast("Demo evaluation queued")
                _go("Run detail")
        st.caption(
            "The demo uses the committed synthetic case study and is safe to run "
            "without customer data."
        )
    with right:
        st.subheader("Recent activity")
        if runs:
            st.dataframe(
                _run_frame(runs)[["created", "run", "status", "decision"]],
                hide_index=True,
                width="stretch",
            )
            if st.button("View run history", width="stretch"):
                _go("Run history")
        else:
            st.info("No runs yet. Start with the synthetic demo.")

    st.divider()
    st.subheader("What the profile checks")
    dims = [
        ("Identification", "Is the target identified under the observation design?"),
        ("Statistical stability", "Does the decision survive a paired bootstrap?"),
        ("Calibration", "Are outcomes and propensities calibrated?"),
        ("Cost stress", "Does the decision hold across cost assumptions?"),
        ("Reject margin", "Is the decision robust to unobserved rejects?"),
        ("Operational readiness", "Are labels, ESS, and gates adequate?"),
    ]
    for i in range(0, len(dims), 3):
        cols = st.columns(3)
        for col, (name, desc) in zip(cols, dims[i : i + 3]):
            with col.container(border=True):
                st.markdown(f"**{name}**")
                st.caption(desc)


def _new_evaluation() -> None:
    _hero(
        "New evaluation",
        "A decision log plus a candidate score file. The candidate may supply an "
        "action directly or a score in [0, 1]; the pipeline applies the configured "
        "cost matrix and review capacity.",
    )
    url = st.session_state.api_url
    try:
        configs = _configs(url)
    except ApiError as exc:
        st.error(str(exc))
        return

    with st.form("new_evaluation"):
        c1, c2 = st.columns(2)
        file_types = ["csv"] if demo_mode() else ["csv", "parquet"]
        log = c1.file_uploader("Decision log", type=file_types)
        candidate = c2.file_uploader("Candidate scores", type=file_types)
        default_config = (
            configs.index("case_study.yaml") if "case_study.yaml" in configs else 0
        )
        config_name = st.selectbox("Cost configuration", configs, index=default_config)
        c3, c4, c5 = st.columns(3)
        capacity = c3.number_input(
            "Review capacity",
            min_value=0.001,
            max_value=1.0,
            value=0.05,
            step=0.01,
            format="%.3f",
            help="Share of applications the policy may send to review.",
        )
        observation_assumption = c4.selectbox(
            "Observation assumption",
            ["action", "outcome", "unknown"],
            help=(
                "action: observation depends on action only; outcome: also on the "
                "outcome; unknown: conservative bound."
            ),
        )
        propensity_model = c5.selectbox(
            "Propensity model",
            ["action", "covariate"],
            help="Use the logged propensity/audit design, or estimate from covariates.",
        )
        reliability_boot = st.slider(
            "Reliability bootstrap replications",
            min_value=20,
            max_value=1000,
            value=100,
            step=20,
            help="Paired bootstrap of DR influence terms. More reps cost more time.",
        )
        submitted = st.form_submit_button("Run evaluation", type="primary")

    if submitted:
        if log is None or candidate is None:
            st.error("Both files are required.")
            return
        try:
            run = _client().create_run(
                log=log,
                candidate=candidate,
                config_name=config_name,
                capacity=float(capacity),
                observation_assumption=observation_assumption,
                propensity_model=propensity_model,
                reliability_boot=int(reliability_boot),
            )
        except ApiError as exc:
            st.error(str(exc))
        else:
            st.session_state.run_id = run["id"]
            _clear_caches()
            st.toast("Evaluation queued")
            _go("Run detail")

    with st.expander("File requirements"):
        st.markdown(
            """
            **Decision log** — required: `application_id`, `decision_time`, `action`,
            `score`, `amount`. Recommended: `label`, `label_time`, `label_source`,
            `propensity`, `audit_flag`, and pre-decision features. Labels are
            selective; approved-only labels are expected in production.

            **Candidate scores** — required: `application_id` plus either `action`
            (`approve` / `review` / `reject`) or `score` in `[0, 1]`. Every log
            `application_id` must appear exactly once.

            Files are stored under a per-run artifact directory, hashed with
            SHA-256, and never committed. The default upload limit is 200 MB.
            """
        )
        st.code(
            "application_id,decision_time,action,score,amount,label,label_time,"
            "label_source,propensity,audit_flag\n"
            "APP-0001,2026-01-01T00:00:00Z,approve,0.12,840.00,0,"
            "2026-02-01T00:00:00Z,post_approval_report,0.31,0",
            language="csv",
        )


def _run_history() -> None:
    _hero(
        "Run history",
        "Every evaluation is persisted with its inputs, parameters, decision, "
        "profile, memo, and audit events.",
    )
    url = st.session_state.api_url
    try:
        runs = _runs(url, 100)
    except ApiError as exc:
        st.error(str(exc))
        return
    if not runs:
        st.info("No runs yet.")
        if st.button("Run synthetic demo", type="primary"):
            try:
                run = _client().create_demo()
            except ApiError as exc:
                st.error(str(exc))
            else:
                st.session_state.run_id = run["id"]
                _go("Run detail")
        return

    c1, c2 = st.columns([1, 1])
    statuses = sorted({r.get("status") for r in runs if r.get("status")})
    chosen = c1.multiselect("Status", statuses, default=statuses)
    sources = sorted({r.get("source") for r in runs if r.get("source")})
    source = c2.multiselect("Source", sources, default=sources)
    filtered = [
        r for r in runs if r.get("status") in chosen and r.get("source") in source
    ]
    st.caption(f"{len(filtered)} of {len(runs)} runs")
    _select_run(filtered, "history")
    if st.button("Refresh"):
        _clear_caches()
        st.rerun()


def _decision_banner(run: dict) -> None:
    comparison = run.get("comparison") or {}
    decision = run.get("decision") or comparison.get("decision") or "not identified"
    grade = run.get("grade") or "not available"
    candidate = comparison.get("candidate_value")
    incumbent = comparison.get("incumbent_value")
    difference = comparison.get("difference")
    ci_low = comparison.get("difference_ci_low")
    ci_high = comparison.get("difference_ci_high")
    p_better = comparison.get("p_candidate_better")

    if "candidate" in decision:
        st.success(f"**Decision: {decision}.** {grade}")
    elif "incumbent" in decision:
        st.warning(f"**Decision: {decision}.** {grade}")
    else:
        st.info(f"**Decision: {decision}.** {grade}")

    cols = st.columns(4)
    cols[0].metric(
        "Candidate", _fmt_num(candidate, 3), help="Expected cost. Lower is better."
    )
    cols[1].metric(
        "Incumbent", _fmt_num(incumbent, 3), help="Expected cost. Lower is better."
    )
    cols[2].metric(
        "Difference",
        _fmt_num(difference, 3),
        help="Candidate minus incumbent. Negative means the candidate is cheaper.",
    )
    cols[3].metric(
        "P(better)",
        _fmt_pct(p_better),
        help="Estimated probability that the candidate has lower expected cost.",
    )
    st.caption(
        f"95% difference interval: [{_fmt_num(ci_low)}, {_fmt_num(ci_high)}]. "
        "A confident A/B release is not a certification."
    )


def _difference_chart(run: dict) -> None:
    comparison = run.get("comparison") or {}
    difference = _as_float(comparison.get("difference"))
    low = _as_float(comparison.get("difference_ci_low"))
    high = _as_float(comparison.get("difference_ci_high"))
    if difference is None:
        return
    error_x = None
    if low is not None and high is not None:
        error_x = {
            "type": "data",
            "symmetric": False,
            "array": [high - difference],
            "arrayminus": [difference - low],
            "color": "#0e7c66",
        }
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[difference],
            y=["Candidate − incumbent"],
            mode="markers",
            marker={"size": 12, "color": "#0e7c66"},
            error_x=error_x,
            hovertemplate="Difference %{x:.4f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color="#94a3b8")
    fig.update_layout(
        height=220,
        margin={"l": 10, "r": 10, "t": 20, "b": 10},
        xaxis_title="Expected cost difference (negative = candidate cheaper)",
        yaxis_showticklabels=False,
        showlegend=False,
    )
    st.plotly_chart(fig, width="stretch")


def _reliability_table(run: dict) -> None:
    reliability = run.get("reliability") or {}
    profile = reliability.get("profile") or {}
    dimensions = profile.get("dimensions") or {}
    if not dimensions:
        st.info("No reliability profile in this result.")
        return
    for name, item in dimensions.items():
        if not isinstance(item, dict):
            continue
        status = str(item.get("status", "unknown"))
        label = name.replace("_", " ").title()
        left, right = st.columns([1, 2.6])
        left.markdown(f"**{label}**  \n{STATUS_ICON.get(status, '❓')} {status}")
        right.write(item.get("evidence", ""))
    reasons = profile.get("reasons") or []
    if reasons:
        st.markdown("**Why this grade**")
        for reason in reasons:
            st.markdown(f"- {reason}")


def _cost_stress(run: dict) -> None:
    reliability = run.get("reliability") or {}
    stress = reliability.get("cost_stress") or {}
    cells = stress.get("cells") or []
    if not cells:
        return
    frame = pd.DataFrame(cells)
    if not {"false_reject_multiplier", "review_multiplier", "difference"}.issubset(
        frame.columns
    ):
        return
    pivot = frame.pivot_table(
        index="false_reject_multiplier",
        columns="review_multiplier",
        values="difference",
        aggfunc="first",
    )
    text = frame.pivot_table(
        index="false_reject_multiplier",
        columns="review_multiplier",
        values="decision",
        aggfunc="first",
    )
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=[str(c) for c in pivot.columns],
            y=[str(i) for i in pivot.index],
            text=text.values,
            texttemplate="%{text}",
            colorscale="RdBu",
            zmid=0,
            colorbar={"title": "difference"},
            hovertemplate="false-reject ×%{y}<br>review ×%{x}<br>%{z:.4f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=320,
        margin={"l": 10, "r": 10, "t": 30, "b": 10},
        xaxis_title="Review-cost multiplier",
        yaxis_title="False-reject-cost multiplier",
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"{stress.get('same_decision_share', 0):.0%} of "
        f"{stress.get('n_cells', len(cells))} cost cells keep the base decision. "
        "Negative difference = candidate cheaper."
    )


def _estimates_table(run: dict) -> None:
    estimates = run.get("estimates") or {}
    rows = []
    for name, item in estimates.items():
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "estimator": name,
                "value": item.get("value"),
                "se": item.get("se"),
                "n_used": item.get("n_used"),
                "ess": item.get("ess"),
                "max_weight": item.get("max_weight"),
            }
        )
    if not rows:
        st.info("No estimates in this result.")
        return
    frame = pd.DataFrame(rows)
    for col in ("value", "se", "max_weight"):
        if col in frame:
            frame[col] = pd.to_numeric(frame[col], errors="coerce").round(5)
    st.dataframe(frame, hide_index=True, width="stretch")


def _bootstrap_panel(run: dict) -> None:
    reliability = run.get("reliability") or {}
    boot = reliability.get("bootstrap") or {}
    if not boot.get("available"):
        st.info("Bootstrap not available.")
        return
    boot_decision = str(boot.get("decision_boot", "—"))
    short_decision = (
        "candidate"
        if "candidate" in boot_decision
        else "incumbent"
        if "incumbent" in boot_decision
        else "—"
    )
    cols = st.columns(3)
    cols[0].metric("Bootstrap reps", boot.get("n_boot"))
    cols[1].metric("P(better)", _fmt_pct(boot.get("p_candidate_better_boot"), 0))
    cols[2].metric("Agreement", _fmt_pct(boot.get("same_direction_share"), 0))
    st.caption(
        f"Bootstrap decision: {short_decision}. Paired interval "
        f"[{_fmt_num(boot.get('ci_low'))}, {_fmt_num(boot.get('ci_high'))}]; "
        f"{boot.get('method', '')}."
    )


def _bounds_panel(run: dict) -> None:
    payload = run.get("result_json") or {}
    bounds = (payload.get("result") or {}).get("bounds") or run.get("bounds") or {}
    if not bounds:
        return
    cols = st.columns(4)
    cols[0].metric("P0 lower", _fmt_num(bounds.get("lower")))
    cols[1].metric("P0 upper", _fmt_num(bounds.get("upper")))
    cols[2].metric(
        "Full lower",
        _fmt_num(bounds.get("lower_unconditional")),
        help="Unconditional lower bound over the full population.",
    )
    cols[3].metric(
        "Full upper",
        _fmt_num(bounds.get("upper_unconditional")),
        help="Unconditional upper bound over the full population.",
    )
    st.caption(
        f"Rejected applications: {bounds.get('n_rejected', '—')}; "
        f"identified value: {_fmt_num(bounds.get('v_pop'))}."
    )


def _calibration_panel(run: dict) -> None:
    reliability = run.get("reliability") or {}
    cal = reliability.get("calibration") or {}
    prop = reliability.get("propensity_calibration") or {}
    if cal.get("available"):
        st.markdown("**Outcome calibration**")
        cols = st.columns(4)
        cols[0].metric("Brier", _fmt_num(cal.get("brier")))
        cols[1].metric("Log loss", _fmt_num(cal.get("log_loss")))
        cols[2].metric("ECE", _fmt_num(cal.get("ece")))
        cols[3].metric("Labels", cal.get("n"))
    if prop.get("available"):
        st.markdown("**Propensity calibration**")
        cols = st.columns(3)
        cols[0].metric(
            "O/E ratio",
            _fmt_num(prop.get("observed_expected_ratio")),
            help="Observed divided by expected observation rate.",
        )
        cols[1].metric("ECE", _fmt_num(prop.get("ece")))
        cols[2].metric("Rows", prop.get("n"))


def _audit_trail(run_id: str) -> None:
    try:
        events = _client().get_events(run_id)
    except ApiError as exc:
        st.error(str(exc))
        return
    if events:
        for event in events:
            st.markdown(
                f"**{_fmt_dt(event.get('created_at'))}** · "
                f"`{event.get('level', 'info')}`  \n{event.get('message', '')}"
            )
    else:
        st.info("No audit events.")


def _run_detail() -> None:
    run_id = st.session_state.get("run_id")
    if not run_id:
        _hero("Run detail", "Select a run from history or start a new evaluation.")
        st.info("No run selected.")
        if st.button("Open run history", type="primary"):
            _go("Run history")
        return

    try:
        run = _client().get_run(run_id)
    except ApiError as exc:
        st.error(str(exc))
        if st.button("Back to history"):
            _go("Run history")
        return

    status = str(run.get("status", "unknown"))
    st.markdown(
        f"<div class='oa-muted'>RUN {_esc(run_id[:8])}</div>",
        unsafe_allow_html=True,
    )
    title = f"{run.get('source', 'upload').title()} evaluation"
    st.markdown(f"## {title} {_status_pill(status)}", unsafe_allow_html=True)

    meta = st.columns(5)
    meta[0].caption(f"Created  \n{_fmt_dt(run.get('created_at'))}")
    meta[1].caption(f"Config  \n{run.get('config_name', '—')}")
    meta[2].caption(f"Capacity  \n{_fmt_pct(run.get('capacity'))}")
    meta[3].caption(f"Rows  \n{run.get('n_rows') or '—'}")
    meta[4].caption(f"Duration  \n{_fmt_duration(run.get('duration_ms'))}")

    if status in {"queued", "running"}:
        st.info("Evaluation is running. This page refreshes automatically.")

        @st.fragment(run_every="2s")
        def _poll() -> None:
            try:
                current = _client().get_run(run_id)
            except ApiError as exc:
                st.error(str(exc))
                return
            current_status = current.get("status", "unknown")
            st.progress(
                0.35 if current_status == "queued" else 0.7,
                text=f"Status: {current_status}",
            )
            if current_status in {"completed", "failed"}:
                st.rerun(scope="app")

        _poll()
        return

    if status == "failed":
        st.error(run.get("error") or "Evaluation failed.")
        _audit_trail(run_id)
        with st.expander("Parameters"):
            st.json(run.get("parameters") or {})
        return

    _decision_banner(run)
    tabs = st.tabs(["Summary", "Diagnostics", "Memo", "Audit trail"])
    with tabs[0]:
        _difference_chart(run)
        st.subheader("Reliability dimensions")
        _reliability_table(run)
        st.subheader("Cost stress")
        _cost_stress(run)
    with tabs[1]:
        _bootstrap_panel(run)
        st.subheader("Estimates")
        _estimates_table(run)
        st.subheader("Partial-identification bounds")
        _bounds_panel(run)
        st.subheader("Calibration")
        _calibration_panel(run)
        with st.expander("Full comparison"):
            st.json(run.get("comparison") or {})
        with st.expander("Input and parameters"):
            st.json(run.get("parameters") or {})
    with tabs[2]:
        memo = run.get("memo_md") or ""
        if memo:
            c1, c2 = st.columns(2)
            c1.download_button(
                "Download memo (.md)",
                memo,
                file_name=f"run-{run_id[:8]}-memo.md",
                mime="text/markdown",
            )
            c2.download_button(
                "Download result (.json)",
                json.dumps(run.get("result_json") or {}, indent=2),
                file_name=f"run-{run_id[:8]}-result.json",
                mime="application/json",
            )
            st.markdown(memo)
        else:
            st.info("No memo available.")
    with tabs[3]:
        _audit_trail(run_id)
        st.markdown("**Input hashes**")
        st.code(
            f"decision log  {run.get('log_sha256') or '—'}\n"
            f"candidate     {run.get('candidate_sha256') or '—'}",
            language="text",
        )
        st.caption(
            "SHA-256 of the uploaded files as received. Artifacts live under "
            "`artifacts/runs/<run_id>/` and are not committed."
        )


def _system() -> None:
    demo = demo_mode()
    if demo:
        _hero(
            "System",
            "Cloud demo. The report pipeline runs in-process inside Streamlit; "
            "runs are stored only in this browser session.",
        )
    else:
        _hero(
            "System",
            "FastAPI owns evaluation orchestration and persistence. Streamlit is a "
            "thin client. PostgreSQL stores runs, results, and audit events.",
        )
    url = st.session_state.get("api_url", "demo")
    health = _health(url)
    try:
        stats = _stats(url)
        configs = _configs(url)
    except ApiError as exc:
        st.error(str(exc))
        return

    if demo:
        c1, c2, c3 = st.columns(3)
        c1.metric("Engine", "ready" if health.get("status") == "ok" else "down")
        c2.metric("Store", health.get("database", "session"))
        c3.metric("Schema", health.get("schema_version", "cloud-demo"))
        st.info(
            "This public demo uses the committed synthetic case study. Runs and "
            "uploads disappear when the session ends. No PostgreSQL or FastAPI "
            "server is used here."
        )
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("API", "healthy" if health.get("status") == "ok" else "down")
        c2.metric("Database", health.get("database", "?"))
        c3.metric("Schema", "ready" if health.get("schema") else "missing")
        st.caption(f"Backend: {url}")
        st.link_button("Open API docs", f"{url}/docs")

    st.subheader("Architecture")
    if demo:
        st.code(
            """Browser
  ?? Streamlit (in-process)
       ?? run_report ? temporary artifacts

State
  st.session_state  demo runs, events, memo, result JSON""",
            language="text",
        )
    else:
        st.code(
            """Browser
  ?? Streamlit :8501
       ?? HTTP ? FastAPI :8000
            ?? EvaluationService ? report ? artifacts/
            ?? SQLAlchemy ? PostgreSQL :5433

Tables
  evaluation_runs  metadata, parameters, decision, profile, memo
  run_events       append-only audit trail""",
            language="text",
        )

    st.subheader("Runtime")
    cols = st.columns(3)
    cols[0].metric("Runs", stats.get("total", 0))
    cols[1].metric("Avg duration", _fmt_duration(stats.get("avg_duration_ms")))
    cols[2].metric("Configs", len(configs))
    st.write("Configs:", ", ".join(f"`{c}`" for c in configs))

    st.subheader("Commands")
    if demo:
        st.code("streamlit run app/streamlit_app.py", language="powershell")
    else:
        st.code(
            "alembic upgrade head\n"
            "uvicorn onboarding_audit.app.api:app --reload --port 8000\n"
            "streamlit run --server.address 127.0.0.1 streamlit_app.py",
            language="powershell",
        )
    st.subheader("Operational limits")
    if demo:
        st.markdown(
            """
            - Runs and uploads are session-scoped; a refresh or redeploy clears them.
            - The public demo must use synthetic data only. Do not upload customer data.
            - The report pipeline runs in-process; there is no PostgreSQL or FastAPI here.
            - The grade is a decision aid, not a certification or a fair-lending opinion.
            """
        )
    else:
        st.markdown(
            """
            - Background execution is in-process. A production deployment should use a
              durable queue (Celery/RQ/Arq) and a separate worker.
            - There is no authentication or tenant isolation. Run locally; do not
              expose this MVP to the public internet.
            - The app stores uploaded files under `artifacts/` and full results in
              PostgreSQL. Treat both as sensitive in a real deployment.
            - The grade is a decision aid, not a certification or a fair-lending
              opinion. Human review remains required.
            """
        )


def main() -> None:
    st.set_page_config(
        page_title="Onboarding Audit · Decision Reliability",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _load_css()
    run_param = st.query_params.get("run")
    if run_param and "run_id" not in st.session_state:
        st.session_state.run_id = run_param
        st.session_state.page = "Run detail"
        st.session_state.nav = "Run detail"
    page = _sidebar()
    if page == "Overview":
        _overview()
    elif page == "New evaluation":
        _new_evaluation()
    elif page == "Run history":
        _run_history()
    elif page == "Run detail":
        _run_detail()
    else:
        _system()
    st.divider()
    st.caption(
        "Research decision support for account-opening fraud policy evaluation. "
        "Not a credit decision system. No external validation or production "
        "readiness is claimed."
    )
