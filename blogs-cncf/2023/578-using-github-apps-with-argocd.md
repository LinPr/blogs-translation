# 用 GitHub App 给 ArgoCD 授权访问私有仓库

> 原文标题：Using GitHub apps with ArgoCD
> 原文链接：https://www.cncf.io/blog/2023/10/27/using-github-apps-with-argocd/
> 发布日期：2023-10-27
> 原文作者：Mitch Connors

---

## 核心要点

- GitHub 的自动化认证走过了三代：personal access token → fine-grained token → GitHub App，方向是同时收窄「权限范围」与「凭据寿命」。
- ArgoCD 访问私有仓库只需一样权限——读取仓库内容；GitHub App 表单里的 Setup URL、Callback URL、Webhook 全部留空或保持默认即可。
- 三个凭据值来自三个不同页面，缺一不可：Application ID（应用编辑页顶部）、Installation ID（安装后 URL 末尾的 8 位数字）、private key（下载的 PEM 全文）。
- 安装 GitHub App 时应只勾选需要对接的那一个仓库，把「凭据被误用后的爆炸半径」压到最小。
- 粘贴私钥时多一个换行或空格就可能导致连接失败，这是最容易忽略的细节。
- Webhook 可以省掉、改用轮询（polling）先跑起来；不勾 Active 能少一份需要维护的对外端点。

## 导读

这是一篇 Istio 社区维护者写的实操笔记，回答的是一个很具体的问题：ArgoCD 要从私有 GitHub 仓库拉配置，凭据该用什么、怎么配。作者本想借演示「Istio 升级最佳实践」的机会顺手用上 GitHub 的认证最佳实践，结果在创建 App 的过程中踩了几次坑，于是把流程和坑点都记了下来。文章没有复杂架构，价值在于把「GitHub App 官方文档很强大但对你来说是过度设计」这件事讲清楚，并给出了一条可以照着走完的最小路径。

---

在准备与 Christian Hernandez 的[演讲](https://sched.co/1Rj2t)时，我在搭一个 ArgoCD 实例，让它从一个私有的 GitHub 仓库拉取配置。虽然这是我第一次把 Argo 用在私有仓库上，但对采用 GitOps 的企业来说这是很常见需求——毕竟，谁愿意把内部应用目录的细枝末节都摊给全世界看呢。

过去几年里，GitHub 一直在重做「在 GitHub 上做自动化的应用如何通过认证」这件事：从 personal access token（允许应用完全顶替用户身份，!!），到 fine-grained token（权限可以收窄，但仍需偶尔手工轮换），再到 GitHub Apps——一种允许自动化系统周期性自动轮换凭据的认证方案。关于 GitHub Apps，可以读[这里](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/deciding-when-to-build-a-github-app)。

既然我们这场演讲的主题是演示「在 ArgoCD 里实施 Istio 升级最佳实践」，我想认证环节也应该用最佳实践，于是决定采用新的 GitHub Apps 标准。过程是成功的，但中间遇到几次意外，我想把自己的经验分享给处在这个阶段的人。

GitHub Apps 用 Argo 做认证的文档在[这里](https://argo-cd.readthedocs.io/en/stable/user-guide/private-repositories/#github-app-credential)，但大部分时候 Argo 依赖的是 GitHub 关于「如何创建应用」的文档，而这正是开始变复杂的地方。GitHub Apps 是一个非常强大的平台，能让你用单个 GitHub App，把 GitHub 集成软件作为服务交付给跨不同项目、不同企业的成千上万个用户。在我们的场景里，这些复杂度绝大多数是过度的——我们只是想让 ArgoCD 能看见自己的私有仓库而已。

{{< figure src="/images/posts/cncf/578-using-github-apps-with-argocd/01-auth-evolution.svg"
    caption="三代认证方式的差异：PAT 让程序完全顶替用户，fine-grained token 收窄了权限但仍需人工轮换，GitHub App 用短时 installation token 把权限与凭据寿命一起收窄。" >}}

## 创建你的 GitHub App

起步的方式是新建一个 GitHub App（路径：Profile > Settings > Developer Settings > GitHub Apps > Create）。最初会被要求给应用起名、填 URL，另外可以写一段描述——这部分会让人误以为你的应用对公众可见，但在页面底部有一个控制可见性的单选按钮。我把它设成了「Only on this account」。

在 Create App 表单接下来的几个分区里，你会面对一连串复杂问题：SetUp URL、Callback URL、Webhook URL 与 secret，等等。这些选项体现了 GitHub Apps 到底有多强大——但对「把 Argo 连到你的集群」这件事来说，它们完全没有必要。我保留了默认选项与空白输入框，唯一的例外是 Webhook 下的「Active」复选框，我把它取消勾选了（webhook 可以在提交被推送时立刻触发 Argo，但我目前用轮询就很满意）。最后，权限（permissions）分区列出了应用可以执行的所有动作。对我这个 Argo Connector App 来说，唯一需要的权限是读取仓库。其他一切同样保持默认值即可。

> 💡 **译注**：为什么「Webhook 留空、改用轮询」在这里不是偷懒？Webhook 要求 GitHub 能从公网回调到你的 ArgoCD，这意味着要暴露一个入口、处理签名校验、还要应对回调丢失后的补偿逻辑。对于一个只需读一个私有仓库的 ArgoCD 实例，轮询的代价只是几十秒的同步延迟，却省掉了一整块需要加固的入站攻击面。等确实需要「提交即同步」的实时性时再补 Webhook，顺序上更合理。

## 配置你的应用

点击创建之后，我们需要为应用创建凭据，并记下几个 Argo 之后会用到的值。在我们拥有的应用列表页面（创建后应该就在这个页面），点击连接器应用旁边的 Edit 按钮，把屏幕顶部的 Application ID 抄下来。滚动到页面底部，为应用创建一个 private key，它会自动下载到你的机器上。

应用配置好了，接下来要在私有仓库里使用这个 GitHub App，好让我们上一步选定的那组权限真正作用到具体的仓库上。在 Edit App 页面，点击左侧菜单的「Install」，选择要把应用安装进去的账号（对大多数用户来说就是自己的账号）。最后，在安装详情页，我建议只把这个应用装到你希望 Argo 连接的那一个仓库上，以减小意外数据泄漏的可能。最后，记下安装页 URL 结尾的那个八位数字，这就是你的 Installation ID，下一步要交给 Argo。

{{< figure src="/images/posts/cncf/578-using-github-apps-with-argocd/02-argocd-credential-flow.svg"
    caption="ArgoCD 对接 GitHub App 的三段路：三个凭据值分别产生于创建页、安装页与私钥下载，任何一步漏记都要回头重来。" >}}

## 在 ArgoCD 中使用你的应用

要用上刚安装好的 GitHub App，在 Argo 里进入 Settings > Repositories > Connect Repo，把 Connection Method 选成 GitHub App，并填入私有仓库的 URL。然后提供上一节记下的 App ID 与 Installation ID。最后，把上一节下载的私钥文本复制进去，注意不要带上任何多余的空白字符。点击「connect」，接下来就该顺利跑起来了！

## 结论

ArgoCD 是 GitOps 与平台工程的有力工具，但把它配置成能与其他工具安全协作，确实可能是个挑战。我很期待在芝加哥即将举行的 [IstioDay North America](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/istio-day/) 上，分享更多关于用 ArgoCD 升级 Istio Ambient Mesh 的经验教训。在那之前，祝你享受这个用 GitHub Apps 保护私有仓库的、更安全的 ArgoCD！

---

## 总结

- 选型逻辑很简单：只要自动化系统需要长期访问你的仓库，就该用 GitHub App，而不是 PAT 或 fine-grained token——后两者的凭据寿命本质上仍由人管理，而人是会忘的。
- 官方文档的复杂度来自「一个 App 服务成千上万用户」这个目标；单仓库、单集群的场景只需其中极小一部分字段，其余留空即可，不必被表单吓住。
- 三个凭据值中，Installation ID 最容易被漏掉：它不在应用页面，而在安装完成后 URL 的末尾，是一个 8 位数字。
- 安装范围是最有效的安全旋钮：把 App 只装到目标仓库上，即使私钥泄漏，影响面也限于那一个仓库，而不是整个组织的所有代码。
- 粘贴 PEM 时严格保持原样，多余空白是这类「连接失败但无明确报错」问题的常见根因；排查时先怀疑格式，再怀疑网络。
- 一句话概括：ArgoCD 只需要「读一个仓库」这一样权限，GitHub App 正好能只给这么多。
