# Interoperabilidad

Este directorio debe reunir los casos de compatibilidad entre implementaciones.

Objetivo mínimo de la v0:

- Python ↔ Python
- Python ↔ C (header fixtures)
- Python ↔ Rust (header fixtures)
- C ↔ Rust (header fixtures)

Casos que conviene cubrir:

1. handshake válido;
2. header con `magic` inválido;
3. `header_len` inválido;
4. `frag_count = 0`;
5. `frag_index >= frag_count`;
6. DATA fragmentado y reensamblado;
7. ACK de secuencia correcta;
8. cierre de sesión.
