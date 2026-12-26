import asyncio, pathlib, time
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T
POD={"item_id":"p1","provider":"itunes_podcasts--x","name":"Demo Podcast","uri":"itunes_podcasts--x://podcast/p1","media_type":"podcast","publisher":"Demo Network"}
EPS=[{"item_id":f"e{n}","provider":"itunes_podcasts--x","name":f"Episode {n}: a fairly long title about something","uri":f"itunes_podcasts--x://podcast_episode/e{n}","media_type":"podcast_episode","position":n,"duration":3600,
      "podcast":POD,"fully_played":n==1,"resume_position_ms":1200000 if n==3 else None,"metadata":{"release_date":f"2026-1{n%3}-0{n}T00:00:00","description":"<p>Show notes for this demo episode.</p>"}} for n in range(1,6)]
T.RESULTS.update({"music/search":{"tracks":[{**T.TRACKS[0],"provider_mappings":[{"provider_instance":"yt","audio_format":{"content_type":"opus","bit_rate":128}}]},{**T.TRACKS[1],"name":"Lossless song","provider_mappings":[{"provider_instance":"rp","audio_format":{"content_type":"flac","sample_rate":96000,"bit_depth":24}}]}],"podcasts":[POD]},"music/podcasts/podcast_episodes":EPS,"music/podcasts/library_items":[],"music/library/add_item":{**POD,"provider":"library","item_id":"9"}})
async def main():
    app=web.Application();app.router.add_get("/ws",T.socket);app.router.add_get("/",lambda r:web.FileResponse(pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")))
    rn=web.AppRunner(app);await rn.setup();await web.TCPSite(rn,"127.0.0.1",8768).start()
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={"width":390,"height":780});errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8768/");await pg.fill("#url","http://127.0.0.1:8768");await pg.fill("#token","t");await pg.click("#connect");await pg.wait_for_timeout(800)
        await pg.click(".fakesearch");await pg.fill("#q","demo");await pg.wait_for_timeout(900);print("first result:",await pg.inner_text("#main .row .t >> nth=0"),"|",await pg.inner_text("#main .row .s >> nth=0"));await pg.click("nav [data-v=podcasts]");await pg.wait_for_timeout(500);await pg.screenshot(path="podtab.png");await pg.fill("#pq","demo");await pg.wait_for_timeout(900)
        await pg.click("#main .row .meta");await pg.wait_for_timeout(800);await pg.screenshot(path="podcast.png")
        await pg.click("text=Follow");await pg.wait_for_timeout(400);print("follow:",await pg.inner_text(".ghost"))
        await pg.click(".tabs >> text=Unplayed");await pg.wait_for_timeout(500);print("unplayed count:",await pg.locator(".ep").count())
        await pg.click(".ep .meta");await pg.wait_for_timeout(400)
        await b.close()
    await rn.cleanup()
    for c,a in T.LOG:
        if c.startswith(("music/library","player_queues/play_media","music/search")):print(c,a)
    print("errors",errs)
if __name__=="__main__": asyncio.run(main())
