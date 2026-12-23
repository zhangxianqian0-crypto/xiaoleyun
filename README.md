<div align="center">

<img src="logo.svg" width="72" alt="小乐云标志">

# 小乐云

从查询制度、填写申请到导出报告，在一个对话窗口里完成日常办公。

[![CI](https://github.com/zhangxianqian0-crypto/xiaoleyun/actions/workflows/ci.yml/badge.svg)](https://github.com/zhangxianqian0-crypto/xiaoleyun/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-4b56d2)
![Flask](https://img.shields.io/badge/Flask-3.1-27796e)

**[在线体验](https://yunfan-review-v3.vercel.app/#chat)　·　[直接体验报告编辑器](https://yunfan-review-v3.vercel.app/#lab-demo)　·　[使用指南](docs/GUIDE.md)　·　[部署文档](docs/SETUP.md)**

</div>

![小乐云首页，左侧为任务导航，中间为常用申请、快捷入口和对话框](preview.png)

## 先试这三件事

| 想做什么 | 输入或点击 | 可以看到什么 |
| --- | --- | --- |
| 查制度 | “我想申请事假，怎么操作？” | 办理步骤、提前申请时间和制度出处 |
| 准备申请 | “帮我办理出差申请” | 助手询问缺少的行程信息，填完后可核对草稿 |
| 写检测报告 | 智能应用 → 智能报告撰写 | 选择设备、修改读数、计算误差、导出 PDF |

访客体验请使用虚构资料。**确认保存只会在当前浏览器生成本地单据，不会向 OA 提交申请。**

## 六个工作区

| 工作区 | 可以做什么 |
| --- | --- |
| [对话](https://yunfan-review-v3.vercel.app/#chat) | 查询制度、继续最近的任务、设置提醒 |
| [智能应用](https://yunfan-review-v3.vercel.app/#apps) | 准备出差、报销、请假、用印、报价和优惠券申请，分析费用，制作简报和报告 |
| [我的单据](https://yunfan-review-v3.vercel.app/#forms) | 查看或撤回本地申请，登录后查看本人的只读 OA 记录 |
| [资料库](https://yunfan-review-v3.vercel.app/#kb) | 搜索制度标题和正文，区分现行与归档资料 |
| [技能](https://yunfan-review-v3.vercel.app/#skills) | 从常用任务进入对应功能 |
| [连接器](https://yunfan-review-v3.vercel.app/#connections) | 检查模型、知识库和 OA 服务的连接状态 |

![智能应用入口](docs/assets/apps.png)

## 在线体验与本地运行

| 使用方式 | 需要准备 | 适合场景 |
| --- | --- | --- |
| 在线工作台 | 浏览器 | 用访客身份体验对话和申请流程 |
| 独立报告编辑器 | 下载项目，用浏览器打开 lab.html | 无需登录或配置模型，使用 3 类设备的 12 份样例 |
| 自行部署 | Python 3.12 和独立的服务配置 | 对接自己的模型、知识库和只读 OA 接口 |

以下命令可在 macOS 或 Linux 启动本地工作台。默认不包含线上凭据，联网功能需要[另行配置](docs/SETUP.md)。

```bash
git clone https://github.com/zhangxianqian0-crypto/xiaoleyun.git
cd xiaoleyun
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build_cloud.py
python -m flask --app vercel.api.index:app run
```

打开 [本地首页](http://127.0.0.1:5000/#chat)。想了解数据如何流转，可查看[业务流程图](docs/FLOWS.md)和[隐私说明](PRIVACY.md)。

## 项目文档

[使用指南](docs/GUIDE.md) · [运行与部署](docs/SETUP.md) · [路线图](docs/ROADMAP.md) · [更新记录](CHANGELOG.md)

[参与贡献](CONTRIBUTING.md) · [行为准则](CODE_OF_CONDUCT.md) · [安全反馈](SECURITY.md) · [第三方声明](THIRD_PARTY_NOTICES.md)

本仓库暂未指定项目许可证。第三方组件遵循各自的许可条款。
