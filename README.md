# RTStream

RTStream es el protocolo interno de **RT Stack** para transportar estructuras RT en sesiones, canales y streams controlados. Su función no es reemplazar TCP, UDP, QUIC o TLS, sino **definir el formato interno de framing, control y multiplexación** que usarán los componentes del ecosistema **Rethra Communications**.

## Estado del repositorio

Este repositorio contiene una **base técnica de trabajo** para iniciar el proyecto open source con suficiente detalle para que otra herramienta o colaborador continúe sin ambigüedad:

- especificación principal (`SPEC.md`);
- documentación de arquitectura y seguridad;
- formato binario v0 documentado;
- implementación de referencia mínima en Python;
- esqueleto de port a C;
- crates base en Rust para evolución posterior a TCP y QUIC.

La implementación actual es una **v0 de referencia**, pensada para validar diseño, framing, handshake básico, control y reensamblado. No debe considerarse lista para producción.

## Qué es RTStream y qué no es

RTStream **sí es**:

- un protocolo interno de framing binario;
- una capa de sesión, canal y stream;
- una convención de mensajes de control;
- una forma estable de encapsular payloads RT;
- una base para gateways de importación/exportación.

RTStream **no es**:

- un códec de audio o video;
- un reemplazo de TLS, DTLS o QUIC;
- un contenedor multimedia persistente tipo archivo final;
- un sistema de criptografía propia;
- un control de congestión alternativo.

## Modelo de capas recomendado

```text
Aplicación RT / Servicios RT
        │
        ├── mensajes de control RTStream
        ├── streams de datos RTStream
        │
     RTStream
        │
        ├── perfil TCP (v0)
        ├── perfil QUIC (objetivo siguiente)
        └── perfil datagrama (futuro, si se justifica)
        │
  TLS 1.3 / QUIC / DTLS 1.3
        │
   TCP / UDP / QUIC transport
```

## Componentes principales

- **Session**: contexto lógico entre dos extremos.
- **Channel**: agrupación lógica por tipo o política.
- **Stream**: flujo de datos dentro de un canal.
- **Packet**: unidad mínima transmitida.
- **Header**: cabecera binaria fija v0.
- **Payload**: datos útiles.
- **Control message**: mensajes para negociar, observar y cerrar.
- **ACK semántico**: confirmación de recepción/procesamiento a nivel RTStream.

## Estructura del repositorio

```text
rtstream/
├── README.md
├── LICENSE
├── SPEC.md
├── docs/
│   ├── architecture.md
│   ├── rtstream-v0.md
│   ├── packet-format.md
│   ├── transport-profiles.md
│   ├── security.md
│   └── porting-c-rust.md
├── proto/
│   └── examples/
├── python/
│   ├── rtstream_protocol.py
│   ├── server.py
│   └── client.py
├── c/
│   ├── include/
│   ├── src/
│   └── tests/
├── rust/
│   ├── rtstream-core/
│   ├── rtstream-tcp/
│   └── rtstream-quic/
└── tests/
    ├── interoperability/
    ├── fixtures/
    └── fuzz/
```

## Decisiones técnicas clave de esta base

1. **Carrier inicial: TCP**  
   La v0 usa TCP para simplificar handshake, framing y pruebas locales. La confiabilidad de red se delega al carrier.

2. **Seguridad delegada**  
   La seguridad real debe venir de **TLS 1.3** para TCP, o de **QUIC / DTLS 1.3** en otros perfiles. RTStream no implementa criptografía propia.

3. **Header binario fijo de 40 bytes**  
   Permite parsing simple y consistente en Python, C y Rust.

4. **Control payload en JSON UTF-8**  
   Es la opción más legible para una v0. En versiones futuras puede coexistir con CBOR u otro formato compacto.

5. **Fragmentación y reensamblado incluidos**  
   La especificación contempla payloads grandes sin obligar a que todo el mensaje lógico quepa en una sola unidad.

6. **ACK semántico, no ACK de transporte**  
   En el perfil TCP de la v0, el ACK de RTStream confirma recepción o procesamiento lógico, no recuperación de pérdida a nivel red.

## Tipos lógicos de contenido soportados

RTStream puede encapsular, como payload opaco o estructurado:

- audio;
- video;
- imagen;
- archivos;
- metadatos;
- mensajes de control.

RTStream no impone el códec. Un stream puede transportar, por ejemplo, Opus, H.264, AV1, JPEG, PNG, binarios arbitrarios o bloques de metadatos.

## Ejecución de la demo Python

En una terminal:

```bash
cd python
python server.py --host 127.0.0.1 --port 9009
```

En otra terminal:

```bash
cd python
python client.py --host 127.0.0.1 --port 9009 --message "hola RTStream"
```

Para probar fragmentación:

```bash
cd python
python client.py --host 127.0.0.1 --port 9009 --message "$(python - <<'PY'
print('A' * 50000)
PY
)"
```

## Flujo de la demo actual

1. Cliente envía `HELLO`.
2. Servidor responde `WELCOME` con `session_id`.
3. Cliente envía `DATA` en uno o varios fragmentos.
4. Servidor reensambla, registra y responde `ACK`.
5. Cliente envía `CLOSE_SESSION`.
6. Servidor responde `ACK` de cierre.

## Qué debería hacer Codex o un siguiente contribuidor

Orden sugerido para continuar este repositorio:

1. congelar `SPEC.md` como referencia v0;
2. ampliar tests de interoperabilidad;
3. agregar TLS al perfil TCP;
4. introducir timeouts, heartbeats y control de estado más robusto;
5. migrar core binario a Rust;
6. definir mapping limpio hacia QUIC;
7. crear gateways externos de import/export.

## Licencia

Se incluye **Apache License 2.0** por defecto porque encaja bien con un protocolo más implementaciones de referencia y añade cláusula de patentes. Si prefieres MIT u otra licencia, se puede sustituir sin tocar el diseño técnico.

## Advertencias importantes

- Esta base **no es** un sistema de producción.
- No hay autenticación real integrada en la demo.
- No hay TLS en el ejemplo Python.
- No hay control de congestión propio.
- No hay priorización de streams.
- No hay recuperación selectiva de pérdida fuera del carrier.
- El perfil QUIC está solo planteado, no implementado.

## Lectura recomendada dentro del repo

- `SPEC.md`: contrato técnico principal.
- `docs/packet-format.md`: definición precisa del header.
- `docs/security.md`: límites de RTStream y seguridad delegada.
- `docs/transport-profiles.md`: perfiles de transporte y comparación honesta.
- `docs/porting-c-rust.md`: reglas para evitar ports inconsistentes.
