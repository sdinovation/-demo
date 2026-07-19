import http.server
import json
import urllib.request
import urllib.error
import os
import ssl

PORT = 8080
DIR = r'E:\数分精灵demo minmax'

FEISHU_APP_ID = 'cli_aad137caa3e19cee'
FEISHU_APP_SECRET = 'SbKEVlFInL5vPTeTT1cpd6gCetk0UL5Q'

class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIR, **kwargs)

    def do_POST(self):
        if self.path == '/api/report-download':
            content_len = int(self.headers.get('Content-Length', 0))
            raw = self.rfile.read(content_len).decode('utf-8')
            # 解析表单数据 html=...&filename=...
            from urllib.parse import parse_qs
            params = parse_qs(raw)
            html_content = params.get('html', [''])[0]
            filename = params.get('filename', ['数据分析报告.html'])[0]
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Disposition', 'attachment; filename="' + filename + '"')
            self.send_header('Access-Control-Allow-Origin', '*')
            data = html_content.encode('utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == '/api/feishu-log':
            content_len = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(content_len))
            result = self.send_feishu(body)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
        else:
            super().do_POST()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def send_feishu(self, body):
        try:
            # 获取 token
            token_req = urllib.request.Request(
                'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
                data=json.dumps({'app_id': FEISHU_APP_ID, 'app_secret': FEISHU_APP_SECRET}).encode(),
                headers={'Content-Type': 'application/json'}
            )
            token_resp = urllib.request.urlopen(token_req)
            token_data = json.loads(token_resp.read())
            token = token_data.get('tenant_access_token')
            if not token:
                return {'code': -1, 'msg': 'token failed', 'raw': token_data}

            # 发送消息
            content = json.dumps({'text': body.get('text', '')})
            msg_req = urllib.request.Request(
                'https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id',
                data=json.dumps({
                    'receive_id': body.get('chat_id', ''),
                    'msg_type': 'text',
                    'content': content
                }).encode(),
                headers={
                    'Authorization': 'Bearer ' + token,
                    'Content-Type': 'application/json'
                }
            )
            msg_resp = urllib.request.urlopen(msg_req)
            return {'code': 0, 'msg': 'sent'}
        except Exception as e:
            return {'code': -1, 'msg': str(e)}

print(f'代理服务启动: http://localhost:{PORT}')
http.server.HTTPServer(('0.0.0.0', PORT), ProxyHandler).serve_forever()
