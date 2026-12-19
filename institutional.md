> **Research notes, not advice.** Compiled from public sources as of 12 December 2026, with estimates marked as such. Vendor capabilities change quickly and some claims could not be verified. Not investment, security or procurement advice. Related prototype code is experimental, non-production and has not been security reviewed. Corrections welcome through GitHub issues.

# Institutional signing infrastructure: readiness for leanSPHINCS on Ethereum

As of: 2026-12-12

> **Update, 19 December 2026.** Added layer 2 networks (section 6) and centralized exchanges (section 7). Not possible now needs the vendor's own documented statement; Qredo moves to Not implemented, with a note that it is likely not possible.
>
> **Update, 14 December 2026.** Statuses were revised with new research (sources 90–115): an Unknown status was added, Not possible is kept for hard limits, and MPC is grouped by vendor. Where the tables below differ, the page built from `build/data.py` is current.

## Scope and method

This table covers wholesale and institutional signing infrastructure: custody and wallet-infrastructure providers, HSM vendors, hyperscaler key services and confidential computing, and MPC vendors and research. It asks one question per product: could it produce a leanSPHINCS signature for an EIP-8141 frame transaction (type 0x06) on an account whose ECDSA key has been switched off with EIP-7851 [1][2]?

Signer requirements used in this review:

- About 250,000 to 500,000 Keccak-f[1600] permutations per signature (about 3 billion instructions on a Cortex-M33 with optimized code and a cache).
- A few KB of RAM; 7,740-byte signature; 32-byte public key.
- Stateless (no counter), with a cap of 2^30 signatures per key.
- Deterministic key derivation from a seed.
- Keccak-256 based, so it is not one of the FIPS 205 SLH-DSA parameter sets. An HSM that ships SLH-DSA does not, by that fact, support leanSPHINCS.

Note on the specification: these parameters are what the hegota-devnet-0 client (`ethpandaops/geth:hegota-devnet-0`) verified at `LEANSPHINCS_VERIFIER` until 14 December 2026, matching leanVM commit `f26be5b1`, and what the Daisugi devnet still uses; this was confirmed first hand by migrating accounts and sending leanSPHINCS-signed transactions on a local devnet (December 2026). From geth commit `8baec94` (14 December) hegota-devnet-0 verifies the EIP-8141 profile described below, and that devnet is now public, so it is the place to test. They also match public reporting of the Ethereum Foundation specification (stateless, derived from SLH-DSA, WOTS+C, Keccak-256, 32-byte public key, 7,740-byte signature) [4]. The live EIP-8141 draft text fetched on 2026-12-12 uses a different encoding. Its verifier table lists two protocol verifiers, `SECP256K1_VERIFIER` and `LEANSPHINCS_VERIFIER`. The leanSPHINCS entry is a 36-byte public key plus a 5,646-byte signature, with per-key limits of 340,000 (standard profile) or 32,610,000 (automated profile) signatures and verification at a constant 830 Keccak-f[1600] permutations. A `P256_VERIFIER` is named in one passage but is not in the verifier table [1]. EIP-8288 (draft, June 2026) adds a leanSPHINCS dependency-verification mode for STARK aggregation [3]. The parameters are still moving. The conclusions below do not depend on the exact parameter set: any variant needs hundreds of thousands of secret-dependent Keccak calls inside the signer's security boundary.

Sources and limits:

- Sources are vendor documentation, NIST CMVP/CAVP listings, vendor blogs and press releases, IACR ePrint and arXiv papers, and trade press, preferring 2025-2026. Secondary sources and anything older than 2025 are marked in the source list.
- Several vendor pages refused automated fetches. Where a claim rests only on search-engine excerpts or secondary coverage, the source list says so.
- No vendor was contacted. Nothing was tested on hardware.

Assessment levels for theoretical leanSPHINCS support:

- **Native**: ships leanSPHINCS (or a bit-compatible Keccak-based SPHINCS variant) as a built-in signing mechanism today.
- **Custom code possible**: a customer or integrator can run its own code inside the security boundary (HSM firmware module, enclave, confidential VM), so the seed never leaves the boundary. Engineering and, for HSMs, certification work is still needed.
- **Wrapper only**: the product cannot compute leanSPHINCS. It can still protect the seed (for example, wrap it and release it only to an attested enclave) or act as an additional policy or co-signing key (secp256k1, P-256 or ML-DSA) next to a leanSPHINCS signer that runs elsewhere.
- **No**: no realistic path without a vendor product change, and no useful wrapper role found.

Why standard HSM APIs are not enough: leanSPHINCS signing derives WOTS and FORS secret values from the seed with a keyed hash and then iterates hash chains on them. Driving this through PKCS#11 digest calls would either expose the seed or derived secrets outside the boundary, or need hundreds of thousands of round trips per signature. It has to run as code inside the boundary.

Performance estimate (not measured): a Keccak-f[1600] permutation costs very roughly 1,000 cycles in optimized scalar code on a server core. At 250,000 to 500,000 permutations that is about 0.1 to 0.2 seconds per signature on one core, and less with vectorized multi-lane Keccak. Embedded HSM processors are slower and vendors rarely publish their specifications, so sub-second to several seconds per signature should be assumed until measured.

## 1. Custody and wallet-infrastructure providers

None of these providers ships leanSPHINCS. "P-256" refers to signing with P-256 keys, which is relevant only as a non-PQ EIP-8141 verifier option.

| Provider | Signing architecture | PQ signing shipped | Custom code in boundary | Keccak-256 / SHA-3 | Announced PQ roadmap for chain signing | P-256 | leanSPHINCS | Reason |
|---|---|---|---|---|---|---|---|---|
| Fireblocks | MPC (MPC-CMP); external HSMs via Key Link [5] | None in production. ML-DSA-65 key rotation shown on NEAR mainnet using a software HSM (kryoptic) behind PKCS#11, not MPC [7] | No (closed SaaS) | Keccak-256 used for EVM hashing; not exposed for custom schemes (not verified) | Wallet signing migration through 2027; PQ signing for lattice (ML-DSA) and "hash-based schemes of the kind Bitcoin and Ethereum are evaluating" [6]; active research into PQ threshold schemes, results to be published [5][6] | Not verified | Wrapper only | Could hold a co-signing key in an EIP-8141 account; a hash-based PQ signer would need an HSM path or a new threshold protocol, which its published research plans point toward [5][6] |
| Anchorage Digital | HSM-based, in-house hardware; "developing new HSM hardware" [8] | PQ algorithms "in production" inside HSM infrastructure (schemes not named); quantum-resistant TLS internally [8] | Vendor only (controls its own HSM firmware) [8] | Not stated | Migration tooling for when chains support PQ; benchmarked the four NIST PQ signature algorithms; "Post-Quantum Turnstile" STARK research proposal [8] | Not stated | Custom code possible (vendor only) | Owns HSM firmware, so it could add a Keccak-based SPHINCS signer; no public commitment |
| BitGo | Multisig and MPC; Silence Labs PQ MPC partner [9] | None in production. Simulated PQ MPC transaction (ML-DSA based) with Silence Labs, May 2026 [9] | No | Not stated | Bitcoin quantum-risk tooling (July 2026), explicitly not a substitute for protocol PQ signatures [10] | Not stated | Wrapper only | Current PQ work is lattice MPC, which does not apply to hash-based leanSPHINCS |
| Coinbase Prime / Custody | MPC (CoreKMS, cb-mpc library) [11][14] | None. "PQ-CoreKMS" (post-quantum version of its MPC key management) announced July 2026, first version expected within a year (secondary) [13] | No | cb-mpc has no PQ code [14] | Fallback design: keys encrypted under PQ cryptography and assembled only inside programmable HSMs, for schemes that are not MPC-friendly [11]; asked Bitcoin for MPC-compatible PQ schemes and named SHRINCS (hash-based) for evaluation [12] | Not stated | Wrapper only | Programmable-HSM fallback would fit leanSPHINCS but is not built; no completion date [11] |
| Copper | Proprietary MPC [29] | No public PQ statement found | No | Not stated | None found | Not stated | Wrapper only | MPC-only design; no hash-based path announced |
| Fordefi | MPC; server share in AWS Nitro Enclaves [30] | No public PQ statement found | No customer code | Not stated | None found | Not stated | Wrapper only | Enclave already in the path, but no announced PQ work |
| Ledger Enterprise | Ledger HSMs with client-hosted signing [17] | ML-KEM and ML-DSA as experimental SDK APIs, not in production signing, no side-channel countermeasures yet [17] | Vendor only (Ledger OS apps on Ledger HSMs) | Not stated | Hardened ML-DSA SDK and first PQ hardware accelerator (Ledger Atom) in 2027; analysed SHRINCS (hash-based) [17] | Not stated | Custom code possible (vendor only) | Runs its own secure-element OS; a third party (ZKNOX) has already signed a PQ Ethereum transaction on Ledger hardware [17] |
| Taurus (Taurus-PROTECT) | HSM-based ("built on quantum-ready HSMs"); Thales partner [15] | None on chain; platform "can accommodate" PQ signatures [15] | Depends on underlying HSM (FM-capable models) [15] | Not stated | PQ programme since 2021; says hash-based schemes are "practically impossible" in MPC but supported on HSMs [15]; ML-DSA-B (BLAKE3 variant of ML-DSA) research, Oct 2025 [16] | Not stated | Custom code possible (vendor, via HSM FM) | HSM architecture is the right shape; needs a vendor-built module |
| Komainu | HSM-based, dual-chip, attested firmware [28] | No public PQ statement found | Not stated | Not stated | None found | Not stated | Wrapper only | No public information on custom code |
| Zodia Custody | Not public; being fully acquired by Standard Chartered (2026) (secondary) | No public PQ statement found | Not known | Not known | None found | Not known | Wrapper only | No public architecture detail |
| Cobo | MPC (TSS) [31] | None | No | Not stated | Only an industry-level PQ news item (Oct 2026); no Cobo-specific plan [31] | Not stated | Wrapper only | MPC-only |
| Dfns | Orchestration over MPC, HSM (IBM Crypto Express first) or TEE [20] | "Quantum-safe cryptography support" claimed, algorithms not named [20] | Via customer HSM or TEE option [20] | Not stated | None specific | Not stated | Wrapper only | Could route to an HSM or TEE that runs leanSPHINCS, but would need to add the scheme |
| Turnkey | AWS Nitro Enclaves running QuorumOS [21][89] | None | Yes: "Verifiable Cloud" runs customer code in an attested enclave [21] | Not stated (general-purpose code, so any hash) | None found | P-256 used for API request signing [21]; P-256 wallet keys not verified | Custom code possible | Customer can deploy its own leanSPHINCS signer in an attested Nitro enclave; seed never leaves the enclave |
| Privy | TEE with 2-of-2 Shamir sharing; key rebuilt in enclave memory for each operation [22] | None | No customer code | Not stated | None found | Not verified | Custom code possible (vendor only) | Already follows the "secret-share the seed, rebuild in enclave" pattern that suits hash-based keys; needs the algorithm added |
| Utila | MPC | No public PQ statement found | No | Not stated | None found | Not stated | Wrapper only | MPC-only |
| Qredo (successor) | Qredo entered administration Feb 2024; assets bought by Fusion Labs (Fusionchain) [23] (older source) | None found | n/a | n/a | None found | n/a | No | No active successor custody product with PQ plans found |
| Ripple Custody (Metaco) | Software platform on customer HSMs (Thales, Securosys and others) [25] | None found for custody | Via HSM vendor | Via HSM vendor | XRPL PQ roadmap to 2028, with a prototype PQ custody wallet built with Project Eleven [24] | Via HSM | Wrapper only | Inherits HSM capability; no custody-level PQ signing announced |
| Hex Trust | Securosys Primus X200 HSMs [26]; IBM LinuxONE and Hyper Protect Virtual Servers [27] | No public PQ statement found | Hyper Protect Virtual Servers can host its own code [27] | Securosys lists Keccak [65] | None found | Via HSM | Custom code possible (vendor only) | IBM secure-execution enclaves allow in-house signer code |
| Paxos | Not public | Reports say quantum-resistant HTTPS and API signatures; PQC migration target moved to H1 2027 (secondary) [19] | Not known | Not known | No chain-signing detail [19] | Not known | Wrapper only | No chain-signing PQ detail |
| Gemini Custody | Moved to MPC (Oct 2026) [18] | None found | No | Not stated | None found [18] | Not stated | Wrapper only | MPC-only; its CISO's post-quantum manifesto (2026-12-11) covers fresh addresses on UTXO chains, not Ethereum [152] |
| Safe (multisig infrastructure) | Smart-contract account; owners can be EOAs, ERC-1271 contracts or P-256 passkey signers [32] | None as a Safe module (no Safe-specific PQ module found); third-party PQ verifiers exist (ZKNOX ETHFALCON, ETHDILITHIUM) [88] | Yes: arbitrary verifier contracts as owners | Keccak-256 native in EVM | None found | Yes: WebAuthn/P-256 signer, RIP-7212 precompile where available [32] | Wrapper only (on-chain) | Can require a leanSPHINCS signature plus other owners in one policy; does not hold keys. Under EIP-8141, similar logic can live in VERIFY frames [1] |

## 2. HSM vendors

| Vendor / product | PQ signatures shipped | Validation status | Custom code inside boundary | Keccak-256 / SHA-3 | Blockchain PQ roadmap | P-256 | leanSPHINCS | Reason |
|---|---|---|---|---|---|---|---|---|
| Thales Luna 7 (Network, PCIe) | ML-DSA (pure, pre-hash, external-mu) and HSS/LMS in firmware 7.9.x; no SLH-DSA or XMSS mechanisms listed [51][52] | ML-DSA and HSS flagged FIPS-approved in the 7.9.1 mechanism list [52]. The 7.9 launch said FIPS 140-3 L3 was "in progress" [51]. Luna T-Series (Thales TCT, cert 5450) validated with ML-DSA, ML-KEM, LMS [54] | Yes: Functionality Modules (FM SDK), firmware 7.4+. Enabling FMs is irreversible and blocks cloning from standard partitions and HA clustering. In FIPS mode, non-approved native algorithms are restricted [53] | `CKM_SHA3_256` (approved); `CKM_KECCAK_256` present but not FIPS-approved [52] | BIP32 secp256k1 derivation mechanisms [52]; no PQ blockchain signing roadmap found | Yes | Custom code possible | FM can run Keccak-based SPHINCS code with the seed inside; FM operation has HA and FIPS trade-offs |
| Entrust nShield 5 (5s, 5c) | ML-DSA (pure from v13.7, pre-hash from v13.8); all SLH-DSA variants from v13.8 [56] | CAVP for ML-DSA, ML-KEM, SLH-DSA (Sept 2025) [55]; PQ firmware submitted for updated FIPS 140-3 L3 (completion not verified) | Yes: CodeSafe 5 (C/C++ in the HSM; encrypted application images from v13.8.6 firmware) [57] | SHA-3 listed; Keccak not named [56] | None found | Yes | Custom code possible | CodeSafe can host a leanSPHINCS signer; secp256k1 is "forbidden" in some modes [56], which matters for mixed Ethereum use |
| Utimaco u.trust GP HSM (Se, CSe), Quantum Protect | ML-DSA, LMS/HSS, XMSS/XMSS-MT; SLH-DSA "in progress" [58] | CAVP for LMS, ML-KEM, ML-DSA (Oct 2025) [59]; Se-Series FIPS 140-3 L3 for the hardware, PQ coverage not stated [58] | Yes: CryptoServer SDK for custom firmware modules ("proprietary algorithms") [60] | SHA-3 likely; Keccak not verified | None found | Yes | Custom code possible | SDK designed for exactly this kind of extension |
| Marvell LiquidSecurity 2 | ML-DSA keygen, sign and verify (CAVP A8465, first validated 2026-06-03) [61] | CAVP only; no FIPS 140-3 module certificate covering PQ found [61][62] | No public customer SDK found | Not verified | None found | Yes | No | Sold mainly as the engine behind cloud HSM services; no customer code path |
| Securosys Primus (X, E, CyberVault; CloudHSM) | ML-DSA, SLH-DSA, HSS-LMS, XMSS [63] | Vendor states PQ under FIPS or Common Criteria for certified firmware v3.x [63]; "NIST certification" (CAVP) for ML-KEM, ML-DSA, SLH-DSA per the March 2025 launch [64] | Blockchain functions loaded as vendor modules [66]; no customer SDK found | SHA-3 and Keccak listed in factsheet [65] | Blockchain HSM with BIP32 derivation and "PQC protection" via hashed addresses [66] | Yes | No (vendor module needed) | Has the building blocks (Keccak, SLH-DSA) but no customer code; Securosys would have to ship it |
| Yubico YubiHSM 2 | None [67][68] | YubiHSM 2 FIPS: FIPS 140-3 L3, cert 5302 (June 2026), no PQ [67] | No | Not verified | PQ work announced for YubiKey only (beta Nov 2026) [68] | Yes | No | No PQ, no custom code, small device |
| Crypto4A QxHSM / QxEDGE | ML-DSA and LMS on QxHSM (firmware 4.4.0.614+) [69] | CAVP for ML-DSA (vendor listing); module status not verified [69] | QxEDGE hosts VMs and containers in a hardware-enforced confidential compute environment [70]; QxHSM custom code not documented | Not verified | None found | Yes | Custom code possible (QxEDGE) | Signer could run in a QxEDGE compute engine next to the HSM; boundary model needs review |
| Futurex (Excrypt, CryptoHub) | ML-DSA [71][72] | Vendor claims a PCI-validated PQC-capable HSM [71]; PKIC matrix lists ML-DSA supported, LMS/XMSS not [72] | No public customer SDK found | Not verified | None found | Yes | No | No documented customer code path |

## 3. Hyperscalers and confidential computing

| Service | PQ signatures shipped | Validation status | Custom code inside boundary | Keccak-256 / SHA-3 | P-256 / secp256k1 | leanSPHINCS | Reason |
|---|---|---|---|---|---|---|---|
| AWS KMS | ML-DSA-44/65/87 (`ML_DSA_SHAKE_256`), RAW up to 4 KB or external mu; GA since June 2025 [73][74][75] | Keys in FIPS 140-3 L3 HSMs [74] | No | No Keccak; SHAKE inside ML-DSA only | P-256 and secp256k1 [75] | Wrapper only | Can wrap the leanSPHINCS seed and release it only to an attested Nitro Enclave [77]; cannot sign leanSPHINCS itself |
| AWS CloudHSM | ML-DSA key generation and signing listed by AWS [76] | FIPS status of the PQ firmware not verified | No customer firmware code | Not verified | P-256 and secp256k1 (not re-verified) | Wrapper only | Can store the seed as a secret; signing must run elsewhere |
| AWS Nitro Enclaves | Any (customer code) | Not FIPS-validated as a module; attested by the Nitro hypervisor | Yes: customer enclave image, with KMS policies bound to enclave measurements [77] | Any (software) | Any (software) | Custom code possible | Standard pattern for enclave signers (Turnkey, Fordefi use it [21][30]); fast server CPUs |
| Google Cloud KMS | ML-DSA-44/65/87 (pure, external mu), SLH-DSA-SHA2-128s (pure, pre-hash); GA July 2026 [78] | PQ algorithms only at the SOFTWARE protection level, not HSM [79] | No | No Keccak | P-256 all levels; secp256k1 at HSM level only [79] | Wrapper only | Can gate the seed to Confidential Space workloads [80] |
| Google Cloud HSM | None (PQ not offered at HSM level) [79] | FIPS 140-2/140-3 L3 HSM (not re-verified) | No | No | P-256, secp256k1 [79] | Wrapper only | Same as KMS |
| Azure Key Vault / Managed HSM | None. Key types are RSA, EC (P-256, P-256K, P-384, P-521) and AES only [81]. Microsoft targets PQC across products by 2029, with no Key Vault date [82] | Key Vault HSM platform FIPS 140-3 L3 [81] | No | No | P-256 and secp256k1 (ES256K) [81] | Wrapper only | Secure Key Release can release a key only to an attested confidential-compute TEE [81] |
| Azure confidential computing (SGX, TDX, SEV-SNP VMs) | Any (customer code) | Platform attestation; not FIPS modules | Yes [83] | Any | Any | Custom code possible | Pairs with Secure Key Release for seed custody [81] |
| IBM Crypto Express 8S (CCA, EP11), Hyper Protect Crypto Services | ML-DSA via CCA and EP11 (EP11 5.9.6 on CEX8S for z16/z17); older round-3 Dilithium mechanism `CKM_IBM_DILITHIUM` [84][85][86] | FIPS status of the ML-DSA firmware not verified | No customer code in the card; Hyper Protect Virtual Servers (secure execution) run customer code [27] | SHA-3 in EP11 (security category uses SHA3-384) [84] | P-256 yes; secp256k1 not re-verified | Wrapper only (card); Custom code possible (Hyper Protect Virtual Servers) | Card cannot host custom code; the secure-execution VMs can |

## 4. MPC vendors, libraries and threshold PQ research

| Vendor / work | Scheme | Status | Hash-based (SPHINCS-type) support | leanSPHINCS | Reason |
|---|---|---|---|---|---|
| Fireblocks MPC-CMP | ECDSA/EdDSA threshold | Production; PQ threshold research pending [5] | None | No (threshold) | See section 5 |
| Coinbase cb-mpc | ECDSA 2PC and multi-party, EdDSA, Schnorr, DKG, threshold decryption [14] | Open source; no PQ code [14] | None | No | Coinbase plans an HSM fallback for non-MPC-friendly schemes [11] |
| Silence Laboratories | Threshold ML-DSA ("Pebble", discrete Gaussian nonces) [35] | PQ-MPC wallet infrastructure for design partners (BitGo, Zengo, Eigen Labs, Bron and others), announced May 2026 [33][39] | Product page lists "SPHINCS" and Falcon as "under optimization and available to design partners" [34]; its own researcher co-authored a black-box impossibility result for threshold hash-based signing [44] | No (unverified claim) | SPHINCS claim has no public construction, parameters or benchmarks |
| Sepior / Blockdaemon (Builder Vault) | ECDSA/EdDSA MPC | No PQ statement found | None | No | Nothing public |
| Zengo | Silence Labs design partner [33] | No own PQ product found | None | No | Lattice only via partner |
| Lit Protocol | Threshold ECDSA, FROST Schnorr [38] | 2025 roadmap has no PQ signing (older) [38] | None | No | Not on roadmap |
| Project Eleven Strongpoint MPC | "Multiple signature schemes", not named [37] | Launched Nov 2026 inside its custody platform (secondary) [37] | Not stated | Not determinable | Schemes and construction not public |
| Safeheron | 2-of-2 MPC with ML-DSA-65 on NEAR testnet, Aug 2026 (secondary) [87] | Pilot | None | No | Lattice only |
| Mithril, "Efficient Threshold ML-DSA" (Celi et al., USENIX Security 2026) | Threshold ML-DSA, standard FIPS 204 verifier, up to 6 parties [40] | Research; previewed for the NIST threshold call [40][43] | n/a | n/a | Lattice only |
| Quorus (J.P. Morgan authors, USENIX Security 2026) | MPC-based threshold ML-DSA, any number of parties [41] | Research | n/a | n/a | Lattice only |
| Masked threshold ML-DSA (arXiv 2601.20917) | Arbitrary thresholds, standard ML-DSA-65 output [42] | Preprint | n/a | n/a | Lattice only |
| Aker (ePrint 2026/2899) | Two-party SLH-DSA, unmodified FIPS 205 verifier [45] | Research: SLH-DSA-128f online signing 2.09 s between two GPU servers (0.76 s with a lower signature limit); some optimizations make signers stateful [45] | Yes, 2 parties, SHAKE-based | Not directly | Closest published work; would need re-targeting to Keccak-256 and leanSPHINCS parameters, and the stateful trade-off conflicts with the stateless goal |
| PRAWNS (ePrint 2026/2142, Boneh et al.) | Threshold Winternitz, XMSS, FORS via threshold PRFs [46] | Research | WOTS, XMSS, FORS; "does not directly apply to SLH-DSA"; no efficient DKG [46] | Not directly | Components match leanSPHINCS building blocks; full hypertree not covered |
| Threshold XMSS / SPHINCS+ from FHE (ePrint 2026/2360) | One-round threshold via threshold FHE, unmodified verifiers [47] | Research: SPHINCS+ about two orders of magnitude slower than XMSS (0.69 s) [47] | Yes (SHAKE-based) | Not practical yet | Latency far above operational needs |
| Haystack (Kelsey, Lang, Lucks) | Threshold LMS/XMSS with trusted setup [49] | Research | Stateful only | No | Stateful schemes |
| Kondi and Kumar (ePrint 2026/2194) | Impossibility result [44] | Research | Shows efficient fully distributed threshold signing of XMSS and SLH-DSA must evaluate the hash as a circuit; Winternitz cannot even support black-box 2-party signing [44] | No | Sets the expectation: threshold SPHINCS means generic MPC over Keccak |
| Threshold authorization without threshold signatures (arXiv 2607.08226) | Quorum produces a Shamir-based "seal"; members sign with any scheme [48] | Preprint | Scheme-agnostic | Wrapper only | Enforcement layer (contract, vault, HSM guarding a master key), not a native chain signature [48] |
| NIST threshold call (IR 8214C, Jan 2026) | Call for multi-party threshold schemes; preview talks Jan, Jul and Sep-Oct 2026 [43] | In progress | Open | n/a | No standard threshold PQ signature yet |

## 5. MPC and hash-based signatures

- **The gap is structural.** Threshold ECDSA and Schnorr exploit the algebra of the signature: shares combine linearly. Hash-based signatures have no such structure. Taurus calls MPC support for hash-based schemes "practically impossible" [15]. Silence Labs calls them the least appealing structure for MPC [36]. Coinbase's head of cryptography says MPC-friendliness "makes a very big difference" [11]. Kondi and Kumar prove that efficient fully distributed threshold signing of XMSS and SLH-DSA must evaluate the hash function as a circuit inside MPC [44]. For leanSPHINCS that means generic MPC over a few hundred thousand Keccak-f permutations per signature.
- **Research is moving, but not to deployment.** Aker reaches about 2 seconds for two-party SLH-DSA-128f with GPUs, partly by making signers stateful [45]. PRAWNS covers WOTS, XMSS and FORS but not the full SLH-DSA hypertree [46]. FHE-based threshold SPHINCS+ is far slower [47]. None of these targets Keccak-256 or leanSPHINCS parameters, and none is productized.
- **Lattice threshold signing is ahead** (survey: [50]). Mithril, Quorus and masked threshold ML-DSA all produce standard ML-DSA signatures [40][41][42], and Silence Labs, BitGo, Safeheron and Fireblocks are building on ML-DSA [5][9][33][87]. This helps chains that verify ML-DSA. It does not help an Ethereum account whose PQ verifier is leanSPHINCS [1].
- **Workable patterns for institutions using leanSPHINCS today:**
  1. **On-chain multisig of several PQ keys.** Several independent leanSPHINCS keys, each in a different custody domain, all verified in EIP-8141 VERIFY frames or a smart-account policy. The EIP-8141 draft already expects threshold checks that count each signer once [1]. Cost: one 7,740-byte signature (or about 5.6 KB under the current EIP text) per signer, and the threshold is visible on chain.
  2. **Seed secret sharing, rebuilt inside an enclave or HSM.** The seed is Shamir-shared. Shares are released under quorum approval into an attested enclave (Nitro, confidential VM, Hyper Protect) or an HSM with custom code, which signs and wipes. Privy already runs this pattern for classical keys [22]. Coinbase describes it as its fallback for non-MPC-friendly schemes [11]. The key exists in full inside one boundary for a short time, so security rests on that boundary.
  3. **Hybrid AND policy.** Require a leanSPHINCS signature plus a custodian's existing secp256k1, P-256 or ML-DSA approval in the same validation logic. Forging still requires breaking leanSPHINCS, and the custodian keeps its policy control. The non-PQ leg adds governance, not quantum security.
  4. **Threshold authorization layers.** Separate quorum approval from the chain signature [48]. This needs programmable verification on the asset path, which EIP-8141 provides [1].
- **Lattice threshold schemes are not a substitute** unless Ethereum adds an ML-DSA or Falcon verifier to EIP-8141 or the account uses a contract verifier for them (for example ZKNOX ETHFALCON, at about 1.4M gas for the EVM-friendly variant [88]).

## 6. Layer 2 networks

The five largest Ethereum layer 2s on ETHBEAT (formerly L2BEAT) by total value secured on 2026-12-19 [125]: Base, Arbitrum One, Polygon PoS, Robinhood Chain and OP Mainnet. Hyperliquid, which ETHBEAT lists as a layer 3, is not counted. ETHBEAT's PQAI dashboard already maps each network's quantum-vulnerable contracts and signers (ECDSA multisigs, KZG, BN254, P-384) and its migration path [124]; this section covers what the operators have said.

- **Four of the five published a post-quantum plan in December 2026.** Base on 2026-12-04 [126], Arbitrum on 2026-12-17 after an Offchain Labs statement on 2026-12-04 [129][130], Polygon on 2026-12-03 [131] and OP on 2026-12-16 [134]. Robinhood Chain has published nothing found [132].
- **Arbitrum is the only one committed to EIP-8141.** Frame transactions arrive in an ArbOS upgrade subject to DAO approval, with leanSPHINCS as the leading candidate and a registration window before ECDSA is switched off [130]. OP supports leanSPHINCS and says it will adopt Ethereum's PQ account upgrades as they ship, without naming EIP-8141 [134].
- **Base and Polygon start from NIST schemes.** Base targets native verification of NIST-standardized signatures in Q1 2027 on its own EIP-8130 account abstraction [126][128]. Polygon runs ML-DSA-65 verification on devnet, with SLH-DSA next [131]. Neither is leanSPHINCS, so an account key made for Ethereum's EIP-8141 would not carry over without a second verifier.
- **None follows Ethereum upgrades automatically.** Each adopts a chosen subset of L1 EIPs through its own governance [130][131][134][135]. A leanSPHINCS account on Ethereum does not, by itself, work on any of these networks.
- **Operator keys are the larger near-term exposure.** ETHBEAT counts 74.2% of the affected contracts and signers it tracks as multisig signers or permissioned EOAs [124]. Arbitrum and OP describe moving council or sequencer signing to PQ keys; none of the five yet covers every operator key, proof system and bridge [126][130][134].

## 7. Centralized exchanges

Ten major exchanges, ordered by the ETH each holds where a figure is published. Seven are the largest in DefiLlama's data from the wallets exchanges publish, as of 2026-12-19 (ETH plus WETH, liquid staking tokens excluded): Binance, OKX, Robinhood, Bitfinex, Bybit, Bitstamp and Gate [136]. Three publish no wallet list and are added from their own disclosures: Coinbase, 19.8 million ETH on platform company-wide including custody (10-Q, 2026-09-30) [157]; Upbit, 2.33 million ETH held for users (BDO audit, 2026-12-01) [160]; and Kraken, which publishes only a reserve ratio [163]. The figures come from different methods and dates, so the order is indicative. Robinhood also owns Bitstamp. Gemini, Bitget and KuCoin were also researched (notes at the end of this section).

- **Exchange plans protect their own cold wallets first.** Binance, Bybit, Upbit, Coinbase (reported) and Gate (by its CEO) describe moving funds to addresses whose public keys have never been revealed [137][147][159][158][151]. On Ethereum this lasts only until an address sends a transaction, so it delays exposure rather than removing it. Upbit's plan covers bitcoin only [159]. Binance, OKX, Bybit and Upbit add ML-KEM or ML-DSA for connections and internal key management [138][141][147][159].
- **Two exchanges fund post-quantum work.** Binance has a support program of at least US$10 M, open to Ethereum contributors [137]; OKX is prepared to commit US$10 M or more to an industry initiative [141].
- **None mentions EIP-8141 for its deposit systems.** OKX cites EIP-8141 only for its X Layer chain [142]. After migration a user's account has contract code and sends type-6 transactions, so whether an exchange credits deposits from it is the practical question.
- **Smart-account deposits are uneven today.** Bybit documents automatic crediting of ETH sent through a smart contract [148], and Coinbase reportedly credits it normally [158]. Gate's 2020 guide supports ETH contract transfers [150]. Bitfinex reportedly does not support transactions generated from smart contracts [146]. Upbit cannot return deposits sent from a contract address [161]. Robinhood supports ETH withdrawals to contract addresses [144]. Frame transactions are a new transaction type, so even exchanges that credit contract deposits would need to recognise them.
- **Disclosure is falling, not rising.** OKX no longer discloses public keys and address signatures in its proof of reserves [143]; Bitfinex's published address list dates from 2022 [146].
- **Also researched, outside the ten.** Gemini's CISO published a post-quantum manifesto on 2026-12-11 covering fresh addresses on UTXO chains, not Ethereum [152]. Bitget reportedly announced a research lab and a roadmap in December 2026, with PQ encryption of MPC key shards by end of 2027 (site not retrievable) [154]. KuCoin ran a PQ key exchange proof of concept in December 2025 and credits ETH from smart contracts normally [155][156].

## Key findings

1. No institutional custodian, HSM or cloud KMS ships leanSPHINCS signing. It is a Keccak-based variant, and none of the shipped SLH-DSA implementations (Entrust, Securosys, Google Cloud KMS software level) can produce it as is [56][63][79].
2. The realistic production paths are programmable boundaries: Thales Luna FMs [53], Entrust CodeSafe 5 [57], Utimaco CryptoServer SDK [60], AWS Nitro Enclaves [77], Azure and Google confidential computing [80][83], IBM Hyper Protect [27], Turnkey Verifiable Cloud [21]. Each needs custom engineering and, for HSMs, revalidation.
3. Keccak-256 as a native HSM mechanism is rare: Thales Luna has `CKM_KECCAK_256` (non-FIPS) [52] and Securosys lists Keccak [65]. Keccak-256 is not SHA3-256 (the padding differs), so SHA-3 support alone does not help. Custom code can carry its own Keccak.
4. Custodians' public PQ plans are lattice-first and MPC-first: Fireblocks [5], BitGo with Silence Labs [9], Coinbase PQ-CoreKMS [13], Ledger [17]. Coinbase says schemes that are not MPC-friendly need a programmable-HSM path [11]; Fireblocks says it is researching PQ threshold schemes and building signing for hash-based schemes [5][6].
5. HSM-native custodians (Anchorage [8], Taurus [15], Ledger [17], Hex Trust with Securosys and IBM [26][27]) are structurally closer to leanSPHINCS than MPC-only custodians, because they control code inside a hardware boundary.
6. Google Cloud KMS offers PQ signatures only at the software protection level [79]. Azure Key Vault has no PQ signing key type [81]. AWS KMS and CloudHSM have ML-DSA only [74][76].
7. Threshold signing for SPHINCS-type schemes is an open research problem with a proven efficiency barrier [44]. The best two-party result is about 1-2 seconds with GPUs and stateful trade-offs [45]. The practical institutional answers are multisig of PQ keys in EIP-8141 VERIFY frames, or seed sharing with rebuilding inside an enclave or HSM.
8. P-256 is available almost everywhere: all HSMs, AWS KMS, Google KMS and Cloud HSM, Azure Key Vault, and Safe passkey signers [32][75][79][81]. It is not post-quantum, and the current EIP-8141 draft names `P256_VERIFIER` without listing it in its verifier table [1].
9. The leanSPHINCS parameters in the live EIP-8141 draft (36-byte public key, 5,646-byte signature, 340,000 or 32,610,000 signature cap) differ from the 7,740-byte, 32-byte-key, 2^30-cap profile used by the Daisugi devnet and by the hegota-devnet-0 client before 14 December 2026 [1][4]; hegota-devnet-0 now verifies the EIP-8141 profile. Vendor conclusions do not change, but reference tables should state which parameter set they assume.

## Claims not verified

- Exact leanSPHINCS specification text: the Crypto Briefing report could not be fetched [4], and the figures in it conflict with the live EIP-8141 draft [1].
- Fireblocks P-256 support; Turnkey P-256 wallet keys; Privy's enclave platform (the docs do not name it).
- Completion of FIPS 140-3 validation for the PQ firmware of Entrust nShield 5, Thales Luna 7.9 (Network and PCIe), AWS CloudHSM, Marvell LS2 and IBM CEX8S.
- Keccak or SHA-3 availability on Utimaco, Marvell, YubiHSM, Crypto4A and Futurex.
- Silence Labs' "SPHINCS for design partners" claim; Project Eleven's Strongpoint MPC scheme list (primary blog not retrievable); Paxos timeline (secondary only); Zodia's architecture.
- Coinbase blog of 2026-10-13: content taken from coverage, not read directly.

## Sources

1. EIP-8141: Frame Transaction (draft, fetched 2026-12-12). https://eips.ethereum.org/EIPS/eip-8141
2. EIP-7851: Code-Controlled EOA Delegation (draft). https://eips.ethereum.org/EIPS/eip-7851
3. EIP-8288 (draft, created 2026-06-03), leanSPHINCS dependency verification for frame transactions. https://eips.ethereum.org/EIPS/eip-8288
4. Crypto Briefing, "Ethereum Foundation publishes leanSPHINCS post-quantum signature spec" (2026; secondary; page refused fetch, content via search excerpts). https://cryptobriefing.com/ethereum-foundation-leansphincs-post-quantum-spec ; also RootData summary https://www.rootdata.com/news/862620
5. Fireblocks, "Post-Quantum Readiness" roadmap (2026-12-09). https://www.fireblocks.com/blog/post-quantum-readiness-roadmap
6. Fireblocks, NSA post-quantum guidance post (2026-12-03). https://www.fireblocks.com/blog/nsa-post-quantum-guidance
7. Fireblocks, post-quantum key rotation with ML-DSA on NEAR (2026). https://www.fireblocks.com/blog/post-quantum-key-rotation-ml-dsa-near
8. Anchorage Digital, post-quantum preparedness strategy (dated 2026-12-03 on page; first reported July 2026). https://www.anchorage.com/insights/anchorage-digital-outlines-industry-leading-post-quantum-compute-preparedness-strategy
9. crypto.news, BitGo tests quantum-safe MPC signing with Silence Labs (2026-05-27). https://crypto.news/bitgo-tests-quantum-safe-mpc-wallet-signing-with-silence-labs/
10. The Block, BitGo quantum protection for institutional Bitcoin wallets (2026-07-09). https://www.theblock.co/post/407661/bitgo-quantum-protection-institutional-bitcoin-wallets
11. Decrypt, "Inside Coinbase's $250 Billion Playbook for Post-Quantum Bitcoin Custody" (2026-09-22). https://decrypt.co/379000/coinbase-playbook-post-quantum-bitcoin-custody
12. Coinbase, "Working Together on Bitcoin's Post-Quantum Readiness" (2026-10-13; read via coverage, page refused fetch). https://www.coinbase.com/blog/working-together-on-btc-post-quantum-readiness ; coverage: https://www.theblock.co/post/418509/coinbase-bitcoin-post-quantum-migration
13. OneKey blog, Coinbase PQ-CoreKMS announcement (2026-07-23; secondary). https://onekey.so/blog/ecosystem/coinbase-starts-a-full-post-quantum-cryptography-upgrade-pq-corekms-targeted-within-one-year-and-a-bitcoin-developer-workshop-with-stanford-20260723232009/
14. Coinbase cb-mpc repository. https://github.com/coinbase/cb-mpc
15. Taurus, PQ signature readiness page (white paper June 2026). https://www.taurushq.com/security/post-quantum-ready/
16. Taurus, "Faster post-quantum signatures: introducing ML-DSA-B" (2025-10-10). https://www.taurushq.com/blog/faster-post-quantum-signatures-introducing-ml-dsa-b/
17. Ledger, "What Ledger Is Doing To Prepare for Post-Quantum Cryptography" (2026-12-03). https://www.ledger.com/blog-preparing-post-quantum-cryptography
18. Gemini, "Gemini's Shift to Multi-Party Computation Marks a New Era in Crypto Custody" (2026-10-07). https://www.gemini.com/en-SG/blog/geminis-shift-to-multi-party-computation-marks-a-new-era-in-crypto-custody
19. Bloomingbit, Paxos and Fortify move PQC migration target (2026-12; secondary). https://en.bloomingbit.io/feed/news/126323
20. Dfns, "Introducing HSMs" (2025-07-02). https://dfns.co/article/introducing-hsm
21. Turnkey docs, Secure enclaves. https://docs.turnkey.com/security/secure-enclaves
22. Privy docs, Secure enclaves; Shamir key sharding. https://docs.privy.io/security/wallet-infrastructure/secure-enclaves
23. The Block, Qredo enters administration (2024-02-02; older). https://www.theblock.co/post/275779/crypto-qredo-administration-acquisition-10t-1rt
24. Ripple, "Post-Quantum Readiness on the XRP Ledger" (2026-04-20). https://ripple.com/insights/post-quantum-readiness-on-the-xrp-ledger/
25. Ripple press release, Ripple Custody HSM partnerships (2026-02-09). https://ripple.com/ripple-press/ripple-accelerates-institutional-custody-adoption-with-security-compliance-and-staking-capabilities/
26. Hex Trust help center, Hardware security modules. https://help.hextrust.com/knowledge/hardware-security-modules
27. IBM case study, Hex Trust on IBM LinuxONE and Hyper Protect. https://www.ibm.com/case-studies/hex-trust-systems-linuxone-digital-assets
28. Komainu, Custody technology. https://komainu.com/expertise/custody-technology/
29. Copper, Qualified custody. https://copper.co/solutions/hold/qualified-custody
30. Fordefi, MPC security. https://www.fordefi.com/solutions/mpc-security
31. Cobo newsroom, post-quantum infrastructure item (2026-10-17). https://www.cobo.com/agentic-wallet/news/quantum-advances-push-crypto-industry-to-build-post-quantum-infrastructu
32. Safe docs, Passkeys with Safe. https://docs.safe.global/home/passkeys-safe
33. Silence Laboratories, quantum-safe MPC enterprise wallet infrastructure launch (byline 2026-05-14). https://silencelaboratories.com/blog/silence-laboratories-launches-first-quantum-safe-mpc-enterprise-wallet-infrastructure
34. Silence Laboratories, Post-quantum MPC product page. https://silencelaboratories.com/post-quantum-mpc
35. Silence Laboratories, "Pebble: Threshold ML-DSA Signing with Discrete Gaussians". https://silencelaboratories.com/blog/pebble-threshold-ml-dsa-signing-with-discrete-gaussians
36. Silence Laboratories, "PQ signatures: MPC-friendliness and necessary endeavors". https://silencelaboratories.com/blog/pq-signatures-mpc-friendliness-and-necessary-endeavors
37. Quantum Zeitgeist, Project Eleven launches Strongpoint MPC (2026-11-13; secondary; primary blog not retrievable). https://quantumzeitgeist.com/project-eleven-post-quantum-strongpoint-digital/
38. Lit Protocol, 2025 Cryptography Roadmap (2025; older). https://spark.litprotocol.com/2025-cryptography-roadmap/
39. Decrypt, "Crypto Firms Race to 'Quantum-Proof' Wallets" (2026-05-10). https://decrypt.co/367321/crypto-firms-race-quantum-proof-wallets-bitcoin-ethereum
40. Celi, del Pino, Espitau, Niot, Prest, "Efficient Threshold ML-DSA" (Mithril), ePrint 2026/013 and USENIX Security 2026. https://eprint.iacr.org/2026/013 ; https://www.usenix.org/conference/usenixsecurity26/presentation/celi
41. Bienstock et al., "Quorus: Efficient, Scalable Threshold ML-DSA Signatures from MPC", ePrint 2025/1163, USENIX Security 2026. https://eprint.iacr.org/2025/1163
42. Kao, "Masked Threshold ML-DSA", arXiv 2601.20917 (2026). https://arxiv.org/abs/2601.20917
43. NIST, Threshold Cryptography project and First Call for Multi-Party Threshold Schemes (NIST IR 8214C, 2026-01-20). https://csrc.nist.gov/projects/threshold-cryptography ; https://csrc.nist.gov/news/2026/nist-and-multi-party-threshold-schemes
44. Kondi and Kumar, "A Black-Box Impossibility Result for Threshold Signing Standard Hash-Based Signatures", ePrint 2026/2194. https://eprint.iacr.org/2026/2194
45. Salman, Riva, Kogan, "Aker: Efficient Two-Party SLH-DSA", ePrint 2026/2899. https://eprint.iacr.org/2026/2899
46. Boneh et al., "PRAWNS: Threshold Hash-Based Signatures from Threshold PRFs", ePrint 2026/2142. https://eprint.iacr.org/2026/2142
47. "One-Round Threshold XMSS and SPHINCS+ from Fully Homomorphic Encryption", ePrint 2026/2360. https://eprint.iacr.org/2026/2360
48. Porechna, "Threshold Authorization Without Threshold Signatures: Signature-Agnostic MPC Custody", arXiv 2607.08226 (2026-07-09). https://arxiv.org/abs/2607.08226
49. Kelsey, Lang, Lucks, "Haystack" threshold LMS/XMSS, NIST MPTS 2026 slides. https://csrc.nist.gov/csrc/media/presentations/2026/mpts2026-3a6/images-media/mpts2026-3a6-slides-haystack-kelsey.pdf
50. "Thresholding Post-Quantum Signatures" (survey), arXiv 2608.26792 (2026). https://arxiv.org/abs/2608.26792
51. Thales, Luna HSM v7.9 PQC blog (2025-07-29). https://cpl.thalesgroup.com/blog/encryption/luna-hsm-pqc-quantum-safe-encryption
52. Thales docs, Luna 7 firmware 7.9.1 mechanism summary. https://thalesdocs.com/gphsm/luna/7/docs/network/Content/sdk/mechanisms/mechanism_summary_7-9-1.htm
53. Thales docs, Functionality Modules and FM deployment constraints. https://thalesdocs.com/gphsm/luna/7/docs/network/Content/Product_Overview/fms.htm ; https://thalesdocs.com/gphsm/luna/7/docs/network/Content/admin_hsm/fms/constraints.htm
54. NIST CMVP certificate 5450 (Luna T7) and Thales TCT FIPS 140-3 announcement. https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5450 ; https://www.thalestct.com/hsm-fips140-3-validation/
55. Entrust, nShield PQC algorithms achieve CAVP validation (Business Wire, 2025-09-10). https://www.businesswire.com/news/home/20250910020412/en
56. Entrust nShield docs, nShield support for cryptographic algorithms. https://nshielddocs.entrust.com/app-notes/crypto-support/intro.html
57. Entrust nShield docs, CodeSafe 5 developer guide and Security World release notes. https://nshielddocs.entrust.com/security-world-docs/codesafe5/intro.html ; https://nshielddocs.entrust.com/release-notes/nshield-security-world-v13-9-6-release-notes.html
58. Utimaco, Quantum Protect. https://utimaco.com/products/firmware/quantum-protect
59. Utimaco, Quantum Protect algorithms passed NIST testing (2025-10-14). https://utimaco.com/news/press-releases/utimacos-quantum-protect-algorithms-successfully-passed-nist-testing
60. Utimaco, CryptoServer SDK. https://utimaco.com/data-protection/software-development-kit/cryptoserver-sdk
61. NIST CAVP listing, Marvell LS2 software crypto provider (A8465, first validated 2026-06-03). https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/details?product=21213
62. Marvell, LiquidSecurity 2 HSM adapters product brief. https://www.marvell.com/content/dam/marvell/en/public-collateral/security-solutions/marvell-liquidsecurity2-hsm-adapters-product-brief.pdf
63. Securosys, Post-quantum cryptography. https://www.securosys.com/en/hsm/post-quantum-cryptography
64. Securosys, next-generation PQC-ready HSM launch (2025-03-19). https://www.securosys.com/en/news/securosys-launches-next-generation-hsm-pqc-ready
65. Securosys, Primus E-Series factsheet v3.0 (2025-02). https://securosys.com/hubfs/2%20WEBSITE%20/2.1%20Products%20/2.1%20Factsheets/202502_Factsheet_E_Serie_EN_V3.0.pdf
66. Securosys, Primus Blockchain HSM. https://www.securosys.com/en/hsm/blockchain-hsm
67. Yubico, YubiHSM 2 FIPS achieves FIPS 140-3 validation (2026-06-04). https://www.yubico.com/press-releases/yubico-achieves-fips-140-3-validation-for-yubihsm-2-fips-strengthening-hardware-root-of-trust-for-critical-infrastructure/
68. Yubico, post-quantum readiness and PQC beta program. https://www.yubico.com/pqc/ ; https://www.yubico.com/pqc-beta-program
69. Keyfactor EJBCA docs, Crypto4A QxHSM. https://docs.keyfactor.com/ejbca/latest/crypto4a-qxhsm
70. Embedded Computing Design, Crypto4A QxEDGE. https://embeddedcomputing.com/technology/security/network-security/crypto4a-delivers-quantum-safe-cryptographic-agility-mobility-and-scalability
71. Futurex, PQC-ready standard. https://www.futurex.com/news/futurex-sets-pqc-ready-standard
72. PKI Consortium, PQC Capabilities Matrix (updated 2025-12-10). https://pkic.org/wg/pqc/pqccm/
73. AWS, KMS adds post-quantum ML-DSA digital signatures (2025-06). https://aws.amazon.com/about-aws/whats-new/2025/06/aws-kms-post-quantum-ml-dsa-digital-signatures
74. AWS KMS Developer Guide, Post-quantum keys (ML-DSA). https://docs.aws.amazon.com/kms/latest/developerguide/mldsa.html
75. AWS KMS Developer Guide, Key spec reference. https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html
76. AWS, Migrating to post-quantum cryptography. https://aws.amazon.com/security/post-quantum-cryptography/migrating-to-post-quantum-cryptography/
77. AWS Nitro Enclaves User Guide, cryptographic attestation with AWS KMS (not re-read for this review). https://docs.aws.amazon.com/enclaves/latest/user/kms.html
78. Google Cloud blog, quantum-safe digital signatures GA in Cloud KMS (2026-07-29). https://cloud.google.com/blog/products/identity-security/future-proofing-data-integrity-quantum-safe-digital-signatures-in-cloud-kms
79. Google Cloud KMS docs, Algorithms (protection levels). https://docs.cloud.google.com/kms/docs/algorithms
80. Google Cloud, Confidential Space overview (not re-read for this review). https://cloud.google.com/docs/security/confidential-space
81. Microsoft Learn, Azure Key Vault key types, algorithms and operations (updated 2026-11-17). https://learn.microsoft.com/en-us/azure/key-vault/keys/about-keys-details
82. Microsoft Security blog, quantum-safe security update (2026-06-30). https://microsoft.com/en-us/security/blog/2026/06/30/microsoft-advances-quantum-safe-security-as-the-risk-timeline-shifts
83. Microsoft Learn, Azure confidential computing overview (not re-read for this review). https://learn.microsoft.com/en-us/azure/confidential-computing/overview
84. IBM docs, Quantum safe cryptography with the EP11 token. https://www.ibm.com/docs/en/linuxonibm/lxce/lxce_quantum_safe.html
85. IBM Crypto Education Community, Using ML-DSA and ML-KEM on IBM Z (2025-11-06). https://community.ibm.com/community/user/blogs/richard-kisley1/2025/11/06/using-ml-dsa-and-ml-kem-on-ibm-z
86. IBM docs, IBM-specific post-quantum mechanisms. https://www.ibm.com/docs/es/linuxonibm/lxoc/lxoc_all_pqc_ibmmechs.html
87. KuCoin News, banking consortium tests MPC with lattice crypto on NEAR testnet (Safeheron, 2026-08; secondary). https://www.kucoin.com/news/flash/banking-consortium-tests-mpc-with-lattice-based-crypto-on-near-s-quantum-resistant-testnet
88. ZKNOX, ETHFALCON repository. https://github.com/ZKNoxHQ/ETHFALCON
89. AWS Web3 blog, Turnkey key management on AWS Nitro Enclaves. https://aws.amazon.com/blogs/web3/building-secure-verifiable-blockchain-key-management-on-aws-nitro-enclaves-at-turnkey
90. Dfns Labs, research page (threshold ML-DSA with Télécom Paris; threshold SLH-DSA and Falcon named as open problems). https://www.dfns.co/labs
91. Dfns docs, HSM deployment model (Thales Luna, Securosys Primus, IBM; seen via search). https://docs.dfns.co/advanced/deployment-models/hsm
92. Ripple docs, Ripple Custody key management planning and KMS integration (HSM or MPC vaults; seen via search). https://docs.ripple.com/products/custody/deployment/planning/key-management ; https://docs.ripple.com/products/custody/deployment/integrate-kms/overview
93. Turnkey, "Quantum computing and Bitcoin security" (2026-12-10). https://www.turnkey.com/blog/quantum-computing-bitcoin-security
94. Silence Laboratories, "Decentralized signing for hash-based signatures" (2026-11-27; FXMSS demo). https://silencelaboratories.com/blog/decentralized-signing-for-hash-based-signatures
95. Project Eleven, "Introducing Strongpoint MPC" (2026-11-12; primary not retrievable, claim seen through coverage; secondary). https://www.projecteleven.com/blog/introducing-strongpoint-mpc-post-quantum-mpc-without-the-compromises
96. Responsible Fintech Institute, cross-regional post-quantum pilot with banks and regulators (Safeheron, NEAR testnet, 2026-08-23; secondary). https://responsiblefintech.org/consortium-launches-cross-regional-pilot-on-post-quantum-security-with-participation-from-banks-and-regulatory-stakeholders/
97. Blockdaemon Builder Vault docs, cryptographic operations. https://builder-vault-tsm.docs.blockdaemon.com/docs/cryptographic-operations
98. ethresear.ch, "Distributed validator middlewares and post-quantum signatures" (2026-12-10; threshold leanXMSS with PRAWNS). https://ethresear.ch/t/distributed-validator-middlewares-and-post-quantum-signatures/26391
99. Porechna, "The Native-Signature Boundary in Post-Quantum Distributed Authorization", arXiv 2609.03547 (2026-09-03). https://arxiv.org/abs/2609.03547
100. "Triptych" threshold ML-DSA, ePrint 2026/3084 (secondary; abstract via search). https://eprint.iacr.org/2026/3084
101. "Dealing Haystack", ePrint 2026/1804 (secondary; abstract via search). https://eprint.iacr.org/2026/1804
102. AWS CloudHSM User Guide, PKCS#11 key types (ML-DSA). https://docs.aws.amazon.com/cloudhsm/latest/userguide/pkcs11-key-types.html
103. AWS CloudHSM User Guide, PKCS#11 mechanisms (ML-DSA in FIPS mode on hsm2m.medium from 2026-09-01). https://docs.aws.amazon.com/cloudhsm/latest/userguide/pkcs11-mechanisms.html
104. Google Cloud blog, "PQC in plaintext: Google Cloud's post-quantum cryptography roadmap" (2026-08-12). https://cloud.google.com/blog/products/identity-security/pqc-in-plaintext-google-clouds-post-quantum-cryptography-roadmap
105. Microsoft Learn, Managed HSM keys (updated 2026-06-12). https://learn.microsoft.com/en-us/azure/key-vault/managed-hsm/about-keys
106. Microsoft Learn, Azure Cloud HSM supported algorithms. https://learn.microsoft.com/en-us/azure/cloud-hsm/supported-algorithms
107. Entrust nShield docs, Security World release notes (v13.9.9, 2026-11-09; ML-DSA and SLH-DSA in firmware 13.8 and later). https://nshielddocs.entrust.com/security-world-docs/release-notes/release-notes.html
108. Thales, Luna 8 announcement (2026-08-04). https://cpl.thalesgroup.com/about-us/newsroom/luna-8-thales-builds-cryptographic-security-ai-pqc-age
109. IBM docs, CCA User Defined Extensions (UDX). https://www.ibm.com/docs/ja/SSLTBW_2.2.0/com.ibm.zos.v2r2.csfb300/udx.htm
110. Futurex, custom development services. https://futurex.com/services/custom-development
111. Paxos newsroom, Paxos acquires Fordefi (2025-11-25). https://www.paxos.com/newsroom/paxos-acquires-fordefi-to-build-the-custody-infrastructure-layer-to-power-the-on-chain-economy
112. The Block, Standard Chartered signs definitive agreements to acquire Zodia Custody (2026-10-21; secondary); Standard Chartered press release. https://theblock.co/news/business/2026-10-21-standard-chartered-signs-definitive-agreements-to-acquire-zodia-custody-421535 ; https://www.sc.com/en/press-release/standard-chartered-to-acquire-zodia-custodys-custody-business/
113. Dfns, "Announcing Zodia Custody" (Zodia on Dfns with air-gapped HSMs). https://dfns.co/article/announcing-zodia-custody
114. Copper, Vaults (2-of-3 MPC). https://copper.co/solutions/hold/vaults
115. Gemini, "A Security Manifesto for the Post-Quantum Era" (2026-12-11; read in full, see 152). https://www.gemini.com/blog/a-security-manifesto-for-the-post-quantum-era
116. BNY Mellon press release, new digital asset custody platform with Fireblocks and Chainalysis (2022-10-11; older). https://www.bny.com/corporate/global/en/about-us/newsroom/press-release/bny-mellon-launches-new-digital-asset-custody-platform-130305.html
117. Taurus, State Street agreement with Taurus, including Taurus-PROTECT (2024-08-20; older). https://www.taurushq.com/blog/state-street-announces-agreement-with-taurus-to-deliver-full-service-digital-platform-for-institutional-investors/
118. State Street, Digital Digest November 2026: post-quantum (with the Taurus CTO). https://www.statestreet.com/hk/en/insights/digital-digest-november-2026-post-quantum
119. Fidelity Digital Assets, trading and custody. https://fidelitydigitalassets.com/trading-custody
120. Fortanix DSM, algorithm support (updated 2026-11-24); release notes 4.33 (2024-10-07) and 4.37 (2025-03-28). https://support.fortanix.com/docs/dsm-algorithm-support ; https://support.fortanix.com/docs/4-33-october-07-2024 ; https://support.fortanix.com/docs/4-37-march-28-2025
121. Fortanix DSM, plugin API (plugin code runs inside the SGX enclave; Lua 5.3). https://support.fortanix.com/apidocs/create-a-new-plugin ; https://support.fortanix.com/docs/fortanix-dsm-plugins-getting-started
122. Oracle Cloud Infrastructure, Key Management overview; Vault release notes. https://docs.oracle.com/en-us/iaas/Content/KeyManagement/Concepts/keyoverview.htm ; https://docs.oracle.com/iaas/releasenotes/services/vault
123. Nitrokey HSM 2 FAQ; Nitrokey support forum on firmware updates and custom applets (2020-05-07; older). https://docs.nitrokey.com/hsm/faq ; https://support.nitrokey.com/t/nitrokey-hsm2-firmware-update-and-customization-for-own-solution/2374
124. ETHBEAT (formerly L2BEAT), PQAI dashboard: projects and contracts relying on quantum-vulnerable cryptography, migration paths (synced 2026-12-19). https://ethbeat.org/pqai
125. ETHBEAT API, projects and total value secured (2026-12-19, 08:00 UTC). https://api.ethbeat.org/v1/projects
126. Base, post-quantum roadmap (2026-12-04). https://www.base.org/blog/post-quantum-roadmap
127. Base, Post-Quantum Working Group (2026-12-17). https://www.base.org/blog/post-quantum-working-group
128. Base, native account abstraction (blog 2026-07-17; docs). https://www.base.org/blog/native-account-abstraction ; https://docs.base.org/base-chain/network-information/native-account-abstraction
129. Offchain Labs, post-quantum cryptography statement (2026-12-04). https://www.offchain.io/blog/news/Post-Quantum-Cryptography
130. Arbitrum, post-quantum roadmap for 2027 (2026-12-17). https://blog.arbitrum.io/post-quantum-roadmap-2027/
131. Polygon, post-quantum readiness (2026-12-03); Bor pull request 2516 (draft). https://polygon.technology/blog/polygon-post-quantum-readiness ; https://github.com/0xPolygon/bor/pull/2516
132. Robinhood Chain documentation: governance, account abstraction, notices and upgrades. https://docs.robinhood.com/chain/governance ; https://docs.robinhood.com/chain/account-abstraction ; https://docs.robinhood.com/chain/notices-and-upgrades
133. Optimism, a post-quantum roadmap for the Superchain (2026-01-14, updated 2026-11-16). https://optimism.io/blog/a-post-quantum-roadmap-for-the-superchain
134. Optimism, accelerating the post-quantum roadmap for OP Stack chains (2026-12-16). https://optimism.io/blog/accelerating-the-post-quantum-roadmap-for-op-stack-chains
135. Base, the next chapter for Base Chain (2026-02-18). https://base.org/blog/next-chapter-for-base-chain-1
136. DefiLlama, CEX transparency data from published exchange wallets (retrieved 2026-12-19). https://defillama.com/cexs ; https://api.llama.fi/cexs
137. Binance, post-quantum announcement: cold wallets to new addresses, Post-Quantum Support Program (2026-12-05). https://www.binance.com/en/support/announcement/detail/b22b2ee7892c40daa7033f7c9298955a
138. Binance, post-quantum security roadmap (2026-12-17); post-quantum security hub. https://www.binance.com/en/blog/security/768346706624897972 ; https://www.binance.com/en/post-quantum-security
139. Binance, security blog on cold storage, multisig and threshold signatures (2025-02-25). https://www.binance.com/en/blog/security/3850349958975611418
140. Binance, proof of reserves. https://www.binance.com/en/proof-of-reserves
141. OKX, why the crypto industry needs to prepare for the post-quantum era (2026-12-08). https://www.okx.com/learn/why-the-crypto-industry-needs-to-prepare-for-the-post-quantum-era
142. OKX, X Layer post-quantum verification on testnet (2026-12-14). https://www.okx.com/learn/x-layer-post-quantum-verifiable
143. OKX, wallet security; proof of reserves; deposit help (updated 2026-12-16). https://okx.com/wallet-security ; https://www.okx.com/proof-of-reserves ; https://www.okx.com/en-gb/help/why-has-not-my-deposit-been-credited
144. Robinhood, cryptocurrency security; cryptocurrency wallets (withdrawals to contract addresses). https://robinhood.com/us/en/support/articles/cryptocurrency-security ; https://robinhood.com/us/en/support/articles/cryptocurrency-wallets
145. Bitfinex, blog on quantum risk (2025-10-31); security policy. https://blog.bitfinex.com/?p=26922 ; https://www.bitfinex.com/security-policy/
146. Bitfinex, proof of reserves (2022-11-11) and wallet list (last updated 2022-12-12); Ethereum deposits article (not retrievable). https://blog.bitfinex.com/?p=20700 ; https://github.com/bitfinexcom/pub/blob/main/wallets.txt ; https://support.bitfinex.com/hc/en-us/articles/214441685-Ethereum-Deposits
147. Bybit, initial post-quantum security actions (2026-12-10) and full plan. https://www.bybit.com/en/press/post/bybit-outlines-initial-post-quantum-security-actions-prioritizing-cold-wallet-protection-and-transparency-bb4a3b8fca21454cf58 ; https://www.bybit.com/bycsi-root/common-static/images/5e87e6bc81c1428e8c81c0c98c1fda15_59b7be71a29dc46164704bdd02de87b8.pdf
148. Bybit, deposit FAQ; withdrawal FAQ; proof of reserves. https://www.bybit.com/en/help-center/article/Bybit-Deposit-FAQ ; https://www.bybit.com/en/help-center/article/FAQ-Crypto-Withdrawal ; https://www.bybit.com/app/user/proof-of-reserve
149. Bitstamp, what a safe exchange looks like (2022-11-14); proof of reserves (2022-11-18; older). https://blog.bitstamp.net/post/what-does-a-safe-exchange-look-like/ ; https://blog.bitstamp.net/post/proof-of-reserves-and-transparency-the-bitstamp-way/
150. Gate, security; proof of security; proof of reserves; supported deposit and withdrawal formats (2020-04-06). https://www.gate.com/security ; https://www.gate.com/proof-of-security ; https://www.gate.com/proof-of-reserves ; https://www.gate.com/help/guide/deposit_withdrawa/17396/Supported-or-unsupported-deposit-withdrawal-format
151. Lin Han (Gate), post on keeping public keys hidden ahead of the post-quantum upgrade (2026-12-07; not retrievable). https://x.com/Han_Gate/status/2129883726968701397
152. Gemini, a security manifesto for the post-quantum era (Tarik Saleh, 2026-12-11). https://www.gemini.com/blog/a-security-manifesto-for-the-post-quantum-era
153. Gemini, how Gemini Custody keeps digital assets safe (2025-09-04). https://www.gemini.com/blog/how-gemini-custody-r-keeps-digital-assets-safe-for-institutional-investors
154. Bitget, post-quantum roadmap (2026-12-14); Quantum-Resilient Research Lab (2026-12-04); deposit support article (all not retrievable; search snippets only). https://www.bitget.com/blog/articles/bitget-unveils-post-quantum-roadmap ; https://www.bitget.com/blog/articles/bitget-quantum-resilient-research-lab ; https://www.bitget.com/support/articles/12560603807342
155. KuCoin, post-quantum cryptography gateway proof of concept (2025-12-09). https://www.kucoin.com/blog/en-kucoin-releases-post-quantum-cryptography-pqc-gateway-proof-of-concept
156. KuCoin, does KuCoin support smart contracts (updated 2025-07-30); proof of reserves. https://www.kucoin.com/support/900002909046 ; https://www.kucoin.com/proof-of-reserves
157. Coinbase, Form 10-Q for the quarter ended 2026-09-30 (filed 2026-10-29): assets on platform include 19.8 million ETH, company-wide including custody. https://www.sec.gov/Archives/edgar/data/1679788/000167978826000122/coin-20260930.htm
158. Coinbase, product readiness for post-quantum and other cryptography updates (about 2026-12-10); does Coinbase support smart contracts (help centre). Not retrievable; search excerpts only. https://www.coinbase.com/blog/coinbases-product-readiness-for-post-quantum-and-other-cryptography-updates ; https://help.coinbase.com/en/coinbase/trading-and-funding/sending-or-receiving-cryptocurrency/does-coinbase-support-smart-contracts
159. Upbit, notices on the bitcoin cold wallet move (2026-12-10) and post-quantum security measures (2026-12-16), with its security report (Korean). https://www.upbit.com/service_center/notice?id=1b4b0aa5-1c27-4eaf-92b9-bd349e3b8c38 ; https://www.upbit.com/service_center/notice?id=49d2eda1-50d2-4f87-95ed-eeb4b3405f42 ; https://static.dunamu.com/assets/esg/archive/Upbit_Security_Report_KOR.pdf
160. Upbit, asset audit by BDO Sunghyun as of 2026-12-01 (report dated 2026-12-16): 2,325,698 ETH in user ledgers, 2,328,226 ETH held. https://static.upbit.com/reports/upbit_asset_report_202612.pdf
161. Upbit support, return of deposits when the sending address is a contract (updated 2026-12-18; Korean). https://support.upbit.com/hc/ko/articles/11876899172633
162. Kraken, post on X about preparing for post-quantum cryptography (2026-12-03; not retrievable). https://x.com/krakenfx/status/2128536259115020656
163. Kraken, security; proof of reserves (snapshot 2026-09-30); simplifying Ethereum ecosystem deposits (updated 2026-12-11). https://www.kraken.com/features/security ; https://www.kraken.com/proof-of-reserves ; https://support.kraken.com/hc/en-us/articles/simplifying-ethereum-ecosystem-based-deposits
