# Grafana 5.4.5 与 6.3.4 发布：修复一个重要的安全漏洞

> 原文标题：Grafana 5.4.5 and 6.3.4 Released with Important Security Fix
> 原文链接：https://grafana.com/blog/grafana-5-4-5-and-6-3-4-released-with-important-security-fix/
> 发布日期：2019-08-30

---

## 核心要点

- Grafana 5.4.5 与 6.3.4 修复了 CVE-2019-15043：**2.0.0 到 6.3.3** 的所有版本都存在 HTTP API 访问控制缺陷，未认证的客户端可以访问部分 API。
- 该缺陷的直接后果是可用于 DoS：攻击者无需登录即可对 Grafana 服务器发起拒绝服务攻击，并非数据泄露类问题。
- 从收到报告（8 月 12 日）到公开补丁（8 月 29 日）共 **17 天**；期间 Grafana Cloud 与 Enterprise 客户先拿到了修复。
- 修复先在私有镜像的 `v6.3.x` 分支完成，再 backport 到 `v5.4.x`；补丁直到 9 月 2 日才合入 grafana master，即**公版仓库一度落后于发布版本**。

## 导读

这是一份标准的安全公告，回答的问题是：哪个版本有洞、洞能被用来做什么、我该升到哪个版本。结论很直接——只要你的 Grafana 落在 2.0.0–6.3.3 之间，就应尽快升到 5.4.5 或 6.3.4，因为未认证访问部分 HTTP API 足以拖垮服务。文中还完整公布了从报告到发布的逐日时间线，这份时间线本身比漏洞描述更有参考价值：它展示了 Grafana Labs 处理安全问题时的分支策略、云服务与自建版的发布顺序，以及为什么补丁会先出现在发布分支而不是 master。

---

今天我们发布 Grafana 5.4.5 与 6.3.4。这两个补丁版本包含一个重要的安全修复，影响 **2.0.0 到 6.3.3** 之间的所有 Grafana 版本。

5.x 的最新稳定版：

- [下载 Grafana 5.4.5](https://grafana.com/grafana/download/5.4.5)
- [Release notes](https://community.grafana.com/t/release-notes-v5-4-x/12215)

6.x 的最新稳定版：

- [下载 Grafana 6.3.4](https://grafana.com/grafana/download/6.3.4)
- [Release notes](https://community.grafana.com/t/release-notes-v6-3-x/19202)

## 访问控制不当漏洞（CVE-2019-15043）

2019 年 8 月 12 日，我们收到一份发往 [security@grafana.com](mailto:security@grafana.com) 的安全报告，指出 Grafana 存在一处与 HTTP API 访问相关的漏洞。随后确认它影响 Grafana 2.0.0 到 6.3.3 的版本。该漏洞编号为 CVE-2019-15043。

该漏洞允许用户/客户端在**未通过身份认证**的情况下访问 Grafana HTTP API 的某些部分，从而可以对运行 Grafana 的服务器实施拒绝服务（DoS）攻击。

![漏洞的入口是 HTTP API 的鉴权缺口：未认证请求直接穿过认证层抵达 API 处理逻辑，进而消耗服务器资源。](/images/posts/grafana/252-grafana-5-4-5-and-6-3-4-released-with-important-security-fix/01-flow.svg)

### 受影响版本

Grafana 2.0.0 至 6.3.3

### 解决方案与缓解措施

下载并安装与你所用 Grafana 版本对应的补丁。

[Grafana Cloud](https://grafana.com/cloud) 实例已完成修补，[Grafana Enterprise](https://grafana.com/products/enterprise) 客户也已拿到更新后的二进制文件。

> 💡 **译注**：为什么公告强调「未认证访问」而不是「数据泄露」？因为这类访问控制缺口本身不直接给出数据，它的危害是让**未登录的请求也能进入昂贵的 API 路径**——例如触发重查询或大范围元数据遍历。这正是它能被用作 DoS 的原因：攻击者不需要任何凭据，只靠并发请求就能把 CPU 和内存吃满。反过来说，如果你的实例完全不暴露在公网、前面还有一层认证代理，实际风险会显著降低；但只要攻击者能直连 3000 端口，就必须升级。

## 时间线与事后复盘

以下是自我们最初得知该问题起的详细时间线。

2019 年 8 月 12 日

- 16:10 CEST：收到 Jean-Louis Dupond 发往 [security@grafana.com](mailto:security@grafana.com) 的漏洞报告。
- 16:20 CEST：确认问题，并判定 2.0.0 到 6.3.3 的版本（含 Grafana Cloud）均受影响。
- 16:30 CEST：告知报告者我们已确认这是一个安全漏洞，将在下一个版本中修复并发布。

2019 年 8 月 13 日

- 09:00 CEST：指派 Marcus Efraimsson（[@marefr](https://github.com/marefr)）负责补丁发布，Leonard Gram（[@xlson](https://github.com/xlson)）按需协助。
- 10:40 CEST：确定发布计划。
- 11:00 CEST：在私有镜像中开始为 Grafana v6.3.x 开发安全修复。

2019 年 8 月 14 日

- 14:46 CEST：为该漏洞申请新的 CVE 编号。
- 16:57 CEST：确认 CVE-2019-15043 已预留。

2019 年 8 月 19 日

- 14:27 CEST：在私有镜像中把安全修复合并到 v6.3.x 发布分支。
- 14:30 CEST：开始在私有镜像中把安全修复 backport 到 v5.4.x 发布分支。
- 16:38 CEST：在私有镜像中把安全修复合并到 v5.4.x 发布分支。
- 18:00 CEST：构建 Grafana OSS 与 Grafana Enterprise v5.4.5 的私有发布版本。

2019 年 8 月 20 日

- 14:00 CEST：构建 Grafana OSS 与 Grafana Enterprise v6.3.4 的私有发布版本。

2019 年 8 月 21 日

- 20:03 CEST：为 Grafana Cloud 构建 Grafana 与 Grafana Enterprise v6.3.4 镜像。

2019 年 8 月 22 日

- 17:53 CEST：Grafana 与 Grafana Enterprise v6.3.4 在 Grafana Cloud 上线。
- 17:55 CEST：主动向 Grafana Enterprise 客户与合作伙伴提供补丁版本的详情与链接。

2019 年 8 月 27 日

- 15:19：补丁在 Grafana Cloud 全量推送。

2019 年 8 月 29 日

- 13:00 CEST：发布 5.4.5 与 6.3.4。
- 13:00 CEST：发布本篇博客。

2019 年 9 月 2 日

- 13:00 CEST：补丁将从私有镜像合并到 grafana master。

## 上报安全问题

如果你认为自己发现了安全漏洞，请访问我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/)，了解如何提交安全报告。

## 安全公告

我们在社区站点维护了一个名为 [Security Announcements](https://community.grafana.com/c/security-announcements) 的分类，任何包含安全修复的补丁都会在这里公布摘要、修复与缓解细节。如果你有 [grafana.com](/) 账号并登录社区站点，也可以订阅该分类的邮件更新，或通过我们的[安全公告 RSS 源](https://community.grafana.com/c/security-announcements.rss)获取更新。

## 结论

如果你运行的 Grafana 实例版本在 2.0.0 到 6.3.3 之间，请尽快升级到 Grafana [5.4.5](https://grafana.com/grafana/download/5.4.5) 或 [6.3.4](https://grafana.com/grafana/download/6.3.4)。

## 总结

- 判断标准只有一条：版本号是否落在 2.0.0–6.3.3。命中就升级到 5.4.5（5.x 线）或 6.3.4（6.x 线），跨大版本升级不是必需的。
- 这个洞的性质是「未认证即可访问部分 HTTP API」，危害是 DoS 而非数据外泄；把它当可用性问题而不是泄露事件来评估风险等级。
- 时间线暴露了一个值得注意的发布顺序：补丁先进私有镜像的发布分支，**公版 master 直到 9 月 2 日才合入**。如果你想从公开仓库的 git 历史里追溯这个修复，时间点会比公告晚。
- 托管版走的是另一条路径：Grafana Cloud 与 Enterprise 客户在公开披露之前就已被修补，自建实例才是真正需要自己动手的那部分。
- 后续跟进的正规渠道是社区站点的 Security Announcements 分类与它的 RSS 源，比订阅博客更可靠。
