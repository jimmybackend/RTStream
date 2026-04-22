# Seguridad de RTStream

## 1. Regla principal

RTStream **no debe inventar criptografía propia**.

Esto no es una preferencia estética. Es una restricción de diseño. El protocolo debe apoyarse en estándares maduros para:

- confidencialidad;
- autenticación;
- integridad;
- negociación de claves;
- protección contra ataques conocidos.

## 2. Qué pertenece a estándares externos

### En RTStream/TCP
Debe usarse **TLS 1.3** para producción.

### En RTStream/QUIC
La seguridad viene integrada con QUIC/TLS.

### En RTStream datagrama
Debe evaluarse **DTLS 1.3** o una pila equivalente ya estandarizada.

## 3. Qué NO debe implementar RTStream

- algoritmos de cifrado;
- esquemas de firma;
- MACs propietarias;
- intercambio de claves custom;
- certificados custom;
- checksums “de seguridad” vendidos como integridad criptográfica;
- obfuscación presentada como cifrado.

## 4. Qué sí puede implementar RTStream

Una vez que el carrier seguro autentica y protege el canal, RTStream puede encargarse de:

- `session_id`;
- autorización de canales;
- permisos por stream;
- validación de tipos de mensaje;
- límites de tamaño;
- timeouts de sesión;
- heartbeats;
- auditoría y trazabilidad.

## 5. Modelo recomendado de autenticación

### Opción A: mTLS
Adecuado para entornos backend internos con identidad fuerte de servicio a servicio.

### Opción B: TLS + token de aplicación
Adecuado cuando el carrier protege el canal y la aplicación necesita autorización adicional contextual.

RTStream puede transportar un token o claims en el `HELLO`, pero **la verificación criptográfica del canal sigue perteneciendo a TLS/QUIC/DTLS**.

## 6. Amenazas que la v0 debe contemplar

Aunque la demo Python no las resuelva completamente, la documentación debe dejar claras estas amenazas:

- peers no autenticados;
- paquetes malformados;
- fragmentación abusiva;
- payloads excesivos;
- agotamiento de memoria por reensamblado;
- heartbeats usados para mantener sesiones zombis;
- deserialización insegura de JSON;
- confusión entre sesión no autenticada y sesión autorizada.

## 7. Controles mínimos recomendados

- límite máximo de `payload_len`;
- límite máximo de `frag_count`;
- timeout de handshake;
- timeout de heartbeat;
- cierre ante `version` no soportada;
- rechazo de `session_id` incorrecto;
- limpieza de buffers de reensamblado expirados;
- logging estructurado de errores.

## 8. Seguridad del payload

RTStream no debe asumir que el payload es seguro solo porque el carrier esté cifrado. También deben existir controles de aplicación:

- validación de tipo esperado;
- tamaño máximo;
- saneamiento del contenido;
- antivirus o inspección si se manejan archivos;
- políticas de acceso por canal.

## 9. Decisión de diseño importante

La seguridad criptográfica debe estar **debajo** de RTStream y la autorización lógica debe estar **encima o dentro** de RTStream.

```text
Autorización de aplicación
          ↑
       RTStream
          ↑
TLS / QUIC / DTLS
          ↑
 Transporte
```

## 10. Checklist para producción

Antes de declarar un perfil “production-ready”, como mínimo:

- TLS 1.3 o QUIC habilitado;
- validación de identidad del peer;
- autorización por canal;
- límites de memoria;
- expiración de reensamblado;
- logs auditables;
- pruebas de malformación;
- fuzzing del parser de header.
