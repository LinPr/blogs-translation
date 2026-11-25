# 用 OPA 与 Gatekeeper 加固 Kubernetes 环境

> 原文标题：Secure your Kubernetes environment with OPA and Gatekeeper
> 原文链接：https://www.cncf.io/blog/2023/10/09/secure-your-kubernetes-environment-with-opa-and-gatekeeper/
> 发布日期：2023-10-09

---

## 核心要点

- OPA 是通用策略引擎，策略用声明式、非图灵完备的 Rego 编写；Gatekeeper 是 Kubernetes 原生的准入控制器，把 OPA 的评估能力接到资源创建与更新的链路上。
- 关键差别在时机：Gatekeeper 在对象落盘之前判定，违规的 Deployment 根本不会被创建，而基于轮询的审计只能事后发现。
- 文章给的实例是「镜像不得早于三个月」：Kubernetes 自己无法在应用 manifest 之前得知镜像的最后推送时间，只能由 ConstraintTemplate 里的 `http.send` 去查 registry API 拿到 `last_updated`。
- 时间阈值在 Rego 里写成纳秒运算：`90 * 24 * 60 * 60 * 1000000000`，与 `time.now_ns()` 同量纲比较。
- 四类典型策略：Pod 安全（禁止特权容器）、命名空间配额、网络策略、自定义业务规则。
- SIGHUP 另外开源了 Gatekeeper Policy Manager，一个只读 Web UI，用来查看集群里 OPA Gatekeeper 策略的执行状态。

## 导读

这篇文章要解决的是一个很具体的合规问题：公司要求集群里的镜像不能超过三个月，可 Kubernetes 在应用 Deployment 之前根本不知道镜像是什么时候推的——这份信息只存在于镜像仓库。作者用这一点把 OPA 与 Gatekeeper 的分工讲清楚了：OPA 负责「策略怎么表达」，Gatekeeper 负责「策略在什么时候生效」，而 Rego 的内建函数 `http.send` 负责把集群外部的事实拉进判定过程。文中给了可直接抄的 ConstraintTemplate 骨架，也留了几个需要你自己补的坑（认证凭据、registry 假设）。读完你会知道这类「需要外部数据才能判断」的准入策略该怎么落地，以及它为什么比事后审计更值钱。

---

本文将介绍 **Open Policy Agent（OPA）与 Gatekeeper 这一强大组合在 Kubernetes 安全中的用法**。
OPA 是一个多用途的策略引擎，而 Gatekeeper 作为准入控制器，把 OPA 的能力延伸到资源创建与更新时实时强制执行策略。

![用 OPA 与 Gatekeeper 加固 Kubernetes 环境](https://www.cncf.io/wp-content/uploads/2023/10/image-8.png)

随着 [Kubernetes](https://kubernetes.io/) 的采用持续增长，**在这类动态的容器编排环境中确保稳固的安全变得越来越关键**。
Kubernetes 提供了一个强大的平台来部署和管理容器化应用，但它也带来了配置管理、访问控制与合规性方面的独特挑战。
为应对这些挑战，**[Open Policy Agent（OPA）](https://www.openpolicyagent.org/) 及其 [Gatekeeper](https://open-policy-agent.github.io/gatekeeper/website/docs/) 扩展已经成为不可或缺的工具**，用来执行策略、加固 Kubernetes 的安全。

### 什么是 Open Policy Agent（OPA）？

**Open Policy Agent**（OPA）**是一个开源、通用的策略引擎，让你能在技术栈的各个部分一致地定义、管理并执行策略**。
OPA **使用一种声明式、非图灵完备的策略语言**，名为 **[Rego](https://www.openpolicyagent.org/docs/latest/policy-language/)**，因此可以用人类可读的形式表达复杂的策略。
它的通用性使它适用于很广的场景，从微服务授权到云安全，尤其是 Kubernetes 的策略执行。
这种通过 Rego 表达出来的灵活性，让 OPA 在**依据特定业务逻辑、需求和法规生成定制规则时成为一件出色的工具**。

### 为 Kubernetes 引入 Gatekeeper

**Gatekeeper 是 Kubernetes 原生的[准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)，它把 OPA 的能力扩展到 Kubernetes 集群**。
通过把 OPA 的策略引擎与 Kubernetes 的准入控制机制结合起来，Gatekeeper **在 Kubernetes 资源的创建和更新操作中执行策略**。
这为组织提供了**一种强大的方式，自动校验并强制实施期望的配置、安全最佳实践与合规要求**。

{{< figure src="/images/posts/cncf/557-secure-your-kubernetes-environment-with-opa-and-gatekeeper/01-admission-flow.svg"
    caption="一次 apply 的必经之路：请求先进入 kube-apiserver 的准入链，再由 Gatekeeper 的 webhook 把对象交给 Rego 评估；只有 allow 的结果才会落进 etcd，deny 则在 API 层直接返回拒绝原因。" >}}

值得注意的是，**[SIGHUP](https://sighup.io/) 还开发了一个开源工具 [Gatekeeper Policy Manager](https://github.com/sighupio/gatekeeper-policy-manager)**。这个工具**提供一个简单的只读 Web UI**，**用于**帮助集群管理员**查看 Kubernetes 集群中 OPA Gatekeeper 策略的状态**。

![SIGHUP Gatekeeper Policy Manager 界面：查看约束（Constraint）的执行状态](https://www.cncf.io/wp-content/uploads/2023/10/image-10.png)

> 💡 **译注**：为什么策略语言要强调「非图灵完备」？这不是能力不足，而是刻意的工程取舍。Rego 不允许写无限循环，因此任何一条策略的评估都保证能终止、耗时可估算——这是把策略放进请求关键路径（准入链）里的前提。代价是 Rego 自己没法读取集群外的信息，所以像「镜像最后一次推送时间」这类事实只能通过 `http.send`、`time.now_ns` 这类内建函数显式拉取。反过来说，一旦策略里出现了外部调用，它就从纯计算变成了有网络依赖的远程调用，评估延迟与可用性必须一并考虑。

### 使用 Gatekeeper 的主要收益

***策略执行（Policy Enforcement）***：Gatekeeper 让组织能够定义符合自身安全要求的自定义策略。
这包括校验资源配置、检查是否满足监管标准，以及强制执行最佳实践。

***实时控制（Real-time Control）***：由于 Gatekeeper 充当准入控制器，策略是实时评估的，违规资源无法被部署。
这个即时的反馈闭环提升了 Kubernetes 集群的安全水平。

***统一与一致（Uniformity and Consistency）***：Gatekeeper 通过在所有命名空间与所有集群上应用同一套策略，保证资源配置的统一与一致。这有助于避免配置错误，降低安全事件的风险。

***灵活性（Flexibility）***：OPA 的 Rego 语言提供了一种灵活、表达力强的策略编写方式。
这让组织可以把策略适配到自己的用例与安全要求上，对 Kubernetes 环境拥有更强的控制力。

### Gatekeeper 策略的常见用例

***Pod 安全策略（Pod Security Policies）***：Gatekeeper 可以执行特定的 Pod 安全策略，例如要求使用特定的 security context 约束，或阻止特权容器。

***命名空间配额（Namespace Quotas）***：组织可以定义策略，在命名空间上强制资源配额，防止资源滥用并保证公平分配。

***网络策略（Network Policies）***：Gatekeeper 可以强制执行网络策略，控制 Pod 之间的通信，按已定义的规则限制访问。

***自定义业务规则（Custom Business Rules）***：Gatekeeper 允许组织定义与自身安全、合规和运营需求相匹配的自定义策略。

### 实操示例

为了展示 OPA Gatekeeper 的灵活性，我们来看一个实际用例。
请注意，这只是一个用于举例说明的示例，部署到生产环境之前应当做仔细评估。

假设你的公司有一条合规要求：集群中 Deployment 所使用的容器镜像不能早于三个月，否则部署必须被拒绝。
而 Kubernetes 缺乏在应用 Deployment manifest **之前**判定镜像最后推送时间的能力。

幸运的是，Gatekeeper 可以帮上忙。
下面是用 [ConstraintTemplate CRD](https://open-policy-agent.github.io/gatekeeper/website/docs/constrainttemplates/) 加上必要的 Rego 代码来实现这项校验的写法（假设以 *docker hub* 作为参照的镜像仓库）：

（原文此处以代码截图给出，以下按截图转写。）

```yaml
apiVersion: templates.gatekeeper.sh/v1beta1
kind: ConstraintTemplate
metadata:
  name: rejectoldimage
spec:
  crd:
    spec:
      names:
        kind: RejectOldImage
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package main
        default allow = false
        image := input.review.object.spec.template.spec.containers[_].image

        splitImage(image) = [namespace, imageName] {
            imageParts := split(image, "/")
            namespace = imageParts[0]
            imageNameWithVersion := imageParts[1]
            imageName = split(imageNameWithVersion, ":")[0]
        }

        allow {
            #image := input.review.object.spec.template.spec.containers[_].image
            [namespace, imageName] = splitImage(image)
            url := sprintf("https://hub.docker.com/v2/namespaces/%s/repositories/%s", [namespace, imageName])
            print("url", url)

            response := http.send({
                "method": "GET",
                "url": url,
                "headers": {
                    "Authorization": "Bearer TOKEN_HERE",
                    "Cookie": "CSRF_TOKEN_HERE"
                },
            })
            response.status_code == 200
            last_updated_time_ns := time.parse_rfc3339_ns(response.body.last_updated)
            current_time_ns := time.now_ns()
            three_months_ago_ns := current_time_ns - (90 * 24 * 60 * 60 * 1000000000)
            last_updated_time_ns > three_months_ago_ns
        }

        # Main rule
        main {
            allow
        }

        # Define violation for denied Pods
        violation[{"msg": msg}] {
            not allow
            # msg = "Pods are not allowed by default, unless the container images has been pushed less than 3 month ago"
            msg = sprintf("Container image '%v' is too old.", [image])
        }
```

> 💡 **译注**：这段代码里有几个容易被忽略但会直接决定成败的细节。`splitImage` 硬编码了 `namespace/name` 两段式的镜像名，因此 `nginx` 这类不带命名空间的官方镜像会在 `imageParts[1]` 处越界，实际上需要补齐 `library/` 前缀；`Authorization` 与 `Cookie` 是占位符，实际要用 Docker Hub 的 token 或换成私有 registry 的 API；`http.send` 在准入链里是同步阻塞的，registry 慢就等于 apply 慢，生产环境应当配合 OPA 的 decision cache 或改用离线同步的元数据。另外 `violation` 的默认消息写的是 Pod，而这里的 `input` 取的是 Deployment 的 `spec.template.spec`，措辞与对象类型并不一致——这是个无害但会让人困惑的小瑕疵。

### 结语

在 Kubernetes 环境中，维持稳固的安全与合规对于保护应用和数据至关重要。
**Open Policy Agent（OPA）与 Gatekeeper 提供了一条强大的途径来执行策略、加固 Kubernetes 的安全。**
借助 OPA 灵活的策略语言与 Gatekeeper 的准入控制能力，组织可以更有把握地消减风险、避免配置错误，并确保符合安全最佳实践。

随着 Kubernetes 生态持续演进，**把 OPA 与 Gatekeeper 作为安全策略的组成部分来采纳，将是维持一个安全、有韧性的 Kubernetes 环境的关键**。
有了这些工具，组织可以在把安全放在运营首位的同时，充分释放 Kubernetes 的潜力。

---

## 总结

- **分工要分清。** OPA 是策略引擎（Rego + 评估），Gatekeeper 是它在 Kubernetes 里的接入层（CRD + admission webhook）。把两者混为一谈，会在排查「策略没生效」时找错方向：先看 webhook 是否注册、再看 Constraint 是否匹配到对象，最后才看 Rego。
- **准入控制的价值在「之前」。** 同样的规则写成定时审计脚本，只能告诉你已经有一批违规对象在跑；写成 Gatekeeper 策略，违规对象压根创建不出来。代价是策略进入关键路径，必须考虑延迟与失败模式（webhook 不可用时是 fail-open 还是 fail-closed）。
- **需要外部事实的策略要格外小心。** 本文的镜像年龄校验依赖 `http.send` 同步查询 registry，这既是它比原生校验强的地方，也是它最脆弱的地方：网络抖动、凭据过期、API 限流都会直接变成 apply 失败。
- **示例代码是骨架，不是成品。** 镜像名解析假设 `namespace/name` 两段式、凭据是占位符、消息文案与实际对象类型不匹配——三处都需要按自己的 registry 与资源类型改写。
- **可观测性别漏掉。** SIGHUP 的 Gatekeeper Policy Manager 解决的是「现在哪些约束在生效、哪些对象违规」这个运维视角的问题；策略写完不看得见状态，等于没有运维闭环。
