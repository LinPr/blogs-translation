# Kyverno 1.12 发布

> 原文标题：Kyverno 1.12 released
> 原文链接：https://www.cncf.io/blog/2024/05/10/kyverno-1-12-released/
> 发布日期：2024-05-10

---

## 核心要点

- Kyverno 1.12 合入 **330 多个 PR**，新增 **32 位贡献者**，紧接 KubeCon EU 2024 发布。
- 新增 **Reports Server**：以 Extension API server + PostgreSQL 替代 etcd 存放 PolicyReport / ClusterPolicyReport，绕开 etcd 的存储上限。
- 新增 **Global Context Entry**（`kyverno.io/v2alpha1`）：把 Kubernetes 资源或外部 API 调用结果做成集群级缓存，策略通过 `globalReference` 按名字引用。
- **性能提升 8 倍**（平均延迟与 p95 延迟），手段包括用 Go map 替代 JSON 结构、换用 jsoniter、自定义 Watcher、重排匹配逻辑。
- Kyverno CLI 现在支持 Kyverno JSON 校验任意 JSON payload、支持 `-e/--exceptions` 传入 PolicyException，并能为 ValidatingAdmissionPolicy 生成报告。
- `validate.podSecurity` 子规则支持按字段和值做细粒度排除，例如只把 Istio / Linkerd 的 init 容器从 `Capabilities` 控制中豁免。

## 导读

Kyverno 1.12 是一次偏「规模」的发布：核心动作几乎都指向同一个痛点——当集群和策略数量上去之后，策略引擎本身会变成瓶颈。Reports Server 把报告从 etcd 里搬出去，Global Context Entry 把重复的 API 调用收敛成一次缓存，性能优化把延迟砍掉一个数量级，PodSecurity 的细粒度排除则减少了「为了放过一个例外而复制整条策略」的写法。这篇发布说明按特性分块，每块都配了可直接抄用的 YAML，读起来更像一份升级手册而不是宣传稿。如果你正在大集群里跑 Kyverno，Reports Server 和性能部分是重点；如果你只是在用 Pod Security Standards，那么 `exclude` 的新字段值得单独看一遍。

---

Kyverno 1.12 发布，带来了新的替代性报告服务器（Reports Server）、Global Context Entry、CLI 中的 Kyverno JSON、性能优化、增强的 ValidatingAdmissionPolicy 与 PolicyException 支持，以及大量其他改进。

Kyverno 团队很高兴地宣布 1.12 版本发布——就在 KubeCon EU 2024 之后。大会期间我们与 Kyverno 用户的交流收获极多，很多人都表示非常期待这个最新版本引入的特性。本次共合入 330 多个 pull request，迎来 32 位新贡献者，我们向 Kyverno 社区致以诚挚的感谢。下面一起深入看看 1.12 里那些令人兴奋的新特性。

## Kyverno 1.12 的主要新特性

本次发布引入了对策略报告替代存储的支持，把 Kyverno JSON 带到了 CLI 中，并在策略例外处理、ValidatingAdmissionPolicy 和 Pod 安全子规则方面带来了多项增强。性能上也有显著改善，确保大规模系统下的稳定性。

### Reports Server —— 另一种报告存储方式

对于 Kyverno 这类工具而言，策略报告至关重要；但在大型集群中，etcd 的存储限制会妨碍高效的策略管理。Reports Server 正是为正面解决这些挑战、理顺 Kubernetes 环境中的策略报告而生。Reports Server 为存放 PolicyReport 与 ClusterPolicyReport 提供了可扩展的方案：它把报告移出 etcd，存进一个 PostgreSQL 数据库实例。

Reports Server 的思路很直接：借助带数据库的 Extension API server 与 Kubernetes 无缝集成，为策略报告的存取提供一个专门的空间。

Reports Server 的优势：

- **可扩展性**：突破 etcd 的存储约束，让 Kubernetes 集群内的扩展不再受阻。
- **性能**：把策略报告存进专用数据库后，集群性能得到改善，在重负载操作期间尤其明显。
- **查询更简单**：相比 etcd 提供更强的查询能力，访问策略报告更省事。

Reports Server 的代码在 GitHub 上，欢迎了解并参与贡献：<https://github.com/kyverno/reports-server>。

下图是报告流向的变化：

{{< figure src="/images/posts/cncf/814-kyverno-1-12-released/01-reports-server.svg"
    caption="Reports Server：Kyverno 控制器产生的报告不再全部写进 etcd，而是经由以聚合 API 形式注册的 Reports Server 落到 PostgreSQL，kubectl 侧仍按原生资源读取。" >}}

> 💡 **译注**：为什么非要动 etcd？因为 PolicyReport 是按「每个资源 × 每条规则」生成的，一个上万 Pod 的集群很容易攒出几十万个报告对象，而 etcd 的设计目标是存「少量、小体积、强一致」的元数据，不是存海量结果数据。把报告搬进 PostgreSQL 后，etcd 只留策略定义和少量状态，报告则可以随便长——代价是多了一个需要运维的有状态服务，以及报告与资源之间不再是同一个事务边界。

### Global Context Entry

Kyverno 的 Global Context 特性通过把资源或外部 API 调用结果缓存起来、供各条策略复用，增强了 Kubernetes 环境中的策略执行能力。下面看看这个功能如何提升策略管理的灵活性与性能。

Global Context 的基石是 Global Context Entry，一个由 Kyverno 引入的自定义资源类型。借助 Global Context Entry，用户可以全局地声明资源数据或 API 调用数据，与具体策略解耦；随后在策略里按需引用这些条目。

#### Global Context Entry 的类型

##### Kubernetes 资源

用户可以引用任意 Kubernetes 资源（可选限定在某个 namespace 内），把它的最新状态填充进缓存。当同一份资源的最新状态需要被多条策略访问时，这特别有用。

示例：

```
apiVersion: kyverno.io/v2alpha1
kind: GlobalContextEntry
metadata:
  name: deployments
spec:
  kubernetesResource:
    group: apps
    version: v1
    resource: deployments
    namespace: test-globalcontext
```

*注意*：处理集群级资源时，把 `namespace` 字段留空。

##### API 调用

用户可以定义一个外部 API 调用，指定 URL、用于校验证书的 CA bundle 以及刷新间隔，以保证缓存数据不过期。这样策略就能动态地从外部来源取数据并用于执行。

示例：

```
apiVersion: kyverno.io/v2alpha1
kind: GlobalContextEntry
metadata:
  name: deployments
spec:
  apiCall:
    urlPath: "/apis/apps/v1/namespaces/test-globalcontext/deployments"
    refreshInterval: 10s
```

*注意*：用 API 调用时要留意数据可能变陈旧——缓存是按定义好的刷新间隔周期性更新的。

#### 与策略集成

Global Context Entry 可以无缝接入策略，让用户在执行的判断逻辑里直接使用缓存数据。在策略的 context 中引用 Global Context Entry，就能复用已经预取的数据，避免重复抓取。

示例：

```
context:
  - name: deploymentCount
    globalReference:
      name: deployments
```

下图示意这种「一次抓取、多处引用」的关系：

{{< figure src="/images/posts/cncf/814-kyverno-1-12-released/02-global-context.svg"
    caption="Global Context Entry 把数据源和刷新策略集中声明一次，多条策略通过 globalReference 引用同一个名字，避免各自重复调用 API。" >}}

*注意*：根据数据来源是 Kubernetes 资源还是 API 调用，用来处理数据的 JMESPath 表达式可能不同。对 Kubernetes 资源，用 `length(@)` 取数组长度；对返回列表的 API 调用，用 `items | length(@)`。

> 💡 **译注**：这里两种写法的差异不是笔误。`kubernetesResource` 类型缓存的是资源列表本身，顶层就是一个数组，所以 `length(@)` 直接量长度；而 `apiCall` 拿到的是 API server 的原始响应体，列表藏在 `items` 字段里，必须先取 `items` 再量长度。写错的话表达式不报错、只是返回空，排查起来很费时间。

总之，Kyverno 的 Global Context 把数据集中起来、在策略间复用，让用户得以简化策略管理，从而提升 Kubernetes 环境中的效率与可维护性。

### CLI 中的 Kyverno JSON

Kyverno JSON 大约与 Kyverno 1.11.0 同期引入，把 Kyverno 的能力扩展到 Kubernetes 之外。到了 1.12，Kyverno CLI 已经支持用 Kyverno JSON 校验任意 JSON payload。

下面演示如何在 Kyverno CLI 测试中使用新的 `checks` 段落：

```
# ...
checks:
- match:
    resource:
      kind: Namespace
      metadata:
        name: hello-world-namespace
    policy:
      kind: ClusterPolicy
      metadata:
        name: sync-secret
    rule:
      name: sync-my-secret
  assert:
    status: pass
```

### PolicyException 增强

PolicyException 现在支持一个可选的 `conditions{}` 块，它使用与 `preconditions`、`deny` 规则中类似的通用表达式来查询被选中资源的内容，从而细化选择过程。

下面这个 PolicyException 检查 Pod / Deployment 是否带有特定 label：

```
apiVersion: kyverno.io/v2beta1
kind: PolicyException
metadata:
  name: container-exception
spec:
  exceptions:
  - policyName: max-containers
    ruleNames:
    - max-two-containers
    - autogen-max-two-containers
  match:
    any:
    - resources:
        kinds:
        - Pod
        - Deployment
  conditions:
    any:
    - key: "{{ request.object.metadata.labels.color || '' }}"
      operator: Equals
      value: blue
```

此外，PolicyException 还能通过 `podSecurity{}` 块为 Pod 定义豁免，用来声明哪些控制项不受策略约束。

下面这个 PolicyException 让运行 `nginx` 或 `redis` 镜像的容器不受 `Capabilities` 控制项约束：

```
apiVersion: kyverno.io/v2beta1
kind: PolicyException
metadata:
  name: pod-security-exception
  namespace: policy-exception-ns
spec:
  exceptions:
  - policyName: psa
    ruleNames:
    - restricted
  match:
    any:
    - resources:
        namespaces:
        - delta
  podSecurity:
    - controlName: Capabilities
      images:
          - nginx*
          - redis*
```

另外，Kyverno CLI 支持在应用策略的同时把 PolicyException 一并应用到资源上，用 `-e` 或 `--exceptions` 传入 PolicyException 清单：

```
kyverno apply /path/to/policy.yaml --resource /path/to/resource.yaml --exception /path/to/exception.yaml
```

命中给定例外的资源，结果会被标记为 `skip`。

### CLI 与报告中的 ValidatingAdmissionPolicy

在 1.12 中，Kyverno CLI 支持把 ValidatingAdmissionPolicyBinding 连同策略定义一起应用到资源上。同时，reports controller 也会在应用 ValidatingAdmissionPolicy 及其 binding 后生成报告。

下面是针对 ValidatingAdmissionPolicy 及其 binding 生成的一段报告示例：

```
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  labels:
    app.kubernetes.io/managed-by: kyverno
  namespace: staging-ns
  ownerReferences:
  - apiVersion: apps/v1
    kind: Deployment
    name: deployment-3
results:
- message: 'failed expression: object.spec.replicas <= 5'
  policy: check-deployment-replicas
  properties:
    binding: check-deployment-replicas-binding
  result: fail
  source: ValidatingAdmissionPolicy
scope:
  apiVersion: apps/v1
  kind: Deployment
  name: deployment-3
  namespace: staging-ns
summary:
  error: 0
  fail: 1
  pass: 0
  skip: 0
  warn: 0
```

### 更细粒度的 PodSecurity 校验

`validate.podSecurity` 子规则现在可以按具体字段及其值来进一步划分排除范围。这样既能沿用策略语言的易用写法，又能一直下钻到链路的最底层。例如，下面演示如何完整执行 Pod Security Standards 的 baseline 配置，但仅把 Istio 和 Linkerd 的镜像从 `initContainers` 列表中排除：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: pod-security-standards
spec:
  background: true
  validationFailureAction: Enforce
  rules:
    - name: baseline-service-mesh
      match:
        any:
          - resources:
              kinds:
                - Pod
      validate:
        podSecurity:
          level: baseline
          version: latest
          exclude:
            - controlName: Capabilities
              images:
                - "*/istio/proxyv2*"
                - "*/linkerd/proxy-init*"
              restrictedField: spec.initContainers[*].securityContext.capabilities.add
              values:
                - NET_ADMIN
                - NET_RAW
```

### 性能提升

Kyverno 1.12 做了大幅度的性能增强，使其更适合大规模部署。下面说说当时遇到的挑战、优化的过程，以及最终取得的成果。

#### 遭遇性能瓶颈

Kyverno 在正常条件下运行良好，但在高负载下性能会退化，拖累大型集群。为此，Kyverno 团队与客户和社区协作，启动了一轮性能优化。

#### 找出元凶

用 K6 做负载测试、用 Golang 的 pprof 做性能剖析后，主要元凶浮出水面：低效的 context 存储、重复的 JSON 操作，以及事件处理期间过多的 goroutine 创建。

#### 有针对性的优化

基于这些洞察，团队实施了目标明确的优化：

- **Context 存储**：用内存中的 Golang map 替代 JSON 结构，大幅降低开销。
- **JSON 处理**：切换到轻量的 jsoniter 库，提升 JSON 处理效率。
- **事件处理**：自定义的 Watcher 函数优化了事件生成，把 goroutine 开销压到最低。
- **策略匹配**：重构匹配逻辑，让更简单的比较优先执行，从而加快处理速度。
- **Webhook 配置**：更精细的配置减少了不必要的 Kyverno 调用。

#### 性能跃升

这些优化带来了可观的结果：

- 平均延迟与 p95 延迟改善 **8 倍**。
- 即使在高迭代次数下性能依然稳定。

#### 通过自动化持续改进

为了让这些改进长期保持，自动化的 K6 负载测试已经接入 CI/CD 流水线。这样能尽早发现潜在的性能回退，让性能优化持续进行。

#### Kyverno：为大规模部署做好准备

这些进展巩固了 Kyverno 作为 Kubernetes 上健壮、可扩展策略引擎的定位，能够从容应对苛刻的工作负载。这些改进背后的协作，也体现了项目为 Kubernetes 社区交付安全、高效策略管理方案的承诺。

## Policy Reporter UI V2

Policy Reporter UI v2 进入 alpha 阶段，技术栈更新，dashboard、详情页与插件系统被完全重构。

#### 内容重构

Policy Reporter UI v2 提供两类视图：基于资源的和基于策略的。基于资源的 dashboard 取代了 Policy Reporter UI v1 中的旧报告视图；新的以资源为中心的视角让它在更大规模的环境中可扩展性更好，整体性能也更高。基于策略的 dashboard 在旧版 UI 里是 Kyverno 专属功能，必须额外安装 Kyverno 插件才能用；改版后的视图无需额外依赖即可使用，并覆盖所有已支持的来源。

#### 新的插件系统

插件系统最初是为了提供引擎特有的扩展功能，但旧实现要求直接改动 UI 代码，导致添加自定义插件非常困难。

新的插件系统要求提供一个外部服务，暴露一组预定义的 REST API 子集，每个插件指向一个数据来源并提供该来源的附加信息。这些附加信息会自动嵌入现有视图。这样的工作流使得开发和接入自定义插件时不必再去改动用户界面本身。

#### 自定义看板（Custom Boards）

预定义视图的一个缺点是缺少定制能力。它们虽然提供了整个集群的概览，但公司内部的团队往往只关心一部分 namespace 和引擎报告。

Custom Boards 就是在 UI 上扩展出定制的、面向具体应用的视图，只呈现所需的那部分信息。各种配置项支持按列表或 selector 选择 namespace、选择要显示的来源，以及开启或关闭集群级资源结果。

#### 其他特性

- 支持 OpenIDConnect 与 OAuth2 认证
- 前端技术栈更新：Bun、Vue 3.x、Nuxt 3.x、Vuetify 3.x、Vite 5.x
- 色盲友好主题
- 整体性能提升

### Kyverno Playground

支持 ValidatingAdmissionPolicyBinding 的 Kyverno playground 已随 1.12 发布上线，现在就可以访问 <https://playground.kyverno.io/next/#/> 试用。

## 结语

在出色的社区支持与贡献之下，我们又达成了一个重要里程碑。除了上面重点介绍的新特性，本次发布还包含关键修复和其他重要变更。完整清单请参阅 GitHub 上的[发布说明](https://github.com/kyverno/kyverno/releases/tag/v1.12.0)。

你可以在 [Kubernetes Slack](https://kyverno.io/community/#slack-channel) 的 Kyverno 频道找到我们，也欢迎参加[社区会议](https://kyverno.io/community/#community-meetings)讨论你的贡献事项，或者直接在 [Twitter](https://twitter.com/kyverno) 上找我们。如果你已经是 Kyverno 的使用者，欢迎通过更新 [Adopters 表单](https://github.com/kyverno/kyverno/blob/main/ADOPTERS.md) 注册成为官方 adopter。

---

## 总结

- **1.12 的主题是"上规模"**：Reports Server 解决存储上限，Global Context Entry 解决重复取数，性能优化解决高负载退化，三者对应大集群里最常见的三类瓶颈。
- **Reports Server 是有代价的选项**：换来 etcd 减负与更强的查询能力，付出的是一个必须自己运维的 PostgreSQL，以及报告与资源不再处于同一事务边界。中小集群未必需要。
- **Global Context Entry 属于 `v2alpha1`**，API 仍可能变动；且 `apiCall` 类型的数据新鲜度完全由 `refreshInterval` 决定，用它做准入判断前要确认这个间隔能接受。
- **性能数字要看清口径**：8 倍是平均延迟与 p95 延迟的改善，在团队自己的 K6 场景下测得，不等于任何集群都能复现；不过 K6 已进 CI，后续回退会被捕捉。
- **细粒度 PodSecurity 排除是易用性上的实质改进**：`restrictedField` + `values` 让「只放过某一组镜像的某一个 capability」不必再复制整条策略。
- 升级前先确认 ValidatingAdmissionPolicy 相关行为变化，以及 CLI 新增的 `checks` 段落对既有测试流水线的影响。
