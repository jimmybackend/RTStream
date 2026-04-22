pub const MAGIC: [u8; 4] = *b"RTS1";
pub const VERSION: u8 = 1;
pub const HEADER_SIZE: usize = 40;

pub const ACK_REQUIRED: u8 = 0x01;
pub const RELIABLE: u8 = 0x02;
pub const ORDERED: u8 = 0x04;
pub const FIRST_FRAGMENT: u8 = 0x08;
pub const LAST_FRAGMENT: u8 = 0x10;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub enum PacketType {
    Hello = 1,
    Welcome = 2,
    OpenChannel = 3,
    OpenStream = 4,
    Data = 5,
    Ack = 6,
    Heartbeat = 7,
    CloseStream = 8,
    CloseSession = 9,
    Error = 10,
}

#[derive(Debug)]
pub enum RtStreamError {
    InvalidMagic,
    UnsupportedVersion(u8),
    InvalidHeaderLen(u8),
    InvalidFragmentCount,
    InvalidFragmentIndex { frag_index: u16, frag_count: u16 },
    BufferTooSmall,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RtHeaderV1 {
    pub version: u8,
    pub flags: u8,
    pub packet_type: u8,
    pub header_len: u8,
    pub session_id: u32,
    pub channel_id: u16,
    pub stream_id: u16,
    pub sequence: u32,
    pub ack: u32,
    pub frag_index: u16,
    pub frag_count: u16,
    pub timestamp_us: u64,
    pub payload_len: u32,
}

impl RtHeaderV1 {
    pub fn validate(&self) -> Result<(), RtStreamError> {
        if self.version != VERSION {
            return Err(RtStreamError::UnsupportedVersion(self.version));
        }
        if self.header_len != HEADER_SIZE as u8 {
            return Err(RtStreamError::InvalidHeaderLen(self.header_len));
        }
        if self.frag_count == 0 {
            return Err(RtStreamError::InvalidFragmentCount);
        }
        if self.frag_index >= self.frag_count {
            return Err(RtStreamError::InvalidFragmentIndex {
                frag_index: self.frag_index,
                frag_count: self.frag_count,
            });
        }
        Ok(())
    }

    pub fn encode(&self) -> Result<[u8; HEADER_SIZE], RtStreamError> {
        self.validate()?;
        let mut out = [0u8; HEADER_SIZE];
        out[0..4].copy_from_slice(&MAGIC);
        out[4] = self.version;
        out[5] = self.flags;
        out[6] = self.packet_type;
        out[7] = self.header_len;
        out[8..12].copy_from_slice(&self.session_id.to_be_bytes());
        out[12..14].copy_from_slice(&self.channel_id.to_be_bytes());
        out[14..16].copy_from_slice(&self.stream_id.to_be_bytes());
        out[16..20].copy_from_slice(&self.sequence.to_be_bytes());
        out[20..24].copy_from_slice(&self.ack.to_be_bytes());
        out[24..26].copy_from_slice(&self.frag_index.to_be_bytes());
        out[26..28].copy_from_slice(&self.frag_count.to_be_bytes());
        out[28..36].copy_from_slice(&self.timestamp_us.to_be_bytes());
        out[36..40].copy_from_slice(&self.payload_len.to_be_bytes());
        Ok(out)
    }

    pub fn decode(input: &[u8]) -> Result<Self, RtStreamError> {
        if input.len() < HEADER_SIZE {
            return Err(RtStreamError::BufferTooSmall);
        }
        if input[0..4] != MAGIC {
            return Err(RtStreamError::InvalidMagic);
        }

        let header = Self {
            version: input[4],
            flags: input[5],
            packet_type: input[6],
            header_len: input[7],
            session_id: u32::from_be_bytes(input[8..12].try_into().unwrap()),
            channel_id: u16::from_be_bytes(input[12..14].try_into().unwrap()),
            stream_id: u16::from_be_bytes(input[14..16].try_into().unwrap()),
            sequence: u32::from_be_bytes(input[16..20].try_into().unwrap()),
            ack: u32::from_be_bytes(input[20..24].try_into().unwrap()),
            frag_index: u16::from_be_bytes(input[24..26].try_into().unwrap()),
            frag_count: u16::from_be_bytes(input[26..28].try_into().unwrap()),
            timestamp_us: u64::from_be_bytes(input[28..36].try_into().unwrap()),
            payload_len: u32::from_be_bytes(input[36..40].try_into().unwrap()),
        };
        header.validate()?;
        Ok(header)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn header_roundtrip() {
        let header = RtHeaderV1 {
            version: VERSION,
            flags: ACK_REQUIRED | RELIABLE,
            packet_type: PacketType::Data as u8,
            header_len: HEADER_SIZE as u8,
            session_id: 100,
            channel_id: 1,
            stream_id: 7,
            sequence: 42,
            ack: 41,
            frag_index: 0,
            frag_count: 1,
            timestamp_us: 123456789,
            payload_len: 1024,
        };

        let encoded = header.encode().unwrap();
        let decoded = RtHeaderV1::decode(&encoded).unwrap();
        assert_eq!(decoded, header);
    }
}
