/// Este crate queda intencionalmente ligero en la base inicial.
///
/// Objetivo:
/// - documentar que RTStream/QUIC debe reutilizar el mismo header y semántica;
/// - impedir que futuras implementaciones redefinan el protocolo;
/// - servir como punto natural para integrar una librería QUIC real.
///
/// Diseño esperado:
/// - un stream de control QUIC para HELLO/WELCOME/ACK/ERROR;
/// - uno o más streams QUIC para data RTStream;
/// - mismo parser de header proveniente de rtstream-core;
/// - ninguna criptografía propia.
pub const DESIGN_STATUS: &str = "placeholder";
