import random
from fastapi import APIRouter, HTTPException

from app.schemas.level import LevelDetail, LevelSummary, TilePiece, WordEntry

router = APIRouter()

# 60 Khmer Words (20 per difficulty grade) with clean two-tile splits
WORD_POOL: list[dict] = [
    # --- Grade 1: 20 Words (Easy - Basic Consonants & Dependent Vowels) ---
    {"id": "w_001", "word": "មក", "romanization": "mok", "meaning_km": "ដំណើរឆ្ពោះមកកាន់ទីនេះ", "meaning_en": "to come", "grade": 1, "a": ("ម", False), "b": ("ក", False)},
    {"id": "w_002", "word": "កា", "romanization": "ka", "meaning_km": "ប្រដាប់សម្រាប់ដាក់ទឹក", "meaning_en": "cup / crow", "grade": 1, "a": ("ក", False), "b": ("ា", True)},
    {"id": "w_003", "word": "ដី", "romanization": "dei", "meaning_km": "ធាតុរឹងដែលជាផ្ទៃផែនដី", "meaning_en": "earth / soil", "grade": 1, "a": ("ដ", False), "b": ("ី", True)},
    {"id": "w_004", "word": "តា", "romanization": "ta", "meaning_km": "ឪពុករបស់ឪពុក ឬម្តាយ", "meaning_en": "grandfather", "grade": 1, "a": ("ត", False), "b": ("ា", True)},
    {"id": "w_005", "word": "គោ", "romanization": "ko", "meaning_km": "ឈ្មោះសត្វចតុប្បាទពួកមួយ", "meaning_en": "cow / ox", "grade": 1, "a": ("គ", False), "b": ("ោ", True)},
    {"id": "w_006", "word": "ចាប", "romanization": "chab", "meaning_km": "ឈ្មោះបក្សីតូចមួយប្រភេទ", "meaning_en": "sparrow", "grade": 1, "a": ("ចា", False), "b": ("ប", False)},
    {"id": "w_007", "word": "ទឹក", "romanization": "teuk", "meaning_km": "វត្ថុរាវថ្លាគ្មានពណ៌", "meaning_en": "water", "grade": 1, "a": ("ទឹ", False), "b": ("ក", False)},
    {"id": "w_008", "word": "បាយ", "romanization": "bay", "meaning_km": "អង្ករដែលដាំឆ្អិនហើយ", "meaning_en": "cooked rice", "grade": 1, "a": ("បា", False), "b": ("យ", False)},
    {"id": "w_009", "word": "សាលា", "romanization": "sala", "meaning_km": "ទីកន្លែងសម្រាប់រៀនសូត្រ", "meaning_en": "school", "grade": 1, "a": ("សា", False), "b": ("លា", False)},
    {"id": "w_010", "word": "ដៃ", "romanization": "dai", "meaning_km": "អវយវៈសម្រាប់កាន់", "meaning_en": "hand / arm", "grade": 1, "a": ("ដ", False), "b": ("ៃ", True)},
    {"id": "w_011", "word": "មេឃ", "romanization": "mek", "meaning_km": "លំហអាកាសខាងលើ", "meaning_en": "sky", "grade": 1, "a": ("មេ", False), "b": ("ឃ", False)},
    {"id": "w_012", "word": "ផ្ទះ", "romanization": "phteah", "meaning_km": "ទីលំនៅរបស់មនុស្ស", "meaning_en": "house / home", "grade": 1, "a": ("ផ្ទ", False), "b": ("ះ", True)},
    {"id": "w_013", "word": "ម៉ែ", "romanization": "mae", "meaning_km": "ម្តាយ អ្នកបង្កើត", "meaning_en": "mother / mom", "grade": 1, "a": ("ម៉", False), "b": ("ែ", True)},
    {"id": "w_014", "word": "ពុក", "romanization": "puk", "meaning_km": "ឪពុក បិតា", "meaning_en": "father / dad", "grade": 1, "a": ("ពុ", False), "b": ("ក", False)},
    {"id": "w_015", "word": "បង", "romanization": "bong", "meaning_km": "អ្នកដែលកើតមុន", "meaning_en": "older sibling", "grade": 1, "a": ("ប", False), "b": ("ង", False)},
    {"id": "w_016", "word": "ប្អូន", "romanization": "p'oun", "meaning_km": "អ្នកដែលកើតក្រោយ", "meaning_en": "younger sibling", "grade": 1, "a": ("ប្អូ", False), "b": ("ន", False)},
    {"id": "w_017", "word": "ឆ្មា", "romanization": "chhma", "meaning_km": "សត្វចិញ្ចឹមចាប់កណ្តុរ", "meaning_en": "cat", "grade": 1, "a": ("ឆ្ម", False), "b": ("ា", True)},
    {"id": "w_018", "word": "ឆ្កែ", "romanization": "chhkae", "meaning_km": "សត្វចិញ្ចឹមចាំផ្ទះ", "meaning_en": "dog", "grade": 1, "a": ("ឆ្ក", False), "b": ("ែ", True)},
    {"id": "w_019", "word": "ទា", "romanization": "tea", "meaning_km": "សត្វស្លាបហែលទឹក", "meaning_en": "duck", "grade": 1, "a": ("ទ", False), "b": ("ា", True)},
    {"id": "w_020", "word": "មាន់", "romanization": "moan", "meaning_km": "សត្វស្លាបចិញ្ចឹមតាមផ្ទះ", "meaning_en": "chicken", "grade": 1, "a": ("មា", False), "b": ("ន់", False)},

    # --- Grade 2: 20 Words (Medium - Subscripts / ជើងព្យញ្ជនៈ) ---
    {"id": "w_021", "word": "ស្ត្រី", "romanization": "srei", "meaning_km": "មនុស្សស្រី", "meaning_en": "woman", "grade": 2, "a": ("ស្ត្រ", False), "b": ("ី", True)},
    {"id": "w_022", "word": "គ្រូ", "romanization": "kru", "meaning_km": "អ្នកបង្រៀនចំណេះវិជ្ជា", "meaning_en": "teacher", "grade": 2, "a": ("គ្រ", False), "b": ("ូ", True)},
    {"id": "w_023", "word": "ភ្នំ", "romanization": "phnom", "meaning_km": "ទីទួលខ្ពស់ធំ", "meaning_en": "mountain", "grade": 2, "a": ("ភ្ន", False), "b": ("ំ", True)},
    {"id": "w_024", "word": "ខ្មែរ", "romanization": "khmer", "meaning_km": "ជនជាតិដើមនៅប្រទេសកម្ពុជា", "meaning_en": "Khmer", "grade": 2, "a": ("ខ្មែ", False), "b": ("រ", False)},
    {"id": "w_025", "word": "ផ្កា", "romanization": "phka", "meaning_km": "បុប្ផាដែលដុះចេញពីដើមឈើ", "meaning_en": "flower", "grade": 2, "a": ("ផ្ក", False), "b": ("ា", True)},
    {"id": "w_026", "word": "ស្រូវ", "romanization": "srov", "meaning_km": "ដំណាំស្រូវដែលមិនទាន់កិន", "meaning_en": "paddy rice", "grade": 2, "a": ("ស្រ", False), "b": ("ូវ", True)},
    {"id": "w_027", "word": "ក្របី", "romanization": "krabei", "meaning_km": "សត្វពាហនៈស្នែងវែង", "meaning_en": "water buffalo", "grade": 2, "a": ("ក្រ", False), "b": ("បី", False)},
    {"id": "w_028", "word": "ខ្លា", "romanization": "khla", "meaning_km": "សត្វសាហាវពួកឆ្មាធំ", "meaning_en": "tiger", "grade": 2, "a": ("ខ្ល", False), "b": ("ា", True)},
    {"id": "w_029", "word": "សៀវភៅ", "romanization": "sievphov", "meaning_km": "ប្រដាប់សម្រាប់កត់ត្រា ឬអាន", "meaning_en": "book", "grade": 2, "a": ("សៀវ", False), "b": ("ភៅ", False)},
    {"id": "w_030", "word": "ត្រី", "romanization": "trei", "meaning_km": "សត្វរស់នៅក្នុងទឹក", "meaning_en": "fish", "grade": 2, "a": ("ត្រ", False), "b": ("ី", True)},
    {"id": "w_031", "word": "ស្វា", "romanization": "sva", "meaning_km": "សត្វពានរឡើងដើមឈើ", "meaning_en": "monkey", "grade": 2, "a": ("ស្វ", False), "b": ("ា", True)},
    {"id": "w_032", "word": "ផ្លែឈើ", "romanization": "phlae chheu", "meaning_km": "ផលដែលកើតពីដើមឈើ", "meaning_en": "fruit", "grade": 2, "a": ("ផ្លែ", False), "b": ("ឈើ", False)},
    {"id": "w_033", "word": "ស្ពាន", "romanization": "spean", "meaning_km": "សំណង់សម្រាប់ឆ្លងទឹក", "meaning_en": "bridge", "grade": 2, "a": ("ស្ពា", False), "b": ("ន", False)},
    {"id": "w_034", "word": "ផ្សារ", "romanization": "phsar", "meaning_km": "ទីប្រជុំជនលក់ដូរទំនិញ", "meaning_en": "market", "grade": 2, "a": ("ផ្សា", False), "b": ("រ", False)},
    {"id": "w_035", "word": "ភ្លៀង", "romanization": "phlieng", "meaning_km": "តំណក់ទឹកធ្លាក់ពីលើមេឃ", "meaning_en": "rain", "grade": 2, "a": ("ភ្លៀ", False), "b": ("ង", False)},
    {"id": "w_036", "word": "ខ្យល់", "romanization": "khyol", "meaning_km": "ធាតុអាកាសដែលបក់ទៅមក", "meaning_en": "wind", "grade": 2, "a": ("ខ្យ", False), "b": ("ល់", False)},
    {"id": "w_037", "word": "ព្រះអាទិត្យ", "romanization": "preah atit", "meaning_km": "ដួងថ្ងៃផ្តល់ពន្លឺនិងកម្តៅ", "meaning_en": "sun", "grade": 2, "a": ("ព្រះ", False), "b": ("អាទិត្យ", False)},
    {"id": "w_038", "word": "ព្រះចន្ទ", "romanization": "preah chan", "meaning_km": "ដួងខែបំភ្លឺពេលយប់", "meaning_en": "moon", "grade": 2, "a": ("ព្រះ", False), "b": ("ចន្ទ", False)},
    {"id": "w_039", "word": "ផ្កាយ", "romanization": "phkay", "meaning_km": "ដួងតារាលើមេឃពេលយប់", "meaning_en": "star", "grade": 2, "a": ("ផ្កា", False), "b": ("យ", False)},
    {"id": "w_040", "word": "សមុទ្រ", "romanization": "samot", "meaning_km": "ផ្ទៃទឹកប្រៃដ៏ធំល្វឹងល្វើយ", "meaning_en": "sea / ocean", "grade": 2, "a": ("ស", False), "b": ("មុទ្រ", False)},

    # --- Grade 3: 20 Words (Hard - Multi-Syllable & Compound Words) ---
    {"id": "w_041", "word": "ប្រទេស", "romanization": "prates", "meaning_km": "ដែនដីដែលមានរដ្ឋាភិបាលគ្រប់គ្រង", "meaning_en": "country", "grade": 3, "a": ("ប្រ", False), "b": ("ទេស", False)},
    {"id": "w_042", "word": "ភាសា", "romanization": "pheasa", "meaning_km": "សម្តីសម្រាប់និយាយទាក់ទងគ្នា", "meaning_en": "language", "grade": 3, "a": ("ភា", False), "b": ("សា", False)},
    {"id": "w_043", "word": "មិត្តភក្តិ", "romanization": "mitt pheak", "meaning_km": "អ្នកដែលរាប់អានស្រឡាញ់គ្នា", "meaning_en": "friend", "grade": 3, "a": ("មិត្ត", False), "b": ("ភក្តិ", False)},
    {"id": "w_044", "word": "គ្រួសារ", "romanization": "kruosa", "meaning_km": "មនុស្សរួមផ្ទះជាមួយគ្នា", "meaning_en": "family", "grade": 3, "a": ("គ្រួ", False), "b": ("សារ", False)},
    {"id": "w_045", "word": "កុមារ", "romanization": "komar", "meaning_km": "ក្មេងប្រុស ឬក្មេងស្រី", "meaning_en": "child", "grade": 3, "a": ("កុ", False), "b": ("មារ", False)},
    {"id": "w_046", "word": "សុខភាព", "romanization": "sokhapheap", "meaning_km": "ភាពនៃរាងកាយមាំមួនគ្មានរោគ", "meaning_en": "health", "grade": 3, "a": ("សុខ", False), "b": ("ភាព", False)},
    {"id": "w_047", "word": "ការងារ", "romanization": "kar ngear", "meaning_km": "កិច្ចការដែលត្រូវធ្វើ", "meaning_en": "work / job", "grade": 3, "a": ("ការ", False), "b": ("ងារ", False)},
    {"id": "w_048", "word": "ទីក្រុង", "romanization": "tikrong", "meaning_km": "ទីប្រជុំជនធំ", "meaning_en": "city", "grade": 3, "a": ("ទី", False), "b": ("ក្រុង", False)},
    {"id": "w_049", "word": "ធម្មជាតិ", "romanization": "thommacheat", "meaning_km": "អ្វីៗដែលកើតឡើងដោយឯកឯង", "meaning_en": "nature", "grade": 3, "a": ("ធម្ម", False), "b": ("ជាតិ", False)},
    {"id": "w_050", "word": "ពន្លឺ", "romanization": "ponleu", "meaning_km": "រស្មីភ្លឺចែងចាំង", "meaning_en": "light", "grade": 3, "a": ("ពន្ល", False), "b": ("ឺ", True)},
    {"id": "w_051", "word": "អាហារ", "romanization": "ahar", "meaning_km": "ចំណីសម្រាប់បរិភោគ", "meaning_en": "food", "grade": 3, "a": ("អា", False), "b": ("ហារ", False)},
    {"id": "w_052", "word": "សប្បាយ", "romanization": "sabay", "meaning_km": "ដែលមានចិត្តរីករាយ", "meaning_en": "happy", "grade": 3, "a": ("សប្បា", False), "b": ("យ", False)},
    {"id": "w_053", "word": "បច្ចេកវិទ្យា", "romanization": "bachek vichea", "meaning_km": "វិទ្យាសាស្ត្រអនុវត្តទំនើប", "meaning_en": "technology", "grade": 3, "a": ("បច្ចេក", False), "b": ("វិទ្យា", False)},
    {"id": "w_054", "word": "អនាគត", "romanization": "anakot", "meaning_km": "កាលខាងមុខដែលនឹងមកដល់", "meaning_en": "future", "grade": 3, "a": ("អនា", False), "b": ("គត", False)},
    {"id": "w_055", "word": "ប្រវត្តិសាស្ត្រ", "romanization": "pravattisas", "meaning_km": "រឿងរ៉ាវកាលពីអតីតកាល", "meaning_en": "history", "grade": 3, "a": ("ប្រវត្តិ", False), "b": ("សាស្ត្រ", False)},
    {"id": "w_056", "word": "វប្បធម៌", "romanization": "vappathor", "meaning_km": "ទំនៀមទម្លាប់ និងអរិយធម៌", "meaning_en": "culture", "grade": 3, "a": ("វប្ប", False), "b": ("ធម៌", False)},
    {"id": "w_057", "word": "សេរីភាព", "romanization": "sereipheap", "meaning_km": "ភាពមានម្ចាស់ការលើខ្លួនឯង", "meaning_en": "freedom", "grade": 3, "a": ("សេរី", False), "b": ("ភាព", False)},
    {"id": "w_058", "word": "សន្តិភាព", "romanization": "santepheap", "meaning_km": "ភាពស្ងប់ស្ងាត់គ្មានសង្គ្រាម", "meaning_en": "peace", "grade": 3, "a": ("សន្តិ", False), "b": ("ភាព", False)},
    {"id": "w_059", "word": "ព្យាយាម", "romanization": "pyeyeam", "meaning_km": "ការប្រឹងប្រែងតស៊ូធ្វើកិច្ចការ", "meaning_en": "effort / perseverance", "grade": 3, "a": ("ព្យា", False), "b": ("យាម", False)},
    {"id": "w_060", "word": "ជោគជ័យ", "romanization": "chokchey", "meaning_km": "ការសម្រេចបានលទ្ធផលល្អ", "meaning_en": "success / victory", "grade": 3, "a": ("ជោគ", False), "b": ("ជ័យ", False)},
]

LEVEL_CONFIGS: dict[int, dict] = {
    1: {
        "title": "Level 1: Family & People (គ្រួសារ)",
        "difficulty": "Easy",
        "word_ids": ["w_001", "w_004", "w_013", "w_014", "w_015", "w_016", "w_021", "w_022", "w_044", "w_045"],
        "pair_count": 6,
        "time_limit_seconds": 60,
        "target_score": 600,
    },
    2: {
        "title": "Level 2: Animals (សត្វ)",
        "difficulty": "Easy",
        "word_ids": ["w_005", "w_006", "w_017", "w_018", "w_019", "w_020", "w_027", "w_028", "w_030", "w_031"],
        "pair_count": 7,
        "time_limit_seconds": 60,
        "target_score": 700,
    },
    3: {
        "title": "Level 3: Daily Life (ជីវភាពប្រចាំថ្ងៃ)",
        "difficulty": "Medium",
        "word_ids": ["w_002", "w_007", "w_008", "w_009", "w_010", "w_012", "w_029", "w_033", "w_034", "w_047", "w_051"],
        "pair_count": 8,
        "time_limit_seconds": 90,
        "target_score": 800,
    },
    4: {
        "title": "Level 4: Nature & Sky (ធម្មជាតិ)",
        "difficulty": "Medium",
        "word_ids": ["w_003", "w_011", "w_023", "w_025", "w_026", "w_032", "w_035", "w_036", "w_037", "w_038", "w_039", "w_040", "w_049", "w_050"],
        "pair_count": 9,
        "time_limit_seconds": 90,
        "target_score": 900,
    },
    5: {
        "title": "Level 5: Subscripts (ជើងព្យញ្ជនៈ)",
        "difficulty": "Hard",
        "grades": [2],
        "pair_count": 10,
        "time_limit_seconds": 120,
        "target_score": 1000,
    },
    6: {
        "title": "Level 6: Master Challenge (ពាក្យផ្សំ)",
        "difficulty": "Hard",
        "grades": [1, 2, 3],
        "pair_count": 12,
        "time_limit_seconds": 120,
        "target_score": 1200,
    },
}


def _build_dynamic_level(level_id: int) -> LevelDetail:
    cfg = LEVEL_CONFIGS[level_id]
    if "word_ids" in cfg:
        eligible_words = [w for w in WORD_POOL if w["id"] in cfg["word_ids"]]
    else:
        eligible_words = [w for w in WORD_POOL if w["grade"] in cfg["grades"]]

    chosen_words = random.sample(eligible_words, k=cfg["pair_count"])

    tiles: list[TilePiece] = []
    for tile_index, w in enumerate(chosen_words):
        tiles.append(
            TilePiece(
                id=tile_index * 2,
                char=w["a"][0],
                is_dependent=w["a"][1],
                word_id=w["id"],
                pair_key=w["id"],
            )
        )
        tiles.append(
            TilePiece(
                id=tile_index * 2 + 1,
                char=w["b"][0],
                is_dependent=w["b"][1],
                word_id=w["id"],
                pair_key=w["id"],
            )
        )

    random.shuffle(tiles)

    return LevelDetail(
        id=level_id,
        title=cfg["title"],
        difficulty=cfg["difficulty"],
        piece_count=len(tiles),
        time_limit_seconds=cfg["time_limit_seconds"],
        grid_columns=9,
        max_add_rows=1,
        target_score=cfg["target_score"],
        tiles=tiles,
    )


@router.get("", response_model=list[LevelSummary])
def list_levels() -> list[LevelSummary]:
    return [
        LevelSummary(
            id=lvl_id,
            title=cfg["title"],
            difficulty=cfg["difficulty"],
            piece_count=cfg["pair_count"] * 2,
            time_limit_seconds=cfg["time_limit_seconds"],
        )
        for lvl_id, cfg in LEVEL_CONFIGS.items()
    ]


@router.get("/words", response_model=list[WordEntry])
def list_words() -> list[WordEntry]:
    return [
        WordEntry(
            id=w["id"],
            word=w["word"],
            romanization=w["romanization"],
            meaning_km=w["meaning_km"],
            meaning_en=w["meaning_en"],
            grade_level=w["grade"],
        )
        for w in WORD_POOL
    ]


@router.get("/{level_id}", response_model=LevelDetail)
def get_level_detail(level_id: int) -> LevelDetail:
    if level_id not in LEVEL_CONFIGS:
        raise HTTPException(status_code=404, detail=f"Level {level_id} not found")
    return _build_dynamic_level(level_id)