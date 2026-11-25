# CNCF 的 Helm 项目依然完全开源，不受近期厂商弃用影响

> 原文标题：CNCF’s Helm project remains fully open source and unaffected by recent vendor deprecations
> 原文链接：https://www.cncf.io/blog/2025/09/24/cncfs-helm-project-remains-fully-open-source-and-unaffected-by-recent-vendor-deprecations/
> 发布日期：2025-09-24

---

## 核心要点

- Broadcom 旗下的 Bitnami 将于 **2025 年 9 月 29 日**起弃用其公开可用的容器镜像与 Helm Chart 仓库，转向 Bitnami Secure Images 付费订阅模式。
- 这轮变化只影响 Bitnami 这一家厂商维护的具体制品，**不涉及 Helm 项目本身**。
- Helm 仍是 CNCF 毕业项目，Apache 2.0 许可、由中立社区治理；按 CNCF 的 IP 政策，项目知识产权归社区所有，任何单一厂商都无法改变其开放治理模式。
- 仍在依赖 Bitnami Helm Charts 的用户应立即启动迁移或镜像策略，Helm 社区正在整理依赖更新、替代 Chart 源、迁移到受维护镜像仓库三类指引。
- 事件本身反过来印证了厂商中立与基础设施韧性的价值——这正是 CNCF 使命的核心。

## 导读

「Bitnami 要停掉公开镜像和 Chart 了」的消息传开后，很多人的第一反应是「Helm 是不是要凉」。这篇文章是 CNCF CTO Chris Aniszczyk 与 Helm 联合创始人 Matt Butcher 的联合澄清：被弃用的是 Bitnami 这家厂商打包并托管的那批制品，而不是 Helm 这个包管理器，也不是 `helm install` 背后的任何机制。文中把「Helm chart 作为一种打包格式」和「Bitnami Helm Charts 作为一个厂商实现」这两件事彻底拆开，并给出了迁移路径与该盯住的信源。读完你会清楚自己受不受影响、该在 9 月 29 日之前做什么。

---

近期，用户可能看到了关于 [Broadcom](https://www.prequel.dev/blog-post/bitnami-deprecation)（Bitnami）即将弃用其公开可用的容器镜像与 Helm Chart 的消息。这些变化将在 **2025 年 9 月 29 日**前生效，标志着 Bitnami Secure Images 转向付费订阅模式，同时大量可免费使用的制品将从公共仓库中移除。

我们想把话讲清楚：**这些变化不影响 Helm 项目本身**。

Helm 是一个**将留在 CNCF 之下的毕业项目**。它依然完全开源、采用 Apache 2.0 许可，并由中立的社区治理。依据我们的 [IP 政策](https://github.com/cncf/foundation/blob/main/charter.md#11-ip-policy)，CNCF 社区保有项目全部知识产权，这确保没有任何单一厂商能够改变其开放治理模式。

「Helm chart」广义上指的是一种任何人都可以用来在 Kubernetes 上部署应用的打包格式，而 **Bitnami Helm Charts 是某个特定厂商维护的实现**。这些 chart 由 Bitnami 团队（现属 Broadcom 一部分）开发维护，以易用、安全特性和可靠性著称。Bitnami 弃用其公开 chart 与镜像仓库的决定，与 Helm 项目本身完全无关。

目前依赖 Bitnami Helm Charts 的用户，应开始探索迁移或镜像策略，以避免潜在的中断。

Helm 社区正在积极帮助用户度过这次过渡，包括以下几方面的指引：

- 更新 chart 依赖
- 寻找替代的 chart 来源
- 迁移到有人维护的开源镜像仓库

我们建议用户关注 [Helm 博客](https://helm.sh/blog)与 [Helm GitHub](https://github.com/helm/helm)，获取更新与支持资源。

> 💡 **译注**：这里必须区分两个层次，否则很容易误判影响面。第一层是**格式与工具**——chart 是 OCI/TAR 包加模板渲染的约定，`helm` 是遵循该约定的客户端，二者都在 CNCF 手里，与任何 registry 的存亡无关；第二层是**制品与托管**——某个厂商把打包好的 chart 和镜像推送到自己的仓库并提供 SLA，这部分随时可以撤。这就像 Docker 镜像格式从未消失，但某个具体 registry 关停照样会让 `docker pull` 失败。所以判断「我要不要动手」的标准不是「我用不用 Helm」，而是「我的 values.yaml 和 Chart.yaml 里有没有指到被弃用的那个仓库」。

**CNCF 始终致力于维护我们开源项目的完整性**，并在这样的过渡期支持社区。这次事件也再次印证了厂商中立与有韧性的基础设施设计的重要性——这是我们使命的核心原则。

如有媒体咨询，请联系：[pr@cncf.io](mailto:pr@cncf.io)

---

## 总结

- **受影响的是制品源，不是工具**：Helm 二进制、chart 格式、`helm` CLI 都不变；变的是 Bitnami 托管在公共 registry 上的 chart 与镜像的可获取性，截止日期为 2025-09-29。
- **治理层面没有风险敞口**：Helm 是 CNCF 毕业项目，Apache 2.0 许可，IP 由基金会持有，单个厂商退出不会触发许可证或治理变更——这正是毕业项目要求的厂商中立性在起作用。
- **要动手的是依赖链**：检查 `Chart.yaml` 里的 `dependencies` 仓库地址、CI 里 `helm repo add` 的 URL、以及 values 里引用的镜像仓库，把这些从 Bitnami 迁到自建镜像或社区维护的替代源。
- **镜像比 chart 更麻烦**：chart 可以 fork 或用 `helm pull` 存档，镜像则需要真正搬运到自己的 registry 并持续同步 CVE 修复，这部分工作量常被低估。
- **一句话**：Helm 不会因为 Bitnami 的商业模式调整而改变，但你的部署流水线可能会——提前把仓库地址从厂商托管迁走，比事后救火便宜得多。
