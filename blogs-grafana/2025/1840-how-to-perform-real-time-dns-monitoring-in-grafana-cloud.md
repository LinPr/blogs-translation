# 如何在 Grafana Cloud 中做实时 DNS 监控

> 原文标题：How to perform real-time DNS monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-perform-real-time-dns-monitoring-in-grafana-cloud/
> 发布日期：2025-09-23

---


## 核心要点

- 这个例子里，我们选择「最近五分钟内 10 次执行中有 2 次失败」作为触发告警的阈值
- 你也可以通过下面的视频了解更多
- 实时 DNS 监控：从多个全球位置识别网络响应性、延迟与可用性问题，在它们影响用户之前就发现
- 继续往下滚动 dashboard，你会找到提供更深层可见性的图表，包括按探针位置划分的响应延迟，以及每个探针位置的资源记录
- 安全监控：检测 DDoS 攻击或 DNS 投毒（DNS poisoning）企图

## 导读

当 DNS（domain name server）解析过程失败或变得迟缓时，用户会遇到超时、连接错误和性能下降——而且**往往看不出根本原因是什么**。（全文分 4 个小节展开。）

---

这正是 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/frontend-observability/?pg=blog&plcmt=body-txt) 中 **DNS check** 的用武之地：它可以让你**主动**监控域名解析、验证域名是否解析到正确的 IP 地址，甚至测量解析有多快。这帮你**在 DNS 问题演变成应用故障之前**就把它抓住，确保用户能可靠地访问你的服务。

本文会讲清 DNS check 如何工作，并演示如何用 Grafana Cloud Synthetic Monitoring 创建一个。你也可以通过下面的视频了解更多。

## 什么是 DNS check？

Synthetic Monitoring 让你可以从遍布全球的[公共探针与私有探针](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)主动监控应用与服务的性能。它支持创建多种 check，包括 [ping check](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=how-to-perform-real-time-dns-monitoring-in-grafana-cloud&plcmt=in-text)、[browser check](https://grafana.com/blog/2025/06/03/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-perform-real-time-dns-monitoring-in-grafana-cloud&plcmt=in-text)、scripted check、[TCP check](https://grafana.com/blog/2025/09/09/measuring-service-response-time-and-latency-how-to-perform-a-tcp-check-in-grafana-cloud-synthetic-monitoring/?pg=how-to-perform-real-time-dns-monitoring-in-grafana-cloud&plcmt=in-text)，以及 DNS check。

DNS check 用于确认域名能正确解析到 IP 地址，并测量这次解析所花的平均时间。在幕后，DNS check 的工作方式是：向 DNS 服务器发送自动化请求，并针对特定域名验证结果——检查域名是否在其 [A 记录](https://support.dnsimple.com/articles/a-record/)、[AAAA 记录](https://support.dnsimple.com/articles/aaaa-record/)或其他 [DNS 记录类型](https://en.wikipedia.org/wiki/List_of_DNS_record_types)中返回了正确的 IP 地址。

当 DNS 服务器没有响应、或域名没有返回预期的 IP 地址时，Grafana Cloud Synthetic Monitoring 中的 DNS check 能立刻发现这些问题并告警给相应的团队成员。DNS check 的主要收益包括：

- **实时 DNS 监控**：从多个全球位置识别网络响应性、延迟与可用性问题，在它们影响用户之前就发现
- **安全监控**：检测 DDoS 攻击或 DNS 投毒（DNS poisoning）企图
- **全球 DNS 校验**：从全球多个位置测试 DNS 解析，以获得一致的性能表现

## 运行一次 DNS check

下面我们逐步走一遍在 Grafana Cloud Synthetic Monitoring 中配置 DNS check 的流程。这个过程包含几个关键配置步骤。

### 1. 创建 Grafana Cloud 账号

如果还没有，先注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。

### 2. 进入 Synthetic Monitoring

在 Grafana Cloud UI 中，进入 **Testing & synthetics**，即可访问用于性能测试与优化的工具。

![Grafana Cloud UI 侧边栏截图，其中包含 Synthetics 等菜单项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1644x1125%2F23cdbae089%2Fdns-checks-synthetics-in-menu.jpg&w=3840&q=75)

### 3. 选择 Synthetic Monitoring 并创建 check

接着点击 **Synthetics**，选择 **Create check**。把 **API Endpoint** 选为 check 类型。HTTP、Ping、DNS、TCP 与 Traceroute check 都在这里。

![Grafana Cloud UI 展示 check 类型选项：API Endpoint、Multi Step 与 Scripted，各带简短说明与图标。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1600x564%2Ff129142b60%2Fdns-checks-api-endpoint.jpg&w=3840&q=75)

### 4. 添加请求

接下来填一个 Job name。我们用 `Example:DNS`。请求类型（request type）选择 **DNS**，请求目标（request target）选择 `grafana.com`。

![API Endpoint 界面截图，展示一个以 "grafana.com" 为请求目标的 DNS 请求配置。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1256x1125%2F4e98324c96%2Fdns-checks-request-target.jpg&w=3840&q=75)

### 5. 设置超时

DNS check 加好之后，需要指定我们期望收到的有效响应码。这里选 **NOERROR**，意思是 DNS 查询拿到了一个有效响应。

我们还要指定这个 check 的最大执行时间。如果 check 运行超过这段时间，就会被标记为失败。这个例子里我们选 10 秒。

![Grafana Cloud 界面展示响应码与超时设置，分钟与秒字段分别设为 0 和 10。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x465%2F1562c15464%2Fdns-checks-list-of-valid-response-codes.jpg&w=3840&q=75)

### 6. 添加 label

**Label** 帮助你组织与过滤 check。添加 label 之后，将来按环境或用例切分结果会更容易。这个例子里我们用 label `env:test`。

![Grafana Cloud 界面展示 API endpoint 设置中的 "Labels" 区域。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1465x1125%2F3004e1f8cb%2Fdns-checks-define-labels.jpg&w=3840&q=75)

### 7. 选择探针位置

Grafana Cloud 提供对 [20 多个全球分布探针位置](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)的访问。这个例子里我们选 **Oregon, US** 与 **Singapore, SG**。我们建议你选择离用户或基础设施最近的位置，以最好地反映他们的真实体验。

![Grafana Cloud 界面展示 Americas、Asia-Pacific、Europe 等区域的探针位置，其中 Singapore, SG 与 Oregon, US 被高亮。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1523x1125%2F13e5c54f15%2Fdns-checks-probe-locations.jpg&w=3840&q=75)

### 8. 设置测试频率

决定你希望这个 DNS check 跑多频繁。我们选择一分钟间隔，于是这个 check 每分钟运行一次。

![Grafana Cloud 界面展示频率设置与告警选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1400x1125%2Fc08244e5f0%2Fdns-checks-set-frequency.jpg&w=3840&q=75)

### 9. 创建告警

当指标偏离预期性能时，告警是基于这些指标触发必要动作的最有效方式。这个例子里，我们选择「最近五分钟内 10 次执行中有 2 次失败」作为触发告警的阈值。

![Grafana Cloud 界面展示 API endpoint 的告警配置与执行频率选项。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x673%2Ff11ef83005%2Fdns-checks-alerting-conditions.jpg&w=3840&q=75)

### 10. 保存并运行 check

点击 **Save** 启动这个 DNS check。Grafana Cloud 会按你的配置开始执行。你也可以在保存之前先点 **Test** 按钮验证这个 check。

## 可视化 check 结果

让 DNS check 跑上几个小时之后，就可以来看结果了。Grafana Cloud Synthetic Monitoring 会**为每个 check 提供一个预配置的 dashboard**，让你直接获得关键洞察。在这个 dashboard 上，你会看到 uptime、reachability、平均延迟与频率等重要指标。

![Grafana Cloud Synthetic Monitoring dashboard，展示网络 uptime 100%、reachability 100%、响应时间 8.27 ms，并包含世界地图与性能图表。](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x1236%2F60c19ac639%2Fdns-checks-example-dashboard.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

继续往下滚动 dashboard，你会找到提供更深层可见性的图表，包括**按探针位置划分的响应延迟**，以及**每个探针位置的资源记录**。随着测试持续运行，所有数据与可视化都会实时更新，从而实现持续的性能监控与更快的问题发现。

---

下图把一次 DNS check 的完整链路画出来，注意**它校验的不只是"通不通"，还包括"解析到的是不是对的那个 IP"**：

```
   ┌────────────────────────────────────────────────────────────────┐
   │  Grafana Cloud Synthetic Monitoring（控制面）                    │
   │  配置：目标 grafana.com / 类型 DNS / 期望 NOERROR / 10s 超时     │
   └───────────────────────────┬────────────────────────────────────┘
                               │ 下发任务，每 1 分钟一次
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
 ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
 │ probe        │      │ probe        │      │ probe        │
 │ Oregon, US   │      │ Singapore,SG │      │ …（20+）     │
 └──────┬───────┘      └──────┬───────┘      └──────┬───────┘
        │  DNS query          │                     │
        │  grafana.com        │                     │
        ▼                     ▼                     ▼
 ┌───────────────────────────────────────────────────────────────┐
 │           递归解析 / 权威 DNS 服务器                            │
 └───────────────────────────┬───────────────────────────────────┘
                             │  返回 A / AAAA / 其他记录
                             ▼
        ┌────────────────────────────────────────────┐
        │ 校验（两件事同时做）                        │
        │  ① 响应码 == NOERROR？                      │
        │  ② 返回的 IP 是否在期望集合里？             │
        │  ③ 整次解析耗时 < 10s ？                    │
        └───────────────┬────────────────────────────┘
                        │ 结果 + 耗时 + 解析到的记录
                        ▼
        ┌────────────────────────────────────────────┐
        │  自动生成的 per-check dashboard              │
        │   uptime / reachability / 平均延迟 / 频率     │
        │   按探针位置的延迟曲线、各位置的资源记录       │
        └───────────────┬────────────────────────────┘
                        │
                        ▼
                 告警规则：5 分钟内 10 次中有 2 次失败
```

**关键点**：探针不只是"能不能解析"，它会把**解析结果本身**（IP、记录类型）作为指标上报——**这才是"DNS 投毒"能被发现的原因**。

## 小结

DNS check 是验证「性能问题是否源于 DNS」的重要手段。借助 Grafana Cloud Synthetic Monitoring，你可以轻松实现、监控并管理 DNS check，确保最关键服务的可靠性。

想了解更多关于 Synthetic Monitoring 的内容，请参考我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt)。你也可以在 [Grafana Play 上浏览这个 dashboard](https://play.grafana.org/d/synthetic-monitoring-dns/?pg=blog&plcmt=body-txt)，里面有示例 check。

最后，Synthetic Monitoring 追踪的是用户流程与应用本身的性能，那用户**实际体验**又如何呢？[Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=blog&plcmt=body-txt) 为你提供真实用户监控（RUM），实时、可行动地洞察用户在你应用中的性能、错误与用户旅程。想了解更多，请参考[技术文档](https://grafana.com/docs/grafana-cloud/real-user-monitoring/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 synthetic monitoring 的最简单方式。我们有一个慷慨的免费套餐，每月包含 10 万次测试执行等额度。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

> 💡 **译注**：**理解 DNS check 的价值，关键在于一个不对称性：DNS 故障的"症状"和"病因"离得极远**。**用户侧看到的是**「网站打不开」「转圈很久」「报 502」；**而你直觉上会去查**应用服务器、负载均衡器、数据库。**但真正的病因可能是**：**某个域名的 A 记录被改错了、权威 DNS 服务器在某个 region 不可达、或者 TTL 太长导致旧 IP 一直在被用**。**这类问题的折磨之处在于**：**（1）它不会在你的应用日志里留下任何痕迹**（请求根本没到你的服务）；**（2）它可能只影响部分用户**（某个运营商的递归 DNS 缓存了错误结果，而其他运营商没事），**于是你的监控（从你自己的机房发起）显示一切正常**；**（3）排查时会浪费大量时间在"下游"**——你会反复确认服务是不是挂了、证书是不是过期了，**而那个真正的原因（DNS）在你所有常规面板上都是不可见的**。**所以 DNS check 的本质不是"多一个监控"，而是"补上一层原本完全盲区的观测面"**——**它观测的是「用户到你的服务之间那段不由你控制、但决定成败的路」**。**而 Synthetic Monitoring 从全球多个位置发起，恰恰是为了覆盖「不同用户的网络位置会看到不同结果」这个现实**：**如果只从你自己的机房测，你测出的永远是"没事"**。

> 💡 **译注**：**第 5 步那个「有效响应码 NOERROR」看起来只是配置项，但它其实揭示了一个重要的事实：DNS 的"成功"有多层含义，而很多人只测了最浅的一层**。**DNS 响应码（RCODE）有几个常见值**：**`NOERROR`**（查询成功，且域名存在）、**`NXDOMAIN`**（域名不存在）、**`SERVFAIL`**（服务器处理失败）、**`REFUSED`**（拒绝服务）。**注意 `NOERROR` 的精确含义**：**它只表示"我成功回答了你的问题"，不表示"答案是对的那个"**。**举一个真实场景**：**你把 `api.example.com` 的 A 记录从旧 IP 改成新 IP，期望 5 分钟后全球生效**。**此时**：**DNS 查询完全可能仍然返回 `NOERROR`**——**因为权威服务器正常回答了，只是答案还是旧 IP**（缓存没到期，或者某个节点没同步）。**如果你的 check 只校验"响应码是 NOERROR"，这个 check 会一直绿着，而实际上有一大批用户在打旧 IP、全部失败**。**这就是文中那句「检查域名是否在其 A 记录、AAAA 记录或其他 DNS 记录类型中返回了正确的 IP 地址」的关键性**——**它说明真正的 DNS check 必须校验「解析结果的内容」，而不只是「查询是否成功」**。**所以配置这类 check 时，务必把"期望的 IP / 记录内容"填进去**；**只填目标域名+响应码，等于只测了"DNS 服务器活着吗"，而这几乎永远都是"活着"的**。**顺带说一句，这也解释了为什么「安全监控：检测 DDoS 攻击或 DNS 投毒企图」这条能做到**——**投毒的表现正是"响应码正常、但返回了错误的 IP"**，**只有校验内容才能发现它**。

> 💡 **译注**：**第 7 步「建议选离用户或基础设施最近的位置」和"20 多个全球位置"，合起来说明了一个做全球服务的人必须接受的事实：DNS 的性能和正确性都是「地理位置相关」的**。**为什么**？**因为 DNS 是一个高度分布式的缓存系统**：**你的查询会先到本地递归解析器（通常是运营商的），它可能已有缓存（快）也可能要逐级向上问（慢）；然后到根、到 TLD、到你的权威服务器**。**这条链路上每一跳的延迟都取决于「探针在哪」与「缓存状态」**。**具体后果**：**（1）延迟差异可能极大**——**同一个域名，从 Oregon 解析可能 8ms，从 Singapore 可能 200ms**（这个数字在本文的示例 dashboard 里正是 8.27ms，因为探针选了 Oregon）。**（2）故障也是地域性的**——**某个区域的权威 DNS 节点故障，只有那个区域的探针会报错**。**如果你的 check 只在 Oregon 跑，你会完全错过"亚太区用户解析失败"这件事**。**所以「选多个位置」不是为了更好看，而是为了「覆盖故障的分布」**——**这也是为什么例子里特意选了 Oregon + Singapore 这种跨大洲的组合，而不是两个相近的位置**。**一个实用的推论**：**你应该按「用户分布」而不是「机房分布」来选探针**——**如果你的用户 60% 在东南亚，那新加坡探针比法兰克福探针重要得多**；**而如果你的服务是内部系统，那探针位置应该选在你的办公网/VPN 出口附近**（这也是为什么 Synthetic Monitoring 同时提供 public probe 与 private probe）。

> 💡 **译注**：**第 6 步「label 帮助你在将来按环境或用例切分结果」和第 9 步的告警阈值，两件事放在一起看，指向的是同一个工程习惯：从创建 check 的第一天起就把"分类维度"和"判定标准"定下来，而不是事后补**。**为什么 label 这件事值得单独一步**？**因为 check 一旦多起来（一个真实环境很容易有几十上百个 check），「没有统一 label 的 check 列表」就变成了一堆无法管理的条目**——**你不知道哪些是生产的、哪些是测试的，哪些是核心链路、哪些是随手加的**。**而告警策略、dashboard 过滤、成本分析，全都依赖这个维度**。**如果你在第 100 个 check 才想起来要加 label，那前 99 个都得回去补**（而且往往补不齐，因为没人记得当初的意图）。**所以「`env:test` 这种看起来无意义的 label」实际上是在为未来的可管理性付一笔极小的定金**。**再看那个告警阈值「5 分钟内 10 次中有 2 次失败」**：**这个设计的精妙之处在于它是「累计」而非「连续」**——**注意它没有说"连续 2 次失败"**。**两者的差别很大**：**"连续 2 次"对偶发抖动更敏感、但也更容易误报**（一次网络抖动导致两次相邻失败就告警）；**"10 次中累计 2 次"则允许失败是分散的，更贴近"确实有问题、但问题不是 100% 复现"这个真实故障形态**——**而 DNS 故障恰恰经常是这个形态**（某个递归解析器间歇性超时）。**同时这个阈值也隐含了"容忍 1 次偶发失败"**：**每分钟 1 次、5 分钟 10 次（有重叠窗口），1 次失败不告警、2 次才告警**。**这个「N 中 M」的阈值模式在所有合成监控里都是标准配置**，**而它的核心参数选择永远是同一个权衡：阈值太松 → 发现太慢；阈值太紧 → 告警疲劳**。

> 💡 **译注**：**最后那句「Synthetic Monitoring 追踪的是用户流程与应用性能，那用户**实际体验**又如何呢」，是一次很典型的"合成监控 vs 真实用户监控（RUM）」的对照，值得把这对概念彻底分清**。**合成监控（Synthetic Monitoring）**：**由一个"机器人"按固定脚本、从固定位置、以固定频率去访问你的服务**。**它的优点是**：**完全可控、可复现、能在用户察觉之前发现问题**（比如在低峰期主动探测）、**能覆盖用户还不会走到的路径**（比如刚上线的新功能）。**它的根本局限是**：**它测的是"机器人走这条路顺不顺"，而不是"真人走这条路顺不顺"**。**真实用户监控（RUM，这里是 Frontend Observability）**：**由真实用户的浏览器上报实际的加载时间、错误、交互延迟**。**它的优点是**：**它测的就是真值**——**包含了真实设备性能、真实网络条件、真实用户行为（比如有人在地铁里用 4G 打开你的页面）**。**它的局限是**：**你只能观测"已经发生的访问"，无法主动探测；而且样本分布不由你控制**（某个小众浏览器可能完全没数据）。**这两者是互补的，缺一不可，而且它们的组合能回答一个单靠任一方都答不了的问题**：**"合成监控显示很快，但用户抱怨很慢"——为什么？** **答案几乎总在 RUM 里**：**可能是某个特定地区/设备/浏览器慢、可能是某个第三方脚本阻塞、可能是首屏资源太大而在弱网下崩了**。**反过来，"RUM 显示某天变慢，但不知道是不是我们的问题"——答案可能在合成监控里**：**如果同期 DNS check 显示解析时间正常、ping 正常、HTTP check 正常，那问题就在用户侧或某个 CDN 节点**。**所以这两篇文章（这篇 DNS check 与 RUM 的推介）本质上在说：合成的要建，真实用户的也要看，然后用它们互相印证**。

---

## 总结

**关键结论**

- 这个例子里，我们选择「最近五分钟内 10 次执行中有 2 次失败」作为触发告警的阈值
- 你也可以通过下面的视频了解更多
- 实时 DNS 监控：从多个全球位置识别网络响应性、延迟与可用性问题，在它们影响用户之前就发现

**行文脉络**

- 什么是 DNS check？
- 运行一次 DNS check
- 可视化 check 结果
- 小结

*（本段由正文结构与核心要点自动整理。）*
