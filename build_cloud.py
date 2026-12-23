import base64,json
from intent import BOUNDARY_RULES,CREDENTIAL_HELP,CREDENTIAL_REQUEST,SCOPE_REPLY
from pathlib import Path
out=Path('vercel')
(out/'api').mkdir(parents=True,exist_ok=True)
(out/'api/index.py').write_text(Path('workspace_server.part').read_text())
html=Path('workspace.html').read_text()
import zlib
icons=Path('icons.js').read_text()
styles=Path('base.css').read_text()+Path('workspace.css').read_text()
logo='data:image/svg+xml;base64,'+base64.b64encode(Path('logo.svg').read_bytes()).decode()
html=html.replace('__FAVICON__',logo)
html=html.replace('</style>',styles+'</style><aside aria-label="工作台导航"><img class="logo" src="'+logo+'" alt="小乐云"></aside>')
scope_js='const routing='+json.dumps(dict(rules=BOUNDARY_RULES,help=CREDENTIAL_HELP,request=CREDENTIAL_REQUEST,scope=SCOPE_REPLY),ensure_ascii=False)+';\n'
lab=Path('lab-chat.js').read_text().replace('LAB_DEMO_BASE64',base64.b64encode(Path('lab.html').read_bytes()).decode())
html=html.replace('/* WORKSPACE */',icons+'\n'+scope_js+Path('identity.js').read_text()+'\n'+Path('conversation.js').read_text()+'\n'+lab+'\n'+Path('workspace.js').read_text().replace('__WORKSPACE_LOGO__',Path('logo.svg').read_text().strip()))
(out/'index.html').write_text(html)
with (out/'api/index.py').open('a') as f:
 f.write('\n'+Path('workspace_api.part').read_text())
 f.write('\n'+Path('office_read.py').read_text())
 f.write('\n'+Path('dialogue.py').read_text())
 f.write('\n'+Path('business.py').read_text())
 f.write('\n'+Path('knowledge_qa.py').read_text())
 f.write('\n'+Path('intent.py').read_text())
 f.write('\n'+Path('web_agent.py').read_text())
 f.write('\n'+Path('guest_agent.py').read_text())
 packed=base64.b64encode(zlib.compress(html.encode(),9)).decode()
 f.write("\nimport zlib,base64\nUI=zlib.decompress(base64.b64decode("+repr(packed)+")).decode()\n@app.get('/')\n@app.get('/index.html')\ndef dashboard():\n return UI\n")
(out/'requirements.txt').write_bytes(Path('requirements.txt').read_bytes())
(out/'lab.html').write_bytes(Path('lab.html').read_bytes())
