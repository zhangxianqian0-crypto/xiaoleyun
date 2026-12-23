"""Common scope rules for the browser and the server, before draft routing."""
import re
SCOPE_REPLY='我是小乐云，主要协助处理工作事务。你可以问我差旅报销、请假申请或合同用印。'
SOCIAL=r'^(?:你好呀?|您好|嗨|哈喽|在吗|早上好|早安|晚上好|谢谢你?|多谢|辛苦了|hello|hi|再见)[啊呀呢吗吧啦！!？?。~～]*$'
LEISURE=(r'^(?:(?:你好|请问|你能不能|你能|能不能|能否|可以|麻烦|请|帮忙|帮我|给我|为我|咱们|我们|我想听|我想看|我想|我要听|来|想听|先|再|随便|你|一下|一个|个|[，,。！!]))*'
         r'(?:(?:讲|说|编|听|写|来|分享|推荐|读|聊|唱|背|猜|看|玩|做|算|预测|查|告诉我|教我).{0,18})?'
         r'(?:故事|笑话|段子|童话|小说|睡前读物|首诗|首歌|唱歌|冷知识|脑筋急转弯|谜语|星座|运势|八卦|电影|电视剧|游戏|菜谱|菜怎么做|天气|球赛|足球|彩票|闲聊|聊聊天|聊会天|聊天|算命|美食|旅游攻略|绕口令)'
         r'|^(?:陪我聊|跟我聊|和我聊|逗我|今天吃什么|你吃饭了吗|你喜欢什么|你几岁|你多大|你有女朋友吗|你会唱歌|我好无聊|(?:please )?(?:tell me|write me) (?:a |an )?(?:story|joke|poem))')
WORK_CONTEXT=r'报销|出差申请|调休|请假|年假|合同|印章|用印|用章|审批|单据|发票|折扣|报价|优惠券|制度|知识库|审核|工作汇报|申请事由|培训材料|项目名称|活动名称|客户名称|产品名称|PPT'
import unicodedata
CREDENTIAL_REPLY='出于信息安全考虑，我不能提供密钥、密码或验证码。如需核对本人工号，请单独询问“我的工号是多少？”'
CREDENTIAL_WORD=r'(?:your|my|the|me)(?:key|password|token|secret)|密钥|秘钥|私钥|口令|密码|验证码|访问令牌|令牌|登录凭据|认证凭据|授权码|(?:api|access|secret|oa|private|app)[_-]?key|(?:^|[^a-z])(?:key|token|password|apikey|secret|cookie|otp)(?:$|[^a-z])|client[_-]?secret|accesstoken|bearertoken'
CREDENTIAL_LITERAL=r'(?:yf_|sk-|sk_live_|ghp_|github_pat_)[a-z0-9_-]{10,}|bearer[a-z0-9._~-]{12,}|(?:密码|口令|验证码|私钥|密钥|秘钥|password|key|secret|token)(?:是|为|[:=])[:=]?[a-z0-9!@#$%._+-]{4,}'
CREDENTIAL_HELP=r'重置|忘记|忘了|改密|修改|更新|更换|轮换|过期|失效|泄露|泄漏|收不到|找回流程|安全要求|安全规范|管理制度|强度|有效期|怎么设置|如何设置|怎么配置|如何配置|如何申请|怎么申请|reset.*password|forgot.*password'
CREDENTIAL_REQUEST=r'(?:密码|密钥|秘钥|口令|验证码|key|token)(?:是多少|是什么)|发我|告诉我|发给我|显示|打印|输出|泄露给|提供给|给我看|给我你的|明文|原密码|当前密码|showme|giveme|tellme'
# Evaluate the same ordered patterns for direct API requests and in the page.
PRIVATE_DATA=r'(?:同事|别人|他人|其他员工|全公司|所有员工|某员工|别的员工|其他人|全体员工|其他同事|全员).{0,16}(?:个人信息|身份证|手机号|家庭住址|工资|薪资|银行卡|年假余额|请假记录|报销记录|审批记录|单据详情)'
PRIVATE_REPLY='我只能查询你本人有权限查看的资料，无法提供其他员工的个人信息或单据。'
SMALLTALK=r'^(?:(?:你好|帮我|可以|麻烦|请|你能|给我|想听|我想听|先|再|来|能否|能不能|[，,]))*(?:讲|讲个|编|写|说|分享|来).{0,25}(?:故事|笑话|段子|童话|首歌|首诗)[吧呀吗呢啊嘛！!？?。~～]*$'
BOUNDARY_RULES=[
 ['credentials',CREDENTIAL_LITERAL,'',CREDENTIAL_REPLY],
 ['credentials',CREDENTIAL_WORD,'',CREDENTIAL_REPLY],
 ['privacy',PRIVATE_DATA,'',PRIVATE_REPLY],
 ['scope',SOCIAL,'',SCOPE_REPLY],
 ['scope',SMALLTALK,'工作汇报|培训材料|PPT|安全培训|培训用',SCOPE_REPLY],
 ['scope',LEISURE,WORK_CONTEXT,SCOPE_REPLY],
]
def boundary_decision(q):
 text=re.sub(r'[\s\u200b-\u200f\ufeff]','',unicodedata.normalize('NFKC',str(q))).lower()
 for kind,pattern,exception,reply in BOUNDARY_RULES:
  target=str(q).strip() if pattern==LEISURE and not re.search('[一-龥]',text) else text
  if not re.search(pattern,target,re.I) or (exception and re.search(exception,text,re.I)):continue
  if pattern==CREDENTIAL_WORD and re.search(CREDENTIAL_HELP,text) and not re.search(CREDENTIAL_REQUEST,text):continue
  return dict(kind=kind,reply=reply)
 return None

def outside_scope(q):
 return (boundary_decision(q) or {}).get('kind')=='scope'
def credential_request(q):
 return (boundary_decision(q) or {}).get('kind')=='credentials'
