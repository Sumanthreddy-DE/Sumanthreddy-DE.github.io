import re
from pathlib import Path

from conftest import ROOT

KEYS = ["gebaut", "berechnung", "deutsch", "verfuegbar", "siemens"]


def style_blocks(rel):
    return re.findall(r"<style>.*?</style>", (ROOT / rel).read_text(encoding="utf-8-sig"), re.S)


SITE_CSS_PAGES = ["index.html", "projekte.html", "profil.html", "fragen.html", "automatisierung.html", "impressum.html",
                  "projekte/pinn.html", "projekte/simready.html", "projekte/nx-simscape.html",
                  "projekte/lebenslauf-assistent.html", "projekte/text-to-cad-rl.html",
                  "projekte/telefonassistent.html"]
SITE_CSS_LINK = re.compile(r'href="(?:\.\./)?assets/site\.css(?:\?v=\d+)?"')


def test_pages_share_site_css_without_redefining_tokens():
    # 305ba8c moved the shared styles into assets/site.css. Page-local <style> blocks stay,
    # but none may redefine the shared :root tokens.
    for rel in SITE_CSS_PAGES:
        html = (ROOT / rel).read_text(encoding="utf-8-sig")
        assert len(SITE_CSS_LINK.findall(html)) == 1, rel
        assert not any(":root" in b for b in style_blocks(rel)), rel


def test_every_chip_has_a_prepared_answer_with_source(page, site_url):
    page.goto(f"{site_url}/fragen.html")
    for key in KEYS:
        assert page.locator(f".chip[data-key={key}]").count() == 1
        prepared = page.locator(f"#antwort-{key}")
        # text_content(), not inner_text(): chat.js (Task 10) collapses #vorbereitet
        # via `details.open = false`, and inner_text() follows DOM rendering rules,
        # returning "" for content inside a closed <details>. text_content() reads
        # the markup regardless of visibility, which is what this check needs.
        assert prepared.locator("p.source").text_content().startswith("Quelle:")


def test_eval_table_lists_eighteen_questions(page, site_url):
    page.goto(f"{site_url}/fragen.html")
    assert page.locator(".evaltab tbody tr").count() == 29


def test_eval_table_tally_matches_stated_run(page, site_url):
    # The run line on fragen.html and on the case-study page must state exactly what the table shows.
    page.goto(f"{site_url}/fragen.html")
    res = page.locator(".evaltab td.res").all_inner_texts()
    ok = sum(r == "bestanden" for r in res)
    partial = sum(r.startswith("teilweise") for r in res)
    failed = sum(r.startswith("nicht bestanden") for r in res)
    assert (ok, partial, failed, len(res)) == (24, 5, 0, 29)
    line = "24 bestanden, 5 teilweise, 0 nicht bestanden"
    assert "Lauf vom 28.11.2026" in page.locator(".evalfoot").inner_text()
    assert line in page.locator(".evalfoot").inner_text()
    page.goto(f"{site_url}/projekte/lebenslauf-assistent.html")
    metric = page.locator(".metric-line", has_text="Letzter vollständiger Lauf").inner_text()
    assert "29 Fragen, 28.11.2026" in metric and line in metric


def test_without_javascript_prepared_answers_are_readable(browser, site_url):
    context = browser.new_context(java_script_enabled=False)
    pg = context.new_page()
    pg.goto(f"{site_url}/fragen.html")
    assert pg.locator("#vorbereitet").get_attribute("open") is not None
    assert pg.locator("#antwort-siemens").is_visible()
    assert not pg.locator(".chat-live").is_visible()
    context.close()
    # Playwright's java_script_enabled=False does not switch the HTML parser to
    # "scripting disabled", so <noscript> content never renders there. Check the
    # notice in the source instead.
    html = (ROOT / "fragen.html").read_text(encoding="utf-8-sig")
    noscript = re.search(r"<noscript>(.*?)</noscript>", html, re.S).group(1)
    assert "Der Assistent braucht JavaScript" in noscript


def test_no_prose_em_dash_and_no_italics():
    html = (ROOT / "fragen.html").read_text(encoding="utf-8-sig")
    body = html[html.index("<body>"):]
    assert "—" not in body
    assert "<em>" not in body and "<i>" not in body
