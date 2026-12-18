# Grafana Labs 关于 CircleCI 安全更新的说明

> 原文标题：Grafana Labs update regarding CircleCI security updates
> 原文链接：https://grafana.com/blog/grafana-labs-update-regarding-circleci-security-updates/
> 发布日期：2023-01-13

---

## 核心要点

- CircleCI 于 2023 年 1 月 4 日发布安全公告，要求所有平台用户轮换密钥；Grafana Labs 虽已不在 CI/CD 中使用 CircleCI，但历史上用过，因此按最佳实践轮换了所有可能残留的密钥。
- 经过彻底审查，**Grafana Labs 未发现任何可疑活动迹象**，并高度确信其系统与代码未被入侵。
- 审查中识别出两个曾用于签名部分二进制和 Helm chart 的 GPG 密钥，均需处理。
- 受影响的是通过 `packages.grafana.com` / `apt.grafana.com` / `rpm.grafana.com` 安装 Grafana、并用本地副本校验 GPG 签名的用户；用 OS 包仓库、Docker 镜像、Grafana Cloud 的用户不受影响。
- Helm chart 的 GPG 签名被**直接废弃而非替换**：官方数据表明 Helm chart provenance 使用率很低，不值得承担管理该密钥的风险。
- 旧密钥指纹 `4E40 DDF6 D76E 284A 4A67 80E4 8C8C 34C5 2409 8CB6`，新密钥指纹 `0E22 EB88 E39E 1227 7A77 60AE 9E43 9B10 2CF3 C0C6`。

## 导读

这是一份面向用户的安全处置通知，不是教程。它回答三个问题：Grafana Labs 是否被入侵（结论是没有）、哪些用户需要动手（只有用自家 GPG 密钥校验安装包的那部分）、具体怎么做（删旧钥、装新钥、刷缓存）。文末还附了原文发布后的修订说明——指纹格式和 `gpg.key` 文件格式两处细节曾导致部分系统执行失败。如果你只用 Docker 镜像或 Grafana Cloud，读完第一部分就可以关掉；如果你是自建包管理安装，请照 Debian/Ubuntu 或 rpm/yum 章节逐条执行。

---

**2023 年 1 月 13 日更新：** 本说明已修订，以避免在某些操作系统/平台上出现错误。GPG 密钥文件也已更新为仅包含当前密钥（旧文件同时包含旧密钥的吊销证书和当前密钥）。关于这些变更的详细说明见本文末尾。

1 月 4 日，CircleCI 在其博客上发布了一则[安全更新](https://circleci.com/blog/january-4-2023-security-alert/)，要求其平台上的所有客户轮换密钥。虽然 CircleCI 已不再是我们 CI/CD 流水线的一部分，但我们过去确实使用过他们的服务。

作为最佳实践，我们已经轮换或作废了任何可能存在于 CircleCI 上的密钥。**经过彻底审查，我们没有发现任何可疑活动的迹象，并且高度确信我们的任何系统或代码都不存在、也未曾存在被入侵的风险。**

在审查中，我们识别出两个曾用于签名部分二进制文件与 Helm chart 的 GPG 密钥。针对它们的最佳实践建议如下。

## GPG 密钥轮换与信任关系

受影响的对象：

- 通过我们的包仓库（[packages.grafana.com](http://packages.grafana.com?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)、[apt.grafana.com](http://apt.grafana.com?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)、[rpm.grafana.com](http://rpm.grafana.com?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)）安装 Grafana 的用户
- 使用我们发布的 `.deb` 或 `.rpm` 二进制包、并用本地副本校验受影响 GPG 密钥签名的用户

*不*受影响的对象：

- 通过操作系统自带包仓库安装 Grafana 的用户
- 通过 Docker 镜像安装 Grafana 的用户
- Grafana Cloud / Hosted 用户

如果你属于受影响范围，应按下面的说明把受影响的 GPG 密钥从 keyring 中移除，并安装我们的新密钥。

![影响范围的分界线是「安装方式 + 是否用本地 GPG 密钥校验签名」：两者同时满足才需要动手。](/images/posts/grafana/1097-grafana-labs-update-regarding-circleci-security-updates/01-who-is-affected.svg)

## 如何确认你的 GPG 信任关系配置正确

### Debian/Ubuntu

以下命令应当返回 `0`：

`apt-key list | grep -i grafana | wc -l`

如果上面的命令返回的不是 `0`，请移除旧密钥：

```
# Remove the old key
apt-key del 4E40DDF6D76E284A4A6780E48C8C34C524098CB6

# Verify that the GPG key was removed. This should return 0.
apt-key list | grep -i grafana | wc -l
```

无论上面的命令是否返回了 `0`，你都需要配置新密钥：

```
# Download the new key and place it in the right location
sudo wget -q -O /etc/apt/keyrings/grafana.key https://apt.grafana.com/gpg.key

# Replace the apt source
# This command will replace the contents of the grafana.list file.
echo "deb [signed-by=/etc/apt/keyrings/grafana.key] https://apt.grafana.com stable main" | sudo tee /etc/apt/sources.list.d/grafana.list

# Update your repositories list
sudo apt update
```

### `rpm`（RHEL、CentOS、Fedora 等）

我们基于 rpm 的安装说明并不会把该 GPG 密钥加入包管理器，而是建议下载 `.rpm` 与 gpg 密钥后手动校验。如果你本地保存了一份 Grafana gpg 密钥副本（指纹：`4E40 DDF6 D76E 284A 4A67 80E4 8C8C 34C5 2409 8CB6`），你需要用轮换后的密钥替换它，新密钥可从 `https://rpm.grafana.com/gpg.key` 下载。

### `yum` 与 `dnf`（RHEL、CentOS、Fedora 等）

`yum` 与 `dnf` 会缓存仓库的 gpg 密钥。要强制 `yum` 或 `dnf` 拉取并使用轮换后的 gpg 密钥，你需要清空这份缓存。说明如下：

1. **定位你的 yum 缓存目录。** 运行 `dnf` 的系统默认为 `/var/cache/dnf`，而运行原版 `yum` 的系统可能在 `/var/lib/yum/repos/` 或 `/etc/yum/repos.d`。如果这两处都没有，请检查 `yum.conf` 中的 `persistdir` 参数——该参数会覆盖默认值，手动指定缓存目录。

2. **在 yum 缓存目录中找到 Grafana 仓库的缓存。** 在 `dnf` 系统上大致形如 `/var/cache/dnf/grafana-369737ffb0934a7b/`；在 `yum` 系统上通常是 `/var/lib/yum/repos/` 下按架构划分的子目录。

3. **从缓存的 keyring 中移除已识别出的 GPG 密钥。** 在 Grafana 仓库缓存目录里，会有一个 `pubring` 文件夹，或者 `gpgdir` 与 `gpgdir-ro` 两个文件夹——keyring 就缓存在这些位置。要从缓存 keyring 中移除该 GPG 密钥，使用如下 `gpg` 命令：

   ```
   gpg --batch --homedir YOUR_PATH_GOES_HERE --delete-key 4E40DDF6D76E284A4A6780E48C8C34C524098CB6
   ```

   如果你同时有 `gpgdir` 和 `gpgdir-ro` 两个目录，请对两者都执行这条命令。

4. **运行** `dnf update` **或** `yum update`**（取决于你装的是哪个）。** 过程中你应该会被多次提示接受 Grafana 仓库的新 GPG 密钥，其指纹为：

   ```
   0E22 EB88 E39E 1227 7A77 60AE 9E43 9B10 2CF3 C0C6
   ```

## GPG 吊销 —— Helm chart 签名

我们还在 CircleCI 账号中识别出一个用于签名 Helm chart 的 GPG 签名密钥。经过讨论，我们决定**不再签名 Helm chart**，而不是用一个新密钥替换它。我们的数据显示 [Helm chart provenance](https://helm.sh/docs/topics/provenance/) 并不常用，其带来的价值不足以抵消为此管理一个 GPG 密钥的风险与复杂度。

如果你之前在使用 Helm chart provenance，下面这个 GPG 密钥已不再可信，必须从任何 GPG keyring 中移除：

```
6737 B033 4836 C334 9DFF  2DD4 7054 A955 9D3C FB0B
```

## 相对原始版本的变更

一些用户反馈，最初发布的说明在他们的系统上无法正常工作——这些问题大多集中在两件事上：传给 `apt-key` 与 `gpg` 命令的 GPG 密钥指纹格式（原始说明中的指纹带空格，在某些系统上会引发问题），以及我们包仓库提供的 `gpg.key` 文件格式（它同时包含旧密钥的吊销证书和新密钥，某些包管理器无法正确处理）。我们已更新所提供的 `gpg.key` 文件，使其只包含新的公钥。

如果你希望加载完整的密钥集合（旧密钥、其吊销证书、再是新密钥），包含这三者的文件位于 `https://apt.grafana.com/gpg-full.key`。如前所述，许多包管理器在加载包含吊销证书的密钥文件时行为各异，因此请查阅你所用包管理器的文档获取具体指引。

> 💡 **译注**：为什么 Helm chart 的密钥选择「吊销」而不是「轮换」？这与两个密钥的性质差异有关：签名安装包的密钥用于「你从我们这里下载的东西是否被篡改」，只要新密钥发布、旧密钥吊销，链路就干净了。而 Helm chart provenance 验的是「这个 chart 是不是我们打的」，它对使用者的承诺是来源可信——一旦这把钥匙曾在第三方 CI 上暴露过，即使换一把新钥匙，也无法证明**历史**那些 chart 签名没被冒用，因为它没有时间戳与透明日志之类的机制。既然用的人本来就少，维护一套无法追溯历史的签名体系的收益，抵不过再暴露一次密钥的风险，所以直接取消签名。

## 报告安全问题

如果你认为自己发现了安全漏洞，请将报告发送到 [security@grafana.com](mailto:security@grafana.com)。该地址可用于 Grafana Labs 的所有开源与商业产品（包括但不限于 Grafana、Grafana Cloud、Grafana Enterprise 以及 [grafana.com](https://grafana.com/?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)）。我们只在该地址接收漏洞报告。我们更希望你在发送时使用我们的 PGP 密钥加密消息。密钥指纹为：

```
225E 6A9B BB15 A37E 95EB 6312 C66A 51CC B44C 27E0
```

该密钥可从 [keyserver.ubuntu.com](https://keyserver.ubuntu.com/pks/lookup?search=0x225e6a9bbb15a37e95eb6312c66a51ccb44c27e0&fingerprint=on&op=index) 获取。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)，任何包含安全修复的补丁，我们都会在那里发布摘要、修复方式与缓解措施的说明。

你也可以订阅我们的[安全 RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-labs-update-regarding-circleci-security-updates&plcmt=in-text)。

---

## 总结

- **范围要分清**：这则通知只影响「用 Grafana 自家包仓库 + 本地 GPG 密钥副本校验签名」的用户。Docker、Grafana Cloud、OS 自带仓库都不在影响范围内，不必动手。
- **两个密钥，两种处置**：安装包签名密钥做轮换（旧 `4E40 DDF6…` 删除、新 `0E22 EB88…` 安装）；Helm chart 签名密钥直接吊销，且官方不再签发 chart 签名。
- **Debian/Ubuntu 的关键是 `signed-by`**：新写法把密钥放到 `/etc/apt/keyrings/grafana.key`，并在 source 行里用 `signed-by=` 指过去，不再依赖已废弃的 `apt-key` 全局信任。
- **yum/dnf 的关键是清缓存**：密钥被缓存在 `pubring` 或 `gpgdir` 目录里，不删缓存的话，`update` 时仍会用旧密钥校验而失败。
- **遇到报错先看版本**：原文首发时因指纹带空格、`gpg.key` 同时含吊销证书，导致部分系统执行失败；若你手上的旧文档跑不通，请以本文（1 月 13 日修订版）为准。
- 一句话概括：没有迹象表明被入侵，但按「密钥可能已泄露」的最坏假设完成了轮换，用户侧只需在受影响范围内更新信任链。
