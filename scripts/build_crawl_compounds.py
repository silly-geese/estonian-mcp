"""Build data/crawl_compounds.txt.gz, the compound nouns of the web crawl
behind the fastText model.

check_compound_familiarity and check_domain_terms count a compound as
attested when its lemma is in this list (`in_crawl`). The shipped model
keeps only the 100,000 most frequent word forms, which leaves out much
ordinary Estonian (`rendipäev`, `lisakäive`). The original cc.et.300 model
lists 2,000,000 forms, each seen at least 10 times in its corpus of about
843 million tokens (Common Crawl and Wikipedia). This script reads that word
list, lemmatises every form with Vabamorf, and keeps the lemmas of compound
nouns (a noun reading with two or more root tokens).

Run from the repo root:

  uv run python scripts/build_crawl_compounds.py

The word list sits at the start of cc.et.300.bin.gz, before the vectors, so
the script streams the download only until the list ends (a few minutes)
and never fetches the 4.5 GB of vectors. With the file already on disk
(scripts/build_fasttext.py keeps it in .context/models/), it reads that
instead. `--save-words FILE` keeps the word list as `word<TAB>count` lines
and `--words FILE` builds from such a file. Lemmatising takes about 10
minutes.

The output is sorted, gzipped without a timestamp and depends only on the
word list and the locked estnltk version, so a rebuild with the same lock
gives the same list.

Forms are kept when they are letters only, with at most one hyphen; mixed
case marks a scrape artifact (`KoolKudumidPolosärgid`), and two or more
hyphens a URL slug (`maksustamine-ei-lahenda-probleem`). A compound whose
root tokens are all the same word (`inimeneinimene`) is dropped as a
doubled scrape token.

License: cc.et.300 is CC-BY-SA-3.0 (Grave et al., LREC 2018,
https://fasttext.cc/docs/en/crawl-vectors.html). The list this script
produces inherits CC-BY-SA-3.0. See NOTICE.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import re
import struct
import sys
import time
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_URL = "https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.et.300.bin.gz"
LOCAL_GZ = REPO_ROOT / ".context" / "models" / "cc.et.300.bin.gz"
OUT = REPO_ROOT / "data" / "crawl_compounds.txt.gz"

FASTTEXT_MAGIC = 793712314
FORM = re.compile(r"[a-zšžõäöü]+(?:-[a-zšžõäöü]+)?")
BATCH = 5000


def read_word_list(raw) -> list[tuple[str, int]]:
    """Parse the dictionary at the start of a fastText .bin stream and stop
    there. Returns [(word, count)]."""
    def take(n: int) -> bytes:
        data = raw.read(n)
        if len(data) != n:
            raise EOFError("the fastText file ends inside its word list")
        return data

    magic, version = struct.unpack("<ii", take(8))
    if magic != FASTTEXT_MAGIC:
        raise ValueError(f"not a fastText model (magic {magic})")
    take(12 * 4 + 8)  # training arguments: 12 int32 and one double
    size, _nwords, _nlabels = struct.unpack("<iii", take(12))
    ntokens, _pruneidx = struct.unpack("<qq", take(16))
    words: list[tuple[str, int]] = []
    for _ in range(size):
        word = bytearray()
        while (byte := take(1)) != b"\0":
            word += byte
        count, _entry_type = struct.unpack("<qb", take(9))
        words.append((word.decode("utf-8", "replace"), count))
    print(f"  fastText format {version}: {size:,} forms, {ntokens:,} tokens")
    return words


def load_words(args: argparse.Namespace) -> list[tuple[str, int]]:
    if args.words:
        print(f"[1/3] reading the word list from {args.words}")
        words = []
        with open(args.words, encoding="utf-8") as f:
            for line in f:
                word, count = line.rstrip("\n").rsplit("\t", 1)
                words.append((word, int(count)))
        return words
    source = args.source or (str(LOCAL_GZ) if LOCAL_GZ.exists() else SRC_URL)
    print(f"[1/3] reading the word list from {source}")
    t0 = time.time()
    if source.startswith("https://"):
        request = urllib.request.Request(source, headers={"User-Agent": "estonian-mcp-build"})
        with urllib.request.urlopen(request, timeout=60) as response:
            words = read_word_list(gzip.GzipFile(fileobj=response))
    elif source.endswith(".gz"):
        with gzip.open(source, "rb") as f:
            words = read_word_list(f)
    else:
        with open(source, "rb") as f:
            words = read_word_list(f)
    print(f"  done in {time.time() - t0:.0f} s")
    if args.save_words:
        with open(args.save_words, "w", encoding="utf-8") as f:
            f.writelines(f"{w}\t{c}\n" for w, c in words)
        print(f"  saved to {args.save_words}")
    return words


def candidate_forms(words: list[tuple[str, int]]) -> list[str]:
    """Lowercased forms worth analysing; see the module docstring."""
    forms: set[str] = set()
    for word, _count in words:
        if word[1:] != word[1:].lower() and word != word.upper():
            continue
        lowered = word.lower()
        if FORM.fullmatch(lowered):
            forms.add(lowered)
    return sorted(forms)


def compound_lemmas(forms: list[str]) -> set[str]:
    from estnltk.vabamorf.morf import Vabamorf

    vabamorf = Vabamorf.instance()
    lemmas: set[str] = set()
    t0 = time.time()
    for start in range(0, len(forms), BATCH):
        batch = forms[start:start + BATCH]
        analysed = vabamorf.analyze(batch, disambiguate=False, guess=False, propername=False)
        for result in analysed:
            for reading in result["analysis"]:
                roots = reading["root_tokens"]
                if (reading["partofspeech"] == "S" and len(roots) >= 2
                        and len(set(roots)) > 1):
                    lemmas.add(reading["lemma"].lower())
        if start // BATCH % 40 == 0:
            print(f"  {start + len(batch):,} of {len(forms):,} forms, "
                  f"{len(lemmas):,} lemmas, {time.time() - t0:.0f} s")
    return lemmas


def write(lemmas: set[str], words: int, out: Path) -> None:
    from importlib.metadata import version

    header = [
        "# Compound noun lemmas in the word list of the fastText model cc.et.300",
        f"# (Common Crawl and Wikipedia; {words:,} word forms),",
        f"# lemmatised with Vabamorf (estnltk {version('estnltk')}).",
        f"# Source: {SRC_URL}",
        "# CC-BY-SA-3.0, from Grave et al., \"Learning Word Vectors for 157",
        "# Languages\", LREC 2018. Built by scripts/build_crawl_compounds.py.",
    ]
    body = "".join(line + "\n" for line in header + sorted(lemmas)).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f,
                                             compresslevel=9, mtime=0) as gz:
        gz.write(body)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"[3/3] wrote {len(lemmas):,} lemmas to {out} "
          f"({out.stat().st_size:,} bytes, sha256 {digest})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--source", help="cc.et.300.bin or .bin.gz (path or https URL); "
                        "default: .context/models/cc.et.300.bin.gz if present, else the download")
    parser.add_argument("--words", help="build from word<TAB>count lines instead")
    parser.add_argument("--save-words", help="also write the word list as word<TAB>count lines")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    words = load_words(args)
    forms = candidate_forms(words)
    print(f"[2/3] lemmatising {len(forms):,} candidate forms with Vabamorf")
    lemmas = compound_lemmas(forms)
    write(lemmas, len(words), args.out)


if __name__ == "__main__":
    sys.exit(main())
