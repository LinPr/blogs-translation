# 这些 GPU 到底是谁的？多租户 Kubernetes 上的安全自助指标

> 原文标题：Whose GPUs are these, anyway? Secure, self-service metrics for multi-tenant Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/09/09/whose-gpus-are-these-anyway-secure-self-service-metrics-for-multi-tenant-kubernetes/
> 发布日期：2026-09-09
> 原文作者：Bingi Narasimha Karthik、Ramkumar Nagaraj（Golden Kubestronaut，Adobe）

---

## 核心要点

- 一场例行的成本评审上，有人问「这些 GPU 我们在用吗」，全场无人能答——最贵的硬件同时也是最看不见的硬件；事后排查发现有一张卡连续 11 天利用率为 0%，已分配、已通电、什么都没干。
- 数据其实一直都在：全机队的 GPU 利用率每秒都在采集，全部汇入基础设施自有的中心 Prometheus，但「能看见所有人的指标存储」不能安全地对任何单一租户开放，可见性就此被劈成两半。
- 直接给每个团队开中心 Prometheus 的读权限撞两堵墙：PromQL 查询端点不感知 namespace，一条查询就能读到别人的容量规划；几百个工程师的临时查询会把全机队依赖的存储拖垮（noisy neighbor）。
- 解法是一层薄薄的租户感知代理：kube-rbac-proxy 做认证鉴权，prom-label-proxy 在查询语言之下注入 namespace matcher，任何 PromQL 都无法逃逸出本租户。
- 把隔离提前到采集时（`metricIsolation: true`）能带来约 97% 的 series 缩减——从 10000+ 降到约 300，查询更快、成本更低，而且不会泄漏从未采集过的数据。
- 租户接入只需一个 `MetricAccess` 自定义资源声明要哪些指标、送到哪里；代理为 HA 租户解析每个副本的 pod DNS 并写入全部副本，故障切换成为非事件。

## 导读

这篇文章回答的是一个很具体的问题：当一张 A100 连续十一天烧着电什么都不干，而拥有它的团队根本无权查看自己的指标时，平台该怎么把这个「看不见」变成「看得见」？Adobe 的两位工程师给出的答案不是采购新的指标平台，而是在现有 Prometheus 前面加一层租户感知的代理，把识别、隔离、投递拆成三件事分别解决。文章的价值在于它把「隔离」拆成了两级——查询时过滤只是不让你看见别人的数据，采集时过滤才是不让别人数据进入你的存储，后者的 97% series 降幅同时是账单降幅。读完你会得到一套可以直接照搬的 CNCF 原生组合，以及六条扫出空转 GPU 的 PromQL。

---

## 让整场会议安静下来的问题

那是一场例行的成本评审。幻灯片上是这个月的 GPU 开销——整张基础设施账单上最大的一行——然后有人问了一个只有五个词的问题：「这些机器我们在用吗？」没人答得上来。我们拥有的最贵的硬件，同时也是最难看见的硬件。

让人沮丧的是，答案其实早就存在。每一张 GPU 的利用率都被逐秒记录了好几个月，全部流进一个基础设施自有的中心 Prometheus，那里面装着几千个 namespace 里每个团队的每个指标。数据就摆在那儿，只是待在一个任何租户都不被允许窥视的地方——因为一个能看见所有人指标的存储，无法安全地对其中任何一个人开放。于是可见性被劈成两半：

等我们真的去找的时候，发现有一张 GPU 连续十一天利用率都是 0%：已分配、已通电、什么都没干，而拥有它的团队对它一无所知。你没法修一个不被允许看见的东西。把这一张空转的卡乘以整个机队——全都躲在绿色的健康检查后面烧着电——「我们不太确定」每个月都会变成真金白银。

这篇文章讲的就是我们怎么补上这个缺口：怎么给每个团队一个安全的、自助的窗口，让他们看见自己的指标，而不用把别人的钥匙也一起交出去。没有新建指标栈，没有采购厂商平台，只是把 CNCF 原生的零件重新摆了一下，让花 GPU 预算的人终于能看见预算。

## 为什么「直接把 Prometheus 共享出来」行不通

最显然的修法是给每个团队开中心 Prometheus 的读权限。我们撞上了两堵墙，每一堵都是由一个单独看起来完全正确的决定砌成的。

第一堵是安全。Prometheus 的查询端点不感知 namespace：只要一个租户能跑一条 PromQL，他就能跑任何查询，包括读另一个租户的请求速率或容量规划的那一条。「所有人都能读所有东西」不是一种你能在几千个 namespace 上站得住的姿态。

第二堵是规模，它有个每个平台工程师都熟悉的名字：noisy neighbor。中心 Prometheus 本来就在采集和存储全机队的 series。把几百个工程师和临时查询指向它，所有人依赖的那个存储就开始打摆子。一个团队昂贵的范围查询，变成所有人的延迟尖刺。

两堵墙单独看都合理。合在一起，它们把租户需要的数据锁进了一个你不能安全地对他开放的存储里。我们需要给每个租户一份自己 curated、被隔离、直接可用的切片。

### 一个让人瞬间想通的比喻

把中心 Prometheus 想成一间巨大的阅览室，每个团队的私人笔记本都摊在开放书架上。你发一把房间钥匙出去，就在同一个动作里破坏了保密性；而人群一到位，这间共享的房间立刻停摆。你真正想要的是一位图书管理员：收下你的借书证，只把属于你的那个盒子的复印件端过来。这位管理员就是多租户代理。

## 核心洞察：前面放一个代理，契约写成 YAML

我们不需要一套新的指标栈。我们需要的是在已有栈前面加一层薄的、租户感知的层。设计归结为三步：

- **识别（Identify）**：认证调用者，确定他属于哪个租户。
- **隔离（Isolate）**：把每条查询限制在该租户的 namespace 内，并且强制点放在查询语言之下，使其无法被绕过。
- **投递（Deliver）**：可选地把每个租户被 curated 过的那部分指标拷贝进他自己的小 Prometheus，让他的仪表盘和告警跑在自己拥有的存储上。

另一半是自助。平台团队没法为几千个 namespace 手工挑选指标清单，所以契约是一个小的 Kubernetes 自定义资源——`MetricAccess` 对象——团队在里面声明自己要哪些指标。平台拥有机制，租户拥有策略。整套东西都建立在 CNCF 原生的开源组件上。

## 各个零件怎么拼

基础设施 Prometheus 继续做它的事；所有面向租户的东西都待在代理后面：

在**读路径**上，租户的请求从 Nginx 进来（在多个代理副本之间做负载均衡），经过 kube-rbac-proxy 做认证与鉴权，抵达代理。代理通过 Kubernetes API 发现后端 Prometheus 实例，把查询扇出到健康的后端，把结果过滤成该租户可以看的部分，然后返回聚合结果。

在**写路径**上，代理周期性地采集每个租户 curated 过的指标，remote-write 进该租户自己的 Prometheus。对于 HA 租户，它会解析每个副本的 pod DNS 并写入全部副本，使每个实例持有完全相同的数据。这些都不稀奇：Prometheus、服务发现，加一层租户模型的 remote-write。

{{< figure src="/images/posts/cncf/1601-whose-gpus-are-these-anyway-secure-self-service-metrics-for-multi-tenant-kubernetes/01-read-path.svg"
    caption="租户读路径：请求经 Nginx 负载均衡进入 kube-rbac-proxy 完成认证鉴权，tenant-aware 代理再按租户的 namespace 过滤后向 Prometheus 后端扇出查询。" >}}

> 💡 **译注**：为什么强制点必须放在「查询语言之下」？如果靠正则去检查 PromQL 文本里有没有 `namespace=`，那么 `{__name__=~".*", namespace!="gpu-team"}` 或子查询、`label_replace` 之类的写法都能绕过去。prom-label-proxy 的做法是解析 PromQL 语法树，在 AST 层面改写 matcher，因此不存在「文本上看起来合法、语义上越权」的空间。

## 必须做到滴水不漏的部分：隔离

只有隔离不是可选项的时候，自助才是安全的。这里有两件事由两个开源组件完成。

kube-rbac-proxy 负责认证与鉴权。它用 Kubernetes 原生的身份和 RBAC 回答「这是谁，他被允许吗」——就是你在 API server 上已经信任的那套模型——并把租户身份作为 namespace 断言向下传递，为下游的一切锚定基准。

查询时的隔离由 prom-label-proxy 负责。正是它让「所有人都能读所有东西」变成不可能，而不只是不被鼓励：它重写每一条进来的查询，注入 namespace matcher，于是任何查询在抵达 Prometheus 之前都变成了 `query{namespace="your-namespace"}`。强制发生在查询语言之下，没有 PromQL 能逃出去。

代理本身以加固方式运行：非 root（UID 65534）、只读根文件系统、丢弃全部 capabilities、禁止权限提升、最小权限 service account。在最关键的路径上做纵深防御。

## 顺带把账单也切下来的隔离

还有第二种更安静的隔离，成本故事就住在那里。读取时过滤阻止租户看见彼此的数据，但租户自己的 Prometheus 仍然可能存下远超它所需的东西。`metricIsolation` 把边界推到采集时：指标经由 prom-label-proxy 采集、namespace 过滤已经生效，所以租户只可能摄入自己的 series。

差别并不细微：

| **配置** | **存储的 series** | **查询速度** | **隔离** |
| --- | --- | --- | --- |
| **metricIsolation: false** | 约 10,000+（所有 namespace） | 更慢（数据集大） | 仅在查询时 |
| **metricIsolation: true** | 约 300（本 namespace） | 更快（数据集聚焦） | 采集 + 查询时 |

对一个典型租户来说，这大致是 97% 的 series 削减，从一万多降到几百。更小的存储查得更快、花得更少，而且不可能泄漏它从未采集过的数据。noisy neighbor 问题也随之缩小，因为全机队级的存储离开了日常仪表盘的关键路径。我们最初那个团队从空仪表盘变成了拥有自己的 Prometheus。

{{< figure src="/images/posts/cncf/1601-whose-gpus-are-these-anyway-secure-self-service-metrics-for-multi-tenant-kubernetes/02-metric-isolation.svg"
    caption="把隔离从查询时前移到采集时：租户存储的 series 从整机队的 10,000+ 降到本 namespace 的约 300，查询变快、成本下降，且不可能泄漏未采集的数据。" >}}

## 租户实际要做什么

租户用一个 YAML 文件接入，声明要哪些指标、投递到哪里：

```yaml
apiVersion: observability.ethos.io/v1alpha1
kind: MetricAccess
metadata:
  name: gpu-team-metrics
  namespace: gpu-team
spec:
  source: gpu-team
  metricIsolation: true          # only collect this namespace's series
  metrics:
    - "DCGM_FI_DEV_GPU_UTIL"                       # exact match
    - "container_(cpu|memory)_.*"                  # regex
    - '{__name__=~"nginx_ingress_controller_.*"}'  # PromQL selector
  remoteWrite:
    enabled: true
    interval: "30s"
    target:
      type: "prometheus"
    prometheus:
      serviceName: "prometheus-operated"
      servicePort: 9090
      replicas: 2                # write to both HA replicas
      statefulSetName: "prometheus-gpu-team"
    extraLabels:
      tenant: "gpu-team"
      managed_by: "multi-tenant-proxy"
```

指标列表自由混用三种风格：精确名字、正则、PromQL 选择器。应用这个文件，代理就开始采集和投递。查询就是一次普通的 Prometheus API 调用，带一个租户头：

```bash
curl -H "X-Tenant-Namespace: gpu-team" \
  "http://prometheus-multi-tenant-proxy:8080/api/v1/query?query=DCGM_FI_DEV_GPU_UTIL"
```

有一个前提：租户的 Prometheus 必须接受 remote-write（启动时加 `--web.enable-remote-write-receiver`）。其余都是默认值。

## 六个让空转 GPU 现形的 PromQL

一旦团队能看见 GPU 指标，几条查询就完成了大部分工作。下面这些假设你用的是 DCGM 风格的 exporter，请按自己的命名调整。第 5、6 条还用了一个 ingress 请求率指标，请把 `nginx_ingress_controller_requests` 换成你的 ingress 实际暴露的那个。

**1. 每个 namespace 的平均 GPU 利用率——团队一直缺的那个数字：**

`avg by (namespace) (DCGM_FI_DEV_GPU_UTIL)`

**2. 数一数实际上空转的 GPU——过去一小时利用率低于 5%（这条能找钱）：**

`count by (namespace) (avg_over_time(DCGM_FI_DEV_GPU_UTIL[1h]) < 5)`

**3. 每个 namespace 的 GPU 显存用掉多少 vs 总量——把「忙且受限于显存」和「已预留但空着」区分开：**

`sum by (namespace) (DCGM_FI_DEV_FB_USED)`

`/ sum by (namespace) (DCGM_FI_DEV_FB_USED + DCGM_FI_DEV_FB_FREE)`

**4. 每个 namespace 的功耗——一个粗略的实时成本代理指标：**

`sum by (namespace) (DCGM_FI_DEV_POWER_USAGE)`

**5. 卡在发烧、流量却没了——GPU 忙着而 ingress 静默，通常是卡死的任务：**

`avg by (namespace) (DCGM_FI_DEV_GPU_UTIL) > 70`

`and sum by (namespace) (rate(nginx_ingress_controller_requests[5m])) < 1`

**6. 有流量、没 GPU——请求在来而 GPU 空转，指向的是调度缺口而不是容量不足：**

`sum by (namespace) (rate(nginx_ingress_controller_requests[5m])) > 10`

`and avg by (namespace) (DCGM_FI_DEV_GPU_UTIL) < 5`

第 2 条为最初那个团队闭合了回路：它把空转了好几个小时的 GPU 翻了出来——就是我们开头拿来举例的那笔隐形开销，是他们终于能看见、也终于能归还的容量。

## 在机队规模下还撑不撑得住

没有限制的自助只是把 noisy neighbor 问题往下游推。有两个杠杆把负载框住。第一，curated 的指标集意味着代理处理的是机队基数的一小部分，而不是全部。第二，每个租户的采集间隔本身就是一种配额：一个团队可以跑 5 秒分辨率，批处理负载跑五分钟，谁也不为对方的节奏付钱。

跨多个集群时，它依赖的还是同一批原语：动态后端发现、独立于每租户的 remote-write、以及向全部 HA 副本写入，让故障切换成为非事件。它仍然是一个你需要运营的系统，但它的活动部件都是平台团队已经熟悉的那批。

## 我们会告诉过去的自己什么

- **自助仍然需要护栏。** 一个团队说「我要所有指标」，通常意思是「我还不知道我需要哪些」。curation 是一场对话，好的默认值胜过一个巨大的 allowlist。
- **基数是一个成本决策。** `metricIsolation` 就是 300 个 series 的存储和 10,000 个 series 的存储之间的差别。除非团队有具体的跨 namespace 理由，否则打开它。
- **投递才是尖锐边缘所在地。** 重试、退避、多副本 HA 写入不是可选的附加项。要事先为这些失败模式留出预算。
- **隔离也可能过度。** 小团队只靠过滤后的查询访问就够了；把 remote-write 留给真正拥有仪表盘和告警的团队。
- **跨集群会漂移命名。** 早期「没有数据」的工单里有一半，是查询用了一个 exporter 根本没发出的指标名。固定 exporter 版本，并把确切的 series 名字写进文档。

## 这个可以搬走的想法

把具体细节剥掉，这个模式适用于任何多租户集群：一个认证/鉴权代理、一个在查询语言之下强制执行标签的隔离层、以及可选的按租户 remote-write——全部 CNCF 原生、开源。没有专有锁定，没有定制栈；如果你已经在跑 Prometheus，你就已经拥有地基。别的做法也存在，值得一看；这只是那个让我们在不把共享存储对所有人敞开的前提下，给几千个 namespace 提供各自视角的做法。

那个看不见自己 GPU 的团队，现在跑着自己的仪表盘，一小时内就能抓到空转的容量。阅览室重新安静下来，而每个人都有了属于自己的桌子。

## 自己动手试试

这个代理以 Apache 2.0 开源；`MetricAccess` CRD、manifest 和示例都在仓库里。KubeCon + CloudNativeCon India 2025 的演讲走了一遍现场演示。

**仓库：** https://github.com/adobe/prometheus-multi-tenant-proxy

**演讲录像：** https://www.youtube.com/watch?v=gI40zpbES5w

### 关于作者

Bingi Narasimha Karthik（Golden Kubestronaut，Adobe）是一名高级云工程师，从事 Kubernetes 可观测性与 GPU 工作负载编排。他在 KubeCon + CloudNativeCon India 2025 上与同事共同演讲了「Unlocking Kubernetes Observability: Secure, Tenant-Centric Metrics for GPU Workloads」，常驻印度班加罗尔。

Ramkumar Nagaraj（Golden Kubestronaut，Adobe）是一名高级计算机科学家，从事 GPU 基础设施与 Kubernetes 平台工程。他共同演讲了同一场会议，常驻印度班加罗尔。

---

## 总结

- **可见性缺口往往不是采集缺口。** 数据早已在中心 Prometheus 里逐秒记录，缺的是「能安全交到租户手上」的那一层；先判断是采集问题还是分发问题，再决定要不要上新技术栈。
- **查询端点不是多租户边界。** Prometheus 的 HTTP API 只认 PromQL 不认身份，所以隔离必须在语法树层做（prom-label-proxy），而不是在文本层做字符串匹配。
- **隔离有两级，成本差别巨大。** 查询时隔离解决泄漏，采集时隔离（`metricIsolation`）还解决账单与基数：约 97% 的 series 不会被写进租户存储，性能与成本一起变好。
- **契约用 CRD 表达，平台管机制、租户管策略。** 几千个 namespace 不可能靠平台团队手工整理指标清单，`MetricAccess` 把 curation 的责任交给最了解自己负载的人。
- **自助必须配配额。** 每个租户的采集间隔就是配额，否则 noisy neighbor 只是从中心存储搬到了代理和下游。
- **空转 GPU 是可以用查询抓到的。** 一小时窗口的平均利用率低于 5% 这一条，往往就能把「看不见的支出」变成一张可归还的容量清单。
