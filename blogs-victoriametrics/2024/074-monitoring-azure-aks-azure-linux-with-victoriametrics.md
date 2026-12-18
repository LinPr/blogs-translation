# 用 VictoriaMetrics 监控 Azure AKS 与 Azure Linux

> 原文标题：Monitoring Azure AKS & Azure Linux with VictoriaMetrics
> 原文链接：https://victoriametrics.com/blog/monitoring-azure-aks-azure-linux-with-victoriametrics/
> 发布日期：2024-10-22

---


## 核心要点

- victoria-metrics-k8s-stack Helm chart 默认会部署一整套 dashboard，用于监控 Kubernetes 集群与 VictoriaMetrics 自身
- 2. 把 VictoriaMetrics Helm 仓库加到你的 Helm 客户端
- 3. 用 Helm chart 安装 VictoriaMetrics Kubernetes stack
- 2. 用 Helm chart 部署 vmgateway
- 4. 为 vm_access 字段设置属性映射

## 导读

victoria-metrics-k8s-stack Helm chart 默认会部署一整套 dashboard，用于监控 Kubernetes 集群与 VictoriaMetrics 自身；2. 把 VictoriaMetrics Helm 仓库加到你的 Helm 客户端；3. 用 Helm chart 安装 VictoriaMetrics Kubernetes stack。全文分 2 个小节展开。

---

# 什么是 Azure Linux？

[Azure Linux](https://github.com/microsoft/azurelinux) 是为微软云基础设施构建的 Linux 发行版。
在 Azure Kubernetes Service（AKS）集群中创建节点池时，它可以作为基础操作系统使用。用 Azure Linux 作为 AKS 节点池的基础 OS 有几个好处：更低的资源占用、更快的启动时间，以及更好的安全性。

下图示意 Azure Linux 在 AKS 中的位置——它只是节点（Node）的操作系统层，之上的容器运行时与 Pod 完全不变：

```
   AKS 集群
   ┌──────────────────────────────────────────────────┐
   │  Control Plane（由 Azure 托管）                   │
   └────────────────────┬─────────────────────────────┘
                        │
   ┌────────────────────▼─────────────────────────────┐
   │  Node Pool（Azure Linux 作为基础 OS）             │
   │  ┌────────────────────────────────────────────┐  │
   │  │  Pod / 容器                                │  │
   │  ├────────────────────────────────────────────┤  │
   │  │  containerd / runc                         │  │
   │  ├────────────────────────────────────────────┤  │
   │  │  Azure Linux 内核 + 用户态（rpm 体系）      │  │
   │  └────────────────────────────────────────────┘  │
   └──────────────────────────────────────────────────┘
```

# 用 VictoriaMetrics 监控运行在 Azure Linux 上的 AKS 服务

VictoriaMetrics 是一个高性能、高成本效益且可扩展的开源监控方案，可用于监控运行在 Azure Linux 上的 AKS 服务。它既能监控跑在 Azure Linux AKS 上的应用，也能监控底层基础设施。

```
   监控数据流

   ┌─────────────────── AKS 集群（Azure Linux 节点） ───────────────────┐
   │                                                                    │
   │  node-exporter   kube-state-metrics   你的应用 /metrics            │
   │       │                 │                     │                    │
   │       └─────────────────┼─────────────────────┘                    │
   │                         ▼                                          │
   │                     vmagent（抓取 + remote write）                  │
   └─────────────────────────┬──────────────────────────────────────────┘
                             │ remote write
                             ▼
                    ┌──────────────────┐        ┌──────────┐
                    │ VictoriaMetrics  │◀───────│ Grafana  │
                    │ (single / cluster)│───────▶│ 查询展示  │
                    └──────────────────┘        └──────────┘
                             ▲
                             │ OIDC token 校验
                        ┌──────────┐
                        │ vmgateway│◀── Microsoft Entra ID
                        └──────────┘
```

上图对应本文两条主线：前半部分是把 VictoriaMetrics 部署进 AKS 并抓取指标，后半部分是在前端加上 `vmgateway` 做 OIDC 鉴权。

# 如何在 AKS 中部署 VictoriaMetrics

前置条件：

- 一个 Azure 账号
- 一个带 Azure Linux 节点池的 AKS 集群
- 本地已安装 `kubectl` 并配置好连接 AKS 集群
- 本地已安装 [helm](https://helm.sh/)

要在使用 Azure Linux 的 AKS 中通过 Helm chart 部署 VictoriaMetrics，可以按以下步骤操作：

1. 准备 Helm chart 的配置值。可以拿下面这个 `values.yaml` 作为起点：

   ```
   victoria-metrics-operator:
     podSecurityContext:
       seccompProfile:
         type: RuntimeDefault
     securityContext:
       runAsUser: 1001
       runAsNonRoot: true
       readOnlyRootFilesystem: true
       allowPrivilegeEscalation: false
       capabilities:
         drop:
           - ALL
     env:
       - name: VM_ENABLESTRICTSECURITY
         value: "true"
   ```

   这个配置演示了如何为 VictoriaMetrics operator 启用严格的安全设置。它为 operator 的 pod 设定了严格的安全策略，比如以非 root 用户运行、使用只读根文件系统、丢弃所有 capabilities。这份配置适合大多数场景，但你也可以按需调整。

   你还可以根据需求调整 `values.yaml` 里的其他参数。参见 [Helm chart 文档](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-k8s-stack#configuration)。
2. 把 VictoriaMetrics Helm 仓库加到你的 Helm 客户端：

   ```
       helm repo add vm https://victoriametrics.github.io/helm-charts/
       helm repo update
   ```
3. 用 Helm chart 安装 VictoriaMetrics Kubernetes stack：

   ```
       helm install vm-k8s-stack vm/victoria-metrics-k8s-stack -f values.yaml
   ```

   该命令会在你的 Azure Linux 节点 AKS 集群里安装 VictoriaMetrics operator 与 VictoriaMetrics single-node。
   它还会部署用于集群与集群内应用基础监控的资源，比如 node exporter、kube-state-metrics、Grafana 与 Alertmanager。

## 访问 Grafana dashboard

完成之后，你可以通过端口转发访问 Grafana dashboard：

```
kubectl port-forward svc/vm-k8s-stack-grafana 3000:80
```

另外，也可以用 Ingress 或 LoadBalancer service 把 Grafana UI 暴露到公网。
注意：为 Grafana 配置 Microsoft Entra ID 认证需要一个启用了 HTTPS 的 endpoint。

默认密码可以用下面的命令获取：

```
kubectl get secret vm-k8s-stack-grafana -o jsonpath="{.data.admin-password}" | base64 --decode
```

默认管理员账号是 `admin`，密码就是上一步取到的那个。

`victoria-metrics-k8s-stack` Helm chart 默认会部署一整套 dashboard，用于监控 Kubernetes 集群与 VictoriaMetrics 自身。
部署完成后就可以打开 Grafana UI 开始浏览这些 dashboard 了。

此时你已经可以用 VictoriaMetrics 监控 AKS 集群及其上运行的应用。
如果想从其他集群采集其他应用的指标，请参阅我们的文档：

- [VMServiceScrape](https://docs.victoriametrics.com/operator/quick-start/#vmservicescrape) 的示例配置
- operator CRD [参考](https://docs.victoriametrics.com/operator/api/)

VictoriaMetrics operator 会根据你定义的自定义资源，自动配置 vmagent 实例去抓取你的应用与服务的指标。

# 用 VictoriaMetrics Enterprise 加固你的监控体系安全

VictoriaMetrics Enterprise 提供了额外特性来保护监控体系，比如 OIDC 认证与访问控制。
下一节会介绍如何用 [vmgateway](https://docs.victoriametrics.com/vmgateway/) 为 VictoriaMetrics 配置 OIDC 认证。

你可以通过这个[表单](https://victoriametrics.com/products/enterprise/trial/)申请 VictoriaMetrics Enterprise 的免费试用。

# 为 VictoriaMetrics 配置 Azure Entra 的 OIDC

为了提升监控体系的安全性，你可以用 OIDC 为 VictoriaMetrics 做认证。
[VictoriaMetrics Enterprise](https://victoriametrics.com/products/enterprise/) 提供了一个可用作认证反向代理的组件——[vmgateway](https://docs.victoriametrics.com/vmgateway/)。
它能在用户访问 VictoriaMetrics 之前先做身份认证，并强制执行访问控制策略。

Microsoft Entra ID 是一个基于云的身份与访问管理服务，可用于认证用户。
你可以按以下步骤把 Microsoft Entra ID 作为 VictoriaMetrics 的认证提供方：

1. 在 Entra 管理中心创建一个 Application。逐步操作请见这份指南：<https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app>
2. 配置 Grafana 使用 Microsoft Entra ID 作为认证提供方。逐步操作请见这份指南：<https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/configure-authentication/azuread/>

   可参考下面的 Grafana 配置值：

```
grafana:
  env:
    GF_AUTH_AZUREAD_CLIENT_ID: <tenant-id>
    GF_AUTH_AZUREAD_CLIENT_SECRET: <client-secret>
  grafana.ini:
    server:
      domain: "<grafana-domain>"
      root_url: "https://<grafana-domain>" # Note that HTTPS is required for OIDC
    auth.azuread:
      enabled: true
      allow_sign_up: true
      scopes: "openid email profile"
      auth_url: https://login.microsoftonline.com/<tenant_id>/oauth2/v2.0/authorize
      token_url: https://login.microsoftonline.com/<tenant_id>/oauth2/v2.0/token
      allowed_organizations: <tenant_id>
```

## 用 vmgateway 为访问 VictoriaMetrics 配置认证

1. 创建一个保存 VictoriaMetrics Enterprise license key 的 secret：

   ```
   kubectl create secret generic vm-license --from-literal=license=<license-key>
   ```
2. 用 [Helm chart](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-gateway) 部署 vmgateway。
   把下面的内容保存为 `values-vmgateway.yaml`：

   ```
   license:
     secret:
       name: vm-license
       key: license

   image:
     tag: v1.104.0-enterprise

   auth:
     enabled: true

   clusterMode: "<cluster-mode>"

   read:
     url: "<victoriametrics-read-url>"

   write:
     url: "<victoriametrics-write-url>"

   extraArgs:
     envflag.enable: "true"
     envflag.prefix: VM_
     loggerFormat: json
     auth.oidcDiscoveryEndpoints: "https://login.microsoftonline.com/<tenant_id>/v2.0/.well-known/openid-configuration"
     auth.httpHeader: "X-Id-Token"
     auth.httpHeaderAllowWithoutPrefix: "false"
   ```

   其中 `<victoriametrics-read-url>` 与 `<victoriametrics-write-url>` 是 VictoriaMetrics 实例用于读、写操作的 URL。
   对 single-node 部署类型来说，两个选项的 URL 相同，格式应为：`http://vmsingle-vm-victoria-metrics-k8s-stack.vm.svc:8428`。

   cluster 部署类型会有不同的读写 URL，细节见[这份文档](https://github.com/VictoriaMetrics/helm-charts/tree/master/charts/victoria-metrics-gateway)。

   `<cluster-mode>` 在 single-node 部署中需设为 `false`，在 cluster 部署中设为 `true`。

   用下面的命令执行安装：

   ```
   helm install vm-gateway vm/victoria-metrics-gateway -f values-gateway.yaml
   ```
3. 添加 Grafana datasource 配置，通过 vmgateway 查询 VictoriaMetrics。
   更新 Grafana 部署配置，加入以下内容：

   ```
   grafana:
     datasources:
       datasources.yaml:
         apiVersion: 1
         datasources:
         - name: VictoriaMetrics-vmgateway
           type: prometheus
           url: http://vm-gateway-victoria-metrics-gateway:8431
           access: proxy
           isDefault: false
           jsonData:
             oauthPassThru: true
   ```

   使用 `oauthPassThru` 会指示 Grafana 把 Microsoft Entra ID 的认证 token 发送给 datasource endpoint。
   vmgateway 会用这些 token 校验用户是否有权访问 VictoriaMetrics。
4. 为 `vm_access` 字段设置属性映射。
   为了对 VictoriaMetrics 中存储的数据实施受限访问，可以通过 access token 提供额外的过滤配置。`vm_access` 字段格式的细节见[这份文档](https://docs.victoriametrics.com/vmgateway/#access-control)。
   为 Microsoft Entra ID 配置属性映射可参见以下文档：

   - <https://learn.microsoft.com/en-us/entra/identity-platform/reference-claims-customization>
   - <https://learn.microsoft.com/en-us/entra/fundamentals/custom-security-attributes-overview>
   - <https://learn.microsoft.com/en-us/entra/identity-platform/custom-claims-provider-reference>

注意，修改 Microsoft Entra ID 中的属性配置映射后，需要登出再重新登录，才能拿到带新属性的 token。
之后你就可以打开 Grafana 登录页，用新建的 Microsoft Entra ID 选项完成认证，并用 `VictoriaMetrics-vmgateway` datasource 做查询。

# 结语

本文介绍了如何用 VictoriaMetrics 监控 Azure AKS 与 Azure Linux。
我们演示了如何在 Azure Linux 之上把 VictoriaMetrics 部署进 AKS，以及如何用 vmgateway 为 VictoriaMetrics 配置 OIDC 认证。
按这些步骤操作，你就能以安全且高效的方式监控运行在 Azure Linux AKS 上的服务。

> 💡 **译注**：`oauthPassThru: true` 是这里的关键——它让 Grafana 把用户的 OIDC token 原样透传给 datasource，而不是用固定凭据访问。因此 vmgateway 看到的是「当前登录用户」而非「Grafana 服务账号」，`vm_access` 中的应用级过滤（tenant、extra_label、extra_filters）才真正生效。另外注意 `root_url` 必须 HTTPS，否则 Entra 的重定向 URI 校验会失败。

- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [kubernetes](https://victoriametrics.com/blog/tags/kubernetes/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [azure linux](https://victoriametrics.com/blog/tags/azure-linux/)
- [azure AKS](https://victoriametrics.com/blog/tags/azure-aks/)

---

## 总结

**关键结论**

- victoria-metrics-k8s-stack Helm chart 默认会部署一整套 dashboard，用于监控 Kubernetes 集群与 VictoriaMetrics 自身
- 2. 把 VictoriaMetrics Helm 仓库加到你的 Helm 客户端
- 3. 用 Helm chart 安装 VictoriaMetrics Kubernetes stack

**行文脉络**

- 访问 Grafana dashboard
- 用 vmgateway 为访问 VictoriaMetrics 配置认证

*（本段由正文结构与核心要点自动整理。）*
