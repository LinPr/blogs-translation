# Kubernetes 准入控制器（Admission Controller）指南

> 原文标题：A Guide to Kubernetes Admission Controllers
> 原文链接：https://kubernetes.io/blog/2019/03/21/a-guide-to-kubernetes-admission-controllers/
> 发布日期：2019-03-21

---

## 核心要点

- 准入控制器是**拦截已认证 API 请求的插件**，只有两个动作：改写请求对象（mutating）或拒绝请求（validating）；顺序固定为先 mutating 后 validating。
- validating webhook 看到的是**最终会写入 `etcd` 的那个版本**，因此在 validating 阶段做策略判断最可靠。
- 启用方式：**1.10 起旧的 `--admission-control` 已被弃用**，改用 `--enable-admission-plugins`；Kubernetes 推荐的默认清单共 10 个插件，含 `MutatingAdmissionWebhook`、`ValidatingAdmissionWebhook`。
- `ValidatingAdmissionWebhooks` 与 `MutatingAdmissionWebhooks` 在 **1.13 时仍是 beta**，它们本身不含策略逻辑，决策来自集群内某个服务的 REST 端点。
- webhook 必须走 HTTPS，且证书 CN 必须匹配 `<service-name>.<namespace>.svc`；webhook 配置里**不能指定端口，恒为 443**，所以要用 Service 把 443 映射到容器的 8443。
- 反例很有说服力：容器默认以 root 运行，而 2019 年的 runC 漏洞（CVE-2019-5736）只有在容器以 root 运行时才能被利用——这正是 mutating webhook 补默认值的价值。

## 导读

Kubernetes 的很多"内置行为"其实不是写死在 apiserver 里的，而是由准入控制器插件实现的；这篇文章把这条链路拆开讲清楚：请求进来之后先被谁改写、再被谁否决、最后写进 `etcd` 的是什么。除了概念，它给出了一套完整可运行的示例——写一个 mutating webhook，在 pod 没有显式指定时把 `runAsNonRoot` 设为 true、`runAsUser` 设为 1234，并演示三种 pod 的三种结果（补默认值、显式放行、拒绝冲突配置）。读完你能自己判断策略该放在哪一阶段，也能照着示例搭出一个最小的 webhook 服务。

---

Kubernetes 大大提升了生产环境中后端集群的速度与可管理性。凭借灵活性、可伸缩性和易用性，Kubernetes 已成为容器编排器事实上的标准。Kubernetes 还提供了一系列用于保护生产工作负载的特性。较新引入的安全特性是一组被称为"[准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)"的插件。要使用 Kubernetes 中一些更高级的安全特性，必须启用准入控制器，例如在整个 namespace 上强制执行安全配置基线的 [pod security policies](https://kubernetes.io/docs/concepts/policy/pod-security-policy/)。下面这些必备的技巧与提示，将帮助你利用准入控制器充分发挥 Kubernetes 中这些安全能力的作用。

## 什么是 Kubernetes 准入控制器？

简而言之，Kubernetes 准入控制器是管理并强制约束集群使用方式的插件。可以把它们看作守门人，拦截（已认证的）API 请求，并可能修改请求对象，或者干脆拒绝请求。准入控制过程分为两个阶段：先执行 **mutating（改写）** 阶段，再执行 **validating（校验）** 阶段。因此，准入控制器可以充当 mutating 控制器、validating 控制器，或者两者的组合。例如，**LimitRanger** 准入控制器既可以给 pod 补上默认的 resource requests 与 limits（mutating 阶段），也可以校验显式设置了资源配置的 pod 不超过 **LimitRange 对象**中指定的每 namespace 上限（validating 阶段）。

下图示意一个写请求进入 apiserver 后经过的准入链路：

{{< figure src="/images/posts/kubernetes/269-a-guide-to-kubernetes-admission-controllers/01-admission-phases.svg" caption="准入控制的两个阶段：先由 mutating 控制器补默认值或改写对象，再由 validating 控制器校验最终形态，通过后才写入 etcd。" >}}

值得指出的是，Kubernetes 运行时的一些方面，很多用户以为它们是内置行为，实际上是由准入控制器管理的。例如，当一个 namespace 被删除、随后进入 `Terminating` 状态时，正是 [`NamespaceLifecycle`](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#namespacelifecycle) 准入控制器阻止了在此 namespace 中创建任何新对象。

Kubernetes 自带的 30 多个准入控制器中，有两个因为几乎无限的可扩展性而扮演特殊角色——`ValidatingAdmissionWebhooks` 与 `MutatingAdmissionWebhooks`，截至 Kubernetes 1.13，两者都处于 beta 状态。我们将仔细考察这两个准入控制器，因为它们自身并不实现任何策略决策逻辑。相应的动作来自集群内某个服务的 REST 端点（即 *webhook*）。这种方式把准入控制逻辑与 Kubernetes API server 解耦，从而允许用户实现自定义逻辑，在 Kubernetes 集群中的资源被创建、更新或删除时执行。

这两类准入控制器 webhook 的区别基本一目了然：mutating 准入 webhook 可以修改对象，validating 准入 webhook 不行。不过，即使是 mutating 准入 webhook 也可以拒绝请求，从而以 validating 的方式行事。与 mutating 相比，validating 准入 webhook 有两个主要优势：第一，出于安全原因，可能希望禁用 `MutatingAdmissionWebhook` 准入控制器（或施加更严格的 RBAC 限制，规定谁可以创建 `MutatingWebhookConfiguration` 对象），因为它可能带来令人困惑甚至危险的副作用。第二，如上一张图所示，validating 准入控制器（以及其上的 webhook）在任何 mutating 控制器之后运行。因此，validating webhook 看到的请求对象，就是最终会被持久化到 `etcd` 的版本。

启用的准入控制器集合通过向 Kubernetes API server 传参来配置。注意旧的 **--admission-control** 参数在 1.10 中已被弃用，由 **--enable-admission-plugins** 取代。

```
--enable-admission-plugins=ValidatingAdmissionWebhook,MutatingAdmissionWebhook
```

Kubernetes 推荐默认启用以下准入控制器：

```
--enable-admission-plugins=NamespaceLifecycle,LimitRanger,ServiceAccount,DefaultStorageClass,DefaultTolerationSeconds,MutatingAdmissionWebhook,ValidatingAdmissionWebhook,Priority,ResourceQuota,PodSecurityPolicy
```

准入控制器的完整列表及说明见[官方 Kubernetes 参考文档](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#what-does-each-admission-controller-do)。本文只讨论基于 webhook 的准入控制器。

## 为什么需要准入控制器？

准入控制器在 Kubernetes 中有多种用途，主要围绕**安全**、**治理**和**配置管理**三个方向。

### 安全

准入控制器可以通过在整个 namespace 或整个集群上强制推行一套合理的安全基线来提升安全性。内置的 `PodSecurityPolicy` 准入控制器或许是其中最典型的例子；举例来说，它可用于禁止容器以 root 运行，或确保容器的根文件系统始终以只读方式挂载。更多可以通过自定义的、基于 webhook 的准入控制器实现的用例包括：

- 只允许从企业已知的特定 registry 拉取镜像，拒绝未知的镜像 registry。
- 拒绝不符合安全标准的 deployment。例如，使用 `privileged` 标志的容器可以绕过大量安全检查。这种风险可以通过基于 webhook 的准入控制器来缓解：要么拒绝这类 deployment（validating），要么覆盖 `privileged` 标志并将其设为 `false`。

---

### 治理

准入控制器让你能够强制遵守某些实践，例如具备良好的 labels、annotations、资源限制或其他设置。常见场景包括：

- 对不同对象强制校验 label，确保各类对象使用了正确的 labels，比如每个对象都被归属到某个团队或项目，或者每个 deployment 都指定了 app label。
- 自动为对象添加 annotations，例如为"dev"的 deployment 资源标注正确的成本中心。

---

### 配置管理

准入控制器让你能够校验集群中运行对象的配置，阻止明显的配置错误进入集群。准入控制器在发现并修复未使用语义化 tag 的镜像方面很有用，例如：

- 自动添加或校验资源限制，
- 确保 pod 上添加了合理的 labels，或者
- 确保生产 deployment 中使用的镜像引用不是 `latest` tag，也不是带 `-dev` 后缀的 tag。

这样一来，准入控制器与策略管理就能帮助应用在不断变化的管控环境中保持合规。

## 示例：编写并部署一个准入控制器 webhook

为了说明如何利用准入控制器 webhook 建立自定义安全策略，我们来看一个例子，它针对 Kubernetes 的一个短板：它的许多默认值都以易用和减少摩擦为优化目标，有时会牺牲安全性。其中一个设置是容器默认允许以 root 运行（在没有任何额外配置、Dockerfile 中也没有 `USER` 指令时，确实会这样运行）。尽管容器在一定程度上与底层主机隔离，但以 root 运行容器确实会提高你的部署的风险面——应当作为众多[安全最佳实践](https://www.stackrox.com/post/2018/12/6-container-security-best-practices-you-should-be-following/)之一加以避免。例如，[最近暴露的 runC 漏洞](https://www.stackrox.com/post/2019/02/the-runc-vulnerability-a-deep-dive-on-protecting-yourself/)（[CVE-2019-5736](https://nvd.nist.gov/vuln/detail/CVE-2019-5736)）只有在容器以 root 运行时才能被利用。

你可以使用自定义的 mutating 准入控制器 webhook 来应用更安全的默认值：除非显式请求，我们的 webhook 将确保 pod 以非 root 用户运行（如果没有显式指定，我们会分配用户 ID 1234）。注意，这一设置并不会阻止你在集群中部署任何工作负载，包括那些合理需要以 root 运行的工作负载。它只是要求你在 deployment 配置中显式开启这一风险更高的模式，而对其他所有工作负载默认使用非 root 模式。

完整代码以及部署说明见配套的 [GitHub 仓库](https://github.com/stackrox/admission-controller-webhook-demo)。这里我们只强调 webhook 工作方式中几个更微妙的方面。

## Mutating Webhook 配置

mutating 准入控制器 webhook 通过在 Kubernetes 中创建 `MutatingWebhookConfiguration` 对象来定义。在我们的示例中，使用如下配置：

```
apiVersion: admissionregistration.k8s.io/v1beta1
kind: MutatingWebhookConfiguration
metadata:
  name: demo-webhook
webhooks:
  - name: webhook-server.webhook-demo.svc
    clientConfig:
      service:
        name: webhook-server
        namespace: webhook-demo
        path: "/mutate"
      caBundle: ${CA_PEM_B64}
    rules:
      - operations: [ "CREATE" ]
        apiGroups: [""]
        apiVersions: ["v1"]
        resources: ["pods"]
```

该配置定义了一个 `webhook webhook-server.webhook-demo.svc`，并指示 Kubernetes API server 在每次创建 pod 时，向 `/mutate` URL 发出 HTTP POST 请求，咨询 `webhook-demo` namespace 中的 `webhook-server` 服务。要让该配置生效，必须满足若干前置条件。

## Webhook REST API

Kubernetes API server 向给定的服务与 URL 路径发出 HTTPS POST 请求，请求体是 JSON 编码的 [`AdmissionReview`](https://github.com/kubernetes/api/blob/master/admission/v1beta1/types.go#L29)（已设置 `Request` 字段）。响应同样应是 JSON 编码的 `AdmissionReview`，这次设置 `Response` 字段。

我们的示例仓库包含一个[函数](https://github.com/stackrox/admission-controller-webhook-demo/blob/master/cmd/webhook-server/admission_controller.go#L132)，它处理序列化/反序列化的样板代码，让你可以专注于实现对 Kubernetes API 对象做操作的逻辑。在示例中，实现准入控制逻辑的函数叫 `applySecurityDefaults`，可以在 `/mutate` URL 上以如下方式搭起一个服务该函数的 HTTPS server：

```
mux := http.NewServeMux()
mux.Handle("/mutate", admitFuncHandler(applySecurityDefaults))
server := &http.Server{
  Addr:    ":8443",
  Handler: mux,
}
log.Fatal(server.ListenAndServeTLS(certPath, keyPath))
```

注意，为了让服务无需提升权限即可运行，我们让 HTTP server 监听 8443 端口。Kubernetes 不允许在 webhook 配置中指定端口，它总是假定使用 HTTPS 的 443 端口。不过，既然无论如何都需要一个 service 对象，我们可以很容易地把 service 的 443 端口映射到容器的 8443 端口：

```
apiVersion: v1
kind: Service
metadata:
  name: webhook-server
  namespace: webhook-demo
spec:
  selector:
    app: webhook-server  # specified by the deployment/pod
  ports:
    - port: 443
      targetPort: webhook-api  # name of port 8443 of the container
```

> 💡 **译注**：这里"不能指定端口、恒为 443"是最容易卡住人的一处。原因是 apiserver 只认 `clientConfig.service` 里的 `name`/`namespace`/`path`，HTTPS 端口被硬编码为 443，所以必须用 Service 做一次 443 → targetPort 的转换；而让 webhook 容器以非 root 用户跑 8443 而不是 443，是为了避免 `NET_BIND_SERVICE` 特权。另外 `caBundle` 里的 CA 必须能验证 webhook 的证书，且证书 CN/SAN 要等于 `<service>.<namespace>.svc`——用 `localhost` 自签证书是行不通的，apiserver 按这个名字校验。

## 对象修改逻辑

在 mutating 准入控制器 webhook 中，修改是通过 [JSON patch](https://tools.ietf.org/html/rfc6902) 完成的。尽管 JSON patch 标准包含大量远超本文讨论范围的细节，示例中的 Go 数据结构及其用法应该能让读者对 JSON patch 的工作方式有一个不错的初步认识：

```
type patchOperation struct {
  Op    string      `json:"op"`
  Path  string      `json:"path"`
  Value interface{} `json:"value,omitempty"`
}
```

要把 pod 的 `.spec.securityContext.runAsNonRoot` 字段设为 true，我们构造如下的 `patchOperation` 对象：

```
patches = append(patches, patchOperation{
  Op:    "add",
  Path:  "/spec/securityContext/runAsNonRoot",
  Value: true,
})
```

## TLS 证书

由于 webhook 必须通过 HTTPS 提供服务，我们需要为 server 准备合适的证书。这些证书可以自签名（更准确地说，是由自签名 CA 签发），但我们需要让 Kubernetes 在与 webhook server 通信时使用对应的 CA 证书。此外，证书的通用名（CN）必须与 Kubernetes API server 使用的服务名匹配，对内服务而言这个格式是 `<service-name>.<namespace>.svc`，在本例中即 `webhook-server.webhook-demo.svc`。由于自签名 TLS 证书的生成方法在网上有充分文档，我们直接引用示例中的[shell 脚本](https://github.com/stackrox/admission-controller-webhook-demo/blob/master/deployment/generate-keys.sh)。

前面展示的 webhook 配置中包含占位符 `${CA_PEM_B64}`。在创建该配置之前，我们需要把这一部分替换为 CA 证书经 Base64 编码的 PEM 内容。可以用 `openssl base64 -A` 命令完成。

## 测试 webhook

在部署并配置好 webhook server（可以通过运行仓库中的 ./deploy.sh 脚本完成）之后，就该测试并验证 webhook 确实履行职责了。仓库包含[三个示例](https://github.com/stackrox/admission-controller-webhook-demo/tree/master/examples)：

- 一个未指定 security context 的 pod（`pod-with-defaults`）。我们期望该 pod 以非 root、用户 ID 1234 运行。
- 一个指定了 security context、显式允许以 root 运行的 pod（`pod-with-override`）。
- 一个配置相互冲突的 pod，它声明必须以非 root 运行，但用户 ID 却是 0（`pod-with-conflict`）。为了展示对对象创建请求的拒绝，我们扩展了准入控制逻辑，拒绝这类明显错误的配置。

通过运行 `kubectl create -f examples/<name>.yaml` 创建其中之一。在前两个示例中，你可以通过查看日志确认 pod 以哪个用户 ID 运行，例如：

```
$ kubectl create -f examples/pod-with-defaults.yaml
$ kubectl logs pod-with-defaults
I am running as user 1234
```

在第三个示例中，对象创建应被拒绝，并给出相应的错误信息：

```
$ kubectl create -f examples/pod-with-conflict.yaml
Error from server (InternalError): error when creating "examples/pod-with-conflict.yaml": Internal error occurred: admission webhook "webhook-server.webhook-demo.svc" denied the request: runAsNonRoot specified, but runAsUser set to 0 (the root user)
```

也欢迎用你自己的负载来做测试。当然，你还可以进一步试验：修改 webhook 的逻辑，观察改动如何影响对象创建。如何试验这些改动的更多信息见[仓库的 readme](https://github.com/stackrox/admission-controller-webhook-demo/blob/master/README.md)。

## 小结

Kubernetes 准入控制器在安全方面提供了显著优势。深入了解两个强大的示例并配合现成可用的代码，将有助于你开始利用这些强大的能力。

## 参考资料

- <https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/>
- <https://docs.okd.io/latest/architecture/additional_concepts/dynamic_admission_controllers.html>
- <https://kubernetes.io/blog/2018/01/extensible-admission-is-beta/>
- <https://medium.com/ibm-cloud/diving-into-kubernetes-mutatingadmissionwebhook-6ef3c5695f74>
- <https://github.com/kubernetes/kubernetes/blob/v1.10.0-beta.1/test/images/webhook/main.go>
- <https://github.com/istio/istio>
- <https://www.stackrox.com/post/2019/02/the-runc-vulnerability-a-deep-dive-on-protecting-yourself/>

---

## 总结

- **阶段顺序决定了策略该放在哪**：mutating 先跑、validating 后跑，所以"拒绝"类策略放在 validating 才看到最终对象；如果你把拒绝逻辑放在 mutating webhook 里，它会和同一个 webhook 的改写动作纠缠在一起，排障时很难分辨是谁否决了请求。
- **准入 ≠ 认证 ≠ RBAC**：准入控制器只能看到已通过认证与授权的请求，它管的是"这个对象长什么样"，不是"这个人能不能做这件事"。
- **默认值不等于安全**：容器默认以 root 运行，这个默认值本身没问题（老工作负载要靠它跑），问题是没有地方统一把它收窄。mutating webhook 的正确用法是"给没显式声明的人一个安全默认值，同时不阻断显式声明的人"——示例里 1234 这个用户 ID 就是这个思路。
- **证书是最常见的翻车点**：443 硬编码、CN 必须是 `<service>.<namespace>.svc`、`caBundle` 必须是对应 CA 的 Base64 PEM，三者任一不对，表现都是"创建 pod 时报 internal error"，而不是明确的 TLS 错误。
- **文中的 API 版本会过期**：`admissionregistration.k8s.io/v1beta1`、`PodSecurityPolicy`、`--admission-control` 在后续版本中都已变更或被移除（PSP 在 1.25 移除）。照抄示例时请先核对你所用版本的 API 与准入控制措施：现代替代方案是 `admissionregistration.k8s.io/v1` 加上 ValidatingAdmissionPolicy / Pod Security Admission。
