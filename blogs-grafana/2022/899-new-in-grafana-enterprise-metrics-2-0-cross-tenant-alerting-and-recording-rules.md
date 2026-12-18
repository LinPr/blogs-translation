# Grafana Enterprise Metrics 2.0 新特性：跨租户告警与记录规则

> 原文标题：New in Grafana Enterprise Metrics 2.0: Cross-tenant alerting and recording rules
> 原文链接：https://grafana.com/blog/new-in-grafana-enterprise-metrics-2-0-cross-tenant-alerting-and-recording-rules/
> 发布日期：2022-04-14

---

## 核心要点

- GEM 2.0 构建在 Grafana Mimir 2.0 之上，继承 Mimir 已验证可承载 10 亿活跃序列的规模能力，同时补齐大规模运维所需的租户管理能力。
- 跨租户告警与记录规则的核心是规则组里的 `source_tenants` 字段：一条规则组可同时读取 team-a、team-b 等多个租户的数据，不必引入联邦数据源，也不必把同一份数据写两遍。
- 权限前提是对所有 `source_tenants` 都持有 `metrics:read` scope；GEM 把创建规则时用的 access policy 名称存进规则组，每次规则存储同步都复核一次，权限被收回则规则停止评估。
- 规则评估结果写回规则组创建时所在的租户，因此 Infra 这类管理团队可以拥有「业务租户自己删不掉」的规则组，避免误删导致全局告警失效。
- 同一套机制还能做数据复制：在目标租户里建一条「查询就是指标名」的记录规则，即可把源租户的整条指标持续镜像过去。
- 当前限制明确：跨租户规则只能在 Grafana Alerting UI 中查看，创建与编辑必须通过 `mimirtool` 或 ruler API；UI 内编辑计划后续补齐。

## 导读

GEM 2.0 是 Grafana Enterprise Metrics 的一次大版本更新，底子是刚开源的 Grafana Mimir 2.0。这篇文章聚焦其中一项实验性能力：让一条告警或记录规则同时读取多个租户的数据。它先讲清单租户规则在大组织里会怎样退化成「每个租户抄一遍 YAML」，再给出 `source_tenants` 的用法与一段可抄的规则定义，最后花大篇幅解释一个真正棘手的问题——规则在系统内部持续运行、不经过边缘鉴权，权限被收回后如何让它停下来。读者能拿到的是一套「既做跨租户聚合、又不破坏既有 access control 模型」的具体设计。

---

在发布全新的开源 TSDB [Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt) 之后，我们很高兴紧接着推出 [Grafana Enterprise Metrics 2.0](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt)。

GEM 2.0 构建在 [Grafana Mimir 2.0](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 之上。Mimir 是我们易于运维、面向大规模场景的数据库，我们已经展示过它能承载超过 [10 亿活跃序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)。这意味着 GEM 2.0 继承了 Mimir 的全部亮点，包括易于部署、原生多租户、高可用、持久化的长期指标存储，以及出色的查询性能。

但 GEM 还包含一些额外功能，用来满足用户在自己的组织内大规模运维时序数据库的需要，其中就包括简化的租户管理。GEM 2.0 为此新增的一项能力，是实验性的跨租户告警与记录规则。

## 单租户告警与记录规则如何工作

默认情况下，GEM 把告警与记录规则当作限定在单个租户内的查询来运行。举例来说，你可以为组织里的某个团队建一个租户，命名为 "Team A"。然后你就能设置一条记录规则，读取并处理存放在 Team A 租户里的序列。但如果你想把同一条规则部署到多个团队，就必须在每个团队的租户里分别创建规则组。在大组织里，这种做法很快就会变得难管理且繁琐。

我们也遇到过这样的用户：他们想聚合自己的指标，并对所有记录规则的结果进行分析，而这最终意味着要在基础设施里再引入一个联邦数据源。另一种选择呢？把每个租户的数据写两遍——一遍写进租户本身，一遍写进需要总览视图的管理员租户。这会带来显而易见（且负面）的后果。

告警也存在同样的摩擦。要在整个组织里部署相同的告警规则，你得为每个租户分别管理 YAML 规则。这意味着一次影响多个租户的故障，会触发一场告警风暴——每个受影响的租户各来一条。

## GEM 2.0 的跨租户告警与记录规则是什么

为了解决以上所有痛点，GEM 2.0 继承了 Grafana Mimir 对跨租户告警与记录规则的实验性支持，这类规则可以基于多个租户的数据运行。

现在，你不必再在各个租户里分别管理告警与记录规则，只要在规则组里设置 `source_tenants` 字段，就能创建一个使用多个租户数据的单一规则组。翻译一下：GEM 2.0 让你一次监控所有租户，既不需要额外的数据源，也不需要复制数据。

## 跨租户告警与记录规则如何工作

在上面的例子里，`source_tenants` 是 Team A 和 Team B，而 Team Infra 需要同时监控这两个租户。

借助 GEM 2.0 的跨租户记录规则能力，Team Infra 可以用同一套记录规则同时监控 Team A 和 Team B，而无需复制数据。Team A 的指标（右上）显示请求错误每 2 分钟出现一次尖峰；Team B 的指标（右下）显示请求失败每 5 分钟出现一次峰值。有了跨租户记录规则，Team Infra 也能看到 Team A 与 Team B 汇总后的统一数据（左上），从而基于两个租户的整体表现创建告警。在左下这个例子里，就配置了一条跨租户告警规则：当两个租户的错误率同时升高时触发。

下面是跨租户规则组的定义（federated-rules.yaml）：

```
groups:
    - name: http-requests-results
      interval: 15s
      source_tenants: [team-a, team-b]
      rules:
          - record: result:my_app_http_requests_total:sum
            expr: sum by (result) (rate(my_app_http_requests_total[1m]))

          - alert: HTTPRequestsHighFailureRate
            expr: sum by (result) (rate(my_app_http_requests_total{result="failure"}[1m])) > 1.1
            for: 15s
```

GEM 2.0 的跨租户告警规则在某些场景下尤其有用，比如你想针对一个存在于多个租户中的指标设置告警。举例来说，假设你的团队要监控多个团队的 CPU 使用率。如果某个租户已经跑满 100% CPU 并被限流（而他们自己甚至没意识到），你可以建一条跨租户告警规则，在整个组织范围内找出 CPU 使用率达到 100% 的服务、Pod、机器或容器，并发出告警，指出那些负载过高的目标。

另一个例子：如果你的团队在监控和维护数据库，并且希望只要有客户开始看到数据库报错就收到告警，那么用跨租户告警规则，你可以建一条规则，把所有租户的错误计数加起来，从而找出错误数最高的数据库。这样一来，只要有租户的错误开始增多，你就会收到告警。同样的思路也适用于设置一条全局告警，标出任意租户中出现的高延迟查询。

### 访问控制

与 Grafana Mimir 不同，在把这个新特性纳入 Grafana Enterprise Metrics 时，我们必须面对一个大问题：如何让它与 GEM 既有的访问控制系统协同工作？具体而言，我们如何评估跨租户规则组，并确保它们仍然被授权读取指定 `source_tenants` 的数据？

要读取其他租户的指标，你需要对所有那些租户都有 `metrics:read` scope。这里的挑战在于，GEM 的鉴权只发生在边缘——推送指标时、执行查询时等等。而规则一旦部署，就会在内部持续运行（每 15 秒、每 1 分钟一次……），继续评估规则并不需要任何 token。所以，如果在规则组创建之后有人改了访问策略，这个规则组仍会继续运行下去。

为了绕开这个问题，我们现在把创建规则时所用的 access policy 名称存进规则组里。每次规则存储同步时，我们都会检查该策略是否仍然允许对这些 `source_tenants` 执行 `metrics:read`。如果权限已被移除（例如访问策略被修改，去掉了对某个源租户的读权限），规则就会停止评估。这样，GEM 2.0 便无缝融入了 GEM 既有的访问控制模型。

下图示意一条跨租户规则组从授权、提交流转到持续复核的完整路径：

![跨租户规则组的生命周期：管理员先用覆盖各 source_tenants 的 access policy 换取 token，规则组提交时把 policy 名一起存下；ruler 在内部持续评估，每次规则存储同步都重新核对该 policy 是否仍具备 metrics:read，权限被收回即停止评估。](/images/posts/grafana/899-new-in-grafana-enterprise-metrics-2-0-cross-tenant-alerting-and-recording-rules/01-cross-tenant-rules.svg)

要在 GEM 2.0 中配置跨租户告警或记录规则，管理员先从创建 access policy 开始。在上面的例子里，我们把 Team A 和 Team B 认定为 `source_tenants`，并在该 access policy 内定义适用于 Team A 与 Team B 的规则。然后管理员会生成一个 token，它相当于创建新规则组时的密码。规则评估的输出会写入该规则组被创建时所属的那个租户。

### 管理员收益

借助跨租户告警与记录规则，GEM 2.0 让管理员可以把管理性规则组与各租户自己的规则组分开。因此，如果 Team Infra 建了一条监控所有租户 CPU 使用率的告警规则，Team A 或 Team B 里的用户就无法误删这条规则（从而弄坏 Team Infra 的告警）。

你也可以用联邦规则把数据原样复制到其他租户。如果 Team A 正在提交的数据你希望在 Team B 里也能查询，那么 Team Infra 可以在 Team B 里建一条记录规则，其中查询就是那个指标名本身。这就会开始把整条指标及其后续所有数据写入 Team B。

> 💡 **译注**：这里的难点不是「跨租户读数据」，而是「规则在部署之后还要不要重复鉴权」。GEM 的鉴权在设计上只发生在边缘（Push、Query 等入口），而 ruler 是内部常驻组件，评估规则时手里没有 token。如果只在创建规则组那一刻校验一次授权，那么此后管理员收回某个租户的读权限也不会让规则停下来——这会形成一个长期的越权读取通道。把 access policy 名称随规则组一起持久化、并在每次规则存储同步时重算一次权限，等价于把「一次性授权」改成「随配置变更持续生效的授权」，也因此能自然处理权限被收窄的场景。代价是规则的可用性现在依赖于同步检查，policy 名一旦对不上，规则会静默停跑，排障时需要把这里当成一个检查点。

## 了解更多 GEM 2.0

就目前而言，你只能在 Grafana Alerting UI 里查看跨租户告警与记录规则；创建或编辑这些规则只能通过 [mimirtool](https://grafana.com/docs/mimir/latest/operators-guide/tools/mimirtool/?pg=blog&plcmt=body-txt) 或直接调用 [ruler API](https://grafana.com/docs/mimir/latest/operators-guide/reference-http-api/?pg=new-in-grafana-enterprise-metrics-2-0-cross-tenant-alerting-and-recording-rules&plcmt=in-text#set-rule-group)。未来我们打算支持通过 Alerting UI 创建和修改跨租户告警与记录规则，让用户获得与单租户规则一致的点击式体验。

想进一步了解跨租户告警与记录规则，请阅读我们的 [GEM 2.0 文档](https://grafana.com/docs/metrics-enterprise/latest/tenant-management/tenant-federation/?pg=new-in-grafana-enterprise-metrics-2-0-cross-tenant-alerting-and-recording-rules&plcmt=in-text#cross-tenant-alerting-and-recording-rules)以及[联邦记录规则文档](https://grafana.com/docs/mimir/latest/operators-guide/reference-http-api/?src=fb&pg=plugins&plcmt=table#set-rule-group)。

*如果你想进一步了解 Grafana Enterprise Metrics，可以报名参加我们将于 4 月 19 日举办的免费网络研讨会[「Grafana 指标入门：Prometheus、Grafana Mimir、Graphite 及更多」](https://grafana.com/go/webinar/intro-to-metrics-with-grafana-prometheus-mimir-graphite-and-beyond/?pg=blog&plcmt=body-txt)*。

*如果你希望今天就试用 Grafana Enterprise Metrics，也欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics%2F%3Fpg&plcmt=body-txt&pg=new-in-grafana-enterprise-metrics-2-0-cross-tenant-alerting-and-recording-rules)*！

---

## 总结

- **解决的是「规则的复制成本」，不是「查询的复制成本」**：此前要跨团队复用同一套规则，只能每个租户各抄一份 YAML，一次故障就触发多条重复告警；`source_tenants` 把这份重复收敛到一个规则组。
- **替代方案都很贵**：引入联邦数据源等于多一层要运维的组件；写两份数据则直接让存储与写路径翻倍。跨租户规则是在 ruler 内部解决，不动数据写入路径。
- **授权模型是这项能力真正的工程难点**：规则组持久化 access policy 名称，并在每次规则存储同步时复核 `metrics:read`，才能让「收回权限」对常驻规则生效。
- **权限与数据流向要分开理解**：读的是多个租户的数据，写的是规则组创建时所在的租户。这也是管理团队能拥有「业务租户删不掉」的规则组的机制来源。
- **能力边界当时很明确**：实验性功能，UI 只读，写操作必须走 `mimirtool` 或 ruler API；规则被 policy 复核判停后不会自动恢复，需要重新确认授权。
