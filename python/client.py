from __future__ import annotations

import argparse
import asyncio

from rtstream_protocol import (
    PacketType,
    build_control_packet,
    decode_json,
    fragment_payload,
    read_packet,
    write_packet,
)


async def send_control(
    writer: asyncio.StreamWriter,
    *,
    packet_type: PacketType,
    session_id: int,
    sequence: int,
    payload_obj: dict,
    ack: int = 0,
) -> None:
    packet = build_control_packet(
        packet_type=packet_type,
        session_id=session_id,
        sequence=sequence,
        payload_obj=payload_obj,
        ack=ack,
    )
    await write_packet(writer, packet)


async def main(
    host: str,
    port: int,
    message: str,
    channel_id: int,
    stream_id: int,
    fragment_size: int,
    send_heartbeat: bool,
) -> None:
    reader, writer = await asyncio.open_connection(host, port)
    print(f"[cli] conectado a {host}:{port}")

    tx_sequence = 1
    session_id = 0

    await send_control(
        writer,
        packet_type=PacketType.HELLO,
        session_id=session_id,
        sequence=tx_sequence,
        payload_obj={
            "client_name": "rtstream-python-demo",
            "supported_versions": [1],
            "carrier": "tcp-demo",
        },
    )
    tx_sequence += 1

    welcome = await read_packet(reader)
    welcome_obj = decode_json(welcome.payload)
    print(f"[cli] WELCOME={welcome_obj}")
    session_id = welcome.header.session_id
    print(f"[cli] session_id={session_id}")

    if send_heartbeat:
        await send_control(
            writer,
            packet_type=PacketType.HEARTBEAT,
            session_id=session_id,
            sequence=tx_sequence,
            payload_obj={"kind": "heartbeat"},
        )
        tx_sequence += 1
        heartbeat_ack = await read_packet(reader)
        print(f"[cli] heartbeat ACK={decode_json(heartbeat_ack.payload)}")

    packets = fragment_payload(
        session_id=session_id,
        channel_id=channel_id,
        stream_id=stream_id,
        sequence=tx_sequence,
        payload=message.encode("utf-8"),
        packet_type=PacketType.DATA,
        fragment_size=fragment_size,
    )
    for packet in packets:
        await write_packet(writer, packet)
    print(
        f"[cli] enviados {len(packets)} fragmento(s) DATA "
        f"seq={tx_sequence} bytes={len(message.encode('utf-8'))}"
    )
    tx_sequence += 1

    ack = await read_packet(reader)
    print(f"[cli] ACK={decode_json(ack.payload)}")

    await send_control(
        writer,
        packet_type=PacketType.CLOSE_SESSION,
        session_id=session_id,
        sequence=tx_sequence,
        payload_obj={"reason": "demo-complete"},
        ack=ack.header.sequence,
    )
    tx_sequence += 1

    close_ack = await read_packet(reader)
    print(f"[cli] close ACK={decode_json(close_ack.payload)}")

    writer.close()
    await writer.wait_closed()
    print("[cli] conexión cerrada")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cliente mínimo RTStream v0")
    parser.add_argument("--host", default="127.0.0.1", help="Host del servidor")
    parser.add_argument("--port", type=int, default=9009, help="Puerto TCP")
    parser.add_argument("--message", default="hola desde RTStream", help="Mensaje a enviar")
    parser.add_argument("--channel", type=int, default=1, help="channel_id")
    parser.add_argument("--stream", type=int, default=1, help="stream_id")
    parser.add_argument(
        "--fragment-size",
        type=int,
        default=16 * 1024,
        help="Tamaño máximo por fragmento",
    )
    parser.add_argument(
        "--heartbeat",
        action="store_true",
        help="Enviar HEARTBEAT antes del mensaje DATA",
    )
    args = parser.parse_args()
    asyncio.run(
        main(
            args.host,
            args.port,
            args.message,
            args.channel,
            args.stream,
            args.fragment_size,
            args.heartbeat,
        )
    )
