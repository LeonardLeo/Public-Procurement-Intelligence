"""Shared request-boundary checks for the two local read-only HTTP viewers.

This is defense in depth, not authentication. Non-browser local clients can
still read the selected viewer; never bind either viewer to a network address.
"""
from http.server import ThreadingHTTPServer
from threading import BoundedSemaphore

def allowed_request(handler):
    headers=handler.headers
    hosts=headers.get_all("Host",[])
    port=handler.server.server_port
    allowed={f"127.0.0.1:{port}",f"localhost:{port}"}
    if len(hosts)!=1 or hosts[0] not in allowed:return False
    sites=headers.get_all("Sec-Fetch-Site",[])
    if len(sites)>1 or (sites and sites[0] not in ("same-origin","none")):return False
    origins=headers.get_all("Origin",[])
    if len(origins)>1 or (origins and origins[0]!="http://"+hosts[0]):return False
    return True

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

    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(10)
        return sock,addr
