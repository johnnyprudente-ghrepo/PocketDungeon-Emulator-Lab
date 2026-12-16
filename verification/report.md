# Pocket Dungeon reference validation

Mode: static

| Check | Status | Detail |
|---|---|---|
| ROM SHA-256 | PASS | ffcfedbf65e6baa365a1b3ef853bc0239f53bec9794829d502153b0505ba97c9 |
| ROM size | PASS | 32768 |
| Nintendo logo | PASS | 48-byte header logo |
| CGB compatibility | PASS | 0x80 |
| Header checksum | PASS | 0xc |
| Global checksum | PASS | 8e76 |
| Runtime checks | SKIP | Static-only mode or invalid ROM |

## Diagnostics
```json
{}
```

Host FPS is emulator throughput, not game movement speed. OAM statistics are diagnostic, not proof of transparency or absence of flicker.
