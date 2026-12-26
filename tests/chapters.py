"""Audiobook resume and the Chapters sheet in the player."""
import asyncio, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")
BOOK = {"item_id": "b1", "provider": "internet_archive", "name": "Pride and Prejudice",
        "uri": "internet_archive://audiobook/b1", "media_type": "audiobook", "authors": ["Jane Austen"],
        "duration": 43000, "resume_position_ms": 3600000,
        "metadata": {"chapters": [{"position": i + 1, "name": f"Chapter {i + 1}", "start": i * 1800, "end": (i + 1) * 1800} for i in range(6)]}}
T.RESULTS.update({
    "music/search": {"audiobooks": [BOOK]},
    "music/item_by_uri": BOOK,
    "music/audiobooks/library_items": [{**BOOK, "provider": "library"}],
    "player_queues/all": [{**T.QUEUE, "current_item": {"queue_item_id": "b1", "name": BOOK["name"], "duration": BOOK["duration"], "media_item": BOOK}}],
})

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8777).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 780})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8777/")
        await pg.fill("#url", "http://127.0.0.1:8777"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_timeout(800)

        # 1. Opening the book and pressing play resumes at the saved position.
        await pg.click("nav [data-v=audiobooks]"); await pg.wait_for_timeout(700)
        await pg.fill("#bq", "pride"); await pg.wait_for_timeout(900)
        await pg.click("#main .row .meta"); await pg.wait_for_timeout(900)
        await pg.click(".heroact .big"); await pg.wait_for_timeout(2300)
        seeks = [a["position"] for c, a in T.LOG if c == "player_queues/seek"]
        print("seek after pressing play:", seeks)

        # 2. Chapters in the player: open the sheet and jump to chapter 4.
        await pg.click("#minimeta"); await pg.wait_for_timeout(500)
        print("chapters button visible:", await pg.is_visible("#chapbtn"))
        await pg.click("#chapbtn"); await pg.wait_for_timeout(600)
        labels = await pg.locator("#sheet > div > button").all_inner_texts()
        print("chapter buttons:", len(labels), "| first:", labels[0] if labels else None)
        await pg.click("#sheet > div > button >> nth=3"); await pg.wait_for_timeout(400)
        seeks = [a["position"] for c, a in T.LOG if c == "player_queues/seek"]
        print("seek after tapping chapter 4:", seeks[-1:] if seeks else None)
        await b.close()
    await rn.cleanup()
    print("errors", errs)

if __name__ == "__main__":
    asyncio.run(main())
