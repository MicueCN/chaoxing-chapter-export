# 学习通章节课件提取

适合把分散在超星学习通各章节的课件、扩展阅读和同学报告整理到电脑上，方便离线复习。Codex 会先给你第一份 PDF，再生成分章节 PDF、图片版 PPTX 和带书签的 PDF 合订本。

**使用环境**　支持内置浏览器的 [OpenAI Codex 桌面版](https://openai.com/codex/)。本项目在 Windows 上使用 **GPT-6** 开发，导出脚本需要 Python 3.9 或更高版本。让 Codex 检查环境并安装依赖即可。

**你只需要做这几步**

1. 在 Codex 中打开想保存课件的文件夹。
2. 在学习通进入课程，点开任意一个有课件的小节，复制地址栏里的链接。把下面最后一行换成这个链接，整段发给 Codex。

```text
请在当前文件夹导出这门学习通课程的章节课件。
如果还没安装，请从 https://github.com/MicueCN/chaoxing-chapter-export
读取根目录的 SKILL.md，安装此技能并准备好 Python 依赖。
本次直接按 SKILL.md 执行，先发第一份 PDF，再整理全课的 PDF、PPTX 和带书签的 PDF 合订本。
章节链接粘贴在这里
```

3. 如果弹出登录页，用学习通 App 扫码，登录后回到对话说「已登录」。完成后直接点 Codex 发来的文件链接。

下次换课只需发送 `用 $chaoxing-chapter-export 导出这门课`，附上新章节链接。只要 PDF 时加一句「只导出 PDF」。

课件按页面图片保存，文字无法直接编辑。仅用于你有权保存的课程资料。

[MIT 许可证](LICENSE) · 参考项目 [chaoxing-ppt-download](https://github.com/HJH-0102/chaoxing-ppt-download)
