#!/usr/bin/env python3
"""Expose host-private diagnostics only on the Pi USB subnet.

Example: ./pitft_host_agent.py --subnet 10.55.0.0/24 --port 8765
"""
import argparse, ipaddress, json, platform, socket, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def run(args):
 try: return subprocess.run(args,capture_output=True,text=True,timeout=2,check=False).stdout.strip()
 except (OSError,subprocess.TimeoutExpired): return ""
def interface_addresses():
 if platform.system()=="Linux":
  try:
   return {r["ifname"]:[a["local"] for a in r.get("addr_info",[]) if a.get("family")=="inet"] for r in json.loads(run(["ip","-j","-4","address","show"]) or "[]")}
  except (json.JSONDecodeError,KeyError,TypeError): return {}
 return {}
def usb_bind_address(addresses,subnet):
 network=ipaddress.ip_network(subnet)
 for values in addresses.values():
  for value in values:
   try:
    address=ipaddress.ip_address(value)
    if address in network and address != network.network_address+1: return value
   except ValueError: pass
 return ""
def collect_status(subnet):
 return {"hostname":socket.gethostname(),"platform":f"{platform.system()} {platform.release()}","usb_ipv4":usb_bind_address(interface_addresses(),subnet),"interfaces":interface_addresses(),"updated_at":time.time()}
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path != "/v1/status": self.send_error(404); return
  payload=json.dumps(self.server.collector()).encode(); self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(payload))); self.end_headers(); self.wfile.write(payload)
 def log_message(self,*_args): pass
def main():
 parser=argparse.ArgumentParser(); parser.add_argument("--subnet",default="10.55.0.0/24"); parser.add_argument("--port",type=int,default=8765); args=parser.parse_args()
 while True:
  address=usb_bind_address(interface_addresses(),args.subnet)
  if address:
   server=ThreadingHTTPServer((address,args.port),Handler); server.collector=lambda:collect_status(args.subnet); server.serve_forever()
  time.sleep(3)
if __name__=="__main__": main()
