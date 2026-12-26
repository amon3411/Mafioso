"""Focused checks for the app: playlist numbering, header alignment, search cache
(incl. after reload), lyrics cache, optimistic play, reconnect banner, sheet focus
and prefetch on hover."""
import asyncio, json, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")

async def socket(request):
    ws = web.WebSocketResponse(); await ws.prepare(request)
    await ws.send_json({"server_version": "stand-in"})
    async for msg in ws:
        d = json.loads(msg.data); T.LOG.append((d["command"], d.get("args", {})))
        if d["command"] == "player_queues/play_media":
            await asyncio.sleep(2)  # pretend the speaker is slow to accept the song
        try:
            await ws.send_json({"message_id": d["message_id"], "result": T.RESULTS.get(d["command"])})
        except Exception:
            break
    return ws

async def main():
    app = web.Application()
    app.router.add_get("/ws", socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8775).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 760})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        lyr_req = []
        pg.on("request", lambda r: lyr_req.append(r.url) if "lrclib" in r.url else None)
        await pg.route("https://lrclib.net/**", lambda r: r.fulfill(json=[{"duration": 180, "syncedLyrics": "\n".join(f"[00:{n*4:02d}.00] Made-up line {n}" for n in range(15))}], headers={"Access-Control-Allow-Origin": "*"}))
        await pg.goto("http://127.0.0.1:8775/")
        await pg.fill("#url", "http://127.0.0.1:8775"); await pg.fill("#token", "t"); await pg.click("#connect")
        await pg.wait_for_selector(".tile"); await pg.wait_for_timeout(600)

        # 1. Prefetch: hovering an album tile asks for its tracks before any click.
        album_hits = lambda: sum(1 for c, a in T.LOG if c == "music/albums/album_tracks" and a.get("item_id") == "4")
        before = album_hits()
        await pg.locator("#main .tile").filter(has_text="Demo album 4").first.hover(); await pg.wait_for_timeout(500)
        print(f"album 4 track calls: before hover={before}, after hover={album_hits()}")

        # 2. Playlist detail: every row numbered, header aligned with the rows.
        await pg.click("text=Demo mix"); await pg.wait_for_timeout(700)
        print("playlist numbers:", await pg.locator("#main .tno").all_inner_texts())
        hx = (await pg.locator(".ttab .c2").bounding_box())["x"]
        rx = (await pg.locator("#main .row .t").first.bounding_box())["x"]
        print(f"header title x={hx:.1f} row title x={rx:.1f}")

        # 3. Search cache: repeats are free, even after a reload (kept on disk).
        def searches(term):
            return sum(1 for c, a in T.LOG if c == "music/search" and a.get("search_query") == term)
        await pg.fill("#dq", "demo"); await pg.wait_for_timeout(1300)
        first = searches("demo")
        await pg.reload(); await pg.wait_for_timeout(900); await pg.click("nav [data-v=home]"); await pg.wait_for_selector(".tile"); await pg.wait_for_timeout(500)
        await pg.fill("#dq", "demo"); await pg.wait_for_timeout(300)
        print(f"server searches for 'demo': before reload={first}, after reload={searches('demo')}")

        # 4. Lyrics cache: the second lookup never leaves the device.
        await pg.click("#minimeta"); await pg.wait_for_timeout(500)
        await pg.click("#lyrbtn"); await pg.wait_for_timeout(800)
        n1 = len(lyr_req)
        await pg.click("#lyrbtn"); await pg.click("#lyrbtn"); await pg.wait_for_timeout(400)
        print(f"lrclib requests: first open={n1}, reopen={len(lyr_req)}")
        await pg.click("#lyrbtn"); await pg.click("#closenow"); await pg.wait_for_timeout(300)

        # 5. Optimistic play: title and pause icon appear before the speaker answers.
        await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(500)
        await pg.click(".tabs >> text=Songs"); await pg.wait_for_timeout(700)
        await pg.click("#main .row .meta >> nth=0"); await pg.wait_for_timeout(250)
        early = await pg.inner_text("#minititle")
        pause = "M6 5h4v14H6" in await pg.inner_html("#miniplay")
        print(f"right after tap: {early!r} (pause icon: {pause})")
        await pg.wait_for_timeout(2300)

        # 6. Reconnect banner appears when the socket drops and hides when it is back.
        await pg.evaluate("ws.close()"); await pg.wait_for_timeout(400)
        shown = await pg.is_visible("#conn")
        await pg.wait_for_timeout(3000)
        print(f"reconnect banner: shown after drop={shown}, hidden after reconnect={not await pg.is_visible('#conn')}")

        # 7. Sheet is a dialog, takes focus, and gives it back on Escape.
        await pg.locator("#main .row").first.click(button="right"); await pg.wait_for_timeout(400)
        role = await pg.get_attribute("#sheet > div", "role")
        inside = await pg.evaluate("document.getElementById('sheet').contains(document.activeElement)")
        await pg.keyboard.press("Escape"); await pg.wait_for_timeout(250)
        back = await pg.evaluate("document.activeElement?.tagName")
        print(f"sheet role={role}, focus inside={inside}, after Escape active={back}")

        await b.close()
    await rn.cleanup()
    print("errors", errs)

if __name__ == "__main__":
    asyncio.run(main())
