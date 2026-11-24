# 拾光集市 · 校园二手交易平台

校园二手好物，安心担保交易。付款托管 · 确认放款 · 信用护航。

## 技术栈

- **后端**：Python / Flask + SQLAlchemy + SQLite（JWT 鉴权，担保交易 + 信用体系）
- **前端**：Vue3 + Element Plus + Pinia + Vite
- **测试**：pytest 单元测试 + smoke / admin_e2e / concurrency / performance 验证脚本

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

## 功能截图

`docs/screenshots/` 目录含 19 张核心功能页面截图（登录注册、首页、商品详情、发布、求购、聊天、收藏、订单与时间线、信用、钱包、管理后台六大模块），无需运行即可预览系统全貌。

## 运行测试

```bat
uv run pytest                  :: 单元测试（75 用例）
uv run python smoke_test.py    :: 冒烟测试（注意：直接读写根目录数据库）
uv run python admin_e2e_test.py    :: 管理后台端到端（自动隔离临时库）
uv run python concurrency_test.py :: 并发竞态验证（自动隔离临时库）
```

## 更多文档

详细的部署说明、配置项、验收记录见 [DELIVERY.md](DELIVERY.md)。