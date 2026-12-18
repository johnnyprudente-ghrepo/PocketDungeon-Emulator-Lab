# Frozen Test013-B development baseline

Owner approved Test013-B in the request to compile Test013-C. Manual observation: opening screen looks good; Continue had not yet been a gameplay restoration feature. The accepted title and menu are frozen, and the real Continue implementation is introduced only in the separate C ROM.

Exact accepted B cartridge SHA-256:

    ddbda9aab660b6dae4f309968985cf4e2ad2b8e14b063e099bece504846f9ea1

The immutable 64 KiB baseline is included in the C release ZIP for reproducibility. The prior GitHub deployment resides in phase70b, unchanged; Phase C's CI verifies that B, A, and all 49 frozen Phase 6.3.3 files match their existing checksums, and reruns the B menu and A/B probe tests using the exact original ROMs. The new candidate is verified separately.

Two historical checks still need manual confirmation: Slime King and Inferno Dragon near all four arena walls. The automated edge diagnostics remain in the frozen suite.
