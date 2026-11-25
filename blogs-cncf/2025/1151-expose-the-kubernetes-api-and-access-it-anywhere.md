# 暴露 Kubernetes API，并从任何地方访问它

> 原文标题：Expose the Kubernetes API and access it anywhere
> 原文链接：https://www.cncf.io/blog/2025/03/12/expose-the-kubernetes-api-and-access-it-anywhere/
> 发布日期：2025-03-12
> 原文作者：Joel Hans

---

## 核心要点

- 通过一个 `AgentEndpoint` CRD 就能给 Kubernetes API Server 加上公网入口，kubectl 照常使用，不必退回 `kube-proxy` 加 `curl` 的方式。
- 入口侧终止 TLS，集群侧由 Operator 的 agent 建立常驻出站连接，因此不需要额外铺 VPC 对等或 VPN。
- 集群原有的 RBAC/AuthN/AuthZ 完全保留：默认的 `system:anonymous` 会被拒成 403，必须用 service account token 显式授权。
- 每个 API 请求都是一次普通 HTTP 调用（例如 `kubectl get pods` 等价于 `GET /api/v1/namespaces/default/pods?limit=500`），因此可以在边缘侧直接观测与审计。
- Traffic Policy 的 `restrict-ips` 可以在请求到达集群之前按 CIDR 拒绝，形成 RBAC 之外的第二道控制。
- 同一份 manifest 只需替换 hostname 就能复制到所有集群，扩缩成本远低于逐集群搭 VPN。

## 导读

这篇文章回答一个很具体的运维问题：人不在集群所在网络里，怎么用 kubectl 直接管它，而又不引入 VPC 对等、跳板机或 VPN。作者用 ngrok 的开源 Kubernetes Operator 演示了完整路径：先建 service account 并绑定权限拿到 token，再用 Helm 装 Operator，然后 apply 一个 `AgentEndpoint` CRD 把 `kubernetes` service 暴露出去，最后改 kubeconfig 的 server 字段并切到新 context。文章还用 `curl` 撞了一次 403 来证明 RBAC 依然生效，并展示了如何用 Traffic Inspector 看请求、用 Traffic Policy 限制来源 IP。

---

从任何地方、跨任何网络访问你的集群的 Kubernetes API，是一个很有力的杠杆。如果你还能做到不铺设或扩展更多乱七八糟的网络——比如 VPC 或 VPN——那就更好了。

让我展示一下[开源 Kubernetes Operator](https://github.com/ngrok/ngrok-operator)是如何做到这一点的，它让你可以：

1. 用一个 CRD 就为你的 K8s API 加上入口
2. 依然用 kubectl 做管理任务，而不必退让到 [kube proxy 加 curl](https://kubernetes.io/docs/tasks/administer-cluster/access-cluster-api/#directly-accessing-the-rest-api)
3. 继续使用你现有的 RBAC/AuthN/AuthZ
4. 不往集群里再部署更多服务，就能加上可观测性与流量管理

你会从配置基于 token 的 RBAC 开始（如果你还没有的话），然后安装 ngrok 的 K8s Operator，应用 `AgentEndpoint` CRD，再把它推到下一个层次。

## 动手之前：先搞定 RBAC！

我假设你已经有一个想远程访问的 K8s 集群。如果没有，或者你想以概念验证的方式试一下这个功能，[minikube](https://minikube.sigs.k8s.io/docs/) 永远是很好的起点。

说到认证，无论从功能角度还是安全最佳实践角度，正确的认证（AuthN）与授权（AuthZ）都是远程访问 Kubernetes API 的必要条件。大多数 K8s 集群的默认 RBAC 配置不会允许你从外部访问 API 资源，因为它会把你归到 `system:anonymous` 角色，而这个角色连查看或列出集群状态的特权都没有。为远程访问引导 RBAC 的一种方式是创建一个具备适当授权的 [service account](https://kubernetes.io/docs/reference/access-authn-authz/authentication/#service-account-tokens)。

```bash
kubectl create serviceaccount ngrok
```

用 [ClusterRoleBinding](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#default-roles-and-role-bindings) 给你新建的 service account 一些权限。为了简单起见、也为了让 ngrok 发挥全部能力，`admin` ClusterRole 会很有用——如果你是给团队里其他人配这个，可能应该用 `edit` 或 `view`。

```bash
kubectl create rolebinding ngrok-admin-binding --clusterrole=admin --serviceaccount=default:ngrok --namespace=default
```

用这个新的 service account 用户和一个 token 更新你的 kubectl 配置文件。

```bash
kubectl config set-credentials ngrok --token $(kubectl create token ngrok)
```

对于你 Kubernetes 集群的安全 AuthN/AuthZ 来说，这还不是终极方案，但足以让你走完基础配置。

## 配置 ngrok Kubernetes Operator

如果你还没有 ngrok 账号，先去[免费注册一个](https://dashboard.ngrok.com/signup)，然后[预留一个域名](https://dashboard.ngrok.com/domains/new)——随便输入一个字符串，再从下拉框里选一个顶级域，比如 `.ngrok.app`。记下这个域名——后文我会用 `<YOUR_NGROK_DOMAIN>` 指代它。ngrok 还会在 agent 侧为你生成证书并终止 TLS。

现在你可以安装 ngrok 的[开源 Kubernetes Operator](https://github.com/ngrok/ngrok-operator)了，它会把 agent 放进你的集群，用单个 CRD 和原生工具提供入口、可观测性与流量管理。

先设几个环境变量，让后面用 Helm 更省事——在[仪表盘里取你的 ngrok authtoken](https://dashboard.ngrok.com/get-started/your-authtoken)，然后[为这次部署创建一个新的 API key](https://dashboard.ngrok.com/api-keys)，把两者放进环境变量。

```bash
export NGROK_AUTHTOKEN=<YOUR_NGROK_AUTHTOKEN>
export NGROK_API_KEY=<YOUR_NGROK_API_KEY>
```

用 Helm 把 ngrok Kubernetes Operator 安装到 `ngrok-operator` 命名空间。

```bash
helm install ngrok-operator ngrok/ngrok-operator \
  --namespace ngrok-operator \
  --create-namespace \
  --set credentials.apiKey=$NGROK_API_KEY \
  --set credentials.authtoken=$NGROK_AUTHTOKEN \
  --set useExperimentalGatewayApi=true
```

等集群一会儿，然后确认 `ngrok-operator-manager` 和 `ngrok-operator-agent` 两个 Pod 都在运行且就绪。

```bash
kubectl get pods -n ngrok-operator
```

```
NAME                                  	   READY     STATUS	   RESTARTS   AGE
ngrok-operator-agent-576468c9f7-2crdm 	   1/1 	Running   0      	 29s
ngrok-operator-manager-6d8bc67559-82zwt   1/1 	Running   0      	 29s
```

## 用 ngrok 暴露集群的 K8s API

给 `default` 命名空间里的 `kubernetes` service 打上注解，声明后端是一个 HTTPS upstream。

```bash
kubectl -n default annotate service kubernetes 'k8s.ngrok.com/app-protocols={"https":"https"}'
```

创建一个名为 `expose-k8s-api.yaml` 的文件，内容如下，把 `<YOUR_NGROK_DOMAIN>` 替换成你之前预留的那个域名。这就是我们的新 `AgentEndpoint` CRD。

```yaml
apiVersion: ngrok.k8s.ngrok.com/v1alpha1
kind: AgentEndpoint
metadata:
  namespace: default
  name: kubernetes-api-endpoint
spec:
  url: https://<YOUR_NGROK_DOMAIN>
  upstream:
    url: http://kubernetes:443
```

把这个 CRD 应用到集群。

```bash
kubectl apply -f expose-k8s-api.yaml
```

下图是本方案里一个请求的完整路径：

{{< figure src="/images/posts/cncf/1151-expose-the-kubernetes-api-and-access-it-anywhere/01-request-path.svg"
    caption="请求路径：kubectl 带 token 连到 ngrok 边缘，边缘通过 Agent 的出站长连接把流量转发给 kubernetes service，最终仍由 kube-apiserver 做 RBAC 校验。" >}}

### 修改配置，让 kubectl 连到外部集群

你的 K8s API 在技术上已经可以被远程访问了。如果你现在 `curl` 之前预留的域名，会打到集群的 API——但会被 Kubernetes 内置的 RBAC 挡在门外。

```bash
curl https://<YOUR_NGROK_DOMAIN>/api/v1
{
  "kind": "Status",
  "apiVersion": "v1",
  "metadata": {},
  "status": "Failure",
  "message": "forbidden: User \"system:anonymous\" cannot get path \"/api/v1\"",
  "reason": "Forbidden",
  "details": {},
  "code": 403
}
```

另外，你大概更愿意继续用 kubectl 查看集群资源。

先把现有配置备份起来。

```bash
cp ~/.kube/config ~/.kube/config.bak
```

用 kubectl 更新集群的 `server` 属性。

```bash
kubectl config set-cluster <YOUR_CLUSTER_NAME> --server https://<YOUR_NGROK_DOMAIN>
```

如果集群配置里有 `certificate-authority` 属性，把它移除，因为你要改用 token。

```bash
kubectl config unset clusters.<YOUR_CLUSTER_NAME>.certificate-authority
```

用你的 service account 和 token 创建一个新 context，权限基于你之前设置的 ClusterRole，然后切换过去。

```bash
kubectl config set-context ngrok --cluster <YOUR_CLUSTER_NAME> --user ngrok --namespace=default && kubectl config use-context ngrok
```

用 `kubectl get pods` 验证你能远程访问集群 API。

到这里就配好了！不过要充分利用集群的外部 API 访问，还有不少功能可用。

> 💡 **译注**：这里必须移除 `certificate-authority` 的原因值得说清。公网入口是 ngrok 的边缘节点，它持有的是 ngrok 自己的证书，不是集群 kube-apiserver 的 CA。如果 kubeconfig 里还留着原集群的 CA，kubectl 会认为边缘证书不可信而直接握手失败。改用 token 认证后，身份校验由集群侧完成，TLS 只负责传输加密，因此信任锚要换成系统根证书——这也是为什么后面 RBAC 是唯一真正起作用的那道门。

### 用 Traffic Inspector 观测 K8s API 请求

正如我前面提到的，kubectl 只是对 Kubernetes API 的一层封装。这意味着当你运行 `kubectl get pods` 这类命令时，实际上是在生成一个指向 `https://<YOUR_NGROK_DOMAIN>/api/v1/namespaces/default/pods?limit=500` 的 HTTP 请求。既然 ngrok 通过那个公开端点处理入口流量，你也可以通过 [Traffic Inspector](https://ngrok.com/blog-post/network-traffic-inspector-ga) 观测每一个 API 请求。

下面是 `kubectl get pods` 在请求层面的实际样子（原文此处附有一张 Traffic Inspector 的请求详情截图，细节已做匿名化处理）。

我匿名化了一部分细节，但请求头与响应体里包含了很多有价值的信息：谁在访问你的 K8s API、用的是哪个用户角色或 service account 以及对应的 token、他们想执行什么操作、你的集群如何响应。

Traffic Inspector 内建在每一个 ngrok 端点里，不需要你往集群再部署任何其他服务——比如 Prometheus，而后者还需要额外接线与 AuthN 保护。

### 用 Traffic Policy 设置访问控制

在这套配置下，你依赖 ngrok 负责可发现性与入口，依赖 K8s 的 RBAC 负责进集群的访问控制。借助 ngrok，你还可以多做几件事来控制谁连「尝试」向你的集群发请求都不行。

ngrok 有一种名为 [Traffic Policy](https://ngrok.com/docs/traffic-policy/) 的配置语言，让你在流量穿过网络时对其过滤、编排并采取动作。如果你从固定 IP 连接这些集群，可以用 [restrict-ips 动作](https://ngrok.com/docs/traffic-policy/actions/restrict-ips/)把入口限制到*只允许*这些 IP——并在其他请求到达集群之前就拒绝掉。

你的 `expose-k8s-api.yaml` 会新增一个 `trafficPolicy` 条目，以及一些额外配置，用来只允许来自 `1.1.1.1` 这个 IP 的请求。你可以使用 CIDR 与多个 IP（IPv4 与 IPv6 都支持），精确保留恰当的访问权限。

```yaml
apiVersion: ngrok.k8s.ngrok.com/v1alpha1
kind: AgentEndpoint
metadata:
  namespace: default
  name: kubernetes-api-endpoint
spec:
  url: https://<YOUR_NGROK_DOMAIN>
  upstream:
    url: https://kubernetes.default:443
  trafficPolicy:
    inline:
      on_tcp_connect:
        - actions:
            - type: restrict-ips
              config:
                enforce: true
                allow:
                  - 1.1.1.1/32
```

用 `kubectl apply -f expose-k8s-api.yaml` 重新应用这个 CRD，就配好了。

## 接下来做什么？

把 ngrok 和 Kubernetes Operator 当作 kubectl 与 Kubernetes API 之间的「管道」，你就可以不受所在位置与必须穿越的网络的限制来管理集群——同时还能加上内置方案根本给不了的额外安全层。这条路还更具可扩展性：你可以把同一份 manifest 部署多次，只替换主机名，就能快速给所有集群的 K8s API 加上入口。

在通过 ngrok 网络跑完头几条 kubectl 命令之后，去看看我们的 [Traffic Policy 文档](https://ngrok.com/docs/http/traffic-policy/)，那里有更多管理 K8s 流量的方式，无论是 API 请求还是面向生产用户的交互。你可以把多个动作串起来，或基于请求属性过滤特定请求，从而实现精细的流量控制。

我们也很想听听你在 GitHub 上 [ngrok/ngrok-operator](https://github.com/ngrok/ngrok-operator) 项目里的使用体验——欢迎提交功能请求、Bug 报告和贡献。

## 总结

- **核心动作只有三步**：给 service account 授权拿 token、apply 一个 `AgentEndpoint` CRD、改 kubeconfig 的 `server` 与 `certificate-authority`。剩下都是治理层面的增强。
- **安全边界没有移动**：公网入口只负责传输加密，认证与授权仍在 kube-apiserver 里由 RBAC 完成。`system:anonymous` 拿到 403 就是最好的证明。
- **两道防线**：Traffic Policy 的 `restrict-ips` 在网络层先筛掉来源，RBAC 在 API 层再判权限。前者挡的是「不该连进来的机器」，后者挡的是「能连进来但不该有权限的人」。
- **容易踩的坑**：忘记 `unset certificate-authority` 会导致 TLS 握手失败；用 `admin` ClusterRole 图省事则等于把整个集群的写权限交给了这个 token，生产上应换成 `edit` 或 `view` 并配合 namespace 隔离。
- **适用边界**：这篇文章本质是 ngrok 的方案介绍，把控制面托付给了第三方 SaaS。对数据主权有硬要求的场景，需要评估是否接受 API 请求经过外部边缘节点。
