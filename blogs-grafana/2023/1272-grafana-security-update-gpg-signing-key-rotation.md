# Grafana 安全更新：GPG 签名密钥轮换

> 原文标题：Grafana security update: GPG signing key rotation
> 原文链接：https://grafana.com/blog/grafana-security-update-gpg-signing-key-rotation/
> 发布日期：2023-08-25

---


## 核心要点

- 8 月 24 日，ID 为 0E22EB88E39E12277A7760AE9E439B102CF3C0C6 的 GPG 私钥与口令被无意间泄露
- 1. 定位你的 yum 缓存目录
- 2. 在 yum 缓存目录内定位 Grafana 仓库的缓存
- 在 dnf 系统上应形如 /var/cache/dnf/grafana-369737ffb0934a7b/
- 3. 从缓存的 keyring 中移除所涉的 GPG 密钥

## 导读

8 月 24 日，ID 为 0E22EB88E39E12277A7760AE9E439B102CF3C0C6 的 GPG 私钥与口令被无意间泄露；1. 定位你的 yum 缓存目录；2. 在 yum 缓存目录内定位 Grafana 仓库的缓存。全文分 5 个小节展开。

---

> 更新 2023-09-06 19:30 UTC：事后复盘（post-incident review）与时间线已[发布在博客上](https://grafana.com/blog/2023/09/06/grafana-security-update-post-incident-review-and-timeline-for-gpg-signing-key-rotation/?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)。
>
> 更新 2023-08-31 16:00 UTC：我们最初发布这篇博客时，事后复盘与完整时间线尚未定稿。但我们决定尽快发布以下内容，因为我们坚信透明。事件时间线准备就绪后我们会分享。

8 月 24 日，ID 为 `0E22EB88E39E12277A7760AE9E439B102CF3C0C6` 的 GPG 私钥与口令被无意间泄露。按照最佳实践，我们已在[完整 GPG 公钥链](https://apt.grafana.com/gpg-full.key?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)上吊销了这把已暴露的证书，并签发了新的公钥。

因此，使用我们 `apt` 与 `yum` 仓库的用户需要更新其受信任证书，才能安全地继续使用我们的仓库。

## GPG 密钥轮换与信任关系

受影响的人：

- 通过我们的软件包仓库（[packages.grafana.com](http://packages.grafana.com?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)、[apt.grafana.com](http://apt.grafana.com?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)、[rpm.grafana.com](http://rpm.grafana.com?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)）安装 Grafana 的用户
- 使用我们的二进制 .deb 或 .rpm 发行包，并用受影响 GPG 密钥的本地副本校验 GPG 签名的用户

**不**受影响的人：

- 通过自己操作系统的软件包仓库安装 Grafana 的用户
- 通过 Docker 镜像安装 Grafana 的用户
- Grafana Cloud / 托管服务的用户

如果你受影响，应按照下面的说明，从你的 keyring 中移除受影响的 GPG 密钥，并安装我们的新密钥。

## 如何更新你的 GPG 信任关系

### Debian/Ubuntu

```bash
# Remove the old key

apt-key del 0E22EB88E39E12277A7760AE9E439B102CF3C0C6

# Verify that the GPG key was removed. This should return 0.

apt-key list | grep -i grafana | wc -l

# Download the new key and place it in the right location

sudo wget -q -O /usr/share/keyrings/grafana.key https://apt.grafana.com/gpg.key
```

### `rpm`（RHEL、CentOS、Fedora 等）

我们基于 rpm 的安装说明并没有把所涉 GPG 密钥加入包管理器，而是建议下载 .rpm 与 gpg 密钥并手动校验。如果你本地保存了 Grafana gpg 密钥的副本（指纹：`0E22EB88E39E12277A7760AE9E439B102CF3C0C6`），你需要用轮换后的密钥替换它，可从 [https://rpm.grafana.com/gpg.key](https://rpm.grafana.com/gpg.key?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text) 下载。

### `yum` 与 `dnf`（RHEL、CentOS、Fedora 等）

`yum` 与 `dnf` 会缓存仓库的 gpg 密钥。为了让 `yum` 或 `dnf` 强制抓取并使用轮换后的 gpg 密钥，你需要冲掉这个缓存。说明如下：

1. **定位你的 `yum` 缓存目录。** 在运行 dnf 的系统上默认是 `/var/cache/dnf`，但在运行原版 `yum` 的系统上可能在 `/var/lib/yum/repos/` 或 `/etc/yum/repos.d`。如果这两处都找不到，检查你的 `yum.conf` 文件里是否有 `persistdir` 参数。该参数会覆盖默认值，手动指定缓存目录。
2. **在 `yum` 缓存目录内定位 Grafana 仓库的缓存。** 在 dnf 系统上应形如 `/var/cache/dnf/grafana-369737ffb0934a7b/`。在 yum 系统上很可能是 `/var/lib/yum/repos/` 下按架构划分的子目录。
3. **从缓存的 keyring 中移除所涉的 GPG 密钥。** 在 Grafana 仓库缓存目录内，要么有一个 `pubring` 文件夹，要么有 `gpgdir` 与 `gpgdir-ro` 两个文件夹。keyring 就是缓存在这里。要从缓存的 keyring 中移除所涉 GPG 密钥，使用如下 `gpg` 命令：

   gpg --batch --homedir YOUR\_PATH\_GOES\_HERE --delete-key 0E22EB88E39E12277A7760AE9E439B102CF3C0C6

如果你同时有 `gpgdir` 和 `gpgdir-ro` 两个目录，请对两者都运行上述 `gpg` 命令。

1. **运行 `dnf` update 或 `yum` update（取决于你装的是哪个）。** 你应该会被多次提示接受 Grafana 仓库的新 GPG 密钥，指纹为：

   B53A E77B ADB6 30A6 8304 6005 963F A277 1045 8545

## GPG 吊销

我们已为暴露的 GPG 密钥签发了一份吊销证书。如果你更愿意加载包含吊销证书的完整密钥集——这样可以防止泄露的公钥被无意使用——包含全部三项（旧密钥、紧随其后的吊销证书、再之后的新密钥）的文件位于 [https://apt.grafana.com/gpg-full.key](https://apt.grafana.com/gpg-full.key?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)。如前所述，许多包管理器在加载包含吊销信息的密钥文件时行为各有癖性，请查阅你的包管理器文档以获取具体指引。

> 💡 **译注**：这条安全公告的实质，是一次**信任锚点的断裂**。它值得单独解释，因为「换个密钥」听上去很简单，但 GPG 签名校验的链条本身决定了：**没有任何自动化机制能替你完成这次更新**。
>
> ```
>   软件包信任链：谁在替你做决定
>
>   ┌──────────────────────────────────────────────────────────┐
>   │ ① 你信任的根                 Grafana 的 GPG 公钥          │
>   │    （存在 /usr/share/keyrings/ 或 rpm 的 keyring 里）      │
>   │    指纹 0E22 EB88 ... 2CF3 C0C6                            │
>   └────────────────────────┬─────────────────────────────────┘
>                            │ 用它验证
>                            ▼
>   ┌──────────────────────────────────────────────────────────┐
>   │ ② 仓库签名                   InRelease / Release.gpg      │
>   └────────────────────────┬─────────────────────────────────┘
>                            │ 再用它验证
>                            ▼
>   ┌──────────────────────────────────────────────────────────┐
>   │ ③ 包索引                     Packages / Packages.gz       │
>   └────────────────────────┬─────────────────────────────────┘
>                            │ 最后验证
>                            ▼
>   ┌──────────────────────────────────────────────────────────┐
>   │ ④ 具体的 .deb / .rpm 文件及其校验和                       │
>   └──────────────────────────────────────────────────────────┘
>
>   密钥泄露意味着：① 被人拿到了。
>   拿到 ① 的人可以伪造 ②③④ 的任意一环 —— 于是整条链的结论不再可信。
> ```
>
> 为什么必须手动介入，而不是「厂商推一个更新就好了」？关键在于**引导问题（bootstrap problem）**：
>
> | 环节 | 谁在验证 | 密钥泄露后 |
> |------|---------|-----------|
> | ④→③→② | 你的包管理器，用本地 keyring 里的 ① | 只能发现「签名对不上」，无法判断是轮换还是攻击 |
> | ②的新签名 | 需要新的 ① | 新 ① 无法通过旧 ① 的渠道可信地送达——那个渠道本身已经不可信 |
> | 送达新 ① | 只有一条路：**带外（out-of-band）** | 你手动 `wget` 或 `apt-key del`，本质是在走一条不依赖签名链的旁路 |
>
> 所以公告里那些看似繁琐的步骤，各自对应一个具体的失效点：
>
> - `apt-key del 0E22...` —— 移除「不再可信的信任锚」。不删的话，如果攻击者用泄露的私钥签了一个恶意包，**你的机器会认为它是合法的**。这是最紧迫的一步。
> - `apt-key list | grep -i grafana | wc -l` 应返回 `0` —— 验证删除成功。这个 `wc -l` 是个巧妙的小技巧：把「有没有」变成可机器判定的数字，便于写进自动化脚本。
> - yum/dnf 要清缓存 —— 因为 **keyring 会被缓存到磁盘**，`apt` 不走这条路但 `dnf` 走。只删系统 keyring 而不清 `gpgdir`，`dnf` 下次仍会用缓存里那把旧钥，`update` 也照样能过。
> - 接受新钥时**核对指纹** `B53A E77B ... 1045 8545` —— 这一步才是真正的安全校验。如果只是「一路按 y」，那么即使密钥轮换流程本身也可能被中间人利用。
>
> 顺带说明公告里「谁不受影响」那几项的判定逻辑，它其实是在问「**你的信任锚点是谁的**」：
>
> | 安装方式 | 信任锚点 | 是否受影响 |
> |---------|---------|-----------|
> | 用 Grafana 自己的 apt/yum 仓库 | Grafana 的公钥 | ✅ 受影响 |
> | 用发行版官方仓库（如 Ubuntu/Debian 自带） | **发行版**维护者的公钥 | ❌ 不受影响 |
> | Docker 镜像 | registry 的 TLS + 镜像摘要 | ❌ 不受影响 |
> | Grafana Cloud | 不涉及包安装 | ❌ 不受影响 |
>
> 最后一点工程启示：这类事件的**检测**往往比**修复**难。公告说私钥与口令「被无意间泄露」——口令本应保护私钥，两者同时泄露说明私钥的存储方式（很可能是一个加密的密钥文件，口令在某个 CI 变量或脚本里）把保护退化成了一层形式。事后复盘（后来单独发了一篇）里通常会落到几条硬约束上：签名密钥只存在于隔离的签名环境中、任何情况下不进 CI 变量、用短周期轮换代替「永久密钥」。这不是 Grafana 独有的教训——所有需要「长期可验证性」的系统，最终都会遇到**密钥生命周期**这个绕不开的问题。

## 报告安全问题

如果你认为自己发现了一个安全漏洞，请把报告发送到 [security@grafana.com](mailto:security@grafana.com)。该地址可用于 Grafana Labs 所有开源与商业产品（包括但不限于 Grafana、Grafana Cloud、Grafana Enterprise 以及 [grafana.com](https://grafana.com/?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)）。我们只在该地址接受漏洞报告。我们希望你在发送消息时用我们的 PGP 密钥加密。密钥指纹为

`225E 6A9B BB15 A37E 95EB 6312 C66A 51CC B44C 27E0`

该密钥可从 [keyserver.ubuntu.com](https://keyserver.ubuntu.com/pks/lookup?search=0x225e6a9bbb15a37e95eb6312c66a51ccb44c27e0&fingerprint=on&op=index) 获取。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)，任何包含安全修复的补丁，我们都会在那里发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-security-update-gpg-signing-key-rotation&plcmt=in-text)。

---

## 总结

**关键结论**

- 8 月 24 日，ID 为 0E22EB88E39E12277A7760AE9E439B102CF3C0C6 的 GPG 私钥与口令被无意间泄露
- 1. 定位你的 yum 缓存目录
- 2. 在 yum 缓存目录内定位 Grafana 仓库的缓存

**行文脉络**

- GPG 密钥轮换与信任关系
- 如何更新你的 GPG 信任关系
- GPG 吊销
- 报告安全问题
- 安全公告

*（本段由正文结构与核心要点自动整理。）*
