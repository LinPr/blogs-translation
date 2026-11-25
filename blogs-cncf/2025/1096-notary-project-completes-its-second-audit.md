# Notary Project 完成第二轮安全审计

> 原文标题：Notary Project completes its second audit!
> 原文链接：https://www.cncf.io/blog/2025/01/21/notary-project-completes-its-second-audit/
> 发布日期：2025-01-21

---

## 核心要点

- OSTIF 与 CNCF 委托 Quarkslab 对 Notary Project 完成第二轮联合安全审计，这是该项目历史上的**第三次**安全审计。
- 审计共发现 **11 项**带安全影响的问题：**1 项 Medium、1 项 Low、9 项 Informational**，其中 2 项已分配 CVE。
- **CVE-2024-56138**：`notation-go` 生成时间戳签名时未做证书吊销检查。
- **CVE-2024-51491**：在把临时目录放在独立挂载点的操作系统上，`notation-go` 走基于 CRL 的吊销检查时会进程崩溃。
- 审计范围刻意收在两个**新增密码学特性**上：时间戳（Timestamping）支持与基于证书吊销列表（CRL）的吊销检查。
- 结论是项目安全实践成熟：三次审计都安排在有安全影响的新特性落地之后，且用户反馈的修复项与后续建议均可追溯到具体代码位置。

## 导读

容器镜像与 OCI 制品的签名验证，安全性最终落在两件容易被忽略的事上：签名是什么时候签的，以及签名用的证书后来有没有被吊销。Notary Project 在最近一轮迭代里补上了时间戳与 CRL 检查这两块能力，也正是这次审计的重点。OSTIF 请来做审计的是以实用密码学见长的 Quarkslab，报告除了给出 11 项问题清单，还配了证书链验证流程与 CRL 全局校验的示意图作为分析基础。这篇文章是审计结果的公布稿，读者可以从中看到两个 CVE 的具体成因，以及一个 CNCF 孵化项目在冲击毕业阶段时的安全工程节奏。

---

**OSTIF**（Open Source Technology Improvement Fund）在此公布对 [**Notary Project**](https://notaryproject.dev/) 的第二轮安全审计结果。Notary Project 的自我定位是「一套规范与工具，旨在通过验证容器镜像与其他 OCI 制品的真实性，为软件供应链安全提供跨行业标准」。在 [**Quarkslab**](https://www.quarkslab.com/) 与[**云原生计算基金会（CNCF）**](https://www.cncf.io/)的支持下，该项目持续为用户提供可信的软件供应链管理能力。

**审计过程**：

本次对 Notary Project 的审计，范围被明确限定在两个新增的密码学特性上。审计团队选择了 Quarkslab，因为他们在实用密码学方向有实际经验。审计报告记录了 Quarkslab 如何安装 Notary Project 的工具链 Notation、如何做前期探索、如何评审代码结构与质量，以及如何分析时间戳与证书吊销逻辑。审计团队还绘制了多张图，用具体例子说明 Notation 的整体功能、证书链验证的流转过程，以及 CRL 验证的全局流程。

{{< figure src="/images/posts/cncf/1096-notary-project-completes-its-second-audit/01-verify-flow.svg"
    caption="Notation 验签的主干链路：证书链验签之后才轮到 CRL 吊销检查与时间戳校验——后两步正是本次审计的两项新特性，两个 CVE 也都落在这里。" >}}

**审计结果**：

- 11 项带安全影响的问题，均附修复建议
  - 1 项 Medium、1 项 Low、9 项 Informational
  - 其中 2 项已分配 CVE
    - [CVE-2024-56138：`notation-go` 生成时间戳签名时缺少证书吊销检查](https://nvd.nist.gov/vuln/detail/CVE-2024-56138)
    - [CVE-2024-51491：在临时目录使用独立挂载点的操作系统上，`notation-go` 基于 CRL 的吊销检查会导致进程崩溃](https://nvd.nist.gov/vuln/detail/CVE-2024-51491)
- 针对两项新密码学特性的评审与建议
  - 时间戳支持
    - 与 Time-Stamp Protocol 的合规性
    - [Notation](https://github.com/notaryproject/notation?tab=readme-ov-file) 中的时间戳分析
  - 基于证书吊销列表的吊销检查
    - 与证书吊销列表规范的合规性
    - [Notation](https://github.com/notaryproject/notation?tab=readme-ov-file) 中的 CRL 分析
- 后续安全工作的建议

这是 Notary Project 的第三次安全审计，也是与 OSTIF 合作的第二次。三次审计都发生在有安全影响的新特性实现之后，这本身是一种成熟的安全实践。审计团队能清楚看到 Notary Project 为提供安全代码所做的努力，这一点既体现在报告列出的问题上，也体现在对后续安全工作的建议里。OSTIF 祝愿 Notary Project 顺利通过 CNCF 孵化项目流程走向毕业（Graduation）。

**致谢**本次审计得以完成，要感谢以下个人与团队：

- **Notary Project** 的维护者与社区，尤其是：Pritesh Bandi、Junjie Gao、Vani Rao、Shiwei Zhang、Yi Zha、Patrick Zheng 与 Feynman Zhou
- **Quarkslab**：Dahmun Goudarzi、Sébastien Rolland 与 Ramtine Tofighi Shirazi
- **云原生计算基金会**

审计报告全文见[**此处**](https://ostif.org/wp-content/uploads/2025/01/24-10-1825-LIV-v1.5.pdf)

Quarkslab 的博客见[**此处**](https://blog.quarkslab.com/)

全世界都依赖开源软件。如果你有意在资金上支持这项关键工作，请联系 amir@ostif.org。

> 💡 **译注**：为什么时间戳与 CRL 这两件「小功能」值得单独做一次密码学审计？因为镜像签名的有效期逻辑和 TLS 证书是同一套：证书有 notBefore/notAfter，也随时可能因私钥泄露而被吊销。如果验证方只看「签名数学上正确」，就会出现两种失效——**签名过期后被签发的制品无法区分**（没有可信时间戳，就无法证明签名发生在证书有效期内），以及**已泄露私钥签出的制品仍然通过验证**（不查 CRL，吊销就等于没吊销）。所以 CVE-2024-56138 的严重性不在「少了一个网络请求」，而在「吊销机制被绕过后整个信任模型失效」；而 CVE-2024-51491 虽然表现为崩溃（DoS 面），根因同样是这条吊销检查路径的实现细节不够健壮。

---

## 总结

- 本次审计是 Notary Project 的**第三次**安全审计、与 OSTIF 合作的**第二次**，委托方为 CNCF，执行方为 Quarkslab。
- 范围只覆盖两个新特性——时间戳支持与 CRL 吊销检查，但恰恰是签名信任模型里最容易出错的两块。
- 11 项问题中 9 项是 Informational，说明主干设计没有结构性缺陷；两个 CVE 分别对应「吊销检查缺失」与「吊销检查路径崩溃」，都在 `notation-go` 一侧。
- 值得借鉴的是节奏：**先落地有安全影响的新特性，再审计**，而不是等积攒多年后做一次性体检。
- 对使用方而言，升级 `notation-go` 与 `notation` 到修复版本是必须动作——这两项特性默认参与验签流程，不是可选开关。
