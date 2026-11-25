# Kubernetes 容器负载均衡的最佳实践

> 原文标题：Best practices for load balancing Kubernetes containers
> 原文链接：https://www.cncf.io/blog/2021/09/02/best-practices-for-load-balancing-kubernetes-containers/
> 发布日期：2021-09-02
> 原文作者：Craig Risi

---

## 核心要点

- readiness probe 决定 Pod 何时挂到负载均衡后面，liveness probe 决定何时重启容器，两者职责不能互替。
- 所有 Deployment 都应显式声明 CPU / Memory 的 `requests` 与 `limits`（示例：`250m` / `64Mi` 请求，`500m` / `128Mi` 上限），既避免 Pod 被饿死，也避免单 Pod 吃满节点。
- 容器镜像应尽量自建并托管在内部仓库：Docker Hub 上同一个 tag 可能被重新推送，拉到的内容会变，甚至可能被替换成恶意镜像。
- 每个 Deployment 都应绑定 NetworkPolicy，并确保集群的 CNI 插件支持 NetworkPolicy，否则策略写了也不生效。
- RBAC、ServiceAccount 与 Pod 的 toleration 都属于「变更即风险」的配置，应在变更时告警并送审，而不是一次性配完就忘。

## 导读

这篇文章讨论的是一个常被忽略的交叉点：Kubernetes 的负载均衡不只是配一个 `Service`，它和集群的安全配置是同一件事。作者的逻辑是——不安全的 Pod 一旦被挂到负载均衡后面，就等于把一个可被利用的入口直接暴露给用户，所以「能不能接流量」和「够不够安全」必须一起判断。读完你会拿到一份可落地的清单：探针怎么配、资源怎么限、镜像从哪来、网络策略怎么对、权限变更怎么盯住。

---

### 越来越多的组织把容器作为云原生应用的驱动力

有些组织在多个不同的开发、测试和生产环境中、跨许多台服务器运行着成百上千个小容器。这类环境管理起来相当棘手，这也是为什么企业转向用 Kubernetes 做容器编排。

这让 Kubernetes 不仅成为许多开发流水线中不可或缺的一环，也成为一个中心化系统和一个潜在的性能瓶颈——需要被管理和均衡，才能保证性能最优。

在本文中你会注意到大量关于安全与负载均衡的论述，这是因为安全与负载均衡本就是相伴而生的。负载均衡器不仅负责在 VM 或容器之间调节负载，也负责管理对这些 Pod 的访问。因此，在为负载均衡配置 Kubernetes 时，我们同样会遵循最安全的实践。

## 前置条件

本文假设你已经在组织中部署了负载均衡器。我们将聚焦于 Kubernetes 侧的组件与配置，确保你把 Kubernetes 系统配置到位，以发挥负载均衡器提供的能力。

同样值得一提的是，要在应用空间里充分利用 Kubernetes，你需要确保应用是按容器化思路设计的，并且所用的负载均衡器 / ADC 适合容器环境与服务发现。如果你的负载均衡器不满足这些需求，那么为组织的未来需求另选一款负载均衡器可能是值得的。

## 如何在 Kubernetes 上配置负载均衡器

在 Kubernetes 上配置负载均衡本身就是一个相当细的话题，所以本文只会轻描淡写地带过，然后进入更复杂的建议。

要在 Kubernetes 上配置负载均衡器，你可以**创建一个配置文件**（类似下面这个），在各自的集群上搭起负载均衡体系。

```yaml
kind: Service
apiVersion: v1
metadata:
  name: my-service
spec:
  selector:
    app: MyApp
  ports:
    - protocol: TCP
      port: 80
      targetPort: 9376
  clusterIP: 10.0.171.239
  loadBalancerIP: 78.11.24.19
  type: LoadBalancer
```

> 💡 **译注**：原文的 YAML 在网页抓取时缩进被压平、连接符被替换成了破折号，这里按 Kubernetes 的合法语法还原了排版，字段名与取值未做改动。另外 `loadBalancerIP` 只在部分云厂商的负载均衡实现上被支持，自建环境通常要交给 MetalLB 之类的组件处理。

## 为 Deployment 启用 readiness probe

任何 Deployment 都应该定义 [**readiness probe**](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-probes/#define-readiness-probes)。readiness probe 是一个信号，告诉 Kubernetes 什么时候可以把该 Pod 放到负载均衡后面、什么时候可以把该服务挂到代理后面开始服务流量。

如果你在应用尚未就绪时就把它放到负载均衡后面，用户能访问到该 Pod，但得不到一个健康服务器应有的响应。这条规则的意义在于提醒 Pod 的开发者：readiness probe 应该被启用。

下图对比两类探针的职责，混淆它们是生产事故的常见来源：

{{< figure src="/images/posts/cncf/145-best-practices-for-load-balancing-kubernetes-containers/01-probes.svg" caption="readiness 只影响「是否被送到负载均衡后面」，失败时 Pod 不重启；liveness 失败会触发 kubelet 重启容器，把外部依赖写进 liveness 会导致级联重启。" >}}

## 为 Deployment 启用 liveness probe

**liveness probe** 让 Kubernetes 知道某个 Pod 是否处于健康状态，如果不健康，Kubernetes 应当重启它。检查方式可以很简单，例如对某个端点发起请求并期望返回 HTTP 200 OK；也可以更复杂，例如基于若干 bash 命令来判断。让 Kubernetes 知道应用何时已经不工作、需要被重启，这件事既重要也非常实用。

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8080
  initialDelaySeconds: 3
  periodSeconds: 3
```

## 启用 CPU / Memory 的 requests 与 limits

Deployment 中的容器应当**声明自己需要的 CPU 与内存资源**，把它们定义给系统。这样既能避免 Pod 被饿死，也能避免 CPU / 内存耗尽节点上的全部资源。下面是一个配置示例。

```yaml
resources:
  requests:
    memory: "64Mi"
    cpu: "250m"
  limits:
    memory: "128Mi"
    cpu: "500m"
```

## 对 RBAC 规则变更做标记

最小权限原则是多数安全团队都相当熟悉的东西。它也是把 **RBAC（Role-based Access Control，基于角色的访问控制）配置**做对的有力理由——确保只有特定的角色和系统才能访问对应的系统。这需要一次整体审查，从那些能够创建资源（如 Deployment、Pod）或读取敏感资源（如 Secret）的主体开始。

挑战在于：要判断 Role（或 ClusterRole）资源是否随着时间推移不断叠加权限。组织往往配好规则之后就忘了它们，结果不同的系统与 Pod 随着时间获得了过度的权限。请审查这些权限以及产生它们的规则——这个过程能让你相应地收紧安全与负载均衡的要求。

## 控制部署进集群的容器镜像

根据公司对第三方二进制的策略不同，对二进制来源的严格程度也会不同。

如果你在拉取许多组织都在用的常见镜像——例如官方 Nginx、Artifactory、MySQL 或 Redis 镜像——你的组织可能更希望从源码自行构建，或者在内部托管镜像，而不是直接从 Docker Hub 拉取。

原因是：Docker Hub 上存储的镜像会变——如果有人推送了同名同 tag 的镜像，你拉到的内容就可能与昨天不同。更糟的是，这种差异可能是恶意的，足以危及你的基础设施与应用。

要缓解这些风险，你可以选择从源码构建镜像并托管在自己的仓库，或者把同样的镜像推送到自己的仓库。

如果你的组织托管了部分或全部容器镜像，就应当**用一条规则把任何非本组织来源的镜像标出来**，交由人工审批。下面的配置展示了这种做法的一个例子。

```yaml
apiVersion: v1
kind: Pod
metadata:
  labels:
    test: liveness
  name: liveness-http
spec:
  containers:
    - name: liveness
      image: some-random-image:v1.0
```

## 为 Deployment 应用网络策略

为 VM 或 Kubernetes 工作节点应用**安全组（Security Groups）**策略被认为是安全的基本要求。对 Kubernetes 工作负载我们也应当做同样的事。

最佳实践是把入站和出站流量限制在真正需要的范围内，这样就不会因为出站流量而意外暴露不需要的服务。Kubernetes 提供了 Network Policy 功能，等价于安全组，所有资源都应该为其 Deployment 关联 [Network Policy 规则](https://kubernetes.io/docs/concepts/services-networking/network-policies/#the-networkpolicy-resource)。

对每一组 Deployment，都应当有一个 network policy 文件，或如下所示的资源定义。

```yaml
apiVersion: demoAPI.k8s.io/v1
kind: networkPolicy
```

如果你希望在访问控制上更严格，还可以把列出的端口与 Deployment Pod 暴露列表、Service 端口列表对齐，如下所示。

```yaml
ports:
  - protocol: TCP
    port: 6379
```

理想情况下这些应当完全一致，这样开发者就知道一切都对得上，而 network policy 也不会列出 Service 或 Pod 根本没用到的端口。同样重要的是，要确保集群安装了支持 network policy 的网络插件（CNI）。

## 对 ServiceAccount 变更做标记

[**ServiceAccount（服务账号）**](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/)为 Pod 提供一种身份，映射到某一组 Kubernetes API server 访问权限。对它们的变更多半很小、也常被忽略，但它们对安全与 API server 访问可能有重大影响。

任何时候发生变更，都应当通知相应的团队，告知其变更内容，并在可能构成安全风险时让他们能够及时响应。

任何 ServiceAccount 资源类型的变更都应当被标记并审查，以防配置错误。

## 调整 Pod 的 toleration

Kubernetes master 节点是整个集群的控制节点。只有特定类型的组件才应该被允许运行在这些节点上。

要有效限制这些节点上能跑什么，可以在节点上打 taint 来指定可被容忍的项目。然而，这并不能阻止任何人给自己的 Pod 加上这些 toleration 从而跑在 master 节点上。

如果你在某个 Deployment 资源的 Pod spec 里看到下面这类 toleration，而你的集群又是自管的，就把它标记出来送审。

## 结论

在大规模场景下，负载均衡对保持 Kubernetes 集群的正常运转与安全至关重要。虽然像 Snapt 的 [Aria](https://www.snapt.net/platforms/aria-adc) 与 [Nova](https://www.snapt.net/platforms/nova-adc) 这样的负载均衡器能非常有效地替你管理其中许多风险，但正确配置 Kubernetes 环境、以便充分利用这些负载均衡器提供的能力，仍然很重要。

---

## 总结

- **探针是负载均衡的准入闸门**。readiness 决定「进不进 Endpoints」，liveness 决定「重不重启」；把外部依赖写进 liveness，上游一抖动就会引发全量重启，这是最典型的自伤配置。
- **资源与端口两侧都要对齐**。requests / limits 防止 Pod 被饿死或吃满节点，NetworkPolicy 端口要与 Pod、Service 暴露的端口一致，否则策略只是形式。
- **镜像来源等同于代码来源**。同名同 tag 的镜像可以被覆盖，因此要么自建、要么内部托管，并对非本组织镜像做告警。
- **权限类配置会随时间漂移**。RBAC、ServiceAccount、toleration 都是「配一次、忘了它」的高危项，需要把变更事件接到告警而不是依赖人记。
- **适用边界**：这套清单只解决「Pod 是否该接流量、接了之后是否安全」，不涉及负载均衡器本身的算法、会话保持与 TLS 卸载，那部分由 LB / ADC 侧负责。
- **前提条件**：集群的 CNI 必须支持 NetworkPolicy，否则文中「每个 Deployment 都要有网络策略」这条直接落空。

一句话概括：把 Pod 挂到负载均衡后面之前，先回答「它准备好了吗」和「它安全吗」这两个问题。
