# 用 Puppet 管理 Kubernetes 的 Pod、Service 与 Replication Controller

> 原文标题：Managing Kubernetes Pods, Services and Replication Controllers with Puppet
> 原文链接：https://kubernetes.io/blog/2015/12/managing-kubernetes-pods-services-and-replication-controllers-with-puppet/
> 发布日期：2015-12-17
> 原文作者：Gareth Rushgrove（Puppet Labs）

---

## 核心要点

- Puppet Kubernetes 模块把 Kubernetes 资源直接建模成 Puppet 资源类型（如 `kubernetes_pod`），字段结构与 YAML 一一对应，因为这些类型是从 Kubernetes API 的 Swagger 定义自动生成的。
- 模块定位是「管理集群里的资源」而不是「装集群」：它假定你已经有一个可用的集群，目前不负责 kubelet 或 etcd 的安装与运维。
- 认证直接复用标准的 kubectl 配置文件，执行方式就是 `puppet apply pod.pp`，不需要额外代理或组件。
- 真正的价值不在替代 kubectl，而在于能在 Kubernetes 之上再封装一层业务语义：例如把 guestbook 压成一个 `guestbook` 资源，只暴露副本数和镜像四个参数。
- 相比裸 YAML + kubectl，Puppet 带来的是整套工程能力：代码校验与单元测试、Puppet Server 做状态收敛、PuppetDB 存报告与追踪变更、以及反复 apply 以发现或修正配置漂移。

## 导读

这篇文章回答的是：在已经有 kubectl 和 YAML 的情况下，用配置管理工具去管 Kubernetes 资源还有什么意义？答案是两层——第一层是资源的表达方式，模块把 API 对象变成了 Puppet 的声明式资源，且字段是自动生成的，所以和 YAML 心智一致；第二层是配置管理这门学科本身，即识别、控制、状态记账与审计。作者用 guestbook 的例子展示了如何把一组互相耦合的对象折叠成一个有业务含义的抽象。读完之后你能判断这种「在 Kubernetes 之上再套一层 DSL」的做法适合什么场景，以及它会带来哪些额外依赖。

---

熟悉 [Puppet](https://github.com/puppetlabs/puppet) 的人，可能用它管理过主机上的文件、软件包和用户。但 Puppet 首先是一个配置管理工具，而配置管理这门学科的范畴远比「管理主机级资源」宽。对配置管理一个不错的定义是：它要解决四个相互关联的问题——识别（identification）、控制（control）、状态记账（status accounting）、验证与审计（verification and audit）。任何复杂系统的运营里都存在这四个问题，而借助新的 [Puppet Kubernetes 模块](https://forge.puppetlabs.com/garethr/kubernetes)，我们开始尝试为 Kubernetes 解决这些问题。

### Puppet Kubernetes 模块

Puppet Kubernetes 模块目前假定你已经有一个[跑起来的](/docs/tutorials/kubernetes-basics/) Kubernetes 集群；它的关注点是管理 Kubernetes 里的资源，比如 Pod、Replication Controller 和 Service，而（还）不是管理底层的 kubelet 或 etcd 服务。下面这段代码用 Puppet 的 DSL 描述了一个 Pod：

```
kubernetes_pod { 'sample-pod':
  ensure => present,
  metadata => {
    namespace => 'default',
  },
  spec => {
    containers => [{
      name => 'container-name',
      image => 'nginx',
    }]
  },
}
```

如果你熟悉 YAML 文件格式，大概一眼就能认出这个结构。接口是刻意做成完全一致的，以便在不同格式之间转换——事实上，支撑它的代码就是从 Kubernetes API 的 Swagger 定义自动生成的。假设我们把上面这段代码保存为 pod.pp，运行它只需要：

```
puppet apply pod.pp
```

认证使用标准的 kubectl 配置文件。完整的[安装说明在模块的 README 里](https://github.com/garethr/garethr-kubernetes/blob/master/README.md)。

> 💡 **译注**：这个「自动生成」很关键。它意味着模块不是手写映射，而是拿 Swagger 里的 API schema 直接生成 Puppet 类型，所以 Kubernetes 加字段时模块可以跟着重新生成；代价是生成的接口只能和 YAML 一样扁平，无法替你做业务层的抽象——那部分要你自己用 defined type 写。

Kubernetes 有不少资源，从 Pod、Service 到 Replication Controller 和 Service Account。你可以在 [Kubernetes guestbook 样例的 Puppet 版](https://puppetlabs.com/blog/kubernetes-guestbook-example-puppet) 这篇帖子里看到模块管理这些资源的示例。它演示了如何把那个经典的 hello-world 例子转成 Puppet 代码。

不过，用 Puppet 做这件事的主要优势之一，是你可以为 Kubernetes 管理的应用创建自己的、更高层、更贴合业务语义的接口。比如对 guestbook，你可以写出这样的东西：

```
guestbook { 'myguestbook':
  redis_slave_replicas => 2,
  frontend_replicas => 3,
  redis_master_image => 'redis',
  redis_slave_image => 'gcr.io/google_samples/gb-redisslave:v1',
  frontend_image => 'gcr.io/google_samples/gb-frontend:v3',     
}
```

关于如何使用 Puppet 的 defined type、以及更多的代码示例，可以看 Puppet 的这篇博文：[Building Your Own Abstractions for Kubernetes in Puppet](https://puppetlabs.com/blog/building-your-own-abstractions-kubernetes-puppet)。

下图是这层关系的结构——Puppet 清单经由模块翻译成 Kubernetes API 调用，而同一个 API 也可以被 kubectl 直接驱动：

{{< figure src="/images/posts/kubernetes/044-managing-kubernetes-pods-services-and-replication-controllers-with-puppet/01-flow.svg" caption="Puppet 清单先被展开成 API 对象，再由模块翻译成对 Kubernetes API 的调用；kubectl 走的是同一条 API 通道，因此两种方式可以并存。" >}}

### 结论

相比于只用标准 YAML 文件加 kubectl，使用 Puppet 的优势在于：

- 能够创建你自己的抽象，减少重复，并打造更高层的用户接口，比如上面的 guestbook 例子。
- 可以使用 Puppet 的开发工具来校验代码和编写单元测试。
- 可以与其他工具集成，例如用 Puppet Server 确保代码中的模型与集群的实际状态一致，用 PuppetDB 存储报告并追踪变更。
- 能够对 Kubernetes API 反复运行同一份代码，从而发现变更或修正配置漂移。

还值得提一句：大多数大型组织都拥有非常异构的环境，跑着各种各样的软件和操作系统。有一整套统一的工具链来整合这些彼此割裂的系统，能让采用 Kubernetes 这类新技术容易得多。

可以放心地说，Kubernetes 提供了一套极佳的原语，用来构建云原生系统。而借助 Puppet，你可以应对在生产环境运行任何复杂系统时随之而来的部分运维与配置管理问题。如果你试了这个模块，欢迎[告诉我们](mailto:gareth@puppetlabs.com)你的想法，以及你希望未来支持哪些东西。

## 总结

- 模块的边界很清晰：管资源、不管集群。它假定集群已存在，kubelet/etcd 的安装仍属别人（或别的模块）的责任，别指望用它从零搭集群。
- 自动生成带来一致性也带来上限。字段与 YAML 对齐让迁移成本几乎为零，但想表达业务语义必须自己写 defined type，模块不会替你抽象。
- 反复 apply 是这套方案真正的价值点：它把 Kubernetes 的声明式 API 接进了「期望状态 vs 实际状态」的收敛循环，配置漂移才有机会被发现。
- 这是一篇 2015 年的文章，`kubernetes_pod`、Replication Controller 这类资源在今天的集群里已不是主流用法；读它更适合理解「配置管理工具如何包住声明式 API」这一模式，而不是照抄资源名。
