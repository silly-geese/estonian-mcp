"""Tests for check_compound_familiarity's neighbour signal, the evidence
for offering no verdict on invention, and the bundled crawl list.

`_neighbour_signal` is pure, so it is tested here WITHOUT loading the 33 MB
fastText model. Every fixture is nearest-neighbour data captured from the
production model (fastText-et-medium), the five neighbours the tool shows.

The tool used to flag an unattested compound as a likely coinage
when its nearest real neighbour scored under a similarity gate (0.60, then
0.55). The fixtures are why it no longer does: real compounds, from rental
copy to ERR news, score as low as the coinages the gate was kept for, so a
threshold that catches one coinage flags ordinary Estonian with it.
`no_threshold_separates_real_from_coined` pins that, so that a gate is not
re-added on the strength of a few coinages.

`crawl_list` checks data/crawl_compounds.txt.gz, the compound lemmas of the
2 million word forms behind the model (`in_crawl`), which ships in the
repository and so needs no resources either.

Run via:

    uv run python tests/test_familiarity.py
"""
from __future__ import annotations

import gzip
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server

failures: list[str] = []


def check(label: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  PASS {label}")
    else:
        failures.append(f"{label}: {detail}")
        print(f"  FAIL {label} {detail}")


# Ordinary Estonian outside the 100K vocabulary and WordNet (unless noted),
# nearest neighbour a real word. (word, neighbours)
REAL = [
    # Rental words. `rendipäev` is the word a client was told was suspect.
    ("rendipäev", [
        ("Jaanipäev", 0.5499), ("spordipäev", 0.548), ("Isadepäev", 0.527),
        ("reisipäev", 0.519), ("Teatripäev", 0.516),
    ]),
    ("rendiaeg", [
        ("rendi", 0.539), ("rendileping", 0.538), ("kasutusrent", 0.518),
        ("sõidukidHobidKokandusKultuur", 0.5), ("üürileping", 0.498),
    ]),
    # Published ERR articles. In about 180,000 characters the gate flagged
    # 27 compounds, all of them real; these are five.
    ("maailmakord", [
        ("võidukäik", 0.5498), ("sõidukidHobidKokandusKultuur", 0.539),
        ("akord", 0.536), ("maailm", 0.534), ("maailmapilt", 0.525),
    ]),
    ("frantsiisitasu", [
        ("tasu", 0.545), ("müügimaksu", 0.513), ("maksumäär", 0.512),
        ("maksumäära", 0.501), ("autoritasu", 0.499),
    ]),
    ("ohutase", [
        ("ohutu", 0.541), ("ohutus", 0.513), ("tase", 0.503),
        ("ohutuse", 0.492), ("ohutud", 0.472),
    ]),
    ("eetriaeg", [
        ("eetris", 0.534),
        ("записиТелепрограммаRaadioVikerraadioOtseJärelkuulamineSaatekavaPodcastidRaadioteaterRaadio", 0.533),
        ("записиТелепрограммаVikerraadioOtseEsilehtJärelkuulamineSaatekavaPodcastidRaadioteaterRaadio", 0.531),
        ("eetrisse", 0.501),
        ("kleididSukkpüksidSokidTriibulisedAllEcoUudisedAlumine", 0.501),
    ]),
    ("sabotaažiakt", [
        ("sõjakuritegude", 0.456), ("lõhkeainete", 0.45),
        ("tasumineRekvisiidid", 0.434), ("KoolKudumidPolosärgidTriiksärgid", 0.433),
        ("piinamise", 0.431),
    ]),
    # Business and household Estonian from the 0.6.1 calibration, every one
    # flagged by the 0.60 gate. `pilveteenus` is in WordNet, which is the
    # only thing that kept the 0.55 gate off it.
    ("pilveteenus", [
        ("makseteenuse", 0.536), ("teenus", 0.536),
        ("mobiilirakendus", 0.526), ("Eraklient", 0.522),
        ("püsikliendiprogramm", 0.522),
    ]),
    ("hinnakujundus", [
        ("müügihind", 0.563), ("kujundus", 0.559),
        ("ÜhisgümnaasiumKudumidPolosärgidPüksid", 0.546),
        ("turuhind", 0.537), ("logogaPüksid", 0.527),
    ]),
    ("kliendibaas", [
        ("klienditugi", 0.566), ("püsikliendiprogramm", 0.55),
        ("ettevõte", 0.546), ("kliendid", 0.525), ("klientide", 0.523),
    ]),
    ("klikkimismäär", [
        ("klikkides", 0.586), ("klikkida", 0.529), ("kliki", 0.526),
        ("määr", 0.515), ("klikki", 0.513),
    ]),
    ("koolitoit", [
        ("toit", 0.59), ("lennukitoit", 0.583), ("kiirtoit", 0.546),
        ("koolipäev", 0.542), ("kooli", 0.54),
    ]),
    ("müügilehter", [
        ("müügile", 0.599), ("ÖKOtooded", 0.545),
        ("lehvidSpordiriidedTeklidPõlvikud", 0.541), ("müügil", 0.536),
        ("seelikAksessuaaridTeklidSpordiriidedPõlvikud", 0.534),
    ]),
    # A junk tail behind a real nearest neighbour is still a usable signal.
    ("pildiandmestik", [
        ("andmestik", 0.71), ("andmestiku", 0.59), ("juhtmestik", 0.526),
        ("graafikaKunst", 0.506), ("kunstitarbedMõõdutabelidTellimise", 0.496),
    ]),
]

# Coinages. The first two were the gate's only catches.
COINED = [
    # Literal English "train of thought"; real Estonian is mõttekäik.
    ("mõtteliin", [
        ("kaitseliin", 0.536),
        ("KoolKudumidPolosärgidTriiksärgid", 0.5),
        ("GümnaasiumKudumidPolosärgidTriiksärgid", 0.49),
        ("HumanitaargümnaasiumKudumidPolosärgidTriiksärgid", 0.48),
        ("PõhikoolKudumidPolosärgidTriiksärgid", 0.47),
    ]),
    ("andmejanu", [
        ("andmevahetuse", 0.547), ("andmemahu", 0.531), ("andmeid", 0.525),
        ("andmetöötluse", 0.521), ("andmesubjekti", 0.513),
    ]),
    ("toortõlkeoht", [
        ("masintõlke", 0.571), ("toormaterjali", 0.556), ("tõlke", 0.523),
        ("kihtFliisidPluusidPüksid", 0.52), ("toorainet", 0.517),
    ]),
    ("sõnumivedur", [
        ("vedur", 0.593), ("sõnumit", 0.586), ("sõnum", 0.574),
        ("auruvedur", 0.548), ("sõnumeid", 0.527),
    ]),
]

# The nearest neighbour is a scrape-artifact token: fastText fell back to
# character n-grams and landed in a hub, where real (`lisakäive`,
# `otsingureklaam`, `sisuaudit`) and coined (`klõpsusild`, `kliendivalu`)
# words look the same.
JUNK = [
    ("lisakäive", [
        ("kihtFliisidPluusidPüksid", 0.67), ("pluusidPolosärgidPüksid", 0.669),
        ("särgidT-särgidKampsunidDressipluusidTeksasedPüksid", 0.665),
        ("ajakiriHead", 0.66), ("loodTänane", 0.658),
    ]),
    ("otsingureklaam", [
        ("otsingVaruosaotsingTagasisideRehvide", 0.67), ("reklaam", 0.655),
        ("otsingVaruosaotsingRehvide", 0.654), ("otsingMuuseum", 0.641),
        ("0383Onlinereklaam", 0.631),
    ]),
    ("sisuaudit", [
        ("ÜhisgümnaasiumKudumidPolosärgidPüksid", 0.605),
        ("põhjalTripAdvisori", 0.603), ("terviktekstRedaktsiooni", 0.603),
        ("SOTSIAALMEEDIASMOBIILIRAKENDUS", 0.598),
        ("ErakoolKudumidPolosärgidPluusid", 0.595),
    ]),
    ("klõpsusild", [
        ("pluusidPolosärgidPüksid", 0.656),
        ("ÜhisgümnaasiumKudumidPolosärgidPüksid", 0.655),
        ("TallinnOtseEsilehtMuusikaPoodUudisedHaridusAjalugu", 0.648),
        ("option.heading", 0.646), ("KeskkoolKudumidPolosärgidPluusid", 0.644),
    ]),
    ("kliendivalu", [
        ("esitamineKauba", 0.559), ("loodTänane", 0.558),
        ("lehvidSukkpüksidPolosärgidTeklidSpordiriidedVanalinna", 0.554),
        ("100SetoMaa", 0.553),
        ("särgidT-särgidKampsunidDressipluusidTeksasedPüksid", 0.549),
    ]),
]


def signal_cases() -> None:
    print("neighbour signal (captured production data)")
    for word, nbrs in REAL + COINED:
        got = server._neighbour_signal(nbrs)
        check(f"{word}: usable", got == "usable", got)
    for word, nbrs in JUNK:
        got = server._neighbour_signal(nbrs)
        check(f"{word}: none", got == "none", got)
    check("no neighbours: none", server._neighbour_signal([]) == "none")


def no_threshold_separates_real_from_coined() -> None:
    """The reason there is no verdict. A gate flags an unattested compound
    whose nearest real neighbour scores under it. To catch even the
    lowest-scoring coinage it must sit above that score, and every real
    compound under it is flagged too."""
    print("no similarity threshold separates real from coined")
    real = sorted((nbrs[0][1], word) for word, nbrs in REAL)
    coined = sorted((nbrs[0][1], word) for word, nbrs in COINED)
    lowest_coined, which = coined[0]
    flagged = [word for score, word in real if score <= lowest_coined]
    check(f"a gate that catches {which} ({lowest_coined}) flags real words",
          len(flagged) >= 3, str(flagged))
    check("a real compound scores under every coinage",
          real[0][0] < lowest_coined, f"{real[0]} vs {coined[0]}")


def junk_detector() -> None:
    print("scrape-junk detector")
    check("camelCase token is junk",
          server._looks_like_scrape_junk("KoolKudumidPolosärgid") is True)
    check("internal-capital token is junk",
          server._looks_like_scrape_junk("kihtFliisidPüksid") is True)
    check("normal lowercase word is not junk",
          server._looks_like_scrape_junk("ravikindlustus") is False)
    check("leading-capital proper noun is not junk",
          server._looks_like_scrape_junk("Raudteejaam") is False)


def crawl_list() -> None:
    print("crawl compound list (data/crawl_compounds.txt.gz)")
    path = Path(server.__file__).resolve().parent / "data" / "crawl_compounds.txt.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        lines = f.read().splitlines()
    header = [line for line in lines if line.startswith("#")]
    words = [line for line in lines if not line.startswith("#")]
    check("a header names the source and its license",
          lines[:len(header)] == header
          and any("cc.et.300" in line for line in header)
          and any("CC-BY-SA-3.0" in line for line in header), str(header))
    check("sorted, without duplicates", words == sorted(set(words)))
    check("about 250,000 lemmas", 200_000 < len(words) < 300_000, str(len(words)))
    form = re.compile(r"[a-zšžõäöü]+(?:-[a-zšžõäöü]+)?")
    odd = [w for w in words if not form.fullmatch(w)]
    check("lowercase letters, at most one hyphen", odd == [], str(odd[:5]))
    crawl = server._crawl_compounds()
    check("the server loads every lemma and no comment",
          crawl == frozenset(words), f"{len(crawl)} vs {len(words)}")
    # Ordinary Estonian the 100K vocabulary misses, and the calque that
    # shows attested is not the same as correct.
    for word in ("rendipäev", "lisakäive", "koolitoit", "hinnakujundus",
                 "konversioonimäär", "mõtteliin"):
        check(f"{word} is listed", word in crawl)
    # Rarer real words and coinages: on no list.
    for word in ("päevapakett", "rendiaeg", "klikkimismäär", "andmejanu",
                 "toortõlkeoht", "klõpsusild", "vagunisõit"):
        check(f"{word} is not", word not in crawl)
    check("doubled scrape tokens are dropped", "inimeneinimene" not in crawl)


def no_verdict_left() -> None:
    print("no verdict in the server")
    check("the gate and the verdict function are gone",
          not hasattr(server, "_FAMILIARITY_SUSPECT_SCORE")
          and not hasattr(server, "_familiarity_verdict"))
    check("the output schema has no suspect list",
          "suspect_compounds" not in server._CompoundFamiliarityResult.__annotations__)


signal_cases()
no_threshold_separates_real_from_coined()
junk_detector()
crawl_list()
no_verdict_left()

if failures:
    print(f"\n{len(failures)} failure(s):")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("\nall familiarity tests passed")
