# Kompose 帮助开发者把 Docker Compose 文件迁移到 Kubernetes

> 原文标题：Kompose Helps Developers Move Docker Compose Files to Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/08/kompose-helps-developers-move-docker/
> 发布日期：2017-08-10
> 原文作者：Charlie Drage（Red Hat）

---

## 核心要点

- Kompose 已从 Kubernetes Incubator 毕业，成为 Kubernetes 项目的正式组成部分。
- 从 2016 年 6 月 27 日首次提交算起，Kompose 累计 13 个版本、851 次提交、21 位贡献者。
- 一条 `kompose up` 就能把 Docker Compose 应用直接部署到 Kubernetes，无需手写 YAML。
- 随毕业发布 1.0.0 版本：支持 Docker Compose Version 3、`build` 键自动构建并推送镜像、新增 `pid`/`deploy` 等键。
- `kompose convert --daemon-set` 等 flag 可把同一份 Compose 文件转换成 Deployment、DaemonSet、ReplicationController 或 Helm Chart。
- 后续版本保持向后兼容，目标是覆盖 Docker Compose 当前与未来版本的全部键。

## 导读

Docker Compose 是很多开发者描述「一个应用由哪几个容器组成」的第一种方式，Kubernetes 描述同一件事的方式则是 Deployments、Services、PVC 这一组对象。Kompose 就站在这两种描述之间做翻译。这篇文章是 Kompose 从 Kubernetes Incubator 毕业、发布 1.0.0 时的公告，作者给出了项目从 Skippbox 起步、经 Google 与 Red Hat 贡献成长的轨迹，并用 guestbook 示例演示了 `kompose up` 与 `kompose convert --daemon-set` 两条主要用法。对正在评估「存量 Compose 编排要不要迁到 Kubernetes」的团队，这篇可以看清 Kompose 当时的能力边界。

---

我很高兴地宣布，[Kompose](https://github.com/kubernetes/kompose)——一个帮助开发者把 Docker Compose 应用迁移到 Kubernetes 的转换工具——已经从 [Kubernetes Incubator](https://github.com/kubernetes/community/blob/master/incubator.md) 毕业，成为 Kubernetes 项目的正式组成部分。

从 2016 年 6 月 27 日的首次提交至今，Kompose 在 851 次提交中完成了 13 个版本，项目创立以来累计 21 位贡献者。我们的工作始于 Skippbox（现已成为 [Bitnami](https://bitnami.com/) 的一部分），并在 Google 与 Red Hat 的贡献下成长。

Kubernetes Incubator 让贡献者得以跨公司相互认识，并在 Kubernetes 贡献者与维护者的指导下高效协作。这段孵化期最终为 Kubernetes 生态带来了一个有用且全新的工具。

我们从一份初始的 Docker Compose 文件出发，构建出了一个可靠、可扩展的 Kubernetes 环境。我们努力把尽可能多的键转换成对应的 Kubernetes 等价物。只需运行一条命令就能在 Kubernetes 上跑起来：`kompose up`。

没有社区的反馈与贡献，我们做不到这一点！

如果你还没有试过 [GitHub 上的 Kompose](https://github.com/kubernetes/kompose)，去看看！

## Kubernetes guestbook

Kubernetes 最经典的入门示例就是著名的 [guestbook](https://github.com/kubernetes/examples/blob/master/guestbook)，我们把它作为转换的基础示例。

下面是来自 [kompose.io](https://kompose.io/) 官网的一个示例，起点是一份简单的 Docker Compose [文件](https://raw.githubusercontent.com/kubernetes/kompose/master/examples/docker-compose.yaml)。

首先，取回这个文件：

```
$ wget https://raw.githubusercontent.com/kubernetes/kompose/master/examples/docker-compose.yaml
```

你可以先在 Docker Compose 上部署，验证它能跑：

```
$ docker-compose up -d

Creating network "examples\_default" with the default driver

Creating examples\_redis-slave\_1

Creating examples\_frontend\_1

Creating examples\_redis-master\_1
```

准备好之后，部署到 Kubernetes：

```
$ kompose up

We are going to create Kubernetes Deployments, Services and PersistentVolumeClaims for your Dockerized application.

If you need different kind of resources, use the kompose convert and kubectl create -f commands instead.

INFO Successfully created Service: redis          

INFO Successfully created Service: web            

INFO Successfully created Deployment: redis       

INFO Successfully created Deployment: web         

Your application has been deployed to Kubernetes. You can run kubectl get deployment,svc,pods,pvc for details
```

看看 Kompose 还能做什么，可以参考[其它示例](https://github.com/kubernetes/kompose/tree/master/examples)。

## 转换为其他 Kubernetes 控制器

Kompose 也可以通过 flag 转换成特定的 Kubernetes 控制器：

```
$ kompose convert --help  

Usage:

  kompose convert [file] [flags]

Kubernetes Flags:

      --daemon-set               Generate a Kubernetes daemonset object

  -d, --deployment               Generate a Kubernetes deployment object

  -c, --chart                    Create a Helm chart for converted objects

      --replication-controller   Generate a Kubernetes replication controller object

…
```

为什么同一份 Compose 文件能变成这么多种对象？因为 `kompose` 做的是一次模型映射，而不是命令替换：

{{< figure src="/images/posts/kubernetes/164-kompose-helps-developers-move-docker/01-convert-mapping.svg"
    caption="kompose 的转换映射：Compose 的 service 被拆成工作负载控制器、Service 与 PersistentVolumeClaim 三类对象，控制器类型由 flag 决定。" >}}

例如，把我们的 [guestbook](https://github.com/kubernetes/examples/blob/master/guestbook) 示例转换成 DaemonSet：

```
$ kompose convert --daemon-set

INFO Kubernetes file "frontend-service.yaml" created

INFO Kubernetes file "redis-master-service.yaml" created

INFO Kubernetes file "redis-slave-service.yaml" created

INFO Kubernetes file "frontend-daemonset.yaml" created

INFO Kubernetes file "redis-master-daemonset.yaml" created

INFO Kubernetes file "redis-slave-daemonset.yaml" created
```

## Kompose 1.0 的关键特性

伴随毕业，我们发布了 Kompose 1.0.0，以下是新增内容：

- **Docker Compose Version 3**：Kompose 现在支持 Docker Compose Version 3。诸如 `deploy` 这类新键现在会被转换成对应的 Kubernetes 等价物。
- **Docker Push 与 Build 支持**：当你在 `docker-compose.yaml` 文件中提供 `build` 键时，Kompose 会自动构建镜像并推送到对应的 Docker 仓库，供 Kubernetes 使用。
- **新的键**：随着 version 3 支持的加入，`pid`、`deploy` 等新键得到支持。Kompose 支持内容的完整细节，请看我们的[转换文档](http://kompose.io/conversion/)。
- **缺陷修复**：每个版本我们都会修复转换过程中与边界情况相关的缺陷。本次发布修复了目标名称中包含 `./` 的卷转换问题。

## 下一步

我们会继续开发，努力为 Docker Compose 当前与未来的所有版本转换尽可能多的键，把每一个键都转换成对应的 Kubernetes 等价物。所有未来的版本都将保持向后兼容。

- [安装 Kompose](https://github.com/kubernetes/kompose/blob/master/docs/installation.md)
- [Kompose 快速入门指南](https://github.com/kubernetes/kompose/blob/master/docs/installation.md)
- [Kompose 官网](http://kompose.io/)
- [Kompose 文档](https://github.com/kubernetes/kompose/tree/master/docs)
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

> 💡 **译注**：Kompose 的价值不在「一键上云」，而在把 Compose 的**模型**映射到 Kubernetes 的**对象**：Compose 的 service 对应 Deployment（或 DaemonSet/ReplicationController），`ports` 对应 Service，`volumes` 对应 PersistentVolumeClaim。理解这层映射关系，比记命令更有用——因为一旦有人问「为什么 guestbook 转出来多了一个 xxx-service.yaml」，答案是 Compose 里 `ports:` 的语义在 Kubernetes 里必须由独立的 Service 对象承载，而不是容器自己的属性。也正因为是「模型映射」而非「语义等价」，复杂场景（依赖顺序、健康检查、密钥注入）仍需人工补齐。

---

## 总结

- **毕业意味着归属变化，而非能力变化。** Incubator 期间它已经能用，毕业后它进入 kubernetes 组织，获得正式项目的发布节奏与社区流程。
- **两种用法要分清。** `kompose up` 是「转换 + 直接 apply」，适合快速验证；`kompose convert` 只生成 YAML，适合把产物纳入 Git 走 GitOps 或做进一步修改。
- **控制器类型是可选项，不是自动推导的结论。** 默认生成 Deployment，但 `--daemon-set`、`--replication-controller`、`--chart` 让同一份 Compose 文件服务于不同部署形态。
- **Compose v3 支持是关键分水岭。** v3 是 Compose 面向 swarm 的版本，键更多、语义更接近编排系统；支持它之后 `deploy` 这类键才有转换的可能。
- **`build` 键打通了最后一环。** 有了自动 build + push，开发者不必先手工构建镜像再转换，Compose 文件可以成为唯一的输入源。
- **向后兼容是刻意承诺。** 这意味着升级 Kompose 不会悄悄改变已有产物的形状——对把生成的 YAML 提交进版本库的团队来说，这比新功能更重要。
