# Kubernetes 发布：0.16.0

> 原文标题：Kubernetes Release: 0.16.0
> 原文链接：https://kubernetes.io/blog/2015/05/kubernetes-release-0160/
> 发布日期：2015-05-00

---

## 核心要点

- v1 正式从 v1beta3 克隆出来并在 apiserver 中暴露，这是 Kubernetes API 走向稳定版的起点。
- `delete` 默认真的会停掉资源，配合新增的 RollingUpdater 清理策略与改进的滚动更新（支持动态生成下一代 RC、支持 rename），发布与回收行为趋于确定。
- 新增 `PersistentVolumeClaimBinder`，PV/PVC 的绑定逻辑第一次成为独立组件；同时新增 Pod template 作为独立类型。
- AWS 相关修复集中落地：`GetNodeAddresses` 返回公网与私网地址、改进已有 VPC 与子网复用、minion hostname 恢复为全限定名。
- 新增 `kubectl validate` 做集群健康检查、新增 PortForward 到 runtime API、ResourceQuota 开始统计 secret 与 volume claim 的对象数量。
- 这一版仍处于 v1beta3 收尾与 v1 落地并存阶段：大量示例（Cassandra、Storm、Spark、Guestbook、Kibana、Phabricator）被逐个迁到 v1beta3。

## 导读

这是 Kubernetes 0.16.0 的发行说明，形式上是一份长长的 pull request 清单，但主线很清楚：v1 API 开始出现、删除语义被纠正、滚动更新被补完、PV/PVC 绑定逻辑成型。它回答的是"从 0.15.0 到 0.16.0 这不到一个月里，哪些行为变化会影响我的集群"。读完之后你能判断这一版的兼容性风险在哪里——尤其是 `delete` 默认行为的改变、以及 v1beta3 迁移给示例与日志代理带来的连锁改动。清单里的 PR 编号也方便你顺着 GitHub 回溯每一项的具体实现。

---

2015 年 5 月 11 日，星期一

版本说明：

- 使用 coreos 镜像作为工作节点搭建 Kubernetes 集群 [#7445](https://github.com/GoogleCloudPlatform/kubernetes/pull/7445)（dchen1107）
- 把 v1beta3 克隆为 v1，并在 apiserver 中暴露 [#7454](https://github.com/GoogleCloudPlatform/kubernetes/pull/7454)（nikhiljindal）
- Late-initializers 的 API 约定 [#7366](https://github.com/GoogleCloudPlatform/kubernetes/pull/7366)（erictune）
- 集群日志的 Elasticsearch 升级到 1.5.2 [#7455](https://github.com/GoogleCloudPlatform/kubernetes/pull/7455)（satnam6502）
- 让 delete 默认真的停掉资源 [#7210](https://github.com/GoogleCloudPlatform/kubernetes/pull/7210)（brendandburns）
- 让 kube2sky 使用 token-system-dns secret、指向 https endpoint …… [#7154](https://github.com/GoogleCloudPlatform/kubernetes/pull/7154)（cjcullen）
- 更新 CoreOS 裸金属文档至 0.15.0 [#7364](https://github.com/GoogleCloudPlatform/kubernetes/pull/7364)（hvolkmer）
- 在 `describe service` 中打印具名端口 [#7424](https://github.com/GoogleCloudPlatform/kubernetes/pull/7424)（thockin）
- **AWS**
- 在 GetNodeAddresses 中返回公网与私网地址 [#7040](https://github.com/GoogleCloudPlatform/kubernetes/pull/7040)（justinsb）
- 改进对已有 VPC 与子网的获取 [#6606](https://github.com/GoogleCloudPlatform/kubernetes/pull/6606)（gust1n）
- 为 minion 设置 hostname_override，改回全限定名 [#7182](https://github.com/GoogleCloudPlatform/kubernetes/pull/7182)（justinsb）
- **迁移到 v1beta3**
- 把节点级日志代理迁移到 v1beta3 [#7274](https://github.com/GoogleCloudPlatform/kubernetes/pull/7274)（satnam6502）
- 从 pkg/ 中移除更多对 v1beta1 的引用 [#7128](https://github.com/GoogleCloudPlatform/kubernetes/pull/7128)（nikhiljindal）
- 把 examples/cassandra 更新到 api v1beta3 [#7258](https://github.com/GoogleCloudPlatform/kubernetes/pull/7258)（caesarxuchao）
- 把 Elasticsearch 日志迁移到 v1beta3 并去掉 salt [#7246](https://github.com/GoogleCloudPlatform/kubernetes/pull/7246)（satnam6502）
- 为 v1beta3 更新 examples/storm [#7231](https://github.com/GoogleCloudPlatform/kubernetes/pull/7231)（bcbroussard）
- 为 v1beta3 更新 examples/spark [#7230](https://github.com/GoogleCloudPlatform/kubernetes/pull/7230)（bcbroussard）
- 把 Kibana RC 与 service 更新到 v1beta3 [#7240](https://github.com/GoogleCloudPlatform/kubernetes/pull/7240)（satnam6502）
- 把 guestbook 示例更新到 v1beta3 [#7194](https://github.com/GoogleCloudPlatform/kubernetes/pull/7194)（nikhiljindal）
- 把 Phabricator 示例更新到 v1beta3 [#7232](https://github.com/GoogleCloudPlatform/kubernetes/pull/7232)（bcbroussard）
- 让 Kibana pod 使用 v1beta3 与 Elasticsearch 通信 [#7206](https://github.com/GoogleCloudPlatform/kubernetes/pull/7206)（satnam6502）
- 校验 Node IP；清理校验代码 [#7180](https://github.com/GoogleCloudPlatform/kubernetes/pull/7180)（ddysher）
- 为 runtime API 增加 PortForward [#7391](https://github.com/GoogleCloudPlatform/kubernetes/pull/7391)（vmarmol）
- kube-proxy 使用 token 访问 apiserver 的 443 端口 [#7303](https://github.com/GoogleCloudPlatform/kubernetes/pull/7303)（erictune）
- 把日志相关目录移到我认为它们该在的位置 [#7014](https://github.com/GoogleCloudPlatform/kubernetes/pull/7014)（a-robinson）
- 既然外部负载均衡器是异步创建的，就让客户端 service 请求使用默认超时 [#6870](https://github.com/GoogleCloudPlatform/kubernetes/pull/6870)（a-robinson）
- 修复 kube-proxy 在 service 公网 IP 变化时不更新 iptables 规则的 bug [#6123](https://github.com/GoogleCloudPlatform/kubernetes/pull/6123)（a-robinson）
- PersistentVolumeClaimBinder [#6105](https://github.com/GoogleCloudPlatform/kubernetes/pull/6105)（markturansky）
- 修复提交错误 secret 时的校验信息 [#7356](https://github.com/GoogleCloudPlatform/kubernetes/pull/7356)（soltysh）
- 支持多个 k8s 集群的第一步 [#6006](https://github.com/GoogleCloudPlatform/kubernetes/pull/6006)（justinsb）
- 让 secrets E2E 测试中的 namespace 处理保持一致 [#7361](https://github.com/GoogleCloudPlatform/kubernetes/pull/7361)（pmorie）
- 为 RollingUpdater 增加清理策略 [#6996](https://github.com/GoogleCloudPlatform/kubernetes/pull/6996)（ironcladlou）
- 客户端访问使用窄作用域接口 [#6871](https://github.com/GoogleCloudPlatform/kubernetes/pull/6871)（ironcladlou）
- 关于 GlusterFS 卷插件中严重 bug 的警告 [#7319](https://github.com/GoogleCloudPlatform/kubernetes/pull/7319)（wattsteve）
- **滚动更新**
- 改进滚动更新的第一部分：允许动态生成下一代 replication controller [#7268](https://github.com/GoogleCloudPlatform/kubernetes/pull/7268)（brendandburns）
- 滚动更新的进一步实现：增加 rename [#7279](https://github.com/GoogleCloudPlatform/kubernetes/pull/7279)（brendandburns）
- 增加基础的 apiserver 授权测试 [#7293](https://github.com/GoogleCloudPlatform/kubernetes/pull/7293)（ashcrow）
- e2e 测试中遇到版本冲突错误时重试 pod 更新 [#7297](https://github.com/GoogleCloudPlatform/kubernetes/pull/7297)（quinton-hoole）
- 增加 `kubectl validate` 命令做集群健康检查 [#6597](https://github.com/GoogleCloudPlatform/kubernetes/pull/6597)（fabioy）
- coreos/azure：升级 Weave 版本，以及各种其他增强 [#7224](https://github.com/GoogleCloudPlatform/kubernetes/pull/7224)（errordeveloper）
- Azure：集群初始化时等待 salt 执行完成 [#6576](https://github.com/GoogleCloudPlatform/kubernetes/pull/6576)（jeffmendoza）
- 收紧 label 解析 [#6674](https://github.com/GoogleCloudPlatform/kubernetes/pull/6674)（kargakis）
- 修复单个对象的 watch [#7263](https://github.com/GoogleCloudPlatform/kubernetes/pull/7263)（lavalamp）
- 升级 go-dockerclient 依赖以支持 CgroupParent [#7247](https://github.com/GoogleCloudPlatform/kubernetes/pull/7247)（guenter）
- 让 secret 卷插件具备幂等性 [#7166](https://github.com/GoogleCloudPlatform/kubernetes/pull/7166)（pmorie）
- 重新配置 Salt，去掉 GCE 上的 nginx [#6618](https://github.com/GoogleCloudPlatform/kubernetes/pull/6618)（roberthbailey）
- 回滚 "让 kube2sky 使用 token-system-dns secret、指向 https e… [#7207](https://github.com/GoogleCloudPlatform/kubernetes/pull/7207)（fabioy）
- 把 Pod template 作为独立类型 [#5012](https://github.com/GoogleCloudPlatform/kubernetes/pull/5012)（smarterclayton）
- iscsi 测试：为 attach 与 detach 调用增加显式检查 [#7110](https://github.com/GoogleCloudPlatform/kubernetes/pull/7110)（swagiaal）
- 为列出 pods 增加 field selector [#7067](https://github.com/GoogleCloudPlatform/kubernetes/pull/7067)（ravigadde）
- 节点可调度性变化时记录事件 [#7138](https://github.com/GoogleCloudPlatform/kubernetes/pull/7138)（pravisankar）
- 解决 [#6812](https://github.com/GoogleCloudPlatform/kubernetes/issues/6812)，限制负载均衡器名称长度 [#7145](https://github.com/GoogleCloudPlatform/kubernetes/pull/7145)（caesarxuchao）
- 把错误字符串转换为规范的校验错误 [#7131](https://github.com/GoogleCloudPlatform/kubernetes/pull/7131)（rjnagal）
- ResourceQuota 增加对 secret 与 volume claim 的对象计数支持 [#6593](https://github.com/GoogleCloudPlatform/kubernetes/pull/6593)（derekwaynecarr）
- pod 子资源使用 Pod.Spec.Host 而不是 Pod.Status.HostIP [#6985](https://github.com/GoogleCloudPlatform/kubernetes/pull/6985)（csrwng）
- 缩减副本数时优先删除非运行中的 pod [#6992](https://github.com/GoogleCloudPlatform/kubernetes/pull/6992)（yujuhong）
- 带 Dashboard 组件的 Kubernetes UI [#7056](https://github.com/GoogleCloudPlatform/kubernetes/pull/7056)（preillyme）

下载请访问 <https://github.com/GoogleCloudPlatform/kubernetes/releases/tag/v0.16.0>

> 💡 **译注**：为什么「让 delete 默认真的停掉资源」（#7210）值得单独拎出来？在这之前，`kubectl delete` 对某些资源只是把它从存储里抹掉，底下的 Pod 可能还在节点上跑，于是「删了却还在跑」成了当时最常被抱怨的行为。这一版把语义扭转成「删除先停、再清」，代价是删除变慢、需要处理级联与 finalizer 的中间态——今天 `metadata.finalizers` 与 `deletionTimestamp` 那一整套机制，正是从这种「删除是一个过程而不是一次写入」的认知里长出来的。同一版的 `PersistentVolumeClaimBinder`（#6105）也是同类思路：绑定不再由用户手动填写 PV 名字，而由控制循环根据容量与访问模式去撮合。

- [←上一篇](https://kubernetes.io/blog/2015/05/appc-support-for-kubernetes-through-rkt/)
- [下一篇→](https://kubernetes.io/blog/2015/05/Weekly-Kubernetes-Community-Hangout/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **v1 从 v1beta3 克隆出来**是这一版最有长期影响的一步：API 稳定化第一次有了具体动作，而不是只有讨论。
- **删除语义被纠正**（#7210）：`delete` 从「抹掉记录」变成「先停资源」，这也意味着删除开始具备异步与中间态，客户端不能再假设删完即消失。
- **滚动更新补完**（#7268、#7279、#6996）：动态生成下一代 RC、支持 rename、可配置清理策略，是后来 Deployment 的前置能力。
- **存储侧出现控制循环**（#6105 PersistentVolumeClaimBinder）：PV/PVC 由 binder 撮合，用户不必再手填 `volumeName`。
- **迁移成本是这一版的隐性代价**：示例、日志代理、Kibana、Salt 配置都在向 v1beta3 迁移，跨版本升级时要一并核对，否则会出现「二进制升了、清单没升」的错配。
