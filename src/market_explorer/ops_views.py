"""Read-only operational screens; an unavailable gateway never becomes fake telemetry."""

import asyncio
import os
from datetime import UTC, datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from market_explorer.design import CHART_COLOURS
from market_explorer.metric_catalogue import CATALOGUE
from market_explorer.sre import Assessment
from market_explorer.targets import TargetIdentity, load_target


def call(operation, arguments=None):
    from market_explorer.ops_client import OpsClient

    try:
        return OpsClient.from_env().call(operation, arguments or {})
    except ValueError:
        from market_explorer.ops_service import envelope

        return envelope(state="unavailable", error="Trusted operations target is unavailable")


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


def configured_target():
    """Read only trusted local configuration; displaying a badge is not a probe."""
    try:
        target = load_target()
    except ValueError:
        st.warning("Trusted target unavailable; no environment or current health inferred.")
        return
    identity = target.safe_identity()
    st.caption(
        f"Configured environment: {target.environment} · Namespace: {target.namespace} · "
        f"Cluster reference: {identity['cluster_ref'][:12]} · "
        + (
            "Registered identity; live gateway verification required"
            if target.configured
            else "Unregistered identity; live operations unavailable"
        )
    )


def approved_workloads():
    try:
        return list(load_target().workloads)
    except ValueError:
        # Displaying the finite aliases does not bypass the gateway's refusal.
        return ["market-explorer", "incident-demo"]


def global_context():
    configured_target()
    st.caption(
        "Market source: synthetic CSV · Historical demo snapshot; no live market feed configured"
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
    st.write("Current API state for approved configured workloads. Running does not imply ready.")
    st.button("Refresh workload status")
    data = evidence(call("get_workload_health"))
    if data:
        st.json(data)
    workload = st.selectbox("Approved workload", approved_workloads())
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
    st.write(
        "Live infrastructure telemetry from stored Prometheus samples, separate from current Kubernetes API state."
    )
    st.caption(
        "Historical demo market prices are not a live feed. Failed live telemetry is never replaced with recorded observations."
    )
    paused = st.toggle("Pause automatic refresh", value=False)
    workload = st.selectbox("Performance workload", approved_workloads())
    metric = st.selectbox(
        "Metric", [name for name, entry in CATALOGUE.items() if entry.query is not None]
    )
    definition = CATALOGUE[metric]
    st.caption(
        f"Metric: {metric} · Unit: {definition.unit} · Window: {definition.window} · Freshness limit: {definition.freshness_seconds}s"
    )
    st.caption(f"Source: {definition.source} · Scope: {definition.scope}")
    st.write(definition.interpretation)
    st.caption(f"Prerequisite: {definition.prerequisite} · Runbook: {definition.runbook}")
    st.caption(
        "Requests and limits are configuration, not usage. Missing samples and unset denominators are unavailable, not zero. Demo thresholds are not company SLOs."
    )
    with st.expander("Collector availability and evidence gaps"):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Group": entry.group,
                        "Availability": entry.interpretation,
                        "Prerequisite": entry.prerequisite,
                    }
                    for entry in CATALOGUE.values()
                    if entry.query is None
                ]
            ),
            hide_index=True,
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
    workload = st.selectbox("Investigation workload", approved_workloads())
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
    if answer and isinstance(answer.get("target"), dict):
        try:
            expected = load_target().safe_identity(
                verified=answer["target"].get("verified") is True
            )
        except ValueError:
            expected = None
        if answer["target"] != expected:
            st.info(
                "Configured target changed or is unavailable. Submit again for matching incident evidence."
            )
            answer = None
    if answer:
        from market_explorer.quality import render_runtime_provenance

        render_runtime_provenance(answer)
        st.caption(str(answer.get("mode", "Unknown mode")))
        st.write(answer.get("summary", "No summary available"))
        incident_assessment(answer)
        for field in ("facts", "hypotheses", "next_checks", "evidence", "trace"):
            with st.expander(field.replace("_", " ").title(), expanded=field == "facts"):
                st.json(answer.get(field, []))
        st.caption(
            f"Termination: {answer.get('termination_reason', answer.get('status', 'Unavailable'))}"
        )


def incident_assessment(answer):
    """Display observed identity separately from configuration and missing evidence.

    A configured prod registry is not proof the gateway reached prod. Only the
    runtime's typed verified identity may label an incident as observed there.
    """
    stamp = answer.get("assessment_at")
    try:
        if not isinstance(stamp, str) or len(stamp) > 35:
            raise ValueError
        assessed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if assessed.tzinfo is None:
            raise ValueError
        age = (datetime.now(UTC) - assessed).total_seconds()
        st.caption(
            f"Saved assessment time: {assessed.isoformat()} · Observations are not automatically refreshed"
        )
        if age < 0:
            st.warning(
                "Saved report is future-dated; it does not establish current health. Submit again for fresh evidence."
            )
        elif age > 120:
            st.warning(
                "Historical saved report; it does not establish current health. Submit again for fresh evidence."
            )
    except (ValueError, TypeError):
        st.caption("Saved assessment time: unavailable")
        st.warning(
            "Saved report freshness is unavailable; it does not establish current health. Submit again for fresh evidence."
        )
    identity = answer.get("target")
    try:
        observed = TargetIdentity.model_validate(identity)
        st.caption(
            f"Incident environment: {observed.environment} · Cluster reference: {observed.cluster_ref[:12]} · Identity: {'verified by gateway' if observed.verified else 'not verified'}"
        )
    except (ValueError, TypeError):
        st.warning("Observed target unavailable; configured environment is not current evidence.")
    try:
        assessment = Assessment.model_validate(answer.get("assessment"))
    except (ValueError, TypeError):
        st.warning("Assessment unavailable; no healthy state inferred.")
        st.caption("Recovery proposal unavailable; live execution disabled.")
        return
    st.subheader("Incident assessment")
    st.write(f"Severity: {assessment.severity} · Confidence: {assessment.confidence}")
    if assessment.severity == "unknown":
        st.warning("Current health is unknown; missing evidence is not a healthy result.")
    for title, values in [
        ("Observed facts", assessment.facts),
        ("Missing evidence", assessment.missing_evidence),
        ("Next checks", assessment.next_checks),
    ]:
        st.markdown(f"**{title}**")
        if values:
            for value in values:
                st.write(value)
        else:
            st.caption("None recorded")
    st.caption(
        "Recovery: proposed for operator review only; live execution unavailable."
        if assessment.recovery_status == "proposed"
        else "Recovery proposal unavailable; live execution disabled."
    )


def architecture():
    st.header("Architecture and Runbooks")
    st.write(
        "Historical synthetic market analytics and current infrastructure telemetry use separate evidence paths."
    )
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
        "Node/storage collectors are unavailable until explicitly configured; HPA is intentionally absent. Missing telemetry does not describe laptop resources or prove health."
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
