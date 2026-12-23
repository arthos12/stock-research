# -*- coding: utf-8 -*-
"""
知行 App L1 逻辑回归测试（Playwright 跑 index.html，不依赖安卓）
用法：D:/project/.venv/Scripts/python.exe D:/project/zhixing/tests/test_logic.py
覆盖：4 Tab 渲染 / 日课增删打勾持久化 / 收件箱直发与删除 / 待定事项定缓砍 /
      校准按周 upsert 与空值拦截 / 里程碑随模式收缩 / 顶栏 slogan / 导出不含 Key。
退出码 0=全过；断言失败打印 FAILED 并 exit 1。
"""
import sys, json
from playwright.sync_api import sync_playwright

URL = "file:///D:/project/zhixing/index.html"
results = []
def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (" | " + str(extra) if extra and not cond else ""))

def tab(page, v):
    page.click(f'#tabbar button[data-v="{v}"]')

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(accept_downloads=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(URL)
    page.wait_for_timeout(600)

    # 1. 启动 + slogan + 4 Tab
    check("启动 0 pageerror（前 6 秒）", len(errors) == 0, errors)
    check("顶栏干净（无 slogan/日期行）", "帮助您提升认知" not in page.locator("header").inner_text() and "本地优先" not in page.locator("header").inner_text())
    check("Tab 数量为 3", page.locator("#tabbar button").count() == 4)
    for v, t in [("today","今日"),("cog","认知"),("calib","校准")]:
        tab(page, v); page.wait_for_timeout(120)
        check(f"Tab {v} 可切换且标题渲染", page.locator(f"#v-{v}.on").count() == 1 and t in page.locator(f"#v-{v}").inner_text())
    check("今日页含待定", "待定事项" in page.locator("#v-today").inner_text())
    check("目标Tab存在且含三级", page.locator('#tabbar button[data-v="goal"]').count() == 1 and "目标" in page.locator("#v-goal").inner_text() and "任务和目标" in page.locator("#v-goal").inner_text())
    check("顶栏无文字标题", "知行 KnowAct" not in page.locator("header.hd").inner_text())

    # 2. 日课：添加 / 打勾 / 删除 / 计数
    tab(page, "today")
    n0 = page.locator("#mustList .chk").count()
    page.fill("#mustNew", "冥想 10min"); page.click('#v-today button:has-text("添加")')
    page.wait_for_timeout(150)
    check("日课添加后出现", page.locator("#mustList .chk").count() == n0 + 1)
    check("日课计数更新", page.inner_text("#stDone") == f"0/{n0+1}", page.inner_text("#stDone"))
    page.locator("#mustList .chk", has_text="冥想").first.click()
    page.wait_for_timeout(150)
    check("日课打勾完成态", page.inner_text("#stDone") == f"1/{n0+1}", page.inner_text("#stDone"))
    page.locator("#mustList .chk", has_text="冥想").first.locator(".xbtn").click()
    page.wait_for_timeout(150)
    check("日课删除后消失", page.locator("#mustList .chk").count() == n0)
    check("删除后计数回落", page.inner_text("#stDone") == f"0/{n0}", page.inner_text("#stDone"))

    # 3. 收件箱（认知页唯一输入入口）：直发 → 列表可见可删
    tab(page, "cog"); page.wait_for_timeout(150)
    page.fill("#inboxTxt", "L1 测试碎片 A")
    page.click('#v-cog button:has-text("丢进收件箱")')
    page.wait_for_timeout(150)
    check("碎片进入收件箱列表", page.locator("#inboxList .ibx", has_text="L1 测试碎片 A").count() == 1)
    page.locator("#inboxList .ibx", has_text="L1 测试碎片 A").first.locator(".xbtn").click()
    page.wait_for_timeout(150)
    check("碎片可删除", page.locator("#inboxList .ibx", has_text="L1 测试碎片 A").count() == 0)

    # 3b. 认知条目：手动新增 / 升级(种子→消化中) / 编辑 / 删除
    page.fill("#entryNew", "L1 认知条目 Q")
    page.click('#v-cog button:has-text("加入")'); page.wait_for_timeout(150)
    check("手动新增认知进种子", page.locator("#seedList .e-card", has_text="L1 认知条目 Q").count() == 1)
    page.once("dialog", lambda d: d.accept("L1 升级笔记"))
    page.locator("#seedList .e-card", has_text="L1 认知条目 Q").first.locator('button:has-text("升级")').click()
    page.wait_for_timeout(150)
    check("升级后移到消化中", page.locator("#digestList .e-card", has_text="L1 认知条目 Q").count() == 1)
    check("升级笔记已写入", "L1 升级笔记" in page.inner_text("#digestList"))
    page.once("dialog", lambda d: d.accept("L1 修改后文本"))
    page.locator("#digestList .e-card", has_text="L1 认知条目 Q").first.locator('button:has-text("编辑")').click()
    page.wait_for_timeout(150)
    check("编辑认知生效", page.locator("#digestList .e-card", has_text="L1 修改后文本").count() == 1)
    page.once("dialog", lambda d: d.accept())
    page.locator("#digestList .e-card", has_text="L1 修改后文本").first.locator('button:has-text("删")').click()
    page.wait_for_timeout(150)
    check("删除认知条目", page.locator("#digestList .e-card", has_text="L1 修改后文本").count() == 0)

    # 4. 待定事项（今日页）：新增 / 砍 / 缓(移队尾) / 定
    tab(page, "today"); page.wait_for_timeout(150)
    d0 = page.locator("#decideList .row").count()
    page.fill("#decNew", "L1 待定 X")
    page.click('#v-today button:has-text("加入")'); page.wait_for_timeout(150)
    check("待定新增出现", page.locator("#decideList .row").count() == d0 + 1)
    row = page.locator("#decideList .row", has_text="L1 待定 X").first
    row.locator('button:has-text("砍")').click(); page.wait_for_timeout(150)
    check("砍后移除", page.locator("#decideList .row", has_text="L1 待定 X").count() == 0)
    page.fill("#decNew", "L1 待定 Y"); page.click('#v-today button:has-text("加入")'); page.wait_for_timeout(150)
    page.fill("#decNew", "L1 待定 Z"); page.click('#v-today button:has-text("加入")'); page.wait_for_timeout(150)
    page.locator("#decideList .row", has_text="L1 待定 Y").first.locator('button:has-text("缓")').click()
    page.wait_for_timeout(150)
    rows = page.locator("#decideList .row .t").all_inner_texts()
    check("缓后挪到队尾", rows[-1].strip().startswith("L1 待定 Y"), rows)
    page.locator("#decideList .row", has_text="L1 待定 Z").first.locator('button:has-text("定")').click()
    page.wait_for_timeout(150)
    check("定后移除", page.locator("#decideList .row", has_text="L1 待定 Z").count() == 0)

    # 5. 校准：upsert + 空值拦截
    tab(page, "calib"); page.wait_for_timeout(150)
    c0 = page.locator("#calibHist .row").count()
    page.fill("#cbNav", "+2.1"); page.fill("#cbExec", "4/5"); page.fill("#cbBlind", "0")
    page.click('#v-calib button:has-text("保存本周")'); page.wait_for_timeout(150)
    check("校准保存产生历史", page.locator("#calibHist .row").count() == c0 + 1)
    page.fill("#cbNav", "+3.3")
    page.click('#v-calib button:has-text("保存本周")'); page.wait_for_timeout(150)
    check("同周再存为更新而非新增(upsert)", page.locator("#calibHist .row").count() == c0 + 1)
    check("upsert 后显示新值", "+3.3" in page.inner_text("#calibHist"), page.inner_text("#calibHist"))
    page.fill("#cbNav", ""); page.fill("#cbExec", ""); page.fill("#cbBlind", "")
    page.click('#v-calib button:has-text("保存本周")'); page.wait_for_timeout(150)
    check("全空保存被拦截", "至少填一项" in page.inner_text("#toast"), page.inner_text("#toast"))

    # 6. 模式收缩里程碑
    page.click('#modeSeg button[data-m="min"]'); page.wait_for_timeout(150)
    n_min = page.locator("#msList .ms-row").count()
    page.click('#modeSeg button[data-m="normal"]'); page.wait_for_timeout(150)
    n_normal = page.locator("#msList .ms-row").count()
    check("保命模式里程碑收缩(2<5)", n_min == 2 and n_normal == 5, f"min={n_min} normal={n_normal}")
    page.click('#modeSeg button[data-m="normal"]'); page.wait_for_timeout(100)

    # 7. 导出不含 Key
    tab(page, "today")
    page.click('button[aria-label="设置"]'); page.wait_for_timeout(400)
    with page.expect_download(timeout=4000) as dl:
        page.click('button:has-text("导出 JSON")')
    payload = json.loads(dl.value.path() and open(dl.value.path(), encoding="utf-8").read())
    check("导出 JSON 可解析", isinstance(payload, dict))
    check("导出不含 API Key", payload["settings"]["ai"].get("key", "") == "")
    check("导出含日课清单", len(payload.get("must", [])) >= 2)
    page.evaluate("closeSheet()"); page.wait_for_timeout(300)

    # 8. 持久化：reload 后全在
    page.reload(); page.wait_for_timeout(600)
    check("reload 0 pageerror", len(errors) == 0, errors)
    check("reload 后校准历史仍在", page.locator("#calibHist .row").count() == c0 + 1)
    check("reload 后待定 Y 仍在(缓过)", page.locator("#decideList .row", has_text="L1 待定 Y").count() == 1)
    tab(page, "today"); page.wait_for_timeout(150)
    check("reload 后日课默认项仍在", page.locator("#mustList .chk").count() >= 2)

    ctx.close()

fails = [n for n, ok in results if not ok]
print(f"\n===== {len(results)-len(fails)}/{len(results)} PASS =====")
if fails:
    print("FAILED:", "; ".join(fails)); sys.exit(1)
