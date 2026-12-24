# Iceland Iris video plug-in

A build-only port of [Erhai's VideoToolbox factory](https://github.com/yzddmr6/onepluspad-2pro-macos/tree/f28ed30f854dd3304d0c65c71bffe3bf76ce8f70/userland/video-service) for the two decoder identifiers of UniXNU QcomIris. The host lists AVC and HEVC at priority 400. This service is rated 300. It delegates to the system selector and propagates a missing decoder. It has no hardware access, fallback software codec, installation step or login service.

The unit test uses a recording selector on a macOS build runner. Real decoding and discovery on the target OS are unverified. Keep this artifact separate from the system volume until integration testing. See LICENSE.erhai.
