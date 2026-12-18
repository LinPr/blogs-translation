# 用 Packer 在 DigitalOcean 上自动化构建 Grafana 镜像

> 原文标题：Automating Building the Grafana Image on DigitalOcean with Packer
> 原文链接：https://grafana.com/blog/automating-building-the-grafana-image-on-digitalocean-with-packer/
> 发布日期：2019-04-11

---

## 核心要点

- DigitalOcean Marketplace 的 1-click app 本质就是 droplet 的快照，所以官方镜像里的 Grafana 还停在 v5.4.3，而 6.x 已经发布了一个月。
- 手工按文档装应用、清理日志与密钥、再跑验证脚本，整个过程要占用一个人近一个小时，完全可以自动化掉。
- 用 Packer 只需要理解两个概念：**builders**（在 AWS EC2、DigitalOcean 等平台造镜像）和 **provisioners**（造镜像前在 VM 里跑命令），Grafana 的配置只有一个 JSON 文件。
- 验证脚本持续报"有 8 个安全更新未安装"，根因是 `apt-get upgrade` 不升级内核，必须加 `--with-new-pkgs`；而升级 grub 会弹出交互提示卡住 Packer，最终靠 `DEBIAN_FRONTEND=noninteractive` 解决。
- 最终可用的命令只有两行：`apt -y update` 和 `DEBIAN_FRONTEND=noninteractive apt -y upgrade`；作者希望后续把它并入 Grafana 官方发布流程、跑在 CircleCI 上。

## 导读

这是一篇很具体的自动化记录：作者在 DigitalOcean Tide 演讲时发现 Marketplace 上的 Grafana 镜像过期了，于是顺着"快照是手工做出来的"这条线索，把整个镜像构建搬到了 Packer 上。文章价值不在于 Packer 本身（它只有 builders 和 provisioners 两个概念），而在于那个折磨人的坑：apt 升级内核、grub 交互提示、非交互环境变量，三者叠在一起才会卡住构建。读完你能拿到一份可复用的构建顺序，也能明白为什么验证脚本比安装脚本更容易让你加班。

---

我最近在班加罗尔的 [DigitalOcean Tide](https://go.digitalocean.com/tide-blr.html) 做了一场题为"Grafana 与 DigitalOcean Marketplace"的演讲。DO Marketplace 让你点几下就能拉起一系列开源软件，Grafana 也在其中。这篇不是讲 Marketplace 的——我要讲的是我们如何把镜像构建自动化了。

### 前情

准备演讲 demo 时，我注意到镜像启动的是 Grafana v5.4.3，但 [6.x 系列上个月就发布了](https://grafana.com/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/)。于是我去看这些镜像是怎么造出来的。答案很简单：1-click app 就是 droplet 的快照。

详细步骤在[这里](https://github.com/digitalocean/marketplace-partners/blob/c0c064d61f64b63cb9589a64c7c0bb42ad0c41b2/marketplace_docs/build-an-image.md)。应用要装好并配置成开机启动，还要把 droplet 上的日志和密钥清理干净。对 Grafana 来说，这意味着先照[安装指南](https://grafana.com/docs/installation/debian/)装好，再跑[清理脚本](https://github.com/digitalocean/marketplace-partners/blob/c0c064d61f64b63cb9589a64c7c0bb42ad0c41b2/marketplace_docs/build-an-image.md#cleaning-up-your-build-droplet)。但这仍是手工流程，依旧要占用一个人近一个小时。好消息是，整件事都可以自动化掉。

### 把镜像构建自动化

我发现 DO 自己就[写了文档](https://github.com/digitalocean/marketplace-partners/tree/c0c064d61f64b63cb9589a64c7c0bb42ad0c41b2/marketplace_docs/templates)，说明如何用 [Fabric.py](http://www.fabfile.org/) 或 [Packer](https://packer.io/) 来做自动化。我几年前实习时用 Packer 搭过 AMI 构建与部署流程。当时我就挺喜欢这个工具，意识到这是个再用一次的好机会。

Packer 背后的概念非常简单。它只有两样主要的东西：**builders** 和 **provisioners**。[**Builders**](http://packer.io/docs/builders/index.html) 让你在 AWS EC2、DigitalOcean 等平台上创建镜像；[**provisioners**](http://packer.io/docs/provisioners/index.html) 让你在创建镜像之前对 VM 执行命令、做各种改动。Grafana 镜像的配置文件非常简单，可以在[这里](https://github.com/grafana/packer-do-marketplace/blob/f1f285412573720ec1c5532c81853a1b44310972/grafana-marketplace.json)看到。

可以看到，我们用的是 DigitalOcean builder，并为它配置了各种参数，比如快照名、droplet 规格、位置等。接下来是 provisioners。[第一步](https://github.com/grafana/packer-do-marketplace/blob/f1f285412573720ec1c5532c81853a1b44310972/grafana-marketplace.json#L16-L25)执行安装 Grafana 所需的全部命令，细节在[这里](https://grafana.com/docs/installation/debian/)。然后我们[拷贝 MOTD](https://github.com/grafana/packer-do-marketplace/blob/f1f285412573720ec1c5532c81853a1b44310972/grafana-marketplace.json#L26-L30)，这样用户登录时就知道去哪找文档。

![Packer 的构建顺序：builder 拉起一台 droplet，随后三个 provisioner 依次装 Grafana、放 MOTD、清理并验证，最后打包成快照交给 DigitalOcean。](/images/posts/grafana/169-automating-building-the-grafana-image-on-digitalocean-with-packer/01-flow.svg)

最后我们[执行命令](https://github.com/grafana/packer-do-marketplace/blob/f1f285412573720ec1c5532c81853a1b44310972/grafana-marketplace.json#L31-L35)清理 VM 上的历史记录与安全密钥，并验证镜像能通过 DO 的所有审核检查。我从[这里](https://github.com/digitalocean/marketplace-partners/blob/master/marketplace_docs/build-an-image.md#cleaning-up-your-build-droplet)拿了清理脚本，并做了一些修改来解决下面的问题。

结果这成了整件事里最难的部分，因为验证脚本一直失败：

```
digitalocean: Updating apt package database to check for security updates, this may take a minute...
digitalocean:
digitalocean: [FAIL] There are 8 security updates available for this image that have not been installed.
digitalocean: Here is a list of the security updates that are not installed:
digitalocean:
digitalocean: Checking for log files in /var/log
digitalocean:
digitalocean: [WARN] un-cleared log file, /var/log/auth.log found

------------------------------------------------------------------------------------------------
Scan Complete.
One or more tests failed.  Please review these items and re-test.
------------------------------------------------------------------------------------------------
7 Tests PASSED
1 WARNINGS
1 Tests FAILED
------------------------------------------------------------------------------------------------
Some critical tests failed.  These items must be resolved and this scan re-run before you submit your image to the marketplace.
```

让我抓狂的是，在 `clean_image` 步骤里跑 `apt-get -y update; apt-get -y upgrade` 并不能解决它。搜了一圈之后我意识到，原因在于 `apt-get` 不会升级内核，需要加上 `--with-new-pkgs`：`apt-get -y --with-new-pkgs upgrade`。加上之后，Packer 又卡住了，因为升级 grub 会弹出交互式提示。`-yq` 这个标志组合也没用。:/ 不过最终 Google 和 StackOverflow 的神明显了灵，在我设置 `DEBIAN_FRONTEND=noninteractive` 环境变量之后，它终于跑通了。

命令最终变成：

```
apt -y update
DEBIAN_FRONTEND=noninteractive apt -y upgrade
```

于是 Packer 成功构建并保存了快照！

### 尾声

再次搭起并使用 Packer 挺有意思，现在要让 Marketplace 上有最新版本的 Grafana 也比以前容易多了。但每次发布之后，我仍然得在自己的笔记本上跑这些命令。我希望能把它自动化，变成 Grafana 官方发布流程的一部分，并跑在 CircleCI 上。

> 💡 **译注**：为什么 `apt-get upgrade` 明明成功，内核却还是旧的？因为 Debian/Ubuntu 的 `upgrade` 默认遵循"不安装新包、不删除已有包"的策略：内核更新是一个**新的** `linux-image-x.y.z` 包，而不是对旧包的原地升级，所以它会被 `upgrade` 跳过。`dist-upgrade` 或 `--with-new-pkgs` 才允许为此引入新包。而一旦真的要换内核，grub 的 postinst 脚本会问"配置文件怎么处理"，在没有 TTY 的 Packer 环境里就变成永久阻塞——这就是必须设 `DEBIAN_FRONTEND=noninteractive` 的原因。顺带一提，内核换了但没重启，运行中的内核仍是旧的，镜像类场景通常无所谓，普通机器的自动化升级则要考虑 reboot。

## 总结

- 镜像构建自动化的收益是确定的：把近一小时的人工操作变成一条可重复执行的命令，代价只是先把 provisioner 顺序理清。Packer 的抽象只有 builders 与 provisioners 两层，学习成本很低。
- 最容易被低估的环节是"通过审核"而不是"装上软件"。安装脚本失败会立刻报错，验证脚本失败则往往只是某条检查悄悄不过，需要你读懂它的输出。
- 三个坑依次出现：`upgrade` 不装新内核包（要 `--with-new-pkgs`）、装内核触发 grub 交互提示（要 `DEBIAN_FRONTEND=noninteractive`）、`-yq` 并不能替掉交互式前端（别指望它）。它们必须一起解决，单独修一个仍会卡住。
- 验证脚本的 WARN 也要当真：`/var/log/auth.log` 未清理属于警告而非失败，但把日志留在镜像里既占体积也可能泄露信息，清理脚本里顺手删掉更省事。
- 自动化只做了一半仍有价值，但真正的解是从"我在笔记本上跑"变成"发布流水线里跑"。作者明确说下一步是接入 CircleCI，这也说明镜像构建应该跟着版本走，而不是跟着人走。
