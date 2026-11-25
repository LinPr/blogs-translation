# 把 Kubernetes 当作云服务供给器：用自定义资源定义部署一个应用

> 原文标题：Kubernetes as a Cloud Services Provisioner: Deploying an App with Custom Resource Definitions
> 原文链接：https://www.cncf.io/blog/2021/02/04/kubernetes-as-a-cloud-services-provisioner-deploying-an-app-with-custom-resource-definitions/
> 发布日期：2021-02-04
> 原文作者：Brad Campbell

---

## 核心要点

- 这篇文章用一个 React 写的 to-do 单页应用做示范：它把每次条目状态变化发布到 AWS SNS topic，从而把「应用依赖一个云服务」这个场景做真实。
- 核心手法是 Crossplane 的 AWS CRD：直接 `kubectl apply -f 06_sns.yml` 就能创建真实的 SNS topic，topic 的 ARN 以 **annotation** 形式回写到 Kubernetes 资源上。
- 整个部署被拆成 10 个编号脚本，从 namespace、PV/PVC、安装 Crossplane、应用凭证 Secret、创建 SNS topic、注入 ARN 到 Deployment、创建 Service，直到 `kubectl port-forward` 访问，用 minikube 全程本地复现。
- 代价有两条必须提前接受：集群需要**更宽的 IAM 权限**（因为是集群自己去创建云资源），以及**成本优化变难**（共享服务会变少）。
- 收益是应用与其专属平台服务的生命周期被绑在一起，部署因此更少依赖环境上下文、在环境之间更可移植。
- 作者也点明了当时的时间点：AWS 自己在做一套管理资源的 CRD，但截至写作时仍处于 developer preview。

## 导读

这篇文章回答一个很具体的问题：如果应用需要一个云服务（这里是 SNS topic），能不能不引入 Terraform 这类第二套工具，而用 Kubernetes 自己的声明式方式一次搞定？作者的答案是能——用 Crossplane 提供的 AWS CRD，把 SNS topic 写成一份 YAML，它的 ARN 会自动回注到 Deployment 里。读完之后你能拿到一条完整的可复现路径（10 个脚本 + minikube），以及一份诚实的取舍清单：集群 IAM 权限要放宽、共享服务会减少、成本优化更难。如果这三条你不能接受，这篇文章的价值就在于让你早点放弃这条路，而不是部署到一半才发现。

---

**这是作者上一篇「把 Kubernetes 当作云服务供给器」文章的续篇，Brad Campbell 在文中演示如何用自定义资源定义部署一个简单的 to-do 应用。**

在[上一篇文章](https://www.cloudreach.com/en/technical-blog/what-custom-resource-definitions/)里，我们只触及了自定义资源定义（Custom Resource Definition，CRD）的表面——它是什么，以及在 Kubernetes 生态里承担什么作用。这一篇里，我们会用 [Crossplane](https://crossplane.io/) 为 AWS 资源提供的 CRD，直接通过 Kubernetes 部署一个简单的 to-do 应用及其云资源。

## 用自定义资源定义部署应用

### 背景

应用本身脱胎于 Docker 的 [「Docker 101 Tutorial」](https://github.com/dockersamples/101-tutorial)。它是一个用 React 写的小型 to-do 列表 SPA。事实上，它基本上就是同一个应用，只做了一处改动：在[我这个版本](https://github.com/geekmuse/docker-101-todo-app)里，我引入了[用 AWS SNS 把单个条目的状态变化发布](https://github.com/geekmuse/docker-101-todo-app/commit/78c202679411a9153bcd49de666eb59a7cf5c30a#diff-a172cedcae47474b615c54d510a5d84a8dea3032e958587430b413538be3f333)到一个（或多个）topic 的做法。这种架构下集成可能性很多（比如你可以把事件送到 Lambda 函数做额外处理），而我只是把自己的手机号订阅到这个 topic，于是每个条目每次状态变化（新增、标记完成、标记未完成、删除）我都会收到一条短信。

它除了「一个接入了云厂商托管服务的应用」之外没有别的意义，纯粹是为了演示 CRD；不过我确实在考虑让我大儿子（今年显然是因为那个原因在家上学）用这个带 SNS 集成的 to-do 应用，这样他一完成作业我就能收到实时通知。

### 容器化

在我的 repo 里，我写了一个[专门用于管理容器镜像生命周期的 Makefile](https://github.com/geekmuse/docker-101-todo-app/blob/master/Docker.makefile)——欢迎去看。不过最重的活我已经干完了：带全部修改的应用已经打包并推送到 [Dockerhub](https://hub.docker.com/r/geekmuse/101-todo)，因此在集群里消费它会相当容易。

### 编排

在 Kubernetes 以及自定义资源定义这类强大概念出现之前（也许是在自建 Docker 的场景里，或者用 ECS 这类服务），范式会是用 Terraform（或类似工具）先把云服务准备好，再把 SNS topic 的 ARN 送到容器里，比如在 task definition 上把它设成环境变量。但在这个例子中，我们让 Kubernetes 通过 Crossplane 的 SNS Topic AWS CRD 来替我们编排这件事。不过要注意，这种做法是有取舍的。虽然完全主观，我还是把每一条归为这种做法的优点或缺点。

**优点**

- 编排第三方服务不再需要额外的工具。也就是说，在一个纯自助模型里，开发者只是在服务定义旁边多写一点 YAML 来获取所需的云服务，而不是用 YAML 定义（应用）服务、用 Terraform 获取（平台）服务、再写点代码把 ARN 或其他服务标识送回集群，等等。
- 应用专属平台服务的生命周期，与应用及其绑定的环境结合得更紧密。
- 由于上一条，应用部署对具体环境上下文的依赖变少，在环境之间更可移植。

**缺点**

- 从 IAM 角度看，Kubernetes 集群需要更宽的权限范围，才能管理厂商提供的服务。因为资源是集群自己创建的，集群就必须拥有相应权限。
- 成本优化会变得困难得多，因为这种部署模型很可能导致整个云资产中使用的共享服务变少。

下图示意这个例子里「一份 YAML 到真实云资源、再回到 Pod」的闭环：

{{< figure src="/images/posts/cncf/106-kubernetes-as-a-cloud-services-provisioner-deploying-an-app-with-custom-resource-definitions/01-crd-provisioning.svg"
    caption="kubectl apply 一份 SNSTopic CR，Crossplane 调和出真实 AWS topic，再把 ARN 以 annotation 回注到 Deployment 的环境变量里。" >}}

> 💡 **译注**：为什么 ARN 非要用 annotation 往回走一趟，而不是让 Crossplane 直接改 Deployment？这是 Kubernetes 控制器的职责边界决定的——每个控制器只写自己拥有的对象。Crossplane 拥有那个 `SNSTopic` 资源，它就只往这个对象上写 `status`/annotation；Deployment 属于用户，由用户（或 Helm、或这里的 `07_deployment_subst.sh`）去读 ARN 再渲染。如果让 Crossplane 直接改你的 Deployment，任何一次 `kubectl apply` 都会和它互相覆盖，声明式就退化成「谁最后写谁赢」。这也是为什么这套脚本里必须有一个 `subst` 步骤——它是把「资源已就绪」这个事实转换成一个新 Deployment 规格的桥。

## 部署应用

现在你理解了用 CRD 管理云资源的潜在好处，我们来实际部署一下这个应用。我在应用仓库里放了一系列脚本，帮我们完成部署。和之前一样，这篇贴子全程使用 minikube。所有脚本都在 `k8s_deploy/sns` 目录下。`minikube start` 之后所有东西都在本地跑起来，我们接着走一遍部署过程。

### 创建 Namespace

namespace 是一种组织性构造，用来把我们的资源放在一起。创建它：

```
$ ./01_namespace.sh
namespace/101-todo created
```

### 创建持久卷（PV）

默认情况下，todo 应用使用 SQLite 存储数据（它也提供 MySQL，但这里我们坚持用 SQLite）。我们创建一个 PersistentVolume 资源来存放数据库：

```
$ kubectl apply -f 02_pv.yml
persistentvolume/todos-db created
```

### 创建持久卷申领（PVC）

为了使用上一步创建的 PV，我们需要创建一个 claim：

```
$ kubectl apply -f 03_pvc.yml
persistentvolumeclaim/todos-db-pvc created
```

### 安装 Crossplane

Crossplane 既有集群内的组件，也有一些集群外的组件（比如一个 kubectl 插件）需要安装。安装 Crossplane 还需要 AWS 凭证，这些凭证会以 Kubernetes Secret 的形式存放在集群里。这一步提供的凭证需要具备创建、更新、删除**任意**你想用 Crossplane 管理的 AWS 资源的能力。在这个例子里，我提供的凭证存在本地 credentials 文件的 `brad-pers-infrabook` 条目下：

```
$ ./04_install_crossplane.sh brad-pers-infrabook
+ kubectl create ns crossplane-system
namespace/crossplane-system created
... [additional output] ...
```

这会安装所有 Crossplane 组件，并用所需的凭证配置 Crossplane，使其能在对应账号中供给资源。

### 配置应用凭证 Secret

我们的应用要向 SNS topic 发布消息。这同样依赖 IAM 凭证。首先，把示例文件复制成新文件：

```
$ cp 05_secret.example.yml 05_secret.yml
```

准备好一组合适的凭证填进 `05_secret.yml`，然后应用这份配置：

```
$ kubectl apply -f 05_secret.yml
secret/aws-creds created
```

### 创建 SNS Topic

接下来是有意思的部分。用 kubectl 和一份配置文件，我们创建应用当作消息总线使用的 SNS topic：

```
$ kubectl apply -f 06_sns.yml
snstopic.notification.aws.crossplane.io/101-todo-app created
```

现在在我的账号里，我能看到这个 topic 了。

### 部署应用

topic 的 ARN 以 annotation 的形式出现在该资源上。`07_deployment_subst.sh` 脚本用 kubectl describe 这个资源、取出该 annotation，再把它注入 Deployment 的模板文件（`08_deployment.tpl.yml`），生成随后被应用的 Deployment 配置文件（`08_deployment.yml`）。整个过程只是运行 07 这个脚本：

```
$ ./07_deployment_subst.sh
deployment.apps/101-todo-deployment created
```

最后，为这个 Deployment 创建 Service：

```
$ kubectl apply -f 09_service.yml
service/todo-svc created
```

### 访问应用

Service 创建好了，我们来访问它。最后一件事是运行 `10_access_service.sh`，它会为运行 minikube 节点的那台 VM 建一条隧道，从本地即可访问：

```
$ ./10_access_service.sh
🏃  Starting tunnel for service todo-svc.
|-----------|----------|-------------|------------------------|
| NAMESPACE |   NAME   | TARGET PORT |          URL           |
|-----------|----------|-------------|------------------------|
| 101-todo  | todo-svc |             | http://127.0.0.1:61933 |
|-----------|----------|-------------|------------------------|
http://127.0.0.1:61933
```

```
❗  Because you are using a Docker driver on darwin, the terminal needs to be open to run it.
```

然后，应用就在这里了！

与此同时，我已经把自己的手机号订阅到这个 SNS topic，所以有新事件时我会收到通知。

### 添加一个条目

加一条消息，就能看到它出现在 UI 里。

然后消息也来了！

应用里也有在条目被标记完成、标记未完成、被删除时发送通知的代码。本文所述的配置中，我依赖的是「多个功能共用一个默认通知 topic」这一能力。不过如果你愿意，也可以为新增、删除、更新分别配置独立的 topic：如果你打算试一试，去 `app/src/routes` 目录下的文件里看需要设置哪些环境变量（注意：你还需要修改 deployment 模板里的 Pod spec 以容纳新变量，并且在 06 和 07 两个文件里把新 topic 也算进去）。

## 收尾

总结一下：我们安装了 Crossplane，把它配置到我们的 AWS 账号，然后用标准的 Kubernetes 部署流程部署了一个应用及其 AWS 依赖。虽然应用里那个 SNS topic 的用例有点（为了举例而）牵强，但我希望它让你看清了「把 Kubernetes 上运行的应用所需的云依赖，和你的部署工具捆绑在一起」有哪些可能性。

下图把这条路线与「Terraform 先行、再注入 ARN」的传统路线并排放：

{{< figure src="/images/posts/cncf/106-kubernetes-as-a-cloud-services-provisioner-deploying-an-app-with-custom-resource-definitions/02-tradeoffs.svg"
    caption="两条路线的取舍：CRD 纳管把控制面收进集群，代价是 IAM 权限放宽与共享服务减少。" >}}

还值得一提的是，AWS 正在推出他们自己的一套管理资源的 CRD，但截至本文写作时，它们仍处于 developer preview。

我这堆拼凑起来的 shell 脚本和 YAML 文件算不上最优雅，但我希望它把流程讲清楚了一点。如果你想要更优雅的东西，我建议试试 Helm。

说到 Helm，敬请期待——我们很快就会来看怎么创建 Helm chart！

## 总结

- **这个模式解决的是「第二套工具」问题**：Terraform 管平台服务、YAML 管应用服务、再加一段胶水代码传 ARN，是三处分散的真相；Crossplane CRD 把三者收进同一次 `kubectl apply`，代价是把云凭证交给了集群。
- **IAM 是真正的决策点，不是细节**：`04_install_crossplane.sh` 用的凭证要能创建、更新、删除**任意**要纳管的 AWS 资源。这一条决定了这条路只适合「平台团队愿意把云账号权限下放给集群」的组织。
- **ARN 的回注必须由你来做**：Crossplane 只把 ARN 写在 `SNSTopic` 的 annotation 上，`07_deployment_subst.sh` 负责把它渲染进 Deployment。少这一步，Pod 里就没有 topic ARN，应用启动后会发现消息发不出去。
- **成本模型会变**：作者把「共享服务变少、成本优化变难」列为缺点，因为每个应用都自带一份专属云资源，原本可以复用的集中式 topic/队列被拆散了。
- **容易踩的坑**：这套脚本是有顺序的 10 个文件，PV/PVC 要先于 Deployment，topic 要先于 `07_deployment_subst.sh`；跳过或乱序都会得到「Secret 不存在」「annotation 为空」这类没有提示性的报错。生产环境里这种顺序依赖应该交给 Helm hook 或 Crossplane 的 `composition` 来表达，而不是靠脚本编号。
- **边界**：作者自己说这个 SNS 用例是为了举例而牵强，且 AWS 官方 CRD 当时还在 developer preview。把它当作「CRD 能纳管云资源」的可行性验证，而不是生产部署模板。
