# Grafana Cloud 托管 Prometheus 的一次生产故障：糟糕的 etcd 客户端配置

> 原文标题：How a production outage in Grafana Cloud’s Hosted Prometheus service was caused by a bad etcd client setup
> 原文链接：https://grafana.com/blog/how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup/
> 发布日期：2020-04-08

---

## 核心要点

- 2020 年 3 月 16 日 11:19 UTC，Grafana Cloud 托管 Prometheus 在 London 区域出现约 12 分钟的部分写入故障，数据延迟写入但没有丢失。
- 根因不是 etcd 本身：Kubernetes 版本升级强杀 etcd leader 后，新 leader 10 秒内就选出来了，但 distributor 到旧 master 的 TCP 连接卡死，导致后续取 key 报 `context deadline exceeded`。
- 真正的缺陷在 Cortex 的 etcd 客户端配置：`DialKeepAliveTime` / `DialKeepAliveTimeout` / `PermitWithoutStream` 没设，gRPC keepalive 探针不生效，死连接无法被及时发现。
- 告警靠 SLO-based alerting，11:31 才触发，比故障起点晚了 11 分钟；当时错误率 20%，按此速率约 18 小时才会击穿月度 SLA。
- 修复动作有两层：给 etcd 客户端开启 keepalive（PR #2278，已在 dev 环境用 `iptables` 丢包复现验证），以及修掉 Kubernetes 升级流程里 Pod 与机器不能优雅终止的问题。
- 故障期间与复盘全靠 Grafana Loki 查日志，显著缩短了恢复时间。

## 导读

这是一份写得相当克制的故障复盘，回答的是「一个节点被正常运维动作杀掉，怎么会让写入链路挂掉 12 分钟」。结论有点反直觉：容错设计生效了（leader 10 秒完成切换），真正失守的是客户端的死连接检测——服务端换了人，客户端还在朝已死的 TCP 连接上写。读完你能拿到三样东西：一条完整的故障时间线、一段可以直接照抄的 `clientv3.Config` keepalive 配置、以及「SLO 告警在高错误率低影响场景下会慢半拍」这个容易被忽略的边界。

---

2020 年 3 月 16 日，Grafana Cloud 的托管 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup&plcmt=in-text) 在向 Hosted Prometheus 服务的 London 区域写入时，出现了约 12 分钟的部分故障，导致数据存储延迟，但没有数据丢失。对受此事件影响的客户，我表示歉意。提供你们需要的监控工具是我们的职责，当它们不可用时，我们就是在给你们添麻烦。我们非常严肃地对待这次故障。这篇博客说明发生了什么、我们如何响应，以及我们正在做什么来确保它不再发生。

## 背景

Grafana Cloud Hosted Prometheus 服务基于 [Cortex](https://github.com/cortexproject/cortex) 构建，这是一个 CNCF 项目，目标是做出水平可扩展、高可用、多租户的 Prometheus 服务。

2019 年 1 月，我们增加了这样的能力：把[成对的 HA Prometheus 副本](https://grafana.com/blog/2019/10/03/deduping-ha-prometheus-samples-in-cortex/?pg=how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup&plcmt=in-text)的指标发到同一个 Hosted Prometheus 实例，并在摄入时对这些指标去重。为了实现这一点，我们会记录「我们已选举接受写入」的那个副本的身份；如果连续 15 秒没看到这个副本的指标，我们就改为接受下一个收到写入的副本，从而切换「被选举」的副本。为了跟踪这些身份，我们使用 [etcd](https://etcd.io/)——一个基于 [raft](https://raft.github.io/) 的分布式键值存储，Kubernetes 也用它来存运行时与配置数据。

> 💡 **译注**：为什么要为「哪个副本在写」单独存一份状态，而不是让两个副本都写、查询时再去重？因为 Cortex 的去重发生在写入路径上（distributor 决定接收谁的数据），而不是读取时。这个「选举结果」必须是所有 distributor 实例共享的强一致状态，否则两个 distributor 各自认一个副本，同一份样本就会被写两次。用 etcd 而不是 Cortex 自己的 ring，是因为这份状态要跨 distributor 副本、且对一致性极其敏感；代价就是把 etcd 的可用性和客户端连接管理也拖进了写入的关键路径——后面故障正是从这个依赖里长出来的。

## 故障经过

3 月 16 日 11:19:00 UTC，运行 etcd leader 的节点被一次计划内的 Kubernetes 版本升级突然终止。按设计，约 10 秒后另一个 etcd 副本自动成为 leader。

大约 60 秒后，Cortex distributor 的两个副本（distributor 是写入路径上负责样本去重的服务）在尝试从 etcd 集群取 key 时开始记录 `context deadline exceeded`，经由这些副本的部分客户写入开始失败。

问题源自 distributor 到旧 etcd master 的一条卡死的 TCP 连接——当底层节点死亡、TCP 连接没有被优雅关闭时，就可能出现这种情况。

## 检测与恢复

我们使用[基于 SLO 的告警](https://grafana.com/blog/2019/11/27/kubecon-recap-how-to-include-latency-in-slo-based-alerting/?pg=how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup&plcmt=in-text)，它在 11:31 通知了我们的值班工程师——距离问题开始整整 11 分钟。由于这个问题表现为 20% 的错误率，按这个速率要约 18 小时才会击穿我们的月度 SLA。

受影响的 distributor 在 11:32 被重启，错误随之停止，事故结束。

## 经验教训

从这次故障中学习，并落实措施确保它不再发生，这一点很重要。

故障总时长 12 分钟。由于超时错误会被 Prometheus 的 remote_write 视为可恢复错误，失败的写入由发送端重试，命中其他 distributor 副本后成功。这意味着本次故障没有造成数据丢失。

etcd 客户端支持 gRPC keepalive 探针，但 Cortex 里没有正确配置它。我们在开发环境里用 `iptables` 规则复现了该故障——在 distributor 实例和它所连的 etcd 实例之间丢包。[在 etcd 客户端里启用 keepalive 探针](https://github.com/cortexproject/cortex/pull/2278)被证明能避免这个问题：

```go
cli, err := clientv3.New(clientv3.Config{
    Endpoints:   cfg.Endpoints,
    DialTimeout: cfg.DialTimeout,
+   DialKeepAliveTime:    10 * time.Second,
+   DialKeepAliveTimeout: 2 * cfg.DialTimeout,
+   PermitWithoutStream:  true,
})
```

> 💡 **译注**：gRPC 默认不做应用层保活，连接空闲时也不发心跳，所以「对端已经死了」这件事客户端要等到下一次读写失败才会知道——而 TCP 层在节点硬断电时可能长时间没有任何反馈（没有 FIN/RST 可收）。`DialKeepAliveTime` 让客户端每 10 秒发一次 PING，`DialKeepAliveTimeout` 决定等多久算超时，`PermitWithoutStream` 则是关键中的关键：默认情况下没有活跃流就不发 PING，而 etcd 的 watch/lease 场景常常处于无流状态，所以不打开它，前两个参数等于白设。

我们还与基础设施团队跟进，弄清机器为何被突然终止：由于 etcd Pod 由 [etcd operator](https://github.com/coreos/etcd-operator) 管理，我们的脚本不知道如何优雅地重新调度它们。此外，脚本用来终止实例的 API 调用只给实例约 90 秒完成干净关闭。我们正在努力确保今后的 Kubernetes 升级流程能优雅地终止 Pod 和机器。

> 💡 **译注**：把「优雅终止」和「死连接检测」分开看，是两个不同层面的问题。这次 Kubernetes 侧的问题即使修好，也只能减少「突然死亡」的概率，不能消除——机器会坏、网络会断。客户端 keepalive 修的是「无论如何都能在秒级发现对端已死」，这是更根本的一层；只做前者，等于把可用性寄托在运维不出错上。

这次故障也不全是坏消息：我们重度依赖 [Grafana Loki](https://grafana.com/oss/loki?pg=how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup&plcmt=in-text)——我们新的日志聚合系统——在故障期间、恢复过程中以及事后复盘中快速翻查日志。没有 Loki，我们不可能这么快、这么准地完成这些工作。这意味着我们用户侧的恢复时间更短，也意味着在压力巨大的阶段我们的心智负担更小。

---

![故障时间线：etcd leader 节点被升级强杀后新 leader 10 秒内就位，但 distributor 卡在旧连接上，11 分钟后才被 SLO 告警发现。](/images/posts/grafana/385-how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup/01-timeline.svg)

上图把 12 分钟里发生的事按时间排开，值得注意的是三段空白：leader 切换只用了 10 秒，从切换完成到出现错误隔了约 60 秒（客户端要等一次调用超时才察觉），而告警又晚了 11 分钟。故障恢复靠的是重启，不是自愈。

![同一份连接在改动前后的差别：没有 keepalive 时客户端无法察觉对端已死，开启探针后 10 秒一次 PING 就能触发重连与新 leader 发现。](/images/posts/grafana/385-how-a-production-outage-in-grafana-clouds-hosted-prometheus-service-was-caused-by-a-bad-etcd-client-setup/02-keepalive.svg)

## 总结

- **容错分两层，别只做一半**：服务端选举（10 秒换 leader）是「服务端能自愈」，客户端 keepalive 是「客户端能发现」。缺后者，前者做得再好也没用——distributor 会把请求一直发往死连接。
- **`PermitWithoutStream` 是最容易漏的参数**：不打开它，`DialKeepAliveTime` 在无活跃流的连接上根本不生效，这正是 etcd 客户端的典型形态，配置里看起来开了、实际等于没开。
- **用丢包复现，而不是等下一次事故**：`iptables` 在 dev 环境模拟节点失联，是这类连接层问题唯一可靠的验证手段；只在正常环境里点一遍「重启 etcd」通常复现不出卡死。
- **SLO 告警适合衡量影响，不适合衡量故障**：20% 错误率离月度 SLA 还有 18 小时，告警因此晚了 11 分钟。这类「服务没全挂但一直报错」的中等故障，需要补充更贴近用户感知的短窗口检测。
- **写入路径的可恢复性救了这次事故**：超时被 remote_write 判为可重试，样本最终落到别的 distributor，所以 12 分钟只体现为延迟而非丢数据——把远端写入设计成可重试，比追求零故障更现实。
