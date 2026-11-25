# Kubernetes 作为 AI 的操作系统：v1.35 发布释放的信号

> 原文标题：Kubernetes as AI’s operating system: 1.35 release signals
> 原文链接：https://www.cncf.io/blog/2026/02/23/kubernetes-as-ais-operating-system-1-35-release-signals/
> 发布日期：2026-02-23
> 原文作者：Angel Ramirez（Cuemby CEO、CNCF Ambassador）

---

## 核心要点

- Kubernetes v1.35（代号 “Timbernetes”）被读作一次「AI 基础设施版本」：改动集中在调度、资源控制与配置流程的摩擦点上。
- 新增 workload API 与 workload-aware scheduling（alpha），并为一组 Pod 引入 gang scheduling 的初版实现，解决分布式训练「部分放置」浪费容量、拖死进度的问题。
- 原地 Pod 资源调整（in-place Pod resize）在 v1.35 转正为 Stable：调 CPU/内存不再重启容器，推理服务在线调参的抖动显著下降。
- kubectl 输出默认改为 KYAML（可用 `KUBECTL_KYAML=false` 回退），用更严格的 YAML 子集压掉歧义写法与格式陷阱。
- 另有一条运维时间线：Ingress NGINX 自 2026 年 3 月起退役，不再有新版本、bug 修复与安全更新；文中引用 Gartner 预测，到 2027 年底超过 40% 的 agentic AI 项目会被取消。

## 导读

Kubernetes 每个版本的发布说明都很长，但真正值得平台团队关心的，通常是那些「减少某类摩擦」的改动。v1.35 恰好集中改在了 AI/ML 工作负载最先崩的地方：一组 Pod 必须同时落地（gang scheduling）、推理服务要在不重启的前提下改资源（in-place resize）、以及大规模生成与评审 manifest 时的配置安全问题（KYAML 成为默认输出）。本文作者是 CNCF Ambassador，他把这几项改动与「为什么 AI 会把团队推向统一操作层」串了起来，并附了一份可以直接照做的评估清单。同文还提醒了一条容易被忽略的运维期限：Ingress NGINX 的退役时间表。

---

Kubernetes 已经成为团队协调混合生产工作负载的地方：服务、批处理作业、数据流水线与 ML 训练都在同一块地基上跑。[Kubernetes v1.35（“Timbernetes”）发布](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/)用一组改动强化了这条轨迹——减少调度、资源控制与配置流程中的运维摩擦。

v1.35 里真正值得注意的是很实际的东西：调资源时更少重启、为协同放置提供的新原语、以及团队在规模化生成与评审 manifest 时更安全的默认值。

把这些放在一起看，它们指向的是一个正在适应突发型作业、紧耦合训练任务与持续调优的推理服务的控制面。运混合集群的团队，通常最先在放置效率、调资源的抖动、以及配置评审的卫生状况上感到压力。本文余下部分聚焦 v1.35 中缓解这些压力的改动，以及它们如何让 AI/ML 运维在规模化时更可预测。

### 为什么 v1.35 读起来像一个 AI 基础设施版本

### 对 AI/ML 运维真正重要的那些改动

#### Workload-aware scheduling 到来（alpha）

Kubernetes v1.35 引入了 [workload API 与 workload-aware scheduling](https://kubernetes.io/blog/2025/12/29/kubernetes-v1-35-introducing-workload-aware-scheduling/)，并为「一组 Pod 全有或全无」的放置方式提供了 gang scheduling 的初版实现。这帮助分布式训练与紧耦合作业避开那些「部分放置」的模式——那种模式既浪费容量，又会让进度停滞。

如果你想看更深的设计背景，上游提案在 gang scheduling 的 KEP 里。

#### 原地 Pod 资源调整转为稳定

v1.35 把[原地 Pod 资源调整](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/)推进到 Stable。CPU 与内存的调整可以在不重启容器的前提下完成，这减少了推理服务在负载下快速调参时的抖动，也改善了长时运行工作负载的恢复选项。

对应的上游规范记录在「原地更新 Pod 资源」的 KEP 里。

#### 设备分配继续向基线能力演进

Dynamic Resource Allocation（DRA）被视为设备感知编排的核心构建块，v1.35 继续把 DRA 保持在启用状态，作为平台在这一方向上持续工作的一部分（参见 [v1.35 发布说明](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/)中的 DRA 一节）。对 AI/ML 团队而言，这个版本延续了让设备申请更可预测、并让加速器上的调度语义走向更丰富形态的努力。

#### KYAML 成为 kubectl 的默认输出格式

Kubernetes 同时也在收紧配置工作流的「最后一公里」。从 v1.35 起，kubectl 的输出默认为 KYAML——一个更严格的 YAML 子集，用来减少含糊的 YAML 行为与常见的格式陷阱。权威描述见 [KYAML 参考文档](https://kubernetes.io/docs/reference/encodings/kyaml/)。

如果你需要兼容性测试或受控的灰度铺开，上游的设计与开关记录在 [KYAML KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cli/5295-kyaml/README.md) 中（包括 `KUBECTL_KYAML=false`）。

> 💡 **译注**：KYAML 的动机不在语法好看，而在「同一个文件不要有两种解释」。YAML 里 Norway problem（`no` 被解析成布尔）、八进制写法、多行标量的缩进歧义这类坑，都只有在真正 apply 到集群时才暴露，而那时错误已经写进了 manifest 和 Git 历史。把 kubectl 的默认输出切到更严格的子集，等于在「人写 → 机器读」之间加了一道规范化：先让工具吐出一份无歧义的表示，再拿它去评审和 diff，比事后排查 apply 结果便宜得多。也正因为会改变既有 CI 流水线的行为，官方才留了 `KUBECTL_KYAML=false` 这个回退开关。

### 为什么 AI 一直在把团队推向共享的操作层

生产环境的 AI 系统，把运行画像截然不同的工作负载拼在一起：突发型的训练作业、稳定的推理服务，以及同时喂给两者的流水线。一个共同的需求是：在跨团队、跨环境的前提下，为调度、伸缩、治理与策略执行提供一致的操作面。

这种压力还在上升。Gartner 预测[到 2027 年底，超过 40% 的 agentic AI 项目会被取消](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)，原因是成本不断攀升、业务价值不清，以及风险控制不到位。想要拿到持久成果的团队，需要可重复的上生产路径，让成本、可靠性与治理都变成可度量的事情。

下图把 v1.35 的几项改动放回它们各自缓解的那层压力上：

{{< figure src="/images/posts/cncf/1411-kubernetes-as-ais-operating-system-1-35-release-signals/01-ai-operating-surface.svg"
    caption="v1.35 的三层改动各自对应一类 AI 负载的痛点：放置层解决「一组 Pod 必须同时落地」，资源层解决「调参不要重启」，配置层解决「manifest 别在 apply 时才暴露歧义」。" >}}

### 平台工程的含义

能把 AI 项目做成规模的团队，通常会在整个组织范围内标准化「AI 怎么上线」。内部平台与黄金路径（golden path）能在不阻塞迭代的前提下把护栏编码进去：

- 为训练与推理准备策展过的模式（curated patterns）
- 用 policy-as-code 管理配额、访问与控制
- 带可审计性的自助式工作流

v1.35 的方向——workload-aware scheduling 原语、稳定的原地调整、更安全的配置输出——正好支撑那些希望减少定制化基础设施工作、同时继续把 Kubernetes 作为一致基底的平台团队。

> 💡 **译注**：这里说的「共享操作层」不是抽象口号，而是成本账。如果训练走一套调度器、推理走另一套、批处理又走自建队列，那么配额、优先级、可观测性与权限模型就要各写一遍，出问题时还要跨三套系统对齐时间线。把三者收回到同一个控制面，代价是接受它的抽象边界（比如 gang scheduling 还在 alpha、DRA 的语义仍在演进），收益是治理与审计只需要做一次。

### 生态提示：Ingress NGINX 的退役时间表

Ingress NGINX 处于 best-effort 维护状态，直到 2026 年 3 月；此后它将退役，不再有新版本、bug 修复或安全更新。退役公告与运维影响记录在 [Ingress NGINX Retirement: What You Need to Know](https://www.kubernetes.dev/blog/2025/11/12/ingress-nginx-retirement/) 中，并由 [Kubernetes Steering 与安全声明](https://kubernetes.io/blog/2026/01/29/ingress-nginx-statement/)进一步强调。

对运维人员来说，这是一个规划项：盘点当前用量、确定迁移路径、在 staging 环境验证、并把回滚预期写清楚。

### v1.35 的实操评估步骤

如果你在 Kubernetes 上跑 AI/ML 工作负载：

- 在非生产环境里，挑一条分布式训练工作流试点 [workload-aware scheduling](https://kubernetes.io/blog/2025/12/29/kubernetes-v1-35-introducing-workload-aware-scheduling/)。
- 在能减少重启抖动、改善调参闭环的地方采用[原地 Pod 资源调整](https://kubernetes.io/blog/2025/12/17/kubernetes-v1-35-release/)。
- 在把 KYAML 强加到 CI 示例与模板之前，先参照 [KYAML 参考文档](https://kubernetes.io/docs/reference/encodings/kyaml/)与 [KYAML KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cli/5295-kyaml/README.md)复核它的行为。
- 把 ingress/controller 的路线图与 [Ingress NGINX 退役时间表](https://www.kubernetes.dev/blog/2025/11/12/ingress-nginx-retirement/)对齐。

Kubernetes v1.35 改善了平台在 AI 负载下最先崩掉的那几处：协同放置、干扰更小的资源控制、以及更安全的配置输出。把 Kubernetes 当作 AI 共享操作层的团队，会得到一条更简单的扩展路径——因为平台会随着时间吸收掉越来越多的运维复杂度。

### 关于作者

[Angel Ramirez](https://www.linkedin.com/in/ar4mirez/)

Angel Ramirez 是 CNCF Ambassador 与 Kubestronaut，在云原生架构与平台工程领域有超过 17 年经验。他专注于把 Kubernetes 落地到 AI 与企业工作负载，并参与围绕平台标准化与治理的社区讨论。

## 总结

- **v1.35 的改动是「减少摩擦」而非「增加功能」**：gang scheduling 减少放置失败、in-place resize 减少重启、KYAML 减少配置歧义，三件事都指向同一个目标——让混合负载在同一个控制面上更可预测。
- **gang scheduling 解决的是分布式训练的结构性问题**：默认调度器逐个 Pod 放置，部分成功对训练任务毫无意义，反而占住容量；workload API 把「一组 Pod」变成调度单位，才谈得上全有或全无。注意它还是 alpha。
- **in-place resize 转 Stable 的实际收益在推理侧**：在线服务最怕的就是为改一个 memory limit 而重启，重启意味着冷启动、连接断开与 KV cache 丢失；能原地调整，调参循环才可能自动化。
- **KYAML 是关于「歧义成本」的改动**：它不改变集群行为，改变的是人读到的表示；风险在于既有 CI 与模板可能依赖旧的输出格式，所以先测再上，回退开关留好。
- **别忽略退役时间表**：Ingress NGINX 在 2026 年 3 月后不再有安全更新，这件事与 AI 无关，但对同一个集群是硬期限——盘点是第一步，staging 验证与回滚预案是第二步。
