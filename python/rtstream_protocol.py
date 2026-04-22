from __future__ import annotations

import asyncio
import json
import struct
import time
from dataclasses import dataclass
from enum import IntEnum
from typing import Dict, Optional, Tuple


MAGIC = b"RTS1"
VERSION = 1
HEADER_FORMAT = "!4sBBBBIHHIIHHQI"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
DEFAULT_FRAGMENT_SIZE = 16 * 1024
MAX_PAYLOAD_LEN = 8 * 1024 * 1024
MAX_FRAGMENTS = 4096


class RTStreamProtocolError(Exception):
    """Error base del protocolo RTStream."""


class PacketType(IntEnum):
    HELLO = 1
    WELCOME = 2
    OPEN_CHANNEL = 3
    OPEN_STREAM = 4
    DATA = 5
    ACK = 6
    HEARTBEAT = 7
    CLOSE_STREAM = 8
    CLOSE_SESSION = 9
    ERROR = 10


class Flags:
    ACK_REQUIRED = 0x01
    RELIABLE = 0x02
    ORDERED = 0x04
    FIRST_FRAGMENT = 0x08
    LAST_FRAGMENT = 0x10


@dataclass(slots=True)
class RTStreamHeader:
    version: int
    flags: int
    packet_type: int
    header_len: int
    session_id: int
    channel_id: int
    stream_id: int
    sequence: int
    ack: int
    frag_index: int
    frag_count: int
    timestamp_us: int
    payload_len: int

    def validate(self) -> None:
        if self.version != VERSION:
            raise RTStreamProtocolError(f"versión no soportada: {self.version}")
        if self.header_len != HEADER_SIZE:
            raise RTStreamProtocolError(f"header_len inválido: {self.header_len}")
        if self.frag_count == 0:
            raise RTStreamProtocolError("frag_count no puede ser 0")
        if self.frag_index >= self.frag_count:
            raise RTStreamProtocolError("frag_index fuera de rango")
        if self.payload_len < 0 or self.payload_len > MAX_PAYLOAD_LEN:
            raise RTStreamProtocolError(f"payload_len inválido: {self.payload_len}")
        if self.frag_count > MAX_FRAGMENTS:
            raise RTStreamProtocolError(f"frag_count excede el máximo: {self.frag_count}")

    def pack(self) -> bytes:
        self.validate()
        return struct.pack(
            HEADER_FORMAT,
            MAGIC,
            self.version,
            self.flags,
            self.packet_type,
            self.header_len,
            self.session_id,
            self.channel_id,
            self.stream_id,
            self.sequence,
            self.ack,
            self.frag_index,
            self.frag_count,
            self.timestamp_us,
            self.payload_len,
        )

    @classmethod
    def unpack(cls, data: bytes) -> "RTStreamHeader":
        if len(data) != HEADER_SIZE:
            raise RTStreamProtocolError(
                f"header size inválido: {len(data)} != {HEADER_SIZE}"
            )

        (
            magic,
            version,
            flags,
            packet_type,
            header_len,
            session_id,
            channel_id,
            stream_id,
            sequence,
            ack,
            frag_index,
            frag_count,
            timestamp_us,
            payload_len,
        ) = struct.unpack(HEADER_FORMAT, data)

        if magic != MAGIC:
            raise RTStreamProtocolError(f"magic inválido: {magic!r}")

        header = cls(
            version=version,
            flags=flags,
            packet_type=packet_type,
            header_len=header_len,
            session_id=session_id,
            channel_id=channel_id,
            stream_id=stream_id,
            sequence=sequence,
            ack=ack,
            frag_index=frag_index,
            frag_count=frag_count,
            timestamp_us=timestamp_us,
            payload_len=payload_len,
        )
        header.validate()
        return header


@dataclass(slots=True)
class RTStreamPacket:
    header: RTStreamHeader
    payload: bytes

    def validate(self) -> None:
        self.header.validate()
        if len(self.payload) != self.header.payload_len:
            raise RTStreamProtocolError(
                f"payload real ({len(self.payload)}) != payload_len ({self.header.payload_len})"
            )


def now_us() -> int:
    return time.time_ns() // 1000


def encode_json(obj: dict) -> bytes:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def decode_json(payload: bytes) -> dict:
    return json.loads(payload.decode("utf-8"))


def build_header(
    *,
    packet_type: PacketType,
    session_id: int,
    channel_id: int,
    stream_id: int,
    sequence: int,
    payload_len: int,
    ack: int = 0,
    flags: int = 0,
    frag_index: int = 0,
    frag_count: int = 1,
) -> RTStreamHeader:
    return RTStreamHeader(
        version=VERSION,
        flags=flags,
        packet_type=int(packet_type),
        header_len=HEADER_SIZE,
        session_id=session_id,
        channel_id=channel_id,
        stream_id=stream_id,
        sequence=sequence,
        ack=ack,
        frag_index=frag_index,
        frag_count=frag_count,
        timestamp_us=now_us(),
        payload_len=payload_len,
    )


def build_control_packet(
    *,
    packet_type: PacketType,
    session_id: int,
    sequence: int,
    payload_obj: dict,
    ack: int = 0,
) -> RTStreamPacket:
    payload = encode_json(payload_obj)
    header = build_header(
        packet_type=packet_type,
        session_id=session_id,
        channel_id=0,
        stream_id=0,
        sequence=sequence,
        ack=ack,
        payload_len=len(payload),
    )
    return RTStreamPacket(header=header, payload=payload)


async def write_packet(writer: asyncio.StreamWriter, packet: RTStreamPacket) -> None:
    packet.validate()
    writer.write(packet.header.pack())
    writer.write(packet.payload)
    await writer.drain()


async def read_packet(reader: asyncio.StreamReader) -> RTStreamPacket:
    header_data = await reader.readexactly(HEADER_SIZE)
    header = RTStreamHeader.unpack(header_data)
    payload = await reader.readexactly(header.payload_len)
    packet = RTStreamPacket(header=header, payload=payload)
    packet.validate()
    return packet


def fragment_payload(
    *,
    session_id: int,
    channel_id: int,
    stream_id: int,
    sequence: int,
    payload: bytes,
    packet_type: PacketType = PacketType.DATA,
    ack: int = 0,
    base_flags: int = Flags.RELIABLE | Flags.ORDERED | Flags.ACK_REQUIRED,
    fragment_size: int = DEFAULT_FRAGMENT_SIZE,
) -> list[RTStreamPacket]:
    if fragment_size <= 0:
        raise ValueError("fragment_size debe ser > 0")
    if len(payload) > MAX_PAYLOAD_LEN and fragment_size >= len(payload):
        raise ValueError("payload demasiado grande para enviarse en un solo paquete")
    if not payload:
        header = build_header(
            packet_type=packet_type,
            session_id=session_id,
            channel_id=channel_id,
            stream_id=stream_id,
            sequence=sequence,
            payload_len=0,
            ack=ack,
            flags=base_flags,
            frag_index=0,
            frag_count=1,
        )
        return [RTStreamPacket(header=header, payload=b"")]

    chunks = [payload[i : i + fragment_size] for i in range(0, len(payload), fragment_size)]
    frag_count = len(chunks)
    if frag_count > MAX_FRAGMENTS:
        raise ValueError(f"demasiados fragmentos: {frag_count} > {MAX_FRAGMENTS}")

    packets: list[RTStreamPacket] = []
    for frag_index, chunk in enumerate(chunks):
        flags = base_flags
        if frag_count > 1 and frag_index == 0:
            flags |= Flags.FIRST_FRAGMENT
        if frag_count > 1 and frag_index == frag_count - 1:
            flags |= Flags.LAST_FRAGMENT

        header = build_header(
            packet_type=packet_type,
            session_id=session_id,
            channel_id=channel_id,
            stream_id=stream_id,
            sequence=sequence,
            payload_len=len(chunk),
            ack=ack,
            flags=flags,
            frag_index=frag_index,
            frag_count=frag_count,
        )
        packets.append(RTStreamPacket(header=header, payload=chunk))

    return packets


class FragmentReassembler:
    """Reensamblador mínimo por clave (session, channel, stream, sequence)."""

    def __init__(self) -> None:
        self._buffers: Dict[Tuple[int, int, int, int], Dict[int, bytes]] = {}
        self._counts: Dict[Tuple[int, int, int, int], int] = {}

    def push(self, packet: RTStreamPacket) -> Optional[bytes]:
        packet.validate()
        h = packet.header
        key = (h.session_id, h.channel_id, h.stream_id, h.sequence)

        if h.frag_count == 1:
            return packet.payload

        buf = self._buffers.setdefault(key, {})
        buf[h.frag_index] = packet.payload
        self._counts[key] = h.frag_count

        if len(buf) < h.frag_count:
            return None

        expected = self._counts[key]
        try:
            data = b"".join(buf[i] for i in range(expected))
        except KeyError as exc:
            raise RTStreamProtocolError(
                f"reensamblado inconsistente, falta fragmento: {exc!s}"
            ) from exc

        del self._buffers[key]
        del self._counts[key]
        return data
