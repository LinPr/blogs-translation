# 用 Kubernetes 命名空间管理多环境

> 原文标题：Using Kubernetes Namespaces to Manage Environments
> 原文链接：https://kubernetes.io/blog/2015/08/using-kubernetes-namespaces-to-manage/
> 发布日期：2015-08-28
> 原文作者：Ian Lewis（Google）

---

## 核心要点

- namespace 让 test、staging、production 三套环境共用同一个集群，避免为每套环境单独拉一批 VM，从而省下机器与运维成本。
- 默认存在 `default` 与 `kube-system` 两个 namespace；不指定时资源落到 `default`，namespace 的 status 会在删除（Terminating）时起作用。
- 隔离是默认行为：同 namespace 内的短 DNS 名互相可见，跨 namespace 必须用 `SERVICE-NAME.NAMESPACE-NAME` 全名，例如 `elasticsearch.prod`、`elasticsearch.canary`。
- 真正省事的地方在于配置一致：staging 与 production 的服务名都叫 `mytunes`、`mysql`，应用配置无需按环境改写，变化的只是解析出来的 IP。
- 代价是资源争抢：必须先设好 resource limits，否则 staging 可能把 production 的 CPU、内存、磁盘吃光；这需要的投入很大，省下的钱不够多就不值得混部。

## 导读

这篇文章回答的是一个很具体的问题：测试、预发、生产三套环境，到底该开三个集群还是一个集群分三个 namespace？作者给出的答案是后者可行且省钱，并且解释了它在机制上为什么成立——短 DNS 名的作用域就是 namespace。文章还给出了可直接照抄的 `kubectl` 命令与 YAML，以及一个音乐商店 MyTunes 的完整例子。最有价值的是最后那段 Caveats：它没有停留在「namespace 很酷」，而是明确说清混部的风险在于资源争抢，并把「能不能量出省下的钱」作为是否采用的判据。

---

##### Kubernetes 提供的好处之一，是能比传统部署方式更简单、更好地管理多套环境。对大多数非玩具级应用来说，你都有 test、staging 和 production 环境。你可以在 staging 和 production 各拉一套资源独立的集群（比如各一批 VM），配置完全相同，但这可能很贵，而且要管理环境之间的差异也很困难。

##### Kubernetes 有一个很酷的特性叫 [namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/)，它让你能在同一个集群内管理不同的环境。例如，你可以在同一批机器上同时拥有 test 和 staging 环境，从而可能节省资源。你也可以在同一个集群里跑不同类型的服务、批处理或其他任务，而不必担心它们互相影响。

### 默认 namespace

在 Kubernetes 里指定 namespace 是可选的，因为默认会使用 `default` namespace。如果你刚建好一个集群，可以用这条命令确认默认 namespace 存在：

```
$ kubectl get namespaces
NAME          LABELS    STATUS
default                  Active
kube-system              Active
```

可以看到，default namespace 存在且处于 Active。namespace 的 status 在之后关闭和删除 namespace 时会用到。

#### 创建一个新 namespace

创建 namespace 的方式与创建其他任何资源一样。新建一个 my-namespace.yaml 文件，写入以下内容：

```
kind: Namespace  
apiVersion: v1  
metadata:  
 name: my-namespace  
 labels:  
   name: my-namespace
```

然后运行这条命令来创建它：

```
$ kubectl create -f my-namespace.yaml
```

#### 服务名

有了 namespace，你的应用就可以指向不随环境变化的静态服务端点。例如，你的 MySQL 数据库服务在 production 和 staging 里都可以叫 `mysql`，即使它跑在同一套基础设施上。

之所以能这样，是因为集群里的每个资源默认只能「看到」同一个 namespace 里的其他资源。这意味着你可以通过在各自的 namespace 里创建同名的 pod、service 和 replication controller 来避免命名冲突。在一个 namespace 内，服务的短 DNS 名会解析到该 namespace 内这个服务的 IP。举例来说，你可能有一个 Elasticsearch 服务，只要访问它的容器在同一个 namespace 里，就可以通过 DNS 名 `elasticsearch` 访问到它。

你仍然可以访问其他 namespace 里的服务，方式是使用完整 DNS 名，其形式为 `SERVICE-NAME.NAMESPACE-NAME`。例如，production 和 canary 环境分别对应 `elasticsearch.prod` 和 `elasticsearch.canary`。

#### 一个例子

我们来看一个示例应用。假设你要把音乐商店服务 MyTunes 部署到 Kubernetes 上。你可以在同一个集群里跑这个应用的 production 和 staging 环境，还可以跑一些一次性应用。运行几条命令能让你更清楚发生了什么：

```
~$ kubectl get namespaces  
NAME                    LABELS    STATUS  
default                     Active  
mytunes-prod                Active  
mytunes-staging             Active  
my-other-app                Active
```

可以看到有几个 namespace 在跑。接下来列出 staging 里的服务：

```
~$ kubectl get services --namespace=mytunes-staging
NAME          LABELS                    SELECTOR        IP(S)             PORT(S)  
mytunes       name=mytunes,version=1    name=mytunes    10.43.250.14      80/TCP  
                                                        104.185.824.125     
mysql         name=mysql                name=mysql      10.43.250.63      3306/TCP
```

再检查 production：

```
~$ kubectl get services --namespace=mytunes-prod  
NAME          LABELS                    SELECTOR        IP(S)             PORT(S)  
mytunes       name=mytunes,version=1    name=mytunes    10.43.241.145     80/TCP  
                                                        104.199.132.213     
mysql         name=mysql                name=mysql      10.43.245.77      3306/TCP
```

注意，尽管服务本身的名字相同，但所用的 namespace 不同，IP 地址就不同。这个能力让配置应用变得极其容易——因为你只需要把应用指向服务名——而且它有可能让你在 staging 或 test 环境里的应用配置和 production 完全一致。

#### 注意事项

虽然你可以在同一个集群里跑 staging 和 production，以此节省资源和成本，但你需要小心设置资源限制，以免 staging 环境把 production 的 CPU、内存或磁盘资源抢光。正确设置资源限制并验证其生效需要大量时间和精力，所以除非你能明确量出把 production 和 staging/test 放在同一个集群里能省多少钱，否则你可能并不真的想这么做。

无论你是否把 staging 和 production 放在同一个集群里，namespace 都是在同一集群内划分不同应用的好办法。namespace 也会成为施加资源限制的层级，所以请期待未来会出现更多 namespace 层面的资源管理特性。

下图对比同一个服务名在两个 namespace 里如何解析到不同 IP，以及跨 namespace 访问必须走全名：

![短名 `mysql` 的作用域就是当前 namespace，所以 staging 与 production 里同名服务各自解析到本环境的 IP；跨环境访问时必须写全名 `mysql.prod` 或 `mysql.canary`。](/images/posts/kubernetes/034-using-kubernetes-namespaces-to-manage/01-compare.svg)

> 💡 **译注**：为什么「同名服务解析到不同 IP」这件事能在同一个集群里成立？因为每个 namespace 都拥有自己的一张 DNS 记录集合。Kubernetes 为每个 namespace 生成形如 `<service>.<namespace>.svc.cluster.local` 的记录，而容器的 `resolv.conf` 里会带上当前 namespace 的 search 域（形如 `<namespace>.svc.cluster.local svc.cluster.local cluster.local`），所以应用里写 `mysql` 时，解析器会按 search 列表依次补全，最先命中的就是本 namespace 的那条记录。这也解释了两个常见坑：其一，本 namespace 里没有这个服务时，`mysql.<ns>.svc.cluster.local` 与 `mysql.svc.cluster.local` 都不会命中，解析会继续往 search 列表后面的域走，于是可能悄悄落到集群外的同名主机，而不是干脆报错；其二，跨 namespace 的全名必须写成 `<服务名>.<namespace>`，顺序写反不会被纠正，只会解析失败。

- [←上一篇](https://kubernetes.io/blog/2015/08/Weekly-Kubernetes-Community-Hangout/)
- [下一篇→](https://kubernetes.io/blog/2015/09/kubernetes-performance-measurements-and/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **namespace 的核心价值不是隔离，而是让配置与环境的解耦**。服务名恒定、IP 随环境变，应用配置就能在 test/staging/prod 之间完全一致，这是省成本之外更大的收益。
- **默认隔离是「看不见」而不是「不能用」**。短名只在本 namespace 生效，跨 namespace 用 `SERVICE-NAME.NAMESPACE-NAME`；理解这一点才能避免同名服务悄悄互相串连。
- **混部的门槛是资源限制，而不是 namespace 本身**。staging 抢 production 的资源是真实风险，设 limits 并验证其生效的投入往往被低估。
- **判据应该是可量化的成本节省**。作者明确建议：算不出省多少钱就不要混部；这个务实结论比「namespace 很酷」有用得多。
- **注意时代差异**：文中的 namespace status（Active/Terminating）与 `kubectl get ns` 的 LABELS 列是 2015 年的输出格式，后续版本已改；YAML 也缺少后来必需的 `metadata.namespace` 字段约定与 ResourceQuota、LimitRange 这些配套对象。
