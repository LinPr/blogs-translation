# timeShift（GrafanaBuzz，周报）第 67 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 67
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-67/
> 发布日期：2018-11-03

---

## 核心要点

- 本周稳定版仍是 Grafana v5.3.2，修复清单里最要紧的一条是查询编辑器的 XSS 防护（#13667），影响 InfluxDB/Graphite/Postgres 三个数据源。
- 感谢 Hacktoberfest 期间向 Grafana 提交 PR 的五位贡献者（olshansky、praveensastry、miqh、mondras、neufeldtech），合计 10 个贡献，官方承诺寄出 Grafana 官方 T 恤。
- 博客圈四篇：洗衣机用电监控（Erwin de Keijzer）、用 Wizzy 管理多套 Grafana 实例（SoftwareMill）、树莓派气象站、Spring Boot Actuator + Micrometer + Prometheus + Grafana 全链路监控。
- GrafanaCon LA（2019 年 2 月 25–26 日）门票开售；同期三场活动：OSMC 2018（纽伦堡）、InfluxDays 2018（旧金山）、KubeCon + CloudNativeCon NA 2018（西雅图）。
- 本周推文来自 Jorge Luis，称赞 Explore UI 虽然还是 WIP/beta，但已经很好用；官方回复请把反馈直接发给 @davkals。

## 导读

这是 timeShift 周报的第 67 期，2018 年 11 月初的一期。内容看起来零散——发布说明、Hacktoberfest 致谢、四篇外链、活动清单、一条推文——但它恰好记录了 Grafana 在 5.3 这个版本上的两个重心：一是把数据源查询编辑器里能注入的地方一个个堵上，二是把 Explore 这个「临时探索」界面推给用户试用。Hacktoberfest 那段虽然是致谢，却能看出当时外部贡献的体量还很小，五个人的十个 PR 就能单独列一节。读完这期，你能知道 5.3.2 里哪些修复跟自己有关，也能看到 GrafanaCon LA 前三个月社区活动的分布。

---

### 欢迎回到 TimeShift

本周我们重点介绍 Hacktoberfest 期间为 Grafana 项目做贡献的人，分享本周早些时候我们发的一篇关于用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-67&plcmt=in-text) 和 Grafana 监控家用设备的文章，还有 SoftwareMill 如何跨环境管理他们的 dashboard，等等。

有想在这里分享的文章？[联系我们](mailto:hello@grafana.com)！

```
    最新稳定版：Grafana v5.3.2
    本版更新

        InfluxDB/Graphite/Postgres：防止查询编辑器中的跨站脚本（XSS）#13667，感谢 @svenklemm
        Postgres：修复模板变量报错 #13692，感谢 @svenklemm
        Cloudwatch：修复竞态条件导致的服务 panic #13674，感谢 @mtanda
        Cloudwatch：修复无效百分位统计的检查 #13633，感谢 @apalaniuk
        Stackdriver/Cloudwatch：当 cloudwatch/stackdriver 数据源响应不含单位时，允许用户在 graph 面板中修改单位 #13718，感谢 @mtanda
        Stackdriver：多种资源类型时 stackdriver 用户指标响应重复 #13691
        Variables：修复没有默认值时 text box 模板变量工作不正常的问题 #13666
        Variables：修复使用 ${var} 格式时的变量依赖检查 #13600
        Dashboard：修复 kiosk=1 URL 参数应让 dashboard 进入 kiosk 模式 #13764
        LDAP：修复超级管理员也可以成为组织管理员的问题 #13710，感谢 @adrien-f
        Provisioning：修复删除已 provision 的 dashboard folder 时应清理 provisioning 元数据 #13280
        Docker：把 curl 加回 docker 镜像以便使用 #13794

    立即下载 Grafana v5.3.2

    Hacktoberfest
    Hacktoberfest 是由 DigitalOcean 联合 GitHub 与 Twilio 举办的、为期一个月的开源庆祝活动。规则很简单——10 月 1 日至 31 日之间向任意公开 GitHub 仓库提交五个 PR，就能拿到一件很酷的 T 恤。
    我们要感谢以下这些在 Hacktoberfest 期间为 Grafana 项目做贡献的人：

        olshansky - 1 个贡献
        praveensastry - 3 个贡献
        miqh - 4 个贡献
        mondras - 1 个贡献
        neufeldtech - 1 个贡献

    我们会逐一私下联系你们，但作为感谢，我们想寄一件 Grafana 官方 T 恤给你们。
```

#### 博客圈精选

[**Pro Tips：用 Prometheus 与 Grafana 监控用电量**](https://grafana.com/blog/2018/11/01/pro-tips-using-prometheus-and-grafana-for-monitoring-power-usage/?utm_source=blog&utm_campaign=timeshift_67&pg=timeshiftgrafanabuzz-1w-issue-67&plcmt=in-text)：荷兰咨询公司 Snow 的 Linux 工程师 Erwin de Keijzer 在 GrafanaCon EU 上讲了如何用 Prometheus 和 Grafana 监控……自家洗衣机的用电量。一场关于完全不同规模监控的精彩演讲。

[**管理多套 Grafana 实例**](https://blog.softwaremill.com/managing-multiple-grafana-instances-75d999625c15)：这篇文章深入讲了 [SoftwareMill](https://softwaremill.com/) 如何用 [Utkarsh Bhantagar](https://github.com/utkarshcmu/) 开发的 [Wizzy](https://github.com/utkarshcmu/wizzy) 来管理 Grafana dashboard 的存储、管理与跨环境同步。

[**Raspberry Pi 气象站**](http://nessy.info/?p=1306)：Nessy 展示了他最近搭的 Raspberry Pi 3 Model B 气象站里 SensorTag 的配置。如果你想搭个类似的东西，也可以看看他那篇[在树莓派上跑起 Grafana 5.x](http://nessy.info/?p=1298) 的文章。

[**用 Actuator、Micrometer、Prometheus 与 Grafana 监控 Spring Boot 应用**](http://dhaval-shah.com/monitoring-spring-boot-application/)：Dhaval 深入探讨了分布式系统监控与可观测性的细节，并构造了一个带假设需求的系统，用来理解 Spring Boot Actuator 以及它在真实监控场景中的用法。文中包含暴露的端点、可用的指标，以及如何配置 Prometheus 与 Grafana。

```
    GrafanaCon LA
```

普通票现已开售。2019 年 2 月 25–26 日来加州洛杉矶，参加为期两天、聚焦 Grafana 与开源监控生态的演讲。了解 Grafana 及其新的/即将推出的功能，以及更广泛生态里的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。我们已经公布了第一批讲师，很快会继续增加，请持续关注 [grafanacon.org](http://grafanacon.org)。立即购票。

```
    我们在招人！
我们在 Grafana Labs 新增了多个开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！
查看我们的开放职位
```

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

```
            OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日：

            David Kaltschmidt：日志即将进入 Grafana —— Grafana 是一个开源 dashboard 平台，专注于把时间序列数据可视化成漂亮的图。现在我们正在增加在 Grafana 里直接展示日志的能力。对日志聚合的支持让 Grafana 成为更好的故障响应工具：先由指标图帮助你在视觉上锁定问题，然后你可以无缝切换去查看和搜索相关日志文件，从而更好地理解问题发生时你的软件在做什么。演讲的主要部分会展示如何部署这套集成体验所需的各个部件。此外我还会展示 Grafana 在创建 dashboard 和维护其配置两方面的最新功能。最后 10–15 分钟留给 Q&A。

        立即注册


            InfluxDays 2018 | 旧金山 - 2018 年 11 月 7–8 日：

            Matt Toback：为 Flux 优化 Grafana 平台 —— Flux 是 InfluxData 新的数据脚本语言（原 IFQL），为分析和数据科学的查询大幅提速。Matt 会简要介绍这门语言的特性，以及一个可用部署所需的各个部件。Grafana 是一个开源 dashboard 方案，与 Flux 一样热衷于分析和数据科学。因此我们非常兴奋地展示 Grafana 内新增的 Flux 支持，以及几个能最大化数据价值的常见分析用例。

            在这场演讲中，来自 Grafana Labs 的 Matt Toback 会分享他们在 Grafana 里对 Flux builder 所做的最新更新。

        立即注册


            KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日：
            David Kaltschmidt：Grafana 走向完整可观测性的开源之路 —— Grafana 正在「走出墙外」。为了让它更适用于交互式调试，David 和他的团队已经集成了可观测性的两大支柱——指标和日志。他们目前正在加入 tracing，以补全故障响应体验。所有这些都为了把被 page 之后那关键几分钟的上下文切换成本降到最低。

            这场演讲会演示我们用来把数据关联起来的各种方法。指标由 Prometheus 提供。通过它的 histogram，可以提取请求延迟，用来为来自 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保你的日志聚合系统里的每一行都带上 span 和 trace ID，反过来也一样：把记录下来的值与 span 关联起来。

            David 会展示这些开源部件应如何部署，才能达成一种完整的可观测性，并带来能节省宝贵时间的、体验良好的用户界面。

            我们也很自豪赞助 Cloud Native Computing Foundation 的旗舰会议。和 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，与社区共度四天，进一步推进云原生计算的教育与发展。

        立即注册


        本周推文
        我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove
        我必须说，我真的很喜欢用 @grafana 的 Explore UI。我知道它还是 WIP/beta，但真的很好用！😎 pic.twitter.com/w6ZemZywqx&mdash; Jorge Luis (@jorgelbgm) 2018 年 10 月 31 日

        很高兴你喜欢这个 beta。有任何反馈请直接找 @davkals。
```

> 💡 **译注**：这一期的修复清单里，值得单独看一眼的是「防止查询编辑器中的跨站脚本（XSS）」(#13667)，它一次覆盖 InfluxDB、Graphite、Postgres 三个数据源。查询编辑器的输入会拼接进发给数据源的语句、也会回显到面板里，如果这段内容没有转义，一个能编辑 dashboard 的人就能通过构造查询在别人打开面板时执行脚本——这是典型的存储型 XSS，危害不在于攻击者能做什么，而在于它越过了「编辑器权限」和「浏览器权限」之间的边界。同一期的「LDAP：修复超级管理员也可以成为组织管理员」(#13710) 则属于权限模型的边界问题：超级管理员本应凌驾于组织角色之上，让他再被塞一个组织 admin 身份，会在后续权限判断里产生歧义。这两条提示同一件事：5.3.x 这个阶段 Grafana 正在系统性收紧输入与权限边界。

#### 我们做得怎么样？

这就是本期 TimeShift 的全部内容。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_67&pg=timeshiftgrafanabuzz-1w-issue-67&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_67&pg=timeshiftgrafanabuzz-1w-issue-67&plcmt=in-text)。

## 总结

- 5.3.2 是一次偏安全的维护版：三个数据源共用的查询编辑器 XSS 修复（#13667）值得所有对外暴露 Grafana 的部署优先升级。
- kiosk=1 参数修复（#13764）看起来很小，但对挂在大屏上做监控墙的部署是实打实的可用性修复——之前这个 URL 参数根本没生效。
- Hacktoberfest 致谢名单只有五人、合计十个贡献，直观反映了 2018 年 Grafana 外部贡献的体量，主要开发仍由核心团队完成。
- 同一批修复里既有安全（XSS、LDAP 权限）也有体验（单位回退、变量依赖、kiosk），说明 5.3.x 已进入「边修边打磨」阶段，升级风险低但没有新功能。
- 三场活动（OSMC、InfluxDays、KubeCon NA）的演讲主题都指向同一方向：把日志与 tracing 接进 Grafana，做成统一的故障响应界面。
