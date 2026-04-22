# Formato de paquete RTStream v0

## 1. Objetivo del formato

El formato de paquete debe ser:

- simple de parsear;
- estable;
- portable entre Python, C y Rust;
- suficientemente explícito para soportar control, datos y fragmentación;
- pequeño para una v0.

## 2. Orden de bytes

Todos los campos numéricos viajan en **big-endian / network byte order**.

## 3. Header fijo de 40 bytes

Formato de referencia:

```python
"!4sBBBBIHHIIHHQI"
```

## 4. Layout

```text
Offset  Size  Campo
0       4     magic
4       1     version
5       1     flags
6       1     packet_type
7       1     header_len
8       4     session_id
12      2     channel_id
14      2     stream_id
16      4     sequence
20      4     ack
24      2     frag_index
26      2     frag_count
28      8     timestamp_us
36      4     payload_len
```

## 5. Semántica de cada campo

### magic
Siempre `RTS1`. Permite detectar framing incorrecto o payload desplazado.

### version
Versión mayor de protocolo del header interpretado. La v0 usa valor `1`.

### flags
Bits de comportamiento y fragmentación. No deben reinterpretarse libremente entre implementaciones.

### packet_type
Tipo de paquete RTStream.

### header_len
Longitud total del header. La v0 usa `40`.

### session_id
Identificador de sesión asignado por el servidor después del handshake.

### channel_id
Canal lógico. `0` se reserva para control.

### stream_id
Stream lógico dentro del canal.

### sequence
Número de secuencia del mensaje lógico dentro del stream.

### ack
Secuencia reconocida por un ACK semántico o mensaje relacionado.

### frag_index
Índice del fragmento actual, comenzando en `0`.

### frag_count
Cantidad total de fragmentos del mensaje lógico.

### timestamp_us
Timestamp del emisor en microsegundos. Útil para trazabilidad, latencia y análisis.

### payload_len
Tamaño exacto del payload que sigue al header.

## 6. Ejemplo de interpretación

Un paquete con:

- `session_id = 100`
- `channel_id = 1`
- `stream_id = 7`
- `sequence = 42`
- `frag_index = 0`
- `frag_count = 3`

debe interpretarse como “primer fragmento del mensaje lógico 42 del stream 7 del canal 1 en la sesión 100”.

## 7. Reglas de parseo seguras

Una implementación robusta debe:

1. leer exactamente 40 bytes de header;
2. validar `magic`;
3. validar `version`;
4. validar `header_len`;
5. validar `frag_count` y `frag_index`;
6. leer exactamente `payload_len` bytes;
7. solo después construir el paquete lógico.

## 8. Reglas de serialización

No se recomienda serializar directamente estructuras en memoria usando `memcpy` o equivalentes del compilador, porque:

- el layout en memoria puede variar;
- puede haber padding;
- el endianness puede diferir.

La serialización debe hacerse campo por campo o mediante funciones que garanticen orden de bytes de red.

## 9. Tamaño del payload

La v0 no impone un máximo universal de `payload_len`, pero cada implementación debe fijar límites razonables para evitar:

- consumo excesivo de memoria;
- ataques de deserialización;
- fragmentación abusiva.

## 10. Fragmentación

Si el payload lógico excede el umbral elegido por la implementación:

- se divide en fragmentos;
- cada fragmento conserva el mismo `sequence`;
- cambia `frag_index`;
- `frag_count` refleja el total;
- el primer fragmento lleva `FIRST_FRAGMENT`;
- el último lleva `LAST_FRAGMENT`.

## 11. ACK y mensajes de control

El `ack` del header no sustituye al payload del `ACK`. El header referencia la secuencia reconocida; el payload añade semántica.

Ejemplo:

```json
{
  "kind": "data-ack",
  "ack_sequence": 42,
  "received_bytes": 8192
}
```

## 12. Recomendaciones para futuras versiones

Si en el futuro se agrega extensión de header, conviene hacerlo sin romper el parser base. El campo `header_len` ya deja una puerta abierta, pero la v0 **no define** extensiones opcionales. Toda implementación v0 debe asumir header fijo de 40 bytes.
