// SPDX-License-Identifier: BSD-2-Clause-Patent
// The two decoder IDs published by UniXNU's QcomIris VtHost::decoderList.
#pragma once
#include <stdint.h>
namespace a33video {
struct Codec { uint32_t fourcc; const char *vtId; };
constexpr Codec codecs[] = {
    {0x61766331U,"com.unixnu.videodecoder.iris.avc"},
    {0x68766331U,"com.unixnu.videodecoder.iris.hevc"}
};
inline const Codec *findByFourcc(uint32_t type) {
    for (const auto &entry: codecs) if (entry.fourcc==type) return &entry;
    return nullptr;
}
}
