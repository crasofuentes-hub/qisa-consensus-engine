"""Optional Playwright regression check against a running local workbench."""

from playwright.sync_api import sync_playwright, expect
import json
import sys
import os
from pathlib import Path
from tempfile import mkdtemp

out = Path(mkdtemp(prefix="qisa-ui-", dir="."))
print(out.name)

with sync_playwright() as pl:
    b = pl.chromium.launch(
        executable_path=os.environ.get("QISA_CHROMIUM"), args=["--disable-dev-shm-usage"]
    )
    p = b.new_page(viewport={"width": 1400, "height": 1050}, locale="es-MX")
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    failed = []
    p.on("response", lambda r: failed.append((r.url, r.status)) if r.status >= 400 else None)
    url = sys.argv[1]
    from urllib.parse import urlsplit

    assert urlsplit(url).hostname == "127.0.0.1" and urlsplit(url).scheme == "http"
    p.goto(url)
    expect(p.locator("#value")).to_have_text("14")
    p.screenshot(path=out / "desktop.png", full_page=True)
    for w in [1001, 810, 390, 320]:
        p.set_viewport_size({"width": w, "height": 900})
        assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), w
        if w == 390:
            p.screenshot(path=out / "mobile.png", full_page=True)
    p.set_viewport_size({"width": 1250, "height": 950})
    p.click("#byMethod")
    expect(p.locator("#chart")).to_contain_text("Media ponderada")
    p.click("#verify")
    expect(p.locator("#verdict")).to_contain_text("exacta")
    digest = p.inner_text("#hash")
    with p.expect_download() as download:
        p.click("#export")
    payload = download.value.path().read_bytes()
    (out / "delivery-es.json").write_bytes(payload)
    assert json.loads(payload)["digest"] == digest
    p.select_option("#preset", "2")
    expect(p.locator("#winner")).to_contain_text("Desempate")
    p.click("#add")
    p.get_by_label("Perspectiva 4", exact=True).fill("Test")
    p.get_by_label("Propuesta 4", exact=True).fill("51")
    p.get_by_label("Confianza en porcentaje 4", exact=True).fill("100")
    expect(p.locator("#export")).to_be_disabled()
    p.click(".run")
    expect(p.locator("#value")).to_have_text("51")
    p.get_by_label("Quitar perspectiva 4", exact=True).click()
    p.click("#import")

    def load(payload):
        p.locator("#file").set_input_files(
            {"name": "test.json", "mimeType": "application/json", "buffer": payload}
        )
        p.click("#load")

    load(payload.replace(b"14.0", b"16.0", 1))
    expect(p.locator("#error")).to_contain_text("No se pudo")
    p.fill("#reference", digest)
    load(payload)
    expect(p.locator("#verdict")).to_contain_text("huella coincide")
    assert p.inner_text("#hash") == digest
    p.click("#steps summary")
    expect(p.locator("#records>div")).to_have_count(3)
    p.pdf(
        path=out / "report.pdf",
        format="Letter",
        print_background=True,
        margin={"left": "12mm", "right": "12mm", "top": "12mm", "bottom": "12mm"},
    )
    p.select_option("#method", "weighted_majority")
    p.click(".run")
    expect(p.locator("#value")).to_have_text("Abstención")
    p.select_option("#method", "median")
    p.fill("#target", "17")
    p.click(".run")
    expect(p.locator("#distance")).to_have_text("3")
    p.fill("#floor", "0.9")
    p.click(".run")
    expect(p.locator("#winner")).to_contain_text("inferior")
    p.select_option("#preset", "3")
    expect(p.locator("#value")).to_have_text("12")
    p.click("#verify")
    expect(p.locator("#verdict")).to_contain_text("exacta")
    with p.expect_download() as ordinal:
        p.click("#export")
    ordinal_bytes = ordinal.value.path().read_bytes()
    p.click("#import")
    load(ordinal_bytes)
    expect(p.locator("#method")).to_have_value("borda")
    expect(p.locator("#verdict")).to_contain_text("Sin huella")
    assert failed == [(p.url + "api/v1/replay", 422)], failed
    assert not errors, errors
    print(b.version, "UI OK", digest)
    b.close()
