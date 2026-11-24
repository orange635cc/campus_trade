# 拾光集市 · 校园二手交易平台 交付说明

版本：1.0.0
交付日期：2026-11-19

## 1. 交付范围

| 层 | 技术栈 | 目录 |
| --- | --- | --- |
| 后端 | Flask + SQLAlchemy + SQLite + JWT + APScheduler | `backend/`、`app.py` |
| 前端 | Vue 3 + Vite + Element Plus + Pinia + Vue Router | `frontend/` |
| 规格 | 需求 / 设计 / 任务 | `.codeartsdoer/specs/shiguang_market/` |

已完成 spec 第 5 章 8 大业务模块与第 4 章 DFX 约束；测试与验证脚本随仓库交付。

## 2. 环境要求

- Windows 10/11（其他平台同样可运行）
- Python ≥ 3.11（当前验证版本 3.11.9）
- [uv](https://docs.astral.sh/uv/)（推荐）或 pip
- Node.js ≥ 18（当前验证版本 24.19.0）、npm

## 3. 快速启动

### 3.1 一键启动（Windows）

双击项目根目录的 `start_shiguang.bat`，脚本会自动：

1. 启动后端 `uv run python app.py`（5000 端口）
2. 启动前端 `npm run dev`（5173 端口）
3. 打开 `http://localhost:5173`

### 3.2 手动启动

```bat
:: 终端 1：后端
cd /d <项目根目录>
uv run python app.py

:: 终端 2：前端
cd /d <项目根目录>\frontend
npm install
npm run dev
```

访问 `http://localhost:5173`。Vite 已将 `/api` 与 `/uploads` 代理至 `http://localhost:5000`。

### 3.3 预置账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 管理员 | `00000001` | `admin12345` |

管理员账号在后端首次启动时自动创建，可用环境变量 `ADMIN_SEED_STUDENT_ID` / `ADMIN_SEED_PASSWORD` 覆盖。

### 3.4 演示数据（可选）

```bat
uv run python seed_data.py
```

该命令会向当前 `SQLITE_PATH` 指向的数据库写入演示用户、商品、订单等数据。默认会写入根目录 `shiguang.db`，执行前请确认。

## 4. 配置项

全部通过环境变量覆盖，默认值见 `backend/config.py`：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SQLITE_PATH` | `<项目根>/shiguang.db` | SQLite 文件路径 |
| `UPLOAD_DIR` | `<项目根>/uploads` | 图片上传目录 |
| `SECRET_KEY` | 内置默认值 | JWT 签名密钥，**生产必须覆盖为 ≥32 字节随机值** |
| `JWT_EXPIRES_HOURS` | `2` | 登录令牌有效期 |
| `PAYMENT_TIMEOUT_HOURS` | `24` | 付款超时小时数 |
| `AUTO_CONFIRM_DAYS` | `7` | 发货后自动确认天数 |
| `WTB_EXPIRE_DAYS` | `30` | 求购有效期 |
| `MAX_FAVORITES` | `200` | 单用户收藏上限 |

## 5. 验证与测试

所有脚本均使用临时数据库与临时上传目录，不会改动 `shiguang.db`（`seed_data.py` 除外）。

| 命令 | 覆盖范围 | 本次结果 |
| --- | --- | --- |
| `uv run pytest -q` | 订单状态机、钱包账本、信用边界、登录锁定、商品条件下单 | 15 passed |
| `uv run python concurrency_test.py` | 并发下单、并发付款、并发确认、并发收藏、求购竞态、付款 vs 超时扫描 | 31 passed |
| `uv run python performance_test.py` | 商品列表、详情、消息送达、首屏资源（需先 `npm run build`） | 4 passed |
| `uv run python admin_e2e_test.py` | 管理员登录、仪表盘、封禁、下架、举报、仲裁退款、审计 | 43 passed |
| `uv run python delete_test.py` | 用户侧软删除、通知清理、越权删除拒绝 | 28 passed |
| `uv run python smoke_test.py` | 全链路冒烟（注册→商品→交易→聊天→收藏→求购→管理） | 46 passed |

`smoke_test.py` 无内置隔离，必须显式指定临时路径：

```bat
set SQLITE_PATH=%TEMP%\sg_smoke.db
set UPLOAD_DIR=%TEMP%\sg_uploads
uv run python smoke_test.py
```

本机实测性能（100 商品 / 1000 消息，回环环境，仅供参考）：

| 指标 | 要求 | 实测 |
| --- | --- | --- |
| 商品列表 p95 | ≤ 500ms | 5.3ms |
| 商品详情 p95 | ≤ 500ms | 2.3ms |
| 消息送达（1.5s 轮询 + 拉取 p95） | ≤ 2000ms | 1506.8ms |
| 首屏资源加载 + 列表接口 p95 | ≤ 3000ms | 288.2ms |

## 6. spec 第 5 章验收对照

| 模块 | 关键验收点 | 验证手段 | 结果 |
| --- | --- | --- | --- |
| 5.1 用户系统 | 注册校验、登录锁定、JWT 鉴权、资料修改、注销 | pytest、smoke | 通过 |
| 5.2 商品系统 | 发布、分页筛选、详情、编辑、下架、图片、重复下单拒绝 | smoke、pytest、concurrency | 通过 |
| 5.3 聊天系统 | 会话创建、消息拉取、未读、软隐藏 | smoke、performance | 通过 |
| 5.4 收藏系统 | 收藏/取消、上限、并发唯一、售出商品拒绝 | smoke、concurrency | 通过 |
| 5.5 担保交易 | 状态机、托管付款、发货、确认放款、退款、纠纷、仲裁 | pytest、concurrency、admin E2E | 通过 |
| 5.6 信用体系 | 加分/减分、0–100 截断、责任方 −5、逐笔流水 | pytest、admin E2E | 通过 |
| 5.7 求购专区 | 发布、响应、采纳、关闭、自动过期与采纳竞态 | smoke、concurrency | 通过 |
| 5.8 管理后台 | 仪表盘、封禁/解封、强制下架、举报、仲裁、审计留痕 | admin E2E | 通过 |
| 4.1 性能 | 列表/详情/消息/首屏四项指标 | performance | 通过 |
| 4.3 安全性 | 鉴权、越权拒绝、密码哈希、审计留痕 | smoke、pytest、admin E2E | 通过 |

UI 红线（spec 4.6）与响应式布局需人工目视核对，见第 7 节。

## 7. 已知问题与限制

1. **UI 红线待人工核对（任务 21.5 未完成）**：渐变背景、卡片层次阴影、收入绿/支出红语义色、八分类图标、200–400ms 过渡、关键操作二次确认、Chrome/Edge 与 <768px 移动端布局，需在浏览器逐页目视确认。
2. **首屏指标口径**：脚本测量的是静态资源 HTTP 加载与首屏接口耗时之和，不含浏览器解析、样式计算与 Vue 挂载；真实可交互时间请用 DevTools Performance 复核。
3. **前端包体偏大**：入口 JS 约 1.29MB（gzip 417KB），Element Plus 为全量引入，弱网下首屏可能超过 3s。建议后续按需引入组件并配置 `manualChunks`。
4. **消息为轮询模型**：活跃会话每 1.5s 拉取一次增量消息（已为 2s 指标留出余量），页面隐藏时暂停；不是 WebSocket 实时推送。
5. **SQLite 单写限制**：已启用 WAL 与 `busy_timeout=5000`，但 DFX 4.1-4 的「≥500 并发在线 / ≥50 QPS」未做压测；生产建议迁移 PostgreSQL。
6. **默认密钥长度**：内置 `SECRET_KEY` 为 31 字节，低于 RFC 7518 建议的 32 字节（PyJWT 会告警）；生产环境必须通过环境变量替换。
7. **弃用警告**：`datetime.utcnow()` 在 Python 3.12+ 被弃用，当前产生 54 条 pytest 警告，不影响运行，后续统一迁移至 `datetime.now(UTC)`。
8. **部分状态转移未原子化**：`pay`、`confirm`、超时取消已改为条件 UPDATE，保证并发下资金幂等；`ship`、`cancel`、退款响应等仍为内存状态校验，极端并发下可能重复发送通知，但不会重复划转资金。
9. **本地文件存储**：商品图片保存在本地 `uploads/`，未接入对象存储或 CDN。
10. **通知渠道**：仅站内通知，未接入邮件/短信（spec 允许降级）。

## 8. 本次收尾修复记录

| 文件 | 问题 | 修复 |
| --- | --- | --- |
| `backend/services/order_service.py` | 余额充足时双端并发付款会重复扣款；双端/自动确认会重复放款 | `pay`、`confirm` 改为条件 UPDATE 原子状态转移，失败回滚 |
| `backend/tasks/timeout_scanner.py` | 付款与超时扫描竞态可能「已扣款却被取消」 | 取消动作改为 `WHERE status='pending_payment'` 条件更新，未抢到则跳过 |
| `backend/services/favorite_service.py` | 并发收藏触发唯一约束异常，第二个请求返回 500 | 捕获 `IntegrityError` 并回滚，返回已存在记录 |
| `backend/services/admin_service.py` | 仲裁前「托管金额 == 订单金额」校验恒为真 | 改为按订单 `escrow_out` 流水汇总实际托管金额，不一致时中止并写入 `ARBITRATION_ABNORMAL` 审计 |
| `frontend/src/stores/chat.js` | 消息轮询 2s，叠加接口耗时后可能超出 2s 指标 | 轮询间隔收紧至 1.5s |