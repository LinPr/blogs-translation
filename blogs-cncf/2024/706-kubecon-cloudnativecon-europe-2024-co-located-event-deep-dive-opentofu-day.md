# KubeCon + CloudNativeCon Europe 2024 同场活动深度解读：OpenTofu Day

> 原文标题：KubeCon + CloudNativeCon Europe 2024 co-located event deep dive: OpenTofu Day
> 原文链接：https://www.cncf.io/blog/2024/02/09/kubecon-cloudnativecon-europe-2024-co-located-event-deep-dive-opentofu-day/
> 发布日期：2024-02-09

---

## 核心要点

- OpenTofu Day 是 Terraform 被 fork 出 OpenTofu 之后的**第一届**同场活动，全部内容都是新的。
- 全天是**紧凑的 8 场 session**，目标是加快社区采用与项目推进速度：分享经验、收集反馈、建立真实连接。
- 目标听众是**正迈向技术领导角色的资深开发者**——因为「把组织从 Terraform 迁到 OpenTofu」是技术领导才能推动的事。
- 组织者的建议作业：先把若干 **1.5.x workspace 升级到 OpenTofu 1.6** 或更高版本，这样才带得动真实经验来讨论。
- 会场的周边（swag）刻意做成**家庭友好**类型，比如婴儿/幼儿连体衣和袜子。

## 导读

这是 KubeCon + CloudNativeCon Europe 2024 同场活动（co-located event）系列的介绍文之一，由 OpenTofu Day 联合主席以问答形式写成。它不解释 OpenTofu 是什么，也不给迁移方案，而是回答四个很实际的问题：这场活动适合谁、今年有什么不同、这一天怎么安排、以及参会前该做什么准备。其中最有价值的一句藏在中段：组织者希望参会者先把自己的 1.5.x workspace 升到 OpenTofu 1.6 再来——因为这场会的产出质量取决于大家手里有多少真实经验可以交换。全文只有几百字，读它是为了判断「我该不该去、去了能拿到什么」。

---

*联合主席：Sebastian Stadil + TBD*

[OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/opentofu-day/) 是当前最集中的、专注于与 OpenTofu 贡献者和社区成员交流学习的活动。与同行和伙伴一起讨论路线图、吐槽日常痛点、交换 DevOps 战场故事。开源项目因社区的力量而兴衰，所以这是把事情推向前进的最好场合。

**哪些人参加 OpenTofu Day Europe 收获最大？**

那些正朝着技术领导角色努力的资深开发者收益最大，因为要把一个组织从 Terraform 迁到 OpenTofu，需要技术领导力才能推动。

**今年有什么新的、不同的地方？**

这是 Terraform 被 fork 出 OpenTofu 之后的第一年，所以一切都是新的！但尤其有意思的是听到项目领导者和重度用户怎么说。

**这一天会是什么样？**

OpenTofu Day 是紧凑排满的八场 session，目标是通过分享经验、收集反馈以及在所有人之间建立真实的连接，来加速社区采用与项目推进速度。

**我需要先做点作业吗？**

为了从这一天里拿到最多，我们鼓励开发者先把一部分 1.5.x workspace 升级到 [OpenTofu 1.6](https://github.com/opentofu/opentofu/releases) 或更高版本，这样他们可以汇报自己的实际体验。手上有一份想和开发者讨论的改进清单也会很有帮助。

**会有什么惊喜吗？**

我们正在努力准备家庭友好且实用的——虽然不那么常规的——周边，比如婴儿/幼儿连体衣和袜子。

*本文由联合主席 Sebastian Stadil 供稿，他期待在巴黎逛遍各处景点，包括埃菲尔铁塔、地下墓穴等等。*

行动号召：现在注册 KubeCon + CloudNativeCon Paris 2024 并参加 OpenTofu Day 还不算晚。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

> 💡 **译注**：为什么组织者反复强调「先升级再参会」？因为这类项目社区的同场活动不是单向宣讲，8 场 session 里相当一部分价值来自现场的经验交换与反馈收集。如果参会者手里没有真实跑过的 workspace，讨论就只能停留在「文档上写了什么」，反馈也变成猜测；而一旦有人带着升级后的实际问题来，维护者当场就能判断是 bug、是文档缺失还是设计取舍——这正是将 fork 后的项目快速推向可用状态最需要的东西。换句话说，参会前的「作业」其实是会议产出的一部分。

---

## 总结

- **定位**：KubeCon + CloudNativeCon Europe 2024 的同场活动之一，主题聚在 OpenTofu 一个项目上，规模是 8 场 session 的一天。
- **时间点的特殊性**：这是 Terraform fork 出 OpenTofu 之后的第一届，所以路线图、迁移经验和痛点都还没有沉淀成「标准答案」，现场信息的新鲜度最高。
- **目标人群不是所有人**：面向的是要推动组织级迁移的资深开发者，因为这件事的阻力主要在组织决策而非技术操作。
- **参会前置动作**：把一部分 1.5.x workspace 升到 OpenTofu 1.6+，并准备一份改进清单——这是让会议对你和项目都有产出的最低成本投入。
- **它不提供迁移指南**：这篇是活动介绍而非技术文章，想看迁移步骤需要去听 session 或查项目文档。
- **报名入口**：KubeCon + CloudNativeCon Paris 2024 的注册页，OpenTofu Day 作为同场活动需一并选择。
