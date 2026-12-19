# 每天自动更新是怎么做的

网站每天由 GitHub Actions 自动更新，不需要任何人操作。

1. `.github/workflows/daily-brief.yml` 每天 UTC 11:17 运行（纽约冬令时 6:17，夏令时 7:17），也可以在 GitHub 的 **Actions → 每日早报 → Run workflow** 手动运行。
2. `scripts/fetch.py` 读取各媒体和 AI 公司公开的 RSS/Atom 新闻源（列表在文件开头的 `FEEDS`），取过去 30 小时的报道（AI 公司官方博客取 72 小时），按四个栏目分类、去重，每栏选 8 条：前 2 条为重点，其余为简讯。只用标题、媒体自己的摘要和原文链接，不转载正文和照片。
3. 行情数字和标普 500 日 K 线来自雅虎财经的公开行情数据，取不到时 K 线改用 Stooq；都取不到就不放 K 线，绝不估算。
4. 如果仓库设置了名为 `ANTHROPIC_API_KEY` 的 secret，就由 Claude 从候选报道里挑选，并只根据标题和摘要写成中文标题、摘要、加粗要点和“今日要点”。没有设置时，页面直接用各新闻源的原标题和摘要（英文媒体的条目是英文）。
5. 写出 `data/<日期>.json`，运行 `scripts/build.py` 生成页面，提交并推送到 `main`，GitHub Pages 随即发布。

## 改新闻源
编辑 `scripts/fetch.py` 里的 `FEEDS`：每行是 `(栏目 id, 显示的来源名, 新闻源地址, 过滤)`。某个源暂时打不开不会影响当天的早报，运行日志里会写 `feed failed`。

## 加 Claude 的 API key（可选）
GitHub 仓库 **Settings → Secrets and variables → Actions → New repository secret**，名字填 `ANTHROPIC_API_KEY`，值填 Anthropic 控制台里创建的 API key。之后每天的运行会调用一次 Claude（claude-opus-5-5）。
