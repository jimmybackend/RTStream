from __future__ import annotations

import argparse
import asyncio
import random

from rtstream_protocol import (
    FragmentReassembler,
    PacketType,
    RTStreamPacket,
    RTStreamProtocolError,
    build_control_packet,
    decode_json,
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


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    peer = writer.get_extra_info("peername")
    print(f"[srv] conexión desde {peer}")

    reassembler = FragmentReassembler()
    assigned_session_id = 0
    tx_sequence = 1

    try:
        hello = await read_packet(reader)
        if hello.header.packet_type != PacketType.HELLO:
            raise RTStreamProtocolError("se esperaba HELLO como primer paquete")
        if hello.header.session_id != 0:
            raise RTStreamProtocolError("HELLO inicial debe usar session_id=0")
        if hello.header.channel_id != 0:
            raise RTStreamProtocolError("HELLO debe viajar por channel_id=0")

        hello_payload = decode_json(hello.payload)
        assigned_session_id = random.randint(1, 0x7FFFFFFF)
        print(f"[srv] HELLO: {hello_payload}")

        await send_control(
            writer,
            packet_type=PacketType.WELCOME,
            session_id=assigned_session_id,
            sequence=tx_sequence,
            payload_obj={
                "session_id": assigned_session_id,
                "version": 1,
                "carrier": "tcp-demo",
                "features": ["session", "channel", "stream", "fragmentation", "ack", "heartbeat"],
            },
            ack=hello.header.sequence,
        )
        tx_sequence += 1

        while True:
            packet = await read_packet(reader)
            ptype = PacketType(packet.header.packet_type)

            if packet.header.session_id != assigned_session_id:
                await send_control(
                    writer,
                    packet_type=PacketType.ERROR,
                    session_id=assigned_session_id,
                    sequence=tx_sequence,
                    payload_obj={
                        "code": "unknown_session",
                        "message": "session_id inesperado",
                        "expected_session_id": assigned_session_id,
                        "received_session_id": packet.header.session_id,
                    },
                    ack=packet.header.sequence,
                )
                tx_sequence += 1
                continue

            if ptype == PacketType.HEARTBEAT:
                await send_control(
                    writer,
                    packet_type=PacketType.ACK,
                    session_id=assigned_session_id,
                    sequence=tx_sequence,
                    payload_obj={"kind": "heartbeat-ack", "ack_sequence": packet.header.sequence},
                    ack=packet.header.sequence,
                )
                tx_sequence += 1
                continue

            if ptype == PacketType.CLOSE_SESSION:
                print("[srv] cierre de sesión solicitado")
                await send_control(
                    writer,
                    packet_type=PacketType.ACK,
                    session_id=assigned_session_id,
                    sequence=tx_sequence,
                    payload_obj={"kind": "session-close-ack", "ack_sequence": packet.header.sequence},
                    ack=packet.header.sequence,
                )
                tx_sequence += 1
                break

            if ptype == PacketType.DATA:
                data = reassembler.push(packet)
                if data is None:
                    continue

                text_preview = data[:128].decode("utf-8", errors="replace")
                print(
                    f"[srv] DATA session={packet.header.session_id} "
                    f"channel={packet.header.channel_id} stream={packet.header.stream_id} "
                    f"seq={packet.header.sequence} bytes={len(data)}"
                )
                print(f"[srv] preview={text_preview!r}")

                await send_control(
                    writer,
                    packet_type=PacketType.ACK,
                    session_id=assigned_session_id,
                    sequence=tx_sequence,
                    payload_obj={
                        "kind": "data-ack",
                        "ack_sequence": packet.header.sequence,
                        "received_bytes": len(data),
                        "channel_id": packet.header.channel_id,
                        "stream_id": packet.header.stream_id,
                    },
                    ack=packet.header.sequence,
                )
                tx_sequence += 1
                continue

            await send_control(
                writer,
                packet_type=PacketType.ERROR,
                session_id=assigned_session_id,
                sequence=tx_sequence,
                payload_obj={
                    "code": "unsupported_packet_type",
                    "message": f"packet_type no soportado: {ptype.name}",
                },
                ack=packet.header.sequence,
            )
            tx_sequence += 1

    except asyncio.IncompleteReadError:
        print("[srv] cliente desconectado")
    except RTStreamProtocolError as exc:
        print(f"[srv] error de protocolo: {exc}")
    except Exception as exc:
        print(f"[srv] error interno: {exc}")
    finally:
        writer.close()
        await writer.wait_closed()
        print("[srv] conexión cerrada")


async def main(host: str, port: int) -> None:
    server = await asyncio.start_server(handle_client, host, port)
    addrs = ", ".join(str(sock.getsockname()) for sock in server.sockets or [])
    print(f"[srv] escuchando en {addrs}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor mínimo RTStream v0")
    parser.add_argument("--host", default="127.0.0.1", help="Dirección de escucha")
    parser.add_argument("--port", type=int, default=9009, help="Puerto TCP")
    args = parser.parse_args()
    asyncio.run(main(args.host, args.port))
