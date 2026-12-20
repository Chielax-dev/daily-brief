# 每日早报

每天晚上自动更新的中英文双语资讯站，分六块：**头条**、**AI 与科技**、**商业与市场**、**国际**、**中国**、**科学与健康**。每条资讯配图并附原文链接；财经栏有主要市场数据和标普 500 日 K 线图。

- 中文版：https://chielax-dev.github.io/daily-brief/
- English edition: https://chielax-dev.github.io/daily-brief/en/
- 往期目录：https://chielax-dev.github.io/daily-brief/archive.html

## 目录结构

| 路径 | 作用 |
| --- | --- |
| `.github/workflows/daily-brief.yml` | 每天晚上自动运行的 GitHub Actions 工作流 |
| `scripts/fetch.py` | 抓取新闻源和行情数据，写出当天的 `data/YYYY-MM-DD.json` |
| `scripts/build.py` | 生成网页的脚本，只用 Python 标准库 |
| `data/YYYY-MM-DD.json` | 每期的内容数据 |
| `index.html`、`briefs/`、`archive.html` | 中文版网页（生成） |
| `en/` | 英文版网页（生成） |

自动更新的做法见 [docs/ROUTINE.md](docs/ROUTINE.md)。手动生成一期：

```bash
python3 scripts/fetch.py && python3 scripts/build.py
```

## 说明

- 每天的内容由程序从各媒体和 AI 公司公开的新闻源汇集，只用标题、摘要和原文链接，详情以原文为准。设置了 `ANTHROPIC_API_KEY` 时由 Claude 写成中文。
- 行情和 K 线数据来自雅虎财经的公开行情数据（备用 Stooq），取不到就不显示，不做估算。
- 访问次数和访客人数由第三方服务[不蒜子](https://busuanzi.ibruce.info/)统计。它统计的是整个 `chielax-dev.github.io` 域名下的访问，所以“本站累计”也包含同一账号下其他 GitHub Pages 页面的访问；“本期阅读”只统计当前页面。

## 发到 Pachat 群（可选）

仓库里存了名为 `PACHAT_TOKEN` 的 Actions secret 后，每次出新一期，工作流最后一步会把当天的标题和 5 条要点发到 Pachat 群，并附网站链接（`scripts/post_pachat.py`）。每出一期发一次，同一期重试不会重复发；发帖失败不影响网站更新。没有这个 secret 时这一步自动跳过。
