#ifndef RTSTREAM_PROTOCOL_H
#define RTSTREAM_PROTOCOL_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RTSTREAM_MAGIC_0 'R'
#define RTSTREAM_MAGIC_1 'T'
#define RTSTREAM_MAGIC_2 'S'
#define RTSTREAM_MAGIC_3 '1'

#define RTSTREAM_VERSION 1
#define RTSTREAM_HEADER_SIZE 40

enum rtstream_packet_type {
    RTSTREAM_HELLO = 1,
    RTSTREAM_WELCOME = 2,
    RTSTREAM_OPEN_CHANNEL = 3,
    RTSTREAM_OPEN_STREAM = 4,
    RTSTREAM_DATA = 5,
    RTSTREAM_ACK = 6,
    RTSTREAM_HEARTBEAT = 7,
    RTSTREAM_CLOSE_STREAM = 8,
    RTSTREAM_CLOSE_SESSION = 9,
    RTSTREAM_ERROR = 10
};

enum rtstream_flags {
    RTSTREAM_ACK_REQUIRED = 0x01,
    RTSTREAM_RELIABLE = 0x02,
    RTSTREAM_ORDERED = 0x04,
    RTSTREAM_FIRST_FRAGMENT = 0x08,
    RTSTREAM_LAST_FRAGMENT = 0x10
};

struct rtstream_header {
    uint8_t version;
    uint8_t flags;
    uint8_t packet_type;
    uint8_t header_len;
    uint32_t session_id;
    uint16_t channel_id;
    uint16_t stream_id;
    uint32_t sequence;
    uint32_t ack;
    uint16_t frag_index;
    uint16_t frag_count;
    uint64_t timestamp_us;
    uint32_t payload_len;
};

int rtstream_header_validate(const struct rtstream_header *header);
int rtstream_header_pack(const struct rtstream_header *header, uint8_t out[RTSTREAM_HEADER_SIZE]);
int rtstream_header_unpack(const uint8_t in[RTSTREAM_HEADER_SIZE], struct rtstream_header *header);
const char *rtstream_packet_type_name(uint8_t packet_type);

#ifdef __cplusplus
}
#endif

#endif /* RTSTREAM_PROTOCOL_H */
