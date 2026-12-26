import asyncio,pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T
T.RESULTS.update({"music/item_by_uri":{**T.ALBUMS[0],"year":1997,"metadata":{"label":"Demo Records"}},"music/artists/artist_albums":T.ALBUMS})
for a in T.ALBUMS: a["artists"]=[{"item_id":"7","provider":"library","name":"Demo Artist","media_type":"artist"}]
async def main():
    app=web.Application();app.router.add_get("/ws",T.socket);app.router.add_get("/",lambda r:web.FileResponse(pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")))
    rn=web.AppRunner(app);await rn.setup();await web.TCPSite(rn,"127.0.0.1",8772).start()
    async with async_playwright() as p:
        b=await p.chromium.launch();ctx=await b.new_context(viewport={"width":390,"height":780},has_touch=True,is_mobile=True);pg=await ctx.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8772/");await pg.fill("#url","http://127.0.0.1:8772");await pg.fill("#token","t");await pg.click("#connect");await pg.wait_for_timeout(900)
        # press and hold an album tile with a finger
        tile=pg.locator(".tile").filter(has_text="Demo album 1").first
        await tile.scroll_into_view_if_needed();bx=await tile.bounding_box()
        cdp=await ctx.new_cdp_session(pg);x,y=bx["x"]+40,bx["y"]+40
        await cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]});await pg.wait_for_timeout(700)
        await cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]});await pg.wait_for_timeout(600)
        print("sheet open:",await pg.is_visible("#sheet"),"| still on home:",await pg.is_visible("text=Good"))
        print("actions:",[t.strip() for t in await pg.locator("#sheet button.mi").all_inner_texts()])
        await pg.screenshot(path="hold.png")
        await pg.click("#sheet button.mi >> text=Album radio");await pg.wait_for_timeout(300)
        await tile.click();await pg.wait_for_timeout(900);print("album info:",await pg.inner_text(".albinfo"));await pg.screenshot(path="album.png",full_page=True)
        await b.close()
    await rn.cleanup()
    for c,a in T.LOG:
        if c=="player_queues/play_media":print(c,a)
    print("errors",errs)
asyncio.run(main())
