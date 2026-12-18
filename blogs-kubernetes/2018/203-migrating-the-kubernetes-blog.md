# Kubernetes 博客的迁移

> 原文标题：Migrating the Kubernetes Blog
> 原文链接：https://kubernetes.io/blog/2018/04/11/migrating-the-kubernetes-blog/
> 发布日期：2018-04-11

---

## 核心要点

- Kubernetes 博客从 Blogger 平台整体迁到 GitHub，新地址为 `https://kubernetes.io/blog`；旧地址 `http://blog.kubernetes.io` 上的所有文章都会重定向到新 URL，并带上 `<rel=canonical>` 标签以保住 SEO 价值。
- 迁移的直接动因是审稿流程：Blogger 的 Web 后台无法只给多位审稿人看草稿而不授予多余权限，既低效又有安全隐患；GitHub 的 PR review 正好解决这一点。
- 迁移参照了 Jim Brikman 从 Blogger 迁到 GitHub Pages 的经验，实际工作拆成多个 PR，主迁移 PR 是 `kubernetes/website#7247`。
- 投稿方式变成两条：填 Google 表单提交 Google Doc，或直接向 `kubernetes/website` 仓库的 `content/en/blog/_posts` 提 PR。
- 需要保密的提前草稿仍然只走 Google 表单；有时效性的文章由博客团队协调发布时间，避免在公开 PR 里提前泄密。
- 博客仍在招募审稿人，要求能每周稳定参与，联系邮箱 `k8sblog@linuxfoundation.org`。

## 导读

这是一篇纯粹的流程公告：Kubernetes 博客不再跑在 Blogger 上，而是和网站代码一起放进 GitHub 仓库，用 PR 来投稿和审稿。文章解释了为什么换平台——不是嫌 Blogger 不好看，而是它的权限模型没法支撑「一份草稿给多个审稿人看」这种日常操作；同时给出了新平台下的两条投稿路径和保密稿件的处理方式。读完之后你会知道该往哪儿投稿、以及为什么审稿人的招募被单独列成一节。

---

我们最近把 Kubernetes 博客从 Blogger 平台迁移到了 GitHub。平台一变，URL 也随之改变：博客原先位于 <http://blog.kubernetes.io>，现在则位于 <https://kubernetes.io/blog>。

所有既有文章都会从原 URL 重定向过去，并带上 `<rel=canonical>` 标签，从而保住 SEO 价值。

## 我们为什么以及如何迁移博客

迁移的首要原因，是让博客的投稿与审稿流程更顺畅，让整个博客流程更快、更透明。Blogger 的 Web 界面很难在不授予多余权限、不损害安全性的前提下把草稿交给多位审稿人。GitHub 的审稿流程带来了明显的改进。

我们借鉴了 [Jim Brikman](https://www.ybrikman.com) 在[他自己站点迁移](https://www.ybrikman.com/writing/2015/04/20/migrating-from-blogger-to-github-pages/)中离开 Blogger 的经验。

我们的迁移被拆成了若干个 pull request，但你可以查看[主迁移 PR](https://github.com/kubernetes/website/pull/7247) 里都做了哪些工作。

我们希望，让博客投稿变得更易用，能鼓励社区更积极地参与博客内容的创作与审阅。

> 💡 **译注**：为什么一次「换个发布平台」值得专门写一篇文章？因为对 Kubernetes 这类靠社区运转的项目，博客不只是宣传渠道，而是贡献者入口。Blogger 的权限模型是「账号级」的：想让三位审稿人看到草稿，就得给他们博客后台的写权限，等于把发布权一起交出去；而 GitHub 的 PR 天然支持「只读 + 评论」级别的协作，权限边界和数据版本也都在同一个仓库里。换句话说，这次迁移真正换掉的是贡献者协作模型，而不只是托管服务商。

## 如何提交博客文章

你可以通过以下两种方式之一提交博客文章以供考虑：

- 通过[博客投稿表单](https://docs.google.com/forms/d/e/1FAIpQLSch_phFYMTYlrTDuYziURP6nLMijoXx_f7sLABEU5gWBtxJHQ/viewform)提交一个 Google Doc
- 按照[这里的说明](https://kubernetes.io/docs/home/contribute/create-pull-request/)，向[网站仓库](https://github.com/kubernetes/website/tree/master/content/en/blog/_posts)提交一个 pull request

如果你有一篇文章希望一直保密到发布日，请通过 Google 表单提交。否则，你可以根据自己的舒适程度和偏好的工作流来选择投稿方式。

### 注意：

对于需要保密的提前草稿，我们的流程没有变化。此外，对于时效性强的文章，我们会协调发布时间，确保信息不会通过一个公开的 pull request 被提前泄露。

## 招募审稿人

Kubernetes 博客需要更多审稿人！如果你有兴趣为 Kubernetes 项目做贡献，并且能够每周定期参与，请发一封自我介绍邮件到 [k8sblog@linuxfoundation.org](mailto:k8sblog@linuxfoundation.org)。

---

## 总结

- 这次迁移的实质是把博客的协作面从 Blogger 后台搬到 GitHub 仓库：投稿、评审、版本历史、发布全部收敛到 PR 流程里。
- 旧链接不会失效，`<rel=canonical>` 标签保证搜索引擎把权重记到新地址上，读者和外部引用不受影响。
- 投稿有两条路径，选择标准是「能否公开」：能公开就提 PR（可见、可评审），要保密就填表单（走私有通道）。
- 保密稿件与时效性稿件的流程刻意保持不变，因为公开 PR 意味着内容在合并前就已可见——这一点至今仍是给 Kubernetes 博客投稿时最容易踩的坑。
- 博客的瓶颈不在平台而在人：文章末尾专门招募能每周稳定参与的审稿人，说明评审带宽才是社区内容规模的真实上限。
