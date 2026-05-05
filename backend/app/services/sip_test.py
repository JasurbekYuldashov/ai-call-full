"""SIP REGISTER ulanish testi — UI-dan 'Test connection' tugma uchun."""
import asyncio
import hashlib
import re
import socket
import uuid


def _md5(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()  # noqa: S324


def _build_register(host: str, port: int, user: str, branch: str, tag: str,
                    cseq: int, call_id: str, auth: str | None = None) -> str:
    auth_line = f"Authorization: {auth}\r\n" if auth else ""
    return (
        f"REGISTER sip:{host} SIP/2.0\r\n"
        f"Via: SIP/2.0/UDP {host}:{port};branch={branch}\r\n"
        f"Max-Forwards: 70\r\n"
        f"From: <sip:{user}@{host}>;tag={tag}\r\n"
        f"To: <sip:{user}@{host}>\r\n"
        f"Call-ID: {call_id}\r\n"
        f"CSeq: {cseq} REGISTER\r\n"
        f"Contact: <sip:{user}@{host}:{port}>\r\n"
        f"User-Agent: AICall-Tester/1.0\r\n"
        f"Expires: 60\r\n"
        f"{auth_line}"
        f"Content-Length: 0\r\n\r\n"
    )


def _do_register(host: str, port: int, user: str, password: str, timeout: float = 12.0) -> tuple[bool, str, int | None]:
    """Sync REGISTER attempt. Returns (ok, message, status_code)."""
    try:
        resolved = socket.gethostbyname(host)
    except socket.gaierror as e:
        return False, f"DNS resolve xato: {host} ({e})", None

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        branch = "z9hG4bK" + uuid.uuid4().hex[:10]
        tag = uuid.uuid4().hex[:8]
        call_id = uuid.uuid4().hex + "@aicall-tester"
        msg = _build_register(host, port, user, branch, tag, 1, call_id)
        sock.sendto(msg.encode(), (host, port))
        data, _ = sock.recvfrom(8192)
        resp = data.decode(errors="replace")
        first = resp.splitlines()[0] if resp else ""
        m = re.match(r"SIP/2\.0\s+(\d+)\s+(.*)", first)
        if not m:
            return False, f"Bad response: {first[:120]}", None
        code = int(m.group(1))
        if code == 200:
            return True, "Registered", 200
        if code == 401:
            challenge = ""
            for line in resp.splitlines():
                if line.lower().startswith("www-authenticate") or line.lower().startswith("proxy-authenticate"):
                    challenge = line.split(":", 1)[1].strip()
                    break
            realm = re.search(r'realm="([^"]+)"', challenge)
            nonce = re.search(r'nonce="([^"]+)"', challenge)
            if not (realm and nonce):
                return False, "Auth challenge missing realm/nonce", 401
            uri = f"sip:{host}"
            ha1 = _md5(f"{user}:{realm.group(1)}:{password}")
            ha2 = _md5(f"REGISTER:{uri}")
            response = _md5(f"{ha1}:{nonce.group(1)}:{ha2}")
            auth = (f'Digest username="{user}", realm="{realm.group(1)}", '
                    f'nonce="{nonce.group(1)}", uri="{uri}", '
                    f'response="{response}", algorithm=MD5')
            msg2 = _build_register(host, port, user, "z9hG4bK" + uuid.uuid4().hex[:10],
                                   tag, 2, call_id, auth=auth)
            sock.sendto(msg2.encode(), (host, port))
            data2, _ = sock.recvfrom(8192)
            resp2 = data2.decode(errors="replace")
            first2 = resp2.splitlines()[0] if resp2 else ""
            m2 = re.match(r"SIP/2\.0\s+(\d+)\s+(.*)", first2)
            if m2 and int(m2.group(1)) == 200:
                return True, "Registered (after digest)", 200
            return False, f"Auth failed: {first2[:120]}", int(m2.group(1)) if m2 else None
        return False, f"Unexpected: {first[:120]}", code
    except socket.timeout:
        return False, (
            f"Timeout {timeout:.0f}s — {host}:{port} (DNS={resolved}) javob bermadi. "
            "Tekshiring: 1) Host/port togrimi 2) PBX sizning IP-ni qoldirganmi 3) UDP transport ochiqmi"
        ), None
    except OSError as e:
        return False, f"Tarmoq xatosi: {e}", None
    finally:
        sock.close()


async def test_sip_register(host: str, port: int, user: str, password: str) -> tuple[bool, str, int | None]:
    return await asyncio.to_thread(_do_register, host, port, user, password)
