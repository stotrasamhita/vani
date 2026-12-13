"""The corpus: which texts are rendered, and the rules that decide what gets published.

Edit this file (not the scripts) to add or drop texts. Changes take effect on the next
`pipeline/run.sh`: only verses whose text or meter changed are re-rendered (see build_shard).
"""
from config import STOTRA_SANGRAHAH, PUJA_VIDHANAM, GITA, ADHYATMA, MAHABHARATAM, VALMIKI

SOURCES = [  # (glob, collection, group) -- group replaces the parent folder as the id prefix
    (f"{STOTRA_SANGRAHAH}/stotras/**/*.tex", "stotras", None),
    (f"{PUJA_VIDHANAM}/kathas/ekadashi/padma-puranam/chapters/*.tex", "ekadashi", "ekadashi"),
    # kathās (chosen 2026-09-27)
    (f"{PUJA_VIDHANAM}/kathas/somavara-vrata-katha.tex", "kathas", None),
    (f"{PUJA_VIDHANAM}/kathas/pativrata-mahatyma-parva.tex", "kathas", None),
    (f"{PUJA_VIDHANAM}/kathas/syamantakopakhyanam.tex", "kathas", None),
    (f"{PUJA_VIDHANAM}/kathas/varalakshmi-vratam/varalakshmi-vrata-katha-bhavishya-puranam.tex", "kathas", None),
]

EXCLUDE_DIRS = []
EXCLUDE_STOTRAS = {
    "stotras/hanuman/hanumanchalisa",                  # Awadhī, not Sanskrit
    "stotras/krishna/bhajagovindam", "stotras/krishna/bhajagovindamlaghu",   # mātrā meter
    "stotras/big/vishnusahasranamastotram",            # deferred
    "stotras/big/saundaryalahari",                     # never (śikhariṇī has no reference clip)
}

RENDER_FLAGS = {"", "HYPERMETRIC"}   # verse flags rendered as-is; others go through the rules below
# Prose (gadya) is never rendered and counts as missing content: texts with more prose than this
# are held back. Every other text is completed -- flagged verses render with the builder's fallback
# meter (MISMATCH -> the detected meter, tag DETECTED; the rest -> nearest-length reference, tag
# FALLBACK). Colophons and uvāca lines are rendered with the gadya reference and never held back.
PROSE_MAX = 0.10
# Texts whose prose is part of the recitation (e.g. an acrostic note): rendered and shown on a slide.
# Texts whose source has extra verses after the closing colophon: the chant stops at the colophon.
STOP_AT_COLOPHON = {"stotras/krishna/guruvatapurishapancharatnam", "stotras/big/kaishikapuranam",
                    "stotras/hanuman/hanumatpancharatnam"}
PROSE_RENDER = {"stotras/shatanama/venkateshaashtottarashatanamastotram"}


def _parts(path, macro, lead=()):
    """(first, last) line ranges of each \\<macro>{…} section of a file. `lead` lists macro lines
    (and blanks) directly above a section that belong to it (the Padma chapters' dhyāna macros)."""
    lines = open(path, encoding="utf-8").read().splitlines()
    idx = [i + 1 for i, l in enumerate(lines) if l.startswith("\\" + macro + "{")]
    starts = []
    for i in idx:
        while i > 1 and (lines[i - 2].strip() in lead or not lines[i - 2].strip()): i -= 1
        starts.append(i)
    return list(zip(starts, [i - 1 for i in starts[1:]] + [len(lines)]))


# Texts that are pieces of a file: (path, collection, group, slug, options). The Gītā set (2026-09-29):
# dhyānam, 18 chapters (with word-split slides from words/gita-words.tex, line-aligned with gita.tex),
# closing māhātmyam, Varāha-purāṇa māhātmyam, Gītārtha-saṅgraha; then the Padma-purāṇa māhātmyam, one
# text per chapter (6.175-6.192). Presentation (titles, lines above/below) is in slides/texts.tsv.
PURANA_MACROS = f"{PUJA_VIDHANAM}/purana-dhyana-shloka.tex"      # \\ganapatyadiDhyanam, \\padmaPuranam, \\genMangalaShloka
PIECES = [(f"{GITA}/nyasa.tex", "gita", "gita", "00dhyanam", dict(after="\\dnsub{ध्यानम्}"))]
PIECES += [(f"{GITA}/gita.tex", "gita", "gita", f"chapter{k:02d}",
            dict(part=p, split=f"{GITA}/words/gita-words.tex", headings=True))    # "अथ प्रथमोऽध्यायः …" is recited
           for k, p in enumerate(_parts(f"{GITA}/gita.tex", "chapt"), 1)]
PIECES += [(f"{GITA}/mahatmyam.tex", "gita", "gita", "19mahatmyam", {}),
           # Varāha māhātmyam: own dhyāna at the start; the full Purāṇa maṅgala (with the kṣamā verses) at the end
           (f"{GITA}/mahatmyam-varaha-puranam.tex", "gita", "gita", "20varahamahatmyam",
            dict(zones=True, expand=PURANA_MACROS, swap=("\\dnsub{मङ्गलश्लोकाः}", "\\genMangalaShloka"))),
           (f"{GITA}/gsa.tex", "gita", "gita", "21gitarthasangraha", {})]
# Padma chapters: dhyāna verses + "अथ <Purāṇa's chapter number>" + māhātmyam + colophon + maṅgala, each video standalone
PIECES += [(f"{GITA}/mahatmyam-padma-puranam.tex", "gita-padma", "gitapadma", f"mahatmyam{k:02d}",
            dict(part=p, headings=True, zones=True, expand=PURANA_MACROS))
           for k, p in enumerate(_parts(f"{GITA}/mahatmyam-padma-puranam.tex", "sect",
                                        ("\\ganapatyadiDhyanam", "\\padmaPuranam")), 1)]

# Adhyātma Rāmāyaṇa (one text per sarga, 7 kāṇḍas) and Virāṭa Parva (one text per adhyāya); presentation in
# slides/texts.tsv: work above the title, kāṇḍa/parva as the title, sarga/adhyāya below it (and in the verse header).
KANDAS = [("bala", "Bala"), ("ayodhya", "Ayodhya"), ("aranya", "Aranya"), ("kishkindha", "Kishkindha"),
          ("sundara", "Sundara"), ("yuddha", "Yuddha"), ("uttara", "Uttara")]
PIECES += [(f"{ADHYATMA}/Mahatmyam.tex", "adhyatma", "adhyatma", "00mahatmyam", {})]
for _k, (_slug, _file) in enumerate(KANDAS, 1):
    PIECES += [(f"{ADHYATMA}/{_file}Kanda.tex", "adhyatma", "adhyatma", f"{_k}{_slug}{n:02d}", dict(part=p, headings=True))
               for n, p in enumerate(_parts(f"{ADHYATMA}/{_file}Kanda.tex", "sect"), 1)]
_VIRATA = f"{MAHABHARATAM}/04-virāṭaparva.tex"
PIECES += [(_VIRATA, "mahabharatam", "virata", f"adhyaya{n:02d}", dict(part=p, headings=True))
           for n, p in enumerate(_parts(_VIRATA, "chapter"), 1)]

# Vālmīki Rāmāyaṇa: single sargas on request (Bāla-kāṇḍa 37, Kumārotpatti, recited in the Skanda-ṣaṣṭhī pūjā)
PIECES += [(f"{VALMIKI}/1-BalaKanda/bala-kanda-sarga-037.tex", "valmiki", "valmiki", "1bala37", dict(headings=True))]
