# 翻译任务交接说明（HANDOFF）

> 更新时间：2026-11-24
> 仓库：`/home/lin/C++42/blogs-translation`（git remote: `https://github.com/LinPr/blogs-translation.git`）
> 线上站点：**http://8.154.17.184/**

---

## 0. 一句话现状

**全部 4976 篇已翻译完成，待译 0 篇，硬伤 0。**

站点已上线并已全量部署：**http://8.154.17.184/**

| 目录 | 站点 | manifest | 已译 | 完成率 |
|------|------|---------:|-----:|-------:|
| `blogs-otel/` | opentelemetry.io | 287 | 287 | 100% |
| `blogs-victoriametrics/` | victoriametrics.com | 199 | 199 | 100% |
| `blogs-grafana/` | grafana.com | 2056 | 2045 | 99.5%¹ |
| `blogs-kubernetes/` | kubernetes.io | 777 | 777 | 100% |
| `blogs-cncf/` | cncf.io | 1668 | 1668 | 100% |
| **合计** | | **4987** | **4976** | **99.8%** |

> ¹ Grafana 差的 11 篇是 **staging 里本来就没有原文**的（见 §8 清单），
> 需要先 `cd blogs-grafana && python3 scripts/fetch.py --stage` 重抓才能翻。

---

## 1. 现在该做什么

大概率**什么都不用做**。若要继续完善，按性价比排序：

### P0 — Grafana 11 篇缺原文

```bash
cd blogs-grafana && python3 scripts/fetch.py --stage   # 重抓
cd .. && python3 tools/rebuild_pool.py grafana          # 重建待办池
python3 tools/next_batch.py grafana 20                  # 看还缺哪些
```

拿到原文后按 `.work/CARD.md` 的流程翻译即可。

### P1 — 没图的历史文章（`无图` 软项，1605 篇）

这些是**有意为之**：早期批次不强制配图，且规则是「只在讲架构/数据流时画，
宁可无图不凑数」。如果要补，应该按文章内容判断，不要机械配图。

### P2 — 极少数早期译文可能仍是摘要式

`blogs-otel/` 有 106 篇正文偏短（<3000 字节），是 2026-11 之前批次留下的。
找出候选再决定是否重译：

```bash
python3 - <<'PY'
import glob
for f in glob.glob('blogs-otel/20*/*.md'):
    if len(open(f, encoding='utf-8').read()) < 3000:
        print(f)
PY
```

---

## 2. 目录与命名规范

| 目录 | 译文路径 | 命名 |
|------|----------|------|
| `blogs-otel/` | `<YYYY>/<slug>.md` | 无编号 = 原文 slug |
| `blogs-grafana/` | `<YYYY>/<NNNN>-<slug>.md` | 4 位补零，全局连续 |
| `blogs-victoriametrics/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |
| `blogs-kubernetes/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |
| `blogs-cncf/` | `<YYYY>/<NNN>-<slug>.md` | 3 位补零 |

文件名**必须**取 `_manifest.json` 的 `filename` 字段。

---

## 3. 译文格式（总分总）

权威文件是 **`TRANSLATION_FORMAT.md`**，要点：

```markdown
# <中文标题>

> 原文标题：<English Title 逐字照抄>
> 原文链接：<完整 URL>
> 发布日期：<YYYY-MM-DD>

---

## 核心要点

- 3–6 条结论式要点，带数字 / 版本号

## 导读

一段 3–5 句：这篇在回答什么问题、结论是什么、读完能拿到什么。

---

<正文：完整翻译，不删减>

## 总结

3–6 点收束：关键结论、适用边界、容易踩的坑。
```

- 正文至少 1 条 `> 💡 **译注**：…`
- 图**按需**：讲架构 / 数据流 / 组件连接 / 决策流程时画；公告、活动、访谈、观点类不画
- 图用 `tools/diagrams/kit.py` 生成（`flow` / `layers` / `compare` / `fanout` / `loop_flow` / `timeline`），
  路径 `site/static/images/posts/<section>/<slug>/NN-xxx.svg`，
  正文用 `{{< figure src="/images/posts/..." caption="…" >}}` 引用
- **画了图就必须在正文引用**，否则 `verify_batch.py` 判硬伤
- 正文里的伪标签（如 `<service>`）要写成行内代码，否则 Hugo 当 HTML 处理

---

## 4. 工具

| 脚本 | 用途 |
|------|------|
| `tools/rebuild_pool.py [site] [--status]` | **从磁盘真实状态重建待办池**（自愈，agent 崩了也不丢活） |
| `tools/claim.py <pool> <n> --out x.json` | 原子领活（并发安全，多 agent 不撞车） |
| `tools/next_batch.py --status` | 五站点待译总览 |
| `tools/verify_batch.py [site] [-v] [--strict] [--only-new]` | 批量质检 |
| `tools/check_batch.py <json> <idx>` | 校验某批产出（缺文件 / 有硬伤） |
| `tools/backfill_legacy.py --scan/--dry/--apply` | 给历史译文补「导读」「总结」 |
| `tools/update_readme.py [site]` | 按磁盘实况刷新 README 篇目表与计数 |
| `tools/fix_angle_brackets.py --scan/--dry/--apply` | 修裸尖括号（Hugo 渲染超时的元凶） |
| `tools/diagrams/kit.py` | SVG 示意图构造器（版式已验证，不用手算坐标） |
| `tools/make_batches.py` | 切批次 |
| `site/build.py` | `blogs-*` → Hugo content |
| `site/deploy.sh` | 构建 + 部署（在 ECS 上跑 hugo） |

### 典型批量流程

```bash
python3 tools/rebuild_pool.py                     # 1. 重建池子
# 2. 用 workflow 并发派 agent，每个 agent：
#      python3 tools/claim.py .work/pool-<site>.json 4 --out .work/c-X.json
#      按 TRANSLATION_FORMAT.md 翻译
#      自查 python3 tools/verify_batch.py <site> --only-new -v
python3 tools/verify_batch.py                     # 3. 全站质检
python3 tools/update_readme.py                    # 4. 刷新索引
cd site && ./deploy.sh                            # 5. 部署
```

---

## 5. 部署

```bash
cd site && ./deploy.sh
```

流程：rsync 源码到 `ecs:~/blogs-build/` → 在 ECS 上 `python3 build.py` → `hugo` → rsync 到
`/srv/blog/site` → reload nginx 容器。

- 目标机 `ssh ecs`（Ubuntu 22.04，公网 `8.154.17.184`）
- 静态目录 `/srv/blog/site`，nginx:alpine 容器名 `blog`，只支持 HTTP
- **Hugo 装在 ECS 上**（本地装不上，GitHub 被墙），版本 v0.170.1
- 全量 4976 页构建约 **13 分钟**，需要 swap（已加 2GB）

验证：

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://8.154.17.184/
curl -s http://8.154.17.184/ | grep -oE "<title>[^<]*"
```

---

## 6. 已知坑（血泪教训）

| 坑 | 说明 |
|----|------|
| **Hugo 单页渲染超时** | ECS 只有 1.6GB 内存，4976 页构建会 OOM。**已加 2GB swap**，并把 `hugo.toml` 的 `timeout` 调到 `300s` |
| **远程 `sh` 是 dash** | `set -o pipefail` 在 dash 里无效，`cmd \| tail` 会吞掉退出码。`deploy.sh` 已改成 `bash -o pipefail -c '...'` |
| **裸尖括号** | 正文写 `<service>` 会被 Goldmark 当 HTML 标签，严重时整站构建失败。用 `tools/fix_angle_brackets.py` |
| **figure src 跨行** | `verify_batch.py` 的正则已支持 `re.S`，别改回去 |
| **K8s 正文重复标题** | staging 正文开头常重复一遍 `# Title`，译文里要丢掉 |
| **K8s 日期 `YYYY-MM-00`** | 从 staging byline（`By X \| Thursday, September 10, 2015`）取真实日期 |
| **CNCF staging 有机翻中文** | 部分文件尾部附了机器翻译的中文全文，**必须丢弃**，按英文重译 |
| **Grafana 图片 URL 残缺** | staging 里的图片常被截断成 `%3Aquality(90)%2F&w=3840&q=75)`，需回抓原页面还原 |
| **`.staging` 有残缺原文** | 个别文件抓取不全（如 `065-4-years-of-grafana`），需回抓补全或如实标注 |
| **zsh heredoc 卡死** | 用脚本文件 + `python3 file.py`，不要 `python3 - <<'EOF'` |

---

## 7. 当前质量基线

```
site                  检查    硬伤    软项
blogs-otel           287     0    230  无图x227 缺译注x84
blogs-grafana       2045     0    525  无图x512 缺译注x14
blogs-victoriametrics 199    0      0
blogs-kubernetes     777     0    190  无图x190
blogs-cncf          1668     0    676  无图x676 缺译注x1
合计                  4976     0   1621
```

- **硬伤 0**：四要素头部、`## 核心要点`、代码围栏、`复制` 残留、figure 缺图 / 未引用，全部清零
- 软项只剩「无图」（有意为之）与极少数「缺译注」
- 「导读」「总结」已通过 `tools/backfill_legacy.py` 全站补齐
- 全站 SVG 示意图 **3120 张**

---

## 8. Grafana 11 篇缺原文（已确认原文下线，无法补）

这 11 篇在 `_manifest.json` 里有记录，但**原文已从 grafana.com 下线**，不是抓取失败：

| 证据 | 结果 |
|------|------|
| `curl -I` 原始 URL | 全部返回 **308**，`location: /oss/grafana/`（被合并到产品页） |
| 试日期型 URL `/blog/2023/04/27/slug/` | 308 |
| Wayback Machine availability API | `archived_snapshots: {}`（**无快照**） |

所以这 11 篇**按「不编造」原则留空**，不再尝试补抓。清单见 `.dead-grafana.json`：

```
370  2020-03-17  Watch talks on Cortex vs. Thanos, Metrictank past and present...
382  2020-04-03  Cortex v1.0 released: The highly scalable, fast Prometheus...
405  2020-05-05  Improving Graphite rollup and runtime consolidation in Metrictank...
674  2021-06-09  Grafana 8.0: Unified Grafana and Prometheus alerts, live streaming...
687  2021-06-24  New in Grafana Enterprise 8.0: Fine-grained access control...
742  2021-09-11  New in Grafana 8.1: Gradient mode for Time series visualizations...
945  2022-06-15  Grafana 9.0: Prometheus and Grafana Loki visual query builders...
989  2022-08-17  Grafana 9.1 release: New Grafana panels, RBAC for plugins...
1063 2022-11-30  Grafana 9.3 release: Enhanced navigation, Grafana localization...
1128 2023-03-01  Grafana 9.4 release: Easy data source setup, custom panels...
1170 2023-04-27  Grafana 9.5 release: Grafana Alerting updates, stronger security...
```

如果以后 grafana.com 恢复这些页面（或 Wayback 补上快照），改
`blogs-grafana/_manifest.json` 里的 `url` 后重跑 `python3 tools/sync.py --site grafana` 即可。
