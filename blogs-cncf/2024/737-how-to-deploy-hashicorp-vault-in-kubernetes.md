# 如何在 Kubernetes 中部署 Hashicorp Vault

> 原文标题：How to deploy Hashicorp Vault in Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/03/01/how-to-deploy-hashicorp-vault-in-kubernetes/
> 发布日期：2024-03-01
> 原文作者：Shubham Kumar

---

## 核心要点

- Vault 提供集中式的密钥管理，核心由五部分组成：Secret Engines（按类型分派后端）、Authentication Methods、Policies、加密存储与 Dynamic Secrets。
- 部署路径是 Helm：添加 `https://helm.releases.hashicorp.com` 仓库、安装 `vault` chart、配置 ingress 才能访问 Dashboard。
- 取用密钥的桥梁是 External Secrets Operator（ESO）：它读取外部 API，把值自动注入成 Kubernetes Secret。
- 认证需要一次性的准备：在应用所在 namespace 创建一个存有 Vault token 的 generic Secret，之后该 namespace 内不必重复创建。
- 排障有两个观察点：`SecretStore` 创建成功代表与 Vault 的认证通过，`ExternalSecret` 创建成功代表密钥已拉取并注入 Pod 的环境变量。

## 导读

这是一篇偏实操的教程，回答的问题很具体：团队已经把 Vault 部署起来了，怎么让 Kubernetes 里的应用真正用上它？文章先花一小段解释 Vault 的五个核心概念，再走完 Devtron 上的安装流程，最后落在一个容易被忽略的环节上——ESO 需要凭据才能访问 Vault，而这份凭据本身又必须以 Kubernetes Secret 的形式存在。作者把这条依赖关系讲清楚了：先有 token Secret，才有 SecretStore，才有 ExternalSecret，才有 Pod 环境变量。文中给出的一张配置字段表是全文最可用部分，可以直接当作 ESO 的字段速查。

---

想象一下，密钥就是数字世界里那些紧锁的门背后的钥匙。这些门后面可能放着宝贵的公司数据、财务系统、客户信息等等。妥善管理这些钥匙——也就是密钥——相当于加固这些门，抵御未授权的进入和潜在的入侵。一旦密钥被泄露，可能导致数据外泄、财务损失、声誉受损，甚至法律后果。

在当今的数字世界里，保障密钥安全对企业至关重要。密码、API key 这类敏感数据，都需要强有力的保护。

## 什么是 HashiCorp Vault？

HashiCorp Vault 是一个为密钥管理提供安全、集中式平台的进阶工具。它由基础设施自动化领域知名的厂商 HashiCorp 开发，专门用来有效处理密钥保护与访问控制这件事的复杂度。

### 核心概念与组件

要真正理解 HashiCorp Vault 是怎么工作的，我们先看看它的核心概念与组件：

- **Secret Engines**：Vault 针对不同类型的密钥（数据库、云平台等）使用不同的 secret engine。每个 engine 都为特定类型的密钥定制，从而保证较高的安全水平。
- **Authentication Methods**：就像打开不同的门需要不同的钥匙，Vault 提供多种认证方式，确保只有被授权的用户才能访问特定的密钥。
- **Policies 与访问控制**：Vault 的策略系统如同一本规则手册，决定谁能访问哪些密钥。这种细粒度控制确保密钥只对真正需要它的人可见。
- **加密与数据保护**：存放在 Vault 中的所有密钥都是加密的，因此即便底层存储被攻破，密钥本身依然安全。
- **Dynamic Secrets**：Vault 可以为外部系统生成动态的、短生命周期的凭据。一旦发生泄露，这能缩小暴露窗口，从而提升安全性。

## 使用 Devtron 安装 Hashicorp Vault Helm chart

你可以通过 Devtron 的 chart store 安装 HashiCorp Vault Helm chart。如果那里没有 `vault` chart，也可以通过全局配置把 chart 仓库加进来。

访问 `Global Configuration` -> `Chart Repositories` -> `+ Add Repository` 来添加 Hashicorp 官方 Helm chart。

HashiCorp Vault 的仓库地址是：`https://helm.releases.hashicorp.com`

关于如何添加自定义 chart、如何用 Devtron 部署 Helm chart，可以看[这篇文档](https://devtron.ai/blog/helm-chart-deployments-made-easy-by-devtron/)了解细节。

要访问 Vault 的 Dashboard，需要按下图配置 ingress：

Helm chart 部署完成后，应用可能需要几分钟才能进入健康状态。

等 Vault Helm 应用健康之后，就可以用 ingress 配置里指定的主机名访问 Vault Dashboard 了。

要在 vault 中新增密钥，点击 secret engines 区域里的 `Enable new engine`。在这个界面里，你会看到按 `Generic`、`Cloud`、`Infra` 分类的各类[密钥](https://devtron.ai/blog/kubernetes-configmaps-secrets/)引擎。

你可以用 `KV` secret engine，以键值形式把密钥存进 Vault 配置的存储中。

给它一个路径和最大版本数，然后启用该 engine。

要以键值对形式添加新密钥，点击 create secret。

现在密钥已经加进 vault 了。接下来看如何在 Devtron 应用中通过 External Secrets Operator 使用这些密钥。

External Secrets Operator 是一个 Kubernetes operator，用于集成 AWS Secrets Manager、HashiCorp Vault、Google Secrets Manager、Azure Key Vault 等外部密钥管理系统。该 operator 从外部 API 读取信息，并把值自动注入成 Kubernetes Secret。

下图是这条通路上四个环节的依赖关系：

{{< figure src="/images/posts/cncf/737-how-to-deploy-hashicorp-vault-in-kubernetes/01-secret-flow.svg"
    caption="Vault → Kubernetes 的密钥通路：token Secret 支撑 SecretStore 完成认证，ExternalSecret 声明要取哪条密钥，最终注入 Pod 的环境变量或挂载文件。" >}}

### 安装 External Secret Operator

在 Devtron 上创建任何外部密钥之前，必须先在目标[集群](https://devtron.ai/blog/kubernetes-dashboard-for-cluster-management/)上安装 External Secret Operator。ESO 让你可以借助外部密钥管理系统（例如 AWS Secrets Manager、Hashicorp Vault、Azure Secrets Manager、Google Secrets Manager 等）把密钥安全地注入 Kubernetes。

可以用 chart store 安装 External Secrets Operator：

1. 打开 chart store。
2. 搜索名为 external-secrets 的 chart，用默认值部署。

要接入来自 HashiCorp Vault 的密钥，需要先创建一个通用 Kubernetes Secret 用于 Vault 认证。这一步是在应用将要部署的那个 namespace 里创建 Kubernetes Secret，其中保存从 vault 取得的、经 base64 编码的密码或 token。为简化流程，你可以用 `devtron/devtron-generic-chart`。示例 YAML 如下：

```yaml
apiVersion: v1
kind: Secret
type: Opaque
data:
   token: <vault-password>
metadata:
   name: vault-token
   namespace: <namespace>
```

注意：针对某个特定 namespace 创建 External Secret 时，并不需要每次都重新生成这个 Kubernetes Secret。

成功生成通用 secret 之后，在应用的 Secrets 区域继续以下步骤：

### 1. 创建一个新 secret

要给应用添加新密钥，进入 App Configuration 区域，在左侧选择 Secrets，然后点击 Add Secret。

### 2. 选择 HashiCorp Vault 作为 External Secret Operator

点击 **Add Secret** 按钮后，在 Data type 的下拉菜单中选择 HashiCorp Vault。为你正在创建的 secret 取个名字，然后按下一步的说明配置 external secret。

### 3. 配置 secret

要配置这条将从 HashiCorp Vault 拉取的 external secret，需要用以下键值对提供具体信息：

| Key | 说明 |
| --- | --- |
| `vault.server` | Vault server 的连接地址，例如“[https://vault.example.com:8200](https://vault.example.com:8200/?ref=devtron.ai)” |
| `vault.path` | 指定密钥在 Vault 中的存储路径 |
| `tokenSecretRef.name` | 用于认证的 secret 名称 |
| `tokenSecretRef.key` | 指定该 secret 中包含 token 的键名 |
| `secretKey` | 给 Kubernetes 侧的 secret 取的名字 |
| `key` | 指定密钥在 Vault 中的名字 |
| `property` | 指定 Vault 密钥内部的字段 |

### 4. 保存 secret

配置好来自 HashiCorp Vault 的 external secret 后，点击 **Save** 按钮保存。

### 5. 部署应用

按上述步骤正确配置这些值之后，就可以通过部署应用，在应用环境中无缝拉取并使用来自 HashiCorp Vault 的外部密钥了。这一步是进入 build and deploy 页面，把应用部署到对应环境。

应用进入 `Healthy` 状态后，你会在应用详情页看到两个自定义资源：`ExternalSecret` 与 `SecretStore`。如果 `SecretStore` 创建成功，说明与 Vault 的认证流程是通的；如果没有创建出来，那大概是 Vault 认证出了问题。

如果你看到 `ExternalSecret` 已经创建，说明来自 Vault 密钥管理器的密钥已被成功取回，并传递到了应用 Pod 的环境变量中。要验证这一点，可以连到 Pod 的终端，打印环境变量，再用 grep 搜索你作为 secretKey 在 `esoData` 下定义的那个变量名。

> 💡 **译注**：为什么一定要分成 `SecretStore` 和 `ExternalSecret` 两个自定义资源？因为它们的生命周期和复用粒度不同。`SecretStore` 描述的是「怎么连到 Vault、用哪个凭据认证」，属于 namespace 级的一次性配置；`ExternalSecret` 描述的是「要取哪一条密钥、映射成哪个 Kubernetes Secret」，一个应用可能有好几条。这样拆分之后，轮换 token 只需改 `SecretStore` 及其引用，不必动每一条取值声明；反过来说，`SecretStore` 建不出来就意味着后面所有 `ExternalSecret` 都会卡在认证这一步——这也是把它当作第一个排障锚点的原因。

## 结语

想想看，HashiCorp Vault 与 Devtron 就是你数字世界的动态守护者。Vault 守住密钥，Devtron 赋能应用。二者合起来，带来强健的[安全性](https://devtron.ai/blog/the-4-pillars-for-securing-kubernetes-in-ci-cd/)、顺滑的运维与持续的创新。拥抱这一强强组合，让密钥受到保护、让应用更上一层楼。

---

## 总结

- **职责是分离的**：Vault 只负责「密钥怎么存、谁能取」，Kubernetes 只负责「把值以 Secret 形式交给 Pod」，中间那条通道由 ESO 负责维护。
- **依赖链有严格顺序**：token Secret → `SecretStore`（认证）→ `ExternalSecret`（取数）→ Pod 环境变量。前一环没建好，后一环就会静默停在中间状态。
- **token Secret 按 namespace 复用**：文中特意提示，同一 namespace 下创建多条 External Secret 不必重复生成该 Secret——这也是实践中最容易重复劳动的地方。
- **两个 CRD 就是两个排障锚点**：`SecretStore` 存在与否区分「认证失败」和「取值失败」，能省掉大量盲猜。
- **边界提醒**：示例里的 `token: <vault-password>` 是明文写在 YAML 里的占位值，实际环境应改用 Vault 的 Kubernetes auth method 或短期 token，避免把长期凭据落盘成静态 Secret。
