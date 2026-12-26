"""iPhone UI inspection: WebKit (Safari engine) with iPhone device profiles.
Takes screenshots of the main screens and checks layout overflow, nav attachment
and tap-target sizes."""
import asyncio, pathlib
from aiohttp import web
from playwright.async_api import async_playwright
import test2 as T

PAGE = pathlib.Path("C:/Users/Rohan/Documents/CLAUDE/needledrop-export/web/index.html")
SHOTS = pathlib.Path("shots-iphone")

CHECK = """(() => {
  const out = {};
  out.pageOverflow = document.documentElement.scrollWidth - innerWidth;
  const nav = document.querySelector('nav').getBoundingClientRect();
  out.navBottomGap = Math.round(innerHeight - nav.bottom);
  const small = [];
  for (const e of document.querySelectorAll('nav button, main button, #mini button, .extras button, .ctrl button')) {
    const r = e.getBoundingClientRect();
    if (r.width && r.height && (r.width < 40 || r.height < 40)) small.push((e.id ? '#' + e.id : e.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
  }
  out.smallTargets = [...new Set(small)].slice(0, 8);
  return out;
})()"""

async def run(p, device, port):
    d = p.devices[device]
    b = await p.webkit.launch()
    ctx = await b.new_context(**d)
    pg = await ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(f"http://127.0.0.1:{port}/")
    await pg.fill("#url", f"http://127.0.0.1:{port}"); await pg.fill("#token", "t"); await pg.click("#connect")
    await pg.wait_for_timeout(1200)
    SHOTS.mkdir(exist_ok=True)
    n = device.replace(" ", "-")
    async def shot(name, check=True):
        await pg.screenshot(path=str(SHOTS / f"{n}-{name}.png"))
        if check:
            r = await pg.evaluate(CHECK)
            print(f"  {name}: overflow={r['pageOverflow']}px navGap={r['navBottomGap']}px small={r['smallTargets']}")
        else:
            print(f"  {name}: shot")
    print(f"== {device} ({d['viewport']['width']}x{d['viewport']['height']})")
    await shot("home")
    await pg.click(".fakesearch"); await pg.wait_for_timeout(300)
    await pg.fill("#q", "demo"); await pg.wait_for_timeout(900)
    await shot("search")
    await pg.click("nav [data-v=library]"); await pg.wait_for_timeout(700)
    await shot("library")
    await pg.click("nav [data-v=audiobooks]"); await pg.wait_for_timeout(700)
    await shot("audiobooks")
    await pg.click("nav [data-v=home]"); await pg.wait_for_timeout(600)
    await pg.locator("#main .tile").first.click(); await pg.wait_for_timeout(800)
    await shot("detail")
    await pg.locator(".heroact .act").last.click(); await pg.wait_for_timeout(400)
    await shot("menu")
    await pg.mouse.click(5, 5); await pg.wait_for_timeout(300)
    await pg.click("#minimeta"); await pg.wait_for_timeout(400)
    await shot("nowplaying")
    await pg.click("#carbtn"); await pg.wait_for_timeout(300)
    await shot("car")
    await pg.click("#carbtn"); await pg.click("#closenow"); await pg.wait_for_timeout(300)
    await pg.click("[aria-label='Playback settings']"); await pg.wait_for_timeout(700)
    await shot("settings")
    print("  errors:", errs)
    await b.close()
    return errs

async def main():
    app = web.Application()
    app.router.add_get("/ws", T.socket)
    app.router.add_get("/", lambda r: web.FileResponse(PAGE))
    rn = web.AppRunner(app); await rn.setup(); await web.TCPSite(rn, "127.0.0.1", 8783).start()
    async with async_playwright() as p:
        for dev in ("iPhone 13", "iPhone SE"):
            await run(p, dev, 8783)
    await rn.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
