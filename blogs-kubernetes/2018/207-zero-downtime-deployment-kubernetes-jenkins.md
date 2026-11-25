# 用 Jenkins 在 Kubernetes 上实现零停机部署

> 原文标题：Zero-downtime Deployment in Kubernetes with Jenkins
> 原文链接：https://kubernetes.io/blog/2018/04/30/zero-downtime-deployment-kubernetes-jenkins/
> 发布日期：2018-04-30

---

## 核心要点

- Kubernetes 的 `RollingUpdate` 策略靠两个参数控制节奏：`maxUnavailable` 与 `maxSurge`，默认值都是 **25%**；示例里 `replicas: 2`、`maxSurge: 50%`，两者换算下来各是 **1 个 Pod**（`2-1=1` 与 `2*50%=1`）。
- 滚动更新期间新旧 Pod **同时在服务**，因此必须自己解决会话粘性，并对数据和 API 保持前向、后向兼容。
- blue/green 的核心只是改 Service 的 `selector`：公有 endpoint 要么指向旧环境、要么指向新环境，**绝不指向两者**。
- 代价是资源翻倍——两套环境各 `replicas: 2`，闲置环境可以缩容或留作热备、回滚点。
- Jenkins Pipeline 把这个过程拆成 10 个阶段（pre-clean → SCM → prepare image → check env → deploy → verify staged → confirm → switch → verify prod → post-clean），其中 `Confirm` 阶段用 `input` 做人工审批。
- 官方发布的两个插件（Kubernetes Continuous Deploy、Azure Container Service）基于 `kubernetes-client`，支持配置变量替换，因此**不需要装 kubectl** 也能把环境相关资源推到 AKS 或任意集群。

## 导读

「怎么做到零停机部署」是从 Jenkins 插件加进 update center 之后被问得最多的问题之一。这篇文章给了一个很务实的回答：先讲清 Kubernetes 自带的 RollingUpdate 到底怎么替换 Pod、在 `replicas: 2` 这种小规模下 `maxUnavailable` 与 `maxSurge` 具体换算成几个 Pod，再讲 blue/green 如何用同一套 Deployment/Service 原语实现「全量切换」。两相对比之后，作者把整套流程编进一条 Jenkins Pipeline，用 Azure 上的 quickstart 模板（AKS + Jenkins master）做成可直接点「Deploy to Azure」的 demo。读完你会清楚两种策略各自的边界：滚动更新省资源但要自己处理兼容性，蓝绿部署贵一倍但可以先把新环境测干净。

---

自从我们把 [Kubernetes Continuous Deploy](https://aka.ms/azjenkinsk8s) 和 [Azure Container Service](https://aka.ms/azjenkinsacs) 两个插件加进 Jenkins update center 之后，「怎么做出零停机部署」就成了我们被问得最多的问题之一。我们在 Azure 上做了一个 quickstart 模板来演示零停机部署长什么样。虽然例子用的是 Azure，但这套思路可以轻松套用到任何 Kubernetes 安装上。

## 滚动更新（Rolling Update）

Kubernetes 支持 `RollingUpdate` 策略，用新 Pod 逐步替换旧 Pod，同时持续服务客户端、不产生停机。要执行一次 RollingUpdate 部署：

- 把 `.spec.strategy.type` 设为 `RollingUpdate`（这是默认值）。
- 把 `.spec.strategy.rollingUpdate.maxUnavailable` 和 `.spec.strategy.rollingUpdate.maxSurge` 设成合理的值。
  - `maxUnavailable`：更新过程中允许处于不可用状态的 Pod 数量上限。可以是绝对值，也可以是副本数的百分比；默认是 25%。
  - `maxSurge`：在期望 Pod 数之外，更新过程中允许额外创建的 Pod 数量上限。同样可以是绝对值或副本数的百分比；默认是 25%。
- 为服务容器配置 `readinessProbe`，帮助 Kubernetes 判断 Pod 的状态。Kubernetes 只会把客户端流量路由到存活探针（liveness probe）健康的 Pod 上。

我们用官方 Tomcat 镜像的 Deployment 来演示：

```
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: tomcat-deployment-rolling-update
spec:
  replicas: 2
  template:
    metadata:
      labels:
        app: tomcat
        role: rolling-update
    spec:
      containers:
      - name: tomcat-container
        image: tomcat:${TOMCAT_VERSION}
        ports:
        - containerPort: 8080
        readinessProbe:
          httpGet:
            path: /
            port: 8080
  strategy:
    type: RollingUpdate
    rollingUp      maxSurge: 50%
```

如果当前 Deployment 里跑的 Tomcat 是版本 7，我们把 `${TOMCAT_VERSION}` 换成 8，再 apply 到 Kubernetes 集群即可。借助 [Kubernetes Continuous Deploy](https://aka.ms/azjenkinsk8s) 或 [Azure Container Service](https://aka.ms/azjenkinsacs) 插件，这个值可以从环境变量里取，部署流程会更省事。

> 💡 **译注**：上面这段 YAML 的最后一行 `rollingUp      maxSurge: 50%` 是**上游原文里就已经损坏的**——`rollingUpdate:` 键名被截断，`maxUnavailable` 也丢了。按文中对两个参数的描述补全后应该是 `rollingUpdate:` 下挂 `maxUnavailable` 与 `maxSurge` 两个字段。这里保留原样是为了让你在对照原文时不会误以为译文动了手脚；如果你要照抄这份清单，请先把它改对，否则 `kubectl apply` 会直接报 YAML 解析错误。

在幕后，Kubernetes 是这样管理这次更新的：

- 一开始，所有 Pod 都跑着 Tomcat 7，前端 Service 把流量路由到这些 Pod。
- 滚动更新过程中，Kubernetes 会下线一些 Tomcat 7 的 Pod，并创建对应的新 Tomcat 8 Pod。它保证：
  - 期望 Pod 中最多有 `maxUnavailable` 个不可用，也就是说至少要有（`replicas` - `maxUnavailable`）个 Pod 在服务客户端流量——在我们的例子里是 2-1=1 个。
  - 更新过程中最多额外创建 `maxSurge` 个 Pod——在我们的例子里是 2\*50%=1 个。
- 一个 Tomcat 7 Pod 被下线，一个 Tomcat 8 Pod 被创建。这两者 Kubernetes 都不会路由流量，因为它们的 readiness probe 还没成功。
- 当新的 Tomcat 8 Pod 被 readiness probe 判定为就绪，Kubernetes 才开始把流量路由给它。这意味着在更新过程中，用户可能同时看到旧服务和新服务。
- 滚动更新继续：下线 Tomcat 7 Pod、创建 Tomcat 8 Pod，然后把流量路由到已就绪的 Pod。
- 最终，所有 Pod 都跑在 Tomcat 8 上。

下图把上述过程摊开成四个时刻，下标注明该时刻 Service 实际能路由到几个后端：

{{< figure src="/images/posts/kubernetes/207-zero-downtime-deployment-kubernetes-jenkins/01-rolling-update.svg"
    caption="RollingUpdate 在 replicas:2、maxUnavailable=1、maxSurge=1 下的四个时刻：T2 下线旧 Pod 后可服务后端降到 1 个，T3 新 Pod 通过 readiness 才被加进 Endpoints。" >}}

关键在 T2 与 T3 之间：readiness probe 通过之前，新 Pod 已经存在但不进 Endpoints，所以「创建 Pod」和「承接流量」是两件事。

Rolling Update 策略保证我们始终有一些 Ready 的后端 Pod 在服务客户端请求，因此不会有服务停机。但有几处需要额外留心：

- 更新期间，旧 Pod 和新 Pod 都可能服务请求。如果 Service 层没有定义良好的会话亲和性（session affinity），一个用户可能先被路由到新 Pod、之后又被路由回旧 Pod。
- 这也要求你为数据和 API 维护定义良好的前向与后向兼容性，而这可能很棘手。
- Pod 启动之后可能要过很久才能接收流量。于是会有一段相当长的时间窗口，后端 Pod 数量比平时更少却在照常服务。一般来说这不成问题，因为我们通常挑服务不太忙的时候做生产升级。但这同时也会拉长第一个问题的影响窗口。
- 我们无法对正在创建的新 Pod 做全面测试。把应用变更从 dev / QA 环境挪到生产，可能带来一种持续的风险：破坏既有功能。readiness probe 可以承担一部分就绪检查的工作，但它应该是个轻量、可以周期性执行的任务，不适合被当作启动完整测试的入口。

## 蓝绿部署（Blue/green Deployment）

*蓝绿部署的定义引自 TechTarget*

> 蓝绿部署（blue/green deployment）是一种发布软件代码的变更管理策略。蓝绿部署有时也被称为 A/B 部署，它需要两套配置完全相同的硬件环境。当一套环境处于活跃状态、为终端用户提供服务时，另一套环境保持空闲。

容器技术提供了运行目标服务的独立环境，这让按蓝绿部署的要求创建「完全相同」的环境变得极其简单。Kubernetes 里松耦合的 Service - ReplicaSet 关系，以及基于 label/selector 的服务路由，让在不同后端环境之间切换变得很容易。有了这些技术，在 Kubernetes 中做蓝绿部署可以这样进行：

- 部署之前，先把基础设施准备好：
  - 准备 blue 与 green 两个 Deployment，`TOMCAT_VERSION=7`，`TARGET_ROLE` 分别设为 blue 或 green。

```
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: tomcat-deployment-${TARGET_ROLE}
spec:
  replicas: 2
  template:
    metadata:
      labels:
        app: tomcat
        role: ${TARGET_ROLE}
    spec:
      containers:
      - name: tomcat-container
        image: tomcat:${TOMCAT_VERSION}
        ports:
        - containerPort: 8080
        readinessProbe:
          httpGet:
            path: /
            port: 8080
```

- 准备公网服务 endpoint，它最初路由到其中一个后端环境，比如 `TARGET_ROLE=blue`。

```
kind: Service
apiVersion: v1
metadata:
  name: tomcat-service
  labels:
    app: tomcat
    role: ${TARGET_ROLE}
    env: prod
spec:
  type: LoadBalancer
  selector:
    app: tomcat
    role: ${TARGET_ROLE}
  ports:
    - port: 80
      targetPort: 8080
```

- 可选地准备一个测试 endpoint，这样我们可以访问各个后端环境做测试。它们和公网服务 endpoint 类似，只是仅面向 dev/ops 团队内部访问。

```
kind: Service
apiVersion: v1
metadata:
  name: tomcat-test-${TARGET_ROLE}
  labels:
    app: tomcat
    role: test-${TARGET_ROLE}
spec:
  type: LoadBalancer
  selector:
    app: tomcat
    role: ${TARGET_ROLE}
  ports:
    - port: 80
      targetPort: 8080
```

- 在非活跃环境（比如 green 环境）里更新应用。把 Deployment 配置里的 `TARGET_ROLE=green`、`TOMCAT_VERSION=8` 设好，以此更新 green 环境。
- 通过 `tomcat-test-green` 这个测试 endpoint 测试部署，确认 green 环境已经准备好服务客户端流量。
- 把前端 Service 的路由切到 green 环境——只要更新 Service 配置里的 `TARGET_ROLE=green`。
- 在公网 endpoint 上跑一些额外测试，确认它工作正常。
- 现在 blue 环境空闲了，我们可以：
  - 让它保留旧应用，这样新应用出问题时可以回滚
  - 更新它，让它成为活跃环境的热备
  - 减少它的副本数，省下被占用的资源

{{< figure src="/images/posts/kubernetes/207-zero-downtime-deployment-kubernetes-jenkins/02-blue-green-switch.svg"
    caption="蓝绿切换前后唯一的差别是 Service 的 selector.role：Deployment 本身不动，旧环境因此天然成为回滚点。" >}}

和 Rolling Update 相比，blue/green 升级有以下特点：

{{< figure src="/images/posts/kubernetes/207-zero-downtime-deployment-kubernetes-jenkins/03-strategy-compare.svg"
    caption="两种策略的取舍面：滚动更新省容量但留下新旧混合窗口，蓝绿用双倍容量换来「先验证、再切流」的确定性。" >}}

- 公网服务要么路由到旧应用，要么路由到新应用，**绝不会同时路由到两者**。
- 新 Pod 就绪所需的时间不影响公网服务质量，因为只有当所有新 Pod 都被测过并就绪之后，流量才会被路由过去。
- 我们可以在新环境承接任何公网流量之前对它做全面测试。只要记住这是在**生产环境**里，测试不应该污染线上应用数据。

## Jenkins 自动化

Jenkins 提供了易于搭建的工作流来自动化你的部署。有了 [Pipeline](https://jenkins.io/doc/book/pipeline/) 支持，构建零停机部署工作流、并把部署步骤可视化都很灵活。

为了简化 Kubernetes 资源的部署过程，我们发布了 [Kubernetes Continuous Deploy](https://aka.ms/azjenkinsk8s) 和 [Azure Container Service](https://aka.ms/azjenkinsacs) 两个插件，它们基于 [kubernetes-client](https://github.com/fabric8io/kubernetes-client) 构建。你可以在不需要 kubectl 的情况下把资源部署到 Azure Kubernetes Service（AKS）或普通 Kubernetes 集群，并且它支持资源配置中的变量替换，于是你可以把环境相关的资源配置部署到集群，而不用改动资源配置文件本身。

我们创建了一条 Jenkins Pipeline 来演示向 AKS 做蓝绿部署。流程如下：

{{< figure src="/images/posts/kubernetes/207-zero-downtime-deployment-kubernetes-jenkins/04-jenkins-pipeline.svg"
    caption="Jenkins Pipeline 的十个阶段：Check Env 决定方向，Verify Staged 与 Confirm 是切换前的两道闸门，Switch 本身只是一次 Service 更新。" >}}

- Pre-clean：清理 workspace。
- SCM：从源码管理系统拉取代码。
- Prepare Image：准备应用 docker 镜像并上传到某个 Docker 仓库。
- Check Env：确定当前活跃与非活跃环境，这决定了后面的部署方向。
- Deploy：把新的应用资源配置部署到非活跃环境。用 Azure Container Service 插件可以这样写：

```
acsDeploy azureCredentialsId: 'stored-azure-credentials-id',
          configFilePaths: "glob/path/to/*/resource-config-*.yml",
          containerService: "aks-name | AKS",
          resourceGroupName: "resource-group-name",
          enableConfigSubstitution: true
```

- Verify Staged：验证对非活跃环境的部署，确认它工作正常。再次提醒，这是在**生产环境**里，测试时小心不要污染线上应用数据。
- Confirm：可选地，发邮件通知、由人工批准后再执行真正的环境切换。
- Switch：把前端服务 endpoint 的路由切到非活跃环境。这不过是又一次把 Service 部署到 AKS Kubernetes 集群。
- Verify Prod：验证前端服务 endpoint 在新环境下工作正常。
- Post-clean：对临时文件做一些清理。

至于 Rolling Update 策略，只要把 Deployment 配置部署到 Kubernetes 集群即可，简单一步。

## 整合起来

我们在 Azure 上做了一个 quickstart 模板，用来演示如何用 Jenkins 向 AKS（Kubernetes）做零停机部署。打开 [Jenkins Blue-Green Deployment on Kubernetes](https://aka.ms/azjenkinsk8sqs)，点一下 Deploy to Azure 按钮就能拿到可运行的 demo。这个模板会创建：

- 一个 AKS 集群，里面有这些资源：
  - 两个相似的 Deployment，代表 "blue" 和 "green" 环境。两者最初都用 `tomcat`:7 镜像。
  - 两个测试 endpoint Service（`tomcat-test-blue` 和 `tomcat-test-green`），它们连接对应的 Deployment，可以用来测试这些部署是否已经能用于生产。
  - 一个生产服务 endpoint（`tomcat-service`），代表用户会访问的公网 endpoint。它最初路由到 "blue" 环境。
- 一台跑在 Ubuntu 16.04 VM 上的 Jenkins master，已配置好 Azure service principal 凭据。这个 Jenkins 实例有两个示例 job：
  - AKS Kubernetes Rolling Update Deployment pipeline，演示向 AKS 做 Rolling Update 部署。
  - AKS Kubernetes Blue/green Deployment pipeline，演示向 AKS 做蓝绿部署。
  - quickstart 模板里我们没包含邮件确认那一步。要加上它，你需要在 Jenkins 系统配置里配好邮件 SMTP 服务器信息，然后在 Switch 之前加一个 Pipeline stage：

```
stage('Confirm') {
    mail (to: 'to@example.com',
        subject: "Job '${env.JOB_NAME}' (${env.BUILD_NUMBER}) is waiting for input",
        body: "Please go to ${env.BUILD_URL}.")
    input 'Ready to go?'
}
```

按[步骤](https://github.com/Azure/azure-quickstart-templates/tree/master/301-jenkins-aks-zero-downtime-deployment#steps)把资源搭起来，然后启动 Jenkins 的构建 job 就能试。

> 💡 **译注**：这篇文章真正想强调的，是两种策略「失败时暴露的面」不一样。RollingUpdate 的可用性靠 **readiness probe + 队列式的逐个替换** 保证，代价是存在一段「新旧混合」的窗口，任何跨版本不兼容（DB schema、缓存键格式、序列化协议）都会在这段窗口里被客户端真实触发，而且你没法在流量进来之前就测完。blue/green 则把「验证」与「切流」拆成两个可分别失败的动作：验证失败就停手，公网无损；切流失败还能把 `selector` 改回去，因为旧环境一直热着。所以选型的关键不是「哪个更零停机」——两者都不停机——而是「你更怕跨版本不兼容，还是更怕多付一倍资源」。

---

## 总结

1. **两个数字决定滚动更新的行为**。`maxUnavailable` 与 `maxSurge` 默认 25%，在 `replicas: 2` 时都退化为 1，于是最小可服务后端数是 1——这正好是「没有停机」的下限，也意味着容量只剩一半。规模越小，默认百分比越危险，应该显式设置绝对值。
2. **readiness probe 才是零停机的真正开关**。滚动更新只负责「看 readiness 决定何时把 Pod 加进 Endpoints」，没有它，Kubernetes 会在容器刚启动时就开始导流，滚动更新立刻变成滚动出错。
3. **滚动更新解决可用性，不解决兼容性**。原文列的四个注意点里，前两条（会话粘性、数据/API 双向兼容）都发生在「新旧同时服务」的窗口内，而这正是滚动更新无法回避的结构性代价。
4. **blue/green 只是改 selector**。Deployment、Service、测试 endpoint 全部复用同一套原语，切换动作是一次 Service 更新；这也意味着它天然支持秒级回滚，因为旧环境从未被拆掉。
5. **资源换确定性的取舍**。蓝绿环境要双份容量，闲置那套可以留作回滚点、热备，或缩容到零以省钱——这个选择权本身就是它相对滚动更新的优势。
6. **CI 是这套流程的粘合剂**。Jenkins Pipeline 把「检查当前活跃环境 → 部署到非活跃环境 → 验证 → 人工确认 → 切流 → 验证生产」串成可视化的阶段，其中 `input` 那一步把「要不要真的切」交回给人，这在 2018 年的发布实践里是很典型的折中。
