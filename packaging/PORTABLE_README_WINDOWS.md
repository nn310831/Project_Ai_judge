# AI Judge Windows preview — 0.1.0-e2e1d

This is a Windows x64/arm64 research preview. It requires Windows 10/11 and the Microsoft Edge WebView2 Runtime. PostgreSQL, Ollama, the target model, Judge credentials, and the complete AffordRank model directory remain external prerequisites. The package does not install services, download weights, or silently enable mock mode.

Run `AI Judge.exe` from the extracted `AI Judge` directory. Configure the PostgreSQL URL, authorized Ollama base URL, AffordRank model directory, device, precision, CUDA index, token limit, and hardware profile in the local settings screen. Database migrations are explicit:

```powershell
& ".\AI Judge.exe" --migrate
```

The default user data directory is `%LOCALAPPDATA%\AI Judge`. Settings are private to the Windows user. Close the app before replacing it; uninstalling the app does not delete PostgreSQL data, model files, evaluation records, or local settings. The package is not code-signed in this development build; Windows SmartScreen may require an explicit per-file allow action after verifying the SHA-256 checksum.

The Windows desktop path is implemented and statically checked on macOS, but WebView2, Windows process lifecycle, GPU/CUDA, and formal AffordRank acceptance require a real Windows machine. This preview must not be described as formally validated on Windows until that verification is recorded.
