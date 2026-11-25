# EnvoyCon 来了！CFP 截止 8 月 24 日

> 原文标题：Announcing EnvoyCon! CFP due August 24
> 原文链接：https://www.cncf.io/blog/2018/07/25/announcing-envoycon-cfp-due-august-24/
> 发布日期：2018-07-25
> 原文作者：Richard Li

---

## 核心要点

- 首届 EnvoyCon 于 2018 年 12 月 10 日在美国西雅图举办，挂在 KubeCon + CloudNativeCon 北美站的 Community Events Day 之下，是 Envoy 自 2016 年 9 月开源以来第一个专属会议。
- 办会的判断依据是社区规模：从开源到 2018 年，Envoy 的采用增长速度被作者形容为「惊人」，已经到了需要把终端用户与系统集成商聚到一起单独开会的时候。
- 投稿形式只有两种时长：30 分钟正式演讲与 10 分钟 lightning talk，难度从 beginner 到 expert 均可；CFP 截止 2018 年 8 月 24 日（周五）。
- 征稿范围列了 13 个方向，覆盖集成方式、生产案例、内核与核心开发、安全、性能、控制面 API/发现服务/配置流水线、可观测性、扩展开发、移植到新平台、从其他代理与 LB 迁移、负载均衡与健康检查，甚至包括用 ML 处理 Envoy 可观测性输出来做异常检测。
- 明确红线：这是社区会议，提案要讲真实世界的使用与技术，不要公然的产品推销。
- 参会无需单独报名 EnvoyCon，走 KubeCon 的注册流程即可。

## 导读

这是一篇只有一屏的征稿公告，但它记录的是一件对 service mesh 生态有标志意义的事：Envoy 从「一个被集成进各种控制面的数据面代理」变成了有独立社区会议的项目。文章本身给的是纯操作性信息——时间、地点、两种投稿时长、13 个征稿方向、截止日期与那条「不许做产品推销」的红线。读它的价值在于反向理解 2018 年 Envoy 的边界在哪里：征稿方向里同时出现 Kubernetes 与「legacy on-prem 和 IaaS」、同时出现数据面与配置流水线、还出现了「从其他代理与 LB 迁移」，这几条基本就是当时 Envoy 落地的主战场。

---

我们非常激动地宣布，首届 [EnvoyCon](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/co-located-events/envoycon/) 将于 12 月 10 日在美国华盛顿州西雅图举办，作为 [KubeCon / CloudNativeCon Community Events Day](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2018/) 的一部分。自 2016 年 9 月我们将 Envoy 开源以来，社区的增长令人震惊，我们觉得是时候办一场专门的大会，把 Envoy 的终端用户与系统集成商聚到一起了。希望你和我们一样为此兴奋！

[征稿现已开放](https://docs.google.com/forms/d/1aXLVAm1YS66srkoYCMgiu0_LrxK0ICtkqEpaacsqrWQ/edit)，投稿截止日期为 8 月 24 日（周五）。

演讲提案可以是 30 分钟的演讲，也可以是 10 分钟的 lightning talk，难度从 beginner 到 expert 皆可。以下类别都会被考虑：

- 使用 Envoy 并与它集成（既包括 Kubernetes 这类现代「云原生」栈，也包括「遗留」的 on-prem 与 IaaS 基础设施）
- Envoy 的生产环境案例研究
- Envoy 的基础与设计哲学
- Envoy 内部实现与核心开发
- 安全（部署最佳实践、扩展、与 authn/authz 的集成）
- 性能（测量、优化、可扩展性）
- API、发现服务与配置流水线
- 实践中的监控（日志、追踪、统计）
- 新颖的 Envoy 扩展
- 把 Envoy 移植到新平台
- 从其他代理与负载均衡技术迁移到 Envoy
- 用机器学习处理 Envoy 的可观测性输出，以辅助异常检测与修复
- 负载均衡（分布式与全局）与健康检查策略

> 💡 **译注**：征稿方向里的「API、发现服务与配置流水线」值得单独解释，因为它是 Envoy 与传统反向代理最根本的分野。Nginx 这类代理的配置是**静态文件 + reload**；Envoy 从设计之初就把配置做成了**由控制面下发的动态资源**：xDS 协议族（LDS 监听器、RDS 路由、CDS 集群、EDS 端点，后来还有 SDS 证书）让数据面可以在不重启、不断连接的前提下被控制面持续改写。这条设计选择直接催生了 Istio、Contour、Gloo 等一整个控制面生态——Envoy 把自己定位成「可被编程的数据面」，谁来编程则是别人的事。理解这一点，就能看懂为什么 13 个征稿方向里有一整类专门留给配置流水线，也能理解为么 2018 年这个时间点上，Envoy 的社区叙事是「集成与迁移」而不是「功能特性」。

提醒：这是一场社区会议——提案应当强调真实世界的使用与技术，而不是公然的产品推销。

如果你正在使用或参与 Envoy 的开发，[请提交一个演讲](https://docs.google.com/forms/d/1aXLVAm1YS66srkoYCMgiu0_LrxK0ICtkqEpaacsqrWQ/edit)！如果你有兴趣参会，可以在 KubeCon 的注册流程中一并报名。

## 总结

- 一条时间线值得记住：Envoy 2016 年 9 月开源，2018 年 12 月就有首届专属会议，中间只隔了两年多。这个速度说明它在 service mesh 数据面位置上赢得很快，也说明 CNCF 项目「办会」的门槛主要看社区规模而非毕业层级。
- 投稿形式只有 30 分钟与 10 分钟两档，没有 workshop 或 panel，这意味着提案必须在很短时间内讲清一个有边界的结论；选 lightning talk 反而是首次讲者更稳的入口。
- 13 个征稿方向本身就是一份 2018 年的落地地图：Kubernetes 与 legacy on-prem 并列、可观测性单列一类、迁移类单独成项。今天回看，真正长出生态的是「配置流水线（xDS）」与「扩展开发」这两条。
- 那条「不要产品推销」的红线在 CNCF 系会议里是通用的：提案的合法性来自真实使用与技术细节，厂商身份不是问题，把演讲写成产品介绍才是问题。
