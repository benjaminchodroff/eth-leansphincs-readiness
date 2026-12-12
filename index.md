---
title: Ethereum leanSPHINCS signing readiness
---

# Ethereum leanSPHINCS signing readiness

> **Research notes, not advice.** Compiled from public sources as of 12 December 2026, with estimates marked as such. Vendor capabilities change quickly and some claims could not be verified. Not investment, security or procurement advice. Related prototype code is experimental, non-production and has not been security reviewed. Corrections welcome through GitHub issues.

Which wallets and signing systems could sign post-quantum Ethereum transactions today, and what would it take?
This page tracks readiness for **leanSPHINCS**, the stateless hash-based signature (Keccak-256, 32-byte public key,
7,740-byte signature as verified by the hegota-devnet-0 client) carried in **EIP-8141 frame transactions**, with
**EIP-7851** used to switch off an account's ECDSA key.

- [Retail wallets](retail.html): hardware and software wallets, and projects that have shown post-quantum Ethereum signing.
- [Institutional signing infrastructure](institutional.html): custody providers, HSMs, hyperscaler key services and confidential computing, and MPC.

## Summary (12 December 2026)

- No retail wallet, custodian, HSM or cloud key service signs leanSPHINCS today. Products that ship SLH-DSA use the FIPS 205
  parameter sets (SHA-2 or SHAKE), which cannot produce leanSPHINCS signatures.
- Hash-based signing is feasible on mainstream hardware wallets but slow: tens of seconds per signature. Memory is rarely the limit;
  speed, where the seed is held, and whether the vendor ships the firmware or app are.
- MPC does not carry over: efficient threshold signing of SPHINCS-family schemes remains a research problem. Practical institutional
  options are multisig of several post-quantum keys, secret-shared seeds rebuilt inside an HSM or enclave, or pairing a
  leanSPHINCS signature with an existing approval key.
- The specifications are still moving: the EIP-8141 text and the devnet client use different leanSPHINCS parameter sets.
  Tables here state which one they assume.

## License

Text licensed under [CC BY 4.0](LICENSE). Copyright (c) 2026 Benjamin Evans Chodroff. Sources are cited in each table.
