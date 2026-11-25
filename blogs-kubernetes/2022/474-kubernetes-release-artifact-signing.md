# Kubernetes 1.26：我们开始为二进制发布产物签名了！

> 原文标题：Kubernetes 1.26: We're now signing our binary release artifacts!
> 原文链接：https://kubernetes.io/blog/2022/12/12/kubernetes-release-artifact-signing/
> 发布日期：2022-12-12
> 原文作者：Sascha Grunert

---

## 核心要点

- 从 Kubernetes v1.26 起，除了此前已签名的容器镜像（v1.24 起），**二进制产物**也纳入签名范围，该能力整体从 Alpha 转为 Beta。
- 签名覆盖客户端/服务端/源码 tarball、`bin` 下的二进制、SBOM（`kubernetes-release.spdx`）以及构建来源证明（`provenance.json`），统一用 [cosign](https://github.com/sigstore/cosign) 以无密钥（keyless）方式完成。
- 每个产物旁边会多出两个文件：`*.sig`（签名）与 `*.cert`（证书），配合 `cosign verify-blob` 即可在客户端本地验证完整性。
- 验证结果里带一个 rekor 透明日志的 UUID，可用 `rekor-cli get --uuid ...` 反查这次签名发生的准确时间与内容哈希。
- 签名用的是 OIDC 身份（keyless），因此不存在「公钥怎么分发」这个问题——校验锚点是透明日志，而不是某个要手动分发的密钥。

## 导读

下载 `kubectl` 时，你怎么确认这个二进制就是 Kubernetes 发布团队构建的那个、而不是中间人塞给你的？过去的路子是「对一下 SHA256」——可哈希清单本身也是从同一个服务器下载的，攻击者能改二进制就能改清单。v1.26 起发布的每个产物都附带 cosign 签名与证书，并且签名被记入公开的 rekor 透明日志，使「事后偷偷换一个产物」变成可检测的行为。本文给出完整的验证命令和输出解读，也说明这条路还差什么（还在考虑用 Kubernetes 自有的根信任与透明日志）。所有步骤同样适用于镜像，官方文档里已有完整说明。

---

Kubernetes 特别兴趣小组（SIG）Release 荣幸地宣布：我们正在对所有发布产物进行数字签名，并且这方面的工作在 Kubernetes 中已经达到 *beta*。

为产物签名，让最终用户有机会验证所下载资源的完整性。它可以在客户端侧直接缓解中间人攻击，从而确保提供产物的远端是可信的。我们过去工作的总体目标，是为签名所有 Kubernetes 相关产物定义所用的工具链，并为相关项目（例如 [kubernetes-sigs](https://github.com/kubernetes-sigs) 中的那些）提供标准化的签名流程。

我们此前已经对全部正式发布的容器镜像做了签名（从 Kubernetes v1.24 起）。镜像签名在 v1.24 和 v1.25 是 Alpha。到了 v1.26，我们把所有**二进制产物**也加入了签名流程！这意味着现在所有[客户端、服务端与源码 tarball](https://github.com/kubernetes/kubernetes/blob/release-1.26/CHANGELOG/CHANGELOG-1.26.md#downloads-for-v1260)、[二进制产物](https://gcsweb.k8s.io/gcs/kubernetes-release/release/v1.26.0/bin)、[软件物料清单（SBOM）](https://dl.k8s.io/release/v1.26.0/kubernetes-release.spdx)以及[构建来源证明](https://dl.k8s.io/release/v1.26.0/provenance.json)都会使用 [cosign](https://github.com/sigstore/cosign) 签名。从技术上说，我们现在会在产物旁边一并发布额外的 `*.sig`（签名）与 `*.cert`（证书）文件，用于验证其完整性。

要验证一个产物，例如 `kubectl`，你可以把签名与证书连同二进制一起下载下来。由于正式版当时还没发布，我用 v1.26 的候选版本 `rc.1` 做演示：

```
curl -sSfL https://dl.k8s.io/release/v1.26.0-rc.1/bin/linux/amd64/kubectl -o kubectl
curl -sSfL https://dl.k8s.io/release/v1.26.0-rc.1/bin/linux/amd64/kubectl.sig -o kubectl.sig
curl -sSfL https://dl.k8s.io/release/v1.26.0-rc.1/bin/linux/amd64/kubectl.cert -o kubectl.cert
```

然后就可以用 [`cosign`](https://github.com/sigstore/cosign) 验证 `kubectl`：

```
COSIGN_EXPERIMENTAL=1 cosign verify-blob kubectl --signature kubectl.sig --certificate kubectl.cert
```

```
tlog entry verified with uuid: 5d54b39222e3fa9a21bcb0badd8aac939b4b0d1d9085b37f1f10b18a8cd24657 index: 8173886
Verified OK
```

这个 UUID 可以用来查询 [rekor](https://github.com/sigstore/rekor) 透明日志：

```
rekor-cli get --uuid 5d54b39222e3fa9a21bcb0badd8aac939b4b0d1d9085b37f1f10b18a8cd24657
```

```
LogID: c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d
Index: 8173886
IntegratedTime: 2022-11-30T18:59:07Z
UUID: 24296fb24b8ad77a5d54b39222e3fa9a21bcb0badd8aac939b4b0d1d9085b37f1f10b18a8cd24657
Body: {
  "HashedRekordObj": {
    "data": {
      "hash": {
        "algorithm": "sha256",
        "value": "982dfe7eb5c27120de6262d30fa3e8029bc1da9e632ce70570e9c921d2851fc2"
      }
    },
    "signature": {
      "content": "MEQCIH0e1/0svxMoLzjeyhAaLFSHy5ZaYy0/2iQl2t3E0Pj4AiBsWmwjfLzrVyp9/v1sy70Q+FHE8miauOOVkAW2lTYVug==",
      "publicKey": {
        "content": "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUN2akNDQWthZ0F3SUJBZ0lVRldab0pLSUlFWkp3LzdsRkFrSVE2SHBQdi93d0NnWUlLb1pJemowRUF3TXcKTnpFVk1CTUdBMVVFQ2hNTWMybG5jM1J2Y21VdVpHVjJNUjR3SEFZRFZRUURFeFZ6YVdkemRHOXlaUzFwYm5SbApjbTFsWkdsaGRHVXdIaGNOTWpJeE1UTXdNVGcxT1RBMldoY05Nakl4TVRNd01Ua3dPVEEyV2pBQU1Ga3dFd1lICktvWkl6ajBDQVFZSUtvWkl6ajBEQVFjRFFnQUVDT3h5OXBwTFZzcVFPdHJ6RFgveTRtTHZSeU1scW9sTzBrS0EKTlJDM3U3bjMreHorYkhvWVkvMUNNRHpJQjBhRTA3NkR4ZWVaSkhVaWFjUXU4a0dDNktPQ0FXVXdnZ0ZoTUE0RwpBMVVkRHdFQi93UUVBd0lIZ0RBVEJnTlZIU1VFRERBS0JnZ3JCZ0VGQlFjREF6QWRCZ05WSFE0RUZnUVV5SmwxCkNlLzIzNGJmREJZQ2NzbXkreG5qdnpjd0h3WURWUjBqQkJnd0ZvQVUzOVBwejFZa0VaYjVxTmpwS0ZXaXhpNFkKWkQ4d1FnWURWUjBSQVFIL0JEZ3dOb0UwYTNKbGJDMXpkR0ZuYVc1blFHczRjeTF5Wld4bGJtY3RjSEp2WkM1cApZVzB1WjNObGNuWnBZMlZoWTJOdmRXNTBMbU52YlRBcEJnb3JCZ0VFQVlPL01BRUJCQnRvZEhSd2N6b3ZMMkZqClkyOTFiblJ6TG1kdmIyZHNaUzVqYjIwd2dZb0dDaXNHQVFRQjFua0NCQUlFZkFSNkFIZ0FkZ0RkUFRCcXhzY1IKTW1NWkhoeVpaemNDb2twZXVONDhyZitIaW5LQUx5bnVqZ0FBQVlUSjZDdlJBQUFFQXdCSE1FVUNJRXI4T1NIUQp5a25jRFZpNEJySklXMFJHS0pqNkQyTXFGdkFMb0I5SmNycXlBaUVBNW4xZ283cmQ2U3ZVeXNxeldhMUdudGZKCllTQnVTZHF1akVySFlMQTUrZTR3Q2dZSUtvWkl6ajBFQXdNRFpnQXdZd0l2Tlhub3pyS0pWVWFESTFiNUlqa1oKUWJJbDhvcmlMQ1M4MFJhcUlBSlJhRHNCNTFUeU9iYTdWcGVYdThuTHNjVUNNREU4ZmpPZzBBc3ZzSXp2azNRUQo0c3RCTkQrdTRVV1UrcjhYY0VxS0YwNGJjTFQwWEcyOHZGQjRCT2x6R204K093PT0KLS0tLS1FTkQgQ0VSVElGSUNBVEUtLS0tLQo="
      }
    }
  }
}
```

> 💡 **译注**：为什么 keyless 反而更可信？传统做法是发布方维护一对长期密钥，你得先想办法安全地拿到公钥——这就是分发难题，也是被攻击的入口。cosign 的 keyless 模式把「我是谁」交给 OIDC 身份（这里是 Kubernetes 发布流水线的服务账号），签发一张短时效证书，签完就把签名连同证书一起写进 rekor 透明日志。验证方不需要预置任何公钥，只需确认「证书里的身份确实是那个流水线」并且「这条日志记录确实存在且未被篡改」。信任的锚点从「一把要分发的钥匙」换成了「一个谁都能查、但谁都不能悄悄改的公开账本」。

`HashedRekordObj.signature.content` 应该与 `kubectl.sig` 文件内容一致，`HashedRekordObj.signature.publicKey.content` 应该与 `kubectl.cert` 的内容完全相同。也可以不下载签名与证书，直接指定远端的证书与签名位置：

```
COSIGN_EXPERIMENTAL=1 cosign verify-blob kubectl \
    --signature https://dl.k8s.io/release/v1.26.0-rc.1/bin/linux/amd64/kubectl.sig \
    --certificate https://dl.k8s.io/release/v1.26.0-rc.1/bin/linux/amd64/kubectl.cert
```

```
tlog entry verified with uuid: 5d54b39222e3fa9a21bcb0badd8aac939b4b0d1d9085b37f1f10b18a8cd24657 index: 8173886
Verified OK
```

上述所有步骤，以及如何验证容器镜像，都在关于[验证已签名的 Kubernetes 产物](/docs/tasks/administer-cluster/verify-signed-artifacts/)的官方文档中有说明。在接下来的某个 Kubernetes 版本中，我们将努力让整体方案更成熟，确保真正**所有** Kubernetes 产物都被签名。此外，我们正在考虑使用 Kubernetes 自有的基础设施来完成签名（根信任）与验证（透明日志）流程。

下图是这套验证在客户端侧的实际数据路径：

{{< figure src="/images/posts/kubernetes/474-kubernetes-release-artifact-signing/01-verify-flow.svg"
    caption="验证链路：产物、签名、证书三者一起下载，cosign 校验后到 rekor 透明日志确认这条签名记录真实存在，任何一环被替换都会失败。" >}}

## 参与其中

如果你有兴趣为 SIG Release 做贡献，可以考虑申请即将启动的 v1.27 shadowing 计划（关注 [k-dev](https://groups.google.com/a/kubernetes.io/g/dev) 上的公告），或者加入我们的[周会](http://bit.ly/k8s-sig-release-meeting)打个招呼。

我们期待在未来的 Kubernetes 版本中做出更多这样出色的变更。例如，我们正在推进 [Kubernetes 发布流程的 SLSA Level 3 合规](https://github.com/kubernetes/enhancements/issues/3027)，以及[把 kubernetes/kubernetes 的默认分支名改为 `main`](https://github.com/kubernetes/enhancements/issues/2853)。

感谢阅读这篇博客！我想借这个机会，特别感谢所有参与的 SIG Release 成员，感谢他们按时交付了这一特性！

欢迎通过 [SIG Release 邮件列表](https://groups.google.com/g/kubernetes-sig-release)或 [#sig-release](http://slack.k8s.io) Slack 频道联系我们。

## 附加资源

- [签名发布产物增强提案](https://github.com/kubernetes/enhancements/issues/3031)

---

## 总结

- **变化点**：v1.26 之前只有容器镜像有签名，现在 tarball、`bin` 下的二进制、SBOM、`provenance.json` 都签；机制是 keyless cosign + rekor 透明日志。
- **怎么验证**：把产物与同名 `.sig`、`.cert` 一起下载，跑 `COSIGN_EXPERIMENTAL=1 cosign verify-blob <artifact> --signature ... --certificate ...`，看到 `Verified OK` 才算通过。
- **输出怎么读**：`tlog entry verified` 说明这条签名已在透明日志中登记；UUID 可交给 `rekor-cli get` 反查签名时间（`IntegratedTime`）与内容哈希，用来确认「你手里这个文件」就是「当时被签的那个文件」。
- **局限**：仍是 Beta，根信任与透明日志目前依赖 sigstore 的公共服务，项目正在考虑改用 Kubernetes 自有基础设施；另外验证只证明「产物来自发布流水线」，不证明「这个版本没有漏洞」。

一句话概括：从 v1.26 开始，判断一个 `kubectl` 是否可信，不再靠跟同一个服务器对哈希，而是靠一个公开、可审计、事后无法篡改的签名记录。
