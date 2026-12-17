"""Optional browser checks: uv run --with playwright python scripts/browser-smoke.py."""

import argparse
import csv
import io
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from market_explorer.agent_release import CURRENT_RELEASE_VERSION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18501")
    parser.add_argument("--browser-executable", help="Use an installed Chromium/Chrome executable")
    parser.add_argument("--screenshots", help="Directory for actual desktop and narrow captures")
    parser.add_argument(
        "--metrics-only",
        action="store_true",
        help="Trigger a real chart/CSV load for scrape verification; no investigation or full UI claim",
    )
    parser.add_argument(
        "--expect-unavailable", action="store_true", help="Assert explicit monitoring outage states"
    )
    args = parser.parse_args()
    if urlparse(args.url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("The smoke test only targets a local dashboard")

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(
                headless=True, executable_path=args.browser_executable
            )
        except Exception as exc:
            if args.screenshots:
                directory = Path(args.screenshots)
                directory.mkdir(parents=True, exist_ok=True)
                (directory / "failure.json").write_text(
                    json.dumps(
                        {
                            "stage": "browser launch",
                            "error_type": type(exc).__name__,
                        },
                        indent=2,
                    )
                    + "\n"
                )
            raise
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(30000)
        # Locator assertions have a separate 5s default in pinned Playwright.
        # Keep the intended 30s UI bound for cold imports and live gateway reads.
        expect.set_options(timeout=30000)
        stage = "health"
        health_status = None
        try:
            health = page.request.get(f"{args.url}/_stcore/health")
            health_status = health.status
            assert health.ok and health.text() == "ok"
            stage = "initial charts"
            page.goto(args.url)
            expect(
                page.get_by_role("heading", name="BlueCrest Market Explorer", exact=True)
            ).to_be_visible()
            plots = page.locator(".js-plotly-plot")
            expect(plots).to_have_count(2)
            expect(page.get_by_test_id("stMetric")).to_have_count(6)
            if args.screenshots:
                Path(args.screenshots).mkdir(parents=True, exist_ok=True)
                page.screenshot(
                    path=str(Path(args.screenshots) / "markets-desktop.png"), full_page=True
                )
            if args.metrics_only:
                assert not errors, errors
                print(
                    "PASS: targeted rendered charts and CSV load; no model investigation requested"
                )
                return
            stage = "market controls"
            expect(plots.first).to_contain_text("CREST_A 20-observation mean")
            # Selected chips must remain readable against the navy sidebar.
            chip = page.get_by_test_id("stMultiSelect").get_by_text("CREST_A", exact=True)
            contrast = chip.evaluate(r"""el => {
                const rgb = text => (text.match(/[\d.]+/g) || []).map(Number);
                const luminance = channels => channels.slice(0,3).map(v => {
                    v /= 255; return v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4;
                }).reduce((sum,v,i) => sum+v*[.2126,.7152,.0722][i],0);
                const foreground = rgb(getComputedStyle(el).color);
                let ancestor = el, background;
                while (ancestor) {
                    const colour = rgb(getComputedStyle(ancestor).backgroundColor);
                    if (colour.length >= 3 && (colour.length < 4 || colour[3] > 0)) { background=colour; break; }
                    ancestor = ancestor.parentElement;
                }
                if (!background) return 0;
                const a=luminance(foreground), b=luminance(background);
                return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            }""")
            assert contrast >= 4.5, f"Instrument chip text contrast is {contrast:.2f}:1"

            # Change the actual widget and wait for updated Plotly trace names.
            stage = "moving average control"
            slider = page.get_by_role("slider")
            slider.focus()
            slider.press("Home")
            slider.press("ArrowRight")
            expect(plots.first).to_contain_text("CREST_A 2-observation mean")

            # Exercise Plotly's modebar and legend in the rendered browser.
            stage = "chart zoom and legend"
            plots.first.hover()
            zoom = plots.first.get_by_role("button", name="Zoom in", exact=True)
            before_zoom = plots.first.evaluate("plot => plot._fullLayout.xaxis.range.slice()")
            zoom.click()
            page.wait_for_function(
                "before => JSON.stringify(document.querySelector('.js-plotly-plot')."
                "_fullLayout.xaxis.range) !== JSON.stringify(before)",
                arg=before_zoom,
            )
            expect(plots.first.locator(".legendtoggle").first).to_be_visible()
            plots.first.locator(".legendtoggle").first.click()
            page.wait_for_function(
                "document.querySelector('.js-plotly-plot').data[0].visible === 'legendonly'"
            )
            plots.first.locator(".legendtoggle").first.click()

            stage = "CSV download"
            with page.expect_download() as saved:
                page.get_by_role("button", name="Download selected CSV").click()
            download = saved.value
            assert download.suggested_filename == "selected-market-data.csv"
            with open(download.path(), encoding="utf-8") as file:
                rows = list(csv.DictReader(io.StringIO(file.read())))
            assert len(rows) == 520
            assert {row["symbol"] for row in rows} == {"CREST_A", "CREST_B"}

            stage = "data provenance"
            page.get_by_role("tab", name="Data quality & provenance").click()
            expect(
                page.get_by_text("CSV schema, finite positive prices", exact=False)
            ).to_be_visible()
            stage = "scripted MCP investigation"
            page.get_by_role("tab", name="Ask about this dataset").click()
            # Refuse a paid/live investigation if the server was misconfigured.
            expect(
                page.get_by_text("Scripted demonstration — no LLM used.", exact=True)
            ).to_be_visible()
            page.get_by_role("button", name="Investigate", exact=True).click()
            expect(page.get_by_text("Status: completed", exact=False)).to_be_visible(timeout=40000)
            expect(page.get_by_role("heading", name="Validated evidence")).to_be_visible()
            expect(
                page.get_by_text(f"Release: market-{CURRENT_RELEASE_VERSION}", exact=False)
            ).to_be_visible()
            page.get_by_text("Execution trace (no hidden model reasoning)", exact=True).click()
            expect(page.get_by_text('"compare_symbols"', exact=True)).to_be_visible()

            # Remove one instrument through the actual multiselect keyboard UI.
            stage = "instrument filter"
            instruments = page.get_by_role("combobox").first
            instruments.focus()
            instruments.press("Backspace")
            instruments.press("Escape")
            expect(page.get_by_text("Filters or dataset changed.", exact=False)).to_be_visible()
            page.get_by_role("tab", name="Market dashboard", exact=True).click()
            expect(page.get_by_test_id("stMetric")).to_have_count(3)
            stage = "navigation"
            for screen in (
                "Kubernetes",
                "Performance",
                "Investigate",
                "Quality & Evals",
                "Architecture and Runbooks",
            ):
                page.get_by_test_id("stSidebar").get_by_text(screen, exact=True).click()
                expect(page.get_by_role("heading", name=screen, exact=True)).to_be_visible()
                if screen in {"Kubernetes", "Performance"}:
                    # Both render this link after their bounded data requests.
                    # A heading alone can appear before a later Python failure.
                    expect(
                        page.get_by_role("link", name="Open Grafana dashboard", exact=True)
                    ).to_be_visible()
                if args.expect_unavailable and screen in {"Kubernetes", "Performance"}:
                    expect(page.get_by_text("Unavailable ·", exact=False).first).to_be_visible()
                if screen == "Quality & Evals":
                    expect(
                        page.get_by_role("tab", name="Live runtime model evaluations", exact=True)
                    ).to_be_visible()
                    page.get_by_text("Current agent releases", exact=True).click()
                    expect(
                        page.get_by_text(f'"operations-{CURRENT_RELEASE_VERSION}"', exact=True)
                    ).to_be_visible()
                    expect(
                        page.get_by_text(f'"judge-{CURRENT_RELEASE_VERSION}"', exact=True)
                    ).to_be_visible()
                    expect(
                        page.get_by_text("Offline strategy comparisons", exact=True)
                    ).to_be_visible()
                if args.screenshots:
                    page.screenshot(
                        path=str(
                            Path(args.screenshots) / f"{screen.lower().replace(' ', '-')}.png"
                        ),
                        full_page=True,
                    )
            page.get_by_test_id("stSidebar").get_by_text("Markets", exact=True).click()
            # Wait for Markets itself, not the shared heading from the prior page.
            expect(page.get_by_role("tab", name="Market dashboard", exact=True)).to_be_visible()
            expect(plots).to_have_count(2)
            expect(page.get_by_test_id("stMetric").first).to_be_visible()
            # A fresh narrow session starts with the mobile sidebar collapsed;
            # resizing a desktop session can preserve an obstructing sidebar.
            stage = "narrow layout"
            narrow = browser.new_page(viewport={"width": 390, "height": 844})
            narrow.on("pageerror", lambda error: errors.append(str(error)))
            narrow.goto(args.url)
            expect(narrow.get_by_role("tab", name="Market dashboard", exact=True)).to_be_visible()
            expect(narrow.get_by_test_id("stMetric")).to_have_count(6)
            narrow_plots = narrow.locator(".js-plotly-plot")
            expect(narrow_plots).to_have_count(2)
            expect(narrow.get_by_role("button", name="Expand sidebar", exact=True)).to_be_visible()
            narrow.wait_for_function("""() => {
                const sidebar=document.querySelector('[data-testid="stSidebar"]');
                return !sidebar || sidebar.getBoundingClientRect().right <= 1;
            }""")
            assert narrow.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert narrow.get_by_test_id("stMain").evaluate(
                "el => el.scrollWidth <= el.clientWidth + 1"
            )
            if args.screenshots:
                narrow.screenshot(
                    path=str(Path(args.screenshots) / "markets-narrow.png"), full_page=True
                )
            narrow_plots.first.scroll_into_view_if_needed()
            expect(narrow_plots.first).to_be_visible()
            chart_box = narrow_plots.first.bounding_box()
            assert chart_box and chart_box["x"] >= 0 and chart_box["x"] + chart_box["width"] <= 391
            if args.screenshots:
                narrow.screenshot(
                    path=str(Path(args.screenshots) / "markets-narrow-chart.png"), full_page=True
                )
            narrow.close()
            assert not errors, errors
            print(
                "PASS: health, charts, slider, zoom/legend, CSV, provenance, scripted MCP, filters, navigation, narrow layout; no page errors"
            )
        except Exception as exc:
            # Only fixed stage/type/count metadata, never DOM text or raw logs.
            if args.screenshots:
                directory = Path(args.screenshots)
                directory.mkdir(parents=True, exist_ok=True)
                (directory / "failure.json").write_text(
                    json.dumps(
                        {
                            "stage": stage,
                            "error_type": type(exc).__name__,
                            "health_status": health_status,
                            "page_error_count": len(errors),
                        },
                        indent=2,
                    )
                    + "\n"
                )
                try:
                    page.screenshot(path=str(directory / "failure.png"), full_page=True)
                except Exception:
                    pass  # Original assertion still fails; capture cannot make it pass.
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
