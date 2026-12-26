"""Pins, queue saving, bookmarks, car mode, filters, sorting, text size,
listening stats and the likes mix."""
import asyncio, json, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")
BOOK = {"item_id": "b1", "provider": "internet_archive", "name": "Pride and Prejudice",
        "uri": "internet_archive://audiobook/b1", "media_type": "audiobook", "authors": ["Jane Austen"],
        "duration": 43000, "resume_position_ms": 3600000,
        "metadata": {"chapters": [{"position": i + 1, "name": f"Chapter {i + 1}", "start": i * 1800, "end": (i + 1) * 1800} for i in range(6)]}}
T.RESULTS.update({
    "music/item_by_uri": BOOK,
    "music/audiobooks/library_items": [{**BOOK, "provider": "library", "fully_played": False}],
    "player_queues/all": [{**T.QUEUE, "current_item": {"queue_item_id": "b1", "name": BOOK["name"], "duration": BOOK["duration"], "media_item": BOOK}}],
})

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8782).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 780})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8782/")
        await pg.fill("#url", "http://127.0.0.1:8782"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_timeout(900)

        # 1. Pin to Home from the tile menu.
        await pg.locator("#main .tile").first.click(button="right"); await pg.wait_for_timeout(400)
        await pg.click("#sheet >> text=Pin to Home"); await pg.wait_for_timeout(600)
        print("pinned shelf:", await pg.is_visible("#main >> text=Pinned"), "| stored:", len(json.loads(await pg.evaluate("localStorage.getItem('mafioso.pins')||'[]'"))))

        # 2. Save the queue as a playlist.
        await pg.click("#minimeta"); await pg.wait_for_timeout(400)
        await pg.click("#queuebtn"); await pg.wait_for_timeout(700)
        await pg.click("[aria-label='Save queue as a playlist']"); await pg.wait_for_timeout(400)
        await pg.fill("#sheet input.field", "Road trip 2"); await pg.click("#sheet button.primary"); await pg.wait_for_timeout(600)
        saved = [a.get("name") for c, a in T.LOG if c == "music/playlists/create_playlist"]
        added = [len(a.get("uris", [])) for c, a in T.LOG if c == "music/playlists/add_playlist_tracks"]
        print("saved playlist:", saved, "| tracks added:", added)

        # 3. Bookmark a spot, then see it listed.
        await pg.click("#minimeta"); await pg.wait_for_timeout(400)
        await pg.click("#chapbtn"); await pg.wait_for_timeout(500)
        await pg.click("#sheet >> text=Bookmark this spot"); await pg.wait_for_timeout(400)
        marks = json.loads(await pg.evaluate("localStorage.getItem('mafioso.bookmarks')||'[]'"))
        await pg.click("#chapbtn"); await pg.wait_for_timeout(500)
        print("bookmark stored:", [(m["label"], m["pos"]) for m in marks], "| shown in sheet:", await pg.is_visible("#sheet >> text=Bookmarks"))

        # 4. Car mode toggles the big-control layout.
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
        await pg.click("#carbtn"); car_on = await pg.evaluate("document.getElementById('now').classList.contains('car')")
        await pg.click("#carbtn"); car_off = await pg.evaluate("document.getElementById('now').classList.contains('car')")
        print(f"car mode: on={car_on}, off after second tap={not car_off}")
        await pg.click("#closenow"); await pg.wait_for_timeout(300)

        # 5. Filters and sorting.
        await pg.click("nav [data-v=audiobooks]"); await pg.wait_for_timeout(700)
        print("audiobook filters:", await pg.locator("#main .chips button").all_inner_texts())
        await pg.click("nav [data-v=library]"); await pg.wait_for_timeout(700)
        await pg.click("#main >> text=Recently added"); await pg.wait_for_timeout(600)
        print("library sorted by recent:", any(a.get("order_by") == "timestamp_added_desc" for c, a in T.LOG if c.endswith("library_items")))

        # 6. Text size applies zoom.
        await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(500)
        await pg.click("[aria-label='Playback settings']"); await pg.wait_for_timeout(700)
        await pg.locator(".set", has_text="Text size").get_by_role("button", name="Large", exact=True).click(); await pg.wait_for_timeout(300)
        print("text size:", await pg.evaluate("localStorage.getItem('mafioso.text')"), "| zoom:", await pg.evaluate("document.documentElement.style.zoom"))

        # 7. Stats feed the Most played shelf and the settings summary.
        await pg.evaluate("addStat({title:'Test tune',artist:'Test band'});addStat({title:'Test tune',artist:'Test band'});addStat({title:'Other',artist:'Someone'})")
        await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(700)
        print("most played shows:", await pg.is_visible("#main >> text=Most played"), "| tune listed:", await pg.is_visible("#main >> text=Test tune"))
        await pg.click("[aria-label='Playback settings']"); await pg.wait_for_timeout(700)
        print("stats summary:", (await pg.locator(".set", has_text="Listening stats").inner_text()).splitlines()[1])

        # 8. The likes mix creates a playlist and plays it.
        await pg.locator(".set", has_text="Make a mix").locator("button").click(); await pg.wait_for_timeout(800)
        played = [a.get("media") for c, a in T.LOG if c == "player_queues/play_media" and str(a.get("media", "")).startswith("library://playlist")]
        print("mix played:", bool(played))
        await b.close()
    await rn.cleanup()
    print("errors", errs)

if __name__ == "__main__":
    asyncio.run(main())
