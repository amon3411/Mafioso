"""Settings maintenance: about/version, connection test, backup/restore,
cache clearing and the diagnostics log."""
import asyncio, json, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8778).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 780})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8778/")
        await pg.fill("#url", "http://127.0.0.1:8778"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_timeout(800)
        await pg.click("[aria-label='Playback settings']"); await pg.wait_for_timeout(700)

        # 1. About shows the build and server.
        about = await pg.locator(".set", has_text="About this app").inner_text()
        print("about:", " | ".join(about.splitlines()))

        # 2. Connection test does a real round trip and reports the result.
        calls_before = sum(1 for c, _ in T.LOG if c == "players/all")
        await pg.locator(".set", has_text="Test the connection").locator("button").click(); await pg.wait_for_timeout(700)
        calls_after = sum(1 for c, _ in T.LOG if c == "players/all")
        print(f"test connection: players/all {calls_before}->{calls_after}, toast={await pg.inner_text('#toast')!r}")

        # 3. Backup contains preferences but never the token, server or player.
        await pg.evaluate("localStorage.setItem('mafioso.hq','0')")
        await pg.locator(".set", has_text="Back up and restore").locator("button").click(); await pg.wait_for_timeout(400)
        text = await pg.locator("#sheet textarea").first.input_value()
        data = json.loads(text)
        print("backup keys:", sorted(data), "| leaks:", [k for k in ("token", "url", "player") if k in data])
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)

        # 4. Clearing saved data removes the caches.
        await pg.evaluate("localStorage.setItem('mafioso.lyr',JSON.stringify({k:'x'.repeat(4000)}))")
        size_text = await pg.locator(".set", has_text="Saved data").inner_text()
        await pg.locator(".set", has_text="Saved data").locator("button").click(); await pg.wait_for_timeout(500)
        print("saved data:", size_text.splitlines()[-1], "| lyrics cache after clear:", await pg.evaluate("localStorage.getItem('mafioso.lyr')"))

        # 5. Restoring applies the pasted values and reloads.
        await pg.locator(".set", has_text="Back up and restore").locator("button").click(); await pg.wait_for_timeout(400)
        await pg.locator("#sheet textarea").nth(1).fill('{"hq":"1"}')
        await pg.click("text=Restore backup"); await pg.wait_for_timeout(300)
        print("hq after restore:", await pg.evaluate("localStorage.getItem('mafioso.hq')"))

        # 6. Diagnostics kept the earlier messages.
        log = json.loads(await pg.evaluate("localStorage.getItem('mafioso.log')||'[]'"))
        print("diagnostics entries:", len(log), "| last:", log[-1]["m"] if log else None)
        await b.close()
    await rn.cleanup()
    print("errors", errs)

if __name__ == "__main__":
    asyncio.run(main())
