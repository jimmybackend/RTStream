# Arquitectura de RTStream dentro de RT Stack

## 1. Rol dentro del ecosistema

RTStream debe entenderse como el **idioma interno de transporte y empaquetado** del ecosistema RT Stack.

No es el producto completo ni el transporte físico de red. Es la capa que permite que los distintos componentes internos hablen una estructura común aunque el contenido original haya llegado por formatos externos heterogéneos.

## 2. Problema que resuelve

En sistemas grandes aparecen varias tensiones:

- entradas externas en formatos no homogéneos;
- componentes internos escritos en distintos lenguajes;
- necesidad de observabilidad y control común;
- evolución de gateways sin romper el core;
- separación entre ingest, procesamiento y entrega.

RTStream resuelve esto imponiendo una **normalización interna**.

## 3. Regla arquitectónica central

```text
Mundo externo → gateway/adaptador → estructura RTStream → tránsito interno RT
```

Esto permite:

- aislar compatibilidad externa en bordes;
- mantener control interno uniforme;
- desacoplar transporte lógico y formato de origen;
- auditar y depurar con un framing común.

## 4. Componentes lógicos

### 4.1 Gateway de entrada
Recibe algo externo:

- archivo;
- stream multimedia;
- payload HTTP;
- mensaje de otro bus;
- input binario.

Lo transforma a estructuras RTStream internas.

### 4.2 Servicios RT
Procesan, enrutan, almacenan, reempaquetan o inspeccionan la información ya normalizada en RTStream.

### 4.3 Gateway de salida
Convierte desde RTStream hacia protocolos o formatos externos cuando haga falta.

## 5. Sesión, canal y stream

Estos tres conceptos deben mantenerse separados porque cumplen roles distintos.

### Sesión
Representa una relación lógica entre dos extremos.

### Canal
Agrupa tráfico por función o política.

Ejemplos:

- control;
- metadatos;
- archivos;
- audio;
- video.

### Stream
Representa un flujo específico dentro del canal.

Ejemplos:

- video principal;
- audio de micrófono;
- subtítulos;
- transferencia de archivo X.

## 6. Modelo de tránsito interno

```text
[Cliente RT]
    │
    │   HELLO / DATA / HEARTBEAT / CLOSE
    ▼
[Servidor RT / Gateway / Broker]
    │
    ├── valida sesión
    ├── aplica ACL por canal
    ├── reensambla fragmentos
    ├── enruta por stream
    └── emite ACK o ERROR
```

## 7. Por qué el canal 0 debe reservarse

Reservar `channel_id = 0` para control evita ambigüedades:

- handshake claro;
- heartbeats fuera de streams de usuario;
- errores de protocolo separados del tráfico útil;
- parsers más simples.

## 8. Decisión importante sobre responsabilidades

RTStream debe controlar:

- identidad lógica de sesión;
- framing;
- correlación de mensajes;
- tipos de control;
- estado del stream;
- reensamblado;
- compatibilidad interna.

RTStream no debe controlar:

- cifrado;
- algoritmos de códec;
- retransmisión física del carrier TCP;
- descubrimiento de path a nivel Internet;
- NAT traversal complejo.

## 9. Arquitectura recomendada para implementación

### Núcleo del protocolo
Debe ser pequeño, auditable y portable. Idealmente:

- parser de header;
- serializer;
- packet builder;
- reassembler;
- validador de estado.

### Adaptadores de transporte
Cada transporte debe vivir aparte:

- `rtstream-tcp`
- `rtstream-quic`
- eventual `rtstream-datagram`

### Gateways
Los gateways deben estar fuera del core del protocolo.

## 10. Ventajas de esta arquitectura

- reduce acoplamiento;
- mejora portabilidad entre lenguajes;
- evita mezclar semántica de aplicación con seguridad;
- permite mantener una especificación central estable;
- facilita a Codex o a cualquier implementador continuar el trabajo sin inventar campos.
