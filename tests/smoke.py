#!/usr/bin/env python3
"""瀏覽器冒煙測試（Playwright）。用法：python3 build.py && python3 tests/smoke.py
檢查桌機(1400px)與手機(400px)：無 JS 錯誤、台灣史三層下鑽、與李登輝線互通、返回按鈕、
李登輝分頁（總覽圖＋年表同頁）、背景專題連結、圖表縮放。"""
import os, sys, pathlib
from playwright.sync_api import sync_playwright

URL = "file://" + str(pathlib.Path(__file__).resolve().parent.parent / "index.html")
fails = []


def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info and not cond else ""))
    if not cond:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
    for w, h, n in [(1400, 900, "桌機"), (400, 850, "手機")]:
        if len(sys.argv) > 1 and n not in sys.argv[1:]:  # 可只跑一種寬度：python3 tests/smoke.py 手機
            continue
        errs = []
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(500)
        ev = lambda s: pg.evaluate(s)
        check(f"{n} 預設為台灣史", ev("state.view") == "history")
        check(f"{n} 8 個時期方塊", pg.locator(".hb").count() == 8)
        check(f"{n} 全期泳道圖有色條、時期色帶與事件", pg.locator("#lcAll .lc-barg").count() >= 6 and pg.locator("#lcAll .lc-band [data-band]").count() == 7 and ev("lcAll.order.length") > 20)
        check(f"{n} 全期圖放不下的事件合併成 +N", pg.locator("#lcAll .lc-cl").count() >= 1)
        # 全期圖事件 → 開啟時期並選到事件
        pg.evaluate("document.querySelector('#lcAll .lc-it').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        check(f"{n} 點全期圖事件會開啟該時期並選事件", ev("/^p\\d$/.test(state.hp)") and ev("!!state.hsel"))
        ev("hallOpen('p3',HK['surrender-1945'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 日治泳道圖有事件", ev("lcP.order.length") >= 25)
        if w < 700:
            check(f"{n} 手機時期圖改為直式列表", pg.locator("#lcP .lc-list").is_visible() and pg.locator("#lcP .lc-list button.lc-row").count() >= 25)
            check(f"{n} 手機事件卡從下方滑出", ev("document.getElementById('hCard').classList.contains('open')") and pg.locator("#hCard").is_visible())
        else:
            check(f"{n} 桌機時期圖為泳道圖", pg.locator("#lcP .lc-svg").is_visible() and pg.locator("#lcP .lc-it").count() >= 10)
        check(f"{n} 事件卡含可信度標籤", pg.locator("#hCard .badge").count() == 1)
        # 背景專題 + 返回
        ev("lcP.opt.onSelect(H.find(h=>h.t.includes('霧社')).id,true)"); pg.wait_for_timeout(200)
        check(f"{n} 事件卡有前一則／後一則", pg.locator("#hCard #hPrev").count() == 1 and pg.locator("#hCard #hNext").count() == 1)
        check(f"{n} 霧社卡有背景按鈕與各方稱謂", pg.locator("#hCard [data-bg]").count() == 1 and pg.locator("#hCard .alias").count() == 1)
        pg.locator("#hCard [data-bg]").first.click(); pg.wait_for_timeout(400)
        check(f"{n} 跳到背景專題且出現「回台灣史」", ev("state.view") == "background" and "回台灣史" in pg.inner_text("#backpill"))
        pg.click("#backpill"); pg.wait_for_timeout(300)
        check(f"{n} 返回後回到日治並保留選取", ev("state.view") == "history" and ev("state.hp") == "p3" and ev("!!state.hsel"))
        # 李登輝分頁
        pg.click('.tab[data-view="overview"]'); pg.wait_for_timeout(500)
        check(f"{n} 李登輝頁：總覽圖 29 個事件＋年表同頁", ev("lcOv.order.length") == 29 and pg.locator("#v-timeline").is_visible())
        ev("lcOv.opt.onSelect(lcOv.order[5].key,true)"); pg.wait_for_timeout(200)
        pg.click("#ovGo"); pg.wait_for_timeout(600)
        check(f"{n} 跳到下方年表並出現「回總覽圖」", "回總覽圖" in pg.inner_text("#backpill") and not ev("document.getElementById('backpill').hidden"))
        pg.click("#backpill"); pg.wait_for_timeout(600)
        check(f"{n} 回總覽圖後按鈕消失", ev("document.getElementById('backpill').hidden"))
        ev("location.hash='#timeline'"); pg.wait_for_timeout(300)
        check(f"{n} 舊網址 #timeline 導向李登輝頁", ev("state.view") == "overview")
        # 縮放
        pg.click('.tab[data-view="history"]'); pg.wait_for_timeout(300)
        w0 = ev("document.querySelector('#lcAll .lc-svg').getBoundingClientRect().width")
        pg.evaluate("document.querySelector('#lcAll [data-z=\"+\"]').click()")
        w1 = ev("document.querySelector('#lcAll .lc-svg').getBoundingClientRect().width")
        check(f"{n} 放大按鈕有效", w1 > w0 * 1.2, f"{w0}->{w1}")
        # --- 階段 1：事件卡新欄位、同期世界、人物、主線 ---
        check(f"{n} 資料完整性：key 不重複、rel／who／主線引用都能解析",
              ev("""(()=>{const ks=H.filter(h=>h.key).map(h=>h.key);if(new Set(ks).size!==ks.length||ks.length!==H.length)return false;
              for(const h of H){for(const r of (h.rel||[]))if(!HK[r])return false;for(const w of (h.who||[]))if(!PK[w])return false;
                for(const x of (h.why||[]).concat(h.so||[]))if(!x.t||!["d","s"].includes(x.k))return false}
              for(const t of THREADS)for(const st of t.steps){if(st.ref&&st.ref.startsWith("lee:")){if(!leeFind(st.ref))return false}else if(st.ref){if(!HK[st.ref])return false}else if(!BG.find(g=>g.id===st.bg))return false}
              return true})()"""))
        check(f"{n} 同期世界 17 則、全期圖有同期世界泳道", ev("H.filter(h=>h.ctx==='世界').length")==17 and ev("lcAll.data.lanes.some(l=>l.id==='world'&&l.items.length===17)"))
        ev("setView('history');hallOpen('p3',HK['treaty-shimonoseki-1895'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 事件卡有前因、影響與「直接／學者解釋」標示", pg.locator("#hCard .cause h4").count()>=2 and pg.locator("#hCard .kind").count()>=2)
        check(f"{n} 事件卡有相關事件按鈕", pg.locator("#hCard [data-rel]").count()>=2)
        pg.locator("#hCard [data-rel]").first.dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 點相關事件會切到該事件", ev("state.hsel")!=ev("HK['treaty-shimonoseki-1895'].id"))
        ev("setView('history');hallOpen('p3',HK['tca-1921'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 文協卡有人物與主線以外的人名按鈕", pg.locator("#hCard [data-who]").count()==2)
        pg.locator("#hCard [data-who]").first.dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 點人名進人物頁並顯示人物卡", ev("state.view")=="people" and pg.locator("#pCard").is_visible() and pg.locator("#pCard .rowr [data-h]").count()>=3)
        check(f"{n} 人物頁有「回台灣史」", "回台灣史" in pg.inner_text("#backpill"))
        pg.locator("#backpill").dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 返回後回到事件卡", ev("state.view")=="history" and ev("!!state.hsel"))
        pg.click('.tab[data-view="people"]'); pg.wait_for_timeout(200)
        check(f"{n} 人物索引 43 張", pg.locator("#pGrid .pb").count()==43)
        pg.locator("#pCard [data-h]").first.dispatch_event("click") if ev("!document.getElementById('pCard').hidden") else None
        ev("state.person='goto-shinpei';renderPeople()"); pg.wait_for_timeout(100)
        check(f"{n} 評價分歧的人物並列各方評價", pg.locator("#pCard .views li").count()>=2)
        pg.locator("#pCard [data-h]").first.dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 從人物回事件後出現「回人物」", ev("state.view")=="history" and "回人物" in pg.inner_text("#backpill"))
        pg.locator("#backpill").dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 回人物頁", ev("state.view")=="people")
        pg.click('.tab[data-view="history"]'); pg.wait_for_timeout(200)
        pg.locator("#thChips button").first.dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 主線展開 9 步", pg.locator("#thPanel .flow li").count()==9)
        pg.locator("#thPanel button[data-i]").nth(1).dispatch_event("click"); pg.wait_for_timeout(500)
        check(f"{n} 主線裡李登輝線步驟可跳到年表並可返回", ev("state.view")=="overview" and not ev("document.getElementById('backpill').hidden"))
        ev("setView('history');hallOpen('p3',HK['surrender-1945'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 日治期有「這個時期要記住的 3 件事」", pg.locator("#hKeys li").count()==3)
        ev("hallOpen('p0')"); pg.wait_for_timeout(300)
        check(f"{n} 原住民社會期有事件且不再標示待擴充", ev("!document.querySelector('.hb[data-p=p0] em').textContent.includes('事件待擴充')") and ev("lcP.order.length")>=8)
        # 教學層：搜尋、學習路徑、講課模式、台灣史翻卡
        ev("setView('history')"); pg.wait_for_timeout(200)
        pg.fill("#hs","鄭成功"); pg.wait_for_timeout(200)
        check(f"{n} 全站搜尋能找到事件與人物", pg.locator("#hsRes button").count()>=3 and "人物" in pg.inner_text("#hsRes"))
        pg.locator("#hsRes button").first.dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 點搜尋結果會開啟對應內容", ev("state.hp!==null||state.view!=='history'"))
        pg.click('.tab[data-view="history"]'); pg.fill("#hs",""); pg.dispatch_event("#hs","input")
        pg.locator("#goPath30").dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 30 分鐘路徑展開 15 步", pg.locator("#thPanel .flow li").count()==15)
        pg.locator("#goPath180").dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 3 小時路徑展開 60 步以上", pg.locator("#thPanel .flow li").count()>=60)
        ev("hallOpen('p5')"); pg.wait_for_timeout(200)
        pg.locator("#lectureBtn").dispatch_event("click"); pg.wait_for_timeout(200)
        ev("lcStep(lcP,1)"); pg.wait_for_timeout(200)
        sel0=ev("lcP.sel")
        check(f"{n} 講課模式隱藏其他區塊", ev("document.body.classList.contains('lecture')") and not pg.locator("#hBlocks").is_visible())
        pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(200)
        check(f"{n} 講課模式用方向鍵切換事件", ev("lcP.sel")!=sel0 and ev("!!state.hsel"))
        pg.locator("#lectureBtn").dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 可離開講課模式", not ev("document.body.classList.contains('lecture')"))
        pg.click('.tab[data-view="quiz"]'); pg.wait_for_timeout(200)
        pg.locator('.q-scope [data-scope="h:p2"]').dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 台灣史翻卡可選單一時期", "清領" in pg.inner_text("#quiz") or "第 1 /" in pg.inner_text("#quiz"))
        pg.locator("#flip").dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 台灣史翻卡翻開後有答案與事件卡連結", pg.locator("#qgo").count()==1 and pg.locator("#quiz .yr").count()==1)
        # 搜尋：不同寫法找到同一件事、搜得到故事內文、純數字不誤中年份
        check(f"{n} 搜尋：臺／台 視為相同", ev("siteSearch('臺北帝國大學').length===siteSearch('台北帝國大學').length&&siteSearch('臺北帝國大學').length>0"))
        check(f"{n} 搜尋：228 與二二八結果相同", ev("siteSearch('228').length===siteSearch('二二八').length&&siteSearch('228').length>=10"))
        check(f"{n} 搜尋：921 第一筆是九二一、不會找到 1921 年", ev("/九二一/.test(siteSearch('921')[0].lab)&&!siteSearch('921').some(x=>x.y===1921&&!/921(?!\\d)/.test(x.raw.replace(/1921/g,'')))"))
        check(f"{n} 搜尋：年份先列當年事件", ev("siteSearch('1949')[0].y===1949"))
        check(f"{n} 搜尋：蔣介石與蔣中正結果相同", ev("siteSearch('蔣介石').length===siteSearch('蔣中正').length&&siteSearch('蔣介石')[0].k==='人物'"))
        check(f"{n} 搜尋找得到故事", ev("siteSearch('古寧頭').some(x=>x.k==='故事')"))
        # 每則事件、人物、時期、專題都有網址；上一頁回到前一個分頁
        for hsh, cond in [("#event-tca-1921", "state.hp==='p3'&&state.hsel===HK['tca-1921'].id"), ("#person-lei-zhen", "state.view==='people'&&state.person==='lei-zhen'"),
                          ("#period-p2", "state.hp==='p2'"), ("#topic-wushe", "state.view==='background'&&document.getElementById('bg-wushe').open")]:
            pg.goto("about:blank"); pg.goto(URL + hsh); pg.wait_for_timeout(300)
            check(f"{n} 網址 {hsh} 直接開啟對應內容且保留網址", ev(cond) and ev("location.hash") == hsh, ev("location.hash"))
        pg.goto("about:blank"); pg.goto(URL); pg.wait_for_timeout(300)
        pg.click('.tab[data-view="people"]'); pg.wait_for_timeout(150); pg.click('.tab[data-view="quiz"]'); pg.wait_for_timeout(150)
        pg.go_back(); pg.wait_for_timeout(250)
        check(f"{n} 上一頁回到前一個分頁", ev("state.view") == "people")
        ev("gotoH(HK['tca-1921'])"); pg.wait_for_timeout(150); ev("hSelect(HK['wushe-1930'].id,true)"); pg.wait_for_timeout(150)
        check(f"{n} 點事件會更新網址", ev("location.hash") == "#event-wushe-1930")
        pg.go_back(); pg.wait_for_timeout(250)
        check(f"{n} 同一時期連續點事件不堆疊上一頁", ev("state.view") == "people")
        # 講課模式：事件卡在畫面內，跨時期接續
        ev("setView('history');hallOpen('p1');setLecture(true)"); pg.wait_for_timeout(300)
        for _ in range(3):
            pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(80)
        check(f"{n} 講課模式事件標題在畫面內", ev("(r=>r.top>=0&&r.bottom<innerHeight)(document.querySelector('#hCard h3').getBoundingClientRect())"), ev("document.querySelector('#hCard h3').getBoundingClientRect().top"))
        check(f"{n} 講課模式最小字 ≥16px", ev("Math.min(...[...document.querySelectorAll('#hCard *')].filter(e=>e.offsetParent&&[...e.childNodes].some(c=>c.nodeType===3&&c.data.trim())).map(e=>parseFloat(getComputedStyle(e).fontSize)))") >= 16)
        ev("hSelect(lcP.order[lcP.order.length-1].key)"); pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(150)
        check(f"{n} 講到最後一則會接下一個時期", ev("state.hp") == "p2" and ev("!!state.hsel"))
        ev("setLecture(false)"); pg.wait_for_timeout(100)
        ev("hallOpen('p5')"); pg.wait_for_timeout(200)
        check(f"{n} 時期故事預設只列 3 篇，其餘收合", pg.locator("#hStories>button").count() == 3 and pg.locator("#hStories details").count() == 1)
        # --- UI/UX 改善（docs/UIUX_PLAN.md）---
        ev("setView('history');state.hp=null;renderHistory();window.scrollTo(0,0)"); pg.wait_for_timeout(200)
        check(f"{n} 副標不含李登輝數字「111」", "111" not in pg.inner_text(".masthead .sub") and "從史前到今天" in pg.inner_text(".masthead .sub"))
        check(f"{n} #total 在李登輝頁且有數字", ev("!!document.querySelector('#v-overview #total')") and ev("/^\\d+$/.test(document.getElementById('total').textContent)") and ev("/^\\d+$/.test(document.getElementById('mtotal').textContent)") and ev("/^\\d+$/.test(document.getElementById('cktotal').textContent)"))
        check(f"{n} 搜尋框寬度 ≥ 容器 90%", ev("document.getElementById('hs').getBoundingClientRect().width/document.querySelector('.hsearch').getBoundingClientRect().width") >= 0.9 and ev("document.getElementById('hs').getBoundingClientRect().height") >= 44)
        check(f"{n} 「從這裡開始」三張行動卡", pg.locator(".pcards .pcard").count() == 3 and pg.locator("#goPath30 .pd").count() == 1)
        check(f"{n} 全期圖說明預設收合", ev("document.querySelector('.hallhelp').open") is False)
        check(f"{n} 時期方塊有「›」提示且有色條", ev("getComputedStyle(document.querySelector('.hb'),'::after').content").strip('"') == "›" and ev("getComputedStyle(document.querySelector('.hb')).borderTopWidth") in ("3px", "6px"))
        check(f"{n} 三步驟提示預設顯示", pg.locator("#hint3").is_visible())
        pg.click("#hintOff"); pg.wait_for_timeout(100)
        check(f"{n} 按「知道了」後提示消失", not pg.locator("#hint3").is_visible())
        pg.reload(); pg.wait_for_timeout(500)
        check(f"{n} 重新載入後提示仍不顯示", not pg.locator("#hint3").is_visible())
        fs0 = ev("parseFloat(getComputedStyle(document.body).fontSize)")
        pg.click("#fsz"); pg.wait_for_timeout(100)
        check(f"{n} 字級切換：html[data-fsz=lg] 且 body 字級變大", ev("document.documentElement.dataset.fsz") == "lg" and ev("parseFloat(getComputedStyle(document.body).fontSize)") > fs0)
        pg.reload(); pg.wait_for_timeout(400)
        check(f"{n} 字級設定重新載入後保留", ev("document.documentElement.dataset.fsz") == "lg")
        pg.click("#fsz"); pg.wait_for_timeout(100)
        check(f"{n} 字級可切回一般", ev("document.documentElement.dataset.fsz") is None and ev("parseFloat(getComputedStyle(document.body).fontSize)") == fs0)
        dis = ev("H.find(h=>h.conf==='disputed'&&h.note&&!h.ctx).key"); non = ev("H.find(h=>h.conf!=='disputed'&&h.note&&!h.ctx).key")
        ev(f"hallOpen(pOfH(HK['{dis}']).id,HK['{dis}'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 爭議事件的說明框標示「各方說法不同」", "各方說法不同" in pg.inner_text("#hCard .hnote"))
        ev(f"hallOpen(pOfH(HK['{non}']).id,HK['{non}'].id)"); pg.wait_for_timeout(300)
        check(f"{n} 非爭議事件的說明框為「補充說明」且不掛 ⚑", "補充說明" in pg.inner_text("#hCard .hnote") and "⚑" not in pg.inner_text("#hCard .hnote"))
        check(f"{n} 說明框為淡底＋左邊線", ev("getComputedStyle(document.querySelector('#hCard .hnote')).borderLeftWidth") == "3px")
        ev("state.hp=null;state.hsel=null;renderHistory();window.scrollTo(0,0)"); pg.wait_for_timeout(200)
        pg.locator("#lectureBtn").dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 講課模式：按鈕顯示「離開講課模式」、其他卡隱藏", "離開講課模式" in pg.inner_text("#lectureBtn") and ev("document.getElementById('lectureBtn').getAttribute('aria-pressed')") == "true" and not pg.locator("#goPath30").is_visible() and not pg.locator("#hint3").is_visible())
        pg.locator("#lectureBtn").dispatch_event("click"); pg.wait_for_timeout(200)
        check(f"{n} 離開講課模式後文字還原", pg.inner_text("#lectureBtn .pt") == "講課模式" and pg.locator("#goPath30").is_visible())
        # 點時期方塊不自動捲動；時期內容在畫面下方時出現「↓」提示，點提示才捲過去
        ev("state.hp=null;state.hsel=null;renderHistory();window.scrollTo(0,document.querySelectorAll('.hb')[1].getBoundingClientRect().top+scrollY-120)"); pg.wait_for_timeout(200)
        y0 = ev("scrollY")
        ev("document.querySelectorAll('.hb')[2].click()"); pg.wait_for_timeout(500)
        below = ev("document.getElementById('hPanel').getBoundingClientRect().top>innerHeight-90")
        check(f"{n} 點時期方塊後畫面不捲動", abs(ev("scrollY") - y0) < 2, (y0, ev("scrollY")))
        check(f"{n} 時期內容在下方時顯示提示", pg.locator("#downhint").is_visible() == below, below)
        if below:
            pg.locator("#downhint").click(); pg.wait_for_timeout(900)
            check(f"{n} 點提示後捲到時期內容且提示消失", ev("document.getElementById('hPanel').getBoundingClientRect().top") < 200 and not pg.locator("#downhint").is_visible())
        ev("state.hp=null;state.hsel=null;renderHistory();window.scrollTo(0,0)"); pg.wait_for_timeout(200)
        check(f"{n} 分頁分隔元素不會被當成分頁", ev("document.querySelectorAll('.tab[data-view]').length") == 7 and ev("document.querySelectorAll('.tabsep[aria-hidden=true]').length") >= 1)
        pg.click('.tab[data-view="overview"]'); pg.wait_for_timeout(400)
        if w >= 1100:
            d = ev("Math.abs(document.querySelector('#v-overview .intro').getBoundingClientRect().left-document.querySelector('.tabs').getBoundingClientRect().left)")
            check(f"{n} 李登輝頁說明左緣與分頁左緣對齊", d < 4, d)
            ev("lcOv.opt.onSelect(lcOv.order[5].key,true)"); pg.wait_for_timeout(200)
            c = ev("document.getElementById('ovCard').getBoundingClientRect().toJSON()"); g = ev("document.getElementById('lcOv').getBoundingClientRect().toJSON()")
            check(f"{n} ≥1100px 李登輝頁事件卡在圖表下方、圖表不被壓縮", c["top"] >= g["bottom"] - 2 and g["width"] >= 1300, (c, g))
        check(f"{n} 無水平捲軸", ev("document.documentElement.scrollWidth<=innerWidth"), ev("document.documentElement.scrollWidth"))
        ev("setView('history')"); pg.wait_for_timeout(200)
        if w < 700:
            check(f"{n} 手機圖例與縮放不超過兩列", ev("document.querySelector('#lcAll .lc-tools').getBoundingClientRect().height") <= 100)
        # 故事導讀：閱讀模式、站內連結與「回到故事」
        if ev("STO.length"):
            sid = ev("STO[0].id")
            pg.goto(URL + "#story-" + sid); pg.wait_for_timeout(400)
            check(f"{n} 故事網址直接開啟閱讀模式", pg.locator("#reader").is_visible() and pg.locator("#rdBody h2").count() >= 5)
            check(f"{n} 閱讀模式無水平捲軸", ev("document.getElementById('rdScroll').scrollWidth<=innerWidth"))
            bad = ev("STO.flatMap(s=>[...JSON.stringify(s).matchAll(/\\[\\[(p|h|bg):([^|\\]]+)\\|/g)].map(m=>[m[1],m[2]])).filter(([k,v])=>k==='p'?!PEOPLE.find(p=>p.id===v):k==='h'?!H.find(h=>h.t===v):!BG.find(b=>b.id===v))")
            check(f"{n} 故事內所有站內連結都存在", not bad, bad[:5])
            if pg.locator("#rdBody .rd-ln").count():
                pg.locator("#rdBody .rd-ln").first.dispatch_event("click"); pg.wait_for_timeout(400)
                check(f"{n} 點故事內連結後出現「回到故事」", pg.locator("#rdReturn").is_visible() and not pg.locator("#reader").is_visible())
                pg.click("#rdRetGo"); pg.wait_for_timeout(300)
                check(f"{n} 「回到故事」重新開啟同一篇", pg.locator("#reader").is_visible() and ev("rdCur.id") == sid)
            pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
            check(f"{n} Esc 關閉閱讀模式", not pg.locator("#reader").is_visible())
        # 教學工具：地圖、講義、測驗
        check(f"{n} 教學包資料完整（每期 8 題、4 個選項、引用都能解析）", ev("""PERIODS.every(p=>{const t=TEACH[p.id];return t&&t.quiz.length===8&&t.pick.every(k=>HK[k])&&t.think.length>1&&t.quiz.every(q=>q.length===7&&new Set(q.slice(1,5)).size===4&&(q[6].startsWith('bg:')?BG.some(b=>b.id===q[6].slice(3)):HK[q[6]]))})&&MAPS.every(m=>m.pts.every(q=>m.legend[q.k]&&q.items.every(i=>HK[i.ref])))"""))
        pg.goto(URL + "#map-strait"); pg.wait_for_timeout(400)
        check(f"{n} 地圖網址直接開啟，編號數與清單數一致", pg.locator("#tool").is_visible() and pg.locator("#tlBody .pt").count() == pg.locator("#tlBody li.pp").count() == 7)
        check(f"{n} 地圖無水平捲軸", ev("document.getElementById('tlScroll').scrollWidth<=innerWidth"))
        pg.locator("#tlBody li.pp button").first.click(); pg.wait_for_timeout(400)
        check(f"{n} 點地圖上的事件會開事件卡並出現「回到地圖」", ev("state.hsel") == ev("HK['guningtou-1949'].id") and pg.locator("#rdReturn").is_visible())
        check(f"{n} 事件卡有「在地圖上看」", pg.locator("#hCard [data-tool='map:strait']").count() == 1)
        pg.locator("#rdRetGo").dispatch_event("click"); pg.wait_for_timeout(300)
        check(f"{n} 可回到同一張地圖", pg.locator("#tool").is_visible() and ev("tlCur.id") == "strait")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        check(f"{n} Esc 關閉教學工具", not pg.locator("#tool").is_visible())
        ev("openTool('test','p4')"); pg.wait_for_timeout(200)
        for i in range(8):
            pg.locator(".qz-q").nth(i).locator(f"button[data-o='{0 if i else 1}']").click()
        check(f"{n} 測驗會計分並顯示解說與下一期", "7／8" in pg.inner_text("#qzE") and pg.locator(".qz-x:visible").count() == 8 and pg.locator("#qzN").is_visible())
        ev("openTool('sheet','p4')"); pg.wait_for_timeout(200)
        pg.locator("#shA").check(); pg.wait_for_timeout(100)
        check(f"{n} 講義有三件事、時間線，可附解答", pg.locator(".sheet .sh-tl div").count() >= 8 and "測驗解答" in pg.inner_text(".sheet"))
        pg.locator("#tlBack").click(); pg.wait_for_timeout(200)
        check(f"{n} 時期頁有教學工具列", pg.locator("#hTools [data-tool]").count() >= 2)
        # 其他分頁不報錯
        for v in ["relay", "methods", "background", "quiz", "people"]:
            pg.click(f'.tab[data-view="{v}"]'); pg.wait_for_timeout(150)
        check(f"{n} 無 JS 錯誤", not errs, "; ".join(errs))
        pg.close()
    b.close()
print("\n失敗 %d 項" % len(fails) if fails else "\n全部通過")
sys.exit(1 if fails else 0)
