import asyncio,pathlib,time
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T
DELAY=[0]
orig=T.socket
async def slow(request):
    ws=web.WebSocketResponse();await ws.prepare(request);await ws.send_json({"server_version":"x"})
    import json
    async for msg in ws:
        d=json.loads(msg.data);await asyncio.sleep(DELAY[0])
        await ws.send_json({"message_id":d["message_id"],"result":T.RESULTS.get(d["command"])})
    return ws
async def main():
    app=web.Application();app.router.add_get("/ws",slow);app.router.add_get("/",lambda r:web.FileResponse(pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")))
    rn=web.AppRunner(app);await rn.setup();await web.TCPSite(rn,"127.0.0.1",8771).start()
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={"width":390,"height":780})
        await pg.goto("http://127.0.0.1:8771/");await pg.fill("#url","http://127.0.0.1:8771");await pg.fill("#token","t");await pg.click("#connect");await pg.wait_for_selector(".tile");await pg.wait_for_timeout(2500)
        DELAY[0]=2.0
        t=time.time();await pg.reload();await pg.wait_for_selector(".tile");print("home visible after reload with 2s-slow server: %.2fs"%(time.time()-t))
        print("mini player title:",await pg.inner_text("#minititle"))
        await b.close()
    await rn.cleanup()
asyncio.run(main())
