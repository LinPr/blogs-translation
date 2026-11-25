# ITOps Times：“Kubernetes 1.28 现已发布”

> 原文标题：ITOps Times: “Kubernetes 1.28 is now available”
> 原文链接：https://www.cncf.io/blog/2023/08/16/itops-times-kubernetes-1-28-is-now-available/
> 发布日期：2023-08-16

---

## 核心要点

- Kubernetes 1.28 已发布：Kubernetes release team 在 2023 年 8 月正式宣布下一代版本上线。
- 据官方发布公告，这一版共 45 项增强：19 项进入 Alpha、14 项进入 Beta、12 项毕业为 Stable，发布代号为「Planternetes」。
- 原文是 CNCF 博客对 ITOps Times 报道的一句话摘要，正文只有一个句子，不含任何特性细节或升级指引。
- 要判断「要不要升、升了会坏什么」，必须回到 Kubernetes 官方的 [v1.28 发布公告](https://kubernetes.io/blog/2023/08/15/kubernetes-v1-28-release/) 与 CHANGELOG。

## 导读

这是一条典型的「媒体转述」式短讯：CNCF 博客把 ITOps Times 关于 Kubernetes 1.28 发布的报道摘成一句话。正文本身信息量极小，只有「release team 正式宣布 1.28 发布」这一事实，连具体发布日期都要另查。为了让这条记录有独立价值，下面的译注说明这类摘要条目该怎么用，并指出官方公告里值得逐条核对的是哪一部分——那批毕业为 Stable 的增强。读完之后你至少知道，真正的发布说明不在这里。

---

> **原文（全文仅此一句）**：The Kubernetes release team has officially announced the launch of the next version of the technology, Kubernetes 1.28.

Kubernetes 发布团队已正式宣布推出这项技术的下一个版本：Kubernetes 1.28。

> 💡 **译注**：这条摘要只有一句话，信息全靠「转述」——它不解释 1.28 改了什么，也不提升级风险。这类条目的用途是**留时间戳与入口**：确认某个版本已经 GA，然后循链接去读真正的发布公告。核对官方公告可知，v1.28 发布于 2023 年 8 月 15 日；判断是否升级时真正要看的是那批毕业为 Stable 的增强——它们通常伴随默认行为变化与弃用，而不是「已发布」这条事实本身。

---

## 总结

- **把这条短讯当索引，不要当资料**：它只提供「1.28 已发布」这一条事实，特性清单与破坏性变更都在官方公告里。
- **版本号是唯一可靠的原文信息**：其余数字（增强项分类、代号、精确日期）均来自官方发布公告，不是这篇摘要给出的。
- **升级决策必须回到 CHANGELOG**：毕业为 Stable 的增强通常伴随默认行为变化与弃用，这才是运维真正需要逐条核对的部分。
- **这类条目本身也是信号**：CNCF 博客以「ITOps Times: …」的形式收录媒体转述，说明该版本发布已进入主流行业媒体的视野。
