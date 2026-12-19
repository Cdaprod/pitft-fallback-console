"""Agentless diagnostics for a USB Ethernet gadget host link."""
import ipaddress, json, re, subprocess, time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

PING_TIME = re.compile(r"time[=<]([0-9.]+)\s*ms")

class UsbHostDiagnostics:
    def __init__(self, interface="usb0", host_address="", interval=5.0, host_agent_port=8765,
                 net_root=Path("/sys/class/net"), udc_root=Path("/sys/class/udc")):
        self.interface, self.host_address = interface, host_address
        self.interval, self.host_agent_port = interval, host_agent_port
        self.net_root, self.udc_root = net_root, udc_root
        self.cached, self.next_poll = {}, 0.0

    def invalidate(self): self.next_poll = 0.0
    def run(self, args, timeout=2.0):
        try: return subprocess.run(list(args), capture_output=True, text=True, timeout=timeout, check=False)
        except (OSError, subprocess.TimeoutExpired) as error: return subprocess.CompletedProcess(list(args), 124, "", str(error))
    @staticmethod
    def _read(path, default=""):
        try: return path.read_text(encoding="utf-8").strip()
        except OSError: return default
    def _address(self):
        result=self.run(["ip","-j","-4","address","show","dev",self.interface])
        try:
            records=json.loads(result.stdout) if result.returncode == 0 else []
            for entry in records[0].get("addr_info",[]) if records else []:
                if entry.get("scope") != "host" and entry.get("local"):
                    return f"{entry['local']}/{entry.get('prefixlen',32)}"
        except (json.JSONDecodeError, TypeError, IndexError): pass
        return ""
    def _neighbor(self):
        result=self.run(["ip","neigh","show","dev",self.interface])
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                fields=line.split()
                if fields and not any(x in fields for x in ("FAILED","INCOMPLETE")): return fields[0]
        return ""
    @staticmethod
    def infer_peer(local_address):
        try:
            interface=ipaddress.ip_interface(local_address)
            return next((str(x) for x in interface.network.hosts() if x != interface.ip), "")
        except ValueError: return ""
    def _usb_speed(self):
        if self.udc_root.exists():
            for controller in self.udc_root.iterdir():
                if speed := self._read(controller/"current_speed"): return speed
        return "unknown"
    def _counter(self,name):
        try: return int(self._read(self.net_root/self.interface/"statistics"/name,"0"))
        except ValueError: return 0
    def _ping(self,peer):
        if not peer: return False,None
        result=self.run(["ping","-n","-c","1","-W","1",peer])
        match=PING_TIME.search(result.stdout)
        return result.returncode == 0, float(match.group(1)) if match else None
    def _host_details(self,peer):
        if not peer or not self.host_agent_port: return {}
        try:
            with urlopen(f"http://{peer}:{self.host_agent_port}/v1/status",timeout=.6) as response:
                payload=json.loads(response.read(16384).decode())
                return payload if isinstance(payload,dict) else {}
        except (OSError,HTTPError,URLError,json.JSONDecodeError,UnicodeDecodeError): return {}
    def collect(self,now=None):
        current=time.monotonic() if now is None else now
        if self.cached and current < self.next_poll: return self.cached
        path=self.net_root/self.interface
        if not path.exists():
            self.cached={"available":False,"interface":self.interface,"message":f"{self.interface} not present"}
        else:
            local=self._address(); peer=self.host_address or self._neighbor() or self.infer_peer(local)
            carrier=self._read(path/"carrier","0")=="1"; reachable,latency=self._ping(peer) if carrier else (False,None)
            self.cached={"available":True,"interface":self.interface,"operstate":self._read(path/"operstate","unknown"),"carrier":carrier,"speed":self._usb_speed(),"local_address":local.split("/",1)[0] if local else "","prefix":local,"host_address":peer,"host_reachable":reachable,"latency_ms":latency,"rx_bytes":self._counter("rx_bytes"),"tx_bytes":self._counter("tx_bytes"),"rx_errors":self._counter("rx_errors"),"tx_errors":self._counter("tx_errors"),"host_details":self._host_details(peer) if reachable else {}}
        self.next_poll=current+self.interval
        return self.cached
