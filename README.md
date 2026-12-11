# 作业11：用 AI 辅助为容器化应用搭建 GitHub Actions CI/CD 流水线

- 姓名：王福龙
- 学号：24281076
- 应用：Docker 化的 Python Flask 应用
- 流水线：push 到 main 分支后自动执行 → 安装依赖 → 运行单元测试 → 构建 Docker 镜像 → 推送到 DockerHub → 部署到服务器

## 一、项目文件清单

```
① AI生成的流水线YAML/
├── app/
│   ├── main.py              # Flask 应用：/ 首页、/health 健康检查
│   ├── requirements.txt     # Python 依赖：flask、gunicorn、pytest
│   └── test_app.py          # pytest 单元测试（首页、健康检查两个用例）
├── Dockerfile               # 镜像构建文件：python:3.11-slim + gunicorn 启动
├── .dockerignore            # 镜像构建时排除缓存、Git 等无关文件
└── .github/
    └── workflows/
        └── ci-cd.yml        # GitHub Actions 流水线定义（核心交付物）
```

## 二、流水线各阶段作用说明

| 阶段（Job） | 执行步骤 | 作用 |
|---|---|---|
| `test` | 拉取代码 → 安装 Python 3.11 → 安装依赖 → 运行 pytest | 在合并/部署前先跑单元测试，发现代码错误，不让有问题的代码进入镜像 |
| `build-and-push` | 登录 DockerHub → 启动 Buildx → 提取镜像标签 → 构建并推送镜像 | 把应用打包成 Docker 镜像，打上 `latest` 和 `sha-commitId` 两个标签推送到 DockerHub，供服务器拉取 |
| `deploy` | 通过 SSH 登录服务器 → 登录 DockerHub → 拉取新镜像 → 停止旧容器 → 启动新容器 | 把 DockerHub 上的新镜像部署到云服务器，完成自动化上线 |

依赖关系：`build-and-push` 依赖 `test`，`deploy` 依赖 `build-and-push`；前一阶段失败，后面阶段不会执行。

## 三、前置准备

1. 一个 GitHub 仓库（公开或私有均可），代码推送到 `main` 分支。
2. 一个 DockerHub 账号（官网 hub.docker.com 免费注册）。
3. 一台云服务器（Ubuntu/CentOS 均可），已安装 Docker，服务器安全组放行 5000 端口和 SSH 端口。
4. 本地已安装 Git；如要本地验证，还需 Python 3.11 或 Docker Desktop。

## 四、在 GitHub 上配置 Secrets（必做）

流水线中密码、密钥等敏感信息不写进 YAML，统一存放在仓库的 Secrets 中，用 `${{ secrets.名称 }}` 引用。

### 4.1 准备 DockerHub 访问令牌

1. 登录 DockerHub，右上角头像 → **Account Settings** → **Personal Access Tokens**。
2. 点击 **New Access Token**，填写名称（如 `github-actions`），权限勾选 **read、write、delete**。
3. 点击 **Generate**，复制生成的令牌（只显示一次，离开页面后无法再查看）。

> 注意：这里填的是 Personal Access Token，不是 DockerHub 登录密码。

### 4.2 在仓库中逐个添加 Secrets

1. 打开 GitHub 仓库页面 → 顶部 **Settings** → 左侧 **Secrets and variables** → **Actions**。
2. 点击 **New repository secret**，按下表逐项添加。每填完一项点击 **Add secret**，再添加下一项。

| Secret 名称 | 填写内容 | 说明 |
|---|---|---|
| `DOCKERHUB_USERNAME` | 你的 DockerHub 用户名 | 镜像仓库命名空间 |
| `DOCKERHUB_TOKEN` | 4.1 中生成的访问令牌 | 推送镜像时的密码 |
| `SSH_HOST` | 服务器公网 IP（如 `123.45.67.89`） | 部署目标服务器 |
| `SSH_USER` | 服务器登录用户名（如 `root` 或 `ubuntu`） | SSH 登录账号 |
| `SSH_PORT` | SSH 端口（默认 `22`） | 一般填 `22` |
| `SSH_PRIVATE_KEY` | 本地 SSH 私钥文件的完整内容 | 对应公钥已写入服务器 `~/.ssh/authorized_keys` |

### 4.3 SSH 私钥获取方式（没有密钥时）

Windows 打开 PowerShell 执行：

```powershell
ssh-keygen -t ed25519 -C "github-actions"
```

一路回车（不设密码），生成两个文件：

- 公钥：`C:\Users\admin\.ssh\id_ed25519.pub`
- 私钥：`C:\Users\admin\.ssh\id_ed25519`

把公钥内容追加到服务器的 `~/.ssh/authorized_keys`；再用记事本打开私钥文件，**从 `-----BEGIN OPENSSH PRIVATE KEY-----` 到 `-----END OPENSSH PRIVATE KEY-----` 的全部内容**（含首尾两行）粘贴到 `SSH_PRIVATE_KEY` Secret 中。

## 五、把代码推送到 GitHub 触发流水线

在本目录（`ci-cd.yml` 所在目录）打开 PowerShell：

```powershell
git init
git add .
git commit -m "feat: flask ci-cd pipeline"
git branch -M main
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

推送成功后，GitHub 会自动触发 `.github/workflows/ci-cd.yml`：

1. 进入仓库顶部 **Actions** 标签页，能看到一条以提交信息命名的流水线记录。
2. 黄色圆点表示正在执行，绿色对勾表示成功，红色叉号表示失败。
3. 点击记录进入详情，可看到 `test`、`build-and-push`、`deploy` 三个 Job，逐个展开可查看每一步日志。

## 六、本地验证（可选，推送前先自检）

### 方式 A：本地 Python + pytest

```powershell
cd app
pip install -r requirements.txt
pytest -v
```

两个用例均通过后再推送代码。

### 方式 B：本地 Docker 构建运行

```powershell
docker build -t flask-ci-cd-demo .
docker run -d --name flask-demo -p 5000:5000 flask-ci-cd-demo
```

浏览器访问：

- http://localhost:5000/ ：返回服务名称、版本和消息
- http://localhost:5000/health ：返回 `{"status":"healthy",...}`

验证完成后执行 `docker rm -f flask-demo` 清理本地容器。

## 七、流水线失败时的处理

如果某个 Job 是红色叉号：

1. 在 Actions 详情页点开失败的 Job，展开红色步骤，复制完整失败日志。
2. 把日志粘贴给 AI，说明流水线阶段（测试 / 构建 / 部署），让 AI 定位报错原因并给出修复方案。
3. 修复后重新提交推送，流水线再次自动执行。

常见失败场景、日志示例与 AI 修复过程见上级目录 `③ 失败修复记录`。

## 八、部署策略对比与金丝雀配置示例

蓝绿部署、金丝雀发布的概念区别、对比表以及金丝雀发布的配置示例，见上级目录 `④ 部署策略对比说明`。
