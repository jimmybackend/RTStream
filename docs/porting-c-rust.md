# Porting de RTStream a C y Rust

## 1. Objetivo del port

El port no debe reinterpretar la especificación ni reinventar campos. Debe preservar:

- formato exacto del header;
- orden de bytes;
- semántica de fragmentación;
- reglas de validación;
- tipos de paquete;
- comportamiento observable de la v0.

## 2. Reglas generales

1. No serializar structs de memoria directamente a red.
2. No depender de padding implícito del compilador.
3. No asumir little-endian.
4. No cambiar el tamaño del header.
5. No mezclar parsing de red con lógica de aplicación.
6. No acoplar el core del protocolo al socket layer.

## 3. Recomendaciones para C

### 3.1 División sugerida

```text
c/
├── include/
│   └── rtstream_protocol.h
├── src/
│   └── rtstream_protocol.c
└── tests/
    └── test_rtstream_protocol.c
```

### 3.2 Estrategia
- usar tipos fijos (`uint8_t`, `uint16_t`, `uint32_t`, `uint64_t`);
- exponer una API pequeña;
- pack/unpack campo por campo;
- validar cada campo antes de aceptar el paquete.

### 3.3 API mínima sugerida

- `rtstream_header_pack`
- `rtstream_header_unpack`
- `rtstream_packet_validate`
- `rtstream_packet_type_name`

### 3.4 Errores comunes a evitar
- usar `struct` empaquetada como wire format definitivo;
- olvidar `htonl`/`ntohl` o equivalentes;
- copiar payload sin validar `payload_len`;
- mezclar buffers estáticos globales con código concurrente.

## 4. Recomendaciones para Rust

### 4.1 Separación por crates

#### `rtstream-core`
Debe contener:
- tipos de header;
- serializer/deserializer;
- flags y packet types;
- reassembler;
- errores del protocolo.

#### `rtstream-tcp`
Debe contener:
- helpers de lectura/escritura sobre `std::io` o `tokio`;
- binding del core al perfil TCP;
- handshake básico.

#### `rtstream-quic`
Debe contener:
- solo el mapping a QUIC;
- ninguna redefinición del header;
- pruebas de integración futuras.

### 4.2 Reglas de implementación
- usar `to_be_bytes()` / `from_be_bytes()`;
- no confiar en `#[repr(C)]` para el wire format;
- modelar errores con `Result`;
- mantener el core sin dependencia de I/O cuando sea posible.

### 4.3 Estructura sugerida
```text
rust/
├── rtstream-core/
│   ├── Cargo.toml
│   └── src/
│       ├── lib.rs
│       └── header.rs
├── rtstream-tcp/
│   ├── Cargo.toml
│   └── src/
│       └── lib.rs
└── rtstream-quic/
    ├── Cargo.toml
    └── src/
        └── lib.rs
```

## 5. Orden recomendado de trabajo

1. congelar la spec v0;
2. portar header y parser;
3. agregar tests cruzados con fixtures;
4. portar fragmentación y reensamblado;
5. portar handshake TCP mínimo;
6. recién después diseñar el crate QUIC.

## 6. Estrategia de interoperabilidad

Una forma sana de validar ports es usar los mismos fixtures:

- header válido serializado;
- headers inválidos;
- payload fragmentado;
- secuencias y ACKs esperados.

La idea es que Python, C y Rust acepten y rechacen exactamente los mismos casos.

## 7. Meta práctica

El objetivo del port no es “traducir línea por línea”, sino lograr:

- mismo contrato;
- misma semántica;
- mismas validaciones;
- mismo comportamiento interoperable.
