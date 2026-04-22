use rtstream_core::{RtHeaderV1, HEADER_SIZE};

/// Perfil TCP mínimo de referencia.
///
/// Este crate aún no implementa handshake completo ni runtime async.
/// Su función actual es dejar el punto de entrada correcto para:
/// - lectura exacta de header;
/// - validación del framing;
/// - separación entre transporte TCP y core del protocolo.
pub fn decode_header_from_slice(input: &[u8]) -> Result<RtHeaderV1, String> {
    if input.len() < HEADER_SIZE {
        return Err(format!(
            "buffer insuficiente: {} < {}",
            input.len(),
            HEADER_SIZE
        ));
    }
    RtHeaderV1::decode(&input[..HEADER_SIZE]).map_err(|err| format!("{err:?}"))
}
