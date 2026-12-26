import asyncio,pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T
BOOK={"item_id":"b1","provider":"internet_archive","name":"Pride and Prejudice","uri":"internet_archive://audiobook/b1","media_type":"audiobook","authors":["Jane Austen"],"narrators":[{"name":"Karen Savage"}],"duration":43000,"resume_position_ms":3600000,
 "metadata":{"description":"<p>Free LibriVox recording.</p>","chapters":[{"position":i+1,"name":f"Chapter {i+1}","start":i*1800,"end":(i+1)*1800} for i in range(6)]}}
T.RESULTS.update({"music/search":{"audiobooks":[BOOK]},"music/item_by_uri":BOOK,"music/audiobooks/library_items":[{**BOOK,"provider":"library"}],"music/library/add_item":{**BOOK,"provider":"library"},"providers":[{"type":"music","domain":"internet_archive","name":"Internet Archive","instance_id":"internet_archive","available":True}]})
async def main():
    app=web.Application();app.router.add_get("/ws",T.socket);app.router.add_get("/",lambda r:web.FileResponse(pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")))
    rn=web.AppRunner(app);await rn.setup();await web.TCPSite(rn,"127.0.0.1",8770).start()
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={"width":390,"height":780});errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8770/");await pg.fill("#url","http://127.0.0.1:8770");await pg.fill("#token","t");await pg.click("#connect");await pg.wait_for_timeout(800)
        await pg.click("nav [data-v=audiobooks]");await pg.wait_for_timeout(900);await pg.screenshot(path="books.png",full_page=True);await pg.click(".genres >> text=Horror");await pg.wait_for_timeout(700);print("genre:",await pg.inner_text("#main h2 >> nth=0"));await pg.click("text=‹ All audiobooks");await pg.wait_for_timeout(500)
        await pg.fill("#bq","pride");await pg.wait_for_timeout(900);await pg.click("#main .row .meta");await pg.wait_for_timeout(800);await pg.screenshot(path="book.png",full_page=True)
        await pg.click(".ep .meta >> nth=3");await pg.wait_for_timeout(2300)
        await pg.set_viewport_size({"width":1280,"height":760});await pg.click("nav [data-v=home]");await pg.wait_for_timeout(900);await pg.screenshot(path="desk2.png")
        await pg.click("#minimeta");await pg.wait_for_timeout(900);await pg.screenshot(path="desknow.png")
        await b.close()
    await rn.cleanup()
    for c,a in T.LOG:
        if c in("player_queues/play_media","player_queues/seek","music/search"):print(c,a)
    print("errors",errs)
asyncio.run(main())
