# 用 K3s、Rancher、Vault 和 Argo CD 在 Kubernetes 上落地 GitOps

> 原文标题：Implementing GitOps on Kubernetes Using K3s, Rancher, Vault and Argo CD
> 原文链接：https://www.cncf.io/blog/2020/11/12/implementing-gitops-on-kubernetes-using-k3s-rancher-vault-and-argo-cd/
> 发布日期：2020-11-12
> 原文作者：Adam Toy

---

## 核心要点

- 整套环境用 Terraform（状态存 S3）在 AWS 上一次性拉起，默认产出 **6 节点 K3s 集群**（3 个 server、3 个 agent），后端存储用 RDS 而不是 etcd。
- K3s 的轻量体现在两点：清掉了一批 alpha 与云厂商插件，并用关系型数据库代替 etcd；Ingress 控制器预装的是 Traefik，所以不用再装别的。
- Argo CD 用 **App-of-Apps** 模式：先 apply 一个 umbrella 应用，由它继续把 Rancher、Vault、cert-manager 等一整套工具拉起来。
- Vault 用 Banzai Cloud 的 bank-vaults 实现，通过 **Admission Webhook** 把密钥直接注入 Pod，从根本上避免把密钥写进 Git 仓库——这是 GitOps 与密钥管理最常见的冲突点。
- 验证 GitOps 是否真的生效的做法是：把 `hello-world.yaml` 的 `replicaCount` 从 5 改成 10、push 到 master，Argo CD 到达刷新周期后会自动补出 5 个新副本。
- 拆环境时有一个 Terraform 管不到的坑：Kubernetes 云 provider 自己创建的 ELB 及其 Security Group 必须手工删除，否则 `terraform destroy` 不干净。

## 导读

这是一篇完整的实操教程，回答的是「怎样在云上用全开源组件搭出一条不把密钥写进 Git 的 GitOps 流水线」。作者从 Terraform 拉起 6 节点 K3s 集群开始，依次处理 kubeconfig、通配 DNS、Argo CD 的 App-of-Apps、Vault 密钥注入、自动同步验证，最后给出销毁步骤。真正值得学的是两个设计取舍：一是用 K3s + RDS 换取控制面轻量，二是用 Vault 的 Admission Webhook 把密钥从 Git 里彻底剥离。读完你能照着重现一套环境，也能理解为什么 GitOps 的最后一公里往往卡在密钥和环境专属配置上。

---

随着 Kubernetes 逐步确立容器编排的行业标准地位，找到有效方式把应用与工具纳入声明式模型，就成了成功的关键。本文中我们会在 AWS 上搭一个 K3s Kubernetes 集群，然后用 Argo CD 与 Vault 实现安全的 GitOps。相关[基础设施](https://github.com/atoy3731/aws-k8s-terraform)与 Kubernetes [umbrella 应用](https://github.com/atoy3731/k8s-tools-app)的源码在此。

下面是我们会用到的组件：

- **[AWS](https://aws.amazon.com/)** —— 作为底层基础设施的云厂商。它负责管理让 Kubernetes 运转所需的虚拟机与网络，并允许外部世界通过 Ingress 进入集群。
- **[K3s](https://k3s.io/)** —— Rancher 开发的轻量级 Kubernetes 发行版。它清理掉了大量 alpha 与云相关插件，同时用关系型数据库（这里是 RDS）代替 etcd 作为后端存储。
- **Rancher** —— 一个 API 驱动、便于管理 Kubernetes 集群的 UI。
- **[Vault](https://www.vaultproject.io/docs/what-is-vault)** —— Hashicorp 的密钥管理实现。我会使用 Banzai Cloud 的 bank-vaults 版本，它允许通过 Admission Webhook 把密钥直接注入 Pod。这大大减轻了把密钥存进 Git 仓库的必要性。
- **[Argo CD](https://argoproj.github.io/argo-cd/)** —— 一个 GitOps 工具，让你把 Kubernetes 资源的状态维护在 Git 里。Argo CD 会自动把 Kubernetes 资源与 Git 仓库中的内容同步，同时确保集群内对 manifest 的手工改动被自动回滚。这样声明式部署模型才有保障。
- **[Cert Manager](https://cert-manager.io/docs/) 或 [LetsEncrypt](https://letsencrypt.org/)** —— 为 Kubernetes Ingress 提供证书的自动签发与续期。

我们从 AWS 基础设施开始。

## 前置条件

你需要在系统上安装以下 CLI：

- Terraform
- Kubectl
- AWS

你还需要 AWS 管理员权限以及一个 access key/secret。如果没有，可以用信用卡注册账号。

最后，你需要一个可管理、可更新的托管域名，用来指向基于 Kubernetes 的弹性负载均衡器（ELB）。如果还没有，我建议在 [NameCheap](https://www.namecheap.com/) 注册账号并买个 `.dev` 域名。它们便宜且好用。

## AWS 基础设施

AWS 基础设施部分，我们用 Terraform 并以 S3 作为状态后端。这样我们就能声明式地定义基础设施，并在需要时迭代变更。看[基础设施仓库](https://github.com/atoy3731/aws-k8s-terraform)，你会看到一个 **k3s/example.tfvars** 文件。我们需要按自己的环境与用例更新它，设置以下值：

- **db\_username** —— 用于 Kubernetes 后端存储的 RDS 实例的管理员用户名。
- **db\_password** —— RDS 用户的管理员密码。通常应在 **terraform apply** 命令行中传入，但为简单起见，我们直接写在文件里。
- **public\_ssh\_key** —— 你的公钥，需要 SSH 到 Kubernetes EC2 机器时使用。
- **keypair\_name** —— 与 public\_ssh\_key 对应的密钥对名称。
- **key\_s3\_bucket\_name** —— 集群创建成功后用于存放 kubeconfig 文件的 bucket。这个名字在 Amazon 全局必须唯一。

如果你要调整集群规格或指定 CIDR（Classless Inter-Domain Routing，无类域间路由），可以设置下面一些可选字段；默认情况下你会得到一个 6 节点（3 server、3 agent）的 K3s 集群。

你还需要创建一个 S3 bucket 来存放 Terraform 状态，并把 **k3s/backends/s3.tfvars** 与 **k3s/main.tf** 两个文件中的 **bucket** 字段都改成它。

所有字段更新完、S3 状态 bucket 建好之后，就可以执行 Terraform 了。先确认你有一个处于 AWS 账号下的管理型 IAM 用户，并在系统上设置了合适的环境变量或 AWS 凭证文件以便调用 AWS API，然后运行：

```
cd k3s/
terraform init -backend-config=backends/s3.tfvars
terraform apply -var-file=example.tfvars
```

执行上述命令后，Terraform 会输出 apply 成功后预期的 AWS 状态。你可以逐项检查，确认无误后输入 **yes**。AWS 资源的创建大约需要 5–10 分钟，时间主要花在 RDS 集群上。

## 验证你的 Kubernetes 集群

Terraform 成功 apply（再等几分钟确保 K3s 部署完成）之后，你需要用下面的命令从 S3 bucket 取回 kubeconfig 文件（把 bucket 名替换成你在 **example.tfvars** 中填的那个）：

```
aws s3 cp s3://YOUR_BUCKET_NAME/k3s.yaml ~/.kube/config
```

这条命令应该能成功完成，之后你就能够与集群通信了。我们来检查节点状态。继续之前，确认它们都处于 **Ready** 状态：

```
$ kubectl get nodes
NAME                         STATUS   ROLES    AGE   VERSION
ip-10-0-1-208.ec2.internal   Ready    <none>   39m   v1.18.9+k3s1
ip-10-0-1-12.ec2.internal    Ready    master   39m   v1.18.9+k3s1
ip-10-0-1-191.ec2.internal   Ready    master   39m   v1.18.9+k3s1
ip-10-0-2-12.ec2.internal    Ready    master   39m   v1.18.9+k3s1
ip-10-0-2-204.ec2.internal   Ready    <none>   39m   v1.18.9+k3s1
ip-10-0-1-169.ec2.internal   Ready    <none>   39m   v1.18.9+k3s1
```

再看一下通过 manifest 自动部署的 Argo CD 的状态：

```
$ kubectl get pods -n kube-system | grep argocd
helm-install-argocd-5jc9s                        0/1     Completed   1          40m
argocd-redis-774b4b475c-8v9s8                    1/1     Running     0          40m
argocd-dex-server-6ff57ff5fd-62v9b               1/1     Running     0          40m
argocd-server-5bf58444b4-mpvht                   1/1     Running     0          40m
argocd-repo-server-6d456ddf8f-h9gvd              1/1     Running     0          40m
argocd-application-controller-67c7856685-qm9hm   1/1     Running     0          40m
```

现在可以继续为 Ingress 配置通配 DNS 并做证书自动化了。

## DNS 配置

DNS 方面，我通过 NameCheap 持有 **atoy.dev** 域名，但你用任何 DNS 提供商都行。我们要做的是创建一条通配 CNAME 记录，把所有请求路由到负责应用入口的 AWS ELB。

首先，进入 [AWS 控制台](https://aws.amazon.com/)，导航到 **EC2** 区域，点击左侧菜单的 **Load Balancers**，获取你的弹性负载均衡器主机名。进入后你应该能看到一个名称由随机字符组成的新 LoadBalancer。如果看它的标签，应该会引用你的新 Kubernetes 集群。

你需要复制该条目中的 **DNS name**。我在 NameCheap 里进入域名的 advanced DNS 页面，为 **\*.demo.atoy.dev** 添加了一条 CNAME 记录，指向你刚从 AWS 复制过来的 DNS name。你可以按自己的提供商与域名做调整。

要验证是否生效，可以安装/使用 nslookup，确认它解析到正确的主机名：

```
$ nslookup test.demo.atoy.dev
Server:  71.252.0.12
Address: 71.252.0.12#53

Non-authoritative answer:
test.demo.atoy.dev canonical name = a4c6dfd75b47a4b1cb85fbccb390fe1f-529310843.us-east-1.elb.amazonaws.com.
Name: a4c6dfd75b47a4b1cb85fbccb390fe1f-529310843.us-east-1.elb.amazonaws.com
Address: 52.20.5.150
Name: a4c6dfd75b47a4b1cb85fbccb390fe1f-529310843.us-east-1.elb.amazonaws.com
Address: 23.20.0.2
```

接下来进入 umbrella 应用。

## Argo CD 与 umbrella 应用

我们已经知道 Argo CD 已部署，现在要用它的 App-of-Apps 部署模型把其余工具一整套部署出来。既然是 GitOps，你需要把 [k8s-tools-app](https://github.com/atoy3731/k8s-tools-app) 仓库 fork 到自己的 GitHub 账号，然后做几处改动以匹配你的环境：

1. 全局查找替换 `https://github.com/atoy3731/k8s-tools-app.git`，改成你 fork 后的仓库 git URL。这样 Argo CD 可以拉取你自己管理的环境。确保你的 Git 仓库是公开的，Argo CD 才能访问。
2. 在 `resources/tools/resources/other-resources.yaml` 中，把 `argoHost` 和 `issuerEmail` 改成你的域名与邮箱。
3. 在 `resources/tools/resources/rancher.yaml` 中，把 hostname 和 email 改成你的域名与邮箱。
4. 在 `resources/apps/resources/hello-world.yaml` 中，把两处 `app.demo.atoy.dev` 的引用改成你的域名。

改完之后，把变更 commit/push 到你 fork 的 GitHub 仓库。现在可以 apply umbrella 应用了。在你本地克隆的仓库中执行：

```
$ kubectl apply -f umbrella-tools.yaml
appproject.argoproj.io/tools created
application.argoproj.io/umbrella-tools created
```

接下来 Argo CD 的魔法就会开始为你的集群置备仓库中定义的所有其他工具。用下面的命令可以列出已部署的应用：

```
$ kubectl get applications -n kube-system
NAME                AGE
other-resources     56m
umbrella-tools      58m
rancher             57m
vault-impl          57m
vault-operator      58m
vault-webhook       57m
cert-manager        57m
cert-manager-crds   58m
```

你需要等大约 5 分钟让一切置备完成，并让 LetsEncrypt 生成 staging 证书。一切按预期运行后，你应该能看到两个生成的 Ingress 条目，可以通过浏览器访问：

```
$ kubectl get ingress -A
NAMESPACE       NAME             CLASS    HOSTS                     ADDRESS                                                                  PORTS     AGE
cattle-system   rancher          <none>   rancher.demo.atoy.dev   a4c6dfd75b47a4b1cb85fbccb390fe1f-529310843.us-east-1.elb.amazonaws.com   80, 443   59m
kube-system     argocd-ingress   <none>   argo.demo.atoy.dev      a4c6dfd75b47a4b1cb85fbccb390fe1f-529310843.us-east-1.elb.amazonaws.com   80, 443   58m
```

现在你可以通过 `https://rancher.YOUR-DOMAIN` 访问 Rancher，通过 `https://argo.YOUR-DOMAIN` 访问 Argo CD。

**注意 1：** 为避免被 LetsEncrypt 限流，我们用的是无效的 staging 证书。你用浏览器访问 Argo、Rancher 或 hello world 应用时，很可能会遇到 SSL 异常。在 Chrome 中，异常页面加载后输入 **thisisunsafe** 即可绕过。你也可以考虑更新 cert-manager 的 [ClusterIssuer](https://docs.cert-manager.io/en/release-0.11/tasks/issuers/index.html) 以使用生产级、受信任的证书。

**注意 2**：K3s 预装了 Traefik 作为 Ingress 控制器，所以我们直接用它来保持简单。

**注意 3**：首次登录 Rancher 时，你需要生成密码并接受用于访问 Rancher 的 URI。表单里应该已经预填了该 URI，直接点 Okay 即可。

**注意 4**：登录 Argo CD 时，用户名为 `admin`，密码是 argocd-server 这个 Pod 的名字。你可以用下面的命令拿到这个 Pod 名（本例中是 argocd-server-5bf58444b4-mpvht）：

```
$ kubectl get pods -n kube-system | grep argocd-server
argocd-server-5bf58444b4-mpvht                   1/1     Running     0          64m
```

现在你应该能打开 Argo CD UI、登录，并看到类似下面的界面。

工具都部署好了，接下来把一个密钥存进 Vault，供 hello world 应用读取。

## 在 Vault 中创建密钥

为了方便，你的工具仓库里有一个辅助脚本。运行下面的命令可以拿到 Vault 管理员 token 与 port-forward 命令：

```
$ sh tools/vault-config.sh
Your Vault root token is: s.qEl4Ftr4DR61dmbH3umRaXP0

Run the following:
export VAULT_TOKEN=s.qEl4Ftr4DR61dmbH3umRaXP0
export VAULT_CACERT=/Users/adam.toy/.vault-ca.crt
kubectl port-forward -n vault service/vault 8200 &

You will then be able to access Vault in your browser at: [https://localhost:8200](https://localhost:8200)
```

执行它输出的命令，然后访问 `https://localhost:8200`。登录时输入上面的 root token。

登录后你应该处于 **Secret Engine** 页面。点击 `secrets/` 条目，再点击右上角的 **Create Secret**。我们创建一个演示密钥，填入以下内容并点击 **Save**。

现在你就有一个可供 hello world 应用读取的密钥了。

## 部署 Hello World 应用

现在回到仓库的父级目录，运行下面的命令部署 hello world 应用：

```
$ kubectl apply -f umbrella-apps.yaml
appproject.argoproj.io/apps created
application.argoproj.io/umbrella-apps created
```

创建完成后，回到 Argo CD UI，你现在应该能看到两个新应用：**umbrella-apps** 和 **demo-app**。点击 demo-app，等待所有资源变为健康状态。

健康之后，你应该可以通过 `https://app.YOUR-DOMAIN` 访问你的应用。

我们再验证一下 Vault 密钥是否被注入到应用 Pod。在 Argo CD UI 的 demo-app 中，点击应用的一个 Pod，然后点击顶部的 **Log** 标签。左侧应该有两个容器，选择 test-deployment 容器。在日志开头，你应该能看到密钥被输出在两条等号行之间。

## 试一试 GitOps

现在来测试 Argo CD，确认我们在仓库中做了改动后它会自动同步。

在你的工具仓库中找到 `resources/apps/resources/hello-world.yaml`，把 `replicaCount` 的值从 5 改成 10。把变更 commit 并 push 到 master 分支，然后回到 Argo CD UI 的 **demo-app**。当 Argo CD 到达刷新周期时，它会自动为我们的应用再部署 5 个副本（如果你不想等，可以在 **umbrella-apps** 这个 Argo 应用上点 Refresh 按钮）。

下图展示了这条链路的关键角色——Git 是唯一事实来源，Argo CD 持续比对并拉回差异：

{{< figure src="/images/posts/cncf/098-implementing-gitops-on-kubernetes-using-k3s-rancher-vault-and-argo-cd/01-flow.svg" caption="GitOps 同步链路：Git 仓库里的 manifest 由 Argo CD 比对并同步到 K3s 集群，手工改动会被自动回滚。" >}}

> 💡 **译注**：Argo CD 的「自动回滚」并不是一个额外的保护机制，而是「Git 为唯一事实来源」这条原则的必然结果：控制器持续比较 Git 中的期望状态与集群实际状态，任何只在集群里发生的改动都会被识别为漂移（drift）并被覆盖。这也是为什么 Vault 注入密钥这一步必须用 Admission Webhook 而不能靠 `kubectl edit`——凡是手工写入集群的东西，GitOps 都会视为偏差。

## 销毁环境

如果你准备销毁集群，需要先进入 AWS 控制台的 EC2 服务并点击 Load Balancers。你会看到一个由 Kubernetes 云 provider 创建、但不由 Terraform 管理的 ELB，需要手动清理。同时还要删除这个 ELB 所使用的 Security Group。

清理完 ELB 后，运行下面的命令并在提示时输入 “yes”：

```
terraform destroy -var-file=example.tfvars
```

## 下一步

我们已经有了一套很好的工具集来用 GitOps 部署应用。下一步做什么？如果你想挑战一下，我建议在 hello world 应用旁边部署你自己的应用，甚至尝试通过更新应用 manifest 仓库里的镜像 tag 来实现 CI/CD。这样一来，当新的应用镜像构建出来时，新 tag 会自动更新到 manifest 仓库，Argo CD 就会部署新版本。

希望你喜欢这篇内容并学到新东西！感谢阅读。

---

## 总结

- 这套方案的骨架是「Terraform 管基础设施、Argo CD 管工作负载、Vault 管密钥」三权分立，各管一段，互不越界。
- 用 K3s + RDS 代替 etcd 是有明确代价的取舍：控制面更轻、更少云插件依赖，但引入了托管数据库这一层额外组件与成本。
- App-of-Apps 是避免手工逐个 apply 的关键：先落一个 umbrella 应用，其余组件靠它递归拉起，新增工具只需改 Git。
- GitOps 与密钥管理的冲突靠 bank-vaults 的 Admission Webhook 解决——密钥在 Pod 创建时注入，Git 里只有引用，这才是「什么都能进 Git」的前提。
- 两个易踩的坑：staging 证书无效需要手动绕过（或改用生产 ClusterIssuer）；Kubernetes 云 provider 自建的 ELB 与 Security Group 不在 Terraform 状态里，销毁前必须手工清理。
