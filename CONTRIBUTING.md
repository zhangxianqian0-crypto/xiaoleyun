# 参与小乐云

欢迎提交可复现的问题、小范围修复和使用指南改进。请遵循[行为准则](CODE_OF_CONDUCT.md)，安全问题请[私密反馈](SECURITY.md)。

1. 先搜索已有 Issue。较大的功能建议请说明用户要完成的工作和期望结果。
2. 按[部署文档](docs/SETUP.md)准备 Python 3.12、Node.js 22 和 Chrome。在自己的分支修改源文件，避免直接编辑构建产物。
3. 使用虚构数据补充回归用例。涉及身份、单据和导出时，说明数据会发送到哪里。
4. 在仓库根目录执行以下检查。文档链接检查以已跟踪文件为准，新文件请先加入 Git。

```bash
python build_cloud.py
npm ci --ignore-scripts
python scripts/validate.py
python -m unittest discover
npm test
```

提交拉取请求时写清改动动机、验证结果和仍有的限制。界面变更请附脱敏截图。请勿附带生产服务密钥、员工数据、模型聊天记录或客户报告。
