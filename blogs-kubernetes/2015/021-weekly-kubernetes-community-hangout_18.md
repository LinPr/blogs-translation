# 每周 Kubernetes 社区 Hangout 纪要 —— 2015 年 5 月 15 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - May 15 2015
> 原文链接：https://kubernetes.io/blog/2015/05/weekly-kubernetes-community-hangout_18/
> 发布日期：2015-05-00

---

## 核心要点

- v1 API 在这一周进入「收口」阶段：重点不是加功能，而是趁改动还便宜，把 `id` 改成 `name`、`host` 改名、时间字段不一致、`ContainerState.Terminated` 拼写等一堆小问题一次性修掉，并把所有未实现的字段删掉。
- Service 的 public IP 是当时唯一挡住 v1 的硬问题：字段过于灵活，用户能做出很危险的事；方案是把 public IP 收敛到具体用例，校验后的 IP 写入 status，kube-proxy 只读 status。整体完成度约 70%。
- v1beta1 / v1beta2 明确进入淘汰流程，目标是 0.19 之前彻底移除；配一个把所有清单强制翻转到 v1beta3 的脚本，这两者同时存在的那个版本就是迁移窗口。
- 由此产生一个现实的痛点：新版 kubectl 不再兼容旧 API，而 GKE 集群当时无法原地升级，用户只能重建集群。
- namespace 的自动创建被关掉，改为在文档里教用户自己建 namespace；并考虑给 default namespace 设一个默认 CPU 配额，从源头抑制资源耗尽。

## 导读

这是 2015 年 5 月 15 日的社区 Hangout 纪要。它读起来像一份会议速记，但信息密度很高：你能看到 v1 发布前最后几周，团队在「哪些改动现在做还便宜、之后做就贵了」这条线上怎么划线。

最值得看的是 Service public IP 那一段。它解释了一个后人很难理解的历史包袱——为什么早期 Service 允许用户自己指定 public IP、以及为什么这个能力必须被砍掉。其次是 API 迁移那一节：v1beta1/v1beta2 的移除时间表、迁移脚本、以及「新版 kubectl 打不了旧集群」这个连带后果，都是真实踩过的坑。

---

2015 年 5 月 18 日，星期一

每周，Kubernetes 贡献者社区都会在 Google Hangouts 上开一次虚拟会议。我们希望任何感兴趣的人都能知道这个论坛上讨论了什么。

- [v1 API](https://github.com/GoogleCloudPlatform/kubernetes/issues/7018) —— 什么进、什么出
  - 我们在努力修复在 v1beta3 上发现的关键问题
  - 想做一批小清理，因为这些事以后再做代价很大
    - replication controller 的 spec 默认值改为 1
    - 去重 security context
    - 把 id 字段改名为 name
    - 重命名 host
    - 时间字段不一致
    - 容器状态 terminated 的拼写错误（termination 还是 terminated）
    - 扁平化结构（一位重度 API 使用者提出的需求）
    - pod template —— 可以放到 V1 之后再加，该字段尚未实现，先移除 template ref 字段
    - 总体原则：移除所有未实现的字段（以后可以再加回来）
    - 如果要改任何标识符的校验规则，现在就该改
    - 最近刚把 label 校验规则改得更精确
  - 更大的改动
    - 通用化的 label selector
    - service —— 调整字段，尽可能做到以后加功能时向前兼容
    - public IP —— 从安全角度该怎么办
    - 支持 aci 格式 —— 已经有 image 字段了，是加属性来标明镜像，还是把信息塞进字符串里
    - 对象使用与交叉引用上不一致 —— 需要专门的设计讨论
  - 以后再做
    - volume source 清理
    - 多个 API 前缀
    - watch 变化 —— watch 客户端收不到进度通知
- 另外几个提案
  - swagger spec 修复 —— 进行中
  - 增加更多 field selector —— 纯增量，向后兼容
  - 增加更多 status —— 纯增量，向后兼容
  - 去掉 phase —— 赶不上 v1 了
- Service 讨论 —— public IP
  - 以 public IP 现在的形态，我们没法发布 v1
  - 如果 Justin 的重构来不及合入，Tim 已经在做一个缓解方案（不过我们希望能赶上）
  - Justin 的修复会用一种好得多的方式描述 public IP
  - 总体问题是它太灵活了，用户能做出很吓人的事；缓解方案是把 public IP 的使用限制到具体用例 —— 校验通过的 public IP 会被复制到 status，kube-proxy 只使用 status 里的值
  - public IP 被用于：
    - 绑定到节点 / node
    - 申请一个指定的负载均衡器 IP（仅 GCE）
    - 模拟多端口 service —— 现在我们已经支持多端口 service，所以不再需要这个用法
  - 这是个大改动，代码完成度 70%，Tim 与 Justin 一起做，并行地做代码评审与更新，还需要对账与测试
  - 我们要不要允许用户申请 host port —— 让用户指定一个 public port 有价值吗？还是应该由系统分配？
    - Tim：应该由系统分配
  - 讨论 status 该怎么处理 —— 如果用户把它设为空，那大概就是他的本意
  - 对这个模式的通用回答是「绑定」
  - v1 之后：如果我们能让 portal IP 变成用户不可设置的字段，那就需要设计迁移方案。DNS 需要一个固定的 IP。
  - 理论上我们可以随机给 service 分配新端口、让所有东西自动调整，但这在 v1 里不可行
  - 提案的下一轮：PR 正在迭代，周末测试，希望下周初就绪 —— 会是个大块头！
- API 迁移
  - 正在积极移除所有对 v1beta1 与 v1beta2 的依赖，已宣布它们要下线
  - 在写一个脚本，会触及系统里所有东西，强制全部翻转到 v1beta3
  - 发布一个同时支持两套 API 并带上这个脚本的版本，可以确保集群都迁移过来，然后我们就能把旧 API 挪走
  - 应该在 0.19 之前消失
  - 欢迎帮忙，尤其是那些琐碎的事；接下来几周会尽量多做
  - release candidate 目标定在 6 月中
  - 新版 kubectl 不能用于旧 API，这对固定使用旧版本的 GKE 集群会是个问题。如果用户升级了 kubectl，对 k8s 用户同样会是问题
  - 由于 GKE 集群当时无法升级，用户只能拆掉并重建集群
  - 我们很快会停止对 v1beta1 的测试，正在精简 CI 流水线里的测试路径
- 我们是不是决定了不做 namespace 自动创建？
  - Brian 想把它关掉 —— 无人反对
  - 文档里应该包含创建 namespace 的说明
  - 想给 default namespace 强加一个默认 CPU 配额
  - 这会限制 pod 数量，从而缓解资源耗尽问题
  - 这会消除「因为 IP 耗尽而必须显式限制节点上 pod 数量」的需求
  - 可以把 resources 作为参数加到 porcelain 命令上
  - kubectl run 是个简化命令，但也可以包含一些常见项（image、command、ports），还可以加上 resources
- Kubernetes 1.0 发布活动
  - 留出时间 \* 欢迎投稿博客文章、白皮书等
  - 活动会直播，主要是 demo、客户分享与主题演讲
  - 晚上有大型发布派对
  - 接下来几周会发出包含更多信息的物料包

> 💡 **译注**：为什么纪要里反复强调「现在改便宜、以后改贵」？因为 v1 一旦发布，API 就进入兼容性承诺，字段改名从「改一行代码」变成「破坏所有用户的 YAML」。所以这一周清单上的项目看着琐碎（`id`→`name`、`host` 改名、拼写错误），实质是在给 API 定型：哪些概念该用哪个词，必须在冻结前敲定。同样地，Service public IP 之所以能在最后时刻大改，恰恰因为它还没进 v1——这正是发布前最后一段窗口期的价值所在。

- [←上一篇](https://kubernetes.io/blog/2015/05/kubernetes-release-0170/)
- [下一篇→](https://kubernetes.io/blog/2015/05/docker-and-kubernetes-and-appc/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **v1 冻结前的工作重点是「改名」而非「加功能」**：`id`→`name`、`host` 重命名、时间字段统一、移除未实现字段，都是在为兼容性承诺付最低的代价。
- **Service public IP 是唯一被点名的 v1 阻塞项**：解法是把「用户可以随便设 IP」改成「校验后的 IP 进 status，kube-proxy 只读 status」，完成度 70%。
- **API 迁移有明确的窗口设计**：一个同时支持新旧 API 的版本 + 一个强制翻转清单的脚本，过了这个窗口就只能重建集群。
- **工具链兼容性是隐形成本**：新版 kubectl 不再支持旧 API，而当时 GKE 无法原地升级，用户被迫重建——升级顺序（先升集群还是先升 kubectl）从此成为常规考量。
- **配额从 default namespace 入手**：给 default namespace 设默认 CPU 配额，既能限 pod 数，又能绕开 IP 耗尽问题。
