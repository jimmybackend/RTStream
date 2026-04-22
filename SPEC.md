# RTStream Specification (working draft v0)

## 1. Propósito

RTStream define el **protocolo interno de sesión, framing y multiplexación** del ecosistema RT Stack. Su objetivo es proporcionar una estructura común para mover datos RT entre componentes internos, independientemente del origen externo de la información.

RTStream existe para resolver estas necesidades del ecosistema:

- transportar información ordinaria importada desde el exterior;
- transformar esa información en estructuras RT internas;
- mover esas estructuras entre servicios, gateways y nodos RT;
- permitir control, observabilidad y evolución del protocolo sin depender del formato original externo.

## 2. Principios de diseño

1. **Separación de capas**  
   RTStream no debe mezclar transporte de red, seguridad criptográfica y semántica de aplicación en una sola capa.

2. **Header estable, payload flexible**  
   La parte rígida y universal es la cabecera. El payload puede transportar control estructurado o datos binarios opacos.

3. **Carrier agnostic**  
   RTStream debe poder mapearse a más de un transporte base. La v0 define un perfil simple sobre TCP.

4. **Compatibilidad interna estricta**  
   La comunicación interna de RT Stack debe viajar en estructuras RTStream. La compatibilidad con formatos externos pertenece a gateways y adaptadores.

5. **No criptografía propia**  
   Cifrado, autenticación e integridad criptográfica se delegan a TLS 1.3, DTLS 1.3 o QUIC.

6. **Evolución por versión**  
   El protocolo debe poder versionarse sin romper implícitamente implementaciones futuras.

## 3. Terminología

- **Carrier**: transporte subyacente real, por ejemplo TCP o QUIC.
- **Session**: contexto lógico entre extremos RT.
- **Channel**: agrupación lógica de streams por función o política.
- **Stream**: flujo ordenado dentro de un canal.
- **Packet**: unidad mínima de RTStream.
- **Header**: metadatos binarios del packet.
- **Payload**: contenido útil del packet.
- **Control Message**: payload estructurado usado para gestionar sesión y estado.
- **ACK semántico**: confirmación RTStream a nivel lógico, distinta del ACK del carrier.

## 4. Alcance de la v0

La v0 cubre:

- framing binario fijo;
- handshake mínimo cliente-servidor;
- creación de sesión;
- canal de control reservado;
- envío de data arbitraria;
- fragmentación y reensamblado;
- heartbeat;
- cierre de stream o sesión;
- ACK semántico.

La v0 **no cubre**:

- negociación avanzada de códecs;
- priorización de streams;
- control de congestión propio;
- FEC;
- NAT traversal;
- migración de path;
- reenvío selectivo a nivel RTStream en TCP;
- control de flujo por stream.

## 5. Modelo lógico

### 5.1 Cliente
Extremo que inicia una conexión o consume una sesión. Puede enviar `HELLO`, abrir streams, publicar datos y cerrar la sesión.

### 5.2 Servidor
Extremo que acepta conexiones, asigna `session_id`, valida capacidades, aplica políticas y responde mensajes de control.

### 5.3 Sesión
Contexto asociado a un `session_id`. Toda sesión tiene:

- una versión de protocolo negociada;
- capacidades reportadas por el cliente;
- estado de canales y streams;
- temporizadores y heartbeats;
- parámetros del carrier.

### 5.4 Canal
Agrupación lógica dentro de una sesión. En v0 se recomienda:

- `channel_id = 0` reservado para control;
- `channel_id = 1..n` para datos.

### 5.5 Stream
Flujo ordenado dentro de un canal. La semántica del stream la define la aplicación o el perfil del canal.

## 6. Formato de paquete

### 6.1 Header binario v0

Tamaño fijo: **40 bytes**

Formato de serialización de referencia:

```python
HEADER_FORMAT = "!4sBBBBIHHIIHHQI"
```

Campos:

| Campo | Tipo | Descripción |
|---|---:|---|
| `magic` | `4s` | Valor fijo `RTS1` |
| `version` | `u8` | Versión del protocolo |
| `flags` | `u8` | Flags del paquete |
| `packet_type` | `u8` | Tipo de mensaje |
| `header_len` | `u8` | Longitud del header en bytes |
| `session_id` | `u32` | Identificador de sesión |
| `channel_id` | `u16` | Identificador de canal |
| `stream_id` | `u16` | Identificador de stream |
| `sequence` | `u32` | Secuencia lógica del mensaje |
| `ack` | `u32` | Secuencia reconocida por ACK semántico |
| `frag_index` | `u16` | Índice de fragmento |
| `frag_count` | `u16` | Número total de fragmentos |
| `timestamp_us` | `u64` | Timestamp del emisor en microsegundos |
| `payload_len` | `u32` | Longitud del payload |

### 6.2 Reglas de validación

Una implementación v0 debe rechazar un paquete si ocurre cualquiera de estas condiciones:

- `magic != b"RTS1"`;
- `version` no soportada;
- `header_len != 40`;
- `frag_count == 0`;
- `frag_index >= frag_count`;
- el payload real leído no coincide con `payload_len`.

## 7. Flags v0

| Bit | Nombre | Significado |
|---:|---|---|
| `0x01` | `ACK_REQUIRED` | Se espera confirmación RTStream |
| `0x02` | `RELIABLE` | El emisor asume entrega confiable |
| `0x04` | `ORDERED` | El stream se interpreta como ordenado |
| `0x08` | `FIRST_FRAGMENT` | Primer fragmento del mensaje lógico |
| `0x10` | `LAST_FRAGMENT` | Último fragmento del mensaje lógico |

En el perfil TCP v0, `RELIABLE` y `ORDERED` suelen reflejar el comportamiento del carrier. Se conservan como semántica del protocolo y para preparar perfiles futuros.

## 8. Packet types v0

| Valor | Nombre | Uso |
|---:|---|---|
| `1` | `HELLO` | Inicio de handshake |
| `2` | `WELCOME` | Aceptación y asignación de sesión |
| `3` | `OPEN_CHANNEL` | Apertura o anuncio de canal |
| `4` | `OPEN_STREAM` | Apertura o anuncio de stream |
| `5` | `DATA` | Datos útiles |
| `6` | `ACK` | Confirmación semántica |
| `7` | `HEARTBEAT` | Keepalive y medición básica |
| `8` | `CLOSE_STREAM` | Cierre de stream |
| `9` | `CLOSE_SESSION` | Cierre de sesión |
| `10` | `ERROR` | Error de protocolo o aplicación |

## 9. Serialización del payload

### 9.1 Control payload
La v0 usa **JSON UTF-8** para mensajes de control por simplicidad de inspección. Se recomienda un objeto JSON plano o razonablemente pequeño.

Ejemplo de `HELLO`:

```json
{
  "client_name": "rtstream-python-demo",
  "supported_versions": [1],
  "carrier": "tcp-demo"
}
```

### 9.2 Data payload
El payload de `DATA` es binario opaco. El protocolo no impone si contiene:

- bytes de audio;
- bytes de video;
- imagen codificada;
- fragmento de archivo;
- metadata serializada;
- otro formato RT de nivel superior.

## 10. Handshake mínimo v0

### 10.1 Secuencia recomendada

1. Cliente abre conexión del carrier.
2. Cliente envía `HELLO` con `session_id = 0`.
3. Servidor valida compatibilidad y responde `WELCOME`.
4. Servidor asigna `session_id`.
5. A partir de ese momento, los paquetes usan ese `session_id`.

### 10.2 Semántica de `HELLO`

Debe indicar, al menos:

- identificador o nombre del cliente;
- versiones soportadas;
- carrier o perfil esperado.

### 10.3 Semántica de `WELCOME`

Debe devolver, al menos:

- `session_id`;
- versión aceptada;
- capacidades o features habilitadas.

## 11. Secuencias y ACK

### 11.1 Sequence numbers
La secuencia se interpreta **por stream**. Un mensaje lógico fragmentado comparte el mismo `sequence` en todos sus fragmentos.

### 11.2 ACK semántico
El campo `ack` permite referenciar la secuencia reconocida por una respuesta RTStream. En v0 sobre TCP, esto se usa para:

- confirmar recepción completa de un mensaje lógico;
- confirmar heartbeat;
- confirmar cierre;
- indicar que la aplicación aceptó el contenido.

No debe confundirse con la entrega física de la red, que ya maneja el carrier.

## 12. Fragmentación y reensamblado

### 12.1 Cuándo fragmentar
Se fragmenta cuando el payload lógico excede el tamaño recomendado o permitido por la implementación.

### 12.2 Regla de fragmentación
Todos los fragmentos de un mismo mensaje lógico comparten:

- `session_id`
- `channel_id`
- `stream_id`
- `sequence`

Solo cambian:

- `frag_index`
- `payload_len`
- flags de primer y último fragmento

### 12.3 Reensamblado
La clave recomendada de reensamblado es:

```text
(session_id, channel_id, stream_id, sequence)
```

La implementación no debe entregar el mensaje a la capa superior hasta reunir `frag_count` fragmentos válidos.

## 13. Heartbeat

`HEARTBEAT` sirve para:

- detectar peer caído;
- mantener viva la sesión;
- estimar RTT básico;
- evitar silencio prolongado.

La v0 no define un algoritmo complejo. Solo define el tipo de mensaje y su valor operativo general.

## 14. Errores

Los errores de protocolo deben viajar en `ERROR` con payload JSON legible. Campos recomendados:

```json
{
  "code": "unsupported_packet_type",
  "message": "packet_type no soportado",
  "detail": "OPEN_CHANNEL no implementado en este perfil"
}
```

Errores recomendados:

- `bad_magic`
- `unsupported_version`
- `invalid_header`
- `invalid_fragment`
- `unexpected_packet`
- `unknown_session`
- `unsupported_packet_type`
- `internal_error`

## 15. Seguridad

RTStream no implementa:

- cifrado;
- intercambio de claves;
- firmas;
- MACs;
- certificados;
- anti-replay criptográfico.

Estas funciones pertenecen al carrier seguro:

- **TLS 1.3** para RTStream/TCP
- **QUIC** para RTStream/QUIC
- **DTLS 1.3** para perfiles datagrama

RTStream sí puede implementar:

- identidad lógica de sesión;
- autorización por canal/stream;
- reglas de apertura/cierre;
- control de permisos sobre payloads.

## 16. Perfiles de transporte

### 16.1 RTStream/TCP (v0)
Perfil inicial de referencia. Hereda confiabilidad y orden de TCP. Sufre limitaciones de head-of-line blocking global.

### 16.2 RTStream/QUIC (objetivo recomendado)
Evolución natural para streams multiplexados, control por stream y mejor comportamiento bajo pérdida.

### 16.3 RTStream/Datagram (futuro)
Solo debe implementarse si existe necesidad real de latencia muy baja o control explícito sobre pérdida. Requiere diseñar recuperación selectiva, pacing y más validaciones.

## 17. Compatibilidad externa

RTStream no debe contaminarse con formatos externos arbitrarios. La compatibilidad con el exterior se resuelve por:

- gateways de importación;
- gateways de exportación;
- decodificadores/encoders;
- adaptadores de códec o contenedor.

La regla operativa del ecosistema es:

> entrada externa libre, tránsito interno normalizado en RTStream.

## 18. No objetivos explícitos

RTStream no persigue, por sí mismo:

- convertirse en estándar global de Internet;
- reemplazar RTP para media interactiva;
- sustituir QUIC;
- resolver todo tipo de streaming multimedia;
- imponer un único modelo de aplicación.

## 19. Requisitos mínimos de interoperabilidad v0

Dos implementaciones v0 son interoperables si:

1. usan el mismo header binario de 40 bytes;
2. aceptan `magic = RTS1`;
3. soportan `version = 1`;
4. implementan `HELLO`, `WELCOME`, `DATA`, `ACK`, `CLOSE_SESSION` y `ERROR`;
5. usan `channel_id = 0` para control;
6. reensamblan fragmentos correctamente;
7. rechazan headers inválidos de forma consistente.

## 20. Dirección futura recomendada

La evolución más sana del proyecto es:

- congelar v0 como base de referencia;
- mover parsing y serialización a Rust;
- mantener bindings o referencia en Python;
- diseñar `rtstream-quic` sin reimplementar QUIC;
- añadir suites de interoperabilidad y fuzzing antes de declarar una v1 estable.
