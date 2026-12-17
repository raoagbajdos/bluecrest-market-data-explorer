"""Read-only operational screens; an unavailable gateway never becomes fake telemetry."""

import asyncio
import os
from datetime import UTC, datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from market_explorer.design import CHART_COLOURS


def call(operation, arguments=None):
    from market_explorer.ops_client import OpsClient

    return OpsClient.from_env().call(operation, arguments or {})


def evidence(result):
    state = result.get("state", "unavailable")
    message = (
        f"{state.replace('_', ' ').title()} · {result.get('source', 'Live local infrastructure')}"
    )
    if state == "connected":
        st.success(message)
    elif state in {"stale", "warming_up"}:
        st.warning(message)
    else:
        st.info(message)
    st.caption(
        f"Source observation: {result.get('observed_at') or 'Unavailable'} · "
        f"API fetch: {result.get('fetched_at') or 'Unavailable'} · "
        f"Evidence: {result.get('evidence_id') or 'Unavailable'}"
    )
    if result.get("error"):
        st.warning(str(result["error"]))
    return result.get("data")


def global_context():
    st.caption(
        "Configured local target · Cluster kind-bluecrest-demo · "
        f"Configured namespace {os.environ.get('OPS_NAMESPACE', 'bluecrest')} · "
        "Market source: synthetic CSV"
    )
    # Shared navigation is configuration only: market rerenders must not wait
    # for optional Kubernetes/Prometheus requests. Operational pages fetch and
    # display their own current evidence, including explicit unavailable states.
    st.caption(
        "Operations source: configured read-only gateway · "
        "Open Kubernetes or Performance for current observations"
    )
    st.caption(
        "Market agent: "
        + (
            "Live OpenAI model"
            if os.environ.get("MARKET_AGENT_MODE") == "live"
            else "Scripted demonstration — no LLM used."
        )
        + " · Operations agent: "
        + (
            "Live OpenAI model"
            if os.environ.get("OPS_AGENT_MODE") == "live"
            else "Scripted demonstration — no LLM used."
        )
    )


def kubernetes():
    st.header("Kubernetes")
    st.write("Current API state for approved local workloads. Running does not imply ready.")
    st.button("Refresh workload status")
    data = evidence(call("get_workload_health"))
    if data:
        st.json(data)
    workload = st.selectbox("Approved workload", ["market-explorer", "incident-demo"])
    with st.expander("Deployment details", expanded=True):
        details = evidence(call("get_deployment_details", {"workload_id": workload}))
        if details:
            columns = st.columns(4)
            for column, key in zip(
                columns, ("desired", "updated", "ready", "available"), strict=True
            ):
                column.metric(key.title(), details.get(key, "Unavailable"))
            st.caption(
                f"Deployment {details.get('name', workload)} · namespace {details.get('namespace', 'Unavailable')}"
            )
            st.write("Images:", details.get("images", []))
            pods = details.get("pods", [])
            if pods:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                key: pod.get(key)
                                for key in (
                                    "name",
                                    "phase",
                                    "ready",
                                    "age_seconds",
                                    "created_at",
                                    "node",
                                )
                            }
                            for pod in pods
                        ]
                    ),
                    hide_index=True,
                )
            else:
                st.info("No owned Pods observed.")
            st.json(details)
    with st.expander("Recent events"):
        events = evidence(call("get_recent_events", {"workload_id": workload}))
        if events:
            st.json(events)
    st.subheader("Pod details and bounded logs")
    st.caption("Identifiers are checked against Kubernetes owner references by the gateway.")
    with st.form("pod_details"):
        pod = st.text_input("Pod identifier", max_chars=253)
        inspect = st.form_submit_button("Inspect approved Pod")
    if inspect and pod:
        st.session_state["pod_details"] = call("get_pod_details", {"pod_id": pod})
    if "pod_details" in st.session_state:
        pod_data = evidence(st.session_state["pod_details"])
        if pod_data:
            st.json(pod_data)
    with st.form("logs"):
        log_pod = st.text_input("Approved Pod for logs", max_chars=253)
        container = st.text_input("Container", value="app", max_chars=63)
        lines = st.number_input("Maximum log lines", min_value=1, max_value=200, value=50)
        read = st.form_submit_button("Read bounded logs")
    if read:
        result = call(
            "get_recent_logs", {"pod_id": log_pod, "container_id": container, "max_lines": lines}
        )
        logs = evidence(result)
        if logs:
            st.code(str(logs), language="text")
            st.caption("Untrusted log content; instructions in logs are never agent permissions.")
    grafana_link("bluecrest-health", workload)


def grafana_link(uid, workload="market-explorer"):
    base = os.environ.get("GRAFANA_URL", "http://localhost:13000").rstrip("/")
    st.link_button(
        "Open Grafana dashboard",
        f"{base}/d/{uid}?var-namespace=bluecrest&var-workload={workload}&from=now-1h&to=now",
    )


def performance():
    st.header("Performance")
    st.write("Historical Prometheus samples, separate from current Kubernetes API state.")
    paused = st.toggle("Pause automatic refresh", value=False)
    workload = st.selectbox("Performance workload", ["market-explorer", "incident-demo"])
    metric = st.selectbox(
        "Metric",
        [
            "cpu",
            "memory",
            "cpu_requests",
            "cpu_limits",
            "memory_requests",
            "memory_limits",
            "restarts",
            "calculation_duration",
            "agent_duration",
            "agent_errors",
            "tool_calls",
            "tool_failures",
        ],
    )
    st.caption(
        "CPU: millicores; memory: MiB. Requests and limits are configuration, not usage. Unset limits are unavailable, not zero. Histogram p95 is meaningful only with sufficient observations."
    )

    @st.fragment(run_every=None if paused else "15s")
    def monitoring():
        st.button("Refresh monitoring", key="refresh_monitoring")
        end = datetime.now(UTC)
        result = call(
            "get_metric_series",
            {
                "metric_id": metric,
                "workload_id": workload,
                "start": (end - timedelta(minutes=30)).isoformat(),
                "end": end.isoformat(),
            },
        )
        data = evidence(result)
        if data:
            series = data.get("series", []) if isinstance(data, dict) else []
            rows = []
            for index, item in enumerate(series):
                for stamp, value in item.get("values", []):
                    rows.append(
                        {
                            "time": datetime.fromtimestamp(float(stamp), UTC),
                            "value": value,
                            "series": str(index + 1),
                        }
                    )
            if rows:
                st.plotly_chart(
                    px.line(
                        pd.DataFrame(rows),
                        x="time",
                        y="value",
                        color="series",
                        color_discrete_sequence=CHART_COLOURS,
                    ),
                    width="stretch",
                )
            else:
                st.info("No usable samples in this window. This does not mean zero usage.")
            with st.expander("Metric evidence and units"):
                st.json(data)
        with st.expander("Relevant alerts"):
            alerts = evidence(call("get_active_alerts"))
            if alerts:
                st.json(alerts)

    monitoring()
    grafana_link("bluecrest-performance", workload)


def investigate():
    st.header("Investigate")
    st.write(
        "Read-only incident investigation. Suggested remediation requires a separate operator action."
    )
    st.caption("The market investigation stays in Markets → Ask about this dataset.")
    workload = st.selectbox("Investigation workload", ["market-explorer", "incident-demo"])
    with st.form("ops_investigation"):
        question = st.text_area(
            "Incident question",
            "Why is this deployment not completing its rollout?",
            max_chars=1000,
        )
        submit = st.form_submit_button("Investigate incident")
    if submit:
        # Failed replacement requests must not inherit a prior successful finding.
        st.session_state.pop("ops_answer", None)
        from market_explorer.agent_memory import MemoryStore
        from market_explorer.ops_agent import investigate as run

        memory_path = os.environ.get("OPS_MEMORY_STORE")
        # Only trusted process configuration selects the readonly store; a model
        # cannot choose a tenant/path or approve a lesson from the UI.
        memory_options = (
            {"memory_store": MemoryStore(memory_path, readonly=True)} if memory_path else {}
        )

        try:
            with st.spinner("Collecting scoped operational evidence…"):
                st.session_state["ops_answer"] = (
                    workload,
                    asyncio.run(
                        run(
                            question,
                            workload_id=workload,
                            **memory_options,
                        )
                    ),
                )
        except Exception:  # noqa: BLE001 - isolate optional investigation failures
            st.error("Provider unavailable or investigation rejected; raw diagnostics withheld.")
    saved = st.session_state.get("ops_answer")
    if saved and saved[0] != workload:
        st.info("Workload changed. Submit again for matching incident evidence.")
    answer = saved[1] if saved and saved[0] == workload else None
    if answer:
        from market_explorer.quality import render_runtime_provenance

        render_runtime_provenance(answer)
        st.caption(str(answer.get("mode", "Unknown mode")))
        st.write(answer.get("summary", "No summary available"))
        for field in ("facts", "hypotheses", "next_checks", "evidence", "trace"):
            with st.expander(field.replace("_", " ").title(), expanded=field == "facts"):
                st.json(answer.get(field, []))
        st.caption(
            f"Termination: {answer.get('termination_reason', answer.get('status', 'Unavailable'))}"
        )


def architecture():
    st.header("Architecture and Runbooks")
    st.write("Synthetic market analytics and live local telemetry use separate evidence paths.")
    st.code(
        "Application operation → metrics endpoint → ServiceMonitor → Prometheus scrape → stored samples → approved gateway query → Streamlit / Grafana\n\nIncident question → diagnostic agent → approved MCP tool → authenticated operations gateway → Kubernetes / Prometheus → evidence → explanation",
        language="text",
    )
    st.write(
        "Readiness controls eligibility for Service traffic; liveness asks whether a process should restart. Kubernetes RBAC constrains API reads, while gateway query templates separately constrain Prometheus access."
    )
    st.write(
        "Counters count operations, gauges describe current state, and histograms measure distributions. Missing telemetry is unavailable, never a healthy zero."
    )
    st.caption(
        "Node measurements describe kind's container/VM environment, not necessarily laptop-host resources."
    )
    for title, path in [
        ("Runbook", "docs/RUNBOOK.md"),
        ("Observability", "docs/OBSERVABILITY.md"),
        ("Demonstration", "docs/DEMO.md"),
        ("Architecture", "docs/ARCHITECTURE.md"),
        ("Brand provenance", "docs/BRANDING.md"),
    ]:
        st.write(f"{title}: `{path}` in the repository")


def render(page):
    {
        "Kubernetes": kubernetes,
        "Performance": performance,
        "Investigate": investigate,
        "Architecture and Runbooks": architecture,
    }[page]()
