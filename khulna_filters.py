"""Bilingual (Bangla & English) Khulna City location dictionary, crime type dictionary,
and baseline regex helpers for Stage 2 news extraction.
"""

import re
import unicodedata
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# 1. Khulna City Locations Dictionary (8 KMP Thanas + KCC Areas & Landmarks)
# ---------------------------------------------------------------------------
KHULNA_LOCATIONS: Dict[str, Dict[str, object]] = {
    # --- Khulna Metropolitan Police (KMP) Thanas ---
    "Khulna Sadar": {
        "type": "thana",
        "bn": ["খুলনা সদর", "খুলনা সদর থানা", "খুলনা কোতোয়ালি", "খুলনা কোতোয়ালি", "কেএমপির সদর"],
        "en": ["Khulna Sadar", "Khulna Kotwali"],
    },
    "Sonadanga": {
        "type": "thana",
        "bn": ["সোনাডাঙ্গা"],
        "en": ["Sonadanga"],
    },
    "Khalishpur": {
        "type": "thana",
        "bn": ["খালিশপুর"],
        "en": ["Khalishpur"],
    },
    "Daulatpur": {
        "type": "thana",
        "needs_khulna": True,
        "bn": ["দৌলতপুর"],
        "en": ["Daulatpur"],
    },
    "Khan Jahan Ali": {
        "type": "thana",
        "bn": ["খানজাহান আলী", "খান জাহান আলী"],
        "en": ["Khan Jahan Ali", "Khanjahan Ali"],
    },
    "Labanchora": {
        "type": "thana",
        "bn": ["লবণচরা", "লবনচরা"],
        "en": ["Labanchora", "Labanchara"],
    },
    "Harintana": {
        "type": "thana",
        "bn": ["হরিণটানা", "হরিনটানা"],
        "en": ["Harintana"],
    },
    "Aranghata": {
        "type": "thana",
        "bn": ["আড়ংঘাটা", "আড়ংঘাটা"],
        "en": ["Aranghata"],
    },

    # --- Khulna City Corporation (KCC) Neighborhoods, Roads, Markets & Landmarks ---
    "Shibbari": {"type": "area", "bn": ["শিববাড়ি", "শিববাড়ী", "শিববাড়ী"], "en": ["Shibbari", "Shib Bari"]},
    "Boyra": {"type": "area", "bn": ["বয়রা", "বয়রা", "ছোট বয়রা", "বড় বয়রা"], "en": ["Boyra", "Choto Boyra", "Boro Boyra"]},
    "Nirala": {"type": "area", "bn": ["নিরালা"], "en": ["Nirala"]},
    "Gollamari": {"type": "area", "bn": ["গল্লামারী", "গল্লামারি"], "en": ["Gollamari"]},
    "Moylapota": {"type": "area", "bn": ["ময়লাপোতা", "ময়লাপোতা"], "en": ["Moylapota"]},
    "Tutpara": {"type": "area", "bn": ["টুটপাড়া", "টুটপাড়া"], "en": ["Tutpara"]},
    "Dakbangla": {"type": "area", "bn": ["ডাকবাংলো"], "en": ["Dakbangla"]},
    "Picture Palace": {"type": "area", "bn": ["পিকচার প্যালেস"], "en": ["Picture Palace"]},
    "Ferighat": {"type": "area", "bn": ["ফেরিঘাট"], "en": ["Ferighat"]},
    "Royal More": {"type": "area", "bn": ["রয়্যাল মোড়", "রয়েল মোড়", "রয়েল মোড়"], "en": ["Royal More"]},
    "Power House More": {"type": "area", "bn": ["পাওয়ার হাউস", "পাওয়ার হাউস"], "en": ["Power House More"]},
    "Jora Gate": {"type": "area", "bn": ["জোড়াগেট", "জোড়াগেট", "জোড়া গেট"], "en": ["Jora Gate", "Joragate"]},
    "New Market": {"type": "area", "bn": ["খুলনা নিউমার্কেট", "খুলনা নিউ মার্কেট"], "en": ["Khulna New Market"]},
    "Sheikhpara": {"type": "area", "bn": ["শেখপাড়া", "শেখপাড়া"], "en": ["Sheikhpara"]},
    "Bagmara": {"type": "area", "needs_khulna": True, "bn": ["বাগমারা"], "en": ["Bagmara"]},
    "Banargati": {"type": "area", "bn": ["বানরগাতী", "বানরগাতি"], "en": ["Banargati"]},
    "Mujgunni": {"type": "area", "bn": ["মুজগুন্নি", "মুজগুন্নী"], "en": ["Mujgunni"]},
    "Goberchaka": {"type": "area", "bn": ["গোবরচাকা"], "en": ["Goberchaka"]},
    "Rayermahal": {"type": "area", "bn": ["রায়েরমহল", "রায়েরমহল"], "en": ["Rayermahal", "Rayer Mahal"]},
    "Kashipur": {"type": "area", "needs_khulna": True, "bn": ["কাশীপুর", "কাশিপুর"], "en": ["Kashipur"]},
    "Charerhat": {"type": "area", "bn": ["চরেরহাট", "চরের হাট"], "en": ["Charerhat", "Chorerhat"]},
    "Notun Rasta": {"type": "area", "bn": ["নতুন রাস্তা"], "en": ["Notun Rasta"]},
    "Religate": {"type": "area", "bn": ["রেলিগেট"], "en": ["Religate"]},
    "Fulbarigate": {"type": "area", "bn": ["ফুলবাড়ীগেট", "ফুলবাড়িগেট", "ফুলবাড়িগেট"], "en": ["Fulbarigate", "Phulbarigate"]},
    "Teligati": {"type": "area", "bn": ["তেলিগাতী", "তেলিগাতি"], "en": ["Teligati"]},
    "Shiromoni": {"type": "area", "bn": ["শিরোমণি", "শিরোমনি"], "en": ["Shiromoni"]},
    "Mirerdanga": {"type": "area", "bn": ["মীরেরডাঙ্গা", "মিরেরডাঙ্গা"], "en": ["Mirerdanga"]},
    "Gilatala": {"type": "area", "bn": ["গিলাতলা", "আটরা গিলাতলা"], "en": ["Gilatala", "Atra Gilatala"]},
    "Zero Point": {"type": "area", "bn": ["জিরো পয়েন্ট", "জিরোপয়েন্ট", "জিরোপয়েন্ট"], "en": ["Zero Point"]},
    "Mohammadnagar": {"type": "area", "bn": ["মোহাম্মদনগর"], "en": ["Mohammadnagar"]},
    "Bastuhara": {"type": "area", "bn": ["বাস্তুহারা"], "en": ["Bastuhara"]},
    "Pabla": {"type": "area", "bn": ["পাবলা"], "en": ["Pabla"]},
    "Maheshwarpasha": {"type": "area", "bn": ["মহেশ্বরপাশা"], "en": ["Maheshwarpasha"]},
    "Deana": {"type": "area", "bn": ["দেয়ানা", "দেয়ানা"], "en": ["Deana"]},
    "Goalkhali": {"type": "area", "bn": ["গোয়ালখালী", "গোয়ালখালি"], "en": ["Goalkhali"]},
    "Goalpara": {"type": "area", "needs_khulna": True, "bn": ["গোয়ালপাড়া", "গোয়ালপাড়া"], "en": ["Goalpara"]},
    "Nayabati": {"type": "area", "bn": ["নয়াবাটি", "নয়াবাটি"], "en": ["Nayabati"]},
    "Boikali": {"type": "area", "bn": ["বৈকালী", "বৈকালি"], "en": ["Boikali", "Boykali"]},
    "Jinnahpara": {"type": "area", "bn": ["জিন্নাপাড়া", "জিন্নাপাড়া"], "en": ["Jinnahpara"]},
    "Iqbal Nagar": {"type": "area", "bn": ["ইকবালনগর", "ইকবাল নগর"], "en": ["Iqbal Nagar"]},
    "Dolkhola": {"type": "area", "bn": ["দোলখোলা"], "en": ["Dolkhola", "Dolkhala"]},
    "Shantidham": {"type": "area", "bn": ["শান্তিধাম"], "en": ["Shantidham"]},
    "Taltola": {"type": "area", "needs_khulna": True, "bn": ["তালতলা"], "en": ["Taltola"]},
    "Kalibari": {"type": "area", "needs_khulna": True, "bn": ["কালীবাড়ি", "কালীবাড়ী"], "en": ["Kalibari"]},
    "Alamnagar": {"type": "area", "needs_khulna": True, "bn": ["আলমনগর"], "en": ["Alamnagar"]},
    "Nabinagar": {"type": "area", "needs_khulna": True, "bn": ["নবীনগর"], "en": ["Nabinagar"]},
    "Sattar Gate": {"type": "area", "bn": ["সাত্তার গেট"], "en": ["Sattar Gate"]},
    "Boro Bazar": {"type": "area", "needs_khulna": True, "bn": ["বড় বাজার", "বড় বাজার"], "en": ["Boro Bazar", "Bara Bazar"]},
    "Nutan Bazar": {"type": "area", "needs_khulna": True, "bn": ["নতুন বাজার", "নূতন বাজার"], "en": ["Nutan Bazar", "Natun Bazar"]},
    "Rupsha Ghat": {"type": "area", "bn": ["রূপসা ঘাট", "রূপসা স্ট্যান্ড", "রূপসা ব্রিজ", "রূপসা সেতু", "রূপসা ট্রাফিক মোড়"], "en": ["Rupsha Ghat", "Rupsha Bridge"]},
    "Hadis Park": {"type": "landmark", "bn": ["হাদিস পার্ক", "শহীদ হাদিস পার্ক"], "en": ["Hadis Park"]},
    "PTI More": {"type": "area", "bn": ["পিটিআই মোড়", "পিটিআই মোড়"], "en": ["PTI More"]},
    "Satrasta More": {"type": "area", "bn": ["সাতরাস্তা মোড়", "সাতরাস্তা"], "en": ["Satrasta More"]},
    "KDA Avenue": {"type": "area", "bn": ["কেডিএ এভিনিউ", "কেডিএ অ্যাভিনিউ"], "en": ["KDA Avenue"]},
    "BIDC Road": {"type": "area", "bn": ["বিআইডিসি রোড"], "en": ["BIDC Road"]},
    "Khan Jahan Ali Road": {"type": "area", "bn": ["খানজাহান আলী রোড", "খান জাহান আলী রোড"], "en": ["Khan Jahan Ali Road"]},
    "Upper Jessore Road": {"type": "area", "bn": ["আপার যশোর রোড"], "en": ["Upper Jessore Road"]},
    "Lower Jessore Road": {"type": "area", "bn": ["লোয়ার যশোর রোড", "লোয়ার যশোর রোড"], "en": ["Lower Jessore Road"]},
    "Sher-e-Bangla Road": {"type": "area", "bn": ["শেরেবাংলা রোড", "শেরে বাংলা রোড"], "en": ["Sher-e-Bangla Road"]},
    "Hazi Mohsin Road": {"type": "area", "bn": ["হাজী মহসিন রোড"], "en": ["Hazi Mohsin Road"]},
    "South Central Road": {"type": "area", "bn": ["সাউথ সেন্ট্রাল রোড"], "en": ["South Central Road"]},
    "Samsur Rahman Road": {"type": "area", "bn": ["শামসুর রহমান রোড"], "en": ["Samsur Rahman Road"]},
    "KUET": {"type": "landmark", "bn": ["কুয়েট", "কুয়েট"], "en": ["KUET"]},
    "Khulna University": {"type": "landmark", "bn": ["খুলনা বিশ্ববিদ্যালয়", "খুলনা বিশ্ববিদ্যালয়", "খুবি"], "en": ["Khulna University"]},
    "Khulna Medical College": {"type": "landmark", "bn": ["খুলনা মেডিকেল কলেজ", "খুমেক"], "en": ["Khulna Medical College", "KMCH"]},
    "Khulna General Hospital": {
        "type": "landmark",
        "bn": ["খুলনা সদর হাসপাতাল", "খুলনা জেনারেল হাসপাতাল", "শহীদ শেখ আবু নাসের", "আবু নাসের হাসপাতাল"],
        "en": ["Khulna General Hospital", "Abu Naser Hospital"],
    },

    # --- General Khulna City fallback (explicit city terms or lead dateline) ---
    "Khulna City (General)": {
        "type": "general",
        "bn": ["খুলনা মহানগর", "খুলনা মহানগরী", "খুলনা শহর", "খুলনা সিটি", "কেসিসি", "কেএমপি"],
        "en": ["Khulna City", "Khulna Metropolitan", "KCC", "KMP"],
    },
}

# Rural Khulna district upazilas & non-Khulna districts used to prevent false city tags
RURAL_KHULNA_UPAZILAS = {
    "bn": [
        "বটিয়াঘাটা", "দাকোপ", "চালনা", "ডুমুরিয়া", "চুকনগর",
        "দিঘলিয়া", "সেনহাটি", "কয়রা", "পাইকগাছা", "কপিলমুনি",
        "ফুলতলা", "রূপসা উপজেলা", "পূর্ব রূপসা", "আইচগাতী", "তেরখাদা",
    ],
    "en": [
        "Batiaghata", "Dacope", "Chalna", "Dumuria", "Chuknagar",
        "Dighalia", "Koyra", "Paikgachha", "Paikgacha", "Kapilmuni",
        "Phultala", "Fultala", "Rupsha Upazila", "Terokhada",
    ],
}

OTHER_DISTRICTS = {
    "bn": [
        "বাগেরহাট", "মোংলা", "মোড়েলগঞ্জ", "সাতক্ষীরা", "শ্যামনগর", "যশোর", "বেনাপোল",
        "নড়াইল", "কুষ্টিয়া", "ইসলামী বিশ্ববিদ্যালয়", "মাগুরা", "ঝিনাইদহ", "চুয়াডাঙ্গা",
        "মেহেরপুর", "ঝালকাঠি", "বরিশাল", "বরগুনা", "পটুয়াখালী", "পিরোজপুর", "গোপালগঞ্জ",
        "মাদারীপুর", "ফরিদপুর", "রাজশাহী", "চট্টগ্রাম", "ঢাকা উত্তর", "সিলেট", "রংপুর",
        "বগুড়া", "মানিকগঞ্জ", "ভোলা", "কলকাতা", "ভারত",
    ],
    "en": [
        "Bagerhat", "Mongla", "Satkhira", "Jashore", "Jessore", "Benapole",
        "Narail", "Kushtia", "Magura", "Jhenaidah", "Chuadanga", "Meherpur",
        "Jhalokathi", "Barishal", "Barguna", "Gopalganj", "Madaripur",
        "Rajshahi", "Chattogram", "Sylhet", "Rangpur", "Bogura", "Kolkata", "India",
    ],
}

# ---------------------------------------------------------------------------
# 2. Crime Type Dictionary (Bangla & English)
# ---------------------------------------------------------------------------
CRIME_TYPES: Dict[str, Dict[str, List[str]]] = {
    "Murder / Homicide": {
        "bn": ["খুন", "হত্যা", "হত্যাকাণ্ড", "হত্যার", "নিহত", "লাশ উদ্ধার", "মরদেহ", "জবাই", "কুপিয়ে হত্যা", "কুপিয়ে হত্যা", "পিটিয়ে হত্যা", "পিটিয়ে হত্যা", "গুলি করে হত্যা", "পুড়িয়ে হত্যা", "পুড়িয়ে হত্যা"],
        "en": ["murder", "killed", "killing", "homicide", "slain", "dead body", "lynched"],
    },
    "Arrest / Detention": {
        "bn": ["গ্রেপ্তার", "গ্রেফতার", "আটক", "রিমান্ড", "হাজতে", "কারাগারে"],
        "en": ["arrest", "arrested", "detained", "remand", "nabbed", "held"],
    },
    "Shooting / Gunfire": {
        "bn": ["গুলি", "গুলিবিদ্ধ", "গুলিবর্ষণ", "গোলাগুলি", "বন্দুকযুদ্ধ", "ফায়ারিং", "ফায়ারিং"],
        "en": ["shot", "shooting", "gunfire", "open fire", "bullet"],
    },
    "Extortion": {
        "bn": ["চাঁদাবাজি", "চাঁদা দাবি", "চাঁদার টাকা", "চাঁদাবাজ"],
        "en": ["extortion", "extortionist", "ransom"],
    },
    "Snatching / Robbery": {
        "bn": ["ছিনতাই", "ছিনতাইকারী", "ডাকাতি", "ডাকাত", "লুটপাট", "লুট", "দস্যুতা"],
        "en": ["snatching", "snatcher", "robbery", "robber", "dacoity", "mugging", "mugged", "loot"],
    },
    "Mob Violence": {
        "bn": ["গণপিটুনি", "গণধোলাই", "মব জাস্টিস"],
        "en": ["mob beating", "mob lynching", "mob justice"],
    },
    "Assault / Clash": {
        "bn": ["হামলা", "সংঘর্ষ", "মারধর", "কুপিয়ে জখম", "কুপিয়ে জখম", "ছুরিকাঘাত", "রক্তাক্ত"],
        "en": ["assault", "attack", "clash", "stabbed", "injured"],
    },
    "Arms & Explosives": {
        "bn": ["অস্ত্র উদ্ধার", "আগ্নেয়াস্ত্র", "আগ্নেয়াস্ত্র", "পিস্তল", "ককটেল", "বোমা", "বিস্ফোরণ"],
        "en": ["firearm", "illegal arms", "pistol", "explosive", "bomb", "cocktail"],
    },
    "Drugs / Narcotics": {
        "bn": ["মাদক", "ইয়াবা", "ইয়াবা", "গাঁজা", "ফেনসিডিল", "হেরোইন"],
        "en": ["drugs", "narcotics", "yaba", "cannabis", "heroin"],
    },
    "Rape / Sexual Assault": {
        "bn": ["ধর্ষণ", "ধর্ষক", "শ্লীলতাহানি", "যৌন হয়রানি", "যৌন হয়রানি"],
        "en": ["rape", "sexual assault", "molestation"],
    },
    "Abduction / Kidnapping": {
        "bn": ["অপহরণ", "তুলে নিয়ে", "তুলে নিয়ে", "গুম"],
        "en": ["abduction", "abducted", "kidnap", "kidnapped"],
    },
    "Theft / Burglary": {
        "bn": ["চুরি", "চোর", "চুরির"],
        "en": ["theft", "thief", "stolen", "burglary"],
    },
    "Arson / Vandalism": {
        "bn": ["অগ্নিসংযোগ", "আগুন দেওয়া", "আগুন দেওয়া", "ভাঙচুর", "ভাংচুর"],
        "en": ["arson", "vandalism", "set ablaze"],
    },
    "Case / Legal Action": {
        "bn": ["মামলা", "চার্জশিট", "অভিযোগপত্র", "ওয়ারেন্ট", "ওয়ারেন্ট"],
        "en": ["case filed", "lawsuit", "charge sheet", "warrant"],
    },
}


def normalize_text(text: str) -> str:
    """Normalize Unicode NFC so decomposed Bangla characters match consistently."""
    return unicodedata.normalize("NFC", text or "")


def _compile_term_pattern(term: str, is_bangla: bool) -> re.Pattern:
    escaped = re.escape(normalize_text(term))
    if is_bangla:
        # Match Bangla root at start boundary and allow common Bangla suffixes (ে, য়, র, ের, তে, কে, সহ)
        return re.compile(rf"(?<![\u0980-\u09FF]){escaped}(?:ে|য়|য়|র|ের|তে|কে|সহ|বাসীর)?(?![\u0980-\u09FF])")
    return re.compile(rf"\b{escaped}\b", re.IGNORECASE)


_COMPILED_LOCATIONS = {
    name: (
        info["type"],
        bool(info.get("needs_khulna", False)),
        [_compile_term_pattern(t, True) for t in info["bn"]]
        + [_compile_term_pattern(t, False) for t in info["en"]],
    )
    for name, info in KHULNA_LOCATIONS.items()
}

_COMPILED_CRIMES = {
    crime: (
        [_compile_term_pattern(t, True) for t in info["bn"]]
        + [_compile_term_pattern(t, False) for t in info["en"]]
    )
    for crime, info in CRIME_TYPES.items()
}

_RURAL_PATTERNS = (
    [_compile_term_pattern(t, True) for t in RURAL_KHULNA_UPAZILAS["bn"]]
    + [_compile_term_pattern(t, False) for t in RURAL_KHULNA_UPAZILAS["en"]]
)
_OTHER_DISTRICT_PATTERNS = (
    [_compile_term_pattern(t, True) for t in OTHER_DISTRICTS["bn"]]
    + [_compile_term_pattern(t, False) for t in OTHER_DISTRICTS["en"]]
)
_KHULNA_CONTEXT_PATTERN = re.compile(r"খুলনা|কেএমপি|কেসিসি|\bkhulna\b", re.IGNORECASE)
_KHULNA_LEAD_PATTERN = re.compile(
    r"(?<![\u0980-\u09FF])খুলনা(?:য়|য়|র|তে|রই|সহ)?(?![\u0980-\u09FF])(?!\s*(?:বিভাগ|জেলা|রেঞ্জ|রুট|এক্সপ্রেস|মেইল|-\d))|\bkhulna\b",
    re.IGNORECASE,
)
_TYPE_PRIORITY = {"thana": 0, "area": 1, "landmark": 2, "general": 3}


def extract_khulna_locations(text: str, title: str = "") -> List[str]:
    """
    Return matched Khulna City locations sorted by specificity (`thana` > `area` > `landmark`).

    Guards against:
    - Ambiguous town names (e.g. Kushtia's Daulatpur) when Khulna context is absent or another
      district owns the headline/lead.
    - Rural Khulna upazilas or neighboring-district incidents brought to Khulna Medical College.
    """
    norm = normalize_text(text)
    norm_title = normalize_text(title)
    lead = normalize_text(f"{title}\n{norm[:450]}")

    has_khulna_context = bool(_KHULNA_CONTEXT_PATTERN.search(norm))
    title_has_rural = any(p.search(norm_title) for p in _RURAL_PATTERNS)
    title_has_other_district = any(p.search(norm_title) for p in _OTHER_DISTRICT_PATTERNS)
    lead_has_other_place = any(p.search(lead) for p in _RURAL_PATTERNS) or any(
        p.search(lead) for p in _OTHER_DISTRICT_PATTERNS
    )

    specific: List[Tuple[int, str]] = []
    general_matched = False

    for loc_name, (loc_type, needs_khulna, patterns) in _COMPILED_LOCATIONS.items():
        if loc_type == "general":
            if any(p.search(norm) for p in patterns):
                general_matched = True
            continue

        if needs_khulna and (not has_khulna_context or lead_has_other_place):
            continue

        # Landmarks (like KMCH) should only count as city incident locations when the lead
        # is not already anchored in a rural upazila or neighboring district.
        if loc_type == "landmark" and lead_has_other_place:
            continue

        # Unambiguous Khulna City thanas/areas match anywhere in the article unless
        # an ambiguous/landmark guard applies above.
        if any(p.search(norm) for p in patterns):
            specific.append((_TYPE_PRIORITY.get(loc_type, 9), loc_name))

    if specific:
        specific.sort(key=lambda x: x[0])
        return [name for _, name in specific]

    if not title_has_rural and not title_has_other_district:
        if (not lead_has_other_place and general_matched) or _KHULNA_LEAD_PATTERN.search(norm_title):
            return ["Khulna City (General)"]
        if not lead_has_other_place and _KHULNA_LEAD_PATTERN.search(lead):
            return ["Khulna City (General)"]

    return []


def extract_crime_types(text: str) -> List[str]:
    """Return matched crime categories, prioritizing substantive crimes over generic case filings."""
    norm = normalize_text(text)
    scored = []
    for crime_name, patterns in _COMPILED_CRIMES.items():
        hits = sum(len(p.findall(norm)) for p in patterns)
        if hits > 0:
            is_generic = 1 if crime_name == "Case / Legal Action" else 0
            scored.append((is_generic, -hits, crime_name))
    scored.sort()
    return [name for _, _, name in scored]


# ---------------------------------------------------------------------------
# 3. Baseline Regex Helpers for Age and Name (Age) Pairs
# ---------------------------------------------------------------------------
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

_AGE_PATTERNS = [
    re.compile(r"\(([০-৯0-9]{1,3})\)"),
    re.compile(r"বয়স\s*(?:আনুমানিক\s*)?([০-৯0-9]{1,3})"),
    re.compile(r"([০-৯0-9]{1,3})\s*বছর\s*বয়[সশ]ী?"),
    re.compile(r"\baged\s+(\d{1,3})\b", re.IGNORECASE),
    re.compile(r"\b(\d{1,3})-year-old\b", re.IGNORECASE),
]

_NAME_AGE_PATTERN = re.compile(
    r"([\u0980-\u09FF]{2,}(?:\s+[\u0980-\u09FF.\-]{1,}){0,3})\s*\(([০-৯0-9]{1,3})\)"
)


def extract_ages_regex(text: str) -> List[str]:
    """Extract plausible human ages (1-110) using Bangla & English regex."""
    norm = normalize_text(text)
    found: List[str] = []
    seen = set()
    for pat in _AGE_PATTERNS:
        for m in pat.findall(norm):
            ascii_age = m.translate(_BN_DIGITS)
            if ascii_age.isdigit() and 1 <= int(ascii_age) <= 110 and ascii_age not in seen:
                seen.add(ascii_age)
                found.append(ascii_age)
    return found


_NAME_STOPWORDS = {
    "চোর", "সন্দেহে", "নিহত", "আহত", "গুলিবিদ্ধ", "গ্রেপ্তার", "গ্রেফতার", "আটক",
    "যুবক", "কিশোর", "কিশোরী", "নারী", "শিশু", "বৃদ্ধ", "ব্যক্তি", "জন", "এক", "একজন",
    "আসামি", "অভিযুক্ত", "পুলিশ", "ওসি", "নামে", "নামের", "তার", "ওরফে", "মৃত",
    "ছেলে", "মেয়ে", "মেয়ে", "স্ত্রী", "স্বামী", "ভাই", "বোন", "মা", "বাবা", "পিতা",
    "স্থানীয়", "স্থানীয়", "এলাকার", "বাসিন্দা", "নিহতের", "আহতের",
}


def extract_name_age_pairs_regex(text: str) -> List[str]:
    """Extract `Name (Age)` pairs from Bangla news text, trimming leading cue words."""
    norm = normalize_text(text)
    pairs: List[str] = []
    seen = set()
    for raw_name, raw_age in _NAME_AGE_PATTERN.findall(norm):
        age_num = raw_age.translate(_BN_DIGITS)
        if not (age_num.isdigit() and 1 <= int(age_num) <= 110):
            continue
        tokens = [t.strip(" .,-") for t in raw_name.split()]
        while tokens and tokens[0] in _NAME_STOPWORDS:
            tokens.pop(0)
        name = " ".join(t for t in tokens if t)
        entry = f"{name} ({age_num})"
        if len(name) >= 3 and entry not in seen:
            seen.add(entry)
            pairs.append(entry)
    return pairs
