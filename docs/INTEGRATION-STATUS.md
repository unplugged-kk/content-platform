# Integration Status

Updated: 2026-12-07

| Integration | Status | Mode | Notes |
|---|---|---|---|
| Creative Engineering Hub (`ceh-video-factory-catalog/2`) | **Implemented (Fail-Closed)** | Opt-in read-only | `packages/ceh_catalog/` verifies schema, SHA256 digest, licences, and compatibility. Current upstream catalog is valid & empty (`entries: []`); Reel Factory degrades gracefully to native capabilities. |
| Video Factory (`~/git/video-factory`) | **Adapter Bridge Implemented** | Read-only | `HyperFramesRendererAdapter` detects local Video Factory / HyperFrames availability without mutating VF configs or pins. Native `FFmpegRendererAdapter` handles local rendering out of the box. |
| FFmpeg / ffprobe | **Live & Verified** | Native local | Installed at `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`. Renders real 1080x1920 H.264/AAC MP4s and runs technical/audio/visual QA. |
| Local TTS (macOS `say` / FFmpeg tone fallback) | **Live & Verified** | Native local | Pluggable `TTSProvider` interface. Kokoro adapter stubbed for local deployment; Odia/Indic TTS remains unverified until CEH evaluation. |
| Instagram Graph API | **Adapter Implemented (Mock-Tested)** | Disabled by default | Requires explicit user OAuth token (`REEL_FACTORY_INSTAGRAM_ACCESS_TOKEN`), account ID, and version-bound human approval. Live publishing is never run in automated tests. |
| YouTube Shorts | **Interface Ready (Planned)** | Planned | `PlatformAdapter` ABC supports adding YouTube without changing core workflows. |
| ContentForge | **Boundary Documented** | Loose coupling | Respects ContentForge as source-of-truth for multi-channel editorial research & Jev decisions. |
| Agent Reach | **Boundary Documented** | Local-agent-only | Not dispatched server-side. |
