# ansible-runner：把一次 Ansible 运行封装成可复现的目录

> 原文标题：Ansible-runner
> 原文链接：https://www.cncf.io/blog/2024/10/31/ansible-runner/
> 发布日期：2024-10-31

---

## 核心要点

- `ansible-runner` 是 Ansible 自动化平台的一部分，装了 Ansible 通常就已经带上它；AWX 与 Ansible Automation Platform 后台跑代码靠的就是它。
- 它同时也是一套 **Python 库**，可以把你的代码直接接到 Ansible 上，提供一层抽象接口。
- 用法上它要求的是一个**项目目录**而不是单个 playbook；playbook 默认放在 `./project`，`inventory/hosts` 会被自动加载。
- 一次运行的全部输入——变量、密钥、环境变量、SSH key——都可以收进同一个目录，形成隔离的执行环境。
- 运行结束后会在项目目录的上一级生成 `./artifacts`，里面是**可解析、可读**的结果与事件数据，便于交给 CI/CD 继续处理。
- 代价是参数极多，作者坦言一篇博客讲不完，建议直接从官方 demo 仓库上手。

## 导读

`ansible-runner` 是很多人装了却从没用过的那类命令：它藏在 AWX 和 Ansible Automation Platform 背后，却在日常运维里也能单独派上用场。这篇短文从「它到底解决什么问题」切入，用一个 `/tmp/ansible-runner` 下的最小目录演示完整流程——两个文件、一条命令，就跑通一次 playbook 并产出一份结构化结果。作者是 Redpill Linpro 的资深系统顾问，长期做 Ansible、AWX、Terraform、Puppet 的自动化落地，所以这篇的取向偏实用：先把最小可跑的例子摆出来，再解释为什么这个目录结构值得保留。

---

*本文原发表于 [Redpill Linpro 博客](https://www.redpill-linpro.com/techblog/2024/02/27/ansible-runner.html)，作者 Daniel Buøy-Vehn*

`ansible-runner` 命令是 Ansible 自动化平台的一部分。如果你装了 Ansible，那你很可能也已经装上了 `ansible-runner`。

但它是用来干什么的？如果你在环境里某处运行着 AWX 或 Ansible Automation Platform 这套包，那么 `ansible-runner` 就是后台那部分「魔法」，负责把你的代码跑起来。它同时也是一个 Python 库，可以把你的代码直接连到 Ansible，并提供一层抽象接口。

对于那些不想为了玩一下 Ansible 就去写 Python 的人，`ansible-runner` 也还有一些别的实用用途。

你可以用它把一次 Ansible 运行——连同它需要的所有变量与设置——封装进一个单独的环境里。

它不是接受一个 playbook，而是要求一个**项目文件夹**，这个文件夹里装的是这次 Ansible 运行所需的数据。

我们在 `/tmp/ansible-runner` 目录下快速搭一个例子。像下面这样就足够了：

```
$ tree
.
├── inventory
│   └── hosts
└── project
    └── playbook.yml
```

```
# playbook.yml
---
- name: Example playbook
  hosts: all
  tasks:
    - name: Debug output
      ansible.builtin.debug:
        msg: "The code runs."
```

```
# inventor/hosts
localhost ansible_connection=local
```

把这些文件放好之后，就可以这样跑：

```
$ ansible-runner run /tmp/ansible-runner --playbook playbook.yml
PLAY [Example playbook] ********************************************************

TASK [Gathering Facts] *********************************************************
tirsdag 27 februar 2024  14:01:03 +0100 (0:00:00.010)       0:00:00.010 *******
tirsdag 27 februar 2024  14:01:03 +0100 (0:00:00.010)       0:00:00.010 *******
ok: [localhost]

TASK [Debug output] ************************************************************
tirsdag 27 februar 2024  14:01:04 +0100 (0:00:01.068)       0:00:01.079 *******
tirsdag 27 februar 2024  14:01:04 +0100 (0:00:01.068)       0:00:01.078 *******
ok: [localhost] => {
    "msg": "The code runs."
}

PLAY RECAP *********************************************************************
localhost                  : ok=2    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
Playbook run took 0 days, 0 hours, 0 minutes, 1 seconds
tirsdag 27 februar 2024  14:01:04 +0100 (0:00:00.042)       0:00:01.122 *******
===============================================================================
Gathering Facts --------------------------------------------------------- 1.07s
Debug output ------------------------------------------------------------ 0.04s
tirsdag 27 februar 2024  14:01:04 +0100 (0:00:00.043)       0:00:01.122 *******
===============================================================================
gather_facts ------------------------------------------------------------ 1.07s
ansible.builtin.debug --------------------------------------------------- 0.04s
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
total ------------------------------------------------------------------- 1.11s
```

`ansible-runner` 默认假定 playbook 放在子目录 `./project` 里（这个当然可以改）。`inventory/hosts` 中的主机会被自动加载，playbook 就会对它们执行。

一次 Ansible 运行所需的其他所有设置，比如密钥、环境变量、访问主机用的 SSH key，也都可以在项目目录结构里提供。

Roles 和 playbook 一样，放进 `./project` 目录。

Ansible 运行的结果会在项目目录（注意不是 `./project`，而是它上面那一层）里新建一个名为 `./artifacts` 的目录。这个目录包含运行期间产生的所有结果、数据和事件，形式既可解析又可人读。

下图示意这个过程：

{{< figure src="/images/posts/cncf/999-ansible-runner/01-runner.svg"
    caption="ansible-runner 的输入是一个项目目录（playbook 与 inventory），输出是同一层级下的 artifacts 目录，一次运行的输入输出都可被版本化与结构化消费。" >}}

配合恰当的配置与设置，你可以造出互相隔离的代码环境，把它们部署到容器或远程系统上，而结果可以再被解析出来，用于 CI/CD 流水线之类的后续用途。

> 💡 **译注**：`ansible-runner` 存在的理由不是「多一条命令跑 playbook」，而是**把「一次运行」变成一个有边界的对象**。直接调 `ansible-playbook` 时，变量来自 shell 环境、SSH key 来自 `~/.ssh`、结果为 stdout 文本，三者都不可复用、不可审计；而 runner 要求你把它们全部塞进一个目录，结果是：同一份目录在本地、在容器里、在 AWX 的 pod 里跑出来的行为一致，产物还能被程序解析。这也是 AWX 选择它作为执行层的原因——任务隔离、结果回收、日志流式传输都需要这个边界。

遗憾的是，参数实在太多了，一篇博客没法深入展开 `ansible-runner` 能做的所有事。

去看一下 Ansible Runner 的 demo 仓库[^1]，可以快速上手并获得更多指引。玩得开心！

[^1]: <https://github.com/ansible/ansible-runner/tree/devel/demo>

---

## 总结

- **`ansible-runner` 已经是既有依赖**：装了 Ansible 就顺带装了它，AWX / Ansible Automation Platform 的执行层也用它，不必额外引入。
- **输入是目录不是文件**：`project/` 放 playbook 与 roles，`inventory/hosts` 放主机，其余设置（密钥、环境变量、SSH key）也能一并内联。
- **输出是 `artifacts/`**：结构化且人可读，这是它能接进 CI/CD 的关键——流水线需要能解析的产物，而不是一段 stdout 日志。
- **价值在于环境隔离与可复现**：同一份目录在本地、容器、AWX pod 里行为一致，这让「这次运行到底用了什么配置」成为可回答的问题。
- **参数极多是它唯一的门槛**：作者明确说一篇博客讲不完，最小可用示例 + 官方 demo 仓库是更现实的入门路径。
- 一句话概括：把 `ansible-runner` 理解成「Ansible 的容器化运行单元」，而不是又一条 CLI 别名。
