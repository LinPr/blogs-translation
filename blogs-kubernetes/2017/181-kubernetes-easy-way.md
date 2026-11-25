# Kubernetes 的简单玩法

> 原文标题：Kubernetes the Easy Way
> 原文链接：https://kubernetes.io/blog/2017/11/kubernetes-easy-way/
> 发布日期：2017-11-01
> 原文作者：Dan Garfield (Codefresh)

---

## 核心要点

- 给出一条从零到「代码提交即自动部署」的最短路径：GKE 起集群、Codefresh 管部署、`npm test` 当发布闸门，全程不碰证书和 etcd。
- 集群创建之后的所有步骤与云厂商无关，文中明确说「换任何 provider 都一样」，前提是集群已存在。
- 私有镜像要两步：先在 Codefresh 集成里存 registry token 生成 pull secret，再把 `r.cfcr.io/...` 镜像名填进服务配置。
- Codefresh 把 Deployment、Service、Ingress 打包成一个「Add Service」表单，但随时可以切到 YAML 看到并导出全部原始 manifest。
- 作者自己承认的边界：这套 demo 没配持久卷，数据库数据每次更新都会丢；兼容性只测到 Kubernetes 1.5 及以后。

## 导读

「Hard Way」教你怎么徒手装出一个集群，「Easy Way」教你怎么在五分钟内把代码跑起来——两者的目标读者完全不同。这篇是 Codefresh 作者写的托管平台实操，步骤细到点哪个按钮，因此今天看会有点过时（GKE 的界面早已改名换代），但它的结构仍然有效：先拿一个能跑的集群，再拿一个能构建镜像的地方，最后把「构建→测试→部署」串成流水线。真正值得读的是它对 namespaces、pull secret、Deployment 与 Service 关系的顺手解释——这些概念十年没变。

---

Kelsey Hightower 为 Kubernetes 写了一份非常有价值的指南，叫 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way)。对于想搞懂 Kubernetes 里里外外的人来说，那是一份极好的资料——但如果你想把 Kubernetes 调到「简单模式」呢？这正是我们和 Google Cloud 一起在做的事情。这篇指南会带你把集群跑起来，并且真正把代码部署到这个集群上运行起来。

这就是 Kubernetes 的简单玩法。

## 我们要完成什么

1. 搭建一个集群
2. 把应用部署到集群
3. 用滚动更新把部署自动化

## 前置条件

- 一个已容器化的应用
- 你也可以用[一个示例应用](https://github.com/containers101/demochat)。
- 一个 [Google Cloud 账号](https://cloud.google.com/?utm_source=kubernetes.io&utm_medium=codefresh-easy-mode)，或其它厂商提供的 Kubernetes 集群
- 集群创建之后的所有步骤，在所有厂商上完全一致。
- 一个 [Codefresh](https://codefresh.io/kubernetes-deploy/) 免费账号
- Codefresh 是一个处理 Kubernetes 部署配置与自动化的服务。

我们让 Codefresh 对开源项目免费，对私有项目每月免费提供 200 次构建，目的就是让采用 Kubernetes 这件事尽可能简单。你可以在任意多个集群上随意部署，次数不限。

## 搭建集群

1. 在 [cloud.google.com](https://cloud.google.com/?utm_source=kubernetes.io&utm_medium=codefresh-easy-mode) 创建账号并登录。

**注意：** 如果你用的是 Google Cloud 之外的集群，可以跳过这一步。

Google Container Engine 是 Google Cloud 的托管 Kubernetes 服务。在我们的测试中，它既强大又好用。

如果你是这个平台的新用户，走完这个流程后可以获得 500 美元额度。

2. 打开菜单，向下滚动到 **Container Engine**，然后选择 **Container Clusters**。

3. 点击 **Create cluster**。

第一步就完成了。按我的经验，创建一个集群通常用不到 5 分钟。

## 把应用部署到 Kubernetes

先[去 Codefresh 用 GitHub、Bitbucket 或 Gitlab 创建账号](https://codefresh.io/kubernetes-deploy/)。前面说过，Codefresh 对开源项目和较小的私有项目都免费。我们会用它生成把应用部署到 Kubernetes 所需的配置 YAML，然后部署应用，并把整个流程自动化成「每次提交代码就触发」。步骤如下：

1. 创建 Codefresh 账号
2. 连接 Google Cloud（或其它集群）
3. 添加集群
4. 部署静态镜像
5. 构建并部署镜像
6. 自动化整个流程

### 连接 Google Cloud

要连接 Google Container Engine 里的集群，进入 *Account Settings > Integrations > Kubernetes*，点击 **Authenticate**。这会提示你使用 Google 凭据登录。

登录之后，你的所有集群都会出现在 Codefresh 里。

### 添加集群

要添加集群，点击下拉箭头，然后点击 **add cluster**，选择项目和集群名。现在你就可以部署镜像了！

### 可选：使用其它集群

要连接非 GKE 的集群，我们需要往 Codefresh 里添加 token 和证书。进入 *Account Settings（左下角）> Integrations > Kubernetes > Configure > Add Provider > Custom Providers*。展开下拉菜单并点击 **Add Cluster**。

按提示生成所需信息，然后点击 Save。你的集群现在会出现在 Kubernetes 标签页下。

### 部署静态镜像到 Kubernetes

接下来是有意思的部分！Codefresh 提供了一份容易修改的样板，替你处理为应用配置 Kubernetes 的那些重活。

1. 点击 **Kubernetes** 标签页：这里会显示 namespace 列表。

可以把 namespace 理解成 Kubernetes 集群上有点像 VLAN 的东西。每个 namespace 里可以放所有需要互相通信的服务。眼下我们就先用默认 namespace（简单玩法嘛！）。

2. 点击 **Add Service** 并填写细节。

你可以用我前面提到的[示例应用](https://github.com/containers101/demochat)，它有一个 Node.js 前端和一个 MongoDB。

需要填写的信息如下：

**Cluster** - 这是我们之前添加的集群，应用会部署到那里。
**Namespace** - 我们用 default，你也可以创建并使用新的 namespace。namespace 是给某个应用相关的一组服务分组的离散单元。
**Service name** - 服务名字随便取。既然我们部署的是 Mongo，那就叫它 mongo 吧！
**Expose port** - 我们不需要把端口暴露到集群之外，所以先不勾这个框，但要指定一个端口供其它容器访问这个服务。Mongo 的默认端口是 `27017`。
**Image** - Mongo 是 Dockerhub 上的公开镜像，所以可以直接用名字和标签引用，即 `mongo:latest`。
**Internal Ports** - 这是 mongo 应用监听的端口，这里同样是 `27017`。

其它选项暂时可以忽略。

3. 向下滚动并点击 **Deploy**。

砰！你刚刚把这个镜像部署到 Kubernetes 上了。点击状态就能看到 service、deployment、replicas 和 pods 都已配置好并正在运行。如果你点击 Edit > Advanced，可以看到并编辑这个应用关联的所有原始 YAML 文件，也可以把它们复制出来放进自己的仓库，供任何集群使用。

### 构建并部署镜像

要让示例应用的其余部分跑起来，我们还需要构建并部署 Node.js 那部分。为此需要把仓库添加到 Codefresh。

1. 点击 *Repositories > Add Repository*，然后复制粘贴 [demochat 仓库地址](https://github.com/containers101/demochat)（或者用你自己的仓库）。

我们可以选择使用 Dockerfile，也可以在需要帮助创建 Dockerfile 时使用模板。这里 demochat 仓库已经有 Dockerfile，所以直接选它。连续点击接下来几个页面，直到镜像构建完成。

构建完成后，镜像会自动保存到 Codefresh 的 docker registry 里。你也可以[把其它 registry 添加到账号](https://docs.codefresh.io/v1.0/docs/docker-registry)并改用那个。

要部署这个镜像，我们需要：

- 一个 pull secret
- 镜像名和 registry
- 要使用的端口

### 创建 Pull Secret

pull secret 是一个令牌，Kubernetes 集群用它来访问私有 Docker registry。要创建它，我们需要生成令牌并保存到 Codefresh。

1. 点击 **User Settings**（左下角），生成一个新 token。
2. 把 token 复制到剪贴板。

3. 进入 *Account Settings > Integrations > Docker Registry > Add Registry*，选择 **Codefresh Registry**。粘贴 token 并输入用户名（输入区分大小写）。你的用户名必须与屏幕左下角显示的名字一致。
4. 测试并保存。

之后部署镜像时，我们就能创建这个 secret 了。

### 获取镜像名

1. 点击 **Images**，打开你刚构建的镜像。在 *Comment* 下你会看到以 r.cfcr.io 开头的镜像名。

2. 复制这个镜像名，后面要粘贴进去。

### 把私有镜像部署到 Kubernetes

现在可以部署我们构建好的镜像了。

1. 进入 Kubernetes 页面，像刚才对 mongo 做的那样，点击 Add Service 并填写页面。注意选择与之前部署 mongo 相同的 namespace。

现在把端口暴露出来，这样才能访问这个应用。这会分配一个 IP 地址并自动配置 ingress。

2. 点击 **Deploy**：应用会在几秒内跑起来！IP 地址的分配可能慢一些，取决于你的集群位置。

在这个视图里，你可以调整副本数、查看应用状态等等。

3. 点击 IP 地址查看正在运行的应用。

到这里，整个应用应该都跑起来了！没那么难吧？接下来把它自动化。

### 自动化部署到 Kubernetes

每次我们改动应用，都希望构建新镜像并部署到集群。自动构建我们已经配好了，现在来把部署也自动化：

1. 点击 **Repositories**（左上角）。
2. 点击 demochat 仓库对应的 pipeline（齿轮图标）。

3. 部署前跑一些测试是个好主意。在 *Build and Unit Test* 下，把 `npm test` 加为单元测试脚本。
4. 点击 **Deploy Script** 并选择 **Kubernetes (Beta)**。填入你已经部署过的服务信息。

你会看到两个选项：使用仓库里的 deployment 文件，或者使用你刚刚生成的那个 deployment 文件。

5. 点击 **Save**。

部署自动化就完成了！此后只要发生变更，镜像就会被构建、测试并部署。

{{< figure src="/images/posts/kubernetes/181-kubernetes-easy-way/01-cicd-pipeline.svg"
    caption="自动化之后的链路：代码提交触发构建，单元测试作为闸门，镜像推送到 registry 后再由 Deploy Script 滚动更新集群。" >}}

## 结论

我们希望每个团队——不只是大企业团队——都能轻松采用 Kubernetes，同时保留 Kubernetes 的全部能力与灵活性。在 Kubernetes 服务页面的任何位置，你都可以切换到 YAML，查看这次操作生成的所有 YAML 文件。你可以调整文件内容，也可以复制粘贴成本地文件等等。

这套流程给每个人一个扎实的起点。等你准备好了，就可以直接修改这些实体，精确指定你想要的配置。

我们很想听到你的反馈！请在 [Twitter](https://twitter.com/codefresh) 上告诉我们，或者[直接联系我们](https://codefresh.io/contact-us/)。

## 附录

**有没有视频带我走一遍？** [当然有](https://www.youtube.com/watch?v=oFwFuUxxFdI&list=PL8mgsmlx4BWV_j_L5oq-q8JdPnlJc3bUv)。

**能配合 Helm Charts 用吗？** 可以！我们目前正在一小批用户中试点 Helm Charts。想提前试用的话请联系我们。

**适用于任何 Kubernetes 集群吗？** 应该适用于任何 Kubernetes 集群，并已在 Kubernetes 1.5 及以后的版本上测试过。

**我能把 Codefresh 部署在自己的数据中心吗？** 当然，Codefresh 本身就是用 Helm Charts 构建在 Kubernetes 之上的。Codefresh 云版对开源免费，每月 200 次构建。Codefresh 本地版目前仅面向企业用户。

**每次更新数据库不就被清空了吗？** 是的，这个例子里我们跳过了创建持久卷。配置持久卷要多做一点工作，如果你需要，[随时联系我们](https://codefresh.io/contact-us/)，我们很乐意帮忙！

> 💡 **译注**：为什么一个「Add Service」按钮会让人困惑？因为 Kubernetes 里 deployment、service、ingress 是三个独立对象，各管一件事：Deployment 保证「有这么多个 Pod 在跑」，Service 给这组 Pod 一个稳定的虚拟 IP 和负载均衡，Ingress 才把集群外的流量按域名/路径导进来。托管平台的表单把三者打包成一次提交，方便是方便，但一旦出问题——比如 Pod 起来了却访问不到——你必须知道该去查哪一层。这也是作者反复强调「随时可以切到 YAML」的原因：抽象可以帮你起步，但排障时你仍然要回到对象本身。

---

## 总结

1. **「Easy Way」卖的不是技术，而是省掉的步骤**。证书、etcd、kubelet 配置全被托管服务吃掉，用户只剩下「建集群、填表单、点部署」三件事。
2. **托管平台的价值在于把多个 K8s 对象打包成一次操作**。Deployment + Service + Ingress 一起生成，代价是初学者的心智模型容易断层，所以能否随时查看原始 YAML 是这个模式的关键退路。
3. **pull secret 是私有镜像的第一道坎**。镜像在 `r.cfcr.io` 这类私有 registry 里时，集群必须先有凭据才能拉取；token 存在 CI 平台、由部署脚本生成 Secret，是当时的常见做法。
4. **这套流程能跑 demo，但离生产还差几块**：没有持久卷（数据随 Pod 重建丢失）、没有资源限制与健康检查、没有回滚策略，文中都未涉及。
5. **十年后回看仍有用的部分**：CI 流水线的形状没变——构建、测试闸门、推送、部署；变的只是按钮位置和工具名字（GKE 的 Container Engine 早已改名，Codefresh 的部署步骤也已重做）。
