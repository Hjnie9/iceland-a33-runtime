// SPDX-License-Identifier: BSD-2-Clause-Patent
// Adapted for OPD2513 from Erhai, copyright 2026 yzddMr6 and contributors. See LICENSE.erhai.
// A decoder VTDecoderXPCService, which decodes for sandboxed clients, can select: the service skips the VPU's in-process-only
// paravirtualized decoders unless a specification names one (_vtFilterRegistryItemByCodecTypeAndVideoDecoderSpecification,
// 26C5035r), as this factory does.
#include <CoreFoundation/CoreFoundation.h>
#include <CoreMedia/CMFormatDescription.h>
#include <VideoToolbox/VTErrors.h>
#include "IrisCodecs.h"

typedef CFTypeRef VTVideoDecoderRef;

extern "C" {
extern const CFStringRef kVTVideoDecoderSpecification_DecoderID;
OSStatus VTSelectAndCreateVideoDecoderInstance(CMVideoCodecType codecType, CFAllocatorRef allocator,
                                               CFDictionaryRef specification, VTVideoDecoderRef *decoderOut);

// The CMFactoryFunction of every entry in Info.plist.
OSStatus IcelandVideoServiceCreateInstance(CMVideoCodecType codecType, CFAllocatorRef allocator, VTVideoDecoderRef *decoderOut)
{
    if (!decoderOut) return kVTParameterErr;
    *decoderOut = nullptr;
    const auto *codec = a33video::findByFourcc(codecType);
    if (!codec)
        return kVTCouldNotFindVideoDecoderErr;
    // The registry ID VideoToolbox gives a decoder the host lists (_vtLoadParavirtualizedVideoDecoders, 26C5035r).
    CFStringRef id = CFStringCreateWithFormat(allocator, nullptr, CFSTR("paravirtualized:%s"), codec->vtId);
    if (!id)
        return kVTAllocationFailedErr;
    const void *key = kVTVideoDecoderSpecification_DecoderID, *value = id;
    CFDictionaryRef specification = CFDictionaryCreate(allocator, &key, &value, 1, &kCFTypeDictionaryKeyCallBacks,
                                                       &kCFTypeDictionaryValueCallBacks);
    CFRelease(id);
    if (!specification)
        return kVTAllocationFailedErr;
    OSStatus status = VTSelectAndCreateVideoDecoderInstance(codecType, allocator, specification, decoderOut);
    CFRelease(specification);
    return status;
}
}
