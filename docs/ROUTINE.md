# 每天自动更新是怎么做的

网站每天由 GitHub Actions 自动更新，不需要任何人操作。

1. `.github/workflows/daily-brief.yml` 每天纽约时间下午 5:17 运行（全年一致：工作流在 UTC 21:17 和 22:17 各触发一次，只有对应纽约下午 5:17 的那次会继续，GitHub 推迟启动也不影响）。如果定时运行启动时距上一期不到 6 小时（比如刚手动运行过），这次就跳过，不出新一期也不发群；手动运行不受影响，也可以在 GitHub 的 **Actions → 每日早报 → Run workflow** 手动运行。
2. `scripts/fetch.py` 读取各媒体、AI 公司和科学期刊公开的 RSS/Atom 新闻源（列表在文件开头的 `FEEDS`），取过去 30 小时的报道（AI 公司博客和期刊取 72 小时），分到五个栏目（AI 与科技、商业与市场、国际、中国、科学与健康），去重、排序，每栏最多 10 条，另选 5 条做头条。只用标题、媒体自己的摘要和原文链接，不转载正文。
   配图：先用新闻源自带的缩略图（media/enclosure），没有就取原文页面的 og:image；标注为 Getty、路透社、美联社、法新社等新闻社的图片不用。没有可用图片，或图片加载失败时，页面显示按栏目配色自动生成的封面。
3. 行情数字和标普 500 日 K 线来自雅虎财经的公开行情数据，取不到时 K 线改用 Stooq；都取不到就不放 K 线，绝不估算。
4. 如果仓库设置了 `CLAUDE_CODE_OAUTH_TOKEN`（Claude 订阅令牌）或 `ANTHROPIC_API_KEY`（API key）这两个 secret 之一，就由 Claude 从候选报道里挑选，并只根据标题和摘要写出中文版和英文版两套完整的标题、摘要、要点、头条和“今日要点”；链接和日期始终取自新闻源。两个都有时用订阅令牌。都没有时，中文版只收中文新闻源的报道，英文版只收英文新闻源的报道，直接用原标题和摘要，两版都不混杂语言。Claude 这一步出错时，当天照样发布无摘要的版本。
5. 写出 `data/<日期>.json`，运行 `scripts/build.py` 生成中文版（根目录）和英文版（`en/`）页面，提交并推送到 `main`，GitHub Pages 随即发布。

## 改新闻源
编辑 `scripts/fetch.py` 里的 `FEEDS`：每行是 `(栏目 id, 显示的来源名, 新闻源地址, 过滤)`。某个源暂时打不开不会影响当天的早报，运行日志里会写 `feed failed`。

## 让 Claude 写中文（可选，二选一）

**用 Claude 订阅（Pro 或 Max）**
1. 在装了 Claude Code 的电脑上打开终端，运行 `claude setup-token`，按提示在浏览器里登录并授权，终端会显示一串令牌。
2. 打开仓库 **Settings → Secrets and variables → Actions → New repository secret**，名字填 `CLAUDE_CODE_OAUTH_TOKEN`，值粘贴这串令牌，保存。
3. 之后每天的运行会通过 `anthropics/claude-code-action` 用你的订阅额度调用 Claude，不另外计费。

**用 API key**
同一个页面新建名为 `ANTHROPIC_API_KEY` 的 secret，值填 Anthropic 控制台里创建的 API key。每天调用一次 Claude（claude-opus-5-5），按 API 用量计费。
