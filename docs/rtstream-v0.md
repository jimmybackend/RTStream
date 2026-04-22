# RTStream v0

## Objetivo

La v0 existe para validar el diseño del protocolo con el mínimo conjunto de piezas imprescindibles, evitando complejidad innecesaria.

## Objetivos concretos de la v0

- establecer sesión simple cliente-servidor;
- transportar control y datos sobre un framing binario común;
- soportar fragmentación y reensamblado;
- reservar un canal explícito de control;
- permitir ACK semántico;
- dejar una base estable para un futuro perfil QUIC.

## Carrier inicial

La v0 se monta sobre **TCP**. La razón no es que TCP sea el transporte ideal final, sino que permite validar:

- formato del header;
- reglas de sesión;
- parsing;
- compatibilidad entre implementaciones;
- flujo de control.

## Reglas operativas v0

1. El cliente debe iniciar con `HELLO`.
2. El servidor responde `WELCOME` y asigna `session_id`.
3. El canal `0` se reserva para control.
4. Los mensajes de control usan JSON UTF-8.
5. Los mensajes `DATA` pueden ir fragmentados.
6. El reensamblado se realiza antes de entregar a la aplicación.
7. `ACK` confirma recepción lógica, no fiabilidad de red.
8. `CLOSE_SESSION` debe cerrar el contexto de sesión de forma explícita.

## Capacidad funcional incluida

- sesión;
- control;
- datos binarios;
- heartbeat;
- cierre;
- errores.

## Capacidad funcional intencionalmente omitida

- autenticación real en la demo;
- TLS en el ejemplo Python;
- control de flujo;
- prioridades;
- retransmisión selectiva;
- QUIC real;
- gateways externos.

## Formato del payload de control

Ejemplos de mensajes de control que la v0 ya contempla conceptualmente:

### HELLO

```json
{
  "client_name": "rtstream-python-demo",
  "supported_versions": [1],
  "carrier": "tcp-demo"
}
```

### WELCOME

```json
{
  "session_id": 12345,
  "version": 1,
  "carrier": "tcp-demo",
  "features": ["session", "channel", "stream", "fragmentation", "ack"]
}
```

### ACK

```json
{
  "kind": "data-ack",
  "ack_sequence": 2,
  "received_bytes": 1024,
  "channel_id": 1,
  "stream_id": 1
}
```

## Criterio de aceptación de la v0

La v0 cumple su objetivo si dos implementaciones independientes pueden:

- negociar una sesión;
- intercambiar un mensaje `DATA` fragmentado;
- confirmar con `ACK`;
- cerrar la sesión sin ambigüedad.

## Qué no debe hacer el equipo en la v0

Para evitar desvíos tempranos, conviene no introducir todavía:

- cifrado hecho a mano;
- checksum propietario;
- compresión propia obligatoria;
- discovery automático complejo;
- multiplexación con semántica distinta por implementación;
- más campos de header sin justificación fuerte.

## Próximo paso después de v0

La siguiente iteración razonable es:

1. congelar packet format;
2. agregar tests más estrictos;
3. separar core del transporte;
4. implementar el core en Rust;
5. diseñar mapping hacia QUIC;
6. integrar seguridad real en el perfil TCP.
