"""Shared request-boundary checks for the two local read-only HTTP viewers.

This is defense in depth, not authentication. Non-browser local clients can
still read the selected viewer; never bind either viewer to a network address.
"""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from threading import BoundedSemaphore
import sys

def allowed_request(handler):
    headers=handler.headers
    lengths=headers.get_all('Content-Length',[])
    if headers.get_all('Transfer-Encoding',[]) or len(lengths)>1 or (lengths and lengths[0]!='0'):return False
    hosts=headers.get_all("Host",[])
    port=handler.server.server_port
    allowed={f"127.0.0.1:{port}",f"localhost:{port}"}
    if len(hosts)!=1 or hosts[0] not in allowed:return False
    sites=headers.get_all("Sec-Fetch-Site",[])
    if len(sites)>1 or (sites and sites[0] not in ("same-origin","none")):return False
    origins=headers.get_all("Origin",[])
    if len(origins)>1 or (origins and origins[0]!="http://"+hosts[0]):return False
    return True

class LocalHandler(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request():return False
        parts=self.requestline.split()
        if len(parts)>=2 and parts[1].startswith("//"):
            self.send_error(400);return False
        return True
    def end_headers(self):
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        super().end_headers()
    def log_message(self,*args):pass

class LocalServer(ThreadingHTTPServer):
    """Loopback-only server; bound idle connection time for local use."""
    def __init__(self,address,handler):
        if address[0]!="127.0.0.1":raise ValueError("Local viewer requires IPv4 loopback")
        self._slots=BoundedSemaphore(16)
        super().__init__(address,handler)

    def process_request(self,request,client_address):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:super().process_request(request,client_address)
        except BaseException:
            self._slots.release();raise

    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self._slots.release()

    def handle_error(self,request,client_address):
        # Expected peer disconnects are not application errors. Preserve all
        # other diagnostic tracebacks rather than suppressing arbitrary errors.
        if isinstance(sys.exc_info()[1],(BrokenPipeError,ConnectionResetError)):return
        super().handle_error(request,client_address)

    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(10)
        return sock,addr
