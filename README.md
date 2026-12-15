# 每日早报

每天早上更新的中文新闻早报，分四个栏目：**AI 动态**、**大模型公司**、**时政要闻**、**财经市场**。顶部有栏目导航和今日要点；每条重点报道先给一句加粗要点，再展开；财经栏有标普 500 日 K 线图和主要市场数据；每条新闻都附原文链接。

- 最新一期：https://chielax-dev.github.io/daily-brief/
- 往期目录：https://chielax-dev.github.io/daily-brief/archive.html

## 目录结构

| 路径 | 作用 |
| --- | --- |
| `data/YYYY-MM-DD.json` | 每期的内容数据（标题、正文、配图地址与署名、原文链接） |
| `scripts/build.py` | 生成网页的脚本，只用 Python 标准库 |
| `index.html` | 最新一期（脚本生成） |
| `briefs/YYYY-MM-DD.html` | 每一期的固定页面（脚本生成） |
| `archive.html` | 往期目录（脚本生成） |

更新一期：写好 `data/当天日期.json`，然后运行

```bash
python3 scripts/build.py
```

## 说明

- 内容由 Claude 每天检索公开新闻后整理，每条都以所附原文为准；标明“据报道”“据称”的内容尚未得到官方确认。
- 照片只用允许转载的图片（如维基共享资源），注明作者和许可；没有可转载照片的新闻配数据图卡，数字来自所附原文。
- 访问次数和访客人数由第三方服务[不蒜子](https://busuanzi.ibruce.info/)统计。它统计的是整个 `chielax-dev.github.io` 域名下的访问，所以“本站累计”也包含同一账号下其他 GitHub Pages 页面的访问；“本期阅读”只统计当前页面。
