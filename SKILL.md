---
name: chaoxing-chapter-export
description: 在超星学习通的章节详情页批量导出内嵌课件、扩展阅读和同学报告。用户给出学习通课程或 studentstudy 章节链接，希望按章节保存 PDF、图片版 PPTX 或带书签的 PDF 合订本时使用。
---

# 学习通章节课件提取

**先交付第一份可打开的 PDF。** 逐批保存，再生成带书签的合订本。默认输出到当前工作区的课程名目录。

1. 在内置浏览器打开用户提供的章节链接。登录页交由用户扫码，返回后读取章节详情和目录。用实际目录的编号定位小节。只处理用户有权保存的课件，遵守页面明确的下载限制。跳过测验、作业、视频和讨论。
2. 在浏览器 REPL 中读取当前页的 `tab.playwright.domSnapshot()`，确认正文框架 `#iframe`、文档框架及 `#panView`。把 [collect.js](scripts/collect.js) 的函数定义放入同一个 REPL 会话，传入真实标签页对象和已显示的章节编号。以第一节为例，执行 `nodeRepl.write(await collectChapter(tab, '1.1', [1]))` 获取首个标签。省略第三个参数会遍历本节内容标签。一次处理一至三个小节，依据每批结果更新清单。
3. 把返回的 `rows` 合并成 UTF-8 JSON 数组，保存在该课程专用的工作目录。每行依次是章节号字符串、标签序号、文档序号、分类号、标题、总页数和已显示图片的公共路径。脚本逐页验证从 1 到末页的路径。按正文校正同页多份文档的名称和分类，1 为课件、2 为扩展阅读、3 为同学报告。对照目录复核 `review`、无标题标签和重复文档。仅写入已确认的记录。登录信息和带签名的页面链接留在浏览器中。
4. 先检查 Python 3.9 及以上的可用环境，优先使用 Codex 自带的 Python。在工作区为本次任务准备独立的虚拟环境，用其 python -m pip install -r 安装 [requirements.txt](scripts/requirements.txt) 中的依赖。把下方脚本路径换成本技能的绝对路径，课程名换成实际名称。先对首份清单运行 [export.py](scripts/export.py)，立即给用户生成的 PDF 链接。后续按批次运行，最终用全量清单加 `--merge`。只需 PDF 时加 `--pdf-only`。每次用该课程同一工作目录的缓存，输出目录选本次任务专用目录。

```powershell
python -X utf8 -u "scripts/export.py" ".course/first.json" "课程名"
python -X utf8 -u "scripts/export.py" ".course/all.json" "课程名" --merge
```

脚本按原图比例生成文件，核对 PDF 页数、每页图片、PPTX 图片字节和书签。缺页时根据报错回看对应文档，补齐后重跑。抽看合订本各分册首页和内页。交付合订本及分类目录链接，说明份数、总页数和图片版文字不可直接编辑。未核实的项目单列。
