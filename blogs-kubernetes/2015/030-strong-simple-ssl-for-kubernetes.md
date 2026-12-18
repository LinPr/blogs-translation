# 为 Kubernetes 服务提供强度足够、配置简单的 SSL

> 原文标题：Strong, Simple SSL for Kubernetes Services
> 原文链接：https://kubernetes.io/blog/2015/07/strong-simple-ssl-for-kubernetes/
> 发布日期：2015-07-00
> 原文作者：Evan Brown（Google）

---

## 核心要点

- 默认安装的 Jenkins 没有开启认证，leader 直接暴露在公网；无加密的认证只是象征性动作，必须先上 SSL。
- 方案不改造 Jenkins，而是用一个继承自标准 nginx 镜像的 SSL termination 代理容器，顺带拿到 HTTP→HTTPS 跳转和 basic auth。
- 代理通过 `SERVICE_HOST_ENV_NAME` / `SERVICE_PORT_ENV_NAME` 两个环境变量决定转发目标，因此同一个镜像可以在不同部署里复用。
- 证书、私钥与 htpasswd 交给 Secret 资源管理：base64 编码后 `kubectl create -f secrets.json`，再以 volume 挂到 `/etc/secrets`，容器内得到的是解码后的文件。
- 代理与 Jenkins 一样由 replication controller 管理，Service 用 `type: LoadBalancer` 暴露 80/443，从想法到跑通约 2 小时。

## 导读

这是一篇典型的 2015 年「用组合解决问题」的实践文：作者要给跑在 Kubernetes 上的 Jenkins 加 SSL，但没有去研究 Jenkins 怎么配证书，而是加了一个 nginx 容器专门做 SSL 终止。文章给出了完整的 Dockerfile 思路、Pod 与 Service 描述片段，以及用 Secret 把私钥安全注入容器的三步流程。它回答的核心问题是「敏感数据怎么进入容器」——答案是 Secret 加只读 volume，而不是写进镜像或 Pod 定义。读完你能照搬这套做法，给自己的 HTTP 服务加上 HTTPS 跳转与基础认证。

---

2015 年 7 月 14 日，星期二

大家好，我是 Evan Brown [(@evandbrown)](http://twitter.com/evandbrown)，在 Google Cloud Platform 的解决方案架构团队工作。我最近写了一篇[文章](https://cloud.google.com/solutions/automated-build-images-with-jenkins-kubernetes)和一份[教程](https://github.com/GoogleCloudPlatform/kube-jenkins-imager)，讲如何用 Kubernetes 上的 Jenkins 来自动化 Docker 与 GCE 镜像的构建流程。今天我要讲的是，我如何用 Kubernetes 的 service 和 secret 给 Jenkins 的 Web UI 加上 SSL。读完之后，你也能给自己的公网 HTTP Kubernetes service 加上 SSL 终止（外加 HTTP→HTTPS 跳转和 basic auth）。

### 最初的样子

本着最小可用的精神，我搭的第一版 Jenkins-on-Kubernetes 非常基础但能用：

- Jenkins leader 就是一个 pod 里的单个容器，不过它由 replication controller 管理，所以挂掉后会自动重建。
- Jenkins leader 暴露两个端口——Web UI 用 TCP 8080，构建 agent 注册用 TCP 50000——这些端口通过一个带公网负载均衡器的 Kubernetes service 对外提供。

下面是第一版的示意：

[](https://1.bp.blogspot.com/-ccmpTmulrng/VaVxOs7gysI/AAAAAAAAAU8/bCEzgGGm-pE/s1600/0.png)

这样能跑，但我有几个不满意的地方。首先，默认安装的 Jenkins 没有配置认证。在你连上去配置认证之前，leader 就一直摆在公网上，谁都能访问。而且由于没有加密，配置认证多少只是个象征性动作。我们需要 SSL，现在就需要！

### 用你熟悉的东西

有那么几毫秒，我考虑过直接在 Jenkins 上把 SSL 配起来。我以前没这么干过，而且我发现自己正在想：它会不会像在 [Nginx](http://nginx.org/) 上配 SSL 那样直接？Nginx 上我是有经验的。我完全支持学新东西，但这看起来是个绝佳的「不要重造轮子」的场景：Nginx 上的 SSL 直接且文档齐全（它的反向代理能力也是如此），而 Kubernetes 的全部意义就在于通过编排和组合容器来构建功能。那就用 Nginx，再加上几个 Nginx 让事情变简单的附加特性：HTTP→HTTPS 跳转，以及基础访问认证。

### 把 SSL 终止代理做成 nginx service

我先写了一个 [Dockerfile](https://github.com/GoogleCloudPlatform/nginx-ssl-proxy/blob/master/Dockerfile)，它继承标准 nginx 镜像，复制几个 Nginx 配置文件，并加了一个自定义 entrypoint（`start.sh`）。这个 entrypoint 脚本会检查环境变量 `ENABLE_SSL`，据此启用正确的 Nginx 配置（也就是说，不加密的 HTTP 反向代理是可行的，但那违背了初衷）。如果启用了基础访问认证（`ENABLE_BASIC_AUTH` 环境变量），脚本也会把它配置好。

最后，`start.sh` 会读取 `SERVICE_HOST_ENV_NAME` 和 `SERVICE_PORT_ENV_NAME` 两个环境变量。这两个变量的值，应该是你想代理到的那个 Kubernetes service 对应的环境变量名。在这个例子里，Jenkins leader 的 service 被很巧妙地命名为 `jenkins`，这意味着集群里的 pod 会看到名为 `JENKINS_SERVICE_HOST` 和 `JENKINS_SERVICE_PORT_UI` 的环境变量（后者是 8080 在 Jenkins leader 上映射到的端口）。`SERVICE_HOST_ENV_NAME` 和 `SERVICE_PORT_ENV_NAME` 只是引用某个场景下该用的那个 service，从而让这个镜像可以在不同部署之间通用。

### 定义 Controller 与 Service

和这个例子里的其他每个 pod 一样，我们用 replication controller 来部署 Nginx，这样可以扩缩容，也能从容器故障中自动恢复。下面这段摘自[示例应用里的完整描述文件](https://github.com/GoogleCloudPlatform/kube-jenkins-imager/blob/master/ssl_proxy.yaml#L20-L48)，展示了 pod spec 中几个相关部分：

```yaml
spec:
  containers:
    - name: "nginx-ssl-proxy"
      image: "gcr.io/cloud-solutions-images/nginx-ssl-proxy:latest"
      env:
        - name: "SERVICE_HOST_ENV_NAME"
          value: "JENKINS_SERVICE_HOST"
        - name: "SERVICE_PORT_ENV_NAME"
          value: "JENKINS_SERVICE_PORT_UI"
        - name: "ENABLE_SSL"
          value: "true"
        - name: "ENABLE_BASIC_AUTH"
          value: "true"
      ports:
        - name: "nginx-ssl-proxy-http"
          containerPort: 80
        - name: "nginx-ssl-proxy-https"
          containerPort: 443
```

这个 pod 会有一个 service，把 TCP 80 和 443 暴露到公网负载均衡器上。下面是 service 描述文件（[在示例应用里也能找到](https://github.com/GoogleCloudPlatform/kube-jenkins-imager/blob/master/service_ssl_proxy.yaml)）：

```yaml
kind: "Service"
apiVersion: "v1"
metadata:
  name: "nginx-ssl-proxy"
  labels:
    name: "nginx"
    role: "ssl-proxy"
spec:
  ports:
    - name: "https"
      port: 443
      targetPort: "nginx-ssl-proxy-https"
      protocol: "TCP"
    - name: "http"
      port: 80
      targetPort: "nginx-ssl-proxy-http"
      protocol: "TCP"
  selector:
    name: "nginx"
    role: "ssl-proxy"
  type: "LoadBalancer"
```

下面是把 SSL 终止代理加进去之后的整体结构。注意 Jenkins 不再直接暴露在公网上了：

[](https://3.bp.blogspot.com/-0B1BEQo_fWc/VaVxVUBkf3I/AAAAAAAAAVE/5yCCnA29C88/s1600/0%2B%25281%2529.png)

那么，Nginx pod 是怎么拿到那份绝密的 SSL 密钥/证书和 htpasswd 文件（用于基础访问认证）的呢？

下图自上而下示意请求进入集群后的分层，以及 Secret 注入的位置：

![公网请求先到 LoadBalancer 类型的 Service，再由 nginx-ssl-proxy 做 SSL 终止、HTTP 跳转与 basic auth，最后才转发给名为 jenkins 的 Service 背后的 Jenkins pod；代理所需的证书与 htpasswd 由 Secret 以只读 volume 挂入 /etc/secrets，既不进镜像也不进 Pod 定义。](/images/posts/kubernetes/030-strong-simple-ssl-for-kubernetes/01-ssl-proxy.svg)

### 保密，且保安全

Kubernetes 有用于 [Secret 的 API 和资源](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/secrets.md)。Secret「用于保存敏感信息，例如密码、OAuth token 和 ssh 密钥。把这些信息放进 Secret，比原样写进 pod 定义或 Docker 镜像更安全、更灵活。」

你可以通过三个简单步骤在集群里创建 Secret：

把你的敏感数据（例如 SSL 密钥对或 htpasswd 文件）做 base64 编码

```
$ cat ssl.key | base64  
   LS0tLS1CRUdJTiBDRVJUS...
```

创建一个描述 Secret 的 json 文档，填入 base64 编码后的值：

```json
apiVersion: "v1"
kind: "Secret"
metadata:
  name: "ssl-proxy-secret"
  namespace: "default"
data:
  proxycert: "LS0tLS1CRUd..."
  proxykey: "LS0tLS1CR..."
  htpasswd: "ZXZhb..."
```

创建这个 secrets 资源：

```
$ kubectl create -f secrets.json
```

要从容器里访问 Secret，在 pod spec 里把它们指定为 volume mount。下面是前面那个 [Nginx 代理模板](https://github.com/GoogleCloudPlatform/kube-jenkins-imager/blob/master/ssl_proxy.yaml#%23%23L41-L48)里的相关片段：

```yaml
spec:
  containers:
    - name: "nginx-ssl-proxy"
      image: "gcr.io/cloud-solutions-images/nginx-ssl-proxy:latest"
      env: [...]
      ports: [...]
      volumeMounts:
        - name: "secrets"
          mountPath: "/etc/secrets"
          readOnly: true
  volumes:
    - name: "secrets"
      secret:
        secretName: "ssl-proxy-secret"
```

这里定义了一个类型为 secret、指向 `ssl-proxy-secret` 资源的 volume，然后把它挂到容器的 `/etc/secrets`。前面示例里的 secrets spec 定义了 `data.proxycert`、`data.proxykey` 和 `data.htpasswd`，所以我们会看到这些文件（已做 base64 解码）出现在 `/etc/secrets/proxycert`、`/etc/secrets/proxykey` 和 `/etc/secrets/htpasswd`，供 Nginx 进程访问。

### 全部串起来

我时不时就会有「容器和 Kubernetes 真好玩、真酷！」的时刻，大概每天都有。而「容器和 Kubernetes 极其有用、强大，正在帮我轻松做成重要的事，为我的工作带来价值」这种感受，出现得越来越频繁。这个用 Nginx 做 SSL 终止代理的例子，绝对属于后者。我不必浪费时间学一种使用 SSL 的新方式，而是用大家都熟悉的工具，以可复用的方式快速解决了问题（从想法到能跑大约花了 2 小时）。

去看看完整的 [Automated Image Builds with Jenkins, Packer, and Kubernetes](https://github.com/GoogleCloudPlatform/kube-jenkins-imager) 仓库，了解 SSL 终止代理在真实集群里怎么用；或者深入 [nginx-ssl-proxy 仓库](https://github.com/GoogleCloudPlatform/nginx-ssl-proxy)看代理镜像的细节（里面还有 Dockerfile 和 Packer 模板，你可以自己构建镜像）。

> 💡 **译注**：为什么 Secret 用「volume 挂载」而不是「环境变量」？因为环境变量会出现在 `kubectl describe pod`、进程的 `/proc/<pid>/environ`，以及崩溃转储和应用日志里，等于把私钥复制到一堆地方；而挂成 volume 后文件只在容器内可见，Secret 更新时内容还能被 kubelet 同步刷新（环境变量的值则在容器启动后就固定了）。另外要注意，2015 年的 Secret 默认只是 base64 编码、并非加密存储，base64 不是加密——真正的防护来自 etcd 访问控制与静态加密（EncryptionConfiguration），那是后来才补上的。

- [←上一篇](https://kubernetes.io/blog/2015/07/Weekly-Kubernetes-Community-Hangout/)
- [下一篇→](https://kubernetes.io/blog/2015/07/weekly-kubernetes-community-hangout_23/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **在编排层解决横切关注点，比改应用更划算**。SSL、跳转、basic auth 三件事一个 nginx 容器全包了，Jenkins 本身一行不动，这是 sidecar / 代理模式的经典用法。
- **代理镜像要写死「目标」而不是「地址」**。用 `SERVICE_HOST_ENV_NAME` 这种间接引用，同一个镜像能服务不同部署；如果直接把 `JENKINS_SERVICE_HOST` 写进配置，镜像就只能配 Jenkins。
- **Secret 的用法是三步：编码、建对象、挂 volume**。坑在于 base64 不是加密，以及 Secret 必须与 pod 同 namespace——早期没有跨 namespace 引用。
- **`readOnly: true` 不是可选项**。挂载 Secret 时应当只读，否则容器内进程可能改坏挂载内容，而且掩盖了「配置应来自集群而非运行时」这一约束。
- **这套做法今天仍需变体**。现代做法会把证书交给 cert-manager + Ingress Controller，但「终止在集群边缘、应用只讲明文 HTTP」的思路没有变。

