# Dragonfly v2.0.9 发布！

> 原文标题：Dragonfly v2.0.9 is released!
> 原文链接：https://www.cncf.io/blog/2023/03/20/dragonfly-v2-0-9-is-released/
> 发布日期：2023-03-20

---

## 核心要点

- Dragonfly v2.0.9 发布，由 GCP、火山引擎、百度智能云三个团队协作完成了与各自公有云的集成。
- 下载任务开始支持**优先级**：既可在下载任务中作为参数传入，也可在 Manager 控制台的应用中关联优先级。
- 调度侧新增 `PieceDownloadTimeout`（piece 下载超时即把任务置为 `TaskStateFailed`）与 `hostTTL`/`hostGCInterval`（清理异常退出 Dfdaemon 的脏数据）。
- 下载效率有一处结构性优化：过去大部分 piece 从同一个 parent 下载，现在不同 piece 从不同 parent 下载，以分散带宽。
- 存在 **Break Change**：Manager 新增 JWT Key 配置项，升级时必须生成新 key 并写入配置，否则沿用的默认值会带来安全问题。
- 新增 V2 P2P 协议并在 Scheduler 与 Manager 双端实现 API，为未来 Rust 版 Dfdaemon 做准备。

## 导读

这是一份项目发版公告，但信息密度不低：它同时交代了性能方向（piece 分散下载、dynconfig 去掉 `json.Unmarshal`）、稳定性方向（健康检查、反射、hashring 修复、脏数据清理）、以及一项必须动手处理的破坏性变更（JWT Key）。对正在运维 Dragonfly 2.x 的团队来说，先看 Break Change 那节再决定升级窗口，是最省事的读法。文中还列出了 GCP、阿里云、火山引擎、百度智能云四家公有云的部署入口。

---

Dragonfly v2.0.9 发布！🎉🎉🎉 感谢 [Google Cloud Platform](https://cloud.google.com/)（GCP）团队、[火山引擎](https://www.volcengine.com/)团队与[百度智能云](https://intl.cloud.baidu.com/)团队帮助 Dragonfly 完成了与各自公有云的集成。欢迎访问 [d7y.io](https://d7y.io/) 网站。

## **Features**

- 基于优先级下载任务。优先级可在下载任务中作为参数传入，也可在 Manager 控制台的应用中关联优先级，参见优先级 [protoc definition](https://github.com/dragonflyoss/api/blob/main/pkg/apis/common/v2/common.proto#L74)。
- Scheduler 新增 `PieceDownloadTimeout` 参数：若 piece 下载超时，scheduler 会把任务状态改为 `TaskStateFailed`。
- 为每个 GRPC 服务增加 health service。
- 为每个 GRPC 服务增加 reflection。
- Manager 支持 redis sentinel 模式。
- 重构 dynconfig 包，移除 `json.Unmarshal`，提升运行时效率。
- 修复因 hashring 未构建而导致的 panic。
- 此前大部分 piece 都从同一个 parent 下载；现在不同的 piece 从不同的 parent 下载，以提升下载效率并把带宽分散到多个 parent。
- 若 Manager 的 searcher 找不到候选 scheduler 集群，会返回所有集群供 peer 做健康检查；若健康检查成功，该 scheduler 集群即可使用。
- 支持 [ORAS](https://github.com/oras-project/oras) 源客户端拉取镜像。
- 新增 UDP ping 包与 GRPC protoc 定义，用于构建虚拟网络拓扑。
- 新增 [V2 P2P 协议](https://github.com/dragonflyoss/api/tree/main/proto)，Scheduler 与 Manager 均已实现该协议的 API，为未来 Rust 版本的 Dfdaemon 做准备。
- OSS 源客户端支持 STS 访问，用户可在 header 中设置 security token。
- Dynconfig 支持通过 health service 解析地址。
- Scheduler 新增 `hostTTL` 与 `hostGCInterval`，防止异常退出的 Dfdaemon 信息在 Scheduler 中变成脏数据。
- 在 searcher 中新增 [CIDR](https://en.wikipedia.org/wiki/Classless_Inter-Domain_Routing)，为 Dfdaemon 提供更精确的 scheduler 集群选择。
- 重构 V1 P2P 协议的指标定义并新增 V2 P2P 协议的指标定义。同时重整了 [Dragonfly Grafana Dashboards](https://grafana.com/grafana/dashboards/?search=dragonfly)，参见[监控](https://d7y.io/docs/concepts/observability/monitoring)。

> 💡 **译注**：为什么「不同 piece 从不同 parent 下载」比看起来更重要？Dragonfly 的 P2P 分发里，peer 之间按 piece 互传，如果所有 piece 都找同一个 parent，那个 parent 的上行带宽就成了单点瓶颈——它再快也只有一个网卡。把 piece 打散到多个 parent，本质上是把带宽从「一台机器的上限」变成「一群机器的总和」，代价是调度端要维护更细的 piece 分布视图，这也是同期引入 `PieceDownloadTimeout` 的原因：打散之后，只要有一个 parent 拖慢，整任务就会被卡住，必须有超时兜底。

## **Break Change**

- Manager 中用于生成 JWT token 的 key 若使用默认值会导致安全问题。因此 Manager 在配置中新增了 [JWT Key](https://github.com/dragonflyoss/Dragonfly2/pull/2161)，升级 Manager 时需要生成新的 JWT Key 并写入 [Manager 配置](https://github.com/dragonflyoss/d7y.io/blob/main/docs/reference/configuration/manager.md?plain=1#L56)。

## **Public Cloud Providers**

- ***Google Cloud Platform(GCP)*** —— GCP 通过 [Marketplace](https://console.cloud.google.com/marketplace/product/google/dragonfly)，支持在 [Google Kubernetes Engine](https://cloud.google.com/kubernetes-engine)（GKE）上一键部署 Dragonfly，参见 [Click to Deploy Dragonfly](https://console.cloud.google.com/marketplace/product/google/dragonfly)。
- ***Alibaba Cloud(Aliyun)*** —— 阿里云支持在[容器镜像服务](https://console.cloud.google.com/marketplace/product/google/dragonfly)中安装 Dragonfly 1.x，参见在 [ASK](https://www.alibabacloud.com/help/en/container-registry/latest/use-the-p2p-acceleration-feature-in-ask-and-ack-clusters) 中使用 P2P 加速。**建议部署更高效、更稳定的 [Dragonfly 2.0](https://github.com/dragonflyoss/Dragonfly2)**，参见在 [Kubernetes 中安装 Dragonfly](https://d7y.io/docs/getting-started/quick-start/kubernetes/)。
- ***火山引擎*** —— 火山引擎在火山引擎 Kubernetes 引擎（VKE）与容器镜像服务（CR）中提供 Dragonfly 集成，访问 [VKE](https://www.volcengine.com/product/vke) 与 [CR](https://www.volcengine.com/product/cr) 了解更多。
- ***百度智能云*** —— 百度智能云在[云容器引擎](https://intl.cloud.baidu.com/product/cce.html)（CCE）中提供一键开启 P2P 加速，由 Dragonfly 提供支持。

## **Others**

更多细节可查看 [CHANGELOG](https://github.com/dragonflyoss/Dragonfly2/blob/main/CHANGELOG.md)。

## **Links**

- Dragonfly Website: <https://d7y.io/>
- Dragonfly Github: <https://github.com/dragonflyoss/Dragonfly2>
- Dragonfly Charts Github: <https://github.com/dragonflyoss/helm-charts>
- Dragonfly Monitor Github: <https://github.com/dragonflyoss/monitoring>
- Google Kubernetes Engine(GKE): <https://cloud.google.com/kubernetes-engine>
- Google Cloud Platform(GCP) Dragonfly Marketplace: <https://console.cloud.google.com/marketplace/product/google/dragonfly>
- Alibaba Cloud Container Registry: <https://www.alibabacloud.com/product/container-registry>
- Alibaba Cloud Container Service for Kubernetes (ACK): <https://www.alibabacloud.com/product/kubernetes>
- Volcano Engine Kubernetes Engine(VKE): <https://www.volcengine.com/product/vke>
- Volcano Engine Container Registry(CR): <https://www.volcengine.com/product/cr>
- Baidu AI Cloud Cloud Container Engine(CCE): <https://intl.cloud.baidu.com/product/cce.html>

---

## 总结

- **先处理 JWT Key 再升级**：这是本版本唯一必须动手的破坏性变更，Manager 启动时若仍用默认 key，token 签发就不安全。升级前生成新 key、写入配置、再滚动重启。
- **性能优化集中在调度粒度**：piece 打散到多个 parent 解决的是单 parent 带宽瓶颈，属于架构层面的改动，而非参数微调，因此实际收益与集群里 parent 的数量和分布强相关。
- **稳定性补了三处**：`PieceDownloadTimeout` 防止单个慢 parent 拖死任务，`hostTTL`/`hostGCInterval` 清理异常退出的 Dfdaemon 留下的脏数据，hashring 未构建导致的 panic 被修掉。
- **可观测性同步跟上**：V1 指标定义被重构、V2 指标定义新增，Grafana Dashboard 也做了重整——升级后记得同步更新看板，否则面板会因指标改名而空图。
- **V2 P2P 协议是为 Rust 版 Dfdaemon 铺路**：Scheduler 与 Manager 都已实现双端 API，但客户端侧尚未切换，现阶段不必围绕它做规划。
