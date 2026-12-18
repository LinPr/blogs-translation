# ICYMI：2019 年阅读量最高的 10 篇博客

> 原文标题：ICYMI: The 10 Most-Read Blog Posts of 2019
> 原文链接：https://grafana.com/blog/icymi-the-10-most-read-blog-posts-of-2019/
> 发布日期：2019-12-24

---

## 核心要点

- 这是 2019 年阅读量前 10 的博客盘点，**明确排除了同样热门的 release 发布公告**，只看内容型文章。
- 第 1 名是一次真实事故复盘：Grafana Labs 托管 Prometheus 服务因 Kubernetes Pod Priority 引发的生产故障。
- 榜单里 Grafana 与 Loki 各占多席：v6.2 新可视化的前瞻、Loki 的微服务/单体双形态设计、Loki 的 UI 设计目标。
- 「别人怎么用 Grafana」类内容很吃香：GitLab 的公开 dashboard、Wikimedia/CERN/CNCF 的公开 dashboard、以及厨房家用 dashboard 教程。
- 第 10 名是 Series A 融资 2400 万美元后 CEO 对开源社区的表态，说明商业进展本身也是当年的高关注话题。

## 导读

年底盘点类文章回答的问题是「这一年社区到底关心什么」。这份榜单给了一个相当清晰的答案：真实故障复盘排第一，可视化与 Loki 的设计决策紧随其后，公开可抄的 dashboard 和教程构成第三类。读它的收获不在于信息密度，而在于当你想了解 2019 年 Grafana 生态的关注重心、或者想找几篇值得补看的长文时，这份带一句话摘要的清单比翻归档目录高效得多。

---

随着 2019 年走向尾声，我们回顾这一年阅读量最高的 10 篇博客。（我们没有把同样热门的 [release 发布公告](https://grafana.com/categories/release/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text) 算进这份列表。）如果你第一次错过了它们，这里是再去看一遍的机会。

### 1. [How a Production Outage Was Caused Using Kubernetes Pod Priorities](https://grafana.com/blog/2019/07/24/how-a-production-outage-was-caused-using-kubernetes-pod-priorities/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

在这篇里，Tom Wilkie 解释了 Grafana Labs 托管的 [Prometheus](https://grafana.com/oss/prometheus/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text) 服务发生的一次故障：发生了什么、团队如何响应，以及在做什么来确保它不再发生。

### 2. [Sneak Preview of New Visualizations Coming to Grafana](https://grafana.com/blog/2019/04/11/sneak-preview-of-new-visualizations-coming-to-grafana/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

Grafana 的创造者 Torkel Ödegaard 谈了他对 v6.2 引入的新可视化的想法——以及一些有趣的灵感来源。

### 3. [A Look Inside GitLab's Public Dashboards](https://grafana.com/blog/2019/06/24/a-look-inside-gitlabs-public-dashboards/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

有的公司很透明——然后是 GitLab。这篇 GrafanaCon 演讲的回顾讲了这家公司监控什么、又是如何可视化的。

### 4. [How to Set Up This Next-Level Personal Home Dashboard in Your Kitchen](https://grafana.com/blog/2019/10/29/how-to-set-up-this-next-level-personal-home-dashboard-in-your-kitchen/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

客座博主 Cameron McCloskey 完整分享了他为自家做的那个超棒 Grafana dashboard 的搭建步骤。

### 5. [Worth a Look: Public Grafana Dashboards](https://grafana.com/blog/2019/05/16/worth-a-look-public-grafana-dashboards/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

Wikimedia、CERN 和 Cloud Native Computing Foundation 只是把 Grafana dashboard 公开出来的组织中的几个。更多内容看这里。

### 6. [Grafana Tutorial: How to Create Kiosks to Display Dashboards on a TV](https://grafana.com/blog/2019/05/02/grafana-tutorial-how-to-create-kiosks-to-display-dashboards-on-a-tv/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

这是一份把 Grafana dashboard 和 playlist 显示在大电视上的分步指南——非常适合假期做的小项目。

### 7. [How We Designed Loki to Work Easily Both as Microservices and as Monoliths](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

Loki 团队讨论了项目如何兼顾两种形态的最好一面，使得无论你想在裸机上跑单进程、还是想以微服务形态跑到超大规模，使用都简单得多。

### 8. [A Closer Look at Grafana's User Interface for Loki](https://grafana.com/blog/2019/01/02/closer-look-at-grafanas-user-interface-for-loki/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

David Kaltschmidt 拆解了设计 Loki 时的 UX 目标。"它在后端被设计得很精简，"他写道，"此外，我们试着把这一点和在 Grafana 里干净直观地读日志的方式配对起来。"

### 9. [How Not to Fail at Visualization](https://grafana.com/blog/2019/06/10/how-not-to-fail-at-visualization/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

在 GrafanaCon L.A. 上，Icinga 的 CPO Blerim Sheqa 做了一场关于可视化最佳实践的演讲。

### 10. [What $24 Million Means for Our Open Source Community](https://grafana.com/blog/2019/10/24/what-24-million-means-for-our-open-source-community/?pg=icymi-the-10-most-read-blog-posts-of-2019&plcmt=in-text)

在 Grafana Labs 宣布完成 Series A 融资后，CEO Raj Dutt 谈到了公司对进一步投入开源项目的承诺，以及推进「构建一个开放、可组合的可观测性平台」这一愿景。"我们在忠于本源的同时，重新想象什么是可能的，"他写道。

> 💡 **译注**：这份榜单刻意剔除了 release 公告，值得多想一层：产品发布公告的流量是「一次性的」，读者点开只为确认版本号和改动，读完全部忘记；而故障复盘、设计决策、可抄的 dashboard 教程会被反复搜索、被别的文章引用，长期累积阅读量。所以「年度最热文章」里有多少是复盘与教程、有多少是公告，大致能反映一个技术博客的内容资产是在增值还是在消耗。放到今天看，这个列表里被引用最多的也正是第 1 篇和第 7 篇——前者成了讲 Pod Priority 与抢占时最常被引用的案例，后者是 Loki 单体/微服务双形态设计的标准解释。

---

## 总结

- **榜单口径要看清**：排除了 release 发布公告，所以它反映的是「内容型文章」的受欢迎程度，不是全站流量排名。
- **故障复盘是最有生命力的内容类型**：一篇讲 Pod Priority 引发故障的复盘拿了第一，说明读者要的是真实因果链，而不是功能宣传。
- **Loki 在 2019 年就已经是内容主力**：设计理念（双形态）与 UI 两条都进了前 10，这与它当年 11 月 GA 的节奏一致。
- **「能抄的」永远有人看**：公开 dashboard 与 kiosk 教程占据两席，落地成本低的内容更容易被传播。
- 一句话：想知道 2019 年 Grafana 社区在意什么，看这份清单比看归档目录快。
