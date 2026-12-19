#!/usr/bin/env python3
"""Build index.html from build/data.py and the source lists in retail.md and institutional.md."""
import html
import os
import re
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import data as D  # noqa: E402

REPO = "https://github.com/benjaminchodroff/eth-leansphincs-readiness"
e = html.escape


# Sources: one merged, numbered list, retail first, deduplicated by first URL.
def read_sources(path):
    text = open(os.path.join(ROOT, path)).read()
    block = text.split("## Sources", 1)[1]
    out = {}
    for m in re.finditer(r"^(\d+)\. (.+)$", block, re.M):
        out[int(m.group(1))] = m.group(2).strip()
    return out


USED = set(re.findall(r'"([ri]\d+)"', open(os.path.join(ROOT, "build", "data.py")).read()))
for grp in re.findall(r"\{([ri]\d+(?:,[ri]\d+)*)\}", open(os.path.abspath(__file__)).read()):
    USED.update(grp.split(","))
SOURCES = []
KEY = {}
by_url = {}
for prefix, path in (("r", "retail.md"), ("i", "institutional.md")):
    for n, line in sorted(read_sources(path).items()):
        if prefix + str(n) not in USED:
            continue
        urls = re.findall(r"https?://[^\s;,]+[^\s;,.]", line)
        desc = line.split("http")[0].rstrip(" .;,")
        desc = re.sub(r"\s*(and|;|also)\s*$", "", desc).rstrip(" .;,")
        k = urls[0] if urls else desc
        if k in by_url:
            KEY[prefix + str(n)] = by_url[k]
            continue
        SOURCES.append((desc, urls))
        by_url[k] = len(SOURCES)
        KEY[prefix + str(n)] = len(SOURCES)


def host(u):
    h = urlparse(u).netloc
    return h[4:] if h.startswith("www.") else h


def tidy(s):
    s = s.replace("`", "")
    return s


def source_item(i, anchor=False):
    desc, urls = SOURCES[i - 1]
    links = ", ".join(f'<a href="{e(u)}">{e(host(u))}</a>' for u in urls)
    idattr = f' id="s{i}"' if anchor else ""
    return f'<li{idattr} value="{i}">{e(tidy(desc))}. {links}</li>'


def cite(keys):
    nums = sorted({KEY[k] for k in keys if k in KEY})
    return "".join(f'<a class="cite" href="#s{n}" aria-label="Source {n}">{n}</a>' for n in nums)


def prose(s):
    """Escape text and turn {r11,i5} markers into citation links."""
    out = []
    pos = 0
    s = re.sub(r"\s+(\{[ri]\d)", r"\1", s)
    for m in re.finditer(r"\{([ri]\d+(?:,[ri]\d+)*)\}", s):
        out.append(e(s[pos:m.start()]))
        out.append(f'<span class="cites">{cite(m.group(1).split(","))}</span>')
        pos = m.end()
    out.append(e(s[pos:]))
    return "".join(out)


LABELS = {k: name for k, name, _ in D.LEGEND}


def chip(status):
    return f'<span class="chip {status}"><i aria-hidden="true"></i>{LABELS[status]}</span>'


def outlook_chip(status):
    return (f'<span class="outlook"><span class="olabel">Vendor outlook</span>'
            f'<span class="chip sm {status}"><i aria-hidden="true"></i>{LABELS[status]}</span></span>')


def az(items):
    """Alphabetical by name, ignoring case."""
    return sorted(items, key=lambda i: i["model"].casefold())


def row(item, kind):
    status = item["status"]
    sub = item.get("market", "")
    if sub == "Current":
        sub = ""
    tags = []
    if item.get("other"):
        tags.append(f'<span class="tag">{e(item["other"])}</span>')
    if kind == "inst" and item.get("path") and item["path"] != "none":
        tags.append(f'<span class="tag">{e(D.PATHS[item["path"]])}</span>')
    has_links = bool(item.get("links"))
    if any(not l[0].startswith("Blockstream") for l in item.get("links", [])):
        tags.append('<span class="tag link">Demo or code linked</span>')
    time_cell = ""
    if kind == "hw":
        time_cell = f'<span class="time"><span class="mlabel">Estimated signing time: </span>{e(item["time"])}</span>'
    body = []
    if item.get("fields"):
        body.append("<dl>" + "".join(f"<dt>{e(a)}</dt><dd>{e(tidy(b))}</dd>" for a, b in item["fields"]) + "</dl>")
    if has_links:
        body.append('<div class="links"><p class="h">Demos and code</p><ul>' + "".join(
            f'<li><a href="{e(u)}">{e(t)}</a> <span class="host">{e(host(u))}</span></li>' for t, u in item["links"]) + "</ul></div>")
    srcs = sorted({KEY[k] for k in item.get("src", []) if k in KEY})
    if srcs:
        body.append(f'<details class="src"><summary>Sources ({len(srcs)})</summary><ol>'
                    + "".join(source_item(n) for n in srcs) + "</ol></details>")
    if not body:
        body.append('<p class="none">No further detail was found in public sources.</p>')
    sub_html = f"<small>{e(sub)}</small>" if sub else ""
    return f'''<details class="row" data-status="{status}">
<summary><span class="name">{e(item["model"])}{sub_html}</span><span class="st">{chip(status)}{outlook_chip(item["outlook"]) if item.get("outlook") else ""}</span>{time_cell}<span class="note">{e(tidy(item["note"]))}{"<span class='tags'>" + "".join(tags) + "</span>" if tags else ""}</span><span class="chev" aria-hidden="true"></span></summary>
<div class="body">{"".join(body)}</div>
</details>'''


def head_row(kind):
    if kind == "hw":
        cols = ["Model", "leanSPHINCS", "Estimated signing time", "Notes"]
    else:
        cols = ["Name", "leanSPHINCS", "Notes"]
    return f'<div class="cols {kind}" aria-hidden="true">' + "".join(f"<span>{c}</span>" for c in cols) + "</div>"


def group(title, items, kind, count_word=None):
    n = len(items)
    count = f'<span class="count">{n} {count_word}s</span>' if count_word and n > 1 else ""
    return (f'<section class="group" data-group><h3 class="brand">{e(title)}{count}</h3>'
            f'<div class="rows {kind}">' + "".join(row(i, kind) for i in items) + "</div></section>")


def counts(items):
    c = {k: 0 for k, _, _ in D.LEGEND}
    for i in items:
        c[i["status"]] += 1
    return c


hw_items = [i for _, fam in D.HARDWARE for i in fam]
hw_counts = counts(hw_items)

legend = "".join(
    f'<li><button type="button" class="filter" data-filter="{k}" aria-pressed="false">{chip(k)}</button>'
    f'<span class="def">{e(d)}</span></li>' for k, _, d in D.LEGEND)

hardware = "".join(group(brand, fam, "hw", "model") for brand, fam in D.HARDWARE)
software = "".join(group(t, items, "sw") for t, items in D.SOFTWARE)

S = prose  # shorthand

summary = [
    ("No vendor ships it yet.", "No wallet, custodian, HSM or cloud key service ships leanSPHINCS signing today. Project Eleven is reported to claim early-access leanSPHINCS MPC, not independently verified. Products that ship SLH-DSA use the FIPS 205 parameter sets, which cannot produce leanSPHINCS signatures. {i56,i63,i79,i95}"),
    ("Test on hegota-devnet-0, not Daisugi.", "hegota-devnet-0, run by ethPandaOps since 14 December 2026 with a public RPC, faucet and explorer, carries the Hegotá design: the 36-byte key, 5,646-byte signature profile in EIP-8141, protocol verification and EIP-7851 migration. Daisugi uses an earlier signature profile, verifies in contracts and cannot migrate existing accounts, so work there does not carry over. No testnet or mainnet date is set. {r80,r65,r79,r67}"),
    ("Hardware wallets can, slowly.", "Hash-based signing takes tens of seconds on current hardware wallets. Blockstream measured the related SLH-DSA at about 65 to 120 s per signature on Trezor, BitBox and Ledger devices. {r11} Memory is rarely the limit; speed, where the seed is held and whether the vendor ships the firmware or app are."),
    ("Prototypes and demos.", "leanSPHINCS frame signing has run on emulated Trezor Safe 7, Trezor Model One and Ledger Nano X firmware, verified on a local devnet. Tangem moved funds on mainnet from a hybrid smart account with a phone-computed leanSPHINCS signature, and a third-party app targets Ledger Nano S Plus. Software demos exist from Nethereum, EqualFlow and ethlabs, and a MetaMask engineer has a draft proof of concept for the extension. {r60,r61,r44,r45,r62,r71}"),
    ("Layer 2s and exchanges have started planning.", "Four of the five largest layer 2s published post-quantum plans in December 2026; only Arbitrum commits to EIP-8141, while Base and Polygon start from NIST schemes. Exchange plans so far protect their own cold wallets, and none says how it will credit deposits from migrated accounts. {i130,i126,i131,i137,i147}"),
    ("MPC does not carry over yet.", "Efficient threshold signing of SPHINCS-type schemes remains open, with a proven barrier for black-box approaches. {i44} Fordefi researchers have published two-party SLH-DSA, Dfns and Silence Laboratories are working on hash-based threshold signing, and Project Eleven claims leanSPHINCS MPC in early access. {i45,i90,i94,i95} Practical institutional paths today are multisig of several PQ keys, seed shares rebuilt inside an enclave or HSM, or a leanSPHINCS signature paired with an existing approval key."),
    ("Not possible needs the vendor's own word.", "Most products that cannot sign today could if the vendor added it, so they are marked not implemented or unknown. Not possible is used only where the vendor has said so, such as Ledger ending Nano S software support, or for classical MPC protocols as such, with the vendor's outlook shown beside them. Where hardware limits or a wind-down make support unlikely but nothing from the vendor rules it out (Keycard on JavaCard, Qredo), the entry stays not implemented with a note."),
    ("The specifications are still moving.", "EIP-8141 adopted the ethereum/lean-sphincs profile with a 36-byte public key and a 5,646-byte signature, and the hegota-devnet-0 geth image verifies it from 14 December 2026. The same day ethereum/lean-sphincs moved to a 40-byte key and a 6,772-byte signature (159-bit rather than 143-bit security), which no client verifies yet. Daisugi and the hardware prototypes on this page still use the earlier 32-byte key and 7,740-byte signature (leanVM commit f26be5b1), and a Ledger app uses a 36-byte key with 5,826-byte signatures. hegota-devnet-0 froze EIP-8141 at the 11 December text; since then the draft has moved the signing hash to SHAKE256 with a 40-byte form and stopped exposing it to contract code, so the next devnet will differ again. {r78,r77,r76,r61,r65,r81} Timings on this page are for the profile each prototype used; the conclusions do not depend on it."),
]
summary_html = "".join(f"<p><strong>{e(a)}</strong> {S(b)}</p>" for a, b in summary)

networks = [
    ("hegota-devnet-0: where to test.", "The first joint Hegotá devnet, public since 14 December 2026 with an RPC, faucet and Dora explorer from ethPandaOps, and several client pairings including geth. It runs EIP-8141 as frozen on 11 December: PROOF frames with protocol verifiers at 0x81a1 (secp256k1) and 0x81a3 (leanSPHINCS, 36-byte key and 5,646-byte signature), EIP-7851 migration of existing accounts and EIP-8151. This is the profile EIP-8141 specifies and the one the prototypes on this page were tested against locally. {r80,r65,r77}"),
    ("Daisugi devnet: frame transactions, older profile.", "Run by ethPandaOps since 18 November 2026 on Nethermind, with a public RPC, faucet and explorer and the NiceTry smart account. Each account checks its own signature in a contract, using the earlier 32-byte key and 7,740-byte profile, and existing accounts cannot migrate. Useful for trying frame transactions and smart account flows; signatures, verifier contracts and migration logic built there do not carry over to Hegotá. Nethereum's demo targets it. {r79,r64,r45}"),
    ("Changes since the devnet freeze.", "Between 17 and 18 December 2026 the EIP-8141 draft took the signing hash with SHAKE256, with a 40-byte form, removed the hash from TXPARAM so contract code can no longer read it, and lowered the base frame transaction cost. ethereum/lean-sphincs now specifies a 40-byte key and 6,772-byte signature, under audit and not yet in EIP-8141. Neither devnet implements these; code that reads the signing hash in a contract will need changes for the next one. {r81,r76}"),
    ("Mainnet and public testnets.", "The Ethereum Foundation favours Hegotá on mainnet in Q1 2027 and said the leanSPHINCS and leanXMSS parameters would be frozen in the coming days (8 December 2026). No Sepolia, Hoodi or mainnet date is set. Earlier frames devnets were torn down in October 2026 without a leanSPHINCS verifier. {r67,r68}"),
    ("PQ verification on existing testnets.", "Lattice verifiers from ZKNox and Kohaku (ML-DSA, Falcon) are deployed on Sepolia for ERC-4337 accounts, and Silence Laboratories verifies threshold ML-DSA on Base Sepolia. These are contracts, not leanSPHINCS frames. The leanSPHINCS contract verifiers (lean-sphincs-evm, EqualFlow, PQAI-Accounts) list no public deployment. {r47,r48,r70,r58,r44,r62}"),
    ("Consensus PQ devnets are a different thing.", "pq-devnet-0 and pq-devnet-1 test leanXMSS signatures for validators, aggregated with leanVM. They do not carry post-quantum user transactions. {r69}"),
]
networks_html = "".join(f"<li><strong>{e(a)}</strong> {S(b)}</li>" for a, b in networks)

hw_notes = [
    ("Where the seed lives decides the work.", "Designs that sign on the MCU (Trezor, BitBox02, KeepKey, likely Keystone) can derive the PQ key from the BIP-39 seed in firmware. Ledger apps run inside the secure element, so derivation is available to apps, but the secure element is slow. Designs that keep keys in a separate secure element or JavaCard (Keycard Shell, OneKey Pro, Tangem) need the secure element vendor or applet to derive the PQ key, release it to the MCU, or compute the signature itself. {r30,r34}"),
    ("Who can load code.", "Trezor Safe 3, 5 and 7 accept custom firmware only after an irreversible bootloader unlock that permanently loses the attestation key. {r5} Model One and Model T accept unofficial firmware with a device wipe. {r6} Ledger Nano S Plus, Stax and Flex allow development sideloading; Nano X does not. {r17} BitBox02, Keystone, Keycard Shell and Lattice1 run vendor-signed firmware only on retail units. {r24,r27,r31} In practice every device needs a vendor release for real users."),
    ("Device features are not transaction signing.", "Trezor Safe 7 uses SLH-DSA-128 (hybrid with Ed25519) for boot and firmware verification and ML-DSA-44 for attestation, and states that PQ firmware updates do not exist yet. {r1} Ledger's June 2026 SDK adds experimental ML-DSA and ML-KEM that apps can call, with hardened versions and the Atom accelerator planned for 2027. {r12,r13,r14} Neither vendor has announced PQ transaction signing for Ethereum."),
    ("Clear signing is missing everywhere.", "No hardware wallet firmware or companion app parses or displays type 0x06 frame transactions today. Each would need a new parser, a review flow and a way to stream a 7,740-byte signature out; QR-based air-gapped devices need multi-frame QR."),
    ("How signing times were estimated.", "The estimates scale a measurement on a Cortex-M33 (QEMU instruction count, optimized pure Rust, bit-interleaved 32-bit Keccak): one signature with a cached top tree costs about 2.8 to 3.0 billion instructions (about 242,000 Keccak permutations), and about 5.9 billion without the cache. They assume 1.2 to 1.5 cycles per instruction on Cortex-M3, M4 and M33 class cores and scale by clock. Building the cache costs about the same again once per power-on. Transfer and confirmation time are excluded. Blockstream's benchmark is a check on the ratios between devices. {r11}"),
]

patterns = [
    ("Onchain multisig of several PQ keys.", "Several independent leanSPHINCS keys, each in a different custody domain, all verified in EIP-8141 VERIFY frames or a smart account policy. The EIP-8141 draft already expects threshold checks that count each signer once. Cost: one 7,740-byte signature per signer, and the threshold is visible onchain. {i1}"),
    ("Seed secret sharing, rebuilt inside an enclave or HSM.", "The seed is Shamir-shared. Shares are released under quorum approval into an attested enclave (Nitro, confidential VM, Hyper Protect) or an HSM with custom code, which signs and wipes. Privy already runs this pattern for classical keys, and Coinbase describes it as its fallback for schemes that are not MPC-friendly. The key exists in full inside one boundary for a short time, so security rests on that boundary. {i22,i11}"),
    ("Hybrid policy.", "Require a leanSPHINCS signature plus a custodian's existing secp256k1, P-256 or ML-DSA approval in the same validation logic. Forging still requires breaking leanSPHINCS, and the custodian keeps its policy control. The non-PQ leg adds governance, not quantum security."),
    ("Threshold authorization layers.", "Separate quorum approval from the chain signature. This needs programmable verification on the asset path, which EIP-8141 provides. {i48,i1}"),
]

inst_notes = [
    ("Why standard HSM APIs are not enough.", "leanSPHINCS signing derives one-time secret values from the seed with a keyed hash and then iterates hash chains on them. Driving this through PKCS#11 digest calls would either expose the seed or derived secrets outside the boundary, or need hundreds of thousands of round trips per signature. It has to run as code inside the boundary."),
    ("Keccak-256 is not SHA3-256.", "The padding differs, so SHA-3 support alone does not help. Keccak-256 as a native HSM mechanism is rare: Thales Luna has CKM_KECCAK_256 (not FIPS-approved) and Securosys lists Keccak. Custom code can carry its own Keccak. {i52,i65}"),
    ("Performance estimate (not measured).", "A Keccak-f[1600] permutation costs very roughly 1,000 cycles in optimized scalar code on a server core. At 250,000 to 500,000 permutations that is about 0.1 to 0.2 seconds per signature on one core. Embedded HSM processors are slower and vendors rarely publish their specifications, so sub-second to several seconds per signature should be assumed until measured."),
    ("Claims not verified.", "Project Eleven's leanSPHINCS MPC claim; the Fordefi affiliation of the Aker authors; Silence Labs' SPHINCS claim. Fireblocks P-256 support; Turnkey P-256 wallet keys; Privy's enclave platform; Utila's HSM option; the Paxos timeline; which HSMs Hex Trust uses (sources name Securosys and IBM); whether BNY signs through Fireblocks MPC or HSMs; Fortanix plugin performance and access to key material. Whether YubiHSM 2 firmware can be updated in the field. Completion of FIPS 140-3 validation for the PQ firmware of Entrust nShield 5, Thales Luna 7.9, AWS CloudHSM, Marvell LS2 and IBM CEX8S. Keccak or SHA-3 on Utimaco, YubiHSM, Crypto4A and Futurex."),
]


def notes_block(title, items, open_=False):
    inner = "".join(f"<p><strong>{e(a)}</strong> {S(b)}</p>" for a, b in items)
    return f'<details class="notes"{" open" if open_ else ""}><summary>{e(title)}</summary><div class="prose">{inner}</div></details>'


all_sources = "".join(source_item(i, True) for i in range(1, len(SOURCES) + 1))

DISCLAIMER = ("Research notes, not advice. Compiled from public sources as of " + D.AS_OF + ", with estimates marked as such. "
              "Vendor capabilities change quickly and some claims could not be verified. Not investment, security or procurement advice. "
              "Prototype code referred to here is experimental, not for production use and has not been security reviewed.")

CSS = r"""
:root{--cream:#F2EFE9;--ink:#14130F;--sec:#615F5A;--hair:#DFDBD2;--basalt:#111110;
--serif:"Tiempos Text",Georgia,"Times New Roman",serif;
--sans:"Timeless Sans",-apple-system,BlinkMacSystemFont,"Segoe UI","Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-padding-top:64px}
body{margin:0;background:var(--cream);color:var(--ink);font:16px/1.5 var(--sans);overflow-x:hidden}
a{color:var(--ink);text-decoration-color:var(--sec);text-underline-offset:2px}
a:hover{text-decoration-color:var(--ink)}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.wrap{max-width:1180px;margin:0 auto;padding:0 32px}
.prose{max-width:34em}
.prose p{font-size:19px;line-height:1.55;margin:0 0 .9em}
header.band{background:var(--basalt);color:var(--cream);padding:28px 0 26px}
header.band a{color:var(--cream)}
header h1{font:400 34px/1.15 var(--serif);margin:0 0 6px;letter-spacing:-.01em}
header .lede{font-size:16px;line-height:1.45;max-width:40em;margin:0;color:var(--cream)}
header .meta{font-size:13px;margin:6px 0 0;color:#C9C5BC}
nav.top{position:sticky;top:0;z-index:5;background:var(--cream);border-bottom:1px solid var(--hair)}
nav.top ul{list-style:none;margin:0;padding:0 32px;display:flex;gap:4px;max-width:1180px;margin:0 auto;overflow-x:auto;scrollbar-width:none}
nav.top ul::-webkit-scrollbar{display:none}
nav.top a{display:block;padding:14px 12px;font-size:15px;white-space:nowrap;text-decoration:none;min-height:44px}
nav.top a:hover{text-decoration:underline}
.disclaimer{margin:16px 0 0;font-size:13px;color:var(--sec)}
.disclaimer strong{color:var(--ink)}
.disclaimer strong{font-weight:600}
section.part{padding:40px 0 8px;border-top:1px solid var(--hair);margin-top:32px}
section.part:first-of-type{border-top:0}
h2{font:400 34px/1.15 var(--serif);margin:0 0 16px}
h3.brand{font:400 19px/1.2 var(--serif);margin:0;padding:18px 0 6px;display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--ink)}
.sticky-cols{position:sticky;top:48px;z-index:3;background:var(--cream)}
.patterns-h{font:400 23px/1.2 var(--serif);margin:36px 0 8px}
h3.brand .count{font:13px var(--sans);color:var(--sec)}
.intro{font-size:16px;color:var(--ink);max-width:46em;margin:0 0 8px}
strong{font-weight:600}
/* legend and filters */
.legend{list-style:none;padding:0;margin:16px 0 8px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px 28px}
.legend li{flex-direction:column;gap:2px!important}
.legend .def{padding-top:0!important;font-size:13px!important;color:var(--sec)!important}
.legend li{display:flex;gap:14px;align-items:flex-start}
.legend .def{font-size:15px;color:var(--ink);padding-top:9px}
.filter{background:none;border:0;padding:4px;margin:0;cursor:pointer;border-radius:999px;min-height:44px;display:flex;align-items:center;flex:none}
.filter[aria-pressed="true"] .chip{box-shadow:0 0 0 2px var(--cream),0 0 0 3.5px var(--ink)}
.tools{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin:16px 0 0;font-size:15px}
.tools button{font:inherit;background:none;border:1px solid var(--sec);color:var(--ink);border-radius:4px;padding:9px 14px;min-height:44px;cursor:pointer}
.tools button:hover{border-color:var(--ink)}
.tools .status{color:var(--sec)}
/* chips */
.chip{display:inline-flex;align-items:center;gap:.5em;font:500 13px/1 var(--sans);padding:.5em .8em;border-radius:999px;white-space:nowrap;border:1px solid transparent}
.chip i{width:11px;height:11px;border-radius:50%;display:inline-block;flex:none;position:relative}
.chip.available{background:var(--ink);color:var(--cream)}
.chip.available i{background:var(--cream)}
.chip.experimental{border-color:var(--ink);color:var(--ink);background:repeating-linear-gradient(135deg,rgba(20,19,15,.10) 0 2px,transparent 2px 6px)}
.chip.experimental i{border:1.5px solid var(--ink);background:linear-gradient(90deg,var(--ink) 50%,transparent 50%)}
.chip.notimpl{border-color:var(--sec);color:var(--ink);background:transparent}
.chip.notimpl i{border:1.5px solid var(--ink)}
.chip.notpossible{border:1px dashed var(--sec);color:var(--sec);background:transparent}
.chip.notpossible i{border:1.5px solid var(--sec)}
.chip.notpossible i::after{content:"";position:absolute;left:3.5px;top:-2px;width:1.5px;height:12px;background:var(--sec);transform:rotate(45deg)}
.chip.unknown{border:1px dotted var(--ink);color:var(--ink);background:transparent}
.chip.unknown i{border:1.5px dotted var(--ink)}
.chip.unknown i::after{content:"?";position:absolute;left:0;right:0;top:-3px;text-align:center;font:600 9px/14px var(--sans);color:var(--ink)}
.chip.sm{font-size:12px;padding:.4em .65em}
.st{display:flex;flex-direction:column;align-items:flex-start;gap:6px}
.outlook{display:flex;flex-direction:column;align-items:flex-start;gap:3px}
.olabel{font-size:11px;letter-spacing:.04em;text-transform:uppercase;color:var(--sec)}
.tags{display:block}
.tag{display:inline-block;font-size:13px;line-height:1.3;color:var(--sec);border:1px solid var(--hair);border-radius:3px;padding:.15em .45em;margin:6px 6px 0 0}
.hl{background:rgba(20,19,15,.06)}
.tag.link{color:var(--ink);border-color:var(--sec)}
/* rows */
.cols{display:grid;gap:16px;font-size:13px;color:var(--sec);padding:10px 0 6px;border-bottom:1px solid var(--hair)}
.cols.hw,.rows.hw summary{grid-template-columns:minmax(0,1.25fr) 10.5rem minmax(0,.95fr) minmax(0,2.3fr) 20px}
.cols.sw,.cols.inst,.rows.sw summary,.rows.inst summary{grid-template-columns:minmax(0,1.3fr) 10.5rem minmax(0,3fr) 20px}
details.row{border-bottom:1px solid var(--hair)}
details.row>summary{display:grid;gap:16px;align-items:start;padding:10px 0;cursor:pointer;list-style:none;min-height:44px}
details.row>summary::-webkit-details-marker{display:none}
details.row>summary:hover{background:rgba(20,19,15,.035)}
.name{font-weight:600;font-size:16px}
.name small{display:block;font-weight:400;font-size:13px;color:var(--sec);margin-top:2px}
.time{font-size:15px}
.note{font-size:15px}
.mlabel{display:none}
.chev{width:20px;height:20px;position:relative;margin-top:2px}
.chev::before,.chev::after{content:"";position:absolute;left:4px;right:4px;top:9px;height:1.5px;background:var(--ink)}
.chev::after{transform:rotate(90deg);transition:transform .15s}
details[open]>summary .chev::after{transform:rotate(0)}
.body{padding:4px 0 22px;display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:8px 40px}
.body dl{margin:0;display:grid;grid-template-columns:11rem minmax(0,1fr);gap:6px 20px;font-size:15px}
.body dt{color:var(--sec)}
.body dd{margin:0}
.body .links .h{font-size:13px;color:var(--sec);margin:0 0 6px}
.body .links ul{margin:0;padding:0;list-style:none;font-size:15px}
.body .links li{margin:0 0 8px}
.host{color:var(--sec);font-size:13px}
.body .none{font-size:15px;color:var(--sec);margin:0}
details.src{grid-column:1/-1;margin-top:6px}
details.src>summary,details.notes>summary,details.allsrc>summary{cursor:pointer;font-size:15px;color:var(--ink);min-height:44px;display:flex;align-items:center;gap:8px;list-style:none;width:max-content;max-width:100%}
details.src>summary::-webkit-details-marker,details.notes>summary::-webkit-details-marker,details.allsrc>summary::-webkit-details-marker{display:none}
details.src>summary::before,details.notes>summary::before,details.allsrc>summary::before{content:"+";display:inline-block;width:1em;text-align:center}
details.src[open]>summary::before,details.notes[open]>summary::before,details.allsrc[open]>summary::before{content:"\2212"}
details.src ol,details.allsrc ol{font-size:13px;color:var(--sec);margin:4px 0 0;padding-left:2.4em;max-width:60em}
details.src li,details.allsrc li{margin:0 0 6px;overflow-wrap:anywhere}
details.src a,details.allsrc a{color:var(--sec)}
details.notes{border-top:1px solid var(--hair);margin-top:28px;padding-top:6px}
details.notes>summary{font:400 19px var(--serif)}
details.notes .prose p{font-size:16px}
.cites{white-space:nowrap}
.cite{font-size:11px;vertical-align:super;line-height:0;margin-left:2px;color:var(--sec);text-decoration:none;padding:0 1px}
.cite:hover{text-decoration:underline}
.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:4px 40px;max-width:none}
.summary p{margin:0 0 1em;font-size:15px!important;line-height:1.5!important}
.patterns{counter-reset:p;max-width:46em;padding:0;list-style:none;margin:8px 0}
.patterns li{counter-increment:p;position:relative;padding-left:2.2em;margin:0 0 1em;font-size:16px}
.patterns li::before{content:counter(p);position:absolute;left:0;top:-.15em;font:400 23px var(--serif)}
.allsrc{margin-top:12px}
footer{border-top:1px solid var(--hair);margin-top:64px;padding:28px 0 56px;font-size:13px;color:var(--sec)}
footer p{margin:0 0 6px;max-width:60em}
footer a{color:var(--sec)}
[hidden]{display:none!important}
@media (max-width:1100px){.legend{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:820px){
 .wrap{padding:0 20px}
 nav.top ul{padding:0 8px}
 header.band{padding:20px 0 18px}
 header h1{font-size:28px}
 header .lede{font-size:15px}
 .prose p{font-size:16px}
 h2{font-size:28px}
 h3.brand{font-size:19px}
 section.part{padding-top:40px;margin-top:32px}
 .legend{grid-template-columns:1fr 1fr;gap:8px 16px}
 .cols{display:none}
 .rows h3{margin-top:24px}
 details.row>summary,.rows.hw summary,.rows.sw summary,.rows.inst summary{grid-template-columns:minmax(0,1fr) auto 20px;gap:6px 12px;padding:14px 0}
 .name{grid-column:1;grid-row:1}
 .st{grid-column:2;grid-row:1}
 .chev{grid-column:3;grid-row:1}
 .time,.note{grid-column:1/-1}
 .mlabel{display:inline;color:var(--sec)}
 .body{grid-template-columns:1fr;gap:8px}
 .body dl{grid-template-columns:1fr;gap:0}
 .body dt{margin-top:8px}
}
@media (prefers-reduced-motion:reduce){.chev::after{transition:none}}
@media print{nav.top,.tools,.chev{display:none}details>*{display:revert}}
"""

JS = r"""
(function(){
 var active=null;
 var filters=[].slice.call(document.querySelectorAll('.filter'));
 var status=document.getElementById('fstatus');
 function apply(){
  document.querySelectorAll('details.row').forEach(function(r){r.hidden=!!active&&r.dataset.status!==active;});
  document.querySelectorAll('[data-group]').forEach(function(g){g.hidden=!g.querySelector('details.row:not([hidden])');});
  filters.forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.filter===active));});
  var n=document.querySelectorAll('details.row:not([hidden])').length;
  status.textContent=active?('Showing '+n+' entries with this status. '):'';
  document.getElementById('clear').hidden=!active;
 }
 filters.forEach(function(b){b.addEventListener('click',function(){active=(active===b.dataset.filter)?null:b.dataset.filter;apply();});});
 document.getElementById('clear').addEventListener('click',function(){active=null;apply();});
 var ex=document.getElementById('expand');
 ex.addEventListener('click',function(){
  var open=ex.dataset.open!=='1';
  document.querySelectorAll('details.row').forEach(function(d){d.open=open;});
  ex.dataset.open=open?'1':'0';ex.textContent=open?'Collapse all':'Expand all';
 });
 function reveal(id){
  var t=document.getElementById(id);if(!t)return;
  for(var p=t.parentElement;p;p=p.parentElement){if(p.tagName==='DETAILS')p.open=true;}
  t.scrollIntoView({block:'center'});t.classList.add('hl');
 }
 document.addEventListener('click',function(ev){
  var a=ev.target.closest&&ev.target.closest('a.cite');
  if(!a)return;ev.preventDefault();var id=a.getAttribute('href').slice(1);history.replaceState(null,'','#'+id);reveal(id);
 });
 if(location.hash.length>1)reveal(location.hash.slice(1));
 document.querySelector('.tools').hidden=false;
})();
"""

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ethereum leanSPHINCS readiness</title>
<meta name="description" content="Research notes on whether wallets, custodians, HSMs, cloud key services and MPC can sign post-quantum Ethereum transactions with leanSPHINCS (EIP-8141). Not advice.">
<meta property="og:title" content="Ethereum leanSPHINCS readiness">
<meta property="og:description" content="Which signing systems are PQAI ready for Ethereum. Research notes as of {e(D.AS_OF)}.">
<style>{CSS}</style>
</head>
<body>
<header class="band"><div class="wrap">
<h1>Ethereum leanSPHINCS readiness</h1>
<p class="lede">Which signing systems are PQAI ready for Ethereum</p>
<p class="meta">PQAI: post-quantum, post-AI. As of {e(D.AS_OF)}</p>
</div></header>
<nav class="top" aria-label="Sections"><ul>
<li><a href="#summary">Summary</a></li>
<li><a href="#networks">Networks</a></li>
<li><a href="#hardware">Hardware wallets</a></li>
<li><a href="#software">Software and demos</a></li>
<li><a href="#custody">Custody</a></li>
<li><a href="#hsm">HSMs</a></li>
<li><a href="#cloud">Cloud</a></li>
<li><a href="#mpc">MPC</a></li>
<li><a href="#layer2">Layer 2s</a></li>
<li><a href="#exchanges">Exchanges</a></li>
<li><a href="#sources">Sources</a></li>
</ul></nav>
<main class="wrap">
<p class="disclaimer"><strong>Research notes, not advice.</strong> Some claims are unverified; prototype code is experimental and not security reviewed.</p>

<section class="part" id="summary">
<h2>Summary</h2>
<div class="prose summary">{summary_html}</div>
</section>

<section class="part" id="networks">
<h2>Where to try it</h2>
<p class="intro">Networks for post-quantum Ethereum transactions and whether the public can use them, as of {e(D.AS_OF)}.</p>
<ol class="patterns">{networks_html}</ol>
</section>

<section class="part" id="status">
<h2>Status key</h2>
<p class="intro">Each entry says whether the product can sign leanSPHINCS for Ethereum. Select a status to show only those entries; select it again to show all.</p>
<ul class="legend">{legend}</ul>
<div class="tools" hidden><button type="button" id="expand">Expand all</button><button type="button" id="clear" hidden>Show all statuses</button><span class="status" id="fstatus" role="status" aria-live="polite"></span></div>
</section>

<section class="part" id="hardware">
<h2>Hardware wallets</h2>
<p class="intro">Brands in alphabetical order, with their models beneath. Select a model for its chip, secure element, firmware access, announced PQ features, links and sources. Signing times are estimates for one leanSPHINCS signature.</p>
<div class="sticky-cols">{head_row("hw")}</div>
{hardware}
{notes_block("Notes on hardware wallets", hw_notes)}
</section>

<section class="part" id="software">
<h2>Software wallets, demos and research projects</h2>
<p class="intro">{e(D.SOFTWARE_INTRO)}</p>
<div class="sticky-cols">{head_row("sw")}</div>
{software}
</section>

<section class="part" id="custody">
<h2>Custody and wallet infrastructure</h2>
<p class="intro">None of these providers ships leanSPHINCS. Each entry says what kind of company it is: a custodian holding client assets, a technology vendor, or both. The path tag says how a product could still take part: custom code inside its security boundary, a vendor-only change, or a wrapper or co-signer role (protecting the seed, or adding a classical approval key) next to a leanSPHINCS signer that runs elsewhere.</p>
<div class="sticky-cols">{head_row("inst")}</div>{group("Custody providers", az(D.CUSTODY), "inst")}
<h3 class="patterns-h">How an institution could use leanSPHINCS today</h3>
<ol class="patterns">{"".join(f"<li><strong>{e(a)}</strong> {S(b)}</li>" for a, b in patterns)}</ol>
</section>

<section class="part" id="hsm">
<h2>Hardware security modules</h2>
<p class="intro">An HSM that ships SLH-DSA does not, by that fact, support leanSPHINCS. The realistic route is custom code inside the HSM, which needs engineering and, for certified products, revalidation.</p>
<div class="sticky-cols">{head_row("inst")}</div>{group("HSM vendors", az(D.HSM), "inst")}
{notes_block("Notes on HSMs and server signing", inst_notes)}
</section>

<section class="part" id="cloud">
<h2>Cloud key services and confidential computing</h2>
<p class="intro">Grouped by provider, A to Z. Cloud key services offer ML-DSA at most. Confidential computing can run a customer's own leanSPHINCS signer, with the key service releasing the seed only to an attested workload.</p>
<div class="sticky-cols">{head_row("inst")}</div>{"".join(group(t, az(items), "inst", "service") for t, items in D.CLOUD)}
</section>

<section class="part" id="mpc">
<h2>MPC and threshold research</h2>
<p class="intro">Threshold ECDSA and Schnorr work because signature shares combine linearly. Hash-based signatures have no such structure, so threshold leanSPHINCS would mean generic MPC over a few hundred thousand Keccak permutations per signature.{S("{i15,i36,i44}")}</p>
<p class="intro"><strong>Not possible applies to a protocol, not to its vendor.</strong> A vendor's current ECDSA or EdDSA protocol cannot produce leanSPHINCS, so it is marked not possible with the vendor's outlook beside it. Fireblocks says its PQ signing work covers hash-based schemes and is researching PQ threshold schemes, Dfns names threshold SLH-DSA as a target, Silence Laboratories has a hash-based threshold demo, Fordefi researchers published two-party SLH-DSA, and Project Eleven claims leanSPHINCS MPC in early access.{S("{i5,i6,i90,i94,i45,i95}")} Until a construction is published and reviewed, treat these as research, not products. Vendors are listed A to Z, with academic work last.</p>
<div class="sticky-cols">{head_row("inst")}</div>{"".join(group(t, az(items), "inst") for t, items in D.MPC)}
</section>

<section class="part" id="layer2">
<h2>Layer 2 networks</h2>
<p class="intro">The five largest Ethereum layer 2s on ETHBEAT (formerly L2BEAT) by total value secured, as of {e(D.L2_AS_OF)}, largest first. None lets users sign with leanSPHINCS yet, and none follows Ethereum upgrades automatically, so a post-quantum account on Ethereum does not by itself work on them. Each entry covers what the operator has published for user accounts and for its own keys. For each network's quantum-vulnerable contracts and multisig signers, see <a href="https://ethbeat.org/pqai">ETHBEAT's PQAI dashboard</a>.{S("{i124,i125}")}</p>
<div class="sticky-cols">{head_row("inst")}</div>{group("Layer 2 networks", D.L2, "inst", "network")}
</section>

<section class="part" id="exchanges">
<h2>Centralized exchanges</h2>
<p class="intro">Ten major exchanges, ordered by the ETH each holds where a figure is published, as of {e(D.CEX_AS_OF)}. The figures come from published wallets, filings and audits, with different methods and dates; see the <a href="{REPO}/blob/main/institutional.md">institutional notes</a>. The status asks whether a user's leanSPHINCS account can deposit and withdraw: after migration the account has contract code and sends EIP-8141 transactions, and no exchange has said how it will treat them yet. Each entry also covers the exchange's own post-quantum plans and custody, as published.{S("{i136,i157,i160}")}</p>
<div class="sticky-cols">{head_row("inst")}</div>{group("Centralized exchanges", D.CEX, "inst", "exchange")}
</section>

<section class="part" id="sources">
<h2>Sources</h2>
<p class="intro">Every entry above lists its own sources. The full list is below, numbered as cited. Secondary and older sources are marked. Full research notes: <a href="{REPO}/blob/main/retail.md">retail wallets</a> and <a href="{REPO}/blob/main/institutional.md">institutional signing</a>.</p>
<details class="allsrc"><summary>All sources ({len(SOURCES)})</summary><ol>{all_sources}</ol></details>
</section>
</main>
<footer><div class="wrap">
<p>{e(DISCLAIMER)}</p>
<p>Text licensed under <a href="{REPO}/blob/main/LICENSE">CC BY 4.0</a>. Copyright (c) 2026 Benjamin Evans Chodroff. Corrections are welcome as <a href="{REPO}/issues">GitHub issues</a>.</p>
<p>Not affiliated with, reviewed or endorsed by any vendor named here. Product names are trademarks of their owners.</p>
</div></footer>
<script>{JS}</script>
</body>
</html>
"""

for bad in ("\u2014", "\u00b7", " & ", "on-chain"):
    if bad in re.sub(r"https?://[^\s\"<]+", "", page).replace("&amp;", ""):
        sys.exit(f"house rule check failed: {bad!r} in output")
open(os.path.join(ROOT, "index.html"), "w").write(page)
print(f"index.html: {len(page):,} bytes, {len(SOURCES)} sources, hardware {hw_counts}")
