# Grafana 安全更新：GPG 签名密钥轮换的事后复盘与时间线

> 原文标题：Grafana security update: Post-incident review and timeline for GPG signing key rotation
> 原文链接：https://grafana.com/blog/grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation/
> 发布日期：2023-09-07

---


## 核心要点

- 2023 年 8 月 24 日，我们通报了用于为软件包签名的 GPG 私钥和口令被无意共享一事
- 在大量日志中，我们只发现另一次该密钥暴露的记录，时间是在它被发现之前的 8 月 1 日
- 225E 6A9B BB15 A37E 95EB 6312 C66A 51CC B44C 27E0
- 任何包含安全修复的补丁，我们都会在此发布摘要、修复方案与缓解细节
- 随后我们建议 apt 与 yum 仓库的用户更新受信任证书，以安全地继续使用我们的仓库

## 导读

2023 年 8 月 24 日，我们[通报了用于为软件包签名的 GPG 私钥和口令被无意共享](https://grafana.com/blog/2023/08/24/grafana-security-update-gpg-signing-key-rotation/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)一事。按照最佳实践，我们立即在[完整的 GPG 公钥链](https://apt.grafana.com/gpg-full.key?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)上吊销了已暴露的证书，并签发了新的公钥。随后我们建议 `apt` 与 `yum` 仓库的用户更新受信任证书，以安全地继续使用我们的仓库。（全文分 6 个小节展开。）

---

出于速度与透明度的考虑，我们在密钥更换期间就尽快公布了这一消息。

现在，我们已完成事后复盘，希望把结果同步给大家。

## 摘要

2023 年 8 月 24 日，我们用于为软件包签名的 [GPG 私钥与口令](https://grafana.com/blog/2023/08/24/grafana-security-update-gpg-signing-key-rotation/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)在我们自己的 CI 日志中被暴露。在一次可复现构建（reproducible build）改造中，我们对 CI 服务如何处理密钥脱敏与子 shell 做了错误假设。

不幸的是，密钥是以明文被记录到日志中的，因此我们启动了密钥轮换与包重签流程。在大量日志中，我们只发现另一次该密钥暴露的记录，时间是在它被发现之前的 8 月 1 日。

### 事故是怎么发生的

签名密钥并不存放在 CI/CD 中；但对于某些流水线，我们目前确实需要密钥在构建期可用。在少数遗留的 CI 流水线里，我们仍会把签名密钥提供给构建用于签名。我们此前已在推进改造构建机制以移除这一依赖，但泄漏发生时，这项变更尚未推广到 Grafana 的构建中。

需要澄清的是，密钥并非因任何形式的权限提升而暴露，第三方在任何时候都未获得访问权。我们也未在通过安全渠道分发的产物中发现任何异常 —— 包括我们的[下载页面](https://grafana.com/grafana/download?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)、[apt 仓库](https://apt.grafana.com/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)和 [rpm 仓库](https://rpm.grafana.com/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)。我们相信构建是正确的，完整性始终得以保持。密钥泄漏是由内部流程发现的，且泄漏的密钥并不容易被发现，它只被写入少量日志文件。

## 影响

这把密钥被用于实际攻击的风险有限，因为攻击者仍需找到把恶意软件包送到用户手中的途径。由于 [apt.grafana.com](http://apt.grafana.com?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text) 与 [rpm.grafana.com](http://rpm.grafana.com?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text) 都通过 TLS 分发软件包（我们的安装说明也明确要求以 TLS URL 添加仓库），一次成功的攻击需要中间人再配上一张被攻陷的 TLS 证书，或者需要用户从替代来源（例如本地镜像）获取软件包。得益于内部校验与核对机制，我们确信部署到 Grafana Cloud 以及发布给合作伙伴的产物完整性未受影响。

> 💡 **译注**：签名私钥之所以按「信任根」处理，是因为 apt/yum 校验的是包上的签名，而不是包从哪台服务器来——只要签名有效，本地镜像、代理缓存甚至 U 盘拷贝都会被接受。所以泄漏后光换服务器、改口令没有意义：必须吊销旧公钥、用新密钥重签全部在架软件包，并让用户主动更新 `trusted.gpg` 里的公钥；否则用旧密钥签出的恶意包依旧会被信任。

## 待办事项

我们正在采取进一步措施，把签名过程与软件包创建过程解耦。这项工作完成后，CI 流水线将完全无法访问私钥材料 —— 只有中心签名服务可以。我们预计在 9 月底前完成。用于创建 Grafana 软件包的大部分代码可在 <https://github.com/grafana/grafana-build> 找到。

## 时间线与事后复盘

基于已完成的事后复盘，以下是从我们最初得知问题起的详细时间线。所有时间均为 UTC。

- 2023-08-01 15:21 UTC —— 密钥首次泄漏到日志
- 2023-08-24 15:33 UTC —— Grafana 工程师在日志中发现密钥
- 2023-08-24 15:37 UTC —— 宣布进入事故状态
- 2023-08-24 15:47 UTC —— 将相关 Drone 仓库设为 `internal`，防止进一步泄漏；提交 PR 修正底层行为
- 2023-08-24 26:50 UTC —— 密钥完成轮换并发布
- 2023-08-24 18:50 UTC —— 发布第一篇博客
- 2023-08-31 16:00 UTC —— 更新首篇博客，声明将公布事后复盘与事故时间线
- 2023-09-06 14:39 UTC —— 事后复盘完成
- 2023-09-06 16:00 UTC —— 在博客上发布事后复盘与时间线

下图示意这次泄漏从产生到收尾的完整链路：

```
   CI 日志              发现与响应                善后
  ┌──────────┐        ┌──────────────┐        ┌──────────────┐
  │ 密钥明文 │        │ 8-24 15:33   │        │ 密钥轮换     │
  │ 写入日志 │───────▶│ 工程师发现   │───────▶│ 吊销旧证书   │
  │ (8-01)   │        │ 15:37 立事故 │        │ 重签全部包   │
  └──────────┘        └──────────────┘        └──────────────┘
                              │                       │
                              ▼                       ▼
                      仓库设 internal          签名服务与构建解耦
                      (阻止进一步泄漏)         (9 月底前完成)
```

关键结论是：泄漏源于构建流程对 CI 密钥脱敏机制的误判，而非外部入侵；修复方向是把私钥从 CI 中彻底移出，只保留在中心签名服务。

## 报告安全问题

如果你认为发现了安全漏洞，请发送报告至 [security@grafana.com](mailto:security@grafana.com)。该邮箱可用于 Grafana Labs 全部开源与商业产品（包括但不限于 Grafana、Grafana Cloud、Grafana Enterprise 以及 [grafana.com](https://grafana.com/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)）。该地址仅接受漏洞报告。我们希望你能用我们的 PGP 公钥加密消息。密钥指纹为

`225E 6A9B BB15 A37E 95EB 6312 C66A 51CC B44C 27E0`

密钥可从 [keyserver.ubuntu.com](https://keyserver.ubuntu.com/pks/lookup?search=0x225e6a9bbb15a37e95eb6312c66a51ccb44c27e0&fingerprint=on&op=index) 获取。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)，任何包含安全修复的补丁，我们都会在此发布摘要、修复方案与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation&plcmt=in-text)。

---

## 总结

**关键结论**

- 2023 年 8 月 24 日，我们通报了用于为软件包签名的 GPG 私钥和口令被无意共享一事
- 在大量日志中，我们只发现另一次该密钥暴露的记录，时间是在它被发现之前的 8 月 1 日
- 225E 6A9B BB15 A37E 95EB 6312 C66A 51CC B44C 27E0

**行文脉络**

- 摘要
- 影响
- 待办事项
- 时间线与事后复盘
- 报告安全问题
- 安全公告

*（本段由正文结构与核心要点自动整理。）*
