#!/usr/bin/env python3
"""One-time helper: get a YouTube refresh token for the uploader.

Run this on your own computer (Python 3, no extra packages):
    python3 get_refresh_token.py CLIENT_ID CLIENT_SECRET
It opens a Google sign-in page. Sign in with the account that owns the channel,
pick the channel, allow access. The refresh token is printed in this window only.
Paste it into the GitHub secret YT_REFRESH_TOKEN. Never paste it into a chat.
"""
import sys, json, webbrowser, urllib.parse, urllib.request, http.server, secrets

if len(sys.argv) != 3:
    sys.exit(__doc__)
cid, secret = sys.argv[1], sys.argv[2]
PORT = 8085
redirect = "http://127.0.0.1:%d/" % PORT
state = secrets.token_urlsafe(16)
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
    "client_id": cid, "redirect_uri": redirect, "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload",
    "access_type": "offline", "prompt": "consent", "state": state})
box = {}

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if q.get("state", [""])[0] == state and "code" in q:
            box["code"] = q["code"][0]
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<h3>Done. You can close this tab and go back to the terminal.</h3>")

srv = http.server.HTTPServer(("127.0.0.1", PORT), H)
print("Opening the Google sign-in page. If it does not open, copy this link into your browser:\n" + url + "\n")
webbrowser.open(url)
while "code" not in box:
    srv.handle_request()
data = urllib.parse.urlencode({"code": box["code"], "client_id": cid, "client_secret": secret,
                               "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=data)) as r:
    tok = json.load(r)
if "refresh_token" not in tok:
    sys.exit("No refresh token came back. Remove the app's access at https://myaccount.google.com/permissions and run this again.")
print("\nYT_REFRESH_TOKEN =", tok["refresh_token"])
