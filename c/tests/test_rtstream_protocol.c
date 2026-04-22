#include "rtstream_protocol.h"

#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    struct rtstream_header original;
    struct rtstream_header parsed;
    uint8_t buffer[RTSTREAM_HEADER_SIZE];

    memset(&original, 0, sizeof(original));
    original.version = RTSTREAM_VERSION;
    original.flags = RTSTREAM_ACK_REQUIRED | RTSTREAM_RELIABLE;
    original.packet_type = RTSTREAM_DATA;
    original.header_len = RTSTREAM_HEADER_SIZE;
    original.session_id = 100;
    original.channel_id = 1;
    original.stream_id = 7;
    original.sequence = 42;
    original.ack = 41;
    original.frag_index = 0;
    original.frag_count = 1;
    original.timestamp_us = 123456789ULL;
    original.payload_len = 1024;

    assert(rtstream_header_pack(&original, buffer) == 0);
    assert(rtstream_header_unpack(buffer, &parsed) == 0);
    assert(parsed.version == original.version);
    assert(parsed.flags == original.flags);
    assert(parsed.packet_type == original.packet_type);
    assert(parsed.header_len == original.header_len);
    assert(parsed.session_id == original.session_id);
    assert(parsed.channel_id == original.channel_id);
    assert(parsed.stream_id == original.stream_id);
    assert(parsed.sequence == original.sequence);
    assert(parsed.ack == original.ack);
    assert(parsed.frag_index == original.frag_index);
    assert(parsed.frag_count == original.frag_count);
    assert(parsed.timestamp_us == original.timestamp_us);
    assert(parsed.payload_len == original.payload_len);

    printf("rtstream C header test: OK\n");
    return 0;
}
