# Helm Charts：让 Kubernetes 上常见应用的打包与部署变简单

> 原文标题：Helm Charts: making it simple to package and deploy common applications on Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/10/helm-charts-making-it-simple-to-package-and-deploy-apps-on-kubernetes/
> 发布日期：2016-10-10
> 原文作者：Vic Iglesias（Google）

---

## 核心要点

- 问题不是「又一个应用仓库」，而是「同一类应用散落在 examples、contrib、Helm Charts、Bitnami Charts 四处，安装流程各不相同」；SIG Apps 在 Kubernetes 1.4 周期把 Kubernetes Charts 仓库定为这类应用的正典归宿。
- 定位类比明确：**Helm 是包管理器**（相当于 yum / apt），**Chart 是包**（相当于 deb / rpm）。
- 仓库分两层：`stable/` 存放满足最低要求的 chart（文档齐全、只使用 Beta 或更高等级的 Kubernetes 资源），`incubator/` 存放尚未达标的 chart，晋升到 stable 后会自动推送到默认仓库。
- `values.yaml` 是 chart 作者与用户之间的「API」：作者暴露参数，用户只改参数就能定制部署，而不必 fork 模板。
- 附带 `NOTES.txt`，安装完成后立刻向用户提示「下一步怎么连上这个应用」；需要持久化的 chart 则普遍用 dynamic volume provisioning 抽掉底层存储细节，使同一份配置能跑在不同 Kubernetes 安装上。
- 首发 stable 列表含 Drupal、Jenkins、MariaDB、MySQL、Redmine、Wordpress；incubator 含 Consul、Elasticsearch、etcd、Grafana、MongoDB、Patroni、Prometheus、Spark、ZooKeeper。

## 导读

这篇文章讲的是 Kubernetes 早期一个很具体的基础设施缺口：应用能跑，但「怎么装」没有统一答案——文档散落四处，安装步骤各不相同，用户每次都像在读一份新说明书。作者的解法不是再建一个仓库，而是把已有的 Kubernetes Charts 仓库推成规范位置，并用 Helm 的 chart 机制把「模板 + 参数 + 说明」打包成一个可复用的单元。文章先给出包管理器与包的类比，再说明 `stable`／`incubator` 两层的准入与晋升规则，然后分别给出 chart 开发者和 chart 使用者各自的操作流程（含 `helm search`、`helm install` 与安装后的 NOTES 输出）。读完你能理解「作者写 values.yaml 当 API、用户只改参数」这条分界线，也能判断一个应用该进 `incubator` 还是够格进 `stable`。

---

有成千上万的人和公司在为部署到 Kubernetes 打包自己的应用。这通常包括编写若干 Kubernetes 资源定义来配置应用的运行时，以及定义用户和其他应用与该应用通信所依赖的机制。有些非常常见的应用，用户经常寻求部署指引，比如数据库、CI 工具和内容管理系统。这类应用通常不是由最终用户开发和迭代的对象，而是把配置定制到适配某个具体用例。一旦应用部署完成，用户就可以把它接入自己已有的系统，或利用它的功能解决自己的痛点。

关于这些应用应当如何配置的最佳实践，用户可以查阅许多可用资源，例如：Kubernetes 仓库里的 [examples 目录](https://github.com/kubernetes/kubernetes/tree/master/examples)、Kubernetes [contrib 仓库](https://github.com/kubernetes/contrib)、[Helm Charts 仓库](https://github.com/helm/charts)以及 [Bitnami Charts 仓库](https://github.com/bitnami/charts)。这些不同位置确实提供了指引，但往往并不成体系、也不一致，用户无法在不同应用之间复用相似的安装流程。

那么，当一个东西能出现的地方太多时，你该怎么办？

![xkcd: Standards](https://lh5.googleusercontent.com/l6CowJsfGRoH2wgWHlxtId4Foil2Fcs7AZ0NbOT7jGrXliESRSc6jNH8bdMmfpU-_gDRqy9UDSYCj7WaSKF1ZLK1a7t2qNo5JaIOglozee2SDIPteuOZ6aHzNMyBBJXukBv0zF9x)

[xkcd: Standards](https://xkcd.com/927/)

在这个场景里，我们并不是要再造「又一个放应用的地方」，而是把已经存在的那个提升为正典位置。作为 Special Interest Group Apps（[SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps)）为 [Kubernetes 1.4 发布](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/)所做工作的一部分，我们开始为这些可部署到 Kubernetes 的应用提供一个「家」：持续发布文档齐全、对用户友好的包。这些包以 Helm [**Chart**](https://github.com/kubernetes/helm/blob/master/docs/charts.md) 的形式创建，可以用 Helm 工具安装。**[Helm](https://github.com/kubernetes/helm)** 让用户能轻松把自己的 Kubernetes manifest 模板化，并提供一组配置参数供用户定制部署。

**Helm 是包管理器**（类比 yum 和 apt），**Chart 是包**（类比 deb 和 rpm）。这些 Chart 的家是 [Kubernetes Charts 仓库](https://github.com/kubernetes/charts)，它为 pull request 提供持续集成，并自动发布 master 分支中的 Chart。

Chart 主要存放在两个目录下。[stable 目录](https://github.com/kubernetes/charts/tree/master/stable)托管那些满足最低要求的应用，例如文档齐备、且只包含 Beta 或更高等级的 Kubernetes 资源。[incubator 目录](https://github.com/kubernetes/charts/tree/master/incubator)则为 chart 提供一个提交并反复打磨的场所，直到它们准备好晋升到 stable——届时它们会被自动推送到默认仓库。关于仓库结构以及进入 stable 的具体要求，请参阅 [README 中的这一节](https://github.com/kubernetes/charts#repository-structure)。

以下应用现已可用：

| Stable 仓库 | Incubating 仓库 |
| --- | --- |
| [Drupal](https://github.com/kubernetes/charts/tree/master/stable/drupal) | [Consul](https://github.com/kubernetes/charts/tree/master/incubator/consul) |
| [Jenkins](https://github.com/kubernetes/charts/tree/master/stable/jenkins) | [Elasticsearch](https://github.com/kubernetes/charts/tree/master/incubator/elasticsearch) |
| [MariaDB](https://github.com/kubernetes/charts/tree/master/stable/mariadb) | [etcd](https://github.com/kubernetes/charts/tree/master/incubator/etcd) |
| [MySQL](https://github.com/kubernetes/charts/tree/master/stable/mysql) | [Grafana](https://github.com/helm/charts/tree/master/stable/grafana) |
| [Redmine](https://github.com/kubernetes/charts/tree/master/stable/redmine) | [MongoDB](https://github.com/helm/charts/tree/master/stable/mongodb) |
| [Wordpress](https://github.com/kubernetes/charts/tree/master/stable/wordpress) | [Patroni](https://github.com/helm/charts/tree/master/incubator/patroni) |
|  | [Prometheus](https://github.com/helm/charts/tree/master/stable/prometheus) |
|  | [Spark](https://github.com/helm/charts/tree/master/stable/spark) |
|  | [ZooKeeper](https://github.com/kubernetes/charts/tree/master/incubator/zookeeper) |

**Chart 开发者的示例工作流**

1. [创建一个 chart](https://github.com/kubernetes/helm/blob/master/docs/charts.md)
2. 开发者通过 [values.yaml](https://github.com/kubernetes/helm/blob/master/docs/charts.md#values-files) 文件提供参数，让用户能够定制部署。这可以看作 chart 开发者与 chart 使用者之间的 API。
3. 编写一份 [README](https://github.com/kubernetes/charts/tree/master/stable/mariadb)，帮助说明该应用及其可参数化的取值。
4. 一旦应用能正确安装、且参数能恰当地定制部署，开发者就添加一个 [NOTES.txt](https://github.com/helm/helm/blob/dev-v2/docs/charts.md) 文件，它在用户一安装完成时就会显示。该文件一般会指出用户连接或使用该应用的下一步操作。
5. 如果应用需要持久化存储，开发者要加入一种保存数据的机制，使 Pod 重启不会丢数据。目前大多数有此需求的 chart 使用[动态卷供给](https://kubernetes.io/blog/2016/10/dynamic-provisioning-and-storage-in-kubernetes)，把底层存储细节从用户面前抽掉，从而让同一份配置能跑在各种 Kubernetes 安装上。
6. [向 Kubernetes Charts 仓库提交 Pull Request](https://github.com/kubernetes/charts/pulls)。经过测试与评审后，PR 会被合并。
7. 合并到 master 分支后，chart 会被打包并发布到 Helm 的默认仓库，供用户安装。

**Chart 使用者的示例工作流**

1. [安装 Helm](https://helm.sh/docs/intro/quickstart/#install-helm)
2. [初始化 Helm](https://helm.sh/docs/intro/quickstart/#install-an-example-chart)
3. [搜索 chart](https://helm.sh/docs/intro/using_helm/#helm-search-finding-charts)

```
$ helm search  
NAME VERSION DESCRIPTION stable/drupal 0.3.1 One of the most versatile open source content m...stable/jenkins 0.1.0 A Jenkins Helm chart for Kubernetes. stable/mariadb 0.4.0 Chart for MariaDB stable/mysql 0.1.0 Chart for MySQL stable/redmine 0.3.1 A flexible project management web application. stable/wordpress 0.3.0 Web publishing platform for building blogs and ...
```

4. [安装 chart](https://helm.sh/docs/intro/using_helm/#helm-install-installing-a-package)

```
$ helm install stable/jenkins
```

5. 安装之后

```
Notes:

1. Get your 'admin' user password by running:

  printf $(printf '\%o' `kubectl get secret --namespace default brawny-frog-jenkins -o jsonpath="{.data.jenkins-admin-password[*]}"`);echo

2. Get the Jenkins URL to visit by running these commands in the same shell:

\*\*\*\* NOTE: It may take a few minutes for the LoadBalancer IP to be available.                      \*\*\*\*

\*\*\*\*       You can watch the status of by running 'kubectl get svc -w brawny-frog-jenkins' \*\*\*\*

  export SERVICE\_IP=$(kubectl get svc --namespace default brawny-frog-jenkins -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

  echo http://$SERVICE\_IP:8080/login
```

3. 用第 1 步得到的密码登录，用户名是：`admin`

关于在 Kubernetes 上运行 Jenkins 的更多信息，请访问[这里](https://cloud.google.com/solutions/jenkins-on-container-engine)。

> 💡 **译注**：`NOTES.txt` 是 Helm chart 里最容易被开发者忽略、却对用户体验影响最大的一环。原因在于 Helm 装完就退出了，用户此时面对的是一个已经跑起来但「不知道怎么连上」的应用——service 类型是 `LoadBalancer` 还得等云厂商分配 IP，密码藏在 Secret 里要额外解码。把这些「装完之后的第一步」写进 NOTES 模板，等于把散落在 README 里的、最容易出错的连接步骤变成安装输出的一部分；而 `values.yaml` 之所以被称为 chart 作者与用户之间的 API，也是同一个逻辑：作者负责「什么可配、默认值怎么选」，用户只碰参数，不碰模板，升级时冲突面就小。

**结论**

现在你已经看过开发者和使用者两侧的工作流，我们希望你能加入我们，把广泛分散的应用部署知识归拢到更集中的地方。我们一起可以抬高 Kubernetes 应用开发者和使用者的质量基准。我们一直希望听到关于如何改进流程的反馈。此外，我们也在寻找新 chart 的贡献，或对现有 chart 的更新。通过以下渠道加入我们：

- SIG Apps - [Slack 频道](https://kubernetes.slack.com/messages/sig-apps/)
- SIG Apps - [周会](https://github.com/kubernetes/community/tree/master/sig-apps#meeting)
- [提交 Kubernetes Charts issue](https://github.com/kubernetes/charts/issues)

非常感谢 Bitnami、Deis、Google 的朋友以及[其他贡献者](https://github.com/kubernetes/charts/graphs/contributors)，他们帮助 Charts 仓库走到今天。我们还有很多工作要做，但作为一个社区共同推进这件事的过程非常美好。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 这一轮的解法是「收敛」而非「新建」：把 `github.com/kubernetes/charts` 定为正典位置，用统一的 chart 结构替掉四处散落的安装说明，用户在不同应用之间能复用同一套 `helm search` / `helm install` 操作。
- 两个目录承担不同阶段的责任：`incubator/` 允许不完美的 chart 存在并迭代，`stable/` 是质量闸门（文档齐全、仅 Beta 及以上资源），合并进 master 即自动发布，省掉手工发版。
- 参数化是这套机制的核心契约：`values.yaml` 定义可配项与默认值，用户改参数不改模板；这也意味着 chart 的向后兼容性主要取决于「有没有随意改名或删除 values 里的键」。
- `NOTES.txt` 把「装完之后怎么用」纳入交付物，对 `LoadBalancer` 类型 service 这类有等待期的资源尤其有价值——它能把「等 IP 分配」这件事直接告诉用户，而不是让人以为装失败了。
- 持久化是当时的分水岭：需要存储的 chart 必须显式用 dynamic volume provisioning 抽掉底层实现，否则同一份 chart 无法跨 Kubernetes 安装复用。
- 容易踩的坑：本次列出的链接里，`Grafana`、`MongoDB`、`Prometheus`、`Spark` 这几个条目已经指向 `helm/charts` 的 `stable/` 路径而不是 `incubator/`，说明写文章时它们正在或已经完成晋升——照抄表格位置去 `incubator/` 找会落空。
