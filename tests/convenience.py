"""Convenience features: chapter status, sleep countdown/end-of-chapter/fade,
recent searches and restoring the last screen."""
import asyncio, time, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")
BOOK = {"item_id": "b1", "provider": "internet_archive", "name": "Pride and Prejudice",
        "uri": "internet_archive://audiobook/b1", "media_type": "audiobook", "authors": ["Jane Austen"],
        "duration": 43000, "resume_position_ms": 0,
        "metadata": {"chapters": [{"position": i + 1, "name": f"Chapter {i + 1}", "start": i * 1800, "end": (i + 1) * 1800} for i in range(6)]}}
T.RESULTS.update({
    "music/item_by_uri": BOOK,
    "player_queues/all": [{**T.QUEUE, "current_item": {"queue_item_id": "b1", "name": BOOK["name"], "duration": BOOK["duration"], "media_item": BOOK}}],
    "players/sleep_timer/get": 0,
    "players/sleep_timer/set": time.time() + 900,
    "players/sleep_timer/clear": None,
})

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8779).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 780})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8779/")
        await pg.fill("#url", "http://127.0.0.1:8779"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_timeout(900)

        # 1. Chapter status under the title.
        await pg.click("#minimeta"); await pg.wait_for_timeout(500)
        print("chapter info:", await pg.inner_text("#chapinfo"))

        # 2. Sleep: countdown label, then the end-of-chapter option.
        await pg.click("#sleepbtn"); await pg.wait_for_timeout(400)
        await pg.click("#sheet >> text=15 minutes"); await pg.wait_for_timeout(400)
        print("sleep label:", await pg.inner_text("#sleepbtn"))
        await pg.click("#sleepbtn"); await pg.wait_for_timeout(400)
        labels = await pg.locator("#sheet > div > button").all_inner_texts()
        print("sleep options:", labels)
        await pg.click("#sheet >> text=End of chapter"); await pg.wait_for_timeout(400)
        asked = [a.get("seconds") for c, a in T.LOG if c == "players/sleep_timer/set"]
        print("sleep seconds asked:", asked)

        # 3. Gentle fade over the last seconds, then the volume comes back.
        T.RESULTS["players/sleep_timer/get"] = time.time() + 3
        await pg.evaluate("sleepAt=Date.now()/1000+3")
        await pg.wait_for_timeout(6000)
        vols = [a.get("volume_level") for c, a in T.LOG if c == "players/cmd/volume_set"]
        print("fade volumes:", vols[:4], "…", vols[-4:] if vols else None)

        # 4. Recent searches come back when the box is empty.
        await pg.click("#closenow"); await pg.wait_for_timeout(300)
        await pg.click(".fakesearch"); await pg.wait_for_timeout(400)
        await pg.fill("#q", "demo"); await pg.wait_for_timeout(800)
        await pg.fill("#q", ""); await pg.wait_for_timeout(300)
        print("recent shown:", await pg.is_visible("text=Recent searches"), "| chips:", await pg.locator("#main .chips button").all_inner_texts())
        await pg.click("#main .chips >> text=demo"); await pg.wait_for_timeout(700)

        # 5. Reopening the app returns to the last screen.
        await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(500)
        await pg.locator("#main .tile").first.click(); await pg.wait_for_timeout(700)
        name = await pg.inner_text("#main .hero h1")
        await pg.reload(); await pg.wait_for_timeout(1200)
        restored = await pg.inner_text("#main .hero h1") if await pg.is_visible("#main .hero h1") else None
        print(f"detail before reload: {name!r} | restored after reload: {restored!r}")
        await b.close()
    await rn.cleanup()
    print("errors", errs)

if __name__ == "__main__":
    asyncio.run(main())
