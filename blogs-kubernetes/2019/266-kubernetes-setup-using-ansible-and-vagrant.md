# 使用 Ansible 和 Vagrant 搭建 Kubernetes 集群

> 原文标题：Kubernetes Setup Using Ansible and Vagrant
> 原文链接：https://kubernetes.io/blog/2019/03/15/kubernetes-setup-using-ansible-and-vagrant/
> 发布日期：2019-03-15

---

## 核心要点

- 在一台开发机上用 **Vagrant + VirtualBox** 起 1 个 master（`192.168.50.10`）加 N 个 worker，默认 `N = 2`，全部用 `bento/ubuntu-16.04` 镜像，得到一套类生产的多节点环境。
- 节点里的所有配置由 Ansible playbook 完成：装 `docker-ce` / `docker-ce-cli` / `containerd.io`，把 `vagrant` 用户加进 `docker` 组。
- kubelet 在节点开启 swap 时不会启动，所以 playbook 先从 `/etc/fstab` 删掉 swap 条目再执行 `swapoff -a`。
- master 上用 `kubeadm init` 指定 `--apiserver-advertise-address` 与 `--pod-network-cidr=192.168.0.0/16`，随后安装 Calico v3.4 提供容器网络与网络策略。
- 加入集群靠 `kubeadm token create --print-join-command` 生成的一次性命令，Ansible 把它写到本地 `join-command` 文件，再拷进各 worker 执行。
- 全部跑完后 `kubectl get nodes` 应看到 3 个 `Ready` 节点，文中示例版本为 **v1.13.3**。

## 导读

这篇文章给出一套可以直接抄的最小方案：用 Vagrant 描述三台虚拟机，用 Ansible 把这些机器变成 Kubernetes 集群。它回答的是「本地怎么获得一套多节点环境」这个问题——单机 Minikube 复现不了跨节点的调度、网络与版本差异，而这些恰恰是应用设计与运维问题的现场。读完你能拿到完整的 `Vagrantfile`、两份 playbook 和验证命令，也能理解每个步骤为什么不能省（尤其是 swap 和 join 命令的传递方式）。

---

## 目标

这篇博文描述为开发目的搭建多节点 Kubernetes 集群所需的步骤。这套环境提供一个类生产的集群，可以在你的本机上搭起来。

## 为什么需要多节点集群？

多节点 Kubernetes 集群提供类生产的环境，有多方面好处。虽然 Minikube 提供了很好的入门平台，但它没有机会接触多节点集群，而多节点能帮助解决与**应用设计和架构**相关的问题或 bug。例如，运维可以在多节点环境里复现一个问题，测试人员可以部署某个应用的多个版本以执行测试用例、验证改动。这些好处让团队更快解决问题，从而更敏捷。

## 为什么用 Vagrant 和 Ansible？

Vagrant 是一个能让我们轻松创建虚拟环境的工具，它消除了导致「在我机器上是好的」这种现象的坑。它可以配合 Oracle VirtualBox、VMware、Docker 等多种 provider 使用。它让我们通过配置文件创建可随时丢弃的环境。

Ansible 是一个基础设施自动化引擎，自动化软件配置管理。它是无 agent 的，允许我们用 SSH key 连接远程机器。Ansible playbook 用 yaml 编写，并在简单的文本文件里提供 inventory 管理。

### 前置条件

- 你的机器上应安装 Vagrant。安装包可以在[这里](https://www.vagrantup.com/downloads.html)找到。
- 可以用 Oracle VirtualBox 作为 Vagrant 的 provider，或使用 Vagrant 官方[文档](https://www.vagrantup.com/docs/providers/)里描述的类似 provider。
- 你的机器上应安装 Ansible。平台相关的安装方式参见 [Ansible 安装指南](https://docs.ansible.com/ansible/latest/installation_guide/intro_installation.html)。

## 环境概览

我们将搭建一个 Kubernetes 集群，包含一个 master 和两个 worker 节点。所有节点都运行 Ubuntu Xenial 64 位系统，用 Ansible playbook 完成预置。

{{< figure src="/images/posts/kubernetes/266-kubernetes-setup-using-ansible-and-vagrant/01-provision-flow.svg"
    caption="从 vagrant up 到节点就绪的顺序：Vagrant 负责造机器，Ansible 负责机器里的每一步，join 命令是 master 交给 worker 的唯一凭证。" >}}

#### 步骤 1：创建 Vagrantfile

用你喜欢的文本编辑器创建一个名为 `Vagrantfile` 的文件，插入下面的代码。N 的值表示集群中节点的数量，可以按需修改。在下面的例子里，我们把 N 设为 2。

```ruby
IMAGE_NAME = "bento/ubuntu-16.04"
N = 2

Vagrant.configure("2") do |config|
    config.ssh.insert_key = false

    config.vm.provider "virtualbox" do |v|
        v.memory = 1024
        v.cpus = 2
    end
      
    config.vm.define "k8s-master" do |master|
        master.vm.box = IMAGE_NAME
        master.vm.network "private_network", ip: "192.168.50.10"
        master.vm.hostname = "k8s-master"
        master.vm.provision "ansible" do |ansible|
            ansible.playbook = "kubernetes-setup/master-playbook.yml"
            ansible.extra_vars = {
                node_ip: "192.168.50.10",
            }
        end
    end

    (1..N).each do |i|
        config.vm.define "node-#{i}" do |node|
            node.vm.box = IMAGE_NAME
            node.vm.network "private_network", ip: "192.168.50.#{i + 10}"
            node.vm.hostname = "node-#{i}"
            node.vm.provision "ansible" do |ansible|
                ansible.playbook = "kubernetes-setup/node-playbook.yml"
                ansible.extra_vars = {
                    node_ip: "192.168.50.#{i + 10}",
                }
            end
        end
    end
end
```

### 步骤 2：为 Kubernetes master 创建 Ansible playbook。

在 `Vagrantfile` 同级目录下创建一个名为 `kubernetes-setup` 的目录。在 `kubernetes-setup` 目录里创建两个文件，分别命名为 `master-playbook.yml` 和 `node-playbook.yml`。

在文件 `master-playbook.yml` 里加入下面的代码。

#### 步骤 2.1：安装 Docker 及其依赖组件。

我们将安装以下软件包，然后把名为 “vagrant” 的用户加入 “docker” 组。

- docker-ce
- docker-ce-cli
- containerd.io

```yaml
---
- hosts: all
  become: true
  tasks:
  - name: Install packages that allow apt to be used over HTTPS
    apt:
      name: "{{ packages }}"
      state: present
      update_cache: yes
    vars:
      packages:
      - apt-transport-https
      - ca-certificates
      - curl
      - gnupg-agent
      - software-properties-common

  - name: Add an apt signing key for Docker
    apt_key:
      url: https://download.docker.com/linux/ubuntu/gpg
      state: present

  - name: Add apt repository for stable version
    apt_repository:
      repo: deb [arch=amd64] https://download.docker.com/linux/ubuntu xenial stable
      state: present

  - name: Install docker and its dependecies
    apt: 
      name: "{{ packages }}"
      state: present
      update_cache: yes
    vars:
      packages:
      - docker-ce 
      - docker-ce-cli 
      - containerd.io
    notify:
      - docker status

  - name: Add vagrant user to docker group
    user:
      name: vagrant
      group: docker
```

#### 步骤 2.2：系统启用 swap 时 kubelet 不会启动，所以我们用下面的代码关闭 swap。

```yaml
  - name: Remove swapfile from /etc/fstab
    mount:
      name: "{{ item }}"
      fstype: swap
      state: absent
    with_items:
      - swap
      - none

  - name: Disable swap
    command: swapoff -a
    when: ansible_swaptotal_mb > 0
```

#### 步骤 2.3：用下面的代码安装 kubelet、kubeadm 和 kubectl。

```yaml
  - name: Add an apt signing key for Kubernetes
    apt_key:
      url: https://packages.cloud.google.com/apt/doc/apt-key.gpg
      state: present

  - name: Adding apt repository for Kubernetes
    apt_repository:
      repo: deb https://apt.kubernetes.io/ kubernetes-xenial main
      state: present
      filename: kubernetes.list

  - name: Install Kubernetes binaries
    apt: 
      name: "{{ packages }}"
      state: present
      update_cache: yes
    vars:
      packages:
        - kubelet 
        - kubeadm 
        - kubectl

  - name: Configure node ip
    lineinfile:
      path: /etc/default/kubelet
      line: KUBELET_EXTRA_ARGS=--node-ip={{ node_ip }}

  - name: Restart kubelet
    service:
      name: kubelet
      daemon_reload: yes
      state: restarted
```

> 💡 **译注**：关掉 swap 不是洁癖。kubelet 做内存分配、QoS 分级和驱逐决策时，假设 Pod 的内存不会被换出到磁盘；一旦真的被换出，节点看起来内存还很宽裕，而容器实际延迟却大幅抖动，驱逐阈值也就失去意义。所以在很长一段时间里，kubelet 检测到 swap 就拒绝启动，而不是「警告后继续」。Kubernetes 直到后来的 `NodeSwap` 特性门才实验性地放开这条限制，且默认仍然是关闭的——这也说明本文这段 `swapoff -a` 在读老教程时不能省。

#### 步骤 2.3：用下面的代码通过 kubeadm 初始化 Kubernetes 集群（仅适用于 master 节点）。

```yaml
  - name: Initialize the Kubernetes cluster using kubeadm
    command: kubeadm init --apiserver-advertise-address="192.168.50.10" --apiserver-cert-extra-sans="192.168.50.10"  --node-name k8s-master --pod-network-cidr=192.168.0.0/16
```

#### 步骤 2.4：用下面的代码为 vagrant 用户配置 kube config 文件，使其能访问 Kubernetes 集群。

```yaml
  - name: Setup kubeconfig for vagrant user
    command: "{{ item }}"
    with_items:
     - mkdir -p /home/vagrant/.kube
     - cp -i /etc/kubernetes/admin.conf /home/vagrant/.kube/config
     - chown vagrant:vagrant /home/vagrant/.kube/config
```

#### 步骤 2.5：用下面的代码安装容器网络 provider 与网络策略引擎。

```yaml
  - name: Install calico pod network
    become: false
    command: kubectl create -f https://docs.projectcalico.org/v3.4/getting-started/kubernetes/installation/hosted/calico.yaml
```

> 💡 **译注**：这一步特意写了 `become: false`（以 vagrant 用户而非 root 执行），因为 `kubectl` 读的是执行者家目录下的 `~/.kube/config`。如果这里以 root 运行，kubectl 找不到刚才为 vagrant 用户配好的 kubeconfig，会直接报连接错误。playbook 里更常见的写法是显式指定 `KUBECONFIG` 或 `--kubeconfig`，效果等价但更不易被误改。

#### 步骤 2.6：生成把节点加入 Kubernetes 集群的 kube join 命令，并把该命令存到名为 `join-command` 的文件中。

```yaml
  - name: Generate join command
    command: kubeadm token create --print-join-command
    register: join_command

  - name: Copy join command to local file
    local_action: copy content="{{ join_command.stdout_lines[0] }}" dest="./join-command"
```

#### 步骤 2.7：用下面的代码为检查 Docker daemon 设置 handler。

```yaml
  handlers:
    - name: docker status
      service: name=docker state=started
```

#### 步骤 3：为 Kubernetes 节点创建 Ansible playbook。

在 `kubernetes-setup` 目录下创建名为 `node-playbook.yml` 的文件。

把下面的代码加到 `node-playbook.yml` 里。

#### 步骤 3.1：先照抄步骤 2.1 到 2.3 的代码。

#### 步骤 3.2：用下面的代码把节点加入 Kubernetes 集群。

```yaml
  - name: Copy the join command to server location
    copy: src=join-command dest=/tmp/join-command.sh mode=0777

  - name: Join the node to cluster
    command: sh /tmp/join-command.sh
```

#### 步骤 3.3：加上步骤 2.7 的代码，收尾这个 playbook。

#### 步骤 4：Vagrantfile 和 playbook 都写完后，按下面的步骤操作。

```bash
$ cd /path/to/Vagrantfile
$ vagrant up
```

以上步骤全部完成后，Kubernetes 集群应该就跑起来了。
我们可以通过 Vagrant 登录 master 或 worker 节点，方式如下：

```bash
$ ## Accessing master
$ vagrant ssh k8s-master
vagrant@k8s-master:~$ kubectl get nodes
NAME         STATUS   ROLES    AGE     VERSION
k8s-master   Ready    master   18m     v1.13.3
node-1       Ready    <none>   12m     v1.13.3
node-2       Ready    <none>   6m22s   v1.13.3

$ ## Accessing nodes
$ vagrant ssh node-1
$ vagrant ssh node-2
```

---

## 总结

- **这套方案的价值是「可复现」**：`Vagrantfile` 是最小化的集群描述，`vagrant up` 一次就能从零得到 1 master + 2 worker 的 v1.13.3 环境，`vagrant destroy` 又能干净回滚。
- **顺序不能乱**：装 runtime（Docker / containerd）→ 关 swap → 装 kubelet/kubeadm/kubectl → `kubeadm init` → 装 CNI → 生成 join 命令 → worker 加入。跳过 CNI 会让节点停在 `NotReady`，跳过 swap 会让 kubelet 直接起不来。
- **join 命令的传递是这套 playbook 的巧思**：master 侧 `register` 后 `local_action` 写到本地文件，worker 侧再 `copy` 进 `/tmp` 执行，从而绕开了跨机器的变量传递。
- **适用边界：** 这是**开发与验证**用的环境，不是生产模板——单 master 无 HA、token 默认 24 小时过期、Calico 用公开 URL 直装、没有 kubeconfig 权限收敛，任何一条都不适合对外提供服务。
- **容易踩的坑：** 文中固定使用 `bento/ubuntu-16.04` 与 `xenial` 源、`apt.kubernetes.io` 仓库和 Calico v3.4 的 hosted YAML，这些地址与版本在今天大多已经下线或变更；照抄前需要把镜像、仓库和 CNI manifest 换成当前受支持的版本。
