# 拾光集市 · 校园二手交易平台

> 校园二手好物，安心担保交易 —— **付款托管 · 确认放款 · 信用护航**

一个面向高校校园的二手交易平台：买家付款进入平台托管，确认收货后才放款给卖家；全程信用记录护航，并提供站内聊天、求购专区、举报仲裁与完整的运营管理后台。

![首页](docs/screenshots/03-home.png)

## 核心特性

- **担保交易**：付款 → 平台托管 → 卖家发货 → 确认收货放款，超时自动确认 / 自动退款
- **信用体系**：交易行为累积信用分，低信用用户限制发布与响应，信用等级公开展示
- **校园身份认证**：注册强制校验 `.edu.cn` 校园邮箱域名，杜绝校外人员
- **安全治理**：敏感词过滤、举报处理、纠纷仲裁退款、操作审计日志全链路留痕
- **并发安全**：下单锁库存、双端并发付款仅一笔扣款、收藏去重等竞态全部有测试覆盖

## 功能展示

### 账号与校园认证

登录与注册。注册强制使用校园邮箱（`xxx@bit.edu.cn` 等 `.edu.cn` 域），学号 + 密码强度均有校验。

| 登录 | 注册 |
| --- | --- |
| ![登录](docs/screenshots/01-login.png) | ![注册](docs/screenshots/02-register.png) |

### 逛市场 · 找好物

首页提供分类导航（数码电子、图书教材、生活用品等 8 类）、成色与价格筛选、排序与关键词搜索；商品卡片展示价格、成色、卖家信用等级与浏览量。

![首页](docs/screenshots/03-home.png)

### 商品详情 · 担保下单

商品详情含图片轮播、成色标签、卖家信用信息，一键「立即购买（担保交易）」或「联系卖家」。

![商品详情](docs/screenshots/04-product-detail.png)

### 发布闲置

标题 / 价格 / 成色 / 分类 / 描述表单校验完善，支持最多 9 张图片上传。

![发布商品](docs/screenshots/05-publish.png)

### 求购专区

买家发布需求（预算区间 + 分类），卖家响应报价；求购单支持过期自动关闭。

![求购专区](docs/screenshots/06-wtb.png)

### 站内聊天

买卖双方围绕商品的即时会话，左侧会话列表带未读提醒，交易前充分沟通。

![聊天](docs/screenshots/07-chat.png)

### 收藏与订单

我的收藏一键管理；订单列表区分「我买到的 / 我卖出的」，状态标签覆盖待付款、待发货、待收货、纠纷中、已完成、已取消等全生命周期，支持状态筛选。

| 我的收藏 | 我的订单 |
| --- | --- |
| ![收藏](docs/screenshots/08-favorites.png) | ![订单列表](docs/screenshots/09-orders.png) |

订单详情可视化展示交易进度时间线（下单 → 托管 → 发货 → 放款）、双方互评与资金流向，纠纷订单可申请仲裁。

![订单详情](docs/screenshots/10-order-detail.png)

### 个人中心 · 信用 · 钱包

个人中心管理头像与资料；信用页展示信用分与每一条变动记录；钱包支持充值、提现与完整资金流水。

| 个人中心 | 信用记录 | 钱包 |
| --- | --- | --- |
| ![个人中心](docs/screenshots/11-profile.png) | ![信用](docs/screenshots/12-credit.png) | ![钱包](docs/screenshots/13-wallet.png) |

### 运营管理后台

管理员专属：运营仪表盘实时展示用户 / 商品 / 订单 / 托管资金 / 待办指标；用户封禁（token 即时失效）、强制下架、举报处理、纠纷仲裁退款（资金 / 信用 / 通知联动）、操作审计全链路可查。

![管理仪表盘](docs/screenshots/14-admin-dashboard.png)

| 用户管理 | 商品治理 |
| --- | --- |
| ![用户管理](docs/screenshots/15-admin-users.png) | ![商品治理](docs/screenshots/16-admin-products.png) |

| 举报处理 | 纠纷仲裁 | 审计日志 |
| --- | --- | --- |
| ![举报处理](docs/screenshots/17-admin-reports.png) | ![纠纷仲裁](docs/screenshots/18-admin-disputes.png) | ![审计日志](docs/screenshots/19-admin-audit-logs.png) |

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Vue3 + Element Plus + Pinia + Vue Router + Vite |
| 后端 | Python / Flask + SQLAlchemy + SQLite，JWT 鉴权 |
| 测试 | pytest 单元测试 + smoke / admin_e2e / concurrency / performance 验证脚本 |

## 快速开始（功能检查三步）

> 前置要求：[uv](https://docs.astral.sh/uv/)、Node.js ≥ 18、npm

```bat
:: 1. 安装依赖
uv sync
cd frontend && npm install && cd ..

:: 2. 重建演示数据（11 用户 / 26 商品 / 13 订单，含商品图与头像）
uv run python seed_data.py

:: 3. 一键启动前后端并自动打开浏览器
start_shiguang.bat
```

启动后访问 http://localhost:5173

## 演示账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 管理员 | `00000001` | `admin12345` |
| 普通用户 | `2023010101` | `shiguang123` |

## 运行测试

```bat
uv run pytest                     :: 单元测试（75 用例）
uv run python smoke_test.py       :: 冒烟测试（注意：直接读写根目录数据库）
uv run python admin_e2e_test.py   :: 管理后台端到端（自动隔离临时库）
uv run python concurrency_test.py :: 并发竞态验证（自动隔离临时库）
```

## 目录结构

```
backend/       Flask 后端（api / models / services / middleware / tasks / utils）
frontend/      Vue3 前端（views / components / stores / api / router）
tests/         pytest 单元测试
docs/          功能截图
seed_data.py   一键重置 + 演示数据生成
```

## 更多文档

详细的部署说明、配置项、验收记录见 [DELIVERY.md](DELIVERY.md)。