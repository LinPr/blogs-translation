# 用 vCluster 解决 Kubernetes 多租户难题

> 原文标题：Solving Kubernetes Multi-tenancy Challenges with vCluster
> 原文链接：https://www.cncf.io/blog/2025/09/23/solving-kubernetes-multi-tenancy-challenges-with-vcluster/
> 发布日期：2025-09-23

---

## 核心要点

- 原生 Kubernetes 的隔离能力止步于 namespace：CRD 等 cluster-scoped 资源租户装不了，只能找平台团队，而这会在「拒绝 / 放权 / 代管 / 单独开集群」四种都不理想的选择里打转。
- vCluster 把一套完整的虚拟控制面（API server、controller manager、data store、可选 scheduler）跑在宿主集群的一个普通 Pod 里，租户拿到独立 kubeconfig，可以自建 namespace 与 CRD。
- Syncer 默认只把 Pod、ConfigMap、Secret、Service 这几类低层资源同步到宿主 namespace，因此虚拟集群没有自己的节点与网络，工作负载最终跑在宿主节点上。
- 因为工作负载以「普通 Pod」形态出现在宿主侧，Falco、Kyverno 等平台组件**无需改造**即可继续生效——实验里 Falco 照样抓到了虚拟集群 Pod 中读取 `/etc/shadow` 的行为。
- 但同步是单向为主、回写受限的：Kyverno 的 `Enforce` 会让虚拟集群里的 Pod 卡在 `Pending`，`mutate` 补的 resources 也不会回写；更重要的是 **Deployment 本身不会同步到宿主**，针对 Deployment 的宿主策略完全失效。
- 补救方案有三种：在虚拟集群里再装一套 Kyverno、用 vCluster 企业版的 Kyverno 集成、或写 vCluster 插件——各自都有资源、许可或维护成本。

## 导读

平台团队做 IDP 时最常卡住的一个问题不是「怎么隔离网络」，而是「租户想装一个只有他的应用需要的 CRD」。CRD 是集群级资源，租户在自己的 namespace 里没有权限装，于是请求就落到平台团队头上，而平台团队的每个选项都有人要付出代价。这篇文章的作者来自 Liquid Reply，他用一个可复现的实验走完了 vCluster 的完整路径：起虚拟集群、部署工作负载、装 CRD、再验证宿主侧的 Falco 与 Kyverno 是否还能正常工作。结论是「能，但只对同步过去的对象能」——文末那张 Kyverno 的取舍清单，比 vCluster 本身更值得平台团队记住。

---

## 理解多租户

当我们为客户构建内部开发者平台（IDP）时，Kubernetes 往往因为这个平台坚实的核心而被选中。这既归功于它的技术能力，也归功于不断扩展周边生态的强大社区。一个常见的 IDP 用例是支撑多个租户（例如多个应用或多个软件工程团队）的软件开发生命周期（SDLC）。采用 Kubernetes 有助于在这些不同租户之间共享资源，这在优化成本、统一标准等方面都有好处，但同时也带来了把工作负载彼此隔离的挑战。这就是所谓多租户，而对一个 IDP 来说，我们必须确保这种隔离既公平又安全。

## 用原生 Kubernetes 特性实现多租户

幸运的是，Kubernetes 提供了一些开箱即用的特性来支撑多租户场景下的隔离。这种隔离可以发生在控制面与数据面两个层面。我们简要说明一下这些特性。

### 控制面隔离

- [**Namespaces**](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) 用于把不同租户的资源归入逻辑单元。虽然这让你可以有效地施加例如安全策略，但它本身并不提供任何隔离。
- [**Role-based access control（RBAC）**](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 在强制授权方面扮演关键角色。它有助于限定每个租户被授予或拒绝访问哪些 API 资源，并可与 namespace 组合使用。
- [**Resource Quotas**](https://kubernetes.io/docs/concepts/policy/resource-quotas/) 可用于为单个 namespace 设置资源消耗上限。这不仅限于 cpu 与 memory 这类计算资源，也可以针对存储资源或对象数量等定义。

### 数据面隔离

- [**Network Policies**](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 用于限制出向与入向流量，因为默认情况下所有网络通信都是被允许的。这有助于在租户之间强制网络隔离。
- **存储**隔离可以通过[动态卷制备（dynamic volume provisioning）](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/)实现。
- **节点**隔离则可以通过为各租户分配专属节点，并借助例如 [taints 与 tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) 只允许该租户的工作负载调度上去来支持。

这些特性为多租户提供了坚实的基础，但在成熟的 IDP 架构里往往并不足够。尤其是 namespace 这个概念，正在成为控制面层面隔离的限制因素。设想这样一个场景：某个团队（下文我们把单个团队视为单个租户）需要部署一个特定的 Custom Resource Definition（CRD），而这个 CRD 只有他们的应用需要、用于运行某个特定工具。由于 CRD 必须部署在集群作用域，它们不是 namespace 级的。因此该团队无法自行部署 CRD（按隔离要求，他们的访问权限被限制在自己的 namespace 内）。这意味着他们会去找平台工程团队请求支持，而这实际上把平台工程师逼到了下面几个选项上：

- 拒绝请求，并有可能失去这个团队作为平台用户——这大概也会给平台作为产品的口碑带来负面影响。
- 给团队更大权限，让他们能部署集群作用域资源——这与租户隔离的思路相矛盾。
- 替团队部署这个 CRD——这同时意味着要替他们管理租户资源，与 IDP 的理念相矛盾，并可能很快变成难以承受的负担（另一方面，如果多个团队都需要这个 CRD，那它就可以成为一个平台级 offerings，这个选项反而是对的）。
- 只为这个团队单独建一个集群，给他们完全访问权——这会显著增加成本、运维负担与配置碎片。

在上述用例里，这些选项对平台用户或者平台工程师来说都不够有说服力。那我们该如何解开这个两难？vCluster 登场。

## vCluster

[vCluster](https://www.vcluster.com/) 是 [LoftLabs](https://www.loft.sh) 的一个工具，让我们可以在一个物理宿主集群之上拉起运行在那里的虚拟集群。这些虚拟集群是功能完整的 Kubernetes 集群，并提供一个 API server 端点。因此，它们为多租户架构中的隔离提供了一个有吸引力的选项。它是怎么做到的？

### 概念

从物理宿主集群的视角看，vCluster 不过是一个运行在 namespace 里的应用。这个应用由两个重要组件构成。

第一是**虚拟控制面**，它包含你在每个常规集群里都能找到的组件：

- **Kubernetes API server**，处理虚拟集群内的所有 API 请求。
- **Controller manager**，负责保证资源状态一致。
- **Data store**，存储虚拟集群中资源的状态。
- **Scheduler**，可选，可用来替代宿主的默认调度器。

第二是 **Syncer**。这个组件负责把资源从虚拟集群同步到 vCluster 所在的宿主 namespace。这是必需的，因为 vCluster 自身没有网络、也没有可供工作负载调度的节点。默认情况下，只有 Pods、ConfigMaps、Secrets 与 Services 这类低层资源会被同步到宿主。

原文这里附了一张取自[官方文档](https://www.vcluster.com/docs/)的架构图（见 [vCluster 0.24.0 架构说明](https://www.vcluster.com/docs/vcluster/0.24.0/introduction/architecture)），描绘的正是上述结构。如果你对更多细节感兴趣，强烈建议去读文档。

按「宿主集群 → 租户 namespace → vCluster Pod → 被同步的工作负载」这四层拆开看，这层套娃关系是这样的：

{{< figure src="/images/posts/cncf/1301-solving-kubernetes-multi-tenancy-challenges-with-vcluster/01-vcluster-arch.svg"
    caption="vCluster 在宿主集群里的位置：虚拟控制面与 syncer 都跑在 tenant-a 这一个 Pod 内，Pod/Service/ConfigMap/Secret 被同步成宿主 namespace 里的普通对象，CRD 与 CR 只留在虚拟侧。" >}}

那么，能用虚拟集群做什么，它又如何帮助多租户？团队可以通过自助式 IDP 申请一个虚拟集群。IDP 在专属于该团队的宿主 namespace 里拉起这个虚拟集群，并把所需的连接信息（例如 kubeconfig）返回给申请团队。团队随后就可以用这个虚拟集群部署自己需要的 CRD，以及他们的应用。他们也可以在这个虚拟集群里创建任意多个 namespace。从宿主视角看，虚拟集群的全部工作负载仍然被限制在分配给它的宿主 namespace 内。这样一来，vCluster 既为团队解除了 namespace 级别的多租户限制，又从 IDP 视角维持了隔离。下面我们基于免费的 vCluster 核心版本拉起一个虚拟集群，看看它实际怎么跑。

下图对比了原生隔离能力与 vCluster 的隔离边界：

{{< figure src="/images/posts/cncf/1301-solving-kubernetes-multi-tenancy-challenges-with-vcluster/02-native-vs-vcluster.svg"
    caption="左边是原生能力：所有租户共用一个 API server 与 etcd，隔离只到 namespace；右边多了一层虚拟 API server，租户因此可以自行安装 cluster-scoped 的 CRD，代价是多一个 Pod 与一份运维面。" >}}

> 💡 **译注**：为什么 syncer 只同步「低层资源」而不是全部？因为虚拟集群里的一切最终都要落成宿主上真实可运行的东西，而宿主只认得 Pod、Service 这类最终态对象；Deployment、StatefulSet、CRD 这些属于「上层声明」，它们的控制器在虚拟控制面里运行，由它负责把副本数展开成 Pod。这也解释了下文 Kyverno 的一个关键限制：宿主策略看到的是展开后的 Pod，永远不会看到 Deployment 对象本身，所以针对 Deployment 的校验规则在 vCluster 场景下等于不存在。

## 上手实操

### 前置条件

1. 有一个可用的 Kubernetes 集群作为宿主（本 demo 使用本地 [colima](https://github.com/abiosoft/colima) 集群，Kubernetes v1.32）。
2. kubectl，用来操作宿主与虚拟集群。
3. [vCluster CLI](https://www.vcluster.com/docs/vcluster/#deploy-vcluster)，用来安装虚拟集群（注意：Helm、Terraform、ArgoCD 与 Cluster API 等方式同样受支持；本 demo 使用 vCluster 0.24.1）。
4. 可选：由于你需要频繁在宿主与虚拟集群之间切换 context，可以考虑安装 [kubectx](https://github.com/ahmetb/kubectx)。

### 部署虚拟集群

在拿到 Kubernetes 集群的访问权之后，我们用 vCluster CLI 拉起一个虚拟集群：

1. 运行 `vcluster create tenant-a-vcluster --namespace tenant-a` 创建这个虚拟集群。它会自动在你的 kubeconfig 里添加一条记录，并**把当前 context 切换到该虚拟集群**。执行 `kubectl get namespace`，你应该看到如下输出，和你会在每个物理集群里看到的差不多：

```
NAME              STATUS   AGE

default           Active   1m05s

kube-node-lease   Active   1m05s

kube-public       Active   1m05s

kube-system       Active   1m05s
```

2. **在你的宿主集群里**，你会看到一个新的 namespace 叫 `tenant-a`，其中包含两个 pod：
   - vCluster pod，包含控制面与 syncer 容器
   - core-dns，用于确保虚拟集群内的 pod 与 service 能通过主机名互相发现。这个 core-dns pod 是从虚拟集群同步到宿主集群的。

### 部署工作负载

下一步，我们部署一些示例工作负载，看看虚拟集群与宿主集群里分别会发生什么：

1. **在虚拟集群内**，用 `kubectl run nginx --image=nginx` 在 default namespace 里起一个简单的 nginx pod。
2. **在宿主集群里**，你会看到 syncer 把这个 nginx pod 放进了虚拟集群对应的 `tenant-a` namespace，名字被调整为由 pod、namespace 与虚拟集群组合而成：`nginx-x-default-x-tenant-a-vcluster`。
3. 由于这个 nginx pod 运行在宿主上，只要没有 NetworkPolicy 之类的限制，宿主上运行的其他工作负载就能像访问任何常规工作负载那样访问它。要验证这一点，你可以**先在宿主集群**取到 nginx pod 的 IP：`NGINX_IP=$(kubectl get pod nginx-x-default-x-tenant-a-vcluster -n tenant-a --template '{{.status.podIP}}')`

然后运行：

`kubectl run temp-pod --rm -it --restart=Never --image=curlimages/curl -- curl $NGINX_IP`

它应该会输出一段来自 nginx 的 html，说明请求成功了。

### 部署 CRD

如我们所说，在非 namespace 资源上部署 CRD 会给多租户场景带来挑战，而 vCluster 能通过让租户自行管理 CRD 来帮助解决这个问题，所以这一点我们也需要测试。

1. **向虚拟集群**部署以下 CRD：`kubectl apply -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/crds/crontabs.yaml`
2. 然后**向虚拟集群**部署对应的自定义资源（CR）：

   `kubectl apply -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/resources/crontab.yaml`

你会看到对象创建成功的提示：`crontab.stable.example.com/my-new-cron-object` created

3. 试着把同样的 CR（不是 CRD）**部署到宿主集群**。你会看到一条错误，提示对应的 CRD 未安装，因为它只存在于虚拟集群里。

### 实操小结

从这个非常基础的实操里，可以看到拉起虚拟集群的简单程度——它们看起来、用起来都像常规集群。部署到虚拟集群的工作负载被同步到宿主集群，并在那里表现得像常规集群工作负载。由于虚拟集群自带 API server 与 datastore，我们可以部署例如只存在于虚拟集群、宿主上没有的 CRD。这种控制面层面的隔离在多租户环境里是很有价值的资产，能够解决我们前面描述的那个挑战。

## 与宿主应用的交互

到这一步已经很清楚：对想管理非 namespace 资源（即 cluster-scoped 资源）的平台用户来说，vCluster 非常合适。但平台工程团队呢？通常这个团队会部署一整套应用栈，用来和用户一起确保安全性、成本效率与合规性等。这些工具部署在宿主集群上，那它们对虚拟集群还按预期工作吗？我们以 [Falco](https://falco.org/)（在运行时检测安全威胁）与 [Kyverno](https://kyverno.io/)（定义作为集群工作负载护栏的策略）为例，看看它们如何与虚拟集群的工作负载交互。

### Falco

由于 Falco 是平台栈的一部分，我们首先需要**在宿主集群上**安装它（见[官方文档](https://falco.org/docs/setup/kubernetes/#install)）：

`helm repo add falcosecurity https://falcosecurity.github.io/charts`

`helm repo update`

`helm install --replace falco --namespace falco --create-namespace --set tty=true falcosecurity/falco`

（本 demo 使用 chart 版本 4.21.3）

这会把 Falco 以 DaemonSet 形式部署在 `falco` namespace 里。根据宿主集群的节点数量，如果安装成功，你应该会看到相应数量的 pod 在运行：

`kubectl get pods -n falco`

Falco 会跟踪可疑行为，例如在容器里启动 shell 或打开敏感文件。为了测试它的功能以及与虚拟集群工作负载的交互，我们复用 demo 里部署的那个 nginx pod：

1. **在宿主集群**观察 Falco 日志：

`kubectl logs ds/falco -n falco -f`

2. 在 nginx pod 里读取 `etc/shadow` 文件的内容（该文件包含密码信息，被视为敏感文件）：

`kubectl exec -it nginx -- cat etc/shadow`

3. 现在你应当在 Falco 日志里看到针对该可疑行为的告警：

`Warning Sensitive file opened for reading by non-trusted program ...`

由于 vCluster 把工作负载从虚拟集群同步到了宿主，Falco 就能检测到这类活动，因为对 Falco 而言它看起来就是常规的宿主工作负载。这对平台用户和平台工程师都是好消息：这意味着用 vCluster 时无需为 Falco 做任何重新配置。

### Kyverno

和 Falco 一样，我们首先需要**在宿主集群上**安装 Kyverno（见[官方文档](https://kyverno.io/docs/installation/methods/#standalone-installation)）：

`helm repo add kyverno https://kyverno.github.io/kyverno/`

`helm repo update`

`helm install kyverno kyverno/kyverno -n kyverno --create-namespace`

（本 demo 使用 chart 版本 3.4.1）

安装成功后，Kyverno 运行在 `kyverno` namespace 里：

`kubectl get pods -n kyverno`

#### 校验规则

为了测试 Kyverno 策略是否被正确施加到虚拟集群的工作负载上、以及违规是否会被呈现给租户，我们部署一条示例策略。这条策略包含一条规则，校验 pod 是否带有 `app.kubernetes.io/name:` 标签：

`kubectl apply -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/kyverno-policies/require-labels.yaml`

你可以通过查看宿主与虚拟集群两侧的事件，来确认策略是否已正确施加到工作负载：

1. 对**宿主集群上**的虚拟集群 namespace 执行：`kubectl events -n tenant-a | grep PolicyViolation`

由于该 namespace 里没有工作负载带有必需标签，我们会看到大量校验错误，这与 Kyverno 的预期一致：

`policy require-labels/check-for-labels fail: validation error: The label app.kubernetes.io/name is required.`

2. 现在对**虚拟集群**执行：

`kubectl events | grep PolicyViolation`

对虚拟集群里 demo 的 nginx pod，你会看到与宿主集群中同步后的 nginx pod 相同的校验错误信息。这表明，由平台团队在宿主集群上管理的策略所产生的违规，被透明地呈现给了虚拟集群的用户。这之所以可行，是因为宿主的事件会被[同步](https://www.vcluster.com/docs/vcluster/configure/vcluster-yaml/sync/from-host/events)到虚拟集群，但同样重要的是要记住这个过程是异步的：事件会先出现在宿主，然后才出现在虚拟集群。

上面部署的策略被设为 `Audit`，意味着会有关于策略违规的告警，但工作负载不会被阻止部署。接下来看看如果把同样的策略以 `Enforce` 模式部署会发生什么：

1. **在宿主集群**部署新策略：

`kubectl apply -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/kyverno-policies/require-labels-enforce.yaml`

2. **在虚拟集群**部署一个不带必需标签的示例工作负载：

`kubectl run nginx-enforce --image=nginx`

3. 查看这个 pod

`kubectl describe pod nginx-enforce`

你会看到这个 pod 在虚拟集群里卡在 pending 状态。这表明 manifest 已经保存进了 vCluster 的 data store，但它一直停留在 pending，因为宿主上的策略强制要求工作负载带有 `app.kubernetes.io/name` 标签，所以它无法被同步过去。

如果你直接把这个工作负载部署到宿主集群，Kyverno 会立刻拦下部署并报错。与虚拟集群相比，宿主集群的 data store 里什么都不会保存。

#### 变更规则

除了 Kyverno 策略里用于校验资源的规则，还有另一类重要规则：用于修改资源的 mutate 规则，我们也想测试它们的行为。为此我们使用一条包含以下变更操作的策略：

- 添加 `foo: bar` 标签
- 添加 `foo: bar` 注解
- 如果未设置，则为 cpu 与 memory 添加资源 requests

你可以在这里查看该策略：

<https://github.com/Liquid-Reply/vcluster-idp-tools/blob/main/kyverno-policies/add-labels-annotations-resources.yaml>

1. **在宿主集群**安装该策略：

`kubectl apply -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/kyverno-policies/add-labels-annotations-resources.yaml`

2. 删除前面那条 Enforce 策略，以免拦住新工作负载的部署：

`kubectl delete -f https://raw.githubusercontent.com/Liquid-Reply/vcluster-idp-tools/refs/heads/main/kyverno-policies/require-labels-enforce.yaml`

3. 由于变更只会施加到新建的 pod 上，我们**在虚拟集群**再部署一个 nginx pod：

`kubectl run nginx-mutate --image=nginx`

4. 要检查变更是否正确施加，可以查看这个 pod：

`kubectl describe pod nginx-mutate`

你会看到 `foo: bar` 标签与注解都被加到了虚拟集群里的这个 pod 上，但 resources 没有被设置。相比之下，同步到宿主的 pod 不仅有标签与注解，resources 也按策略被补齐了——这符合预期，因为 Kyverno 运行在宿主上。原因是：正如前面说的事件那样，标签与注解会从宿主同步到虚拟集群，但并非所有对象属性都会如此。事实上，pod spec 的大部分内容都不会被回传。这种双向同步在[官方文档](https://www.vcluster.com/docs/vcluster/configure/vcluster-yaml/sync/#bi-directional-syncing)里有更详细的说明，并列出了哪些内容会被同步。

下图把「虚拟集群看到的」与「宿主侧实际发生的」并排画出来，同步方向与回写边界一目了然：

{{< figure src="/images/posts/cncf/1301-solving-kubernetes-multi-tenancy-challenges-with-vcluster/03-sync-directions.svg"
    caption="同步方向：Pod 从虚拟集群单向落到宿主，Kyverno 在宿主侧补的 resources 不回写，只有 events 与部分 label/annotation 会回传；Enforce 模式下 Pod 因此停在 Pending。" >}}

> 💡 **译注**：为什么「回写受限」是设计选择而不是 bug？因为虚拟集群与宿主集群上的对象并不是同一份数据：虚拟侧是用户提交的原始 manifest，宿主侧是被策略、准入控制、调度器改过的最终态。如果全量回写，用户看到的对象就不再是他提交的东西，`kubectl diff`、GitOps 的 drift 检测、HPA 写回的 replicas 都会互相打架。vCluster 只回写「用户需要知道、但不会被控制器再改写」的字段（事件、标签、注解），这是双主写入场景下最省事的分界线。

### 影响

如果只从功能角度看 pod，仅使用宿主集群上的 Kyverno 也许就够了，因为策略会被施加到同步到宿主的 pod 上。这些被同步的 pod 才是真正跑在底层节点上的工作负载，所以它们会遵守已定义的策略。这个方案的缺点是：使用虚拟集群的租户无法看到他工作负载上被施加的所有变更，因为这些变更不会从宿主回写。这可能成为平台开发者体验变差的一个重要来源。

更需要记住的是：Kyverno 策略只能作用于那些真正从 vCluster 同步到宿主上的对象（默认只有 pods、secrets、configmaps 与 services 会被同步）。例如 vCluster 里的 Deployment 资源不会被同步到宿主。其后果是，宿主上那些针对 Deployment 的 Kyverno 策略（比如确保定义了最小副本数）不会生效。

好消息是，有一些办法可以改善这一点：

- 额外在虚拟集群里安装 Kyverno 与这些策略：这会让所有变更与校验对使用虚拟集群的团队透明。团队现在也可以部署自己的策略，并使用 Kyverno 提供的全部功能。缺点是这个额外的 Kyverno 安装需要资源与维护投入。
- 使用 [Kyverno 集成](https://www.vcluster.com/docs/platform/integrations/host-kyverno)，这是 vCluster 的企业版功能：它有助于在只有单套宿主 Kyverno 安装的情况下，在虚拟集群内部强制策略。不过有一个值得注意的限制：你只能用 Kyverno 的 [resource library](https://kyverno.io/docs/policy-types/validating-policy/#resource-library) 功能去查询宿主集群上的其他资源。
- 目前 vCluster 的能力其实可以通过[插件（plugins）](https://www.vcluster.com/docs/vcluster/configure/vcluster-yaml/plugins)扩展，以执行自定义逻辑。但要记住，这些自定义逻辑必须自行开发与维护，可能是相当大的投入。此外，这个特性的采用面看起来有限，所以未来可能不再获得更新。

## 原文小结

我们探讨了 vCluster 如何在控制面层面解决 Kubernetes 原生多租户能力对内部开发者平台（IDP）造成的限制。虽然 Kubernetes 通过 namespace、RBAC 等提供了基线隔离，但当团队需要部署 CRD 这类集群作用域资源时，这些能力就不够用了。

vCluster 的解法是在一个宿主集群内创建虚拟 Kubernetes 集群，让团队在各自的隔离环境里拥有完整的管理权限，同时从平台视角保持恰当的约束。

我们演示了工作负载如何在虚拟集群与宿主集群之间同步，并考察了与 Falco、Kyverno 的交互与兼容性。虽然存在一些同步上的挑战，尤其是在 Kyverno 方面，但我们了解到真正的工作负载运行在宿主集群上，因此能被宿主侧应用正确管理——这对平台工程师与用户同样重要。

## 展望

上面我们聚焦于改善控制面隔离，还没有讨论数据面隔离如何加强。不久前 LoftLabs 发布了 [vNode](https://www.vnode.com/) 来专门应对这个挑战。这个工具究竟会如何融入一个成熟的多租户方案、vCluster 与 vNode 又将如何协作，值得关注。下一步，我们 [Liquid Reply](https://liquidreply.net/en/?lang=en-GB) 将测试这个组合，评估它的可能性。如果你想更深入地讨论 vCluster，欢迎[联系我们](https://liquidreply.net/en/contact)。

## 参考资源

- [Falco](https://falco.org/)
- [Kubernetes multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/)
- [Kyverno](https://kyverno.io/)
- [vCluster](https://www.vcluster.com/)
- [vNode](https://www.vnode.com/)

---

## 总结

- **vCluster 卖的是「控制面副本」，不是「数据面隔离」**：它把 namespace 级租户升级为拥有独立 API server 与 datastore 的租户，但工作负载仍然跑在共享的宿主节点与网络上，NetworkPolicy、taints、配额这些数据面手段一个都不能省。
- **同步边界决定了策略的可见范围**：只有 Pod/Service/ConfigMap/Secret 会被同步，所以宿主侧的一切准入、安全、策略工具只能看到「展开后的最终态」；针对 Deployment、CRD 等上层对象的规则在 vCluster 场景下等于失效，这是选型时必须先想清的一条。
- **回写不对称是双主写入的必然代价**：标签与注解能回传、resources 不能，Enforce 模式下 Pod 停在 `Pending` 而不是直接被拒——现象不同，根因都是「宿主是最终态的唯一权威」。
- **Falco 这类无状态观测工具几乎零成本迁移**：因为它只看进程与系统调用，同步后的 Pod 对它就是普通 Pod；而 Kyverno 这类需要理解对象语义的工具，就必然要面对「同步过去的对象不完整」这个事实。
- **三种补救方案的取舍很清楚**：虚拟集群内再装一套 Kyverno（透明但费资源）、企业版 Kyverno 集成（省资源但要付费且 resource library 受限）、自研插件（最灵活但维护成本最高且生态采用有限）。
- **一句话**：vCluster 把「租户要装 CRD」这个死结变成「多跑一个 Pod」，但它不会替你解决数据面隔离——那要等 vNode 这类方案补上。