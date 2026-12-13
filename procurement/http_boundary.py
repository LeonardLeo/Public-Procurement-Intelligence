"""Shared request-boundary checks for the two local read-only HTTP viewers.

This is defense in depth, not authentication. Non-browser local clients can
still read the selected viewer; never bind either viewer to a network address.
"""
from http.server import ThreadingHTTPServer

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
        super().__init__(address,handler)

    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(10)
        return sock,addr
