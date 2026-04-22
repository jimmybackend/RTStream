#include "rtstream_protocol.h"

#include <string.h>

static void put_u16_be(uint8_t *out, uint16_t value) {
    out[0] = (uint8_t)((value >> 8) & 0xff);
    out[1] = (uint8_t)(value & 0xff);
}

static void put_u32_be(uint8_t *out, uint32_t value) {
    out[0] = (uint8_t)((value >> 24) & 0xff);
    out[1] = (uint8_t)((value >> 16) & 0xff);
    out[2] = (uint8_t)((value >> 8) & 0xff);
    out[3] = (uint8_t)(value & 0xff);
}

static void put_u64_be(uint8_t *out, uint64_t value) {
    out[0] = (uint8_t)((value >> 56) & 0xff);
    out[1] = (uint8_t)((value >> 48) & 0xff);
    out[2] = (uint8_t)((value >> 40) & 0xff);
    out[3] = (uint8_t)((value >> 32) & 0xff);
    out[4] = (uint8_t)((value >> 24) & 0xff);
    out[5] = (uint8_t)((value >> 16) & 0xff);
    out[6] = (uint8_t)((value >> 8) & 0xff);
    out[7] = (uint8_t)(value & 0xff);
}

static uint16_t get_u16_be(const uint8_t *in) {
    return (uint16_t)(((uint16_t)in[0] << 8) | (uint16_t)in[1]);
}

static uint32_t get_u32_be(const uint8_t *in) {
    return ((uint32_t)in[0] << 24) |
           ((uint32_t)in[1] << 16) |
           ((uint32_t)in[2] << 8) |
           (uint32_t)in[3];
}

static uint64_t get_u64_be(const uint8_t *in) {
    return ((uint64_t)in[0] << 56) |
           ((uint64_t)in[1] << 48) |
           ((uint64_t)in[2] << 40) |
           ((uint64_t)in[3] << 32) |
           ((uint64_t)in[4] << 24) |
           ((uint64_t)in[5] << 16) |
           ((uint64_t)in[6] << 8) |
           (uint64_t)in[7];
}

int rtstream_header_validate(const struct rtstream_header *header) {
    if (header == NULL) {
        return -1;
    }
    if (header->version != RTSTREAM_VERSION) {
        return -2;
    }
    if (header->header_len != RTSTREAM_HEADER_SIZE) {
        return -3;
    }
    if (header->frag_count == 0) {
        return -4;
    }
    if (header->frag_index >= header->frag_count) {
        return -5;
    }
    return 0;
}

int rtstream_header_pack(const struct rtstream_header *header, uint8_t out[RTSTREAM_HEADER_SIZE]) {
    if (rtstream_header_validate(header) != 0 || out == NULL) {
        return -1;
    }

    out[0] = RTSTREAM_MAGIC_0;
    out[1] = RTSTREAM_MAGIC_1;
    out[2] = RTSTREAM_MAGIC_2;
    out[3] = RTSTREAM_MAGIC_3;
    out[4] = header->version;
    out[5] = header->flags;
    out[6] = header->packet_type;
    out[7] = header->header_len;
    put_u32_be(&out[8], header->session_id);
    put_u16_be(&out[12], header->channel_id);
    put_u16_be(&out[14], header->stream_id);
    put_u32_be(&out[16], header->sequence);
    put_u32_be(&out[20], header->ack);
    put_u16_be(&out[24], header->frag_index);
    put_u16_be(&out[26], header->frag_count);
    put_u64_be(&out[28], header->timestamp_us);
    put_u32_be(&out[36], header->payload_len);

    return 0;
}

int rtstream_header_unpack(const uint8_t in[RTSTREAM_HEADER_SIZE], struct rtstream_header *header) {
    if (in == NULL || header == NULL) {
        return -1;
    }

    if (in[0] != RTSTREAM_MAGIC_0 ||
        in[1] != RTSTREAM_MAGIC_1 ||
        in[2] != RTSTREAM_MAGIC_2 ||
        in[3] != RTSTREAM_MAGIC_3) {
        return -2;
    }

    memset(header, 0, sizeof(*header));
    header->version = in[4];
    header->flags = in[5];
    header->packet_type = in[6];
    header->header_len = in[7];
    header->session_id = get_u32_be(&in[8]);
    header->channel_id = get_u16_be(&in[12]);
    header->stream_id = get_u16_be(&in[14]);
    header->sequence = get_u32_be(&in[16]);
    header->ack = get_u32_be(&in[20]);
    header->frag_index = get_u16_be(&in[24]);
    header->frag_count = get_u16_be(&in[26]);
    header->timestamp_us = get_u64_be(&in[28]);
    header->payload_len = get_u32_be(&in[36]);

    return rtstream_header_validate(header);
}

const char *rtstream_packet_type_name(uint8_t packet_type) {
    switch (packet_type) {
        case RTSTREAM_HELLO:
            return "HELLO";
        case RTSTREAM_WELCOME:
            return "WELCOME";
        case RTSTREAM_OPEN_CHANNEL:
            return "OPEN_CHANNEL";
        case RTSTREAM_OPEN_STREAM:
            return "OPEN_STREAM";
        case RTSTREAM_DATA:
            return "DATA";
        case RTSTREAM_ACK:
            return "ACK";
        case RTSTREAM_HEARTBEAT:
            return "HEARTBEAT";
        case RTSTREAM_CLOSE_STREAM:
            return "CLOSE_STREAM";
        case RTSTREAM_CLOSE_SESSION:
            return "CLOSE_SESSION";
        case RTSTREAM_ERROR:
            return "ERROR";
        default:
            return "UNKNOWN";
    }
}
