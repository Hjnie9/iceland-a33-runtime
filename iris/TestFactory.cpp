// SPDX-License-Identifier: BSD-2-Clause-Patent
// Native unit test. Use CoreFoundation for real and a recording selector instead of a decoder.
#define VTSelectAndCreateVideoDecoderInstance TestSelect
#include "IcelandVideoService.cpp"
#include <cassert>
#include <cstdio>

static unsigned calls;
static bool reject;
extern "C" OSStatus TestSelect(CMVideoCodecType type, CFAllocatorRef, CFDictionaryRef spec,
                               VTVideoDecoderRef *out) {
    ++calls;
    assert(out && CFDictionaryGetCount(spec)==1);
    auto id=CFDictionaryGetValue(spec,kVTVideoDecoderSpecification_DecoderID);
    assert(id && CFEqual(id,type==0x61766331u ?
        CFSTR("paravirtualized:com.unixnu.videodecoder.iris.avc") :
        CFSTR("paravirtualized:com.unixnu.videodecoder.iris.hevc")));
    if(reject)return kVTCouldNotFindVideoDecoderErr;
    *out=CFRetain(CFSTR("test handle"));
    return 0;
}

int main(){
    VTVideoDecoderRef d=nullptr;
    assert(IcelandVideoServiceCreateInstance(0,kCFAllocatorDefault,nullptr)==kVTParameterErr);
    const uint32_t bad[]={0,0x61763031u,0x76703039u,0x68657631u};
    for(auto type:bad) {
        assert(IcelandVideoServiceCreateInstance(type,kCFAllocatorDefault,&d)==kVTCouldNotFindVideoDecoderErr);
        assert(!d && !calls);
    }
    for(const auto &codec:a33video::codecs) {
        reject=false;
        assert(!IcelandVideoServiceCreateInstance(codec.fourcc,kCFAllocatorDefault,&d) && d);
        CFRelease(d);
        d=nullptr;
        reject=true;
        assert(IcelandVideoServiceCreateInstance(codec.fourcc,kCFAllocatorDefault,&d)==kVTCouldNotFindVideoDecoderErr && !d);
    }
    assert(calls==4);
    puts("PASS actual CoreFoundation matching, AVC and HEVC routing, other codecs, missing decoder, null output");
}
