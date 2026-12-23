# FixOps 设备维修工单管理系统

FixOps 是一个面向设备运维场景的工单闭环系统。后端采用 FastAPI + 异步 SQLAlchemy + MySQL，前端采用 Vue 3 + Element Plus。当前版本完成了用户认证、设备台账、维修工单、角色权限与操作审计，前后端可以直接启动联调。

## 已实现功能

- 用户认证：注册、登录、JWT 鉴权、当前用户查询、禁用账号拦截。
- 用户权限：`ADMIN` 管理员、`REPAIR` 维修工程师、`USER` 报修用户；管理员可调整角色和启用状态，系统阻止管理员自锁。
- 设备管理：新增、列表与分页、状态/关键字筛选、详情、修改、删除；重复编号与工单引用冲突返回 409。
- 维修工单：创建、列表与多条件筛选、详情、修改、分配、开始处理、完成、显式状态流转。
- 状态闭环：`PENDING → ASSIGNED → PROCESSING → COMPLETED`，非法跳转返回 409。
- 数据一致性：工单写入与时间线日志、操作日志处于同一事务；报修、开始维修、完成时联动设备状态；完成时根据同设备其他未完成工单重新计算设备状态。
- 权限隔离：管理员查看全部工单，报修用户只查看本人工单，维修工程师只查看分配给自己的工单；只有管理员可分配，只有被分配的维修人员可开始和完成。
- 过程追溯：每条工单包含独立的 `work_order_logs` 时间线和统一 `operation_logs` 审计记录。
- 前端页面：登录/注册、设备台账、工单列表与报修、工单详情与处理、操作时间线、用户角色管理，支持响应式布局。

## 项目结构

```text
fixops/
├─ backend/
│  ├─ app/
│  │  ├─ api/          # FastAPI 路由与鉴权依赖
│  │  ├─ core/         # 配置、异步数据库、JWT
│  │  ├─ models/       # SQLAlchemy ORM
│  │  ├─ schemas/      # Pydantic 输入输出校验
│  │  └─ services/     # 业务规则与事务
│  ├─ scripts/bootstrap_admin.py
│  ├─ tests/           # pytest 自动化测试
│  ├─ main.py
│  ├─ requirements.txt
│  └─ requirements-dev.txt
├─ database/
│  ├─ schema.sql       # 从验证数据库导出的完整结构，不含业务数据
│  └─ migrations/001_work_order_module.sql
├─ frontend/
│  ├─ src/api/         # Axios 请求层
│  ├─ src/layouts/     # 主布局
│  ├─ src/router/      # 路由与权限守卫
│  ├─ src/stores/      # 登录会话
│  └─ src/views/       # 登录、设备、工单、详情、用户页面
├─ .env.example
└─ README.md
```

## 环境要求

- Python 3.10+
- MySQL 8.0+（需要 `CHECK` 约束）
- Node.js 20+ 与 npm

## 数据库初始化与升级

1. 复制环境变量模板并填写实际数据库连接与随机 `SECRET_KEY`：

   ```powershell
   Copy-Item .env.example .env
   ```

2. 新数据库可执行完整结构：

   ```powershell
   mysql -u root -p < database\schema.sql
   ```

3. 已有 M1/M2 数据库只需应用 M3 增量结构：

   ```powershell
   mysql -u root -p fixops < database\migrations\001_work_order_module.sql
   ```

当前工作区的数据库已经包含工单、日志表及约束，无需再次建表。`schema.sql` 由实际数据库 `SHOW CREATE TABLE` 导出，因此与 ORM 和接口字段一致。数据库新增或变更结构时，应继续在 `database/migrations/` 增加顺序脚本，不应改写已发布迁移。

## 启动后端

在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

- API：<http://127.0.0.1:8000/api>
- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

首次使用需要创建管理员。脚本通过终端安全读取密码，不接受命令行明文密码：

```powershell
Set-Location backend
..\.venv\Scripts\python.exe scripts\bootstrap_admin.py --username admin --real-name 系统管理员
```

管理员登录后可在“用户与权限”页面将已注册账号调整为 `REPAIR` 或 `ADMIN`。

## 启动前端

另开终端：

```powershell
Set-Location frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>。Vite 开发服务器会把 `/api` 代理到 `http://127.0.0.1:8000`。生产构建使用 `npm run build`，产物位于 `frontend/dist/`。

## 权限与业务规则

| 操作 | ADMIN | REPAIR | USER |
| --- | --- | --- | --- |
| 查看工单 | 全部 | 分配给本人 | 本人报修 |
| 创建工单 | 允许 | 允许 | 允许 |
| 修改基础信息 | 未完成工单 | 不允许 | 本人且待分配 |
| 分配维修人员 | 允许 | 不允许 | 不允许 |
| 开始/完成处理 | 仅本人被分配时 | 本人被分配时 | 不允许 |
| 管理用户角色/状态 | 允许 | 不允许 | 不允许 |

工单创建后为 `PENDING`。管理员只能分配给启用状态且角色为 `REPAIR` 或 `ADMIN` 的用户。开始处理后设备进入 `MAINTENANCE`，完成工单后若同设备仍有处理中工单则保持维修保养，否则有未完成工单为 `FAULT`，全部完成为 `NORMAL`。停用设备不能报修。

## API 一览

- `POST /api/users/register`、`POST /api/users/login`、`GET /api/users/me`
- `GET /api/users/`、`PATCH /api/users/{id}`（管理员）
- `GET|POST /api/devices/`、`GET|PUT|DELETE /api/devices/{id}`
- `GET|POST /api/work-orders/`、`GET|PATCH /api/work-orders/{id}`
- `POST /api/work-orders/{id}/assign|process|complete|transition`
- `GET /api/work-orders/{id}/logs`、`GET /api/work-orders/assignees`

工单列表返回 `{ items, total, skip, limit }`，其余单资源接口返回对应资源对象；删除接口返回 `{ success, message }`。输入校验失败统一为 FastAPI 422，业务冲突为 409，身份失效为 401，权限不足为 403。

## 自动化验证

后端在 `backend/` 目录执行：

```powershell
..\.venv\Scripts\python.exe -m pytest -q
```

当前结果：**73 passed**。测试覆盖认证、密码安全、用户 Schema/服务、管理员权限、设备 Service/API、工单 Schema/Service/API、状态流转、角色隔离、事务回滚、日志与设备状态联动。完整流转还已通过真实 MySQL 临时数据验证，数据随后清理。

前端在 `frontend/` 目录执行：

```powershell
npm run build
```

当前构建成功。构建时仅有 Element Plus 主包体积提示，不影响产物生成与运行。

## 当前边界

数据库里存在 `documents`、`knowledge_chunks`、`ai_diagnoses` 三张后续规划表，但当前代码尚未实现文档知识库、AI 故障诊断及对应前端页面；这不影响 M1-M3 功能。消息通知、附件上传、工单导出和取消/重开流程也不在当前版本范围内。
