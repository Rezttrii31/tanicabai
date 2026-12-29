"""Smoke test browser opsional. Membutuhkan playwright dan Chromium."""
import threading
from pathlib import Path
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
ROOT=Path(__file__).resolve().parents[1]
if True:
    app=create_app()
    server=make_server("127.0.0.1",0,app)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        url=f"http://127.0.0.1:{server.server_port}"
        with sync_playwright() as p:
            import os
            binary=os.environ.get("CHROMIUM_PATH")
            kwargs={"executable_path":binary} if binary else {}
            browser=p.chromium.launch(headless=True,**kwargs)
            for width,height in [(1280,900),(390,844)]:
                page=browser.new_page(viewport={"width":width,"height":height})
                errors=[]
                page.on("pageerror",lambda exc:errors.append(str(exc)))
                page.goto(url)
                assert page.locator("select").count()==16
                assert page.locator("select[name=G06]").input_value()==""
                page.select_option("select[name=G06]","0.8")
                page.select_option("select[name=G11]","0.8")
                page.get_by_role("button",name="Analisis gejala").click()
                page.wait_for_selector("#hasil")
                assert page.get_by_text("Diagnosis ambigu",exact=True).is_visible()
                assert page.get_by_text("Penanganan khusus (setelah verifikasi)",exact=True).count()==0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#hasil").scroll_into_view_if_needed()
                page.screenshot(path=str(ROOT/"hasil"/f"browser_ambigu_{width}.png"),full_page=False)
                page.get_by_role("button",name="Simpan hasil ke riwayat").click()
                page.get_by_text("Tersimpan di riwayat browser ini.").wait_for()
                page.get_by_role("link",name="Riwayat",exact=True).click()
                page.wait_for_url("**/riwayat")
                assert page.get_by_text("Diagnosis ambigu",exact=True).first.is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.reload()
                assert page.get_by_text("Diagnosis ambigu",exact=True).first.is_visible(), "riwayat harus bertahan setelah muat ulang"
                page.get_by_label("Saya ingin menghapus seluruh riwayat di browser ini.").check()
                page.get_by_role("button",name="Hapus semua").click()
                assert page.get_by_text("Belum ada riwayat").is_visible()
                page.reload()
                assert page.get_by_text("Belum ada riwayat").is_visible()
                page.get_by_role("link",name="Pustaka").click()
                page.wait_for_url("**/pustaka")
                assert page.get_by_text("Daftar referensi",exact=True).is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.get_by_role("link",name="Diagnosis",exact=True).click()
                page.select_option("select[name=G01]","0.8")
                page.select_option("select[name=G03]","0.6")
                page.get_by_role("button",name="Analisis gejala").click()
                page.wait_for_selector("#hasil")
                assert page.get_by_text("Penanganan khusus (setelah verifikasi)",exact=True).is_visible()
                assert not errors,errors
                page.close()
                print(f"PASS browser {width}x{height}: form, ambiguous, browser history save/reload/delete, library, indication, no horizontal overflow")
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
