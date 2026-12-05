# Changelog

All notable user-facing changes to this MCP server.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/);
versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.2.0] - 2026-12-05

Ordinary Estonian compounds are no longer reported as unknown or likely
invented. `check_compound_familiarity` and `check_domain_terms` check a
compound against the word list of the whole web crawl behind the
fastText model, not only its 100,000 commonest forms, and the similarity
verdict that called real words coinages is gone.

### Added

- **A fourth attestation source, the compounds of the crawl
  (`in_crawl`).** The fastText model keeps the 100,000 most frequent word
  forms of its corpus of about 843 million tokens, and a form needs about
  490 occurrences to be among them, so much ordinary Estonian was
  unattested: `rendipäev`, `lisakäive`, `koolitoit`, `hinnakujundus`. The
  original cc.et.300 model lists 2 million forms, each seen at least 10
  times. `data/crawl_compounds.txt.gz` (1 MB, 252,246 lemmas) holds
  every compound noun among them, lemmatised with Vabamorf, and
  `scripts/build_crawl_compounds.py` rebuilds it. On the ERR sample
  below, the share of compounds on no list falls from 47% to 16%; of
  36 everyday rental compounds, from 30 to 12. Attested means in
  use, not good Estonian: the calque `mõtteliin` is in the crawl, while
  `päevapakett` and `rendiaeg` are still on no list. The list is
  CC-BY-SA-3.0, like the model (see NOTICE), and takes about 24 MB of
  the server's memory.

### Changed

- **`check_domain_terms` reports fewer compounds.** A compound the crawl
  list attests is no longer reported, as one in the 100K vocabulary or
  WordNet never was. Compounds on no list, such as `vagunisõit`, still
  are.

### Removed

- **Python 3.11.0 to 3.11.4.** `requires-python` is now
  `>=3.11.5,<3.14`. Soup Sieve arrives under `beautifulsoup4` ->
  `estnltk`, and 4.0 is the first release with the fix for
  CVE-2026-126190 (GHSA-mmhr-3c5m-f64f, high: polynomial-time denial of
  service in the descendant combinator); it needs Python 3.11.5, and no
  2.x release carries the fix. The lock already gave 3.11.5 and later
  Soup Sieve 4.1 but left 3.11.0 to 3.11.4 on 2.10. The container image
  (Python 3.13), the hosted server and CI are on 4.1 and do not change.
  The lock drops Soup Sieve 2.10 and nothing else moves.
- **`is_suspect` and `suspect_compounds` (`check_compound_familiarity`).**
  See Fixed. `attested`, `unattested_compounds`, `neighbours` and
  `neighbour_quality` are unchanged, and the summary drops its sentence
  about weak neighbours.

### Fixed

- **`check_compound_familiarity` no longer marks ordinary Estonian as a
  likely coinage.** An agent checking Estonian copy was told `rendipäev`
  was suspect: its nearest fastText neighbour scored 0.5499, under the
  0.55 gate. The gate was kept to catch coined compounds, so it was
  measured on native text. In about 180,000 characters of ERR news it
  flagged 27 compounds, every one from a published article and most of
  them everyday words (`maailmakord`, `maailmarahu`, `ohutase`,
  `eetriaeg`, `välilava`, `frantsiisitasu`, `liitlassuhe`, `patiseis`),
  some scoring as low as 0.456 (`sabotaažiakt`); among everyday rental
  words it also flagged `rendiaeg` (0.539). The two coinages it caught,
  `mõtteliin` (0.536) and `andmejanu` (0.547), score inside that band,
  so no threshold holds them and releases the real words. The tool now
  reports attestation and the neighbours, and offers no verdict on
  invention. Its description and the skill also say that unattested
  (`päevapakett` is) is no reason to report a word as unknown.
- **`scripts/fetch_resources.py` no longer crashes when the fastText
  path is a directory.** It stopped with `IsADirectoryError` while
  checking the existing file; it now reports that the path is not a
  regular file and exits non-zero, as for any other failed download.
  Thanks to @siimtolk (#100).

## [1.1.1] - 2026-11-02

### Fixed

- **Parallel tool calls no longer break `synonyms` or crash the server.**
  Version 2 of the MCP SDK, which 1.1.0 moved to, runs each tool call on
  a pool of worker threads, where version 1 ran them one at a time.
  EstNLTK's WordNet keeps one SQLite connection, usable only on the
  thread that opened it, and one cursor for every lookup. On any other
  thread `synonyms` failed ("SQLite objects created in a thread can only
  be used in that same thread"), `check_term_consistency` reported
  itself `degraded`, and `check_compound_familiarity` lost its WordNet
  evidence. A call refused that way still frees the statement the
  owning thread is reading, so within seconds of parallel calls the
  server died of a segmentation fault. Every tool now runs on one
  thread, one call at a time, as before 1.1.0, while the HTTP layer
  keeps answering. `tests/test_parallel_calls.py` makes 64 calls at once
  and compares each answer with the same call made alone.

## [1.1.0] - 2026-10-29

The server now runs on version 2 of the MCP Python SDK (`mcp` 2.3), and
so also speaks protocol revision 2026-07-28. Nothing changes for a
client: `tools/list` is the same JSON as 1.0.2's (names, descriptions,
annotations, schemas), and so is every `tools/call` answer we compared,
results and error messages alike, over stdio and HTTP; only the order of
keys in the envelope differs. Clients on `mcp` 1.30 and 2.3 both
connect, and the hosted server still answers protocol 2025-03-26.

### Added

- **Protocol 2026-07-28.** A client that speaks it, as the 2.x SDK does
  by default, sends no `initialize`: it opens with `server/discover` and
  carries the protocol version in each request. The results are the
  same one compact JSON text block and `structuredContent`, plus the
  fields that revision requires (`resultType`, and the server's name and
  version in `_meta`). Revisions 2024-11-05 to 2025-11-25 are served as
  before, through the `initialize` handshake.
- `/metrics` counts `server/discover` in `mcp_methods`, and in
  `sessions_total`, since a 2026-07-28 client has no `initialize` to
  count.

### Changed

- **`mcp[cli,rich]>=2.3,<3`**, from `mcp[cli]>=1.28,<2`. The SDK now
  ships its protocol types as `mcp-types` and brings `opentelemetry-api`
  and `httpx2`; `httpx`, `httpx-sse` and `pydantic-settings` leave the
  lock. `rich` is named because the server's logs go through its
  handler, which until now arrived only by way of `typer`.
- The `initialize` result no longer lists an empty `experimental`
  capability.
- For self-hosters: `subscriptions/listen` is not served, as there are no
  resources to subscribe to. The SDK's OpenTelemetry spans run on the
  API's no-op tracer: no OpenTelemetry SDK or exporter is installed, so
  nothing leaves the process. `tools/list` sets no cache hint and changes
  only with a release.

### Notes

- A tool failure the SDK did not expect is answered, as in 1.x, with
  `Error executing tool <name>: <reason>`. The 2.x SDK would drop the
  reason, and the server's own refusals (an input over the size limit, a
  word with a space, a missing resource) are ordinary exceptions whose
  reason says what to do.
- Tool failures are still kept out of the log. The 2.x SDK logs each one
  with its reason, which can quote the caller's text; the server answers
  them itself instead (see PRIVACY.md).

## [1.0.2] - 2026-10-29

### Security

- **nltk** 3.10.3 -> 3.10.4, for GHSA-j456-xh4h-cpf2 (high):
  `WekaClassifier` passed an unvalidated, caller-controlled model path
  to the Weka JVM, outside `nltk.pathsec` containment. nltk arrives
  under `estnltk` and serves `punkt_tab` only: the server never loads a
  Weka model, no tool takes a path, and the image has no Java runtime.
  Patched regardless. 3.10.4 also confines nltk's model save and load
  methods to its data directories, the subject of GHSA-8mgp-746c-j5xp,
  which 0.6.2 left knowingly open. Its downloader now keeps an archive
  private (0600) and extracts `punkt_tab` beside it, so
  `scripts/fetch_resources.py` and the image work as before.

### Changed

- **Dependabot updates `uv.lock` with `pyproject.toml`**, and CI installs
  with `uv sync --locked`, which fails when the two disagree. Dependabot
  used the `pip` ecosystem, which changes `pyproject.toml` alone, while CI
  installed the old locked version with `--frozen`: #88 widened `mcp` to a
  major version the server does not run on, and passed.

## [1.0.1] - 2026-10-29

### Fixed

- **Log lines no longer leak into the stdio protocol channel**
  ([#87](https://github.com/silly-geese/estonian-mcp/pull/87),
  contributed by @martin-tnc). `import estnltk` adds a handler to the
  root logger that prints through `tqdm.write()`, i.e. to stdout, so
  under stdio transport every INFO record (the SDK's "Processing request
  of type CallToolRequest" on each call, gensim's lines while loading
  fastText) went into the JSON-RPC stream. Usually it sat in the stdout
  buffer and was discarded at exit; in a long session the buffer filled,
  a flush put half a log line in front of a response, and the client
  dropped the response as non-JSON: `check_compound_familiarity` hung
  until the client's idle timeout. The handler is now removed at
  startup; logs still go to stderr. `tests/test_stdio_channel.py` runs
  the server unbuffered over stdio and fails on any non-JSON stdout
  line.

## [1.0.0] - 2026-10-29

Estonian that reads as translated from English, and rewrites that grow.
The only Estonian study of AI editors (Sööt, Õiguskeel 2025/4) found all
three models it tested adding kantseliit such as `poolt` and `läbi
viidud` even when told to avoid it, and getting about a third of their
word-order changes wrong, mostly against verb-second order. Studies of
LLM translation find that asking a model to sound natural does little,
while a separate revision pass and pointed feedback help. So this
release adds a check that names the English structure in a draft, and
server instructions that say how to write Estonian and when to run it.

Every rule rests on a current EKI source (ÕS 2025, the EKI teatmik and
keelenõuvakk of 2022 to 2026, the EKI 2026 dictionary) or on EKK or an
author EKI publishes, and each keeps quiet where the same surface is
correct Estonian. On about 2 million characters of ERR news, opinion and
interviews and Estonian Tax and Customs Board and Social Insurance Board
guidance, the new check raised 18 flags: 13 `maks-purpose` style hints
and five sentences that depart from the rule they name. On 1,988 real
Estonian headings it raised none.

### Added

- **`check_translationese(text)`**, 28 tools now:
  - `oma-possessive`: the subject's own thing is `oma` (EKK): `Palun
    saatke meile teie andmed` → `oma andmed`, `Me täname meie kliente` →
    `oma kliente`. Only when every verb of the clause, and any subject
    pronoun, agree on the possessive's person, so `Saadame teile teie
    arve`, `Teie tellimus on teel` and `meie hüvitatav osa` (the
    participle's agent) stay quiet. Third person is not checked.
  - `pronoun-after-verb`: `lähtume me` → `lähtume` (EKI teatmik,
    Tekstisidusus, 2026). Not in a question.
  - `subject-pronoun`: three or more sentences, and a third or more of
    them, open with `Ma` or `Me` although the verb ending shows the person
    (EKI teatmik, Kirjutaja mina, 2026). Reported once; a style hint.
  - `verb-second`: after a fronted subordinate clause the verb comes next
    (EKK: `Kui saabub kevad, muutub ka meeleolu paremaks`): `Kui tellimus
    on kinnitatud, me saadame arve` → `saadame`. A short pronoun or a
    common-noun subject only; `siis`, a negated verb, a long contrastive
    pronoun (`mina ootan`) and a parenthetical (`ma arvan`) stay quiet, and
    so does a pronoun after an adverb (`Eile ma läksin`), which EKK calls
    `üsna tavaline`.
  - `saama-future`: `saab olema` → `on / tuleb`, `saab toimuma` →
    `toimub` (EKK). `Seda saab teha`, `hakkama saama`, `minema saama` and
    the past `sai õppima` are left alone.
  - `maks-infinitive`: a noun's da-infinitive written as maks (`ettepanek
    võtmaks` → `ettepanek võtta`), which an EKI publication calls `lausa
    vale`. `maks-purpose`: `Tagamaks` → `et tagada`, and after a verb of
    motion the ma-infinitive (`sõitis Pärnu sõlmimaks` → `sõlmima`); a
    style hint (EKK). The et-clause hint is skipped after an `et` in the
    same sentence, where EKI accepts maks to keep two `et` apart.
  - `mitte-des`: `Mitte leides` → `Leidmata` (EKK). Not in a contrast
    (`mitte lugedes, vaid tehes`).
  - `tanu-negative`: `tänu` before a bad cause → `tõttu`, with the phrase
    in the genitive (`tänu ressursside piiratusele` → `ressursside
    piiratuse tõttu`; Mäekivi, EKI 2013).
  - `english-phrase`: `minu arvamusel` → `minu arvates`, `minu
    vabandused` → `vabandan`, `tunne oma klienti` → `klienditundmise
    põhimõte`.
  - `greeting-punctuation` and `closing-comma` (EKI keelenõuvakk 2026):
    `Hea Mari,` → `Hea Mari!`, `Tere Mari` → `Tere, Mari`,
    `Lugupidamisega,` → `Lugupidamisega`. `Hea kolleeg Tiina!` takes no
    comma and is not flagged.
  - `serial-comma`: `kohvi, teed, ja küpsiseid` → `teed ja` (EKI teatmik,
    Koma). Three short items in a shared case; a comma that closes a
    clause, an apposition, an inserted remark or an address stays.
  - `title-case`: `Meie Teenused Ja Hinnad` → `Meie teenused ja hinnad`
    (EKI teatmik, Pealkiri). Most words of the heading must be
    capitalised, and names and institutions (`Eesti Keele Instituut`,
    `Maksu- ja Tolliamet`) keep theirs.
- **The server instructions say how to write Estonian**: compose from the
  meaning, never word for word from English (Estonian says the same in
  about a quarter fewer words); outside documents, 10 to 15 words a
  sentence, one idea each, no filler or hype; when editing, change only
  what is wrong and never return a longer text unless asked; reread every
  draft as an Estonian editor, then run `check_translationese`. A test
  pins these lines.
- **`check_style`'s description gives the Estonian sentence-length
  norms**: at most 10 to 15 words a sentence for news and web text (the
  state's web-writing guide), against measured averages of about 9 in
  e-mail, 14 in news and 25 in statutes.

### Changed

- **The skill** opens with a workflow for writing or translating into
  Estonian (compose, keep it short outside documents, edit lightly,
  revise in a separate pass), adds `check_translationese` to the checks to
  run on every text you produce, and lists accepted Estonian not to "fix":
  `aset leidma`, `rolli mängima`, `mis puudutab`, `X aastat vana`,
  `rohkem kui`, `läbi` for a means, `täna` for nowadays.
- `check_punctuation` and `check_capitalization` point to the new rules
  for the serial comma, a letter's commas and title case. Their output is
  unchanged.
- Callers pay about 540 more tokens for the tool list and about 120 more
  for the server instructions.

## [0.10.0] - 2026-10-27

New rules in five existing tools, each checked against EKI or the
statute it cites and measured on correct Estonian before it shipped,
and one rule narrowed because EKI accepts what it flagged. Before
release every new rule was attacked with about 2,100 fresh, correct
sentences across news, reports, letters, contracts, statutes, fiction,
tables and code; the 63 false flags, wrong suggestions and slow inputs
that turned up are fixed and pinned in the tests. Every new rule is
precision-first: recall is low on purpose, and the style hints say so
in their explanation.

### Added

- **`check_object_case` checks the government of teavitama and
  teatama.** `teavitama` and `informeerima` take the person in the
  partitive (keda + millest), `teatama` the recipient in the allative
  (kellele + millest): Sõnaveeb, ÕS 2025, EKI "Valik rektsioone", and
  RahaPTS, which uses both in one sentence (§ 49 lg 3^1).
  `teavitama-allative-recipient` flags `Ta teavitas politseile
  õnnetusest` and `kahtlasest tegevusest teavitamine Rahapesu
  Andmebüroole`, with both fixes in `suggestion` (`politseid` or
  `teatama + politseile`), each inflected in the paradigm the allative
  belongs to (`seadmetele` → `seadmeid`, `koolidele` → `koolide`). The
  noun head decides whether the allative is a recipient, so `Teavitame
  kontori kolimisest teisele korrusele` stays quiet, and so do an
  allative owned by a participle or an allative-governing noun or
  adjective (`teavitada isikut talle seatud piirangust`, `lisatoetusest
  peredele`), an experiencer (`meile teadaolevalt`, `kõigile
  üllatuseks`), a post (`kandideerimine ametile`) and an allative after
  a heading line. The prototype raised no flag on the 388 acts in force
  in Riigi Teataja. The narrow `teatama-partitive-person` flags `Teatame
  Teid, et ...` and `Teatame Teid muudatustest`. It stays quiet only when
  `Teid` is not teatama's object but a participle's (`Teid puudutavatest
  muudatustest`); that wording still reads like the error, so write
  `Teatame Teile ...` or `Anname teada ...` there. The tool is also about five times
  faster on long texts (a 100,000-character text took 18 to 25 s).
- **`check_punctuation` flags the comma that closes an embedded
  clause** (EKI õigekirja põhireeglid, reegel 44).
  `comma-after-subordinate-clause`: `Mees, kes seal seisis oli minu
  isa.` → `, oli`; the comma belongs there at the latest, and before a
  main-clause subject that stands right before the verb it goes there
  (`Hommikul, kui ärkasin päike juba paistis` → `, päike`).
  `comma-before-ja-after-subordinate-clause`: after a kes or mis clause,
  a `ja` whose verb changes person back to the main clause's keeps the
  clause comma (reegel 44, märkus 2): `Juhtisin projekti, mis kestis kaks
  aastat ja koolitasin uusi töötajaid.` → `, ja`. A correct `, ja` that
  closes a clause was never flagged and still is not. `ei ... ega`,
  `ei tea kus`, a predicative `-vad` participle (`kes olid sobivad`),
  English names (`Wake on LAN`), table cells, HTML tags, arrows and
  single quotation marks do not trip it.
- **`check_officialese`**:
  - `läbi viima` in every form, not four surface pairs (`viis läbi
    põhjaliku kontrolli`, `on läbi viinud`, `viis uuringu läbi` →
    `korraldas uuringu / tegi uuringu`), and `läbiviimine`, `läbiviija`,
    `läbiviidud`, `läbiviidav`, with `korraldama / tegema` (or `pidama`
    for a meeting) in the same form. The physical sense is skipped:
    routes (`Rada viib läbi metsa`), cables, pipes and threads (`Kaabel
    tuleb läbi viia seinast`, `kaabli läbiviimine`), time spans (`päev
    läbi viisime kaste autosse`), means (`projekti läbi viidi ellu`), the
    numeral `viis` and the fugue term. A style hint: EKI does not
    normalise the phrase.
  - `kusin-tapsemalt`: a letter that opens `Küsin täpsemalt, kas ...`
    gets `Palun täpsustage, ...` / `Sooviksin täpsemalt teada, ...`.
    Plain `Küsin, kas ...`, a plan (`Küsin täpsemalt järgmisel
    kohtumisel`, `..., ja võtan teiega ühendust`), a dialogue line, a
    sentence where the person asked answers (`..., aga ta vaikib`) and a
    question that follows a stated aim stay quiet.
  - `calque-phrase`: translated letter formulas, each anchored on two or
    more words: `sealhulgas, kuid mitte ainult`, `antud juhul / hetkel /
    olukorras` (not the participle: `on antud olukorras, kus ...`),
    `adresseerima` a problem (not a parcel), `ärge kõhelge ... võtmast`
    (rewritten with its own verb: `Ära kõhkle küsimast` → `Küsi
    julgelt`), `kiri leiab teid hästi`, `tänan teid teie ... eest`,
    `vaatan edasi koostööle` (not `vaatas edasi merele`), `Palun leidke
    manuses` (not `Palun leidke aega` or a search instruction). `Leiate
    manusest` and `läbi e-posti` are accepted Estonian and stay quiet.
    `tänasel / praegusel hetkel` join the officialese phrases.
- **`check_numbers`**:
  - `approximate-tilde`: `~50 inimest` → `u 50` (EKI Arvukirjutus p 11:
    `u` or `ligikaudu`; the tilde marks variants such as `mina ~ ma`).
    Code (inline, fenced or indented), paths, statistics, versions and
    spaced variant notation are skipped.
  - `range-spacing`: `2020 - 2024` → `2020-2024`, `5 - 10 päeva` →
    `5-10`. Sums and expressions after `=`, scores, phone numbers, ends
    that contain a space, ordinal and season ranges, a label with its
    value (`ülesanne 1 - 10 punkti`) and code are skipped. The
    suggestion keeps a plain hyphen; typeset EKI text uses the
    mõttekriips, also unspaced.
  - `percent-sign-suffix`: `20%-line` → `20%` or `20-protsendiline`
    (Arvukirjutus p 30); case endings (`10%-st`) and nouns such as
    `10%-lisatasu` are fine.

### Changed

- **`check_abbreviation_hyphenation` flags only an ending that starts
  with l.** It flagged every hyphenless case ending on an all-capital
  abbreviation (`ELi` → `EL-i`, `APIga`, `MCPst`). The EKI teatmik
  ("Lühendite ja tähiste käänamine") accepts both forms (`OÜ-sid ehk
  OÜsid`) and prefers the hyphen only before an ending that starts with
  l (`THI-l, mitte THIl`). `OÜle` → `OÜ-le` and `ÜROlt` → `ÜRO-lt` are
  still flagged; `ELi`, `APIga` and `ASile` are not. A letter whose name
  ends in a consonant gets the stem vowel (`ASle` → `AS-ile`, `SMSl` →
  `SMS-il`), a Roman ordinal before its noun loses the ending (`XIIl
  sajandil` → `XII sajandil`), and chloride formulas (`HCl`, `NH4Cl`)
  are not abbreviations.
- **`check_officialese` gives a real verb for a -mine noun.** It cut
  `-mine` and added `-ma`, which invented `riskihindama`, `läbivaatama`
  and `heakskiitma`. A particle verb is now written apart
  (`läbivaatamine` → `läbi vaatama`, EKI reegel 31), a noun + verb
  compound gets its head verb (`riskihindamine` → `hindama`,
  `sisuloomine` → `looma`), and the `verb` key is left out rather than
  invented. Lexicalised nouns (`pakkumine`, `teadmised`, `kohtumine`)
  and `-misi` adverbs (`vaikimisi`) are no longer counted as
  nominalisations. `metrics.nominalisations` and
  `nominalisations_per_100_words` change accordingly.
- **`check_officialese` suggests `korraldati / tehti` for `viidi läbi`**,
  in the verb's own form; it gave `tehti / korraldati`.

### Fixed

- **The hosted service no longer answers 502 several times a day.** The
  Fly machine had 1 GB, and once every tool had run, the server held
  about 940 MB of it: EstNLTK itself, the named-entity model (357 MB),
  WordNet and the paradigm tables stay loaded for the life of the
  process. With no swap, the kernel killed it 3 to 16 times a day
  (`oom_killed=true` in the machine's events; 16 times on 26 October)
  whenever a request pushed it over, and every request in the 12
  seconds the restarted server took to import got a 502 from Fly's
  proxy. It looked like a cold start, but the
  machine never scaled to zero; it was restarting. `fly.toml` now asks
  for 2 GB. Self-hosters: plan for 1 GB of RAM for the server alone.
- **`check_numbers` called a month and year a decimal.** `09.2016` was
  flagged as `decimal-separator` with the suggestion `09,2016`. It is a
  date: a two-digit month now gets `month-year-digits` with the month
  in words (`sept 2016`), which EKI finds clearer (Arvukirjutus p 33).
  A one-digit month, which may be a rate, is left alone, and so is 10 to
  12 after a rate word or a currency pair (`kurss oli 11.2050` keeps the
  decimal suggestion). A unit, currency or math sign next to it still
  makes it a decimal.
- **`check_punctuation` asked for a comma before `et` after `ja`**
  (`..., et see on õige ja et me peaksime jätkama`), which joins two
  et-clauses and takes none (reegel 45), and before a verbless `nagu`
  comparison closed by a comma (`Laps, kes jooksis nagu tuul, võitis`).
- **`check_officialese` flagged `Lapsed viidi läbi metsa koju`**, a
  route, as kantseliit.
- **`check_officialese` reported a two-word `phrase` that was not the
  text at `position`** when a line break or two spaces stood between the
  words; `phrase` is now the exact slice.

## [0.9.0] - 2026-10-22

Python 3.10 is no longer supported, hence the minor version. No tool,
argument or output changes.

### Removed

- **Python 3.10.** `requires-python` is now `>=3.11,<3.14`. Pillow
  arrives under `matplotlib` -> `estnltk`, and 13.0.0 is the first
  release with the fixes for 38 open advisories (4 critical, among them
  GHSA-v9pv-5gc8-w2m6, multi-frame loaders reusing stale native image
  storage, and the Ghostscript argument injection); it needs Python
  3.11, and no 12.x release carries them. 0.8.0 moved Python 3.11 to
  3.13 onto 13.0.0 but left 3.10 installs on 12.3.0, so a 3.10 install
  still got every one of them. Python 3.10 itself reaches end of life
  this month. The container image (Python 3.13), the hosted service and
  CI (3.11 and 3.13) were already on 13.0.0 and do not change. The lock
  drops its 3.10-only entries (Pillow 12.3.0, numpy 2.2.6, pandas 2.3.3,
  scipy 1.15.3, scikit-learn 1.7.2 and five more); nothing on 3.11 to
  3.13 moves.

### Security

- **The self-host stack now picks up nginx and Python security fixes on
  a rebuild.** `deploy/nginx/Dockerfile` follows `nginx:1.30-alpine`,
  which floats at patch level and is nginx 1.30.6 today (14 October,
  five CVEs, among them CVE-2026-93479, a buffer overflow in script
  evaluation; the template leans on variables throughout). But
  `docker compose up -d --build` reused the base image cached on the
  host at its first build, so a stack first built in August kept 1.30.4
  through every rebuild unless its image cache was cleared. Both builds in `docker-compose.yaml` now
  set `pull: true`, `deploy/README.md` section 4.6 gives the update
  procedure, and `tests/test_deploy.py` holds the rule. A stack built
  before today needs one `git pull && docker compose up -d --build`.

## [0.8.2] - 2026-10-22

### Fixed

- **`check_numbers` stopped flagging `1,250`, and suggested a space EKI
  does not write.** 0.8.1 read a single comma group as a possible
  Estonian three-place decimal and let it pass, so the commonest English
  slip, `1,250` for one thousand two hundred fifty, went unflagged. It is
  flagged again; the writer knows which was meant, and the description
  says to keep it when the decimal 1,25 is meant. `0,125` can only be a
  decimal and is never flagged. Suggestions now follow EKI's grouping:
  four digits are written together and five or more in groups of three,
  so `1,250` → `1250`, `1,500.50` → `1500,50`, `12,500` → `12 500` and
  `1,500,000` → `1 500 000` (0.8.0 and 0.8.1 suggested `1 250` and
  `1 500,50`).

## [0.8.1] - 2026-10-22

Four bugs the 0.8.0 review found. Every fix was attacked with new Estonian
probes and held to one bar: no input that 0.8.0 got right may come out
wrong, except the trade-offs named below.

### Fixed

- **`check_defined_terms` missed definitions in Estonian quotes.**
  `(edaspidi „Leping“)` closes with U+201C, which the tool did not
  recognise, so it returned no defined terms. Every common pairing now
  works alike (`«…»`, `„…“`, `„…”`, `“…”`, `"…"` and mixes), so a term
  defined once in `«»` and once in `„“` raises duplicate-definition. A
  quoted definition must follow `(edaspidi` or `, edaspidi`, so an
  adverbial `lubas edaspidi „kõik võlad tasuda“` defines nothing in any
  quote style (0.8.0 reported it with `«»`). An unclosed quote no longer
  swallows the definitions after it. Two slow paths are gone: an unclosed
  quote before a long run of spaces took 177 s, and counting thousands of
  distinct terms took 10 to 19 s on 100,000 characters; both now take
  well under a second.
- **`paradigm` said proper nouns do not inflect.** Vabamorf tags a name
  `H`, which the tool did not count as a nominal, so `Tallinn`, `Tartu`
  and `Jaan` came back with no forms and `Sõnaliik H ei käändu ega
  pöördu`. Names now get their table from Vabamorf's lexicon, labelled
  `pärisnimi` (`Tallinna`, `Tallinnasse`, `Jaanid`). A name the lexicon
  lacks (`Google`) gets an empty table and a summary saying so, never
  guessed forms, and so does a name part the lexicon lists only inside
  longer names (`Charlotte`, `New`). A capitalised common word, as at
  the start of a sentence, gets the lowercase word's table (`Raamat`,
  `Pikk`, `Töös`), where 0.8.0 returned nothing. A hyphenated name the
  disambiguator cut short (`Lõuna-Eesti` read as `Lõuna-Eest`) gets the
  lexicon's lemma. Lowercase input is unchanged.
- **`check_numbers` corrupted Estonian decimals and flagged times, dates
  and clause numbers.** A single comma group is an Estonian decimal
  (`1,250 kg`, `3,142`), and the suggestion `1 250` multiplied it by a
  thousand; now only two or more groups (`1,500,000`) or a group before a
  period decimal (`1,500.50` → `1 500,50`) are flagged, as one issue. The
  period rule reads the word before the number and the characters after
  it, so times after `kell` and time ranges (`kell 10.30`, `9.15-17.00`),
  dates (`14.05`), clause, section and version numbers (`punkt 3.2`,
  `p-s 5.3`, `4.13. Tellija tasub`, `## 3.2`, `Python 3.12`, `GPT-3.5`)
  and race times (`1.47,58`) pass, while a unit, currency or measure
  still flags (`2.5%`, `12.5 km`, `4.08 m²`, `CHF 12.50`, `pH 7.4`).
  Every rule reads a bounded window: a 100,000-character input takes
  under a second. Trade-offs: a lone English thousands group
  (`437,811 inimest`), a date-shaped decimal with no unit (`1.05 ja`) and
  a range shaped like a time range (`1.05-1.20`) now pass. A time
  without `kell` mid-sentence (`väljub 8.47 ja`) is still flagged, as before.
- **`check_punctuation` flagged correct commas before two-part
  connectives and verbless `nagu` comparisons.** `Sadas vihma, nii et
  jäime koju`, `Tulin, selleks et aidata` and `Ta lahkus, ilma et oleks
  hüvasti jätnud` were flagged at `et`. A comma before the whole
  connective now passes (EKI). With no comma at all the comma is still
  asked for before `et`, except in `ilma et` and `olgugi et`, which EKI
  never splits: there it goes before the pair (`, ilma et`), where 0.8.0
  suggested the wrong `ilma, et`. A `nagu` comparison with no verb before
  the sentence ends passes (`Ta on tugev nagu karu.`); `nagu` before a
  clause, including one that drops `olema` (`nagu kokku lepitud`), is
  flagged as before.

## [0.8.0] - 2026-10-22

Every caller pays in tokens for what this server sends: the tool list on
every turn, each result once it is read. This release cuts both without
dropping what a caller cannot reconstruct. Measured with o200k_base over
the real MCP protocol, on an 84-word paragraph and one call to each tool:
the tools/list JSON goes from 13,961 to 8,095 tokens, the server
instructions from 623 to 469, the results from 33,956 to 11,116 text
tokens and from 24,346 to 11,131 tokens of compact structuredContent
(what Claude Code, Codex and VS Code show the model). On ten times that
paragraph the results go from 229,724 to 70,566 text tokens. Per-tool
figures below are compact structuredContent too. Several output shapes
change, hence the minor version: a client that reads a removed key must
stop.

### Changed

- **One compact JSON block per result, and no nulls the tool did not
  write.** The SDK sent a list result as one indented text block per
  item (970 blocks for a 5,600-character `spell_check` input) and filled every
  declared but absent output key with `null` in structuredContent. Each
  result is now one compact block with exactly the keys the tool
  returned, and structuredContent says the same. The tool list drops the
  `title` annotations pydantic put on every schema node, and descriptions
  arrive dedented and unwrapped. An argument error is one clause per
  field, five at most, without a copy of the input.
  `mcp` is pinned to `>=1.28,<2` for the SDK internals this relies on.
- **No tool echoes its input.** `text`, `word` and `input` are gone from
  every result that sent the caller's own input back, including the
  2,000-character preview in `check_defined_terms`. The echo grew with
  the input, so long documents save the most.
- **No static `note`.** The paragraph each tool repeated on every call is
  gone; the caveats that change how a result reads are in each tool's
  description, said once. A `note` remains only where it reports
  something about this result: a degraded or capped
  `check_compound_familiarity` or `check_domain_terms` run.
- **The server instructions say once what the tools used to repeat**:
  quote the `*_estonian` labels, rules and summaries verbatim; the
  `check_*` issue lists are heuristics, and an empty list means nothing
  was found in that check's scope; the input caps; a field that does not
  apply is omitted. The `paradigm` and `synonyms` guidance moved into
  those tools' descriptions. A test pins the rules the tools rely on.
- **Descriptions are shorter** (all but `pos_tag`'s, whose legend now
  lists every tag; see Fixed). History, rationale and internals are
  out; what each tool does, when to use a sibling instead, what the
  fields mean and the caveats are in. Several descriptions now state
  real limits they used to hide: `check_numbers` reads no context
  (`10.30`, `1,250 kg`), `check_punctuation` misfires on `nii et`, `ilma
  et` and verbless `nagu`, `check_capitalization` on line, list and
  quotation starts, `check_object_case` skips negated sentences with
  `olema` (`pole näinud`), `check_defined_terms` counts exact forms only,
  `find_related_words` gives any string neighbours, even a typo.
- **`spell_check` lists only the misspelled tokens**, one entry per
  occurrence, each with `text`, `spelling: false` and `suggestions` when
  Vabamorf has any. Clean text answers `[]`. On the sample paragraph the
  answer goes from 1,378 tokens to 28.
- **`analyze_morphology` sends a field only when it applies.** `usage_note`
  and `usage_note_estonian` appear together on a flagged word;
  `indeclinable` appears only as `true`; `clitic`, `form_estonian` and
  `root_tokens` (two or more parts) only when they carry something;
  `analyses_count` only above 1, and not under `all_analyses`, where it
  always equalled the length of `analyses`. No `indeclinable` means
  false, no `analyses_count` means 1. The result is 57% smaller.
- **`lemmatize`, `pos_tag` and `analyze_morphology` leave out
  punctuation**: tokens whose readings are all Vabamorf `Z` and that hold
  no letter or digit, so operators (`+`, `=`) and emoticons (`:)`) go too.
  Symbols such as `§` and `€` are `Y` and stay, and so does a word of 40
  or more characters, which Vabamorf tags `Z` without analysing. These
  lists no longer line up index for index with `tokenize`'s `words`,
  which still holds every token.
- **`paradigm`**: `summary_estonian` appears only when `forms` is empty,
  and a table in `other_paradigms` carries `form_estonian` only for a
  form code the first table lacks. Only `lemma` and `partofspeech` can
  be null.
- **`check_hyphenation`** returns `breaks`, `preferred` and
  `syllable_count`; `summary_estonian` restated the breaks.
- **`synonyms`** drops each synset's `pos`, which is in `name`
  (`korpus.n.03`), and sends `definition` and `examples` only when
  WordNet has them (`lahe.a.02` has no gloss and used to send
  `definition: null`).
- **`check_term_consistency`**: a `shared-wordnet-synset` group has no
  `head` key; it used to send `head: null`. `head` belongs to
  `shared-compound-head` groups.
- **The issue-list checks** (`check_compounds`, `check_punctuation`,
  `check_capitalization`, `check_numbers`, `check_object_case`,
  `check_abbreviation_hyphenation`) drop each issue's `explanation`,
  English that restated the rule. `check_redundancy`,
  `check_officialese`, `check_legalese` and `check_defined_terms` keep
  theirs, which is Estonian a model can quote. `check_object_case` drops
  `suggestion_hint`: the fix is the partitive of `lemma`, in the number
  `form` shows.
- **`check_compound_familiarity`**: `suspect_compounds` and
  `unattested_compounds` are lists of lemmas (`["mõtteliin"]`); the full
  entries stay in `all_compounds`. Attested compounds carry no
  `neighbours` and are no longer searched, since being attested settles
  the verdict; a legal term of art keeps `neighbour_quality:
  {"legal_term": true}`. `neighbour_quality` keeps `signal`.
- **`check_domain_terms`**: without glossary terms a reported compound
  is `word`, `lemma`, `position` and `in_wordnet`, and the look-alike
  pass is skipped; with them, `contains_glossary_term` appears only when
  the compound is built on one.
- **`check_officialese`**: a `long-sentence` explanation is the count
  against the limit (`Lauses on 31 sõna (piir 25).`) without the
  fixed rationale that followed it on every flagged sentence.
  **`check_legalese`** likewise: `Lause on 28 sõna ja 8 koma.`
- **`common_legal_usage`**: `summary_estonian` names the index entry
  whose frequency it gives.

### Removed

- `is_ambiguous` (`analyze_morphology`): it was always
  `analyses_count > 1`.
- `top_score`, `top_neighbour` and `reasons` on
  `check_compound_familiarity` compounds (`neighbours[0]` carries them),
  and `neighbour_quality.wordnet`, `.neighbours`, `.scrape_junk` and
  `.subword_echoes`.
- `rules_run` (`check_term_consistency`): the WordNet rule ran exactly
  when `degraded` is false.
- `metrics.impersonal_voice.total_verbs` (`check_officialese`): always
  equal to `metrics.verb_count`.

### Fixed

- **`analyze_morphology` called verb-bound words foreign.** Vabamorf's
  `X` is a word that belongs with a verb (`plehku` in `pani plehku`), yet
  each came back as `võõrsõna või tundmatu sõna`. It now carries no
  usage note.
- **The `pos_tag` legend called `X` foreign** and hid `H`, `C`, `U`, `G`
  and `O` behind "etc."; it now lists every tag, and says `Y` covers
  symbols as well as abbreviations.
- **`check_abbreviation_hyphenation` described its scope wrongly.** Any
  all-capital stem is checked, known or not (`XYZQst`), and a mixed-case
  one (`SaaSi`, `PhDga`) never is.
- **`check_style`'s repetition summary put a Python list into Estonian
  prose** (`korduvad lemmad: ['olema'].`); it now reads `korduvad lemmad:
  olema, süsteem.` Its description and the skill also said `kasutamine`
  counts under `kasutama`; it does not.
- **`check_officialese`'s description gave the noun/verb gate as about
  2.0**; the rule fires at 2.5. It now also states the 4-verb minimum for
  `impersonal-voice`, and which issues are document-wide at position 0.
- **`check_hyphenation`'s description said compound seams go
  unmarked.** They are among the breaks, just not singled out.
- **`check_officialese` counted every word of a long sentence and called
  them content words** (`Lauses on 34 sisusõna`, with `ja`, `me` and `mis`
  among them). The explanation now says `sõna`, as the description does.
- **`find_related_words` sent `NaN` in its text block** for a string with
  no known subword (`xqzzyv`), whose vector is all zeros. `NaN` is not
  JSON, so a strict client could not parse the result; it is now `null`,
  as structuredContent always had it.

### Security

- Image scan fixes: a build of this tree now passes trivy's gate on
  fixable high and critical findings. No API or tool behaviour change.
  - **certifi** 2026.4.22 -> 2026.10.19. GHSA-6q48-6c7w-9gw2 (critical):
    the bundle still trusted the emSign ECC Root CA - G3 root, whose
    intermediate CA keys were compromised.
  - **Pillow** 12.3.0 -> 13.0.0 on Python 3.11 to 3.13. CVE-2026-112403
    (critical, the JPEG decoder overflows a buffer sized for draft scale)
    and six high findings in the TIFF, GIF, PDF and ImageMorph code
    (CVE-2026-112397, CVE-2026-112400, CVE-2026-112404, CVE-2026-112895,
    CVE-2026-112896, CVE-2026-112897). Pillow arrives under `matplotlib`
    -> `estnltk`; no tool decodes an image. 13.0.0 needs Python 3.11 and
    no 12.x release carries the fixes, so Python 3.10 installs keep
    12.3.0.
  - **log4j 1.2.14**, the jar EstNLTK bundles for MaltParser, is deleted
    from the image: CVE-2023-26464 (high), and log4j 1.x is end of life.
    The server never runs MaltParser and the image has no Java runtime.
    EstNLTK 1.7.5, the latest release, still ships the jar.
  - **pip** is removed from the runtime image. The server runs from
    `/opt/venv`, which has no pip. The base image's pip 26.2.1 vendors
    certifi 2026.6.17, urllib3 2.7.0, msgpack 1.1.2 and setuptools
    70.3.0 (GHSA-6q48-6c7w-9gw2, critical; CVE-2026-97687,
    CVE-2026-97689, GHSA-6v7p-g79w-8964 and CVE-2025-47273, high), and
    pip 26.2.2 still vendors the last three.

## [0.7.1] - 2026-10-04

### Fixed

- **`check_domain_terms` called a reported compound a likely coinage.**
  It is not: the tool reports compounds outside the corpus vocabulary,
  WordNet and the legal list, and that is the normal state of much
  ordinary Estonian. `vagunisõit`, the example the 0.7.0 tests and
  review used for a word to replace with the glossary's `vagunireis`, is
  common Estonian (a native speaker's correction), and an agent told it
  was coined would treat it as invented. The note, the docstring, the README and the skill now say
  what the report establishes: the word is not the organisation's. Where
  it names something the organisation has a term or an identifier for,
  use theirs; otherwise leave it.

## [0.7.0] - 2026-10-03

### Added

- **`check_domain_terms(text, glossary?, suggest_cutoff?)`, and an optional
  domain glossary** ([#68](https://github.com/silly-geese/estonian-mcp/pull/68),
  contributed by @mitselek, for
  [#67](https://github.com/silly-geese/estonian-mcp/issues/67)). An
  organisation writing about its own systems has words the general corpus
  never saw, and an agent writing for it tends to coin a compound to name a
  thing instead of using the word the organisation already has.
  `check_compound_familiarity` cannot tell the two apart, on purpose:
  unattested is the normal state of specialist vocabulary. A glossary can.

  Set `ESTNLTK_MCP_DOMAIN_GLOSSARY` to a UTF-8 file, one lemma per line,
  `#` for comments, and optionally `ESTNLTK_MCP_DOMAIN_IDENTIFIERS` for
  names the tool never reports and never suggests (table or column names
  written as words). The new tool reports compounds that are unattested
  AND not listed. A compound counts as listed under any of its lemma
  readings or as written, so `ladustamiskohad`, which Vabamorf reads as
  `ladustamiskoha` first, still matches a listed `ladustamiskoht`, and an
  identifier matches the way it is named. Each reported compound carries
  up to three glossary terms spelled alike, with their similarity, and the
  glossary term it is built on, if any: `vagunireisitabel` is
  `vagunireis` + `tabel`, ordinary Estonian, and is not to be shortened to
  `vagunireis`. The suggestions are look-alikes, not synonyms, and the
  tool says so.

  The similarity a suggestion needs is 0.6, set from 0.4 to 1 with
  `ESTNLTK_MCP_DOMAIN_SUGGEST_CUTOFF` or per call with `suggest_cutoff`.
  A per-call `glossary` is used alongside the file for that call only,
  which is the way in on the hosted server: it has no glossary of its
  own. 27 tools now, up from 26. Like `check_compound_familiarity`, the
  tool needs the fastText model; it skips that tool's neighbour search,
  which it does not need, so it runs in a fraction of the time.
- **`in_domain_glossary` on `check_compound_familiarity` compounds**, only
  when the server has a glossary. A listed compound is the organisation's
  own word, so it is never `is_suspect`.
- **`preferred` on `check_term_consistency` groups.** With a glossary
  (the server's, or a new per-call `glossary`), each variant carries
  `in_domain_glossary`, and where exactly one variant of a group is
  listed, it is the group's `preferred` form beside the frequency answer
  in `dominant`. Identifiers are read by `check_domain_terms` only.

  Without a glossary, every existing tool's output is byte for byte what
  it was.

### Security

- **The glossary files are read at startup, and a bad one, or a cutoff
  outside 0.4 to 1, stops the server** with exit status 2, as a missing
  auth token does. Read on the
  first call instead, a mistyped path would have made every
  `check_compound_familiarity` call fail while `/health` said ok, and
  sent the absolute path to the caller.
- **Suggestions have a budget: the first 200 reported compounds, and 2
  seconds a call.** Every reported compound is compared with every
  glossary term, and the tools run on the event loop, so before this an
  anonymous request with a long `glossary` and a low cutoff held the
  public instance for minutes. Past the budget, compounds are still
  reported, without suggestions, and `suggestions_capped` says so. A
  per-call `glossary` is also capped at 1,000 terms of up to 200
  characters, in the schema the tool advertises and again in code,
  after normalisation as well as before.
- **Anything in a glossary can be read by anyone who can call the
  server**, since the suggestions quote it. SECURITY.md and the README say
  so, and the server logs a warning when a glossary is configured in
  public mode. The hosted instance has none.

## [0.6.4] - 2026-09-22

### Security

- **Every public path except `/health` is now rate limited.** The paths
  the server answers itself (`/`, `/metrics`, `/favicon.ico`,
  `/favicon.png`, `/favicon.svg`, the MCP server card, the `/sse`
  pointer) came before the limiter and had no limit at all. The daily
  metrics history shows what that allowed: from 2026-07-18 to
  2026-08-14 something fetched `/favicon.svg` up to 350,000 times a
  day, about 6M in total, 86% of every request the server has ever
  answered. It ignored both the one-year `immutable` cache and the
  ETag (0.4.3): the server has sent 54 `304 Not Modified` in all. Then
  it stopped by itself. Nothing recorded who it was, or whether it was
  one client or many.

  These paths now share a per-IP limit of their own: 60 a minute by
  default, set with `ESTNLTK_MCP_STATIC_RATE_LIMIT_PER_MINUTE`, in both
  modes. A browser loading the landing page makes two or three such
  requests, and the icons are cached for a year. It is kept apart from
  the `/mcp` limit on purpose: MCP traffic from a hosted client arrives
  from that provider's shared addresses, and an icon loop from one of
  them must not spend the `/mcp` budget of real users behind it.
  `/health` stays exempt for Fly's probes. The self-hosted nginx stack
  in `deploy/` already limited these paths. The hosted service now
  matches it.

  No server can stop a client from sending requests. What this changes
  is that a repeat now costs one cheap 429 per request past the limit,
  and it shows up at `/metrics`.

### Added

- **`rate_limited.static_paths` at `/metrics`**: `{"requests",
  "episodes"}` for the new limit. They are also included in
  `rate_limited.requests` and `rate_limited.episodes`.
- **`icon_clients` at `/metrics`**: icon requests counted by
  User-Agent family: `google`, `anthropic`, `openai`, `link-preview`,
  `script`, `other-bot`, `browser`, `none`, `other`. This is the
  question the July flood left open. It is counted before the limit,
  so a throttled loop still appears under its family. Same rule as
  `mcp_methods`: the header is caller-controlled, so it is matched
  against a fixed list and discarded, and a family outside the list is
  dropped on restore. Only for the three icon paths, not `/mcp`.

## [0.6.3] - 2026-09-22

### Added

- **`rate_limited` at `/metrics`**: `{"requests": N, "episodes": M}`.
  `by_status["429"]` already counted throttled requests: 32,789 of them
  on the live server when this was written, about 5% of the traffic
  that reaches the limiter. It could not say whether that was many
  people brushing the limit or one client hammering it. `episodes`
  answers that. An episode is a run of 429s to one client (one IP in
  public mode, one token in bearer mode) with no gap over 60 s, so
  `requests / episodes` is how long a throttled client kept going.

  The 60 s gap is deliberate. A client flooding past the limit gets one
  request through each time a slot frees up. Counting every
  allowed-then-denied flip would count one sustained flood hundreds of
  times.

  Still PII-free. The limiter already held each client's IP (or token
  prefix) in memory to enforce the limit. It now also holds the time of
  that client's latest 429, and drops it once the gap passes. Only the
  two counts reach `/metrics` and `/data/metrics.json`. An episode is
  not a distinct client: one that hits the limit twice an hour apart
  counts twice. Counting distinct clients would mean remembering them.

### Changed

- The `SECURITY.md` note on `/metrics` listed only `total`, `by_status`
  and `by_path`, and said no per-tool breakdown was stored. `/metrics`
  has carried tool-call, MCP-method and 5xx counts for several
  releases. The note now lists everything, and still records no
  bodies, arguments, tokens or IPs.

## [0.6.2] - 2026-09-20

### Security

- Dependency refresh resolving 4 Dependabot advisories (1 critical, 3
  medium), no API or behaviour change:
  - **anyio** 4.13.0 -> 4.15.1. CVE-2026-63374 (critical): `TLSStream`
    encoded host names with IDNA 2003, which can resolve differently from
    IDNA 2008 and so enable TLS certificate spoofing. CVE-2026-64847
    (medium): process-pool workers can block indefinitely on undrained
    stderr. anyio arrives transitively under `mcp`, `starlette`,
    `sse-starlette` and `httpx`. Neither path is reachable in the running
    server, which opens no outbound connection at all (the PRIVACY.md
    promise, enforced for every tool by `tests/test_no_network.py`) and
    never calls `anyio.to_process`. Patched regardless.
  - **soupsieve** 2.8.4 -> 2.9.2. CVE-2026-86000 and CVE-2026-85999 (both
    medium): polynomial-time ReDoS in the `IDENTIFIER` / `VALUE` selector
    sub-patterns and in the `RE_WS_END` whitespace-trimming regex, the
    second triggering on valid selectors. soupsieve arrives transitively
    under `beautifulsoup4` -> `bs4` -> `estnltk`. The server parses no
    HTML and no tool accepts a CSS selector, so nothing caller-controlled
    reaches those regexes. Patched regardless.
- **typing-extensions** 4.15.0 -> 4.16.0, pulled in by the anyio bump.
- The lockfile's own project version, left at 0.6.0 by the 0.6.1 release,
  now matches `pyproject.toml`.
- One advisory stays knowingly open: **nltk** GHSA-8mgp-746c-j5xp
  (CVE-2026-81726, path traversal in the model-artifact APIs). 3.10.3 is
  still the latest release and still carries it; the dismissal holds,
  because the six affected APIs are never called, no tool takes a path,
  and nltk serves `punkt_tab` only.

## [0.6.1] - 2026-09-20

### Fixed

- **`check_compound_familiarity` reported ordinary Estonian as invented.**
  A client checking its own copy was told `lisakäive` and `klikkimismäär`
  were coinages. They are not, and they were not alone: measured against
  the deployed model, 13 of 64 attested compounds drawn from business,
  marketing, public-sector and household Estonian came back flagged:
  `koolitoit`, `rehvivahetus`, `katusekorter`, `pilveteenus`,
  `tervisetõend`, `hinnakujundus`, `müügilehter`, `kliendibaas`,
  `konversioonimäär`, `majapidamistarve`, `otsingureklaam` among them.
  Every flag in that set was wrong.

  Two gates were producing them, and neither could survive the data.

  The **0.60 similarity gate** sat inside the band attested vocabulary
  occupies. It had been raised there from 0.55 to catch one coinage,
  `toortõlkeoht` (0.571). But attested `hinnakujundus` scores 0.563,
  `kliendibaas` 0.566, `klikkimismäär` 0.586, `koolitoit` 0.590,
  `rehvivahetus` 0.596, `müügilehter` 0.599. No threshold holds the
  coinage and releases the rest; `pilveteenus` (attested, standard IT
  Estonian) and `mõtteliin` (the canonical calque) score *the same
  0.536*. The gate is back at 0.55, under the attested floor, and
  `toortõlkeoht` is now a documented miss rather than a false-positive
  generator. Recall is lower on purpose: a missed coinage costs one
  review, a flagged real word costs correct Estonian.

  The **junk-neighbour gate** read "the nearest neighbour is a
  scrape-artifact token" as evidence of invention. It is evidence of
  nothing: fastText has fallen back to character n-grams and landed in a
  hub, where attested `lisakäive` (0.670) and `otsingureklaam` (0.670)
  sit beside coined `klõpsusild` (0.656) with the same flat score
  plateau. That configuration now reports `neighbour_quality.signal:
  "none"` and offers no verdict in either direction. The junk *ratio* over
  the tail is still counted and surfaced, and no longer votes.

### Added

- **Estonian WordNet is a second attestation source for
  `check_compound_familiarity`.** The pruned 100K corpus vocabulary
  misses compounds a thesaurus carries (`pilveteenus` and
  `katusekorter` are both in WordNet), so each compound is now checked
  against both, and `attested` is true when either vouches for it (or
  the legal terms-of-art list does). Per-compound `in_wordnet` and
  top-level `wordnet_checked` report what was consulted; with the
  resource absent the tool runs on corpus evidence alone and says so.
  As before, nothing is downloaded at runtime.
- **The output now separates attestation from suspicion.** Each compound
  carries `attested`, `in_wordnet` and `neighbour_quality.signal`, and
  the response carries `unattested_compounds` alongside
  `suspect_compounds`. `attested: false` means "outside a 100K-word
  vocabulary", the normal state for correct specialist vocabulary in a
  language that compounds this freely, and the tool note, the tool
  description and the skill now say so in as many words, because the
  previous framing invited exactly the rewrite that started this.

## [0.6.0] - 2026-09-08

### Fixed

- **The verb table carried the rare forms and omitted the common ones.**
  `vat` (`kasutavat`) was in it and does not occur in the corpus
  vocabulary at all; `tavat` (`kasutatavat`) is rank 24,225. `takse`
  (`kasutatakse`) was absent, and it is rank 232. Estonian officialese is
  written largely in the umbisikuline tegumood, and the table carried
  that voice's participles and its quotative but none of its indicative
  or conditional forms: no `kasutatakse`, no `kasutati`, no
  `kasutataks`. An agent asking for a verb's paradigm could not find the
  form the text in front of it was using.

  The table now covers the umbisikuline finite forms (`takse`, `ti`,
  `taks`, `ta`, `tagu`), the `des`- and `maks`-vorm, the 2nd person
  singular imperative (`kasuta`) and the synthetic past conditional
  (`kasutanuks`). 39 forms where there were 30, every one of which
  Vabamorf generates, which a test enforces.

- **Three labels named one reading of a form that has two.** `kasuta` is
  the imperative and equally the form after `ei` (`ei kasuta`), and was
  labelled only "käskiv 2.p ainsus". `kasutagu` is 3rd person of either
  number (`ta tulgu`, `nad tulgu`) and was labelled singular.
  `kasutaks` serves every person without an ending (`ma kasutaks`) and
  was labelled 3rd person singular. Each now names both readings, the
  way `sid` and `ksid` already did.

- **Participle labels named the voice with a word this codebase uses
  nowhere else.** `tud` was "tegumoeline kesksõna" and `tav`
  "tegumoeline olevikuline kesksõna", while "umbisikuline tegumood"
  appears throughout the rest of the file. The four participles are now
  labelled symmetrically: `v` isikuline oleviku kesksõna, `nud`
  isikuline mineviku kesksõna, `tav` umbisikuline oleviku kesksõna,
  `tud` umbisikuline mineviku kesksõna.

### Added

- **`analyze_morphology` names its form codes in Estonian.** It returned
  the raw Vabamorf code, so a caller was told a word is `adt` or `takse`
  and left to guess, in a server whose stated rule is that every English
  label carries a correct Estonian rendering. Each word now has
  `form_estonian` beside `form`, drawn from the same label tables
  `paradigm` uses. A code with no label gives `null` rather than echoing
  itself, so a caller can tell a name from the absence of one.

  Every form code Vabamorf declares is covered, including the ones no
  paradigm slot lists: the personal past conditional (`kasutanuksin`),
  the past quotatives (`kasutanuvat`), the umbisikuline supine
  (`ehitatama`) and its past conditional (`kasutatuks`).

  The negatives are read against the word's lemma. Vabamorf gives one
  code to three unrelated words, so `neg o` is `ära`, and also `pole`,
  and also `lähe`; the lemma is what separates them. Naming the
  negatives by prefixing "eitav" to the ordinary label for the suffix
  would call `pole` a command, `polnud` a past participle, `ärme` an
  indicative and `lähe` in `ei lähe` a command as well. Each is a whole
  word an agent meets in ordinary Estonian.

## [0.5.10] - 2026-09-07

Continues from the report that produced 0.5.8: Pert Lomp
([github.com/pertlomp](https://github.com/pertlomp/qwen38-et),
[huggingface.co/pertai](https://huggingface.co/pertai/qwen38-et-27b-GGUF))
measured how much Estonian parallel forms mislead single-reference
scoring while training an open Estonian model, and offered his data.

### Fixed

- **`paradigm` led with the wrong variant of a slot.** Estonian builds
  its oblique plural cases on the genitive plural, and Vabamorf returns
  a slot's variants in lexicon order, so `raamat` came back as
  `pl all: raamatuile, raamatutele`. `raamatute` is the genitive plural,
  so `raamatutele` is the form this paradigm builds on its own stem;
  `raamatuile` is the i-plural, a real but literary formation built on a
  different one. A caller takes the first entry, which is the point of
  ordering it, so the table led with the literary form for nine slots of
  an ordinary noun.

  Variants are now ordered by the paradigm's own genitive stem, which is
  grammar rather than statistics: the stem was generated by the same
  paradigm under the same hint, so it cannot belong to another lexeme.
  Measured on 11,011 rows of real Estonian, first-candidate accuracy
  goes from **88.0% to 99.3%**, any-candidate 99.9%.
  `inflection_et` is unchanged at 99.1% / 100% adjudicated, since its
  four cases barely exercise this.

  Corpus frequency was the first attempt and scored 5 points lower. It also promoted homographs, because a surface can be frequent
  as some other word entirely: `käsi pl ad` became `käsil`, a lexicalised
  adverb, over `kätel`, and `soov pl p` became `soovisid`, the past tense
  of `soovima`, over `soove`. Both are pinned as tests now. The stem rule
  needs no model either, so the cheapest tool in the server keeps loading
  nothing: frequency ranking would have consulted the 34 MB vocabulary
  for 92.5% of words against 2% before.

### Added

- **A second benchmark: `scripts/eval_kaanamiskorpus.py`.**
  `inflection_et` is 1,400 synthesised noun phrases over four cases, so
  ten cases were never measured and a 99.1% score said less than it
  looked like. Pert Lomp's käänamiskorpus is 11,011 single-word rows
  over all fourteen cases, drawn from Riigikogu stenographs and ERR news
  and frequency-weighted, each row carrying its own source and licence.
  It is pinned to a commit, downloaded at run time, never vendored here,
  so nothing in this repository redistributes CC-BY-SA data and the
  server never sees it.

  It is what found the ordering defect above, and it reports the
  parallel-form gap directly: how often the engine can reach the gold
  form versus how often it leads with it. `--limit` samples evenly
  rather than taking the head, because the file is ordered and its first
  rows score 5 points differently from the whole.

## [0.5.9] - 2026-09-07

### Fixed

- **`paradigm` answered an error to every MCP client, and had since
  0.5.6.** Not a Python-level failure: `server.paradigm("maja")` returned
  a correct paradigm the whole time, every suite was green, and the tool
  still came back as
  `Output validation error: None is not of type 'string'` over the
  protocol. The MCP layer builds its structured payload from the tool's
  output schema and fills every DECLARED BUT ABSENT key with `None`
  before validating, so each conditional field of `_ParadigmResult`
  (`paradigm_key`, `other_paradigms`, `ranked_by_corpus_frequency`,
  `ambiguity_estonian`, `reading_estonian`, `invariant`,
  `invariant_estonian`, and `word_class*` for words that do not inflect)
  became a `None` where the schema demanded a string. `total=False` says
  a key MAY be absent; it does not make the value nullable.

  Those fields are nullable now. `paradigm` is the third most-called tool
  on the hosted instance, and it was the only tool affected: the others
  populate every field they declare.

### Added

- **`tests/test_output_schemas.py`: every tool, through the layer that
  validates.** The gap that let this ship for two weeks is that every
  existing test calls the Python functions directly, and `mcp.call_tool`
  does not validate either. This reads each tool's advertised output
  schema, runs the tool, and checks the structured payload against it,
  including six `paradigm` word shapes because the omitted-key set
  differs per word. It fails on the pre-fix code with five violations,
  and it runs in CI on both Python versions.


## [0.5.8] - 2026-09-07

Both of these came out of a reader checking our
`data/inflection_et_eki_disputes.json` against his own Estonian inflection
corpus and writing to say what he had measured about parallel forms. The
defects are ours; the prompt to look was his.

### Fixed

- **`paradigm` left out the short illative entirely.** Estonian has two
  illatives for many words, the long `majasse` and the short `majja`, and
  Vabamorf generates the short one under a form code of its own (`adt`,
  no number prefix, singular only). The nominal table never asked for it,
  so `maja` came back with `majasse` alone, `käsi` with `käesse`, `meri`
  with `meresse`, `kivi` with `kivisse`. For those words the short form is
  the one people write, so an agent reading the table would "correct" a
  correct `majja` into `majasse`, which is the exact failure this server
  exists to prevent.

  The slot is now generated where it exists and absent where it does not
  (`raamat`, `auto` and `töö` have no short illative), it carries its
  Estonian name, and the tool note says both forms are correct illatives
  so neither gets "corrected" into the other. The note also says what the
  table cannot: for most words that have a short illative it is spelled
  exactly like the singular partitive (`vend`: `venda` is both), so
  finding a surface in the table does not confirm the case is right where
  it was used.

- **A verb slot that generated nothing, and one listed twice.** `tava` sat
  in the verb form list and synthesises nothing for any verb, so its slot
  never appeared in a table. Its counterpart to the `vat` already there is
  `tavat` (`kasutatavat`), which does exist and takes its place. `ksid`
  was listed twice, once for the conditional 2nd person singular and once
  for the 3rd person plural, which share both surface and label, so the
  table carried two byte-identical entries; the past tense's identical
  syncretism (`sid`) was already listed once and this now matches.

- **The benchmark harness only looked like it scored short illatives.**
  `scripts/eval_inflection.py` listed `adt` beside `ill`, then prefixed
  the number and asked Vabamorf for `sg adt`, which answers nothing. So
  the harness never produced a short form while appearing to support them.

  The published numbers do not move: 99.1% any-candidate and
  100% EKI-adjudicated, unchanged, from two full runs against the pinned
  dataset revision. 115 of the dataset's 200 singular illative rows carry
  a short form in their gold that our engine generates, but the gold
  lists both spellings, so our long-only output scored anyway. That is
  why a benchmark at 99.1% never revealed a tool that was missing the
  form Estonians actually use.

### Added

- **A test that a form code nobody can generate cannot sit in a table.**
  Every code in the nominal and verb lists, and every code the benchmark
  harness builds, has to synthesise for at least one probe word. That is
  what turned up `tava`, and it fails on the old `sg adt` spelling.


## [0.5.7] - 2026-08-25

### Added

- **A self-host stack: `deploy/`, the server behind nginx with TLS,
  a token per client, and OAuth for connectors that cannot send a
  header** ([#36](https://github.com/silly-geese/estonian-mcp/pull/36),
  contributed by @laazik). Until now the ASGI wrapper in `server.py` was
  the only thing between the internet and the Python process, and it
  holds exactly one token. `docker compose up` now brings up app, nginx
  and certbot: nginx terminates TLS, absorbs malformed requests, slow
  clients, oversized bodies and connection floods, and holds as many
  tokens as there are clients. Each client has its own name, its own
  rate-limit bucket, and revocation that is one deleted line plus a
  reload. The client's own credential stops at nginx, which swaps in an
  internal token for the last hop, so a user token cannot end up in a
  Python traceback or a rate-limit key.

  The stack is operator-owned and it is not what the hosted service
  runs. PRIVACY.md now says so in its own section, and SECURITY.md
  describes what the stack does and does not defend against.

  Decisions worth knowing about, because each one is a default somebody
  will otherwise inherit without noticing:

  - **No access log.** PRIVACY.md promises no request logging, and a
    stack that self-hosts from this repository should keep that promise
    until its operator decides otherwise. `ACCESS_LOG=1` in `.env` turns
    on one line per request: method, path, status, client name, auth
    scheme. Never the `Authorization` header, never the query string,
    never a body, never an address. A 5xx is logged in that same format
    either way, because a stack that hides its own failures cannot be
    operated: with no access log and the error log at `crit`, a stopped
    app container would otherwise produce silence while every request
    failed.
  - **The error log is held at `crit`.** nginx stamps every error-level
    line with the full request line, and the Smithery-style
    `?config=<base64>` query wraps a bearer token. One rate-limited
    request from such a client would otherwise write that client's token
    into the operator's log. OAuth failures report their reason through
    the access log's `diag` field instead, which carries no request
    line.
  - **Forward secrecy.** nginx's built-in cipher default still
    negotiates static-RSA suites on TLS 1.2, which derive the session
    key from the certificate key. Anyone who later obtained
    `privkey.pem` could decrypt months of captured traffic, which is the
    practical way a "retention: 0 seconds" promise fails. The list is
    Mozilla's intermediate profile, ephemeral suites only.
  - **Connections are capped per IP.** They were capped per client, and
    nginx does not account a zone whose key is empty, which it is for
    exactly the unauthenticated traffic a connection flood is made of.
  - **The OAuth facade verifies what it advertises.** Authorization
    codes are 16 bytes from the system's random source, single-use,
    expire in ten minutes, bound to the client and the callback that
    asked for them, and checked against a PKCE S256 challenge when the
    client sends one. The metadata advertised `S256` before anything
    read a `code_challenge`, and a conforming client reads that metadata
    as a promise. There is still no user login: the client secret is
    what authenticates, `client_credentials` skips the code flow
    entirely, and a code identifies a connector rather than a person.
  - **Secret files are not world-readable.** The credential scripts
    write map files at 0600 in a 0700 directory. They also read `.env`
    rather than sourcing it, so a value in there is never executed as
    shell.
  - **A credential that cannot be generated is not written.** A POSIX
    pipeline reports the status of its last command, so a missing or
    failing `openssl` left an empty token in the map, and an empty map
    key matches a request that carries no `Authorization` header at all:
    unauthenticated access to `/mcp`, from a script that exited 0.
    Generation now validates what it produced. Revocation covers every
    file nginx reads rather than the three canonical ones, and client
    ids that differ only in case are refused, because nginx lowercases
    map keys and a duplicate key stops it from starting.
  - **No image floats on `latest`.** The two Dockerfiles pin their base
    images to a minor branch, and certbot, the one container with write
    access to the TLS private key, is pinned to an exact version.
    Dependabot watches both the Dockerfiles and the compose file, which
    are two different ecosystems in its configuration, so the pins can
    move.
  - **Container logs are capped** at 10 MB x 3 per service, so a single
    noisy line cannot fill the disk.

  `tests/test_deploy.py` holds the invariants above without needing
  Docker, and `tests/deploy_e2e.sh` builds the image and drives the
  running proxy with curl: bearer auth, header rewriting, the OAuth and
  PKCE flows including replay and wrong-verifier refusals, the
  forward-secrecy handshake, what does and does not reach a log, and
  that a flood of refused requests is still metered. Both run in CI.

### Fixed

- **Metrics were lost on a container host that mounts a named volume at
  `/data`.** The image had no `/data`, so Docker created it as
  `root:root` when it initialised the volume, and every flush from the
  non-root runtime user failed with `EACCES`. The directory is now
  created in the image and handed to `app` before the volume is
  initialised, which is when Docker copies the ownership underneath it.
  Fly mounts its own volume and was never affected.

### Changed

- PRIVACY.md and SECURITY.md no longer describe `server.py` as a
  ~400-line file. It is one file, as promised, and the auth surface is
  still the last few hundred lines of it, but the count stopped being
  true about twenty tools ago.

## [0.5.6] - 2026-08-23

Everything here came out of auditing the 13 `inflection_et` gold rows that
contradict EKI. Those 13 are the dataset's, and they are reported upstream.
The four defects below are ours, they were sitting behind the same
benchmark, and none of them had a test.

### Fixed

- **`paradigm` reported that ordinals, comparatives and superlatives do not
  inflect.** The nominal check listed `S`/`A`/`P`/`N` only, so `esimene`,
  `teine`, `kolmas`, `parem`, `suurem`, `parim` and every other `O`, `C` or
  `U` word came back as *"Sõnaliik 'O' ei käändu ega pöördu, paradigmat
  pole."* with an empty `forms`. That is 1.5% of the 20k most frequent
  Estonian word forms, and Vabamorf synthesises all three classes correctly
  under their own POS code. The tool simply never asked.

  This is the failure mode the server exists to prevent: an agent told a
  word has no paradigm does not stop, it guesses.

- **`paradigm` denied a paradigm to inflecting words with an adverb
  reading.** `kaunis` on its own is disambiguated `D` (`kaunis hea` =
  "quite good"), so `kaunis : kauni : kaunist`, an entirely ordinary
  adjective, was reported as having no paradigm at all. When the
  disambiguated reading does not inflect, the tool now looks for an
  inflecting reading **of the word's own lemma** and uses it, disclosing
  the other reading in `reading_estonian`.

  The guard is deliberately narrow. `veel` also carries a noun reading, but
  its lemma is `vesi`: answering a question about "still" with the paradigm
  of "water" would be worse than the bug. So the reading must be the word's
  own base form and must be an adjective, comparative, superlative or
  ordinal. Noun readings are not promoted, because a function word's
  surface routinely collides with a rare noun (`koos` to `koosi`, `miks` to
  `miksi`).

- **`paradigm` merged two different words into one table.** `kott` inflects
  as either `koti` (bag) or `kota`, two words that share a nominative. The
  output was a single table with `sg g: ["kota", "koti"]` and
  `sg p: ["kotta", "kotti"]`, nothing saying those belong to different
  words, and Vabamorf's lexicon order putting the rarer one first. An agent
  taking the first candidate got `kota`.

  Each inflection type is now generated separately under its own Vabamorf
  `hint`, so a table can no longer take its genitive from one word and its
  partitive from the other. `paradigm_key` names the type by its singular
  genitive, `paradigm_count` says how many exist, the rest are in
  `other_paradigms`, and `ambiguity_estonian` explains it in Estonian.

  Ranking uses corpus attestation from the fastText vocabulary that
  `find_related_words` already loads: `koti` is in it, `kota` is not. This
  is a local read of an already-present file, no network, and it is
  consulted **only** when a lemma has more than one inflection type (about
  2.5% of words) or when a reading is a promotion candidate (about 0.25%).
  It is never touched for an ordinary word, so a cold burst of `paradigm`
  calls cannot multiply the load. With the model absent, the order is
  Vabamorf's, `ranked_by_corpus_frequency` is `false`, the Estonian text
  says so, and no inflection type is lost.

  An input form that belongs to BOTH types (`kotti` is the singular
  partitive of `koti` and the plural partitive of `kota`) identifies
  nothing, and is left to the ranking rather than silently selecting
  whichever table came first.

- **`paradigm` threw away the caller's own evidence.** `paradigm("koti")`
  returned exactly what `paradigm("kott")` returned, although the input
  said which of the two words was meant. An inflected input now selects its
  inflection type directly, which beats corpus frequency because it is
  exact. The tool `note` used to advise the opposite ("pass the bare lemma
  ... for the cleanest result"); it now says what is true.

- **Verbs are no longer split into inflection types they do not have.**
  A verb with two da-infinitives (`öelda`/`ütelda`, `mõelda`/`mõtelda`) has
  **rööpvormid**, free variants of one lexeme, not two muuttüüpi. Both
  variants stay, inside the one table.

- **Smaller, same area.** Duplicate lexicon entries no longer surface as
  `["halli", "halli"]`. A word whose forms never change (`väärt`, `eri`) is
  labelled `invariant` rather than quietly returning 28 identical strings.
  `paradigm_count` is now on every return path, including the two
  short-circuits, so a caller reading it does not `KeyError` on a particle.

### Added

- **Every part-of-speech code the tool prints now carries its Estonian
  name** (`partofspeech_estonian`, and inline in the Estonian prose):
  `S nimisõna`, `A omadussõna`, `C omadussõna keskvõrdes`,
  `U omadussõna ülivõrdes`, `O järgarvsõna`, `V tegusõna`, `D määrsõna`
  and the rest. `word_class` likewise gained `word_class_estonian`
  (`käändsõna` / `tegusõna`). A bare tagset letter dropped into an
  Estonian sentence is not an answer.

### Changed

- **`inflection_et` benchmark: 96.5% to 99.1% first-candidate**, with
  any-candidate unchanged at 99.1%. First-candidate now equals
  any-candidate, and **every one of the 13 residual misses is a gold row
  that contradicts EKI**, so the EKI-adjudicated score is 100% / 100%.
  Without the fastText model the raw first-candidate figure is 96.6% and
  any-candidate is still 99.1%, so nothing regresses when it is absent.

- **`scripts/eval_inflection.py` now imports the server's synthesis path**
  instead of re-implementing it, so the published number measures the
  product. Only the phrase splitting and rejoining is harness code, and the
  docstring says so. It reports the raw score and an EKI-adjudicated score
  side by side.

### Documentation

Found by auditing every place that describes this product, prompted by the
benchmark number changing. Three of these were already wrong before this
release:

- **`README.md` and `SECURITY.md` both still claimed `proxy_headers=True`.**
  0.5.4 turned it **off**, as the fix for the rate-limit evasion: with it on,
  uvicorn rewrites the peer address from the caller-controlled leftmost
  `X-Forwarded-For` entry. That release corrected SECURITY.md's rate-limit
  claim and missed this one, so the security posture was documented as the
  opposite of what ships. Both now describe the actual behaviour, including
  `ESTNLTK_MCP_TRUSTED_PROXY_HOPS`.
- **The public-mode rate limit was documented as 120/min** in `README.md` and
  `smithery.yaml`. It is 300/min (`DEFAULT_PUBLIC_RATE_LIMIT_PER_MINUTE`).
  The 120/min figure quoted for bearer mode is correct and unchanged.
- **The `paradigm` row in the README's tool table** did not mention ordinals,
  comparatives and superlatives, or the inflection-type split.
- **The MCP server instructions** (what a client model reads before choosing
  a tool) now say to read `ambiguity_estonian` and to pass an inflected form
  when `paradigm_count > 1`. A capability no client is told about is not one.

### Notes

- **The 13 disputed gold rows** are recorded in
  `data/inflection_et_eki_disputes.json` with the EKI form and the rule
  cited: 12 decline a `-tud` participle that is invariant as a pre-modifier
  (`läbimõeldu plaani` for `läbimõeldud plaani`), 1 leaves a `-v`
  participle undeclined where it must agree (`rahuldav tulemuse` for
  `rahuldava tulemuse`). The dataset looks generated word by word with a
  synthesizer, which is exactly the operation that cannot know either rule.

  The adjudication self-invalidates: each dispute is re-checked against the
  live dataset before it counts, and is reported as stale and awarded
  nothing once the data changes upstream.
  `uv run python scripts/eval_inflection.py --report-disputes` prints them
  as a markdown table for reporting upstream.

- `tests/test_paradigm.py` is new: 523 checks over all four defects, both
  EKI rules, the 13 disputed rows, the degraded no-model path, the guards
  that keep the reading rescue from being worse than the bug, and the
  property that each inflection type's table is exactly what strict hinted
  synthesis produces, so no relaxation can creep back in.

## [0.5.5] - 2026-08-23

### Fixed

- **`analyze_morphology` reported `-mata` attributes as declinable**
  ([#42](https://github.com/silly-geese/estonian-mcp/issues/42), reported
  by @tomkabel with the normative citations). The `-mata` form is the
  tud-participle's negative counterpart and EKI states it "jääb alati
  käändumatuks": `täitmata lepingute reserv`, not *täitmatute. The ending
  test listed only `-tud`/`-dud`/`-nud`, so every `-mata` attribute came
  back `indeclinable: false`, nudging a consumer toward the non-standard
  declined form. This bites hardest in the legal and administrative
  register the editorial tools target, where `-mata` is everywhere.

- **`-tu` caritive adjectives were frozen when they should agree.** Not
  reported, but the reporter's own EKI citation points at it: `-tu`
  caritives DO agree, and their nominative plural also ends in `-tud`
  (`õnnetu` → `õnnetud`, `lugematu` → `lugematud`). An ending test cannot
  tell those from participles, so it marked them invariant, which would
  produce *`õnnetud laste` where the correct form is `õnnetute laste`.

  Rather than add `-mata` to the ending list and leave that in place, the
  check now consults Vabamorf, which separates *most* of them: a frozen
  attributive has an adjective reading carrying no case/number form, a
  declining one only ever carries `sg n` / `pl n`. Not all: see Known
  limits below. The ending list stays as a fallback,
  because Vabamorf sometimes misanalyses these as nouns (`hajutatud` →
  `S/pl n/hajutatu`) and the ending is correct there.

  `analyze_morphology` passes the analyses it already has, so the hot path
  costs nothing extra; other callers get a cached lookup.

- **A second `-mata` trap, caught while self-reviewing this fix.** A noun
  whose stem ends in `-ma` forms its abessive in `-mata`: `teema` →
  `teemata`, `kliima` → `kliimata`, `draama` → `draamata`. Those are
  inflected nouns, not the `mata`-form, so simply adding `mata` to the
  ending list froze them. The check now declines anything with an
  abessive reading before the ending fallback runs. The issue author
  predicted this class ("a handful of non-participle words end in
  `-mata`") and they were right.

- **Ordinary plural nouns were being frozen too, and that was the worst of
  the three.** Any Estonian noun whose nominative plural ends `-tud`,
  `-dud` or `-nud` hit the ending test: `raamatud`, `linnud`, `laenud`,
  `kohtud`, `toidud`, `säästud`. An agent following the documented
  contract would write *`paksude raamatud` for `paksude raamatute`. This
  predates #42, but it sits in the same code path and the fix is the same
  shape: the lemma separates them, because Vabamorf's misanalysed
  participles lemmatise to a deverbal stem (`hajutatud` → `hajutatu`)
  while an ordinary plural does not (`raamatud` → `raamat`). The ending
  fallback now requires a deverbal lemma.

- **The verdict no longer depends on Vabamorf's analysis ordering.** A
  participle like `tuntud` comes back as `A/''`, `V/tud`, `A/pl n` and
  `A/sg n`; reading only the first analysis meant a reordering upstream
  could silently flip it. All adjective readings are considered, and one
  with no case/number form is enough to freeze the word. The probe is also
  looked up from the lowercased word, so capitalisation cannot change the
  answer (`Täitmata` analysed as `H/sg n` where `täitmata` is `V/mata`).
  Without this, `lugupeetud` (the standard salutation in Estonian
  official correspondence) reported as declinable.

### Known limits

Stated here because the morphology cannot resolve them, and the tests
assert them so the documentation and the behaviour stay in step:

- A caritive whose lemma ends `-tu` and which Vabamorf tags only as a noun
  (`korratud` → `korratu`, `maitsetud`) is still frozen. That lemma is
  indistinguishable from a deverbal `hajutatu`.
- Where the caritive plural and the participle are the same string
  (`nõutud`, `kaalutud`, `kohatud`), the participle reading wins.
  Separating them needs semantics, not morphology.

### Notes

- The `inflection_et` benchmark is **unchanged at 96.5% first-candidate /
  99.1% any-candidate**, and that is not a coincidence worth trusting: its
  200 noun phrases contain zero `-mata` attributes and no `-tu` caritive
  plurals, so it exercises neither defect and could not have caught either.
  `tests/test_indeclinable.py` is what guards this now.

## [0.5.4] - 2026-08-23

### Security

- **The public per-IP rate limit could be evaded entirely by varying
  `X-Forwarded-For`.** `_client_ip` returned `scope["client"][0]`, which
  uvicorn (`proxy_headers=True`, `forwarded_allow_ips="*"`) had rewritten
  from the **leftmost** XFF entry. A proxy *appends* to whatever the caller
  sent, so that entry is entirely caller-controlled: every request with a
  different header got its own fresh bucket, and the public deployment's
  only DoS protection did nothing.

  Reproduced against a local server in public mode at a 5/min limit: a
  fixed spoofed value gets 429 after five requests, rotating values stay
  200 indefinitely. `SECURITY.md` asserted the opposite and has been
  corrected.

  `_client_ip` now reads the **Nth-from-right** entry, where N is
  `ESTNLTK_MCP_TRUSTED_PROXY_HOPS` (default 1 for Fly's single edge proxy).
  A caller cannot append after a proxy, so this is correct whether the edge
  appends to a client-supplied header or replaces it. uvicorn's
  `proxy_headers` is now **off**, because the fallback needs
  `scope["client"]` to be the real peer. With it on, even
  `TRUSTED_PROXY_HOPS=0` stayed bypassable, which the tests caught.

  Set `ESTNLTK_MCP_TRUSTED_PROXY_HOPS=0` if you run the server directly
  exposed with no proxy in front.

  Surfaced while reviewing PR #36; credit to @laazik, whose nginx config
  prompted the question even though the bug is ours, not theirs.

## [0.5.3] - 2026-08-23

Fixes both issues reported by @Kivaste against 0.5.1. Neither affected the
hosted server or the one-click image (verified by calling both tools on
the live deployment before changing anything), so this is a source-install
release. #37 asked whether the image was affected too; it is not, and CI
now asserts that rather than leaving it to luck.

### Fixed

- **`check_term_consistency` reported a confident negative while running at
  half strength** ([#38](https://github.com/silly-geese/estonian-mcp/issues/38)).
  With Estonian WordNet missing it returned "Ebajärjekindlat terminikasutust
  ei tuvastatud" (reads as a clean bill of health) while the
  `shared-wordnet-synset` rule never ran. The only signal was a `rules_run`
  flag you had to know to read. Now the degradation is stated in
  `summary_estonian` itself, in Estonian, with the command that fixes it,
  and a top-level `degraded: true` field. As the reporter put it: a crash is
  honest, this was not.
- **The server no longer attempts to DOWNLOAD a missing resource.** The old
  code called `Wordnet()` and caught the fallout, so on a machine without
  the resource EstNLTK would try to fetch it (breaching the "no outbound
  HTTP calls" promise in PRIVACY.md) and print its confirmation prompt to
  stdout, which under stdio transport *is* the MCP protocol channel. A new
  `_wordnet_available()` checks the filesystem first via
  `get_resource_paths(download_missing=False)`, so neither can happen.
  `synonyms` now raises a clear, actionable error instead.

### Added

- **`scripts/fetch_resources.py`**: the missing setup step for source
  installs ([#37](https://github.com/silly-geese/estonian-mcp/issues/37)).
  Fetches NLTK `punkt_tab`, Estonian WordNet and the fastText model, none of
  which can come from `uv.lock` because they are data, not Python
  distributions. Sets `SSL_CERT_FILE` from `certifi` first: uv-provisioned
  interpreters ship without a CA trust store, so the documented
  `nltk.download()` route fails with `CERTIFICATE_VERIFY_FAILED`; credit to
  the reporter for diagnosing that. fastText is checksum-verified and moved
  into place only after verification, so an interrupted download cannot
  masquerade as a good model. Idempotent.

  It is a script, not lazy auto-download, on purpose: the network access is
  yours at setup time, never the server's at request time.

### Changed

- **The server now structurally refuses resource downloads.** Adversarial
  review caught that the first version of this fix made things *worse*, not
  better: `get_resource_paths()` consults EstNLTK's resource index and
  re-fetches it over HTTPS whenever the local copy is more than two hours
  old. So a healthy, long-running server made a periodic outbound call to
  `raw.githubusercontent.com` on the next `synonyms` or
  `check_term_consistency`, and when that call failed it reported an
  *installed* WordNet as missing. `_wordnet_available()` now reads the
  resources directory directly.

  A second path was open in the same way: EstNLTK's sentence tokenizer
  catches `LookupError` for NLTK's `punkt_tab` and calls
  `nltk.downloader.download()`. The `sentences` layer is built by
  `tag_layer(["morph_analysis"])`, so nearly every tool could reach it.
  `_forbid_resource_downloads()` now pins the index timeout and replaces
  NLTK's downloader with a refusal that names the setup script.
- **`find_related_words` and `check_compound_familiarity` now find the
  model a source install actually has.** `_embeddings()` defaulted to the
  container path only, while `fetch_resources.py` writes to
  `~/.cache/estnltk-mcp/`. Following the documented setup and then running
  the documented verify step failed, because the script cannot export a
  variable into the server process, and a JSON-configured MCP client
  cannot run a shell `export` at all. The lookup now tries both.
- **Dockerfile fetches `punkt_tab` explicitly and asserts it loads.** The
  image already worked, but by accident rather than by construction: a
  base-image change could have removed it silently and broken
  `check_compounds` for every one-click user.
- **CI covers both issues.** The container test now calls `check_compounds`
  and asserts `check_term_consistency` comes back `degraded: false`, so the
  image can never regress into serving confident-but-partial answers. The
  smoke matrix runs the new `tests/test_resources.py` and executes
  `fetch_resources.py` to prove it is idempotent.
- **README** leads the source-install path with the fetch step and explains
  why the server never downloads anything itself.
- **`tests/test_no_network.py` enforces the privacy promise** rather than
  documenting it: every tool runs with sockets and DNS blocked, and the
  blocker *records* each attempt instead of only raising. The first
  version raised, and the code under test caught the exception by design,
  so it passed against a live violation. Covers the stale-index case
  specifically, which is the production steady state.
- **A `source-install` CI job follows the README verbatim** from a clean
  state with every resource path isolated: it asserts the tools fail
  *actionably* before setup, runs the documented command, then proves they
  work with no environment override. The existing `smoke` job pre-fetches
  resources and exports `ESTNLTK_MCP_FASTTEXT_PATH`, which is precisely why
  it stayed green while a README-following user got a broken install.
- **`scripts/fetch_resources.py` validates by use, not by existence.** Each
  resource is checked by actually tokenising / querying / hashing it, so a
  truncated or partially-extracted artifact is replaced rather than
  accepted forever. punkt_tab extracts to a staging dir with zip-slip
  protection and is swapped in only after it tokenises, with rollback.

## [0.5.2] - 2026-08-23

### Added

- **`mcp_methods` at `/metrics`**: POST `/mcp` traffic bucketed by JSON-RPC
  method. This exists to answer a question the old counters could not:
  `tool_calls_total / sessions_total` was 0.53, i.e. more than half of
  `initialize` calls never led to a tool call, with no way to tell probes
  from real clients bouncing. Now `initialize` vs
  `notifications/initialized` shows how many handshakes actually completed
  rather than being abandoned mid-probe, and `tools/list` vs `tools/call`
  shows how many clients enumerate the tools but never call one.

  Method names are bucketed against a **fixed allowlist**; anything else
  counts as `other`. The method comes from a request body and is therefore
  caller-controlled, so it is never stored verbatim. That keeps the
  metrics dict bounded against a hostile client inventing method names and
  keeps arbitrary caller strings off `/metrics`. Still PII-free: only the
  `method` field is read, never params, arguments or clientInfo.

  Deliberately NOT "sessions that made >=1 tool call". The transport runs
  `stateless_http`, so an `initialize` cannot be tied to the calls that
  follow it, and introducing a client identifier to make that possible
  would be a privacy step backwards. The method mix answers the same
  question from the other side.

### Changed

- `_is_initialize_request` is replaced by `_classify_mcp_method`, which
  parses the method once and buckets it. The old helper could skip the
  JSON parse via a substring gate; the new one parses every POST `/mcp`
  body. The body is already fully buffered at that point and a `json.loads`
  on even a 100k-char tool call is well under a millisecond against tool
  executions that run 10ms-7s, so the visibility is worth the trade. Method
  names are still matched by parsing rather than substring, so a tool call
  whose Estonian text merely contains `initialize` is not miscounted
  (pinned by test).

### Security

- **cryptography 48.0.1 → 50.0.0** (CVE-2026-69247, high): a Bleichenbacher
  oracle in PKCS#7 EnvelopedData decryption via distinguishable errors and
  timing. Transitive only (`mcp` → `pyjwt` → `cryptography`) and not in the
  exploitable path: the server never touches JWT or PKCS#7; bearer auth is
  a `secrets.compare_digest` comparison, and public mode has no auth at
  all. Patched regardless.

## [0.5.1] - 2026-07-31

### Changed

- **`check_officialese`'s nominalisation label now carries both Estonian
  terms**: `nimisõnastumine ehk nominalisatsioon` (was `nimisõnastumine
  (mine-vormide rohkus)`). Both names are in use and a reader may know
  only one; the concrete `-mine` detail already appears in each issue's
  `explanation` field, so the parenthetical was redundant. Output-only
  change, no logic touched.

## [0.5.0] - 2026-07-31

Editorial release. Everything here came out of replaying a real Estonian
editing conversation through the server: a native speaker rewriting an
R&D report for readability, asking "is this the right word here?", and
being told `korpus` is wrong for image data. The MCP was never invoked
in that conversation, and when the text was replayed through the tools,
most of them stayed silent or gave the wrong verdict. 24 tools → 26.

### Added

- **`check_officialese(text)`: kantseliit check for NON-legal Estonian.**
  `check_legalese` exists but is scoped to statutes: on a real R&D report
  paragraph it returned zero issues, because its filler lexicon is
  legal-specific and its 34-word gate sits above where Estonian prose
  actually becomes unreadable. The new tool measures nominalisation
  density (each `-mine` noun paired with the verb to swap in,
  `hindamine` → `hindama`), correctly-counted umbisikuline tegumood,
  clause stacking (`mille käigus … ning …`, which a raw word count
  misses), an Estonian-calibrated 25-word sentence gate, and
  administrative filler (`omab` → `on`, `kujutab endast` → `on`,
  `viidi läbi` → `tehti`, `mudeli poolt loodud` → `mudeli loodud`).
  Thresholds are calibrated against a native speaker's own rewrite of
  the report: impersonal ratio 0.875 → 0.308, `-mine` per 100 words
  7.89 → 2.33, longest sentence 30 → 21 words. The bureaucratic
  original flags; the human rewrite comes back clean.
- **`check_term_consistency(text)`: one referent, one term.** The
  long-document defect a model editing paragraph-by-paragraph reliably
  misses: a dataset that is `andmestik` on page 1, `teadusandmestik` on
  page 2 and `pildiandmestik` on page 3. Two precision-first rules
  (shared compound head, and shared Estonian WordNet synset) with
  per-variant counts so you can standardise on the dominant term. Two
  compounds sharing a head is deliberately *not* enough to flag, since
  those are usually distinct things. Known gap, stated in the tool's own
  note: synonyms sharing neither a head nor a synset (`korpus` /
  `andmestik`) are not caught.

### Fixed

- **`check_style` mis-counted umbisikuline tegumood four ways**, all
  verified against Vabamorf tags on real text. `ei` / `ära` are tagged
  `pos=V form=neg`, so every negation inflated `total_verbs` and
  *deflated* the ratio. The `ta` / `da` impersonal-present-negative form
  (`ei esitata`) was absent from the form set and missed entirely.
  `ei avaldatud` is tagged `pos=A`, not `V`, and was skipped. And
  attributive `-tud` participles (`lukustatud hindamisosa`, a modifier,
  not a predicate) were counted as passive; they now appear under
  `attributive_excluded` instead. The counter is shared with the two new
  tools, so all three agree.
- **`check_compound_familiarity`'s junk-neighbour gate inverted human
  judgement.** `pildiandmestik`, whose top fastText neighbour is its own
  head `andmestik` at 0.71, was flagged suspect purely because 5/8 of
  the neighbour *tail* was scrape junk, while `teadusandmestik` (0.705),
  the word a native speaker called artificial, passed. The junk gate is
  now decisive only when the compound is also weak at the top (< 0.60)
  or its top neighbour is itself junk; a clean, real, ≥ 0.60 top
  neighbour vouches for the compound whatever the tail looks like.
  `mõtteliin` and `toortõlkeoht` still flag. The tool note now states the
  converse limit explicitly: similarity cannot judge register, so a
  well-formed but *stilted* compound will pass. Relatedly, the
  `neighbour_quality.legal_term` marker is now stamped for every known
  term of art rather than only for ones whose verdict had to be rescued:
  with the guard in place, `solidaarvõlgnik` clears on its own merits but
  callers still want to know it is attested legal vocabulary.

### Changed

- **`classify_register` scored dense officialese as `neutraalne`, 0.0,
  with zero markers**, while 87.5% of that text's verbs were
  impersonal. Two fixes: the lexicon gains academic/report vocabulary
  (`aruandeperiood`, `ettevõttesiseselt`, `valideerima`, `metoodika`,
  …), and a new `structure` block folds in umbisikuline tegumood ratio
  and noun/verb density. The structural component is bounded at +0.4 and
  applies only from 25 words up and only when the lexicon is not
  net-colloquial, so short strings still score purely on the lexicon and
  chatty copy can never be nudged formal.
- **`synonyms` now documents the word-fit check.** The server already
  knew that `korpus` means "kirjaliku või suulise teksti elektrooniline
  kogu" (the exact fact that settles whether a set of images can be
  called one) but returned it as one of five unranked senses with
  nothing telling the model to test the gloss against context. The
  docstring now says to read each `definition` for its domain constraint
  when the question is "is this the right word here?".
- **Server instructions name the editorial use case.** Every tool was
  named for a *mechanical* check, so models didn't reach for the server
  on "is this the right word" or "make this read more human". The
  `initialize` instructions now route those questions explicitly.
- `estonian-writing-assistant` skill: two new workflows (de-bureaucratise
  Estonian prose; "is this the right word here?"), the new tools in the
  table, and a corrected `check_compound_familiarity` threshold (the
  skill still documented the old 0.55 gate).

## [0.4.4] - 2026-07-29

### Security

- Dependency refresh resolving 13 Dependabot advisories (11 high, 2 medium),
  no API or behaviour change: **pillow** 12.2.0 → 12.3.0. Pillow is a
  transitive dev/eval dependency (via matplotlib) that the running server
  never invokes, so the advisories were not in the exploitable path. This
  patches it regardless and makes `/health` reflect the refreshed build.

## [0.4.3] - 2026-07-20

### Changed

- **Static icons now serve a 1-year immutable cache + ETag with `304 Not
  Modified` handling.** A client ignoring the existing cache header had been
  re-fetching `/favicon.svg` in a loop (~65% of all requests, most likely
  connector-directory icon rendering); conditional and well-behaved clients
  now stop re-downloading. Cheap, no functional change.
- **README getting-started reflects the Connectors Directory.** Now that
  estonian-mcp is in Anthropic's official directory, the install flow leads
  with one-click from the directory; pasting the custom URL is the fallback.

## [0.4.2] - 2026-07-18

### Security

- Dependency refresh resolving 6 high-severity Dependabot advisories, no
  API or behaviour change: **mcp** 1.27.0 → 1.28.1 (3 high: the core MCP
  SDK), **nltk** 3.9.4 → 3.10.0 (1 high: the `nltk.data.load()`
  path-traversal previously left open for lack of an upstream patch, now
  fixed and no longer just monitored), **soupsieve** 2.8.3 → 2.8.4 (2 high).

### Changed

- Docs/descriptions now credit **Riigi Teataja** (the public-domain
  legislation behind `common_legal_usage`) alongside EstNLTK + EKI Reeglid,
  and note **one-click install from Anthropic's Connectors Directory**.
  Updated the README intro, `pyproject.toml`, and the GitHub About
  description (Smithery listing is a manual dashboard field).

## [0.4.1] - 2026-07-06

### Changed

- **The bundled `common_legal_usage` index is now real, license-clean data.**
  Replaced the tiny authored proof-of-concept sample with an index built from
  **public-domain Riigi Teataja legislation**: the five core codes
  (Võlaõigusseadus, Tsiviilseadustiku üldosa seadus, Tsiviilkohtumenetluse
  seadustik, Asjaõigusseadus, Karistusseadustik). It holds **~2,000 legal
  terms** across obligations, general civil, civil procedure, property, and penal law,
  with true corpus frequencies: `hagi` → `esitama hagi` / `hagi tagamine`,
  `kohustus` → `kohustuse täitmine`, `kuritegu` → `kuriteo toimepanemine`,
  `omand` → `omandi üleandmine`. ~100 KB, offline, PII-free.
- **New `scripts/fetch_riigiteataja.py`**: fetches consolidated act text from
  Riigi Teataja's public `/api/v1/akt/{id}/blob-html` endpoint into `.txt`
  files for `build_legal_collocations.py --source dir`. Coverage broadens by
  adding act ids. No code change.

## [0.4.0] - 2026-07-06

### Added

- **`common_legal_usage` (tool count 23 → 24)**: canonical legal-usage
  collocations from an offline corpus index. Given a legal term it returns
  how often it occurs in legislation and the content words most often seen
  directly before / after it (`hagi` → `esitama hagi`, `kohustus` →
  `kohustuse täitmine`), so the model uses real legalese instead of inventing
  collocations. Deterministic and offline.
- **`scripts/build_legal_collocations.py`**: the index build pipeline. It
  streams a corpus sentence-by-sentence, distills collocation/frequency
  statistics with Vabamorf, and discards the text: the corpus is never
  stored, only the pruned index. Source-agnostic (`--source sample|dir|hf`).

### Notes

- The **bundled index is a proof-of-concept** built from a small,
  license-clean authored sample, so `common_legal_usage` currently covers
  only a few dozen core terms. The production full index should be built
  from **public-domain Riigi Teataja** legislation (`--source dir`) and
  supplied via `ESTNLTK_MCP_LEGAL_INDEX`. The `paulpall/legalese-sentences_estonian`
  HuggingFace corpus is **non-commercial** (Estonian National Corpus), so it
  is a `--source hf` research option only and is NOT shipped.

## [0.3.0] - 2026-07-06

### Added

- **Two legal-Estonian tools (tool count 21 → 23)**, for working with
  Estonian legal texts, offline and PII-free so confidential documents
  never leave the machine:
  - **`check_legalese`**: plain-language simplification aid. Flags archaic
    'kantseliit' filler (`käesolev` → `see`, `juhul kui` → `kui`) and
    over-long / over-nested sentences to split, while listing the legal
    **terms of art** in the text that must be preserved verbatim (a general
    synonym would change the legal meaning).
  - **`check_defined_terms`**: structural map for long documents. Extracts
    `(edaspidi «X»)` definitions and their usage, `§` / `lõige` / `punkt`
    cross-references, and flags defined-but-unused or doubly-defined terms.
    Input cap raised to 500,000 chars so whole contracts fit.

### Changed

- **`check_compound_familiarity` no longer false-flags legal compounds.** A
  curated legal terms-of-art list suppresses the ~15% of legal compounds
  (`õigussuhe`, `solidaarvõlgnik`, `abieluvaraleping`) that the general-web
  fastText vocabulary mistook for coinages.

## [0.2.4] - 2026-07-04

### Security

- Dependency refresh resolving 15 Dependabot advisories, no API or
  behaviour change: **starlette** 1.0.1 → 1.3.1 (2 high), **pyjwt**
  2.12.1 → 2.13.0 (1 high), **python-multipart** 0.0.27 → 0.0.31 (1 high),
  **cryptography** 48.0.0 → 48.0.1 (1 high), **pydantic-settings** 2.14.0 →
  2.14.2 (1 medium). One advisory is knowingly left open: **nltk**
  (GHSA-p4gq-832x-fm9v) has no upstream patch, and its vulnerable
  `nltk.data.load()` path-traversal is not reachable from user input here
  (estnltk only ever calls it with a hardcoded resource path). Monitored
  pending a fix.

## [0.2.3] - 2026-06-29

### Changed

- **Inner-returned 500s now carry an exception type in `recent_errors`.**
  When the MCP SDK hits an unhandled error in request handling it logs the
  exception and returns its own 500, so it never reached our wrapper and the
  `/metrics` breadcrumb showed `error: null` (a blind spot: two such 500s on
  Jun 21 were unattributable). A small logging handler now captures the
  exception TYPE name the SDK logs (type only, never the message or
  traceback) and the ring buffer labels the 500 with it. Best-effort and
  bounded by a freshness window; PII-free; SECURITY.md posture unchanged.

## [0.2.2] - 2026-06-19

### Added

- **`sessions_total` at `/metrics`**: a count of MCP `initialize` calls,
  a privacy-safe proxy for client connections. It is **not** a user count:
  a client that reconnects counts again, and automated probes count too. No
  identity, IP, or request body is stored: the wrapper peeks the small
  JSON-RPC body only to read the `method`, then replays it to the inner app
  byte-for-byte. The daily snapshot records it, so day-over-day deltas give
  "connections/day". Privacy posture in SECURITY.md is unchanged.

## [0.2.1] - 2026-06-17

A small quality release: sharper AI-coinage detection and a persistent
error log at `/metrics`. No breaking changes: drop-in over 0.2.0.

### Added

- **Persistent recent-errors log at `/metrics`.** The last 20 5xx
  responses (timestamp, path, status, exception type) are kept in a ring
  buffer exposed at `/metrics` and persisted alongside the counters, so
  failures stay inspectable without relying on Fly's short-lived log tail.
  PII-free: no request bodies, no tokens.

### Changed

- **`check_compound_familiarity` now catches more AI coinages.** The
  suspect-flag logic was a single score gate at 0.55, which let coinages
  like `toortõlkeoht` (top similarity 0.571) slip through. It now flags an
  out-of-vocab compound when its top similarity is below **0.60** OR its
  fastText neighbours are mostly scrape-artifact tokens (the `mõtteliin`
  failure mode). Each compound gains a `neighbour_quality` breakdown and,
  when suspect, a human-readable `reasons` list. The decision is a pure
  function (`_familiarity_verdict`), unit-tested against real model output
  without loading the 33 MB model (`tests/test_familiarity.py`).
- **Guidance against trusting `spell_check` blindly.** Vabamorf accepts any
  morphologically valid compound, including coined ones, so `spell_check`
  returning `spelling: true` does not prove a word is real Estonian. The
  `spell_check` docstring and the server instructions now say so and point
  to `check_compound_familiarity` for coined or unusual compounds.

## [0.2.0] - 2026-06-03

21 tools (up from 20), a bigger embedding model, request-count
persistence, and a round of transport/robustness hardening. No
breaking changes: drop-in over 0.1.0.

### Added

- **New tool: `check_redundancy`**. Pleonasm / semantic-doubling
  check (`samuti ka` → "also also", `kõige optimaalsem` → "most
  optimal", plus fixed redundant phrases). Brings the count to **21**.
- `scripts/build_fasttext.py`: the recipe for the compressed fastText
  artifact, in-repo so the model is reproducible from source.
- `CONTRIBUTING` section in the README, with a call for native-speaker
  corrections to the linguistic lexicons.
- `/health` now returns `version` and `tools` count alongside `ok`.

### Changed

- fastText model upgraded from the 20K-vocab `mini` build to a
  100K-vocab `medium` build (~33 MB): far fewer calque-detection
  false positives on legitimate-but-uncommon compounds.
- Public-mode rate limit raised 30 → 300/min per IP, bearer-mode
  60 → 120/min per token (data showed zero throttling at the old caps).
- `/metrics` counters now persist to a Fly volume, surviving machine
  restarts.

### Fixed / hardened

- Browser `GET /mcp` now redirects to the landing page instead of
  returning a cryptic 406; `/sse` returns a helpful pointer to `/mcp`.
- Unhandled errors in the HTTP wrapper return a clean structured 500
  with a PII-free log breadcrumb, instead of a raw crash.
- Estonian Wordnet (CC-BY-SA-4.0) attribution added to NOTICE: it was
  bundled and re-hosted but previously undocumented.
- Security: `idna` 3.13 → 3.16 (CVE-2026-45409).

### Skill

- `estonian-writing-assistant` updated: don't editorialize about the
  MCP inside deliverable copy; reference native-speaker intuition
  neutrally (`emakeele kõneleja`, not gendered framing).

## [0.1.0] - 2026-05-18

Initial public release. 20 MCP tools for Estonian writing and
analysis, fully offline (no third-party API calls at runtime).
Hosted as a public service at `https://estonian-mcp.fly.dev/mcp`;
listed on [Smithery](https://smithery.ai/servers/silly-geese/estonian-mcp);
submitted to the Anthropic Connectors Directory.

### Core NLP tools (EstNLTK + Vabamorf)

- `tokenize`: sentence + word segmentation
- `analyze_morphology`: lemma, POS, case form, root, ending, clitic,
  compound parts, ambiguity count, usage flags
  (archaic/foreign/interjection/abbreviation/proper-noun)
- `lemmatize`: dictionary form per word
- `pos_tag`: part-of-speech tags
- `spell_check`: Vabamorf spell-check + suggestions
- `syllabify`: syllables with quantity + accent
- `named_entities`: PER/LOC/ORG via the bundled CRF model
- `paradigm`: full Vabamorf-synthesised inflection paradigm for any
  Estonian word (14 cases × 2 numbers for nominals, ~30 verb forms)

### Vocabulary tools

- `synonyms`: Estonian WordNet synsets with definitions
- `find_related_words`: fastText nearest neighbours (subword-aware,
  100K-vocab medium model)

### Style + register

- `classify_register`: formal / colloquial / neutral classifier with
  matched markers and a `consistency` flag for register-mixed text
- `check_style`: repetition, passive-voice ratio, sentence-length
  variance, hedging-word density (one tool, four metrics)
- `check_object_case`: flags wrong direct-object cases under negation
  and after partitive-only verbs (`armastama`, `vihkama`, …)
- `check_compound_familiarity`: fastText-based diagnostic flagging
  out-of-vocab compounds with weak similarity (catches calques like
  `mõtteliin` for "train of thought" → real Estonian `mõttekäik`)

### EKI Reeglid orthography

- `check_capitalization` (Algustäheortograafia): weekdays, months,
  nationalities, and language/culture adjectives wrongly capitalised
- `check_compounds` (Liitsõnaõigekiri): common compound splits
  (`kooli maja` → `koolimaja`)
- `check_punctuation` (Kirjavahemärgid): missing commas before
  subordinating conjunctions (`et`, `kuna`, `sest`, `kuigi`, …)
- `check_hyphenation` (Poolitamine): safe line-break positions
- `check_numbers`: Decimal (`3.14` → `3,14`) and thousands
  (`1,000,000` → `1 000 000`) separator rules
- `check_abbreviation_hyphenation`: `MCPst` → `MCP-st`,
  `OÜle` → `OÜ-le` per EKI's lühendiortograafia rule

### Transport + ops

- Stdio for local Claude Desktop / Cursor / Code clients
- Streamable HTTP for claude.ai, Cowork (remote mode), Smithery
  hosting, self-hosted Fly.io
- Public-mode authentication off, bearer-mode on (env-var-gated)
- Per-IP and per-token rate limiting (120/min bearer, 300/min public)
- `/health` endpoint (public, version + tool count)
- `/metrics` endpoint (public, aggregate request counts, persisted
  via Fly volume so totals survive machine restarts)
- `/.well-known/mcp/server-card.json` for registry auto-discovery
- Estonian-flag favicon served at `/favicon.svg`, `/favicon.png`,
  `/favicon.ico` so Anthropic + Smithery surface the right icon

### Skills

- `estonian-writing-assistant`: agent skill that guides Claude through
  proofreading, register-aware rewriting, breaking repetition, and
  morphology study workflows using all 20 tools

### Privacy posture

- No outbound network calls at runtime
- No request bodies, tokens, or per-tool counters logged
- Aggregate-only counters at `/metrics`, optionally persisted to a
  Fly volume
- `PRIVACY.md`, `SECURITY.md`, `TERMS.md` document the full posture
