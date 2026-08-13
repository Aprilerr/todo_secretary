# 🤖 Todo Secretary (AI 秘书待办与主动提醒插件)

<p align="center">
  <img src="assets/logo.png" width="120" height="120" alt="Todo Secretary Logo">
</p>

<p align="center">
  <b>基于 LangBot v4.10.6 框架打造的企业级 AI 秘书待办事项与定时主动推送插件</b>
</p>

<p align="center">
  <a href="#-核心特性-key-features">核心特性</a> •
  <a href="#-架构设计-architecture">架构设计</a> •
  <a href="#-快速开始-getting-started">快速开始</a> •
  <a href="#-配置指南-configuration">配置指南</a> •
  <a href="#-常见问题与死穴排查-troubleshooting">常见问题与排查</a>
</p>

---

## 🌟 核心特性 (Key Features)

- 🧠 **LLM NLU 智能意图驱动 (Function Calling)**
  - 告别死板正则！由大模型深度理解用户自然语言，自动识别 `查看`、`添加`、`ID/关键字精确删除`、`标记完成` 及 `相对/绝对时间推算`。
  
- 🗄️ **企业级 MySQL 8.0 独立持久化 & 双模平滑降级 (Dual-Mode Fallback)**
  - 支持直连外部 MySQL 8.0 数据库，彻底保障插件版本升级、重新上传或 Docker 容器销毁时**数据 100% 绝对安全不丢失**；
  - 内置智能降级适配器：未检测到外部 MySQL 时，平滑回退至轻量 SQLite (`todo_secretary.db`) 兜底。

- ⚡ **工业级 DB Polling 到期主动推送引擎 (Failproof Reminder)**
  - 彻底攻克传统插件 Worker 协程销毁导致内存定时器失效的通病！
  - 在常驻进程 (`EventListener`) 中挂载轻量级 3 秒数据库轮询引擎，到点 100% 稳如磐石地向用户手机 QQ / 通道主动弹窗推送。

- 🔒 **1:1 动态单用户 Session 隔离 (Multi-Tenant Data Safety)**
  - 动态提取用户唯一标识 (如 QQ OpenID)，严格执行 `WHERE user_id = ?` 查询隔离，保障多租户数据隐私安全。

- 🛡️ **QQ 官方 API 格式防风控清洗 (400 Bad Request Hardening)**
  - 内置纯净文本清洗过滤器，严禁大模型输出 `**` 加粗及 `>` 引用块，防止触发腾讯 QQ 官方 API 接口 `HTTP 400 Bad Request` 拒收拦截。

---

## 🏗️ 架构设计 (Architecture)

```text
                        ┌─────────────────────────────────────┐
                        │      用户消息 (QQ / 微信 / Web)      │
                        └──────────────────┬──────────────────┘
                                           │
                                           ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           LangBot v4.10.6 流水线                                │
│                                                                                 │
│  ┌─────────────────────────┐                ┌────────────────────────────────┐  │
│  │   TodoEventListener     │                │       TodoToolComponent        │  │
│  │  (常驻消息路由与捕获)   │                │   (LLM Function Calling 工具)  │  │
│  └───────────┬─────────────┘                └───────────────┬────────────────┘  │
└──────────────┼──────────────────────────────────────────────┼───────────────────┘
               │                                              │
               │  ┌────────────────────────────────────────┐  │
               └─►│ Failproof DB Polling Reminder Engine   │◄─┘
                  │  (每 3 秒主动扫描提醒，触发 send_message)│
                  └────────────────────┬───────────────────┘
                                       │
                                       ▼
                  ┌─────────────────────────────────────────┐
                  │ 独立 MySQL 8.0 / SQLite 双模数据库适配器│
                  └─────────────────────────────────────────┘
```

---

## 🚀 快速开始 (Getting Started)

### 1. 离线扩展包安装 (打包 `.lbpkg`)

推荐使用打包出的 `.lbpkg` 文件安装：

1. 根目录下打包生成 `todo_secretary.lbpkg`（使用标准 Zip 算法压缩）；
2. 登录 **LangBot 网页控制台** (`http://localhost:25380`)；
3. 点击 **扩展** ➔ **添加扩展** ➔ **+ 手动添加**；
4. 选择 `todo_secretary.lbpkg` 完成上传与触发安装。

### 2. 数据库配置 (Enterprise MySQL 8.0)

启动与 LangBot 容器共享网络 (`docker_langbot_network`) 的 MySQL 8.0 容器：

```bash
docker run -d \
  --name langbot_mysql \
  --network docker_langbot_network \
  --restart always \
  -e MYSQL_ROOT_PASSWORD=root \
  -e MYSQL_DATABASE=langbot_todo \
  -p 13306:3306 \
  mysql:8.0 \
  --default-authentication-plugin=mysql_native_password
```

插件启动时将自动识别网络中的 `langbot_mysql:3306` 并完成建表初始化。

---

## ⚙️ 环境变量配置 (Environment Variables)

插件支持通过环境变量调整数据库连接参数：

| 环境变量 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `MYSQL_HOST` | `langbot_mysql` | MySQL 容器/主机地址 |
| `MYSQL_PORT` | `3306` | MySQL 内部服务端口 |
| `MYSQL_USER` | `root` | 数据库用户名 |
| `MYSQL_PASSWORD` | `root` | 数据库密码 |
| `MYSQL_DATABASE` | `langbot_todo` | 待办数据库名称 |

---

## 📋 常见命令与使用示例

### 💬 自然语言对话示例：

- **查看待办**：`我现在待办事情还有哪些？`
- **新增待办**：`帮我记一下：下午3点开前端架构会`
- **定时提醒**：`10分钟后提醒我练琴`
- **ID删除**：`删掉第 11 和第 13 项待办`
- **标记完成**：`完成第 15 项`

---

## 📄 开源协议 (License)

[MIT License](LICENSE) © 2026 Aprilerr
