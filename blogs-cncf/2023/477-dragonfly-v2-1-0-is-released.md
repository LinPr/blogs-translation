# Dragonfly v2.1.0 发布

> 原文标题：Dragonfly v2.1.0 is released!
> 原文链接：https://www.cncf.io/blog/2023/08/07/dragonfly-v2-1-0-is-released/
> 发布日期：2023-08-07
> 原文作者：Dragonfly 维护者团队

---

## 核心要点

- Dragonfly v2.1.0 发布，核心交付是 Console v1.0.0：manager 首次提供图形化控制台，用户不必再直接调 API 操作集群。
- 新增网络拓扑能力，可探测 peer 之间的网络延迟，为调度器提供更好的调度依据。
- **破坏性变更**：scheduler cluster 与 seed peer cluster 之间的 M:N 关系不再支持；今后一个 P2P 集群就是 manager 里的一个集群，只包含一个 scheduler 集群和一个 seed peer 集群。
- dfstore 新增 `GetObjectMetadatas` 与 `CopyObject`，使 Dragonfly 可以作为 JuiceFS 的后端。
- AI 推理场景落地：Triton Inference Server 与 TorchServe 已用 Dragonfly 分发模型文件，Fluid 基于 JuiceFS 运行时通过 Dragonfly 下载数据（后两者计划在 v2.1.1 发布）。
- 社区新增 4 位 Maintainer，分别来自火山引擎、百度、Intel 和大连理工大学。

## 导读

这是一篇典型的项目发版公告，信息密度集中在 changelog 式的条目里。值得注意的不是单个 feature，而是两条线：一条是**可运营性**——Console v1.0.0、personal access token、rest server 的 TLS、manager 里的 cluster 概念，说明项目在补齐「给人用」的那一层；另一条是**AI 基础设施**——P2P 分发从容器镜像场景延伸到了模型文件分发，Triton、TorchServe、Fluid 都在接。文中还明确写了一条破坏性变更，涉及 scheduler 与 seed peer 集群的拓扑模型，升级前需要重点确认。

---

Dragonfly v2.1.0 发布了！🎉🎉🎉 感谢 [Xinxin Zhao](https://github.com/1zhaoxinxin) 帮忙重构 [console](https://github.com/dragonflyoss/console)，manager 现在为用户提供了新的 console 来操作 Dragonfly。欢迎访问 [d7y.io](https://d7y.io) 网站。

## 功能特性

- [Console v1.0.0](https://github.com/dragonflyoss/console/tree/release-1.0.0) 发布，为用户提供操作 Dragonfly 的新 console。
- 新增网络拓扑功能，可以探测 peer 之间的网络延迟，从而提供更好的调度能力。
- 提供在 manager 中控制调度器各项特性的能力。如果某个调度器特性没有出现在 feature flags 中，该调度器就不再提供对应的能力（例如预热）。
- dfstore 新增 `GetObjectMetadatas` 与 `CopyObject`，支持把 Dragonfly 用作 JuiceFS 的后端。
- manager 新增 personal access token 功能，personal access token 包含访问 restful open api 的安全凭证。
- manager 的 rest server 新增 TLS 配置。
- 修复在没有可用 scheduler 地址时 dfdaemon 启动失败的问题。
- manager 中新增 cluster 概念，一个 cluster 包含一个 scheduler cluster 和一个 seed peer cluster。
- 修复 dfdaemon 开启并发时 dfstore 下载对象失败的问题。
- scheduler 配置中新增 database 字段，并把 redis 配置移入 database 字段。
- 在 dfdaemon 中用 grpc health check 替换 `net.Dial`。
- 修复调度中的过滤与评估问题。由于过滤后的最终长度被当作 `candidateParentLimit` 使用，导致过滤后的 parents 不正确。
- 修复 `bufferSize` 为零时 storage 无法把记录写入文件的问题。
- 隐藏日志中的敏感信息，例如 header 中的 token。
- 销毁 manager 资源时使用 unscoped delete。
- 在数据库表中新增 `uk_scheduler` 索引与 `uk_seed_peer` 索引。
- 移除 manager 中的 security domain 功能与 security 功能。
- manager 与 scheduler 新增 advertise port 配置。
- 修复注册任务时 fsm 改变状态失败的问题。

## 破坏性变更

- 不再支持 scheduler cluster 与 seed peer cluster 之间的 M:N 关系模型。今后一个 P2P 集群就是 manager 中的一个集群，而一个集群只包含一个 scheduler cluster 和一个 seed peer cluster。

> 💡 **译注**：这条变更的影响面比字面更大。M:N 意味着一个 seed peer 集群可以同时服务多个 scheduler 集群，多租户/多环境共用种子节点的部署就是这么搭的；改成 1:1 之后，这类部署必须按集群拆开重建，否则升级后原有的 seed peer 会挂不上。判断标准很直接：如果你在生产里出现过「两个 scheduler 集群指向同一批 seed peer」的配置，这次升级需要做配置迁移，而不是直接滚动更新。

## Console

更多细节参见 [Manager Console](https://d7y.io/docs/reference/manage-console)。

## AI 基础设施

- [Triton Inference Server](https://github.com/triton-inference-server/server) 使用 Dragonfly 分发模型文件，参见 [#2185](https://github.com/dragonflyoss/Dragonfly2/issues/2185)。如果有开发者对 [dragonfly repository agent](https://github.com/dragonflyoss/dragonfly-repository-agent) 项目感兴趣，请联系 [gaius.qi@gmail.com](mailto:gaius.qi@gmail.com)。
- [TorchServe](https://github.com/pytorch/serve) 使用 Dragonfly 分发模型文件。已有开发者参与 [dragonfly endpoint](https://github.com/dragonflyoss/dragonfly-endpoint) 项目，该功能将在 v2.1.1 发布。
- [Fluid](https://github.com/fluid-cloudnative/fluid) 在基于 [JuiceFS](https://github.com/juicedata/juicefs) 运行时通过 Dragonfly 下载数据，该功能将在 v2.1.1 发布。
- Dragonfly 通过 P2P 技术[帮助火山引擎的 AIGC 推理加速镜像分发](https://mp.weixin.qq.com/s/kY6DxRFspAgOO23Na4dvTQ)。
- 社区中已有许多在 AI 场景下基于 P2P 技术用 Dragonfly 分发数据的案例。在推理阶段，推理服务并发下载模型时，通过 Dragonfly 可以有效缓解模型仓库的带宽压力并提升下载速度。社区将在 [KubeCon + CloudNativeCon + Open Source Summit China 2023](https://www.lfasiallc.com/kubecon-cloudnativecon-open-source-summit-china/) 与[快手](https://www.kuaishou.com/en)一起分享[主题](https://sched.co/1PTJb)《Dragonfly: Intro, Updates and AI Model Distribution in the Practice of Kuaishou – Wenbo Qi, Ant Group & Zekun Liu, Kuaishou Technology》，感兴趣的话欢迎关注。

## 维护者

社区新增四位 Maintainer，希望帮助更多贡献者参与社区。

- [Yiyang Huang](https://github.com/hyy0322)：就职于火山引擎，将专注于 Dragonfly 的工程工作。
- [Manxiang Wen](https://github.com/garenwen)：就职于百度，将专注于 Dragonfly 的工程工作。
- [Mohammed Farooq](https://github.com/mfarooq-intel)：就职于 Intel，将专注于 Dragonfly 的工程工作。
- [Zhou Xu](https://github.com/fcgxz2003)：大连理工大学博士生，将专注于智能调度算法。

## 其他

更多细节参见 [CHANGELOG](https://github.com/dragonflyoss/Dragonfly2/blob/main/CHANGELOG.md)。

---

## 总结

- **这一版的重心是「可运营」**：Console v1.0.0、personal access token、rest server 的 TLS、manager 里的 cluster 抽象，都是让运维能安全地图形化操作，而不是只靠 CLI 和裸 API。
- **P2P 分发的价值正在从镜像转向模型**：Triton、TorchServe、Fluid 三个接入点都指向模型文件分发，缓解的是模型仓库出口带宽——这是 AI 推理集群里最容易先撞墙的资源。
- **升级前必查拓扑**：M:N 的 scheduler/seed peer 关系被砍成 1:1，多集群共用 seed peer 的部署需要先拆再升，否则 seed peer 会挂不上。
- **调度器特性改由 manager 的 feature flags 控制**：关掉某个 flag 会让对应能力（比如 preheat）直接停止提供，这是一处容易被忽略的行为变更。
- **v2.1.1 值得等一下**：TorchServe 与 Fluid 的支持都排在下一个小版本，如果目标场景正是其中之一，可以先评估 v2.1.1 再动手。
