# 提升系统韧性：把 LitmusChaos 接进 Backstage

> 原文标题：Elevating system resilience: leveraging LitmusChaos and Backstage integration
> 原文链接：https://www.cncf.io/blog/2024/04/01/elevating-system-resilience-leveraging-litmuschaos-and-backstage-integration/
> 发布日期：2024-04-01
> 原文作者：Namkyu Park

---

## 核心要点

- 用 minikube + GoogleCloudPlatform/microservices-demo（Online Boutique）搭一套本地靶场，再用 Helm 装 LitmusChaos（`helm install chaos litmuschaos/litmus`），为 `cartservice` 做「删 Pod 后能否自愈」的实验。
- LitmusChaos 的 Probe 是实验里的「断言」：本例用 Command Probe 执行 `kubectl get pods -n default | grep cartservice | grep Running | wc -l`，比较条件为 `> 0`，用来判定自愈是否发生。
- `cartservice` 的 Deployment 默认没有 label，必须先 `kubectl label deployment cartservice app=cartservice`，否则基于 label 选择 target 的 pod-delete 实验选不中目标。
- Backstage 通过 `backstage-plugin-litmus` 集成 LitmusChaos：`app-config.yaml` 里加 `/litmus` 代理与 `baseUrl`/`apiToken`，实体上加 `litmuschaos.io/project-id` 注解，前端用 `EntityLitmusCard` 与 `EntityLitmusContent` 渲染。
- 接好之后，Backstage 的 Litmus 页签里可以直接点「Run Experiment」重跑既有实验，把混沌实验的触发点从运维脚本挪到了开发者门户。
- 集成把「注入 → 观察 → 分析」收进了一个界面，但实验编排、Probe 定义、故障库仍然在 LitmusChaos 侧，Backstage 只是入口不是引擎。

## 导读

这是一篇手把手的集成教程：先用 minikube 起集群、装 Google 的 Online Boutique 微服务演示应用，再装 LitmusChaos，然后设计一个「删掉 `cartservice` 的 Pod，看它能不能自己回来」的实验，最后把整个 LitmusChaos 面板嵌进 Backstage 的实体页。它的价值不在于教会你混沌工程的原理，而在于把两个 CNCF 项目的接缝摊开：Probe 是实验成败的判据，label 是目标选择的前提，portal 的 API Token 与 project-id 是 Backstage 侧需要的两样东西。照着做完，你会得到一条「开发者门户里点一下就跑混沌实验」的链路。

---

*本文分步讲解如何用 LitmusChaos 注入混沌，并用 Backstage 管理它。*

## 目录

- 混沌工程、LitmusChaos 与 Backstage
- 前置条件
- 演示环境的组成
- 搭建演示环境
- 用 LitmusChaos 注入混沌
- 在 Backstage 中管理 LitmusChaos
- 小结

## 混沌工程、LitmusChaos 与 Backstage

随着 Kubernetes 等云原生技术越来越复杂，一个应用包含的组件也越来越多。你的系统有韧性吗？比如某个容器因为 OOM 挂掉，它会被自动重建并重新就绪吗？[混沌工程](https://principlesofchaos.org/)是一门在系统上做实验的学科，目的是建立对系统抵御生产环境动荡能力的信心。而 [LitmusChaos](https://docs.litmuschaos.io/docs/introduction/what-is-litmus)（CNCF 孵化项目）是一个支持跨云的云原生混沌工程框架，你可以用它在不同的基础设施层级注入混沌。

[Backstage](https://backstage.io/) 是一个用于构建开发者门户的开放平台，也是最受欢迎的 CNCF 项目之一。它让开发者可以在一个入口里管理云原生应用的大量服务和代码。

LitmusChaos 可以通过 [backstage-plugin](https://github.com/litmuschaos/backstage-plugin) 与 Backstage 集成。本教程会用 minikube 搭一个本地 Kubernetes 集群，安装演示应用和 LitmusChaos；然后用 LitmusChaos 跑一个混沌实验，并在 Backstage 中方便地查看 LitmusChaos 里的内容。

> 💡 **译注**：为什么混沌实验非要配 Probe？只注入故障、不定义判据，你得到的只是一次「删了 Pod」的操作记录，无法回答「系统是否按预期恢复了」。Probe 把「恢复」这件事从人的主观判断变成了可求值的断言（这里是「运行中的 cartservice Pod 数量 > 0」），实验才有通过/失败可言，也才能进 CI 或定时调度。

## 前置条件

- [Docker](https://docs.docker.com/engine/install/)、[minikube](https://minikube.sigs.k8s.io/docs/start/)（如果你用自己的 k8s 集群，可以跳过 minikube）
- [LitmusChaos 前置条件](https://docs.litmuschaos.io/docs/getting-started/installation/#prerequisites)
- [Backstage 前置条件](https://backstage.io/docs/getting-started/#prerequisites)

## 演示环境的组成

幸运的是，我们不必自己写 k8s 服务。[microservice-demo](https://github.com/GoogleCloudPlatform/microservices-demo) 就是一个很好的微服务示例，下面的架构图展示了我们要搭建的演示环境：minikube 内跑 Online Boutique 的各个微服务，LitmusChaos 以独立命名空间部署，通过 NodePort 暴露 Chaos Center，再由 Chaos Infrastructure（Agent）在目标命名空间里执行故障注入。

{{< figure src="/images/posts/cncf/785-elevating-system-resilience-leveraging-litmuschaos-and-backstage-integration/01-demo-env.svg"
    caption="演示环境拓扑：minikube 里同时跑 Online Boutique（default 命名空间）与 LitmusChaos（litmus 命名空间），Chaos Center 通过 NodePort 暴露，Chaos Infrastructure 落地到目标命名空间后执行 pod-delete。" >}}

## 搭建演示环境

先装一个本地 k8s 集群和演示应用，然后安装 LitmusChaos。

### minikube（本地 k8s 集群）

本教程使用本地 k8s 集群 minikube。如果还没装 minikube，请参考[这份指南](https://minikube.sigs.k8s.io/docs/start/)。`minikube start` 执行完成后，就可以用 `kubectl` 访问本地集群了。

### Online Boutique（microservices-demo）

安装 microservices-demo 更简单，执行下面的命令即可。更详细的说明见[这里](https://github.com/GoogleCloudPlatform/microservices-demo)。

```
// clone the repo
git clone https://github.com/GoogleCloudPlatform/microservices-demo
cd microservices-demo/
// move dir
cd microservices-demo/
// install using a manifest file
kubectl apply -f ./release/kubernetes-manifests.yaml
```

我们需要用[下面这条命令](https://minikube.sigs.k8s.io/docs/commands/service/)生成的 URL 访问演示应用。

```
minikube service frontend-external --url
```

现在可以通过 `http://<generated_url>` 访问该服务了。

### LitmusChaos

打开一个新的 shell，安装 LitmusChaos。

```
// Add LitmusChaos Helm repo
helm repo add litmuschaos https://litmuschaos.github.io/litmus-helm/
// Create the namespace
kubectl create ns litmus
// Install the chart
helm install chaos litmuschaos/litmus --namespace=litmus --set portal.frontend.service.type=NodePort
```

和前面一样，我们需要一个 URL 来访问 LitmusChaos 的前端（Chaos Center）。

```
minikube service chaos-litmus-frontend-service -n litmus --url
```

用 `admin / litmus` 登录。

第一次登录 LitmusChaos 时，会弹出一个窗口让你启用 chaos infrastructure。

走完创建环境的全部步骤后，你就能看到 chaos infrastructure 已连接，如下所示。

![Litmus 中已连接的 [minikube] Chaos Infrastructure](https://www.cncf.io/wp-content/uploads/2024/04/https___dev-to-uploads.s3.amazonaws.com_uploads_articles_d2l0mup1w0h0sm48w3tu.png)

如果你对 LitmusChaos 的架构感兴趣，可以看[这份文档](https://docs.litmuschaos.io/docs/architecture/architecture-summary)。

## 用 LitmusChaos 注入混沌

准备工作做完了，可以开始做混沌工程了。先讨论一个场景：假设你是某个在线精品店的负责人，想跑一个实验，看看把 `cartservice` 组件的 Pod 删掉之后它能不能恢复。先确认 Pod 是否存在，用这条命令：`kubectl get pods -n default | grep cartservice | grep Running | wc -l`。

LitmusChaos 支持多种类型的 Probe，更多内容见[这里](https://docs.litmuschaos.io/docs/concepts/probes)，也可以看这个[教程视频](https://youtu.be/_nvpNdvqfvk?feature=shared)。

### 配置 Probe

你可以在 `Resilience Probes` 标签页里新建 Probe。本教程创建一个 `Command Probe`，按下述内容填写。

```
// Command
kubectl get pods -n default | grep cartservice | grep Running | wc -l
// Type
Int
// Comparison Criteria
>
// Value
0
```

另外，因为 `cartservice` 这个 Deployment 没有 label，我们按下面的方式补上：

```
kubectl label deployment cartservice app=cartservice
```

### 注入混沌

接下来只需要创建一个混沌实验。如前所述，我们要删掉 `cartservice` 的 Pod，并检查它是否会被重建。详细的教程见[这里](https://docs.litmuschaos.io/docs/user-guides/schedule-experiment)。

有几个要点值得单独强调。

第一，实验里选择 `pod-delete` 这个混沌故障。

第二，按下面的方式提供目标应用的信息。

第三，使用我们前面创建的 Probe。

下图是一次混沌实验的闭环：实验按调度把故障打到目标应用，Probe 在故障窗口内反复求值，最终由实验结果判定系统是否具备韧性。

{{< figure src="/images/posts/cncf/785-elevating-system-resilience-leveraging-litmuschaos-and-backstage-integration/02-chaos-loop.svg"
    caption="一次混沌实验的闭环：定义实验 → 注入 pod-delete → Probe 按间隔执行断言 → 输出实验结论；Probe 未通过时说明系统未按预期自愈，需要回到目标应用的编排与控制器配置找原因。" >}}

当混沌实验配置好并运行起来，混沌就被注入到目标应用，而 Probe 会检查应用是否具备韧性。如果通过了，恭喜你，你已经掌握了混沌工程 🎉。

## 在 Backstage 中管理 LitmusChaos

你可以按照[入门指南](https://backstage.io/docs/getting-started/#create-your-backstage-app)创建 Backstage 应用，并用 `yarn dev` 跑起来。

### Backstage 的 LitmusChaos 插件

现在给 Backstage 加上 LitmusChaos 插件。

- 在 `./packages/app` 项目里添加插件。

```
yarn add backstage-plugin-litmus
```

- 通过 LitmusChaos UI 获取 API Token
  1. 点击侧边栏的 "SETTINGS"。
  2. 在 'API Tokens' 区域点击 "+ New Token" 按钮。
  3. 填写信息并点击 "Confirm"。
  4. 在 "VALUE" 列获取 token。
- 在根目录的 `app-config.yaml` 中加入 litmus 代理与信息，如下所示

```
   proxy:
     '/litmus':
       target: 'your-own-litmus-ui-url'
       changeOrigin: true
       headers:
         Authorization: 'Bearer ${LITMUS_AUTH_TOKEN}'
   litmus:
     baseUrl: 'your-own-litmus-ui-url'
     apiToken: ${LITMUS_AUTH_TOKEN}
```

- 把 auth key 加到环境变量里

```
   export LITMUS_AUTH_TOKEN="your-own-token"
```

- 获取 project ID：在门户的 URL 中 `/project/` 之后的片段就是，直接复制。
- 在 `./examples/entities.yaml` 中追加一个新组件

```
# ...
---
apiVersion: backstage.io/v1alpha1
kind: Component
metadata:
  name: backstage-litmus-demo
  description: An example of a Backstage application.
  ## append here
  annotations:
    litmuschaos.io/project-id: your-own-project-id
  ## 
spec:
  type: service
  owner: john@example.com
  lifecycle: experimental
```

- 要启用前端，需要编辑 `./packages/app/src/components/catalog/EntityPage.tsx`

```
   // packages/app/src/components/catalog/EntityPage.tsx
   import { isLitmusAvailable, EntityLitmusCard, EntityLitmusContent } from 'backstage-plugin-litmus'
   // ...
   const overviewContent = (
     <Grid container spacing={6} alignItems="stretch">
       // ...
       <EntitySwitch>
         <EntitySwitch.Case if={isLitmusAvailable}>
           <Grid item md={4} xs={12}>
             <EntityLitmusCard />
           </Grid>
         </EntitySwitch.Case>
       </EntitySwitch>
       // ...
     </Grid>
   )
   // ...
   const serviceEntityPage = (
     <EntityLayout>
       // ...
       <EntityLayout.Route path="/litmus" title="Litmus">
         <EntityLitmusContent />
       </EntityLayout.Route>
       // ...
     </EntityLayout>
   )
```

再跑一次 `yarn dev`，现在你可以在 Backstage 这一个地方管理 LitmusChaos 的一切了。[Overview 标签页](https://docs.litmuschaos.io/docs/integrations/backstage#entitylitmuscard)提供了 LitmusChaos 中一些重要指标的概览视图。

[LitmusChaos 标签页](https://docs.litmuschaos.io/docs/integrations/backstage#entitylitmuscontent)则把 LitmusChaos 的所有信息集中在一页里，包括混沌实验、chaos infrastructure 等等。

我想强调的是，我们还可以重跑一个已有的混沌实验，只需点击 'Run Experiment' 按钮 🚀。

下图是集成后的数据通路：Backstage 前端通过 `app-config.yaml` 里声明的 `/litmus` 代理把请求转发给 LitmusChaos Portal，代理层负责注入 `Authorization: Bearer` 头，Portal 再用实体注解上的 project-id 定位到对应的 Litmus 项目。

{{< figure src="/images/posts/cncf/785-elevating-system-resilience-leveraging-litmuschaos-and-backstage-integration/03-backstage-proxy.svg"
    caption="Backstage 与 LitmusChaos 的接缝：浏览器只访问 Backstage 的同源地址，`/litmus` 代理补上 Token 后转发到 Litmus Portal；Token 与 project-id 是这套集成仅有的两个凭据。" >}}

## 小结

本教程探索了如何利用 LitmusChaos 与 Backstage 的集成，在 Kubernetes 环境中注入混沌并有效管理它。

LitmusChaos 与 Backstage 的整合提供了一个统一平台，可以管理混沌工程的方方面面，从注入混沌到监控影响、分析结果。

如果你对 LitmusChaos 感兴趣，欢迎加入社区！你可以在 [GitHub](https://github.com/litmuschaos/litmus) 和 [Slack](https://kubernetes.slack.com/?redir=%2Farchives%2FCNXNB0ZTN) 上加入 LitmusChaos 社区。

感谢阅读 🙏

---

## 总结

- **Probe 是这个教程里真正的技术含量**：`pod-delete` 只是动作，`> 0` 的断言才定义了「韧性」在这次实验里的含义。写混沌实验前先想清楚断言，比选故障类型更重要。
- **label 是选择目标的前提**：示例里 `cartservice` 没有 label，必须先补一个，否则基于 selector 的故障注入要么选空、要么误伤。这在真实集群里是高频踩坑点。
- **两个凭据撑起整个集成**：Litmus Portal 的 API Token（走 `Authorization: Bearer`）与 project-id（实体注解），前者放在环境变量 `LITMUS_AUTH_TOKEN` 里由代理注入，后者决定 Backstage 读到哪个项目的实验。
- **职责边界要看清**：Backstage 提供的是「入口与概览」，实验编排、故障库、报告生成仍然在 LitmusChaos 侧。指望在 Backstage 里设计实验会失望，但用它做「一键重跑 + 一眼看结果」很合适。
- **这套流程的生产化前提**：原文用的 minikube + NodePort + 默认 `admin/litmus` 凭据只适合本地演练。上生产要换掉默认口令、用 Ingress 加鉴权、明确 chaos infrastructure 的 ServiceAccount 权限边界，否则等于给集群开了一个能删 Pod 的后门。
