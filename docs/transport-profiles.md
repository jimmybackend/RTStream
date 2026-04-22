# Perfiles de transporte y comparación técnica

## 1. Idea central

RTStream no debe competir con los transportes base. Debe montarse sobre ellos.

El error clásico al diseñar un protocolo nuevo es intentar resolver a la vez:

- framing;
- criptografía;
- confiabilidad;
- congestión;
- control de aplicación;
- media en tiempo real.

RTStream debe limitarse a lo que realmente le pertenece.

## 2. Perfil RTStream/TCP

### Qué aporta
- framing RTStream sobre un byte stream;
- handshake y sesión;
- control y datos con formato común;
- facilidad de depuración e interoperabilidad inicial.

### Ventajas
- simple;
- disponible en todas partes;
- fácil de prototipar;
- buena base para pruebas.

### Limitaciones
- head-of-line blocking global;
- una sola conexión subyacente;
- latencia peor bajo pérdida comparado con QUIC;
- no resuelve escenarios de media interactiva por sí solo.

## 3. Perfil RTStream/QUIC

### Qué sería
RTStream mapeado sobre QUIC, delegando a QUIC:

- seguridad;
- multiplexación real;
- flow control;
- mejor establecimiento;
- control por stream.

### Ventajas
- arquitectura mucho más natural para RTStream;
- streams independientes a nivel transporte;
- mejor comportamiento bajo pérdida;
- base moderna para evolución.

### Riesgo
La implementación es más compleja que TCP, por lo que conviene llegar a ella con un core ya congelado.

## 4. Perfil RTStream/Datagram

Solo debe plantearse si existe un caso concreto donde TCP o QUIC stream-oriented no satisfacen los requisitos.

Exigiría agregar:

- detección de pérdida;
- retransmisión selectiva;
- pacing;
- ventanas;
- tolerancia a reordenamiento;
- posible FEC.

Es decir: mucho más trabajo y mucho más riesgo.

## 5. Comparación honesta con otros protocolos

### TCP
Bueno para v0. Malo como destino final si deseas multiplexación robusta sin bloqueo global.

### UDP
Muy flexible, pero demasiado “vacío” para una primera implementación. Obliga a construir demasiado alrededor.

### RTP
Muy útil para media en tiempo real. No es un reemplazo natural de un protocolo interno general de sesión, archivos, metadata y control unificado.

### QUIC
Probablemente el mejor candidato para la evolución seria de RTStream. No debe reimplementarse; debe aprovecharse.

### WebRTC Data Channels
Útiles para ecosistemas browser y peer-to-peer. Pero introducen semántica y pila WebRTC/SCTP/DTLS que no siempre coincide con un protocolo interno limpio de backend.

### HTTP/2
Tiene multiplexación a nivel HTTP, pero sobre TCP. No sirve como fundamento conceptual ideal para RTStream.

### HTTP/3
Muestra un patrón correcto: semántica de aplicación sobre QUIC. La lección es útil, aunque RTStream no deba convertirse en HTTP.

## 6. Recomendación final

- **v0**: RTStream/TCP
- **v1 seria**: RTStream/QUIC
- **Datagram propio**: solo si una necesidad real justifica el costo
