// 将此函数整体放入浏览器 REPL。仅使用当前标签页已展示的内容。
var collectChapter = async (tab, code, select = null) => {
  const p = tab.playwright, frame = p.frameLocator('iframe#iframe')
  const result = {code, tabs: [], rows: [], review: []}
  const exact = {exact: true}
  const wait = (locator, timeout = 4500) => locator.first().waitFor({state: 'visible', timeout})
  const nav = p.getByText(code, exact)
  const section = await nav.evaluate(e => e.parentElement.innerText.trim(), undefined, {timeout: 2200})
  if (!section.startsWith(code)) throw Error('请核对目录编号')
  const name = section.slice(code.length).trim()
  const option = title => p.getByRole('option', {name: title, exact: true})
  await nav.click({timeout: 3200})
  await wait(option(name))
  const tabs = await p.getByRole('option').evaluateAll(es => es.slice(1).map(e => e.title.trim()))
  result.tabs = tabs
  const entries = tabs.length ? tabs : ['']
  for (const [index, title] of entries.entries()) {
    const slot = index + 1
    if (select && !select.includes(slot)) continue
    if (/测试|作业|测验|考试|讨论|问卷|练习|实验报告/.test(title || name)) continue
    if (!title && tabs.length > 1) { result.review.push([slot, '无标题']); continue }
    try {
      if (index) {
        const before = await frame.locator('body').innerText({timeout: 1500}).catch(() => '')
        await option(title).last().click({timeout: 3200})
        const prev = before.trim().split('\n')[0].trim()
        if (prev) await frame.getByText(prev, exact).first().waitFor({state:'detached', timeout:1200}).catch(()=>{})
      }
      await wait(frame.locator('iframe'), 2500).catch(()=>{})
      const classes = await frame.locator('iframe').evaluateAll(es => es.map(e=>e.className))
      const positions = classes.map((s,i)=>/insertdoc-online-(pdf|ppt)\b/.test(s)?i:-1).filter(i=>i>=0)
      if (!positions.length) {
        if (!classes.length || classes.some(s=>!s.includes('insertvideo'))) result.review.push([slot, '核对正文'])
        continue
      }
      for (const [j, pos] of positions.entries()) {
        const selector = classes.length === 1 ? 'iframe' : 'iframe >> nth='+pos
        const view = frame.frameLocator(selector).frameLocator('#panView')
        const imgs = view.locator('li img')
        await imgs.first().waitFor({state:'attached',timeout:6500})
        const urls = await imgs.evaluateAll(es=>es.map(e=>e.currentSrc || e.src))
        const base = urls[0]?.split('/').slice(0,-1).join('/')
        if (!/^https:\/\/s\d+\.cldisk\.com\/sv-[\w-]+\/doc\/[\da-f/]+\/thumb$/i.test(base)
            || urls.length !== await view.locator('li').count()
            || !urls.every((u,k)=>u===base+'/'+(k+1)+'.png')) {
          result.review.push([slot, j+1, '核对加载状态和页码'])
          continue
        }
        const label = title.replace(/课件$/,'').trim() || name
        const group = /同学报告|学生报告/.test(title)?3:/扩展|拓展|补充|阅读/.test(title)?2:1
        result.rows.push([code,slot,j+1,group,label,urls.length,base])
      }
    } catch (error) { result.review.push([slot, String(error).split('\n')[0].slice(0,90)]) }
  }
  return result
}
