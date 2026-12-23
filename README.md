# 小乐云工作台

小乐云把制度查询、申请准备、单据查看和报告撰写放在同一个工作台里。用户可以直接提问，也可以从智能应用进入具体业务。

![小乐云工作台首页](preview.png)

## 功能

- 对话中查询制度、核对材料、逐步填写申请，支持恢复历史任务和设置提醒。
- 处理出差、报销、请假、用印、报价和优惠券申请。确认后保存在当前浏览器，**不会写入 OA**。
- 登录后可通过只读接口查看本人的 OA 单据。资料检索按生效日期过滤，避免将归档条款用于申请。
- 按月汇总报销金额并导出 PPTX。检测记录支持计算误差、生成初稿和打印为 PDF，初稿不可用于正式签发。

## 运行

使用 Python 3.12。在仓库根目录执行以下命令。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build_cloud.py
python -m flask --app vercel.api.index:app run
```

打开 [本地工作台](http://127.0.0.1:5000/#chat)。修改源文件后重新构建并重启服务。也可以单独打开 [检测报告工作台](lab.html) 查看本地录入和计算功能。

## 服务配置

仓库不包含线上账号、内部地址、数据库或密钥。未配置服务时，可以浏览界面、使用本地报告功能。在线问答、制度检索和员工单据需要独立配置服务与授权。截图展示了已连接的访客界面。

| 服务端变量 | 用途 |
| --- | --- |
| YF_AUTH_HASH | 管理员高强度随机口令的 SHA-256 十六进制摘要，同时用于派生会话密钥，必须保密 |
| YF_STAFF_ACCOUNTS | 工号到员工资料的 JSON 映射，每项含 name 和 key，仅在服务端设置 |
| YUNFAN_OA_URL、YUNFAN_OA_KEY | 只读 OA 接口和主账号凭据 |
| YF_EMPLOYEE_BINDING | 主账号的 number、name 和密钥摘要 digest，按需配置 |
| YUNFAN_KB_URL、YUNFAN_KB_KEY | 知识库接口及只读凭据 |
| AIHUBMIX_API_KEY | 在线模型服务密钥 |
| YF_PUBLIC_ORIGIN | 可选的桌面登录回调校验地址，未设置时关闭该入口 |

请使用 HTTPS 服务，并在部署平台的环境变量中设置凭据。公开源码中的 example.invalid 地址仅作占位，不连接原工作台的专用服务。不要把员工资料、服务密钥或本地配置提交到仓库。在线对话会将消息及相关草稿内容发送给模型服务，请勿输入敏感资料。

## 测试

构建后运行以下命令。浏览器测试需要 Node.js 和已安装的 Google Chrome，使用本地替代服务，不访问生产账号。

```bash
python -m unittest discover
npm install
npm test
```

## 项目结构

- workspace.html、workspace.css、workspace.js 和 base.css 构成工作台界面。
- conversation.js 和 identity.js 管理对话、申请及账号状态。
- knowledge_qa.py、business.py 和 web_agent.py 负责制度匹配、业务校验与工具调用。
- workspace_api.part 和 office_read.py 提供服务接口与只读数据访问。
- lab.html 和 lab-chat.js 负责报告编辑器及其对话入口。
- build_cloud.py 将前端资源嵌入 Flask 服务。部署到 Vercel 时，在干净目录中仅放入构建后的 vercel/api/index.py、vercel/requirements.txt 与 vercel/vercel.json。
