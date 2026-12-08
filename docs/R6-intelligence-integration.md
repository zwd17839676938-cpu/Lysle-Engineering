# R6 intelligence integration candidate

Status: interface mapping verified against fixed upstream source, not a running integration.

- AnythingLLM: Mintplex-Labs/anything-llm@6addb45d6659a573e35d7b33794d2e9e81c7e0ba
  - docker/.env.example (blob 3f4e38752ea51377ad4688a5980cc3572cc4b6ff)
  - server/utils/AiProviders/genericOpenAi/index.js (blob 8720807dc08ce7eab54e47c16c33c5948e4de907)
  - LLM_PROVIDER=generic-openai; GENERIC_OPEN_AI_BASE_PATH points to an authorized private endpoint ending in /v1; model preference and context limit must match the selected model; API key supplied only through authorized local secret storage.
- llama.cpp: ggml-org/llama.cpp@0a59041a37667478c8dd35f5b37ed264455372ef
  - tools/server/README.md (blob fc295641db95dba004a9b3a8db3c9be918770ddb)
  - Native OpenAI-compatible API; host must be restricted to the private service network. Do not restore the removed host-gateway mapping just to connect services.
- Android sample: examples/llama.android; minSdk 33, compileSdk 36, arm64-v8a and x86_64, NDK 29.0.13113456, Gradle 8.14.3, CMake 3.31.6, Java 17. Unmodified debug candidate only. Upstream manifest allowBackup=true; not approved for personal data. No production signing.
- Pending: choose a model with verified license, revision and file hash; prove inference and actual integration; enforce security gateway, network and file boundaries; perform Android install and offline inference on Owner's device.
- No production credentials, model weights, user records or original functional code added. No complete requirement acceptance claimed.
