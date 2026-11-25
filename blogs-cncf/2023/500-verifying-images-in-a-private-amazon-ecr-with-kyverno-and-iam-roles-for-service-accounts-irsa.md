# 在私有 Amazon ECR 中用 Kyverno 与 IRSA 校验镜像

> 原文标题：Verifying images in a private Amazon ECR with Kyverno and IAM Roles for Service Accounts (IRSA)
> 原文链接：https://www.cncf.io/blog/2023/08/29/verifying-images-in-a-private-amazon-ecr-with-kyverno-and-iam-roles-for-service-accounts-irsa/
> 发布日期：2023-08-29

---

## 核心要点

- 在 EKS 上做供应链安全，需要 Kyverno 从私有 ECR 拉取镜像签名，而把凭证塞进 Secret 难以在多集群间自动化管理。
- 改用 IRSA：把 IAM role 绑到 Kyverno 的 ServiceAccount，凭 OIDC 联合身份换取短期凭证，集群里不再存长期 access key。
- 授权范围收窄到一个 IAM policy：只放行 `signer:GetSigningProfile`、`SignPayload`、`GetRevocationStatus` 等 6 个 action。
- 用 `eksctl create iamserviceaccount` 一条命令完成 role 创建、信任策略写入与 ServiceAccount 注解。
- 有一个容易漏掉的加固点：必须限制实例元数据访问（`--http-tokens required`、hop-limit 为 1），否则不用 IRSA 的 Pod 会继承节点实例角色的权限。
- 验证结果明确：用已签名镜像 `--dry-run=server` 创建 Pod 通过，未签名镜像被 webhook 拒绝，报错为 `no signature is associated with ...`。

## 导读

EKS 上的镜像签名校验有一个现实难题：Kyverno 的 `verifyImages` 规则要读私有 ECR 里的签名，就必须先有仓库凭证。传统做法是把凭证放进 Secret，但它在多集群、多环境里既难分发也难轮转，这篇文章给出的替代方案是把 AWS 的 IRSA 机制接到 Kyverno 的 ServiceAccount 上——Pod 不需要任何静态密钥，靠投射进容器的 webhook token 去 STS 换短期凭证。作者按「建集群 → 装 Kyverno → 建 OIDC Provider → 建 IAM policy → 绑定 ServiceAccount → 跑策略」的顺序给了完整命令，并附上信任策略、附加策略、SA 注解、注入环境变量四组验证输出，最后用一次成功、一次失败的 Pod 创建证明整条链路真的通了。如果你正在 EKS 上落地准入控制与供应链安全，这篇可以直接当操作手册用。

---

在 Amazon Elastic Kubernetes Service（EKS）上运行工作负载时，校验容器镜像签名与其他元数据是保障供应链安全的关键一环。为达成这一点，你可以配置 Kyverno——一个面向 Kubernetes 设计的 CNCF 策略引擎——让它从 ECR 私有仓库拉取数据来完成镜像校验。你也可以[通过 Secret 传入凭证](https://kyverno.io/docs/writing-policies/verify-images/sigstore/#using-private-registries)，但在多个集群之间管理和自动化这些 Secret 相当困难。本文介绍另一种方法：借助 Kyverno 与 EKS 中的 IRSA（IAM Roles for Service Accounts），把认证过程简化下来。

运行在 Pod 容器里的应用（例如 Kyverno）可以利用 AWS Identity and Access Management（IAM）权限，通过 AWS SDK 向 AWS 服务发起 API 请求。IRSA 让这类应用的凭证管理变得可控：你不必手工创建并分发 AWS 凭证给容器，而是把一个 IAM role 关联到某个 Kubernetes ServiceAccount，再让 Pod 使用这个 ServiceAccount。完整步骤见[官方文档](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)。本文会带你走完给 Kyverno ServiceAccount 启用 IAM role 的全过程，并用 Kyverno 的 `verifyImages` 规则验证它确实生效。

{{< figure src="/images/posts/cncf/500-verifying-images-in-a-private-amazon-ecr-with-kyverno-and-iam-roles-for-service-accounts-irsa/01-irsa-chain.svg"
    caption="校验链路：API Server 收到 Pod 创建请求后把 AdmissionReview 发给 Kyverno，Kyverno 用 ServiceAccount token 向 STS 换取临时凭证，再去 ECR 拉取签名与 manifest 完成校验。" >}}

## 搭建 EKS 集群

首先需要[创建一个 EKS 集群](https://docs.aws.amazon.com/eks/latest/userguide/create-cluster.html)。然后用 AWS CLI 把集群信息更新进 kubeconfig：

```
$ aws eks update-kubeconfig --region us-west-2 --name kyverno-irsa
Added new context arn:aws:eks:us-west-2:xxxxxxxxxxxx:cluster/kyverno-irsa to /Users/kyverno/.kube/config
```

kubeconfig 更新后，可以用下面的命令确认集群状态：

```
$ kubectl get node
NAME                                          STATUS   ROLES    AGE   VERSION
ip-172-31-56-181.us-west-2.compute.internal   Ready    <none>   1h   v1.27.3-eks-a5565ad
```

> 💡 **译注**：为什么一定要限制实例元数据访问？IRSA 只是给 Pod 增加了「用 webhook token 换 STS 凭证」这条链路，并没有切断原有的链路——Pod 仍然可以访问节点上的 169.254.169.254 拿到工作节点的实例角色。也就是说，没配 IRSA 的 Pod 反而拥有一个权限可能更大的隐式身份。把 `http-tokens` 设为 `required`、hop limit 设为 1，实质上是让绕过 IRSA 的那条捷径失效，IRSA 才是唯一入口。

注意：启用 IRSA 后，Pod 的凭证链会改为使用 IRSA token，但 Pod 依然可能继承分配给工作节点的实例配置文件的权限。你需要阻断对实例元数据的访问，防止未使用 IRSA 的 Pod 继承工作节点上的 role。

可以按这份[指南](https://aws.github.io/aws-eks-best-practices/security/docs/iam/#restrict-access-to-the-instance-profile-assigned-to-the-worker-node)限制访问，例如：

```
aws ec2 modify-instance-metadata-options --instance-id <instance-id> --http-tokens required --http-put-response-hop-limit 1
```

## 安装 Kyverno

集群就绪后，用 Helm [把 Kyverno 装进集群](https://kyverno.io/docs/installation/methods/)：

```
helm upgrade --install kyverno kyverno/kyverno --namespace kyverno --create-namespace
```

## 为 ServiceAccount 启用 IAM role

{{< figure src="/images/posts/cncf/500-verifying-images-in-a-private-amazon-ecr-with-kyverno-and-iam-roles-for-service-accounts-irsa/02-irsa-layers.svg"
    caption="IRSA 凭证的注入层次：ServiceAccount 注解触发 Pod identity webhook 注入 webhook token 与环境变量，Kyverno 再用它们向 STS 换取临时凭证。" >}}

### 为集群创建 IAM OIDC Provider

要启用 IRSA，需要先为 EKS 集群创建一个 IAM OIDC provider。OIDC issuer URL 可以用 AWS CLI 取到。下面的命令取的是集群 `kyverno-irsa` 的 provider，请换成你自己的集群名：

```
export cluster_name=kyverno-irsa
oidc_id=$(aws eks describe-cluster --name $cluster_name --query "cluster.identity.oidc.issuer" --output text | cut -d '/' -f 5)
```

确认账号里是否已存在与该集群 ID 对应的 IAM OIDC provider。

```
aws iam list-open-id-connect-providers | grep $oidc_id | cut -d "/" -f4
```

如果有输出，说明集群已经有 IAM OIDC provider；如果没有输出，说明该集群还没有关联的 OIDC provider，可以用 `eksctl` 创建：

```
$ eksctl utils associate-iam-oidc-provider --cluster $cluster_name --approve
2023-08-14 21:16:31 [ℹ]  will create IAM Open ID Connect provider for cluster "kyverno-irsa" in "us-west-2"
2023-08-14 21:16:33 [✔]  created IAM Open ID Connect provider for cluster "kyverno-irsa" in "us-west-2"
```

### 配置 Kubernetes ServiceAccount 以承担 IAM role

要把 IAM role 关联到 Kubernetes ServiceAccount，需要先为该 IAM role 创建一条 IAM policy。如果你想复用已有 policy，可以跳过这一步。

创建一个包含下列权限的自定义 policy。注意在生产环境中最好不要用通配符，而应显式指定资源：

```
cat >notation-signer-policy.json <<EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "signer:GetSigningProfile",
                "signer:ListSigningProfiles",
                "signer:SignPayload",
                "signer:GetRevocationStatus",
                "signer:DescribeSigningJob",
                "signer:ListSigningJobs"
            ],
            "Resource": "*"
        }
    ]
}
EOF
```

创建 IAM policy：

```
aws iam create-policy --policy-name notation-signer-policy --policy-document file://notation-signer-policy.json
```

配置 Kubernetes ServiceAccount 承担 IAM role，可以用 `eksctl` 创建 IAM service account。

如果你的 Kyverno 是默认配置安装的，可以直接运行下面的命令创建 IAM service account；否则请把 ServiceAccount 名称与命名空间替换成你自己的值。

```
$ eksctl create iamserviceaccount --override-existing-serviceaccounts kyverno-admission-controller --namespace kyverno --cluster kyverno-irsa --role-name kyverno-irsa --attach-policy-arn arn:aws:iam::xxxxxxxxxxxx:policy/notation-signer-policy --approve
2023-08-14 21:18:17 [ℹ]  1 iamserviceaccount (kyverno/kyverno-admission-controller) was included (based on the include/exclude rules)
2023-08-14 21:18:17 [!]  metadata of serviceaccounts that exist in Kubernetes will be updated, as --override-existing-serviceaccounts was set
2023-08-14 21:18:17 [ℹ]  1 task: { 
    2 sequential sub-tasks: { 
        create IAM role for serviceaccount "kyverno/kyverno-admission-controller",
        create serviceaccount "kyverno/kyverno-admission-controller",
    } }2023-08-14 21:18:17 [ℹ]  building iamserviceaccount stack "eksctl-kyverno-irsa-addon-iamserviceaccount-kyverno-kyverno-admission-controller"
2023-08-14 21:18:17 [ℹ]  deploying stack "eksctl-kyverno-irsa-addon-iamserviceaccount-kyverno-kyverno-admission-controller"
2023-08-14 21:18:18 [ℹ]  waiting for CloudFormation stack "eksctl-kyverno-irsa-addon-iamserviceaccount-kyverno-kyverno-admission-controller"
2023-08-14 21:18:54 [ℹ]  waiting for CloudFormation stack "eksctl-kyverno-irsa-addon-iamserviceaccount-kyverno-kyverno-admission-controller"
2023-08-14 21:18:55 [ℹ]  serviceaccount "kyverno/kyverno-admission-controller" already exists
2023-08-14 21:18:55 [ℹ]  updated serviceaccount "kyverno/kyverno-admission-controller"
```

创建完 IAM service account 后，可以逐项验证 role 与 ServiceAccount 是否配置正确。

确认 IAM role 的信任策略配置正确：

```
$ aws iam get-role --role-name kyverno-irsa --query Role.AssumeRolePolicyDocument
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Federated": "arn:aws:iam::xxxxxxxxxxxx:oidc-provider/oidc.eks.us-west-2.amazonaws.com/id/2EA2DE9A6C72778FA517C24D7BBE2916"
            },
            "Action": "sts:AssumeRoleWithWebIdentity",
            "Condition": {
                "StringEquals": {
                    "oidc.eks.us-west-2.amazonaws.com/id/2EA2DE9A6C72778FA517C24D7BBE2916:aud": "sts.amazonaws.com",
                    "oidc.eks.us-west-2.amazonaws.com/id/2EA2DE9A6C72778FA517C24D7BBE2916:sub": "system:serviceaccount:kyverno:kyverno-admission-controller"
                }
            }
        }
    ]
}
```

确认上一步附加到 role 上的 policy 确实在 role 上：

```
$ aws iam list-attached-role-policies --role-name kyverno-irsa --query AttachedPolicies --output text
arn:aws:iam::xxxxxxxxxxxx:policy/notation-signer-policy notation-signer-policy
```

确认 Kyverno 的 ServiceAccount 已带上 role 注解：

```
$ kubectl describe serviceaccount kyverno-admission-controller -n kyverno

Name:                kyverno-admission-controller
Namespace:           kyverno
Annotations:         eks.amazonaws.com/role-arn: arn:aws:iam::xxxxxxxxxxxx:role/kyverno-irsa
```

确认环境变量已注入 admission controller：

```
$ kubectl get pod -n kyverno -l app.kubernetes.io/component=admission-controller -o yaml | grep AWS -A2
      - name: AWS_STS_REGIONAL_ENDPOINTS
        value: regional
      - name: AWS_DEFAULT_REGION
        value: us-west-2
      - name: AWS_REGION
        value: us-west-2
      - name: AWS_ROLE_ARN
        value: arn:aws:iam::xxxxxxxxxxxx:role/kyverno-irsa
      - name: AWS_WEB_IDENTITY_TOKEN_FILE
        value: /var/run/secrets/eks.amazonaws.com/serviceaccount/token
```

如果看不到这些环境变量，试着重启 Pod 让变量被注入；如果仍然看不到，请按[这里](https://repost.aws/knowledge-center/eks-troubleshoot-irsa-errors)检查 Pod identity webhook 的配置是否存在且有效。

## 用 IRSA 与 Kyverno 校验 ECR 私有镜像

要测试 IRSA 与 Kyverno 是否配合正常，可以分别用已签名镜像和未签名镜像创建 Pod，用 Kyverno 策略校验容器镜像签名。如果 IAM role 承担配置正确，Pod 应当创建成功；否则 Kyverno 会拒绝该请求。

本文使用的测试镜像由 Notary 签名。如果你手上没有可用于测试的已签名镜像，可以按这份指导[用 Notation 给私有 ECR 镜像签名](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-signing.html)。

你可以用 Notation 查看所有签名。下面是测试镜像 `xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation:v1` 的全部签名与被签名产物的检查结果：

```
✗ notation inspect xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation:v1
Inspecting all signatures for signed artifact
xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation@sha256:b31bfb4d0213f254d361e0079deaaebefa4f82ba7aa76ef82e90b4935ad5b105
└── application/vnd.cncf.notary.signature
    └── sha256:86abf8af48c152f871a5ea56a62a9302e145760089db926420e72c1bbd0de07d
        ├── media type: application/jose+json
        ├── signature algorithm: RSASSA-PSS-SHA-256
        ├── signed attributes
        │   ├── signingScheme: notary.x509
        │   └── signingTime: Fri Aug 11 16:37:40 2023
        ├── user defined attributes
        │   └── (empty)
        ├── unsigned attributes
        │   └── signingAgent: Notation/1.0.0
        ├── certificates
        │   └── SHA256 fingerprint: da1f2d7d648dfacc7ebd59f98a9f35c753c331d80ca4280bb94060f4af4a5357
        │       ├── issued to: CN=test,O=Notary,L=Seattle,ST=WA,C=US
        │       ├── issued by: CN=test,O=Notary,L=Seattle,ST=WA,C=US
        │       └── expiry: Thu May 19 21:15:18 2033
        └── signed artifact
            ├── media type: application/vnd.docker.distribution.manifest.v2+json
            ├── digest: sha256:b31bfb4d0213f254d361e0079deaaebefa4f82ba7aa76ef82e90b4935ad5b105
            └── size: 938
```

下面的策略校验 `test-shuting` 命名空间中 Pod 的镜像签名，你可以按需调整策略以校验不同的镜像：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  annotations:
    pod-policies.kyverno.io/autogen-controllers: none
  name: test-irsa
spec:
  background: true
  rules:
  - match:
      resources:
        kinds:
        - Pod
        namespaces:
        - test-shuting
    name: check-digest
    verifyImages:
    - attestors:
      - count: 1
        entries:
        - certificates:
            cert: |-
              -----BEGIN CERTIFICATE-----
              ...
              ...
              ...
              -----END CERTIFICATE-----
      imageReferences:
      - xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting*
      mutateDigest: true
      required: true
      type: Notary
      verifyDigest: true
  validationFailureAction: Enforce
  webhookTimeoutSeconds: 30
```

策略装进集群后，用已签名镜像创建 Pod，检查创建是否通过：

```
$ kubectl -n test-shuting run test --image=xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation:v1 --dry-run=server
pod/test created (server dry run)
```

接着用未签名镜像创建 Pod，由于该镜像没有关联任何签名，创建会被 Kyverno 拦下：

```
$ kubectl -n test-shuting run test --image=xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation:v1-unsigned --dry-run=server

Error from server: admission webhook "mutate.kyverno.svc-fail" denied the request: 

resource Pod/test-shuting/test was blocked due to the following policies 

test-irsa:
  check-digest: 'failed to verify image xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation:v1-unsigned:
    .attestors[0].entries[0]: failed to verify xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation@sha256:74a98f0e4d750c9052f092a7f7a72de7b20f94f176a490088f7a744c76c53ea5:
    no signature is associated with "xxxxxxxxxxxx.dkr.ecr.us-west-2.amazonaws.com/test-shuting-notation@sha256:74a98f0e4d750c9052f092a7f7a72de7b20f94f176a490088f7a744c76c53ea5",
    make sure the artifact was signed successfully'
```

### 结论

借助 Kyverno 与 IRSA，EKS 中 Kubernetes ServiceAccount 的 IAM role 承担配置可以大幅简化。这种做法通过确保对 AWS 资源的细粒度访问控制，提升了集群的安全性。按本文给出的步骤，你可以轻松在自己的 EKS 集群里搭好并测试 IRSA。

---

## 总结

- **问题不在签名，而在凭证分发**。镜像签名校验本身是准入阶段的一次外部调用，真正的运维痛点是「Kyverno 怎么拿到私有 ECR 的读取权限」，尤其在多集群批量管理时。
- **IRSA 把凭证从静态 Secret 变成可轮转的投射 token**。ServiceAccount 加一行 `eks.amazonaws.com/role-arn` 注解，Pod identity webhook 就会注入 `AWS_ROLE_ARN` 与 `AWS_WEB_IDENTITY_TOKEN_FILE`，Kyverno 用 AWS SDK 时自动走这条链路。
- **两个必查点不能漏**：一是信任策略 `Condition.sub` 必须精确匹配 `system:serviceaccount:kyverno:kyverno-admission-controller`，写错命名空间就换不到凭证；二是必须关闭节点的实例元数据访问，否则非 IRSA Pod 会绕过整套机制。
- **策略侧的关键开关是 `mutateDigest` 与 `verifyDigest`**，配合 `validationFailureAction: Enforce` 与 30 秒的 `webhookTimeoutSeconds`。因为校验要拉远端签名，超时值设得太小会让正常 Pod 被卡住。
- **验证方式很省事**：用 `kubectl run --dry-run=server` 就能触发完整准入链路，不需要真的把 Pod 跑起来，适合在 CI 里做冒烟测试。
