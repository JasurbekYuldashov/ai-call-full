"""SIP UDP client — REGISTER, INVITE/ACK/BYE, session refresh.

Per-call trunk config qabul qiladi (org-ga tegishli). Backwards-compat: TrunkConfig
berilmasa, ENV-dan default oladi (lokal test uchun).
"""
import hashlib
import logging
import os
import re
import socket
import time
import uuid
from dataclasses import dataclass

from .rtp import RTPSession

log = logging.getLogger('sip')

SIP_USER_AGENT = 'AICallSIPAgent/1.0'

_COMPACT = {
    'a': 'accept-contact', 'b': 'referred-by', 'c': 'content-type',
    'e': 'content-encoding', 'f': 'from', 'i': 'call-id',
    'k': 'supported', 'l': 'content-length', 'm': 'contact',
    'o': 'event', 'r': 'refer-to', 's': 'subject',
    't': 'to', 'u': 'allow-events', 'v': 'via',
    'x': 'session-expires', 'y': 'identity',
}


@dataclass
class TrunkConfig:
    host: str
    port: int
    username: str
    password: str
    caller_id: str | None = None

    @classmethod
    def from_env(cls) -> "TrunkConfig":
        return cls(
            host=os.environ.get('SIP_HOST', ''),
            port=int(os.environ.get('SIP_PORT', 5060)),
            username=os.environ.get('SIP_USERNAME', ''),
            password=os.environ.get('SIP_PASSWORD', ''),
        )


def new_branch() -> str: return 'z9hG4bK' + uuid.uuid4().hex[:10]
def new_tag() -> str:    return uuid.uuid4().hex[:8]
def new_callid() -> str: return uuid.uuid4().hex + '@ai-agent'


def parse_message(raw: str) -> dict:
    lines = raw.replace('\r\n', '\n').split('\n')
    out = {'start': lines[0], 'headers': {}, 'body': ''}
    in_body = False
    for line in lines[1:]:
        if in_body:
            out['body'] += line + '\n'
        elif line == '':
            in_body = True
        elif ':' in line:
            k, v = line.split(':', 1)
            k = k.strip().lower()
            out['headers'][_COMPACT.get(k, k)] = v.strip()
    return out


def get_local_ip(host: str, port: int) -> str:
    override = os.environ.get('SIP_PUBLIC_IP', '').strip()
    if override:
        return override
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((host, port))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return '127.0.0.1'


def make_sdp(local_ip: str, rtp_port: int) -> str:
    return (
        f'v=0\r\n'
        f'o=- 0 0 IN IP4 {local_ip}\r\n'
        f's=AI Agent\r\n'
        f'c=IN IP4 {local_ip}\r\n'
        f't=0 0\r\n'
        f'm=audio {rtp_port} RTP/AVP 0 8\r\n'
        f'a=rtpmap:0 PCMU/8000\r\n'
        f'a=rtpmap:8 PCMA/8000\r\n'
        f'a=sendrecv\r\n'
    )


class SIPAgent:
    """UDP SIP UAC: REGISTER, INVITE, ACK, BYE, session refresh."""

    def __init__(self, target: str, trunk: TrunkConfig | None = None):
        self.target = target
        self.trunk = trunk or TrunkConfig.from_env()
        if not self.trunk.host:
            raise RuntimeError("SIP trunk host bosh — org SIP konfig kerak")

        self.local_ip = get_local_ip(self.trunk.host, self.trunk.port)
        self.tag = new_tag()
        self.call_id = new_callid()
        self.cseq = 1
        self.invite_resp: dict | None = None

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('0.0.0.0', 0))
        self.sock.settimeout(5.0)
        self.port = self.sock.getsockname()[1]

        self.rtp = RTPSession()

        log.info(f"Local: {self.local_ip}  SIP port: {self.port}  RTP port: {self.rtp.port} "
                 f"Trunk: {self.trunk.username}@{self.trunk.host}:{self.trunk.port}")

    def _md5_digest(self, method: str, uri: str, realm: str, nonce: str) -> str:
        ha1 = hashlib.md5(f'{self.trunk.username}:{realm}:{self.trunk.password}'.encode()).hexdigest()  # noqa: S324
        ha2 = hashlib.md5(f'{method}:{uri}'.encode()).hexdigest()  # noqa: S324
        return hashlib.md5(f'{ha1}:{nonce}:{ha2}'.encode()).hexdigest()  # noqa: S324

    def _build_auth(self, hdr: str, method: str, uri: str) -> str:
        realm = re.search(r'realm="([^"]+)"', hdr)
        nonce = re.search(r'nonce="([^"]+)"', hdr)
        if not realm or not nonce:
            return ''
        r, n = realm.group(1), nonce.group(1)
        resp = self._md5_digest(method, uri, r, n)
        return (f'Digest username="{self.trunk.username}", realm="{r}", '
                f'nonce="{n}", uri="{uri}", response="{resp}", algorithm=MD5')

    def _send(self, msg: str):
        self.sock.sendto(msg.encode(), (self.trunk.host, self.trunk.port))

    def recv_one(self, timeout: float = 5.0) -> dict | None:
        self.sock.settimeout(timeout)
        try:
            data, _ = self.sock.recvfrom(65535)
            return parse_message(data.decode(errors='ignore'))
        except socket.timeout:
            return None

    def _wait(self, *codes: int, timeout: float = 60.0) -> dict:
        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = self.recv_one(min(2.0, deadline - time.time()))
            if not msg:
                continue
            if any(str(c) in msg['start'] for c in codes):
                log.info(f"← {msg['start'].strip()}")
                return msg
        raise TimeoutError(f"Kutilmagan javob: {codes}")

    def _via(self, rport: bool = True) -> str:
        return f'SIP/2.0/UDP {self.local_ip}:{self.port};branch={new_branch()}' + (';rport' if rport else '')

    def _from(self) -> str:
        return f'<sip:{self.trunk.username}@{self.trunk.host}>;tag={self.tag}'

    def _contact(self) -> str:
        return f'<sip:{self.trunk.username}@{self.local_ip}:{self.port}>'

    def _target_uri(self) -> str:
        return f'sip:{self.target}@{self.trunk.host}'

    def register(self):
        uri = f'sip:{self.trunk.host}'

        def build(auth: str = '') -> str:
            lines = [
                f'REGISTER {uri} SIP/2.0',
                f'Via: {self._via()}',
                'Max-Forwards: 70',
                f'From: {self._from()}',
                f'To: <sip:{self.trunk.username}@{self.trunk.host}>',
                f'Call-ID: {self.call_id}',
                f'CSeq: {self.cseq} REGISTER',
                f'Contact: {self._contact()}',
                'Expires: 300',
                f'User-Agent: {SIP_USER_AGENT}',
            ]
            if auth:
                lines.append(f'Authorization: {auth}')
            lines += ['Content-Length: 0', '', '']
            return '\r\n'.join(lines)

        log.info(f"REGISTER → {self.trunk.username}@{self.trunk.host}")
        self._send(build())
        resp = self._wait(200, 401, 403, timeout=10)

        if '200' in resp['start']:
            log.info("Registered!")
            return
        if '403' in resp['start']:
            raise RuntimeError("403 Forbidden — credentials xato")

        auth = self._build_auth(resp['headers'].get('www-authenticate', ''), 'REGISTER', uri)
        self.cseq += 1
        self._send(build(auth))
        resp = self._wait(200, 403, timeout=10)
        if '200' not in resp['start']:
            raise RuntimeError(f"Register xato: {resp['start']}")
        log.info("Registered (auth OK)")

    def invite(self):
        tgt = self._target_uri()
        sdp = make_sdp(self.local_ip, self.rtp.port)

        def build(proxy_auth: str = '') -> str:
            self.cseq += 1
            lines = [
                f'INVITE {tgt} SIP/2.0',
                f'Via: {self._via()}',
                'Max-Forwards: 70',
                f'From: {self._from()}',
                f'To: <{tgt}>',
                f'Call-ID: {self.call_id}',
                f'CSeq: {self.cseq} INVITE',
                f'Contact: {self._contact()}',
                'Content-Type: application/sdp',
            ]
            if proxy_auth:
                lines.append(f'Proxy-Authorization: {proxy_auth}')
            lines += [f'Content-Length: {len(sdp.encode())}', '', sdp]
            return '\r\n'.join(lines)

        log.info(f"INVITE → {self.target}")
        self._send(build())

        while True:
            resp = self._wait(100, 180, 183, 200, 407, 486, 603, timeout=60)
            s = resp['start']
            if any(c in s for c in ('100', '180', '183')):
                continue
            if '407' in s:
                auth = self._build_auth(resp['headers'].get('proxy-authenticate', ''), 'INVITE', tgt)
                self.ack_error(resp)
                log.info("Proxy-Auth bilan qayta INVITE")
                self._send(build(auth))
                continue
            if '200' in s:
                self.invite_resp = resp
                self._apply_remote_sdp(resp)
                return
            raise RuntimeError(f"Qongiroq rad: {s}")

    def _apply_remote_sdp(self, resp: dict):
        body = resp.get('body', '')
        ip_m   = re.search(r'c=IN IP4 (\S+)', body)
        port_m = re.search(r'm=audio (\d+)', body)
        if ip_m and port_m:
            self.rtp.set_remote(ip_m.group(1), int(port_m.group(1)))
            log.info(f"Remote RTP: {self.rtp.remote_ip}:{self.rtp.remote_port}")

    def ack_error(self, resp: dict):
        to_h   = resp['headers'].get('to', '')
        cseq_n = resp['headers'].get('cseq', '').split()[0]
        self._send('\r\n'.join([
            f'ACK {self._target_uri()} SIP/2.0',
            f'Via: {self._via(rport=False)}',
            'Max-Forwards: 70',
            f'From: {self._from()}',
            f'To: {to_h}',
            f'Call-ID: {self.call_id}',
            f'CSeq: {cseq_n} ACK',
            'Content-Length: 0', '', ''
        ]))

    def ack(self, cseq_n: int | None = None):
        if not self.invite_resp:
            return
        to_h = self.invite_resp['headers'].get('to', '')
        n    = cseq_n if cseq_n is not None else self.cseq
        self._send('\r\n'.join([
            f'ACK {self._target_uri()} SIP/2.0',
            f'Via: {self._via(rport=False)}',
            'Max-Forwards: 70',
            f'From: {self._from()}',
            f'To: {to_h}',
            f'Call-ID: {self.call_id}',
            f'CSeq: {n} ACK',
            'Content-Length: 0', '', ''
        ]))
        log.debug("ACK yuborildi")

    def bye(self):
        if not self.invite_resp:
            return
        to_h = self.invite_resp['headers'].get('to', '')
        self.cseq += 1
        self._send('\r\n'.join([
            f'BYE {self._target_uri()} SIP/2.0',
            f'Via: {self._via(rport=False)}',
            'Max-Forwards: 70',
            f'From: {self._from()}',
            f'To: {to_h}',
            f'Call-ID: {self.call_id}',
            f'CSeq: {self.cseq} BYE',
            'Content-Length: 0', '', ''
        ]))
        log.info("BYE yuborildi")

    def send_reinvite(self, proxy_auth: str = ''):
        if not self.invite_resp:
            return
        to_h = self.invite_resp['headers'].get('to', '')
        tgt  = self._target_uri()
        sdp  = make_sdp(self.local_ip, self.rtp.port)
        self.cseq += 1
        lines = [
            f'INVITE {tgt} SIP/2.0',
            f'Via: {self._via()}',
            'Max-Forwards: 70',
            f'From: {self._from()}',
            f'To: {to_h}',
            f'Call-ID: {self.call_id}',
            f'CSeq: {self.cseq} INVITE',
            f'Contact: {self._contact()}',
            'Supported: timer',
            'Session-Expires: 1800;refresher=uac',
        ]
        if proxy_auth:
            lines.append(f'Proxy-Authorization: {proxy_auth}')
        lines += [
            'Content-Type: application/sdp',
            f'Content-Length: {len(sdp.encode())}',
            '', sdp,
        ]
        self._send('\r\n'.join(lines))
        log.debug("Session refresh re-INVITE yuborildi")

    def respond_200(self, req: dict, with_sdp: bool = False):
        via    = req['headers'].get('via', '')
        from_h = req['headers'].get('from', '')
        to_h   = req['headers'].get('to', '')
        cseq_h = req['headers'].get('cseq', '')

        if 'tag=' not in to_h:
            to_h += f';tag={self.tag}'

        lines = [
            'SIP/2.0 200 OK',
            f'Via: {via}',
            f'From: {from_h}',
            f'To: {to_h}',
            f'Call-ID: {self.call_id}',
            f'CSeq: {cseq_h}',
            f'Contact: {self._contact()}',
        ]
        if with_sdp:
            sdp = make_sdp(self.local_ip, self.rtp.port)
            lines += [
                'Content-Type: application/sdp',
                f'Content-Length: {len(sdp.encode())}',
                '', sdp,
            ]
        else:
            lines += [
                'Allow: INVITE, ACK, BYE, CANCEL, OPTIONS',
                'Content-Length: 0', '', '',
            ]
        self._send('\r\n'.join(lines))

    def close(self):
        try: self.sock.close()
        except OSError: pass
        self.rtp.close()
