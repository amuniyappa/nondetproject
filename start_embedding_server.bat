@echo off
title SWERank Embedding Server (Vulkan GPU)
echo ========================================================
echo Starting SWERank Embedding Server on GPU (Vulkan)...
echo Endpoint: http://127.0.0.1:8080/v1/embeddings
echo Context Size: 16,384 tokens
echo.
echo NOTE: Make sure the model is EJECTED in LM Studio first
echo so that your 16GB GPU VRAM is completely free!
echo ========================================================
echo.

cd /d "C:\Users\qazer\.lmstudio\extensions\backends\llama.cpp-win-x86_64-vulkan-avx2-2.79.0"

llama-server.exe -m "E:\models\SWERank\SWERankEmbed-Large-GGUF\SWERankEmbed-Large-Q8_0.gguf" --embedding -ngl 29 --port 8080 -c 16384 --host 0.0.0.0

pause
