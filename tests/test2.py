"""Drive the redesigned app against a stand-in Music Assistant websocket."""
import asyncio, json, pathlib, time
from aiohttp import web
from playwright.async_api import async_playwright

LOG = []
def item(n, name, kind, **kw):
    return {"item_id": str(n), "provider": "library", "name": name, "uri": f"library://{kind}/{n}", "media_type": kind, **kw}
ART = [{"name": "Demo Artist"}]
TRACKS = [item(n, f"Demo song {n}", "track", artists=ART) for n in range(1, 7)]
ALBUMS = [item(n, f"Demo album {n}", "album", artists=ART) for n in range(1, 5)]
LISTS = [item(9, "Demo mix", "playlist", is_editable=True)]
RADIOS = [item(n, f"Demo station {n}", "radio") for n in range(1, 4)]
ITEMS = [{"queue_item_id": f"i{n}", "name": f"Demo song {n}", "duration": 180, "media_item": TRACKS[n - 1]} for n in range(1, 7)]
PLAYER = {"player_id": "k", "name": "Kitchen", "available": True, "playback_state": "playing", "volume_level": 20, "active_source": "k",
          "current_media": {"title": "Demo song 2", "artist": "Demo Artist", "duration": 180, "elapsed_time": 12,
                            "elapsed_time_last_updated": time.time(), "palette": {"accent": [240, 120, 90], "background_dark": [50, 20, 45]}}}
QUEUE = {"queue_id": "k", "items": 6, "current_index": 1, "index_in_buffer": 1, "state": "playing", "elapsed_time": 12,
         "elapsed_time_last_updated": time.time(), "shuffle_enabled": False, "repeat_mode": "off", "current_item": ITEMS[1]}
RESULTS = {"players/all": [PLAYER], "player_queues/all": [QUEUE], "music/recently_played_items": TRACKS + ALBUMS,
           "music/radios/library_items": RADIOS, "music/playlists/library_items": LISTS, "music/albums/library_items": ALBUMS,
           "music/artists/library_items": [], "music/tracks/library_items": TRACKS, "music/recommendations": [],
           "music/search": {"tracks": TRACKS, "albums": ALBUMS}, "music/albums/album_tracks": TRACKS,
           "music/playlists/playlist_tracks": TRACKS, "player_queues/items": ITEMS, "music/browse": [],
           "music/item_by_uri": TRACKS[1], "music/playlists/create_playlist": LISTS[0], "music/artists/top_tracks": TRACKS, "music/artists/artist_albums": ALBUMS, "config/player_queues/get_value": "global", "config/core/get_value": 8, "providers": [{"type":"music","domain":"pandora","name":"Pandora","instance_id":"pandora--a1"},{"type":"music","domain":"radiobrowser","name":"RadioBrowser","instance_id":"radiobrowser"},{"type":"player","domain":"sonos_s1","name":"S1","instance_id":"sonos_s1"}]}

async def socket(request):
    ws = web.WebSocketResponse(); await ws.prepare(request); await ws.send_json({"server_version": "stand-in"})
    async for msg in ws:
        d = json.loads(msg.data); LOG.append((d["command"], d.get("args", {})))
        await ws.send_json({"message_id": d["message_id"], "result": RESULTS.get(d["command"])})
    return ws

async def main():
    app = web.Application()
    app.router.add_get("/ws", socket)
    app.router.add_get("/", lambda r: web.FileResponse(pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")))
    runner = web.AppRunner(app); await runner.setup(); await web.TCPSite(runner, "127.0.0.1", 8766).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 390, "height": 780})
        errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto("http://127.0.0.1:8766/")
        await page.fill("#url", "http://127.0.0.1:8766"); await page.fill("#token", "t"); await page.click("#connect")
        w = lambda ms=500: page.wait_for_timeout(ms)
        await w(900); await page.screenshot(path="home.png")
        await page.click("#minimeta"); await w(900); await page.screenshot(path="np.png")
        await page.route("https://lrclib.net/**", lambda r: r.fulfill(json=[{"duration": 180, "syncedLyrics": "\n".join(f"[00:{n*4:02d}.00] Made-up line {n}" for n in range(15))}], headers={"Access-Control-Allow-Origin": "*"}))
        await page.click("#lyrbtn"); await w(1200); print("lyric:", await page.inner_text("#lyrics p.on")); await page.click("#lyrbtn")
        await page.click("#sleepbtn"); await page.click("text=15 minutes"); await w()
        await page.click("#heart"); await w()
        await page.click("#queuebtn"); await w()
        await page.click("main [aria-label=Back]"); await w()
        await page.click("nav [data-v=home]"); await w(); await page.click("[aria-label='Playback settings']"); await w(600); await page.screenshot(path="settings.png")
        await page.click(".set .sw >> nth=0"); await page.click(".set >> text=Smart (beat-matched)"); await page.click(".set >> text=1.25×"); await w()
        await page.click("nav [data-v=home]"); await page.click(".fakesearch"); await page.fill("#q", "demo"); await w(900)
        await page.click("#main .row .act"); await page.click("text=Add to playlist"); await w(); await page.click("#sheet >> text=Demo mix"); await w()
        await page.click("nav [data-v=library]"); await w(); await page.click("#main .row .meta"); await w()
        await page.screenshot(path="detail.png")
        await page.click("#main .row .meta >> nth=2"); await w()
        await page.go_back(); await w()
        await page.click("[aria-label='New playlist']"); await page.fill("#plname", "Road trip"); await page.click("#plcreate"); await w()
        await page.click("#miniplay"); await page.click("#minimeta"); await page.click("#spk"); await w()
        await page.click("#sheet >> text=Kitchen"); await page.click("#closenow"); await w()
        await page.set_viewport_size({"width": 1280, "height": 760}); await page.click("nav [data-v=home]"); await w(900)
        await page.screenshot(path="desk.png")
        await page.click("#main .tile", button="right"); await w(); await page.screenshot(path="ctx.png")
        await page.click("#sheet >> text=Album info"); await w(); await page.screenshot(path="info.png"); await page.keyboard.press("Escape")
        await page.mouse.click(5,5); await page.click("nav [data-v=home]"); await w()
        await page.click("#dsrc .srcpick"); await page.click("#sheet >> text=Pandora"); await w(); await page.click(".tabs >> text=Albums"); await w(); await page.screenshot(path="desktabs.png")
        await page.click("#dsrc .srcpick"); await page.click("#sheet >> text=YouTube Music"); await w(); print("toast:", await page.inner_text("#toast"))
        await page.fill("#dq","demo"); await w(900); await page.screenshot(path="desksearch.png")
        await page.click("#main .row", button="right"); await page.click("#sheet >> text=Song radio"); await w()
        await page.click("#main .row .meta"); await w()
        await page.goto("http://127.0.0.1:8766/?app=1"); await w(900); await page.click("nav [data-v=home]"); await w(); await page.screenshot(path="appwide.png")
        await page.set_viewport_size({"width": 390, "height": 780}); await w(); await page.click(".tabs >> text=Albums"); await w(); await page.screenshot(path="phonetabs.png")
        await page.click("#main .srcpick"); await page.click("#sheet >> text=All sources"); await w()
        await b.close()
    await runner.cleanup()
    seen = {}
    for c, a in LOG:
        if (c.endswith("library_items") and "provider" in a) or c.startswith(("config/player_queues/save","player_queues/crossfade","player_queues/set_playback","player_queues/play", "music/favorites", "music/playlists/add", "music/playlists/create", "players/cmd")):
            print(c, a)
    print("errors", errors)

if __name__=="__main__": asyncio.run(main())
