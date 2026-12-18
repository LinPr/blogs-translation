# Grafana 6.1.5 安全版本的事件复盘

> 原文标题：Incident Review for Grafana’s Security Release 6.1.5
> 原文链接：https://grafana.com/blog/incident-review-for-grafanas-security-release-6-1-5/
> 发布日期：2019-05-10

---

## 核心要点

- 5.3.3 安全版本发布时，修复补丁忘了合回 master 分支，导致 5.3.3 到 6.1.4 之间的所有版本仍然带着该漏洞。
- 问题在数月后才被重新发现并修复，修复版本于 2019 年 4 月 29 日发布（Grafana 5.4.4 与 6.1.6）。
- Grafana Labs 把这次疏漏归因于流程而非个人技术失误，并公开了完整的事件复盘文档：时间线、成因、以及后续的安全发布计划行动项。
- 之后任何带安全修复的补丁都会在社区站 Security Announcements 分类下发布摘要、修复与缓解措施，并提供 RSS 订阅。

## 导读

这是一份公开的「自我追责」式事故说明：Grafana 在一个安全补丁上犯了分发层面的错误——补丁打在了发布分支上，却没有回流到主干，于是后续多个版本把漏洞又带了回来。文章本身很短，价值在于它示范了安全发布流程中一个很容易被忽略的失败模式：修好了代码不等于修好了产品。读完你能拿到三件事：这个漏洞影响哪些版本、官方复盘文档的位置、以及后续如何订阅 Grafana 的安全公告。

---

上个月，[我们发布了 Grafana 6.1.5](https://grafana.com/blog/2019/04/29/grafana-5.4.4-and-6.1.6-released-with-important-security-fix/?pg=incident-review-for-grafanas-security-release-6-1-5&plcmt=in-text)，其中包含一个重要的安全修复。我们想和你分享这背后的来龙去脉。

人人都会犯错，而这一次的错误出在我身上。

在 5.3.3 这个安全版本中，我们忘了把补丁合并回 master 分支，这意味着从 5.3.3 到 6.1.4 之间的所有版本仍然包含该漏洞。我们后来发现了这个疏漏，修复了它，并于 4 月 29 日发布了新的补丁版本。

由于这个错误源于我们的流程，我们公开发布了一份[事件复盘](https://docs.google.com/document/d/1JuTv5ZUtMTTFj9Ghu76kzyVJ8CG8C7w1H5iNusVs6hE/edit?usp=sharing)。该文档提供了事件的时间线、导致疏漏的各项成因（contributing factors），以及为建立安全发布计划而制定的行动项。

希望这对其他人也是一个有价值的教训。如果你有任何反馈，请告诉我们。

> 💡 **译注**：这里踩的是长期维护分支（long-lived release branch）模型的经典坑。Grafana 当时同时维护多个发布线，安全补丁通常先打在受影响的分支上、再发版本；如果流程里没有「补丁必须回流 master 并验证」这一步，漏洞就会在下一个从 master 切出的版本里复活——而版本号不断上涨会让人误以为漏洞已经被修掉了。这类问题的检测手段不是代码审查，而是发版前的自动化校验：对每条已修复的 CVE 保留一个回归用例，任何版本构建时都跑一遍。更根本的做法是把修复提交到主干再 cherry-pick 到发布分支，而不是反过来。

### 报告安全问题

如果你认为自己发现了一个安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=incident-review-for-grafanas-security-release-6-1-5&plcmt=in-text)，了解如何提交安全报告。

### 安全公告

我们在社区站点维护了一个名为 [Security Announcements](https://community.grafana.com/c/security-announcements?pg=incident-review-for-grafanas-security-release-6-1-5&plcmt=in-text) 的分类，任何包含安全修复的补丁都会在此发布摘要、修复方式和缓解细节。如果你有 [grafana.com](https://grafana.com/?pg=incident-review-for-grafanas-security-release-6-1-5&plcmt=in-text) 账号并登录社区站点，也可以订阅该分类的邮件更新，或通过 [RSS feed](https://community.grafana.com/c/security-announcements.rss?pg=incident-review-for-grafanas-security-release-6-1-5&plcmt=in-text) 跟踪更新。

## 总结

- 安全修复的落地包含两个独立步骤：写出补丁，以及让补丁进入所有受影响的分支。前者是工程问题，后者是流程问题，而事故往往出在后者。
- 判断自己是否受影响的依据是版本区间（5.3.3 至 6.1.4），而不是「我记得已经升级过了」；同时维护多条发布线时尤其容易误判。
- 可复用的做法：安全补丁先入主干、再 cherry-pick 到发布分支，并在发版流水线里为每条历史 CVE 保留回归用例。
- 公开事件复盘（时间线 + 成因 + 行动项）比一句「已修复」更能恢复信任，也让其他团队能复用这个教训。
