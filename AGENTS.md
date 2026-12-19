# AGENTS.md — blogs-translation 仓库工作指南

本文件面向 AI agent 与自动化脚本。**开始任何任务前先读完**，尤其是
「§2 增量同步（最常做的任务）」和「§3 译文格式」。

---

## 1. 这个仓库是什么

一个**中文翻译文档库**，不是代码仓库。把英文技术博客（OpenTelemetry、Grafana、
Kubernetes、CNCF、VictoriaMetrics、ClickHouse 等）**全文翻译**成简体中文。

**纯 Markdown + 图片引用，没有构建步骤**：任何 Markdown 渲染器直接打开就能读，
图片用仓库根目录的 `/images/...` 绝对路径，不做 Hugo 之类的预编译。

主题不限于可观测性——凡是官方博客都收。

| 路径 | 内容 | 译文数 |
|------|------|-------:|
| `blogs-grafana/` | grafana.com/blog | 2046 |
| `blogs-cncf/` | cncf.io/blog | 1671 |
| `blogs-kubernetes/` | kubernetes.io/blog | 778 |
| `blogs-otel/` | opentelemetry.io/blog | 287 |
| `blogs-victoriametrics/` | victoriametrics.com/blog | 200 |
| `blogs-clickhouse/` | clickhouse.com/blog | 907 |
| `notes/` | 原创专题 | 5 |
| `designing_data_intensive_applications/` | DDIA 第 2 版逐章解读 | 14 |
| `images/posts/<来源>/<slug>/` | 示意图（SVG），正文用 `/images/...` 引用 | 3651 |
| `tools/` | 全流程脚本（同步 / 领活 / 校验 / 画图） | — |
| `envoy/`、`specs_otel/`、`otel/` | 其他文档整理，**不在博客流程内** | — |

### 怎么读

```bash
# 在仓库根目录起服务（图片是 /images/... 绝对路径，必须从根目录起）
go-grip -H 0.0.0.0 ./
```

或直接用任意 Markdown 渲染器打开 `README.md`（根索引，含全部链接）。

### ClickHouse 只翻博客，不翻文档

- **博客** `clickhouse.com/blog/<slug>`：需要翻译。
  ⚠️ `/zh/blog/<slug>` 返回 200 但**正文仍是英文**（实测汉字数 0），
  它只是中文页面外壳，**不要以为有中文版就跳过**。
- **文档** `clickhouse.com/docs/`：**不要翻**。官方有完整人工中文版
  `/docs/zh/<path>`（`.md` 端点同样可用），质量高于机翻，翻它是重复劳动。

ClickHouse 的抓取与待译池用专用脚本：

```bash
python3 blogs-clickhouse/scripts/fetch.py --enumerate   # 从 sitemap 枚举博客
python3 blogs-clickhouse/scripts/fetch.py --stage       # 抓正文到 .staging/
python3 tools/ch_pool.py --out .work                    # 生成 .work/pool-ch-blog.json
```

### `notes/` 是什么

放**原创整理**的长文（如 `victoriametrics-stack.md`、`otel-qa.md`），与博客译文分开：

- 不按年份归档、没有编号、没有单一原文 URL
- 归到「专题」栏目，在 `README.md` 的「专题」小节列出
- 新增一篇：写进 `notes/`，再在 `README.md` 加一行链接即可，**没有别的注册步骤**
- DDIA 读书笔记在 `designing_data_intensive_applications/`，一章一个文件（`chNN_<英文简名>.md`），目录页是 `designing_data_intensive_applications/index.md`

**根目录不放内容长文**，只留 `AGENTS.md` / `HANDOFF.md` / `TRANSLATION_FORMAT.md` 三份元文档。

---

## 2. 增量同步（最常做的任务）

> 用户说「同步一下最新文章」「看看有没有新的没翻译的」时，**照这一节做**。

### 2.1 一条命令搞定

```bash
python3 tools/sync.py --check     # 先看有几个新的（不写文件、不抓取，最快）
python3 tools/sync.py             # 真正同步：合并新增 + 抓正文 + 生成待办池
python3 tools/sync.py --site cncf # 只同步一个站点
```

它会：
1. 访问官网列表页，拿到「官网现有文章集合」
2. 跟本地 `_manifest.json` 比对，把**官网有、本地没有**的作为新增
3. 新增条目**编号接续最大值**追加（如已有 1668 条 → 新增从 1669 开始）
4. 调 `blogs-*/scripts/fetch.py --stage` 抓这些新文章的正文到 `.staging/`
5. 写出待办池 `.work/pool-<site>.json`

跑完你会看到：

```
===== blogs-cncf =====
  官网列出 1667 篇；新增 3 篇
  [OK ] 抓取新增正文
        完成 3/3 -> blogs-cncf/.staging
  待译 3 篇
  待办池 → .work/pool-cncf.json
```

### 2.2 ⚠️ 绝对不要做的事

**不要直接跑 `blogs-*/scripts/fetch.py --enumerate` 来「更新」manifest。**

原因是它会**按官网当前顺序重新编号并覆写 `_manifest.json`**。而译文文件名
（`1668-xxx.md`）是按历史编号固化的，官网一旦调整日期、下架文章、重新排序，
重编号会让 manifest 和磁盘上上千个文件名整体错位。

> 2026-11-24 就踩过这个坑：跑了一次 cncf 的 `--enumerate`，manifest 从 1668 条变成
> 1667 条且编号整体重排，**1333 条对不上磁盘文件名**。最后靠从每个译文头部的
> `> 原文链接 / 原文标题 / 发布日期` 反向重建 manifest 才救回来。

`tools/sync.py` 内部用的是「在临时目录跑 enumerate、只取 URL 列表」的方式，
不会碰到真 manifest。要手工核对官网列表也行，但**只读不写**。

### 2.3 翻译待办池

待办池就绪后，并发派 agent 翻译。**每条池子里的 `dst` 就是唯一正确的目标路径**，
不要自己拼文件名或编号。

派活模板（可直接用 `workflow` 并发，或直接 `subagent`）：

```
工作目录：/home/lin/C++42/blogs-translation

## 领活
python3 tools/claim.py .work/pool-<SITE>.json 4 --out .work/c-X.json

输出 4 行 DST 并原子摘除（并发安全）。为空则回复 POOL EMPTY。
读该 JSON 拿 src / dst / url / date / slug。

## 翻译
先读 TRANSLATION_FORMAT.md（格式权威）。
按它的结构逐篇翻译写入 dst，要求：
- 四要素头部 → ## 核心要点(3–6条) → ## 导读(3–5句) → --- → 正文全文翻译 → ## 总结(3–6点)
- 正文至少一条 `> 💡 **译注**：…`，讲清「为什么」
- 代码/配置/URL/产品名保留英文
- 图按需：讲架构/数据流/组件连接时用 tools/diagrams/kit.py 画一张，
  正文用标准 Markdown 图片引用：`![一句话说明机制](/images/posts/<site>/<slug>/01-flow.svg)`
  公告/活动/访谈/观点类不画，宁可无图不凑数
- 丢掉 staging 噪声（Posted on / by 作者 / This article is more than one year old...）
- 不改 README / _manifest.json / 索引文件

## 自查
python3 tools/verify_batch.py <SITE> --only-new -v 2>&1 | grep <slug>   # 无 [H]

## 回复
每篇一行 DST=<dst>，最后 DONE <篇数>
```

**并发上限**：直接 `subagent` 最多 8 个活跃子 agent；用 `workflow` 的
`parallel()` 可以到 32–48 个。实测 32 并发是最优点（约 6 篇/分钟），
48 并发单篇变慢、总吞吐反而下降。

### 2.4 收尾两件事

```bash
python3 tools/verify_batch.py            # 硬伤必须为 0
python3 tools/update_readme.py           # 刷新各站 README 篇目表与计数
```

新增内容后如果篇数有变化，顺带更新根 `README.md` 的统计表
（`python3 .work/mk_index.py` 之类的一次性脚本，或手工改表）。

没有部署步骤——写完 md 就能读。

---

## 3. 译文格式（总-分-总）

**唯一权威文件：`TRANSLATION_FORMAT.md`**，改动格式先改它。摘要：

```markdown
# <中文标题>

> 原文标题：<English Title 逐字照抄>
> 原文链接：<完整 URL>
> 发布日期：<YYYY-MM-DD>

---

## 核心要点

- 3–6 条结论式要点，每条一句话讲清结论，带具体数字 / 版本号

## 导读

一段 3–5 句：这篇在回答什么问题、结论是什么、读完能拿到什么。

---

<正文：完整翻译，不删减，保留标题层级 / 代码 / 表格 / 图片 / 链接>

## 总结

3–6 点收束：关键结论、适用边界、容易踩的坑。
```

要点：

- **「核心要点」和「导读」是第一个「总」**，读者 20 秒建立预期
- **「总结」是第二个「总」**，回答「所以呢」
- 正文至少 1 条 `> 💡 **译注**：…`，讲清「为什么」而不是「是什么」
- 图**按需**：讲架构 / 数据流 / 组件连接 / 决策流程 / 状态机时才画；
  公告、活动、访谈、观点类**不画**。宁可无图，不要为凑数画
- **画了图必须在正文引用**：`![说明](/images/posts/<来源>/<slug>/NN-name.svg)`，
  否则 `verify_batch.py` 判硬伤
- 图片路径必须是 `/images/...` 开头的**绝对路径**（相对路径在 go-grip 下会 404）
- 正文里的伪标签（`<service>`、`<namespace>`）要写成行内代码，
  否则会被 Markdown 渲染器当 HTML 标签吃掉

### 目录与命名

| 目录 | 译文路径 | 命名 |
|------|----------|------|
| `blogs-otel/` | `<YYYY>/<slug>.md` | 无编号 = 原文 slug |
| `blogs-grafana/` | `<YYYY>/<NNNN>-<slug>.md` | 4 位补零，全局连续 |
| `blogs-victoriametrics/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |
| `blogs-kubernetes/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |
| `blogs-cncf/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |

文件名**必须**取 `_manifest.json` 的 `filename` 字段。**编号永不重排**，新增一律追加。

---

## 4. 画架构图

不要手写 SVG 坐标。用 `tools/diagrams/kit.py`，版式已验证：

```python
import sys; sys.path.insert(0, 'tools/diagrams')
from kit import flow, layers, compare, fanout, loop_flow, timeline

IMG = 'images/posts/<site>/<slug>'

flow(['应用 SDK', 'Collector', '后端'], title='数据流向', sub='…',
     notes=['OTLP', 'remote_write'], caption_each=['埋点', '批处理', '存储'],
     out=f'{IMG}/01-flow.svg')

layers([('第 1 层 接收', 'receiver 解码 OTLP', None),
        ('第 2 层 处理', 'processor 批处理/采样', None)], out=f'{IMG}/02-layers.svg')

compare({'head': '推模式', 'items': ['agent 主动上报', '延迟低']},
        {'head': '拉模式', 'items': ['服务端定时抓取', '需暴露端点']},
        title='两种采集方式', out=f'{IMG}/03-compare.svg')

fanout('Collector', ['Mimir', 'Loki', 'Tempo'], out=f'{IMG}/04-fanout.svg')
loop_flow(['写入', '攒批', '提交', '确认'], back_label='失败→重试',
          out=f'{IMG}/05-loop.svg')
timeline([('v9.0', '统一告警', '说明')], out=f'{IMG}/06-timeline.svg')
```

- 画布宽 760–1000，白底（站点有深色模式）
- 配色语义：BLUE 主流程、VIOLET 队列、GREEN 成功、TEAL 分组、ORANGE 可恢复失败、RED 不可恢复
- 需要自定义版式时才用 `tools/diagrams/svglib.py`，此时**必须截图检查**：
  ```bash
  google-chrome --headless=new --no-sandbox --disable-gpu \
    --user-data-dir=/tmp/.chrome-art --screenshot=x.png --window-size=W,H \
    file:///绝对路径/x.svg
  ```
  然后用多模态方式看 PNG，确认文字没溢出、元素不重叠

---

## 5. 本地预览

没有构建步骤，但有两点要注意：

```bash
# 1) 从「仓库根目录」起服务，图片是 /images/... 绝对路径
go-grip -H 0.0.0.0 ./

# 2) 或直接用编辑器 / 任意 Markdown 渲染器打开单个 md
```

- `markdown` 命令（zsh 函数）= `go-grip -H <本机IP> ./`，等价于上面的写法
- **不要用相对路径引用图片**（如 `../images/x.svg`）：go-grip 会按文档所在目录解析，404
- 新增/删除文章后，`README.md` 的统计表可以手工改，或重跑一次性索引脚本

### ECS 上的线上版本

**http://8.154.17.184/** 用同一个方案跑：`go-grip` 常驻 + rsync 同步源码。

```bash
# 本机发布（改了 md 或图之后）——一条命令搞定
./publish.sh

# 只看服务状态
./publish.sh --check

# ECS 侧（一般不用动）
ssh ecs 'systemctl status blog-grip'
ssh ecs 'systemctl restart blog-grip'
ssh ecs 'journalctl -u blog-grip -n 30'
```

- 服务：`/etc/systemd/system/blog-grip.service`，`WorkingDirectory=/srv/blog`
- 二进制：`/srv/blog/bin/go-grip`（v0.11.0，从本机 `~/go/bin/go-grip` 复制）
- 端口：80，`-H 0.0.0.0 -p 80 --no-reload -b=false`
- ECS 上**没有** Go 工具链，换二进制就直接 `scp` 过去
- 页面 `<title>` 是 go-grip 的默认值（它不提供设置选项），不影响内容
- 发布时排除 `.git/`、`.staging/`、`.work/`、`tech-sharing/`，只传内容

历史说明：本仓库曾用 Hugo 生成站点并部署到 ECS，`site/` 与 CI 部署流程已全部移除，
`/srv/blog` 下的旧 Hugo 产物也已清空。

---

## 6. 工具速查

| 脚本 | 用途 |
|------|------|
| `tools/sync.py [--check] [--site X]` | **增量同步官网新文章**（最常用） |
| `tools/rebuild_pool.py [site] [--status]` | 从磁盘真实状态重建待办池（自愈，丢活能找回来） |
| `tools/claim.py <pool> <n> --out x.json` | 原子领活（并发安全） |
| `tools/verify_batch.py [site] [-v] [--strict] [--only-new]` | 批量质检 |
| `tools/check_batch.py <json> <idx>` | 校验某批产出（缺文件 / 有硬伤） |
| `tools/next_batch.py --status` | 五站点待译总览 |
| `tools/backfill_legacy.py --scan/--dry/--apply` | 给历史译文补「导读」「总结」 |
| `tools/update_readme.py [site]` | 按磁盘实况刷新 README 篇目表与计数 |
| `tools/fix_angle_brackets.py --scan/--dry/--apply` | 修裸尖括号 |
| `tools/make_batches.py` | 切批次 |
| `tools/diagrams/kit.py` | SVG 构造器（推荐） |
| `tools/diagrams/svglib.py` | 底层 SVG 画布（自定义版式时用） |
| `blogs-clickhouse/scripts/fetch.py` | ClickHouse 博客抓取 |
| `tools/ch_pool.py` | ClickHouse 待译池 |
| `tools/ch_fetch_index.py` | 枚举 ClickHouse 博客/文档索引 |

---

## 7. 已知坑（都是真踩过的）

| 坑 | 说明与修法 |
|----|-----------|
| **`fetch.py --enumerate` 会重编号覆写 manifest** | 见 §2.2。用 `tools/sync.py` 代替 |
| **图片必须用绝对路径** | `/images/...` 可用；`../images/...` 在 go-grip 下 404 |
| **`{{< figure >}}` 是 Hugo 语法** | 纯 Markdown 下会原样显示。一律用 `![alt](src)`，`verify_batch.py` 已按此校验 |
| **裸尖括号** | 正文 `<service>` 被当 HTML 标签。用 `fix_angle_brackets.py`；新译文写成行内代码 |
| **图引用跨行** | `verify_batch.py` 的正则支持 `re.S`，别改回去 |
| **K8s 正文重复标题** | staging 正文开头常重复一遍 `# Title`，译文里要丢掉 |
| **K8s 日期 `YYYY-MM-00`** | 从 staging byline（`By X \| Thursday, September 10, 2015`）取真实日期 |
| **CNCF staging 有机翻中文** | 部分文件尾部附了机器翻译的中文全文，**必须丢弃**，按英文重译 |
| **Grafana 图片 URL 残缺** | staging 里图片常被截断成 `%3Aquality(90)%2F&w=3840&q=75)`，需回抓原页面还原 |
| **`.staging` 有残缺原文** | 个别文件抓取不全，需回抓补全或如实标注，不要编造 |
| **`/tmp` 在命令间不保留** | 本环境每条 bash 调用的 `/tmp` 是独立的。中间文件写工作区（如 `.work/`） |
| **zsh heredoc 卡死** | 用脚本文件 + `python3 file.py`，不要 `python3 - <<'EOF'` |
| **并发 agent 静默丢活** | 领了没写就崩。用 `rebuild_pool.py` 从磁盘重建池子 |
| **官网「摘要卡」不是漏译** | 部分早期 otel 文章在官网上只有一句摘要 + Medium 外链（`index.md` 仅 300–400 字节）。这类条目**不要编译**（编造细节会违反「不编造」原则），应按原文如实翻译那一两句、明确标注「完整内容托管在 Medium」 |
| **Medium 在这个环境不可达** | `medium.com`、`scribe.rip`、`freedium.cfd`、`md.dhr.wtf` 与 `web_fetch` 全部失败。需 Medium 全文时**不要尝试伪造**，如实标注即可 |
| **核心要点里出现 `](url)` 碎片** | 从原文链接列表解析时把 Markdown 链接尾巴当作 bullet 了。用 `grep -n '^\- \]('` 可排查 |

---

## 8. 质量基线

`python3 tools/verify_batch.py` 当前状态（六站）：

```
blogs-otel            287     0   227  无图x227
blogs-grafana        2046     0   513  无图x513
blogs-victoriametrics 200    0     0
blogs-kubernetes      778     0   190  无图x190
blogs-cncf           1671     0   677  无图x677
blogs-clickhouse      907     0   481  无图x481
合计                  5889     0  2088
```

- **硬伤必须为 0**：四要素头部、`## 核心要点`、代码围栏配对、`复制` 残留、
  图缺失 / 图未引用
- 软项「无图」是**有意为之**（规则见 §3），不是缺陷
- 全库 SVG：**3651 张**

---

## 9. 网络

- `opentelemetry.io` / `grafana.com` / `cncf.io` / `kubernetes.io` 一般可直连
- `github.com` 时通时不通。需要拉 Go 工具（如 go-grip）时：
  - 先试 `proxyon`（zsh 函数，开 `http://localhost:1080`）
  - 或用 `goproxy.cn` + 本地 Go 工具链编译
  - `go-grip` 已装在 `/home/lin/go/bin/go-grip`
- 抓取失败重试 1 次；仍失败就在报告里标注「抓取失败：<url>」，**不要编造内容**

---

## 10. 参考

- 格式权威：`TRANSLATION_FORMAT.md`
- 任务交接：`HANDOFF.md`
- 各站抓取脚本：`blogs-*/scripts/fetch.py`
- 高质量样例：`blogs-grafana/2014/001-grafana-1-5-3-released.md`
