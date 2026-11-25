# Grafana 6.7.5、7.2.3 与 7.3.6 发布：修复 Grafana Enterprise 的重要安全问题

> 原文标题：Grafana 6.7.5, 7.2.3, and 7.3.6 released with important security fix for Grafana Enterprise
> 原文链接：https://grafana.com/blog/grafana-6-7-5-7-2-3-and-7-3-6-released-with-important-security-fix-for-grafana-enterprise/
> 发布日期：2020-12-18

---

## 核心要点

- 6.7.5、7.2.3、7.3.6 是三个补丁版本，修复一个影响 Grafana Enterprise 6.3 到 7.3.5 全部版本的安全问题。
- MITRE 为底层漏洞分配了 CVE-2020-29509、CVE-2020-29510、CVE-2020-29511，crewjam/saml 实现对应 CVE-2020-27846。
- 漏洞与 Go 标准库 `encoding/xml` 相关；Mattermost 于 2020-12-11 私下告知，2020-12-14 公开信息。
- Grafana OSS 不受影响，因为它不使用 SAML；对应版本只是「版本号对齐」性质的维护发布。
- Grafana Cloud 实例已提前打好补丁，Grafana Enterprise 客户在 2020-12-14 就拿到了更新后的二进制。

## 导读

这篇是 Grafana 关于 SAML 相关漏洞的补丁公告，回答的是「哪些版本受影响、要不要立刻升级」。结论很干脆：只有 Grafana Enterprise 受影响，OSS 用户不用动；受影响企业版用户应当升级到 6.7.5、7.2.3 或 7.3.6，而 Cloud 与企业版客户在此之前就已拿到修复。读完你能理清三个 CVE 编号与 `crewjam/saml` 那个 CVE 的关系——前者是 Grafana 自己登记的底层漏洞，后者是上游 SAML 库的实现问题——也能看懂为什么公告里反复强调「OSS 不受影响，这是版本对齐」。

---

今天我们发布 Grafana 6.7.5、7.2.3 与 7.3.6。这几个补丁版本包含一项重要的安全修复，影响 Grafana Enterprise 从 6.3 到 7.3.5 的所有版本。MITRE 为这些底层漏洞分配了 CVE-2020-29509、CVE-2020-29510 与 CVE-2020-29511。CVE-2020-27846 则分配给了 crewjam/saml 这个实现。

Mattermost 在 2020-12-11 就 HIGH 严重级别的问题联系了我们，并在 2020-12-14 公开了 Go `encoding/xml` 包中的相关信息。详情请见这篇博客文章。

Grafana OSS 不受影响，因为它不使用 SAML。对 OSS 而言这是一次例行维护发布（janitorial release），只是为了保持版本信息同步。

我们感谢 Mattermost 在公开发布之前私下把这件事告知我们。

> 💡 **译注**：为什么一个 Go 标准库的 XML 解析问题会打穿 Grafana Enterprise？因为 SAML 断言是 XML 签名的：身份提供方（IdP）返回的 `<Response>` 里带 `<Signature>`，服务端必须先解析 XML、再验证签名。如果解析器与验签器对「同一段 XML」的理解不一致（典型的是命名空间处理、注释/CDATA 位置、重复属性），攻击者就能构造出「验签时看到的是无害内容、业务代码读到的却是另一份内容」的断言——这就是所谓的 XML Signature Wrapping。所以受影响的不是「Grafana 的加密算法」，而是「解析与验签之间那层信任假设」；也正因为 OSS 版不含 SAML 支持，这个漏洞对它不成立。

### 受影响版本

Grafana Enterprise 6.3 到 7.3.5（不含下面列出的已修补版本）。

### 已修补版本

6.7.5、7.2.3 与 7.3.6。

### 解决方案与缓解措施

下载并安装与你所用 Grafana 版本对应的补丁。

Grafana Cloud 实例已经完成修补，Grafana Enterprise 客户已于 2020-12-14 收到更新后的二进制文件。

### 报告安全问题

如果你认为自己发现了一个安全漏洞，请把报告发送到 security@grafana.com。该地址可用于 Grafana Labs 的所有开源与商业产品（包括但不限于 Grafana、Grafana Cloud、Grafana Enterprise 与 grafana.com）。我们只在这个地址接收漏洞报告。我们更希望你用我们的 PGP 密钥加密消息。密钥指纹是：

```
F988 7BEA 027A 049F AE8E 5CAA D125 8932 BE24 C5CA
```

你可以在 keys.gnupg.net 上搜索 security@grafana 来获取该密钥。

### 安全公告

我们在社区站点上维护了一个名为 Security Announcements 的类别，任何包含安全修复的补丁，其摘要、修复与缓解细节都会发布在那里。如果你有 grafana.com 账号并登录社区站点，可以订阅该类别的邮件更新，也可以通过 Security Announcements 的 RSS feed 获取更新。

---

## 总结

- **只有企业版需要动作**：补丁覆盖 6.3 至 7.3.5 的 Grafana Enterprise；Grafana OSS 因为没有 SAML 支持而完全不受影响，OSS 版发版仅为版本号对齐。
- **三个 CVE 属同一类根因**：CVE-2020-29509/29510/29511 是同一批 XML 解析与验签不一致问题的不同表现，上游 `crewjam/saml` 侧记作 CVE-2020-27846，排查时不要当成四个独立漏洞。
- **修复的窗口期很短**：12-11 私下告知、12-14 给出二进制与公开信息、随后发布补丁版本，这个节奏意味着自建企业版用户需要在数天内完成升级。
- **托管用户不必自己动手**：Grafana Cloud 已提前修补，这体现了托管形态在应急响应上的优势。
- 一句话：这是一次典型的「供应链下游被迫跟随上游解析器缺陷」的安全发布，受影响的边界正好等于「是否启用 SAML」。
