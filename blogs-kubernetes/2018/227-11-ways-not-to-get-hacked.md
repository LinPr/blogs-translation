# 11 种方法：如何（不）被黑

> 原文标题：11 Ways (Not) to Get Hacked
> 原文链接：https://kubernetes.io/blog/2018/07/18/11-ways-not-to-get-hacked/
> 发布日期：2018-07-18
> 原文作者：Andrew Martin（ControlPlane）

---

## 核心要点

- ABAC 自 1.6 起已被 RBAC 取代：API server 应只开 `--authorization-mode=RBAC`，GKE 上再加 `--no-enable-legacy-authorization` 关掉 legacy 授权。
- etcd 的**写**权限等价于整个集群的 root：直接写 etcd 能绕过 API server 的全部校验（包括 PodSecurityPolicy），所以 etcd 要独立部署、peer/client 双向 TLS，并对 worker 节点加防火墙。
- 证书自动轮换只覆盖一部分（主要是 kubelet 的 client/server 证书，靠新建 CSR 完成）；API server 用来加密 etcd 值的**对称密钥不会自动轮换**，必须手工做，且需要 master 访问权。
- 第 6–10 条的共同前提是「容器不是安全边界」：容器默认以 root 跑 PID 1、NetworkPolicy 默认放通所有 Pod 间流量、镜像里的已知 CVE 可以直接被用来拿远程访问权限。
- `kubesec` 的评分示例只有 **-30**，其中 `privileged == true` 被判为 critical、`runAsNonRoot` 与 `capabilities.drop` 只算 advise——说明「能跑」和「安全」之间差着一整份安全上下文。
- 作者的落点是 Continuous Security：安全如果拖慢功能交付节奏就永远进不了一等公民，只能把持续验证嵌进流水线，用持续测试替代时间点上的渗透测试。

## 导读

这是一份写给集群管理员和平台团队的加固清单，按「控制平面 → 工作负载 → 未来」三段递进，共 11 条。它的价值不在于罗列开关，而在于每条都说明了「不这么做会怎么被利用」：TLS 缺省端口、ABAC 残留、etcd 直写、密钥不轮换、root 容器、默认放通的网络、未扫描的镜像。读完之后你手里会有一份可以逐条勾选的基线，同时能理解为什么作者的结论是「安全必须变成流水线的一部分」——因为手工加固的集群一定会随时间腐化。

---

Kubernetes 的安全性自项目诞生以来已经走了很长一段路，但仍有一些坑。本文从控制平面开始，经工作负载与网络安全，最后展望安全的未来，给出一份实用清单，帮你加固集群、提升被攻破后的韧性。

- 第一部分：控制平面
  - 1. 处处 TLS
  - 2. 启用最小权限的 RBAC，关闭 ABAC，并监控日志
  - 3. 为 API server 使用第三方认证
  - 4. 分离并用防火墙保护 etcd 集群
  - 5. 轮换加密密钥
- 第二部分：工作负载
  - 6. 使用 Linux 安全特性与 PodSecurityPolicy
  - 7. 对 YAML 做静态分析
  - 8. 以非 root 用户运行容器
  - 9. 使用 NetworkPolicy
  - 10. 扫描镜像并运行 IDS
- 第三部分：未来
  - 11. 运行 Service Mesh
- 结论

## 第一部分：控制平面

控制平面是 Kubernetes 的大脑。它能纵览集群上运行的每一个容器和 Pod，可以调度新的 Pod（其中可能包含对其父节点有 root 权限的容器），还能读取集群里存储的所有 Secret。这批贵重货物需要被保护，防止意外泄漏和恶意意图——被访问时、静态存放时、以及在网络上传输时。

下图是文章的加固顺序，也是攻击者通常会走的路径：从 API server 与 etcd 往里打，再借工作负载逃逸到节点，最后横移到其他服务。

![三层加固与逐层的具体手段：控制平面守住 API server 与 etcd，工作负载守住容器边界与 Pod 间流量，服务网格用 mTLS 身份替代静态 IP 与防火墙。](/images/posts/kubernetes/227-11-ways-not-to-get-hacked/01-hardening-layers.svg)

### 1. 处处 TLS

**每个支持 TLS 的组件都应启用 TLS，以防流量嗅探、验证服务端身份，并在双向 TLS 时验证客户端身份。**

> 注意：某些组件和安装方式可能会在本地端口上启用 HTTP，管理员应熟悉每个组件的设置，识别出潜在的不安全流量。

[来源](https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/#use-transport-level-security-tls-for-all-api-traffic)

[Lucas Käldström](https://docs.google.com/presentation/d/1Gp-2blk5WExI_QR59EUZdwfO2BWLJqa626mK2ej-huo/edit#slide=id.g1e639c415b_0_56) 的这张网络图展示了 TLS 理想情况下应该被应用的位置：master 上每个组件之间，以及 Kubelet 与 API server 之间。[Kelsey Hightower](https://twitter.com/kelseyhightower/) 的经典教程 [Kubernetes The Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way/blob/1.9.0/docs/04-certificate-authority.md) 给出了详细的手工操作步骤，[etcd 的安全模型](https://coreos.com/etcd/docs/latest/op-guide/security.html)文档同样如此。

历史上，给 Kubernetes 节点做自动扩缩很困难：每个节点都需要一把 TLS 密钥来连接 master，而把密钥烤进基础镜像是坏实践。[Kubelet TLS bootstrapping](https://medium.com/@toddrosner/kubernetes-tls-bootstrapping-cf203776abc7) 让新的 kubelet 能够创建证书签名请求（CSR），从而在启动时生成证书。

> 💡 **译注**：为什么 TLS bootstrap 这件事值得单列？因为「节点是弹性资源」和「凭据是长期资产」这两件事天然冲突。如果节点身份靠人工签发并预置到镜像里，扩缩容就得走人工，密钥还会随镜像扩散。让 kubelet 自己申请并被自动批准（或受限自动批准），才能把节点身份变成可撤销、可轮换的短期凭据——这正是后面第 5 条「轮换」能成立的前提。

### 2. 启用最小权限的 RBAC，关闭 ABAC，并监控日志

**基于角色的访问控制（RBAC）为用户对资源的访问（例如对 namespace 的访问）提供了细粒度的策略管理。**

自 1.6 版本起，Kubernetes 的 ABAC（Attribute Based Access Control）已经[被 RBAC 取代](http://kubernetes.io/blog/2017/04/rbac-support-in-kubernetes.html)，不应该在 API server 上启用。改用 RBAC：

```
--authorization-mode=RBAC
```

或者在 GKE 上用这个 flag 关掉它：

```
--no-enable-legacy-authorization
```

关于集群服务的 RBAC 策略，有大量[不错的示例](https://docs.bitnami.com/kubernetes/how-to/configure-rbac-in-your-kubernetes-cluster/)（以及[这些策略合集](https://github.com/uruddarraju/kubernetes-rbac-policies)），还有[官方文档](https://kubernetes.io/docs/admin/authorization/rbac/#role-binding-examples)。而且事情不必到此为止——细粒度的 RBAC 策略可以从审计日志里用 [audit2rbac](https://github.com/liggitt/audit2rbac) 反推出来。

错误或过度宽松的 RBAC 策略，在 Pod 被攻破时就是安全隐患。维持最小权限，并持续评审、改进 RBAC 规则，应该被视为团队开发流程里的「技术债卫生」的一部分。

[审计日志](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)（在 1.10 中为 beta）提供可定制的 API 日志，既能记到 payload 层（例如请求与响应），也能记到 metadata 层。日志级别可以按组织的安全策略调整——[GKE](https://cloud.google.com/kubernetes-engine/docs/how-to/audit-logging#audit_policy) 提供了合理的默认值帮你起步。

对于 get、list、watch 这类读请求，审计日志里只保存请求对象，不保存响应对象。对于涉及敏感数据的请求（如 Secret 和 ConfigMap），只导出 metadata。对于其他所有请求，请求对象与响应对象都会写入审计日志。

别忘了：把这些日志留在集群内部，在集群被攻破时本身就是一种威胁。它们和所有其他安全敏感的日志一样，应该被传输到集群之外，以防在入侵发生时被篡改。

### 3. 为 API server 使用第三方认证

**在一个组织内集中做认证与授权（即单点登录）有助于人员的入职、离职，并让用户权限保持一致。**

把 Kubernetes 与第三方认证提供方（如 Google 或 GitHub）集成，可以利用远端平台的身份保证（其背后有 2FA 之类的机制支撑），并让管理员不必为了增删用户而重新配置 Kubernetes API server。

[Dex](https://github.com/coreos/dex) 是一个 OpenID Connect Identity（OIDC）与 OAuth 2.0 提供方，带可插拔的 connector。Pusher 用[一些定制工具](https://thenewstack.io/kubernetes-single-sign-one-less-identity/)把它又推进了一步，此外还有[若干](https://github.com/negz/kuberos)[辅助工具](https://github.com/micahhausler/k8s-oidc-helper)覆盖略有差异的用例。

### 4. 分离并用防火墙保护 etcd 集群

**etcd 存储状态与 Secret 信息，是 Kubernetes 的关键组件——它应该以区别于集群其余部分的方式被保护。**

对 API server 所用 etcd 的写权限，等价于拿到整个集群的 root；即便是读权限，也能被相当容易地用来提权。

Kubernetes scheduler 会在 etcd 中查找那些还没有节点的 Pod 定义，然后把它找到的 Pod 发给某个可用的 kubelet 去调度。提交的 Pod 的校验由 API server 在写入 etcd 之前完成，因此恶意用户直接写 etcd 就能绕过许多安全机制——例如 PodSecurityPolicy。

etcd 应配置 [peer 与 client TLS 证书](https://github.com/coreos/etcd/blob/master/Documentation/op-guide/security.md)，并部署在专用节点上。为了缓解私钥被窃取并从 worker 节点使用的问题，还可以在网络上把 etcd 与 API server 之外的东西隔开。

> 💡 **译注**：为什么「直接写 etcd」这么致命？因为 Kubernetes 的安全模型是**围绕 API server 这一个入口**构建的：准入控制器、RBAC、schema 校验、审计，全都挂在那条路径上。etcd 却是所有组件的共享事实来源，scheduler、kubelet、controller 都直接从它读状态。绕过 API server 写 etcd，等于绕过全部检查直接伪造集群状态——比如塞进一个 privileged 的 Pod 定义等 scheduler 去捡。这也是本条要把 etcd 放进独立节点、独立网络区的原因。

### 5. 轮换加密密钥

**安全上的一个最佳实践是定期轮换加密密钥与证书，以限制密钥泄露时的「爆炸半径」。**

Kubernetes 会[自动轮换一部分证书](https://kubernetes.io/docs/tasks/tls/certificate-rotation/)（尤其是 kubelet 的客户端与服务端证书），做法是在既有凭据过期时创建新的 CSR。

然而，API server 用来加密 etcd 中值的[对称加密密钥](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/)并不会自动轮换——必须[手工轮换](https://www.twistlock.com/2017/08/02/kubernetes-secrets-encryption/)。这需要 master 访问权限，因此托管服务（如 GKE 或 AKS）会把这个麻烦从运维人员那里抽象掉。

## 第二部分：工作负载

控制平面具备最低可用的安全性之后，集群就能安全运转了。但就像一艘载着潜在危险货物的船，船的「集装箱」必须被保护好，以便在意外事故或入侵发生时把这批货物困住。Kubernetes 的工作负载（Pod、Deployment、Job、Set 等）也是同理——它们在部署时可能是可信的，但如果面向互联网，就总有后续被利用的风险。以最小权限运行工作负载、加固其运行时配置，有助于缓解这一风险。

### 6. 使用 Linux 安全特性与 PodSecurityPolicy

**Linux 内核有一系列相互重叠的安全扩展（capabilities、SELinux、AppArmor、seccomp-bpf），可以被配置为给应用提供最小权限。**

像 [bane](https://github.com/genuinetools/bane) 这样的工具可以帮助生成 AppArmor 配置，[docker-slim](https://github.com/docker-slim/docker-slim#quick-seccomp-example) 可以生成 seccomp 配置，但要当心——在验证这些策略生效后的副作用时，需要一套完整的测试集来走遍应用的所有代码路径。

[PodSecurityPolicy](https://kubernetes.io/docs/concepts/policy/pod-security-policy/) 可以用来强制要求使用安全扩展以及其他 Kubernetes 安全指令。它们提供了 Pod 被提交到 API server 时必须满足的最低契约——包括安全配置、特权标志，以及对 host 网络、进程或 IPC namespace 的共享。

这些指令很重要，因为它们有助于防止容器化进程逃出隔离边界。[Tim Allclair](https://twitter.com/tallclair) 的[示例 PodSecurityPolicy](https://gist.github.com/tallclair/11981031b6bfa829bb1fb9dcb7e026b0) 是一份全面的参考资料，你可以按自己的用例定制。

### 7. 对 YAML 做静态分析

**PodSecurityPolicy 在 API server 处做拒绝，而静态分析可以用在开发工作流里，用来表达一个组织的合规要求或风险偏好。**

敏感信息不应存放在 Pod 类型的 YAML 资源（Deployment、Pod、Set 等）里，敏感的 ConfigMap 与 Secret 应使用 [vault](https://github.com/coreos/vault-operator)（配 CoreOS 的 operator）、[git-crypt](https://github.com/AGWA/git-crypt)、[sealed secrets](https://github.com/bitnami-labs/sealed-secrets) 或[云厂商 KMS](https://cloud.google.com/kms/) 之类的工具加密。

对 YAML 配置做静态分析，可以为运行时安全建立基线。[kubesec](https://kubesec.io/) 会为资源生成风险评分：

```
{
  "score": -30,
  "scoring": {
    "critical": [{
      "selector": "containers[] .securityContext .privileged == true",
      "reason": "Privileged containers can allow almost completely unrestricted host access"
    }],
    "advise": [{
      "selector": "containers[] .securityContext .runAsNonRoot == true",
      "reason": "Force the running image to run as a non-root user to ensure least privilege"
    }, {
      "selector": "containers[] .securityContext .capabilities .drop",
      "reason": "Reducing kernel capabilities available to a container limits its attack surface",
      "href": "/docs/tasks/configure-pod-container/security-context/"
    }]
  }
}
```

而 [kubetest](https://github.com/garethr/kubetest) 是面向 Kubernetes 配置的单元测试框架：

```
#// vim: set ft=python:
def test_for_team_label():
    if spec["kind"] == "Deployment":
        labels = spec["spec"]["template"]["metadata"]["labels"]
        assert_contains(labels, "team", "should indicate which team owns the deployment")

test_for_team_label()
```

这些工具把检查「[左移](https://en.wikipedia.org/wiki/Shift_left_testing)」了（把校验与验证挪到开发周期的更早阶段）。在开发阶段做安全测试，能让用户快速得到反馈：某段代码或配置可能过不了后续的人工或自动检查；这也能降低引入更安全实践时的摩擦。

### 8. 以非 root 用户运行容器

**以 root 运行的容器，其权限常常远超工作负载的实际需要；一旦被攻破，这能帮攻击者把攻击推进得更远。**

容器仍然依赖传统的 Unix 安全模型（称为[自主访问控制](https://www.linux.com/learn/overview-linux-kernel-security-features)，DAC）——一切都是文件，权限授予用户与组。

Kubernetes 没有启用 user namespace。这意味着容器的用户 ID 表映射到宿主机的用户表，在容器内以 root 运行进程，在宿主机上也是以 root 运行。虽然我们有多层安全机制来防止容器逃逸，但在容器内以 root 运行仍然不被推荐。

许多容器镜像用 root 用户来跑 PID 1——如果这个进程被攻破，攻击者就在容器里拿到了 root，任何配置错误都会变得容易得多被利用。

[Bitnami 做了大量工作](https://engineering.bitnami.com/articles/running-non-root-containers-on-openshift.html)，把他们的容器镜像迁移到[非 root 用户](https://github.com/bitnami/bitnami-docker-nginx/blob/b068b8bd01eb2f5a7314c09466724f86aa4548f9/1.12/Dockerfile#L28)（尤其是因为 OpenShift 默认要求如此），这或许能减轻迁移到非 root 容器镜像的负担。

下面这段 PodSecurityPolicy 片段会阻止在容器内以 root 运行进程，也阻止提权到 root：

```
# Required to prevent escalations to root.
allowPrivilegeEscalation: false
runAsUser:
  # Require the container to run without root privileges.
  rule: 'MustRunAsNonRoot'
```

非 root 容器无法绑定 1024 以下的特权端口（这由 `CAP_NET_BIND_SERVICE` 内核 capability 控制），但可以用 Service 来掩盖这一事实。下面这个例子里，虚构的 MyApp 应用在容器内绑定 8443 端口，而 Service 通过把请求代理到 targetPort 来在 443 上暴露它：

```
kind: Service
apiVersion: v1
metadata:
  name: my-service
spec:
  selector:
    app: MyApp
  ports:
  - protocol: TCP
    port: 443
    targetPort: 8443
```

在 user namespace 可用、或者容器运行时里正在推进的[无 root 运行容器](https://rootlesscontaine.rs/)工作落地之前，「必须以非 root 用户运行工作负载」这件事不会改变。

### 9. 使用 NetworkPolicy

**默认情况下，Kubernetes 的网络允许所有 Pod 到 Pod 的流量；这可以用 [Network Policy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 来限制。**

传统服务用防火墙来做限制，防火墙为每个服务使用静态 IP 与端口范围。由于这些 IP 极少变化，它们在历史上被当作一种身份形式。容器则很少有静态 IP——它们被设计成快速失败、快速重新调度，并使用服务发现而不是静态 IP 地址。这些特性意味着防火墙变得远为难以配置和评审。

由于 Kubernetes 把全部系统状态存在 etcd 里，它可以配置动态防火墙——前提是所用的 CNI 网络插件支持。Calico、Cilium、kube-router、Romana 和 Weave Net 都支持 network policy。

需要指出，这些策略是 fail-closed 的，所以这里缺少 podSelector 就会默认成通配：

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
spec:
  podSelector:
```

下面是一个 NetworkPolicy 示例，它拒绝除 UDP 53（DNS）之外的所有出向流量，同时也会阻止入向连接到你的应用。[NetworkPolicy 是有状态的](https://www.weave.works/blog/securing-microservices-kubernetes/)，所以对外请求的响应仍然能回到应用。

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: myapp-deny-external-egress
spec:
  podSelector:
    matchLabels:
      app: myapp
  policyTypes:
  - Egress
  egress:
  - ports:
    - port: 53
      protocol: UDP
  - to:
    - namespaceSelector: {}
```

Kubernetes 的网络策略不能作用于 DNS 名称。这是因为 DNS 可以轮询解析到许多 IP，也可以根据调用方 IP 动态解析，所以网络策略只能作用于固定 IP 或 podSelector（用于动态的 Kubernetes IP）。

最佳实践是先把一个 namespace 的所有流量都拒掉，再逐步添加路由，直到应用能通过其验收测试集。这可能变得很复杂，所以 ControlPlane 拼出了 [netassert](https://github.com/controlplaneio/netassert)——一套面向 DevSecOps 工作流、基于高度并行化 nmap 的网络安全测试工具：

```
k8s: # used for Kubernetes pods
  deployment: # only deployments currently supported
    test-frontend: # pod name, defaults to `default` namespace
      test-microservice: 80  # `test-microservice` is the DNS name of the target service
      test-database: -80     # `test-frontend` should not be able to access test-database’s port 80
      169.254.169.254: -80, -443           # AWS metadata API
      metadata.google.internal: -80, -443  # GCP metadata API

    new-namespace:test-microservice:  # `new-namespace` is the namespace name
      test-database.new-namespace: 80 # longer DNS names can be used for other namespaces
      test-frontend.default: 80
      169.254.169.254: -80, -443           # AWS metadata API
      metadata.google.internal: -80, -443  # GCP metadata API
```

云厂商的 metadata API 是提权的常见来源（正如最近的 [Shopify](https://hackerone.com/reports/341876) [漏洞赏金案例](https://hackerone.com/reports/341876)所示），所以专门测试确认这些 API 在容器网络上被阻断，有助于防范意外的配置错误。

### 10. 扫描镜像并运行 IDS

**Web 服务器给它所连接的网络带来一块攻击面：扫描镜像内已安装的文件能确保不存在攻击者可以用来获得容器远程访问权限的已知漏洞。如果攻击者真的进来了，IDS（Intrusion Detection System，入侵检测系统）能发现他们。**

Kubernetes 通过一系列[准入控制器](https://kubernetes.io/docs/admin/admission-controllers/)闸门来允许 Pod 进入集群，这些闸门作用于 Pod 以及 Deployment 之类的其他资源。这些闸门可以校验每个 Pod 是否准入、或改变它的内容，而且现在支持后端 webhook。

容器镜像扫描工具可以利用这些 webhook，在镜像被部署到集群之前做校验。未通过检查的镜像可以被拒绝准入。

扫描容器镜像中的已知漏洞，可以缩短攻击者利用已披露 CVE 的时间窗口。像 CoreOS 的 [Clair](https://github.com/coreos/clair) 和 Aqua 的 [Micro Scanner](https://github.com/aquasecurity/microscanner) 这样的免费工具，应该在部署流水线里使用，以阻止带有可被利用的高危漏洞的镜像被部署。

像 [Grafeas](https://grafeas.io/) 这样的工具可以存储镜像元数据，以便针对容器的唯一签名（一个[内容可寻址](https://en.wikipedia.org/wiki/Content-addressable_storage)哈希）做持续的合规与漏洞检查。这意味着扫描带该哈希的容器镜像，与扫描生产环境里部署的镜像是同一件事，而且可以持续进行，无需访问生产环境。

未知的零日漏洞永远会存在，因此像 [Twistlock](https://www.twistlock.com/)、[Aqua](https://www.aquasec.com/) 和 [Sysdig Secure](https://sysdig.com/product/secure/) 这样的入侵检测工具应该被部署到 Kubernetes 里。IDS 会检测容器中的异常行为并将其暂停或杀死——[Sysdig 的 Falco](https://github.com/draios/falco) 是一个开源规则引擎，也是进入这一生态的入口。

## 第三部分：未来

安全「云原生演进」的下一阶段看起来是 Service Mesh，尽管落地可能需要时间——迁移意味着把复杂度从应用搬到 mesh 基础设施上，而各组织会很想弄清最佳实践。

### 11. 运行 Service Mesh

**Service Mesh 是由 Envoy、Linkerd 这类高性能「sidecar」代理服务器之间建立的一张加密持久连接网。它带来流量管理、监控与策略能力——全都不需要改动微服务。**

把微服务的安全与网络代码卸载到一套共享的、久经战阵的库上，这件事用 [Linkerd](https://linkerd.io/) 已经能做到了；而 Google、IBM 与 Lyft 推出的 [Istio](https://istio.io/)，在这个领域又添了一个选择。加上用于逐 Pod 密码学身份的 [SPIFFE](https://spiffe.io)，以及[一大堆其他特性](https://istio.io/docs/concepts/what-is-istio/)，Istio 有望简化下一代网络安全的部署。

在「零信任」网络中，可能不再需要传统防火墙或 Kubernetes network policy，因为每一次交互都发生在 mTLS（双向 TLS）之上：这不仅确保双方通信是加密的，也确保双方服务的身份都是已知的。

从传统网络转向云原生安全原则，对持有传统安全思维的人来说不会是件轻松的事；SPIFFE 的 [Evan Gilman](https://twitter.com/evan2645) 写的 [Zero Trust Networking](https://amzn.to/2Gg6Pav) 是进入这个新世界的高度推荐入门读物。

Istio [0.8 LTS](https://istio.io/about/notes/0.8/) 已经发布，项目正快速逼近 1.0 发布。它的稳定性版本模型与 Kubernetes 相同：一个稳定的核心，各个 API 在自己的 alpha/beta 稳定性命名空间下自我标识。可以预期未来几个月 Istio 的采用会上升。

## 结论

云原生应用有了一套更细粒度、更轻量的安全原语，用来锁住工作负载与基础设施。这些工具的能力与灵活性既是福也是祸——在自动化不足的情况下，暴露不安全的工作负载、从而允许逃出容器或其隔离模型，变得更容易了。

可用的防御工具比以往任何时候都多，但必须谨慎以减少攻击面和配置错误的可能。

然而，如果安全拖慢了一个组织功能交付的节奏，它就永远不会成为一等公民。把持续交付的原则应用到软件供应链上，可以让组织在实现合规、持续审计与强制治理的同时不影响业务的底线。

当有一套全面的测试集支撑时，快速迭代安全是最容易的。这靠的是持续安全（Continuous Security）——它是时间点式渗透测试的替代方案：用持续的流水线校验确保组织的攻击面是已知的，风险被持续理解与管理。

这正是 ControlPlane 的行事方式：如果我们可以帮你启动持续安全这个学科、提供 Kubernetes 安全与运维培训，或者与你共同实现一次安全的云原生演进，欢迎[联系我们](https://control-plane.io)。

---

Andrew Martin 是 [@controlplaneio](https://twitter.com/controlplaneio) 的联合创始人，在 [@sublimino](https://twitter.com/sublimino) 上发布关于云原生安全的内容。

## 总结

- **先守住入口，再谈纵深。** API server 是唯一被设计了校验、授权、审计的写入路径，etcd 是所有人共享的事实来源。直接写 etcd 等于伪造集群状态，绕过全部安全机制，所以 etcd 必须独立节点、双向 TLS、加防火墙。
- **默认值几乎都是不安全的。** NetworkPolicy 默认全通、容器默认以 root 跑 PID 1、镜像默认带着未知的旧 CVE。加固的本质就是把这些默认值一条条改掉，并且用 `default-deny` 这种 fail-closed 的策略作为网络起点。
- **自动化的边界要心里有数。** 证书会部分自动轮换，对称加密密钥不会；kubelet TLS bootstrap 让节点身份可以自动签发，但密钥轮换仍需 master 权限。托管服务帮你吃掉的是运维动作，不是责任。
- **能跑 ≠ 安全。** `kubesec` 给出的 -30 分里，`privileged: true` 是 critical，而 `runAsNonRoot`、`capabilities.drop` 只是 advise。这说明很多部门只满足了「它能在集群里跑起来」，距离最小权限还差一整套 securityContext。
- **工具的落点是流水线。** kubesec / kubetest 做左移，netassert 做网络断言，Grafeas 存镜像元数据做持续漏洞校验，Falco 做运行时告警。手工加固的集群一定会随时间腐化，只有嵌进 CI/CD 才能维持。
- **一句话概括：** 安全的「零信任」终局是让每次连接都带身份（mTLS / SPIFFE），而不是靠 IP 和端口范围；在那之前，把上面 11 条当作可以逐项勾选的基线。
