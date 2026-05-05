"""RTP paketlar va UDP socket — telefon bilan media aloqa."""
import random
import socket
import struct

from .audio import FRAME_BYTES, PT_PCMU

RTP_HDR_SIZE = 12


def make_header(seq: int, ts: int, ssrc: int, pt: int = PT_PCMU) -> bytes:
    return struct.pack(
        '>BBHII',
        0x80,              # V=2, P=0, X=0, CC=0
        pt & 0x7F,         # M=0, PT
        seq & 0xFFFF,
        ts & 0xFFFFFFFF,
        ssrc & 0xFFFFFFFF,
    )


def parse(data: bytes) -> tuple[int, bytes]:
    """RTP paketdan (payload_type, payload) ajratib oladi."""
    if len(data) < RTP_HDR_SIZE:
        return -1, b''
    cc     = data[0] & 0x0F
    ext    = (data[0] >> 4) & 1
    pt     = data[1] & 0x7F
    offset = RTP_HDR_SIZE + cc * 4
    if ext and len(data) > offset + 4:
        ext_len = struct.unpack('>H', data[offset + 2:offset + 4])[0]
        offset += 4 + ext_len * 4
    return pt, data[offset:]


class RTPSession:
    """RTP UDP socket. Remote manzil SDP dan keladi (set_remote)."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('0.0.0.0', 0))
        self.sock.settimeout(0.02)   # 20ms — RTP frame duration
        self.port = self.sock.getsockname()[1]

        self.ssrc = random.randint(1, 0xFFFFFFFF)
        self.seq  = random.randint(0, 0xFFFF)
        self.ts   = random.randint(0, 0xFFFFFFFF)

        self.remote_ip: str | None    = None
        self.remote_port: int | None  = None
        self.remote_pt                = PT_PCMU

    def set_remote(self, ip: str, port: int):
        self.remote_ip, self.remote_port = ip, port

    def send_frame(self, chunk: bytes):
        """Bitta 20ms PCMU frame yuboradi (160 bayt)."""
        if not self.remote_ip:
            return
        if len(chunk) < FRAME_BYTES:
            chunk += b'\xff' * (FRAME_BYTES - len(chunk))
        pkt = make_header(self.seq, self.ts, self.ssrc, self.remote_pt) + chunk[:FRAME_BYTES]
        try:
            self.sock.sendto(pkt, (self.remote_ip, self.remote_port))
        except OSError:
            pass
        self.seq = (self.seq + 1) & 0xFFFF
        self.ts  = (self.ts + FRAME_BYTES) & 0xFFFFFFFF

    def nat_hole_punch(self, n_frames: int = 5):
        """NAT hole punch uchun silence frame'lar yuboradi."""
        silence = b'\xff' * FRAME_BYTES
        for _ in range(n_frames):
            self.send_frame(silence)

    def recv(self) -> tuple[int, bytes]:
        """(pt, payload); timeout yoki xato bo'lsa (-1, b'')."""
        try:
            data, _ = self.sock.recvfrom(65535)
            return parse(data)
        except (socket.timeout, OSError):
            return -1, b''

    def close(self):
        try: self.sock.close()
        except OSError: pass
