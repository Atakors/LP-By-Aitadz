"""
didactic_rules.py
=================
Authoritative pedagogical framework, curriculum tree, session blueprints,
and compliance validators extracted from the official Algerian Ministry of
National Education / National Curriculum Council (CNP) Didactic Guides:
  - Didactic Guide of English - Key Stage 1 Primary Education (3PS & 4PS, 2023)
  - Didactic Guide of English - Key Stage 3 Primary Education (5PS, 2024)
"""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# 1. OFFICIAL CURRICULUM FRAMING: VALUES, COMPETENCIES & DOMAINS
# ---------------------------------------------------------------------------

CORE_VALUES: Dict[str, str] = {
    "National Identity": "The learner is proud of being Algerian, Muslim, Arab and Amazigh.",
    "National Conscience": "S/he respects her/his nation's constant fundamental tenets.",
    "Citizenship": "S/he demonstrates respect towards others.",
    "Openness to the World": (
        "S/he exchanges and communicates with friends from English-speaking "
        "countries to widen her/his friendship."
    ),
}

CROSS_CURRICULAR_COMPETENCIES: Dict[str, str] = {
    "Intellectual": (
        "Discover the relationship between the context, paralinguistic features, "
        "and the meaning of words, expressions, and sentences; demonstrate understanding "
        "of decoding/writing strategies."
    ),
    "Methodological": (
        "Make use of context, paralinguistic features, and decoding/writing strategies "
        "to solve communication tasks and build learning habits."
    ),
    "Communicative": (
        "React to verbal and non-verbal messages and select appropriate words, "
        "chunks, and paralinguistic cues to interact with peers."
    ),
    "Personal and Social": (
        "Collaborate respectfully with peers in pair/group tasks, value others' "
        "readings/writings, and participate positively in classroom routines."
    ),
}

DOMAINS_BY_LEVEL: Dict[str, List[str]] = {
    "3PS": [
        "Oral Comprehension",
        "Oral Production",
        "Written Comprehension",
        "Written Production",
    ],
    "4PS": [
        "Oral Comprehension",
        "Oral Production",
        "Written Comprehension",
        "Written Production",
    ],
    "5PS": [
        "Oral Comprehension",
        "Oral Production",
        "Written Comprehension",
        "Written Production",
    ],
}

TARGET_COMPETENCIES: Dict[str, Dict[str, str]] = {
    "3PS": {
        "Oral Comprehension": (
            "Comprehend oral messages and identify the meaning of words in familiar "
            "context using paralinguistic features."
        ),
        "Oral Production": (
            "Interact orally in communicative situations related to the learner's "
            "daily concern and interests using simple words and expressions."
        ),
        "Written Comprehension": (
            "Decode symbols, read simple messages of about 30 words and understand "
            "the meaning of words and structures using graphophonic knowledge and visuals."
        ),
        "Written Production": (
            "Write letters, words and simple sentences using correct handwriting and punctuation."
        ),
    },
    "4PS": {
        "Oral Comprehension": (
            "Comprehend oral messages and identify the meaning of words, expressions "
            "and sentences in familiar context using paralinguistic features."
        ),
        "Oral Production": (
            "Interact orally in communicative situations related to the learner's "
            "immediate environment, daily concern and interests using simple words, "
            "expressions and sentences."
        ),
        "Written Comprehension": (
            "Decode symbols, read simple messages of about 40 words and understand "
            "the meaning of words and sentences using reading basics and the decoding strategies."
        ),
        "Written Production": (
            "Produce words using correct handwriting to fill in a form with specific "
            "details related to the learners' immediate environment, daily concern and interests."
        ),
    },
    "5PS": {
        "Oral Comprehension": (
            "Interpret oral messages in communicative situations related to the learner's "
            "immediate environment and daily concern using paralinguistic features."
        ),
        "Oral Production": (
            "Interact orally in communicative situations related to the learner's "
            "immediate environment and daily concern using familiar words, expressions, "
            "simple sentences and paralinguistic features."
        ),
        "Written Comprehension": (
            "Decode a short simple message of about 40 words and understand its meaning "
            "using reading skills."
        ),
        "Written Production": (
            "Transfer notes into a message of about 20 words related to the learner's "
            "immediate environment and daily concern using writing mechanics."
        ),
        "Global Competence": (
            "Interpret oral messages and interact orally, decode a short simple message "
            "to understand its meaning, and produce a very short written message."
        ),
    },
}


def get_official_target_competence(grade: str, session_id: str) -> str:
    """Return the exact official Ministry/CNP Target Competence for a grade & session."""
    g = normalize_grade(grade)
    sid = str(session_id or "").strip().lower()
    comps = TARGET_COMPETENCIES[g]

    if sid in ("5ps-get-ready", "5ps-check-progress"):
        return comps["Global Competence"]
    if sid.endswith("read-write") or sid in ("5ps-learn-to-write", "5ps-write"):
        return comps["Written Production"]
    if sid.endswith("play-roles"):
        return comps["Oral Production"]
    if sid.endswith(("read-discover", "read-enjoy", "read-understand")):
        return comps["Written Comprehension"]
    if sid == "5ps-learn-enjoy":
        return f"{comps['Oral Production']} {comps['Written Production']}"
    if sid.endswith(("listen-repeat", "listen-interact", "listen-discover")):
        return f"{comps['Oral Comprehension']} {comps['Oral Production']}"

    bp = get_session_blueprint(g, session_id)
    primary_domain = bp["domains"][0] if bp.get("domains") else "Oral Comprehension"
    return comps.get(primary_domain, next(iter(comps.values())))

# ---------------------------------------------------------------------------
# 2. GRADE METADATA & PEDAGOGICAL CONSTRAINTS
# ---------------------------------------------------------------------------

GRADE_META: Dict[str, Dict[str, Any]] = {
    "3PS": {
        "id": "3PS",
        "label": "3PS - Year 3 Primary (Key Stage 1)",
        "short_label": "3PS (Year 3)",
        "key_stage": "Key Stage 1",
        "guide_title": "Didactic Guide of English - Key Stage 1 Primary Education",
        "guide_year": 2023,
        "session_duration_minutes": 60,
        "sessions_per_section": 4,
        "project_title": "My Pictionary",
        "handwriting_style": (
            "Print/script handwriting ONLY by letter formation families (lowercase then "
            "UPPERCASE; sizing, spacing, alignment). No cursive and no free paragraph writing."
        ),
        "exit_profile": (
            "Interact orally, comprehend oral messages and identify the meaning of words, "
            "decode symbols, read simple messages, and write letters, words, and simple sentences."
        ),
    },
    "4PS": {
        "id": "4PS",
        "label": "4PS - Year 4 Primary (Key Stage 1)",
        "short_label": "4PS (Year 4)",
        "key_stage": "Key Stage 1",
        "guide_title": "Didactic Guide of English - Key Stage 1 Primary Education",
        "guide_year": 2023,
        "session_duration_minutes": 60,
        "sessions_per_section": 5,
        "project_title": "Mini Dictionary",
        "handwriting_style": (
            "Connected/joined (cursive) handwriting used to complete topic-related forms "
            "(e.g., ID cards, family trees, health forms) rather than free essays."
        ),
        "exit_profile": (
            "Interact orally, comprehend oral messages and identify the meaning of words, "
            "expressions and simple sentences, decode symbols, read simple messages, and "
            "produce relevant information to fill in a form."
        ),
    },
    "5PS": {
        "id": "5PS",
        "label": "5PS - Year 5 Primary (Key Stage 3)",
        "short_label": "5PS (Year 5)",
        "key_stage": "Key Stage 3",
        "guide_title": "Didactic Guide of English - Key Stage 3 Primary Education",
        "guide_year": 2024,
        "session_duration_minutes": 45,
        "sessions_per_section": 8,
        "project_title": "My Booklet",
        "handwriting_style": (
            "Joined handwriting transforming notes from a form into simple accurate "
            "sentences (~10/15/20 words) linked into a short message (writing for reinforcement)."
        ),
        "exit_profile": (
            "Interact orally, comprehend short oral/written passages, notice language "
            "patterns implicitly, and transfer form notes into short accurate messages."
        ),
    },
}

OBJECTIVE_FORMULA_PREFIX = "By the end of the session, learners will be able to"

OFFICIAL_HEADER_FIELDS: Tuple[str, ...] = (
    "Class profile",
    "Level",
    "Number of learners",
    "Duration",
    "Sequence",
    "Section",
    "Session",
    "Domain(s)",
    "Target competence",
    "Session Objective(s)",
    "Subsidiary objective(s)",
    "Phonics / Language focus",
    "Core values",
    "Cross-curricular competencies",
    "Teaching materials",
    "Anticipated problems",
    "Solutions/Plan B",
)

SELF_REFLECTION_FIELDS: Tuple[str, ...] = (
    "What worked",
    "What hindered",
    "Action plan",
)

# ---------------------------------------------------------------------------
# 3. PEDAGOGICAL RED FLAGS & NON-MONETARY GAMIFICATION CONSTRAINTS
# ---------------------------------------------------------------------------

PEDAGOGICAL_CONSTRAINTS: Dict[str, List[str]] = {
    "COMMON": [
        "Every session must match the official session duration for its level (60 minutes for 3PS and 4PS; 45 minutes for 5PS) across its ordered stages.",
        "Session Objective(s) must follow the formula: 'By the end of the session, learners will be able to ...'",
        "Grammar must ALWAYS be taught implicitly in context (chunks in 3PS/4PS; inductive discovery in 5PS) — NEVER lecture on explicit grammatical rules or metalanguage.",
        "Young concrete-operational learners (ages 7-11) require VAKT multisensory aids (flashcards, realia, gestures, mimes, songs, slates).",
        "Never use learner-facing didactic meta-terms ('skim', 'scan', 'gist', 'prediction') when addressing pupils.",
        "Classroom motivation and formative feedback must strictly use official Didactic Guide techniques (verbal praise, peer applause, smiley/thumbs-up/traffic cards) — NEVER invent gamification quests, badges, star charts, or monetary rewards.",
    ],
    "3PS": [
        "Session timing: 60 minutes total across ordered stages.",
        "Print/script handwriting ONLY by formation families (no cursive, no free essay/paragraph writing).",
        "No written text on the board during Session 1 ('I Sing & Have Fun / I Listen & Repeat').",
        "Phonemic awareness in 3PS covers isolating, blending, and segmenting VC/CVC sounds only; NO sight-word memorization.",
        "4 sessions per section: I Sing & Have Fun / I Listen & Repeat -> I Read & Discover -> I Read & Write -> I Play Roles.",
    ],
    "4PS": [
        "Session timing: 60 minutes total across ordered stages.",
        "Session 4 ('I Read & Write') focuses on completing a topic-related form in connected/joined (cursive) handwriting after reviewing Session 2 text — NOT free composition.",
        "Session 3 ('I Read & Enjoy') runs structured, inclusive reading games with rules explained and demonstrated beforehand.",
        "Short texts scale from ~30 words (Seq 1-2) to ~35 words (Seq 3-4) and ~40 words (Seq 5); NO sight-word drills.",
        "5 sessions per section: I Sing & Have Fun / I Listen & Repeat -> I Read & Discover -> I Read & Enjoy -> I Read & Write -> I Play Roles.",
    ],
    "5PS": [
        "Session timing: 45 minutes total across ordered stages.",
        "Writing is 'writing for reinforcement' (transforming form notes into ~10/15/20-word messages), NOT free essay writing ('writing for communication').",
        "Listening requires multiple passes (more than one listening); reading prioritizes meaningful chunking and checking HOW learners found answers.",
        "In 'I Read and Understand', provide 1 overall-idea (skimming) task and 1 detail-finding (scanning) task.",
        "Use fingers for word boundaries and hand movements for intonation during 'I Listen and Discover'.",
        "Store 'I Get Ready' answer sheets in learners' portfolios for 'I Check My Progress'.",
    ],
}

RED_FLAG_RULES: List[Dict[str, str]] = [
    {
        "id": "implicit-grammar",
        "severity": "critical",
        "title": "Explicit Grammar Teaching Prohibited",
        "description": "Never present abstract grammar rules or terminology to learners; use formulaic chunks (KS1) or inductive discovery (KS3).",
        "guide_page": "KS1 pp. 15-16, 50; KS3 pp. 20, 44",
    },
    {
        "id": "no-meta-language",
        "severity": "critical",
        "title": "No Learner-Facing Meta-Language",
        "description": "Never use terms like 'skim', 'scan', 'gist', or 'prediction' in learner-facing instructions or scripts.",
        "guide_page": "KS3 p. 53",
    },
    {
        "id": "handwriting-boundary",
        "severity": "critical",
        "title": "Level-Appropriate Handwriting & Writing Stage",
        "description": "3PS uses print handwriting only; 4PS uses cursive form completion; 5PS uses form-to-sentence reinforcement (10-20 words), not free essays.",
        "guide_page": "KS1 pp. 17, 26, 51, 56-57; KS3 pp. 18, 49, 51",
    },
    {
        "id": "time-allocation",
        "severity": "critical",
        "title": "Level-Specific Session Budget (60 mn 3PS/4PS, 45 mn 5PS)",
        "description": "Stage timings must sum accurately to 60 minutes for Year 3 (3PS) & Year 4 (4PS), and 45 minutes for Year 5 (5PS).",
        "guide_page": "KS1 pp. 19, 53, 74; KS3 pp. 28-29, 70-71",
    },
    {
        "id": "non-monetary-gamification",
        "severity": "critical",
        "title": "Non-Monetary Classroom Gamification Only",
        "description": "Classroom games must reward learners with stars, explorer badges, team points, or stickers — never monetary prizes or financial tokens.",
        "guide_page": "AITADZ Pedagogical Standard / KS1 p. 55 / KS3 p. 40",
    },
    {
        "id": "exit-ticket",
        "severity": "warning",
        "title": "Formative Exit Ticket Reflection",
        "description": "Learning sessions conclude with a quick Exit Ticket ('Ticket to leave') checking what learners understood, enjoyed, or found challenging.",
        "guide_page": "KS1 p. 78; KS3 pp. 32, 34, 37, 39, 48, 50, 52, 87",
    },
]

ALLOWED_GAMIFICATION_REWARDS: Tuple[str, ...] = (
    "Gold Stars",
    "Explorer Badges",
    "Team Points",
    "Classroom Stickers",
    "Smiley / Thumbs-up Cards",
)

FORBIDDEN_MONETARY_REPLACEMENTS: List[Tuple[str, str]] = [
    (r"\bprize\s+money\b", "gold stars and explorer badges"),
    (r"\bcrypto(?:currency)?\b", "explorer badges"),
    (r"\bdollar(?:s)?\b", "team points"),
    (r"\bdinar(?:s)?\b", "team points"),
    (r"\beuro(?:s)?\b", "team points"),
    (r"\bcoin(?:s)?\b", "gold stars"),
    (r"\bbanknote(?:s)?\b", "stickers"),
    (r"\bcash\b", "team points"),
    (r"\bmoney\b", "team points"),
    (r"\btoken(?:s)?\b", "explorer badges"),
    (r"\bbet(?:s|ting)?\b", "friendly team challenge"),
    (r"\bjackpot(?:s)?\b", "bonus star"),
    (r"\bcurrency\b", "classroom stars"),
]

META_TERM_REPLACEMENTS: List[Tuple[str, str]] = [
    (r"\bskimming\b", "reading quickly for the main idea"),
    (r"\bskim\b", "read quickly for the main idea"),
    (r"\bscanning\b", "looking carefully for specific details"),
    (r"\bscan\b", "look carefully for specific details"),
    (r"\bgist\b", "overall idea"),
    (r"\bpredictions\b", "initial guesses"),
    (r"\bprediction\b", "initial guess"),
    (r"\bSV\s+agreement\b", "subject-action word matching"),
    (r"\bsubject[-\s]+verb\s+agreement\b", "subject-action word matching"),
    (r"\bsubject[-\s]+verb\s+patterns?\b", "chunk and word-order patterns"),
    (r"\bpresent\s+simple(?:\s+tense)?\b", "target action chunks"),
    (r"\bsimple\s+present(?:\s+tense)?\b", "target action chunks"),
    (r"\bpresent\s+continuous(?:\s+tense)?\b", "ongoing action chunks (-ing)"),
    (r"\bpresent\s+progressive(?:\s+tense)?\b", "ongoing action chunks (-ing)"),
    (r"\bprepositions?(?:\s+of\s+(?:place|location|time|movement))?\b", "place/time words"),
    (r"\bpossessive\s+adjectives?\b", "ownership words (my, your, his, her)"),
    (r"\b(?:personal|subject)\s+pronouns?\b", "person words (I, you, he, she)"),
    (r"\bimperatives?\b", "action instructions"),
]

# ---------------------------------------------------------------------------
# 4. FULL CURRICULUM TREE (3PS, 4PS, 5PS)
# ---------------------------------------------------------------------------

CURRICULUM_TREE: Dict[str, Dict[str, Any]] = {
    "3PS": {
        "sequences": [
            {
                "id": "3ps-seq-1",
                "number": 1,
                "title": "Family & Friends",
                "guide_pages": "KS1 pp. 18, 33-34",
                "sections": [
                    {
                        "id": "3ps-s1-1",
                        "number": 1,
                        "title": "Section 1: Family",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Introduce family members (family relationship and name).",
                            "Ask and answer questions about name.",
                        ],
                        "key_vocabulary": [
                            "parents", "father/dad", "mother/mum", "brother", "sister",
                            "grandfather", "grandmother", "grandparents",
                        ],
                        "implicit_grammar": [
                            "Present simple: to be (contracted 'm/'s), to have",
                            "Wh-question: Who/What...? Personal pronouns",
                        ],
                        "phonics_target": "Print lowercase Family 1: i, j, l, t, u (letter sounds & formation)",
                        "pronunciation_intonation": ["Simple sentences", "Wh-questions (falling intonation)", "Greetings"],
                        "guide_pages": "KS1 pp. 18, 26, 33",
                    },
                    {
                        "id": "3ps-s1-2",
                        "number": 2,
                        "title": "Section 2: Friends",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Greet people and take leave.",
                            "Introduce oneself and a friend (name, age, language, place of residence).",
                            "Count from 0 to 10.",
                        ],
                        "key_vocabulary": ["friend", "mate", "numbers 0-10", "hello", "hi", "goodbye"],
                        "implicit_grammar": [
                            "Present simple: to be, to have, to live",
                            "Wh-questions: What, How old; Pronouns: I, you, he, she, it; Preposition: in",
                        ],
                        "phonics_target": "/i/ spelt 'i' (six, in, live); Print UPPERCASE: I, J, L, T, U ('I' always capitalized)",
                        "pronunciation_intonation": ["Simple sentences", "Questions (what, how old)"],
                        "guide_pages": "KS1 pp. 18, 26, 34",
                    },
                ],
            },
            {
                "id": "3ps-seq-2",
                "number": 2,
                "title": "School",
                "guide_pages": "KS1 pp. 18, 35-36",
                "sections": [
                    {
                        "id": "3ps-s2-1",
                        "number": 1,
                        "title": "Section 1: School Objects",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name and identify classroom objects and their colours.",
                            "Locate classroom objects and ask/answer about them.",
                        ],
                        "key_vocabulary": [
                            "school", "bag", "book", "chair", "eraser", "pencil", "crayon", "pen", "table", "tablet",
                            "black", "white", "blue", "green", "red", "yellow", "brown",
                        ],
                        "implicit_grammar": [
                            "Demonstrative: this; Articles: a, an",
                            "Wh-questions: Where, What; Prepositions: in, on, under",
                        ],
                        "phonics_target": "Print lowercase Family 2: b, h, k, m",
                        "pronunciation_intonation": ["Simple sentences", "Wh-questions"],
                        "guide_pages": "KS1 pp. 18, 26, 35",
                    },
                    {
                        "id": "3ps-s2-2",
                        "number": 2,
                        "title": "Section 2: School Subjects",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name and identify school subjects and days of the week.",
                            "Ask and answer questions about when school subjects take place.",
                        ],
                        "key_vocabulary": [
                            "Arabic", "English", "maths", "science", "music", "art",
                            "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
                        ],
                        "implicit_grammar": ["Wh-question: When...?; Preposition: on"],
                        "phonics_target": "/ʌ/ spelt 'u' (under, number, Sunday); Print UPPERCASE: B, H, K, M (capitalize days)",
                        "pronunciation_intonation": ["Simple sentences", "When-questions"],
                        "guide_pages": "KS1 pp. 18, 26, 36",
                    },
                ],
            },
            {
                "id": "3ps-seq-3",
                "number": 3,
                "title": "Home",
                "guide_pages": "KS1 pp. 18, 37-38",
                "sections": [
                    {
                        "id": "3ps-s3-1",
                        "number": 1,
                        "title": "Section 1: Describing a House",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name and identify rooms in a flat/house.",
                            "Ask and answer questions about rooms in a flat/house.",
                        ],
                        "key_vocabulary": [
                            "home", "house", "flat", "bedroom", "kitchen", "living room",
                            "dining room", "bathroom", "toilets", "numbers",
                        ],
                        "implicit_grammar": [
                            "there is / there are; Yes/No question: Is there a...?",
                            "Demonstrative: this; Articles: a, an",
                        ],
                        "phonics_target": "Print lowercase Family 2: n, p, r",
                        "pronunciation_intonation": ["Simple sentences", "Yes/No questions (rising intonation)"],
                        "guide_pages": "KS1 pp. 18, 26, 37",
                    },
                    {
                        "id": "3ps-s3-2",
                        "number": 2,
                        "title": "Section 2: Locating Rooms in a House",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Locate people and rooms in a flat/house.",
                            "Ask and answer questions about where people/rooms are in a house.",
                        ],
                        "key_vocabulary": ["rooms in a house", "family members", "next to", "opposite", "in"],
                        "implicit_grammar": ["Wh-question: Where...?; Prepositions: next to, opposite, in"],
                        "phonics_target": "/p/ vs /b/ (pen/Ben); Print UPPERCASE: N, P, R",
                        "pronunciation_intonation": ["Simple sentences", "Where-questions"],
                        "guide_pages": "KS1 pp. 18, 26, 38",
                    },
                ],
            },
            {
                "id": "3ps-seq-4",
                "number": 4,
                "title": "Playtime",
                "guide_pages": "KS1 pp. 18, 39-40",
                "sections": [
                    {
                        "id": "3ps-s4-1",
                        "number": 1,
                        "title": "Section 1: Toys",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name and identify common toys.",
                            "Ask and answer questions about toys.",
                        ],
                        "key_vocabulary": ["toys", "ball", "bike", "car", "doll", "kite", "robot", "computer", "train"],
                        "implicit_grammar": ["Have you got...?; What / What's...?"],
                        "phonics_target": "Print lowercase Family 3: c, a, d, e, g",
                        "pronunciation_intonation": ["Simple sentences", "Yes/No & Wh-questions"],
                        "guide_pages": "KS1 pp. 18, 26, 39",
                    },
                    {
                        "id": "3ps-s4-2",
                        "number": 2,
                        "title": "Section 2: Favourite Toy",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Ask and answer questions about one's favourite toy and its colour.",
                        ],
                        "key_vocabulary": ["toys", "favourite", "colours"],
                        "implicit_grammar": ["What's your favourite toy? / My favourite toy is... / Its colour's..."],
                        "phonics_target": "/æ/ spelt 'a' (black, bag); Print UPPERCASE: C, A, D, E, G",
                        "pronunciation_intonation": ["Simple sentences", "Wh-questions"],
                        "guide_pages": "KS1 pp. 18, 26, 40",
                    },
                ],
            },
            {
                "id": "3ps-seq-5",
                "number": 5,
                "title": "Pets",
                "guide_pages": "KS1 pp. 18, 41-42",
                "sections": [
                    {
                        "id": "3ps-s5-1",
                        "number": 1,
                        "title": "Section 1: Pets",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name common pets.",
                            "Ask and answer questions about having a pet and its name.",
                        ],
                        "key_vocabulary": ["pet", "cat", "dog", "canary", "chick", "lamb", "goldfish"],
                        "implicit_grammar": ["Have you got a pet?; What is it? / Its name is..."],
                        "phonics_target": "Print lowercase Family 3: o, q, f, s",
                        "pronunciation_intonation": ["Simple sentences", "Questions"],
                        "guide_pages": "KS1 pp. 18, 26, 41",
                    },
                    {
                        "id": "3ps-s5-2",
                        "number": 2,
                        "title": "Section 2: Pet's Body Parts",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Identify and describe a pet's body parts using simple adjectives.",
                        ],
                        "key_vocabulary": ["hair", "tail", "bill", "feather", "fin", "big", "small", "long", "short"],
                        "implicit_grammar": ["Simple descriptive chunks with to have + adjectives"],
                        "phonics_target": "/ɒ/ spelt 'o' (on, dog); Print UPPERCASE: O, Q, F, S",
                        "pronunciation_intonation": ["Simple sentences", "Descriptions"],
                        "guide_pages": "KS1 pp. 18, 26, 42",
                    },
                ],
            },
            {
                "id": "3ps-seq-6",
                "number": 6,
                "title": "Fancy Birthday",
                "guide_pages": "KS1 pp. 18, 43-44",
                "sections": [
                    {
                        "id": "3ps-s6-1",
                        "number": 1,
                        "title": "Section 1: Party Invitation",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Invite friends to a birthday party.",
                            "Respond to a birthday party invitation.",
                        ],
                        "key_vocabulary": ["birthday", "party", "invitation", "guests", "colours", "numbers", "days"],
                        "implicit_grammar": ["Preposition: at; Wh-question: What...?; Imperative"],
                        "phonics_target": "/e/ spelt 'e' (ten, red); Print lowercase Family 4: v, w, x, y, z",
                        "pronunciation_intonation": ["Simple sentences", "Invitations", "Imperatives"],
                        "guide_pages": "KS1 pp. 18, 26, 43",
                    },
                    {
                        "id": "3ps-s6-2",
                        "number": 2,
                        "title": "Section 2: Party Celebration",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name birthday party items, tableware, and feelings.",
                            "Name face parts for a fancy face.",
                        ],
                        "key_vocabulary": [
                            "eyes", "nose", "ears", "mouth", "lips", "cheeks",
                            "candles", "cake", "juice", "sweets", "spoon", "fork", "knife", "glass",
                            "happy", "glad", "excited",
                        ],
                        "implicit_grammar": ["Articles: a, an; Imperative"],
                        "phonics_target": "/f/ vs /v/ (fan/van); Print UPPERCASE: V, W, X, Y, Z",
                        "pronunciation_intonation": ["Simple sentences", "Exclamations", "Imperatives"],
                        "guide_pages": "KS1 pp. 18, 26, 44",
                    },
                ],
            },
        ],
    },
    "4PS": {
        "sequences": [
            {
                "id": "4ps-seq-1",
                "number": 1,
                "title": "Family & Friends",
                "guide_pages": "KS1 pp. 52, 63-64",
                "sections": [
                    {
                        "id": "4ps-s1-1",
                        "number": 1,
                        "title": "Section 1: Family",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Introduce extended family members (relationship, name, age, occupation, residence).",
                            "Ask and answer questions about family members.",
                        ],
                        "key_vocabulary": [
                            "numbers 11-30", "aunts", "uncles", "cousins", "nephews", "nieces",
                            "sons", "daughters", "jobs (-er, -or, -ist)",
                        ],
                        "implicit_grammar": [
                            "Present simple: to be, to live, to have; Possessive adjectives; there is/are",
                            "Questions: who, how old, what; Do/does? Is/are?",
                        ],
                        "phonics_target": "/i/ vs /i:/ (six / green)",
                        "pronunciation_intonation": ["Simple sentences", "Wh- & Yes/No questions"],
                        "guide_pages": "KS1 pp. 52, 63",
                    },
                    {
                        "id": "4ps-s1-2",
                        "number": 2,
                        "title": "Section 2: Friends",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Introduce friends/e-pals (name, age, nationality, residence, language).",
                            "Name countries and nationalities; count from 01 to 30.",
                        ],
                        "key_vocabulary": [
                            "numbers 01-30", "languages", "countries", "nationalities (-sh, -ch, -an, -ian, -ese)",
                        ],
                        "implicit_grammar": [
                            "Present simple: to be, to live, to have, to speak",
                            "Prepositions: in, from; Question: Where... from?",
                        ],
                        "phonics_target": "/ʃ/ vs /ʧ/ (English / French)",
                        "pronunciation_intonation": ["Simple sentences", "Where-questions"],
                        "guide_pages": "KS1 pp. 52, 64",
                    },
                ],
            },
            {
                "id": "4ps-seq-2",
                "number": 2,
                "title": "School",
                "guide_pages": "KS1 pp. 52, 65-66",
                "sections": [
                    {
                        "id": "4ps-s2-1",
                        "number": 1,
                        "title": "Section 1: Facilities",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name school facilities and outdoor spaces.",
                            "Ask and answer questions about school facilities using simple adjectives.",
                        ],
                        "key_vocabulary": [
                            "classrooms", "library", "canteen", "schoolyard", "staffroom",
                            "toilets", "trees", "grass", "flowers", "water taps", "big/clean/nice",
                        ],
                        "implicit_grammar": ["there is / there are; Preposition: in"],
                        "phonics_target": "/ʊ/ vs /u:/ (book / school)",
                        "pronunciation_intonation": ["Simple sentences", "Yes/No questions"],
                        "guide_pages": "KS1 pp. 52, 65",
                    },
                    {
                        "id": "4ps-s2-2",
                        "number": 2,
                        "title": "Section 2: Mapping",
                        "reading_word_target": 30,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Locate school facilities and ask/answer questions about school facility locations.",
                        ],
                        "key_vocabulary": [
                            "classrooms", "library", "canteen", "schoolyard", "staffroom",
                            "on the left", "on the right", "behind", "in front of", "next to", "opposite",
                        ],
                        "implicit_grammar": [
                            "Prepositions of location: in, next to, opposite, on the left/right, behind, in front of",
                            "Wh-question: Where...?",
                        ],
                        "phonics_target": "/ð/ (the, this, brother)",
                        "pronunciation_intonation": ["Simple sentences", "Where-questions"],
                        "guide_pages": "KS1 pp. 52, 66",
                    },
                ],
            },
            {
                "id": "4ps-seq-3",
                "number": 3,
                "title": "Fun Time & Games",
                "guide_pages": "KS1 pp. 52, 67-68",
                "sections": [
                    {
                        "id": "4ps-s3-1",
                        "number": 1,
                        "title": "Section 1: Fun Time",
                        "reading_word_target": 35,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name indoor/outdoor activities, sports, and seasons.",
                            "Ask and answer questions about favourite fun-time activities.",
                        ],
                        "key_vocabulary": [
                            "indoor/outdoor activities", "individual/team sport",
                            "seasons", "weekend", "happy", "excited",
                        ],
                        "implicit_grammar": ["love, prefer, like; Prepositions: on, in; Yes/No question: Do...?"],
                        "phonics_target": "/ɔ:/ (ball, sport, draw)",
                        "pronunciation_intonation": ["Simple sentences", "Do-questions"],
                        "guide_pages": "KS1 pp. 52, 67",
                    },
                    {
                        "id": "4ps-s3-2",
                        "number": 2,
                        "title": "Section 2: Games",
                        "reading_word_target": 35,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name common games (individual, team, physical, mental, digital).",
                            "Ask and answer questions about favourite games.",
                        ],
                        "key_vocabulary": [
                            "board games", "card games", "cord skipping", "hide and seek", "water balloon fight",
                        ],
                        "implicit_grammar": ["Wh-question: What...?"],
                        "phonics_target": "/ɑ:/ (card, park, start)",
                        "pronunciation_intonation": ["Simple sentences", "What-questions"],
                        "guide_pages": "KS1 pp. 52, 68",
                    },
                ],
            },
            {
                "id": "4ps-seq-4",
                "number": 4,
                "title": "Food & Health",
                "guide_pages": "KS1 pp. 52, 69-70",
                "sections": [
                    {
                        "id": "4ps-s4-1",
                        "number": 1,
                        "title": "Section 1: Healthy Food",
                        "reading_word_target": 35,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name healthy food categories, fruits, vegetables, and drinks.",
                            "Talk about eating/drinking healthy food.",
                        ],
                        "key_vocabulary": [
                            "bread", "cereals", "vegetables", "fruit", "meat", "drinks", "dairy", "fish",
                            "tomato", "potato", "orange", "banana", "apple", "chicken", "milk", "water", "fresh juice",
                        ],
                        "implicit_grammar": ["Plural nouns; Present continuous"],
                        "phonics_target": "/ə/ vs /ɜ:/ (banana / burger)",
                        "pronunciation_intonation": ["Simple sentences", "Questions"],
                        "guide_pages": "KS1 pp. 52, 69",
                    },
                    {
                        "id": "4ps-s4-2",
                        "number": 2,
                        "title": "Section 2: Health",
                        "reading_word_target": 35,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name body parts and common illnesses.",
                            "Give simple health advice using Do / Do not.",
                        ],
                        "key_vocabulary": [
                            "head", "shoulders", "knees", "toes", "legs", "arms",
                            "headache", "toothache", "flu", "stomachache",
                        ],
                        "implicit_grammar": ["Imperative: Do / do not..."],
                        "phonics_target": "/θ/ (health, toothache, mouth)",
                        "pronunciation_intonation": ["Simple sentences", "Imperatives (advice)"],
                        "guide_pages": "KS1 pp. 52, 70",
                    },
                ],
            },
            {
                "id": "4ps-seq-5",
                "number": 5,
                "title": "Animals",
                "guide_pages": "KS1 pp. 52, 71-72",
                "sections": [
                    {
                        "id": "4ps-s5-1",
                        "number": 1,
                        "title": "Section 1: Farm Animals",
                        "reading_word_target": 40,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name farm animals, their body parts, and their food.",
                            "Ask and answer questions about what farm animals eat.",
                        ],
                        "key_vocabulary": [
                            "cow", "sheep", "goat", "chicken", "chick", "horse", "duck", "donkey", "mouse",
                            "tail", "beak", "hair", "feather", "horns", "grass", "seeds", "grains", "insects",
                        ],
                        "implicit_grammar": ["Yes/No question: Do they eat...?"],
                        "phonics_target": "Phonics review (short vs long vowels & target consonants)",
                        "pronunciation_intonation": ["Simple sentences", "Yes/No questions"],
                        "guide_pages": "KS1 pp. 52, 71",
                    },
                    {
                        "id": "4ps-s5-2",
                        "number": 2,
                        "title": "Section 2: Zoo Animals",
                        "reading_word_target": 40,
                        "writing_word_target": 0,
                        "communicative_objectives": [
                            "Name zoo animals, their habitats, food, and characteristics.",
                            "Describe zoo animals using simple adjectives.",
                        ],
                        "key_vocabulary": [
                            "lion", "zebra", "elephant", "panda", "giraffe", "tiger", "snake", "deer",
                            "cage", "habitat", "meat", "grass", "fast", "tall", "big",
                        ],
                        "implicit_grammar": ["Simple descriptive sentences & questions"],
                        "phonics_target": "Phonics review across Year 4 target sounds",
                        "pronunciation_intonation": ["Simple sentences", "Descriptions"],
                        "guide_pages": "KS1 pp. 52, 72",
                    },
                ],
            },
        ],
    },
    "5PS": {
        "sequences": [
            {
                "id": "5ps-seq-1",
                "number": 1,
                "title": "Jobs, Occupations and Hobbies",
                "guide_pages": "KS3 pp. 27, 58-61, 70",
                "sections": [
                    {
                        "id": "5ps-s1-1",
                        "number": 1,
                        "title": "Section 1: Jobs and Occupations",
                        "reading_word_target": 20,
                        "writing_word_target": 10,
                        "communicative_objectives": [
                            "Name/identify common jobs and occupations.",
                            "Ask and answer questions about family members' and friends' jobs.",
                            "Name/identify common places of work.",
                        ],
                        "key_vocabulary": [
                            "farmer", "teacher", "doctor", "dentist", "musician", "gendarme", "manager", "surgeon",
                            "school", "hospital", "farm", "office", "post office", "private company",
                        ],
                        "implicit_grammar": [
                            "Present simple: to do, to be, to work (full & contracted forms)",
                            "Wh-questions: What's her/his/your father's job? Yes/No: Is s/he a doctor?",
                            "Articles: a, an; Prepositions: in, at; word order & SV agreement",
                        ],
                        "phonics_target": "/ʒ/ vs /dʒ/ (pleasure/television vs just/age/judge)",
                        "pronunciation_intonation": ["Simple sentences", "Wh-questions"],
                        "guide_pages": "KS3 pp. 27, 58-59, 80",
                    },
                    {
                        "id": "5ps-s1-2",
                        "number": 2,
                        "title": "Section 2: Hobbies",
                        "reading_word_target": 20,
                        "writing_word_target": 10,
                        "communicative_objectives": [
                            "Identify/name different hobbies and family members' favourite hobbies.",
                            "Ask and answer questions about favourite hobbies.",
                        ],
                        "key_vocabulary": [
                            "playing football/basketball/tennis", "riding a bike", "painting", "swimming",
                            "taking pictures", "playing chess", "creating collages", "days of the week", "weekend",
                        ],
                        "implicit_grammar": [
                            "Present simple: to like, to love, to enjoy, to prefer + stem + -ing",
                            "Wh-question: What's your favourite hobby? Yes/No: Do you like...?",
                            "Prepositions: in, on, at (in the park, at night, on Saturday)",
                        ],
                        "phonics_target": "/ŋ/ (playing, riding, swimming, sing, finger)",
                        "pronunciation_intonation": ["Simple sentences", "Wh- & Yes/No questions", "Exclamations: Fantastic!"],
                        "guide_pages": "KS3 pp. 27, 60-61, 81",
                    },
                ],
            },
            {
                "id": "5ps-seq-2",
                "number": 2,
                "title": "Hometown / City / Village: Amenities, Directions & Signs",
                "guide_pages": "KS3 pp. 27, 62-65, 70",
                "sections": [
                    {
                        "id": "5ps-s2-1",
                        "number": 1,
                        "title": "Section 1: Hometown / City / Village Amenities",
                        "reading_word_target": 30,
                        "writing_word_target": 15,
                        "communicative_objectives": [
                            "Name/identify different amenities in city/hometown/village.",
                            "Ask and answer questions about amenities and their location.",
                        ],
                        "key_vocabulary": [
                            "school", "hospital", "shop", "restaurant", "street", "park", "the butcher's",
                            "the baker's", "the grocer's", "post office", "petrol station", "mall", "florist's", "cafeteria", "bank",
                        ],
                        "implicit_grammar": [
                            "Present simple: to be, to have, to find; Is there/Are there...?; Where is...?",
                            "Possessive case ('s), Articles (a, an, the), Prepositions (in, in front of, between, next to, opposite)",
                        ],
                        "phonics_target": "/j/ (yes, young) vs /w/ (when, what, water)",
                        "pronunciation_intonation": ["Simple sentences", "Yes/No questions", "Exclamations: What a beautiful park!"],
                        "guide_pages": "KS3 pp. 27, 62-63, 82",
                    },
                    {
                        "id": "5ps-s2-2",
                        "number": 2,
                        "title": "Section 2: Directions and Signs",
                        "reading_word_target": 30,
                        "writing_word_target": 15,
                        "communicative_objectives": [
                            "Ask for and show the way to different amenities in city/hometown/village.",
                        ],
                        "key_vocabulary": [
                            "roads", "streets", "traffic lights", "sign(s)", "bridge", "corner", "subway",
                            "pedestrian crossing", "sidewalk", "to the right/left", "up/down the road",
                        ],
                        "implicit_grammar": [
                            "Imperative: go straight ahead, turn right/left, take the first/second turning, cross",
                            "Modal 'can' for polite requests: Excuse me, can you show me the way to...?",
                            "Ordinals (first, second...); Possessive 's",
                        ],
                        "phonics_target": "Revision of target consonant sounds (/j/, /w/, /ʒ/, /dʒ/, /ŋ/)",
                        "pronunciation_intonation": ["Instructions", "Polite requests"],
                        "guide_pages": "KS3 pp. 27, 64-65, 83",
                    },
                ],
            },
            {
                "id": "5ps-seq-3",
                "number": 3,
                "title": "Holidays and Travelling",
                "guide_pages": "KS3 pp. 27, 66-69, 71",
                "sections": [
                    {
                        "id": "5ps-s3-1",
                        "number": 1,
                        "title": "Section 1: Holidays",
                        "reading_word_target": 40,
                        "writing_word_target": 20,
                        "communicative_objectives": [
                            "Name common places/destinations for holidays.",
                            "Ask and answer questions about holiday destinations.",
                        ],
                        "key_vocabulary": [
                            "beach", "mountain", "seaside", "camping", "hotel", "forest", "park", "sandcastles",
                            "winter", "spring", "summer", "autumn",
                        ],
                        "implicit_grammar": [
                            "Present continuous: am/is/are + stem + -ing (full & contracted forms)",
                            "Wh-question: Where are you going for holidays? Yes/No: Are you going...?",
                        ],
                        "phonics_target": "Revision of target sounds",
                        "pronunciation_intonation": ["Simple sentences", "Questions", "Exclamations: Cool! Great!"],
                        "guide_pages": "KS3 pp. 27, 66-67, 84",
                    },
                    {
                        "id": "5ps-s3-2",
                        "number": 2,
                        "title": "Section 2: Travelling",
                        "reading_word_target": 40,
                        "writing_word_target": 20,
                        "communicative_objectives": [
                            "Name/identify different means of transportation.",
                            "Ask and answer questions about favourite ways of travelling.",
                        ],
                        "key_vocabulary": [
                            "car", "plane", "bike", "boat", "train", "metro", "bus",
                            "market", "souvenirs", "weather", "countryside",
                        ],
                        "implicit_grammar": [
                            "Present simple: to like/love/enjoy/prefer + travelling",
                            "Wh-question: How do you like travelling? Prepositions: by, on",
                        ],
                        "phonics_target": "Revision of target sounds",
                        "pronunciation_intonation": ["Simple sentences", "Questions", "Exclamations: Oh! Really!"],
                        "guide_pages": "KS3 pp. 27, 68-69, 85",
                    },
                ],
            },
        ],
    },
}

# ---------------------------------------------------------------------------
# 5. OFFICIAL SESSION BLUEPRINTS (60 MN FOR 3PS/4PS; 45 MN FOR 5PS)
# ---------------------------------------------------------------------------

SESSION_BLUEPRINTS: Dict[str, List[Dict[str, Any]]] = {
    "3PS": [
        {
            "id": "3ps-listen-repeat",
            "title": "Session 1: I Sing & Have Fun / I Listen & Repeat",
            "short_title": "I Sing & Listen/Repeat",
            "occurrence": "Session 1 of every Year 3 Section (60 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 20-23, 28-30, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: I Sing and Have Fun (Warmer)",
                    "procedure": (
                        "Display topic visuals/flashcards. Play or sing the section song twice so learners "
                        "notice rhythm and pitch, then sing together using gestures while the teacher circulates."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral Comprehension | Song audio, topic flashcards",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: I Listen and Repeat — Listening & Visuals (Install Resources)",
                    "procedure": (
                        "Introduce context strictly via flashcards, realia, and mimes (NO written text on board). "
                        "Model target words/chunks clearly and ask short oral comprehension questions."
                    ),
                    "interaction": "T-Ls / Ls-T",
                    "competency_materials": "Oral Comprehension | Flashcards, realia, puppets (NO written text)",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Drilling & Phonemic Awareness (Install Resources)",
                    "procedure": (
                        "Lead choral then individual repetition of target chunks. Run a lively oral echo game "
                        "to isolate, blend, and segment VC and CVC sounds orally."
                    ),
                    "interaction": "Whole class / Individual",
                    "competency_materials": "Oral Production | Puppets, picture flashcards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Quick formative check: each learner points to a visual or repeats one target chunk "
                        "and shows a smiley/confidence card with supportive teacher praise."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Picture flashcards, smiley cards",
                },
            ],
        },
        {
            "id": "3ps-read-discover",
            "title": "Session 2: I Read & Discover",
            "short_title": "I Read & Discover",
            "occurrence": "Session 2 of every Year 3 Section (60 mn)",
            "domains": ["Written Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 23-25, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: Warm-up / Phonemic Awareness (Warmer)",
                    "procedure": (
                        "Review target sounds through a rhythmic clapping chant or quick song warm-up; "
                        "diagnose recall from Session 1."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral / Phonemic Awareness | Sound flashcards, rhythm claps",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: Decoding — Segmentation, Blending & Chunking (Install Resources)",
                    "procedure": (
                        "Model left-to-right finger tracking under target words, focusing strictly on letter sounds "
                        "(not letter names) and vowels; guide learners to segment and blend (NO sight words)."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Written Comprehension | Letter-sound cards, pointer",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Present Meaning & 3-Sound Word Cards (Install Resources)",
                    "procedure": (
                        "Connect decoded words to meaning using pictures and miming. Pairs practice decoding "
                        "3-sound word cards with supportive teacher and peer feedback."
                    ),
                    "interaction": "T-Ls / Pair",
                    "competency_materials": "Written Comprehension | 3-sound word cards, picture cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Quick formative check: learners decode one 3-sound word card aloud and match it to its picture."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | 3-sound word cards, smiley cards",
                },
            ],
        },
        {
            "id": "3ps-read-write",
            "title": "Session 3: I Read & Write",
            "short_title": "I Read & Write",
            "occurrence": "Session 3 of every Year 3 Section (60 mn)",
            "domains": ["Written Comprehension", "Written Production"],
            "guide_pages": "KS1 pp. 17, 25-27, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: Warm-up / Rhythmic Pattern & Stroke Exercises (Warmer)",
                    "procedure": (
                        "Activate fine motor skills with air-tracing and left-to-right rhythmic stroke patterns "
                        "on slates; review target sound-letter matches."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Written Production | Slates, markers, stroke poster",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: Print Letter & Word Formation Modelling (Install Resources)",
                    "procedure": (
                        "Model PRINT/script handwriting ONLY by formation families (lowercase then UPPERCASE) on "
                        "lined board grids, highlighting sizing, spacing, and alignment (no cursive)."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Lined whiteboard, print letter family chart",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Guided & Independent Print Writing (Install Resources)",
                    "procedure": (
                        "Learners trace, copy, and write target print letters, words, and simple short sentences "
                        "applying capitalization and English punctuation (?, ., ,) — no free composition."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Written Production | Slates, copybooks, print guide strips",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Formative check: hold up slates showing one neatly aligned print word; peers show "
                        "smiley/thumbs-up feedback with encouraging teacher praise."
                    ),
                    "interaction": "Individual / Whole class",
                    "competency_materials": "Formative Assessment | Slates, smiley cards",
                },
            ],
        },
        {
            "id": "3ps-play-roles",
            "title": "Session 4: I Play Roles",
            "short_title": "I Play Roles",
            "occurrence": "Session 4 of every Year 3 Section (60 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 15-16, 27, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Energize learners with a quick section song/mime game activating key words and "
                        "communicative chunks from the section."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral Production | Flashcards, puppets",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: Dialogue Modelling & Pair/Group Preparation (Install Resources)",
                    "procedure": (
                        "Model a short authentic dialogue from the section using puppets/gestures. Organize pairs "
                        "or small groups to rehearse roles naturally without grammar lectures."
                    ),
                    "interaction": "T-Ls / Pair / Small Group",
                    "competency_materials": "Oral Production | Dialogue cue visuals, props, puppets",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Role-Play Performance & Supportive Feedback (Assessment)",
                    "procedure": (
                        "Pairs/groups act out the dialogue in front of the class; peers applaud and give "
                        "supportive thumbs-up feedback for clear speaking and polite turn-taking."
                    ),
                    "interaction": "Pair / Whole class",
                    "competency_materials": "Oral Production | Props, puppets, thumbs-up cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Ticket to leave: learners point to an emoji reflecting how confident they feel and "
                        "exchange a farewell chunk with the teacher."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Emoji Exit Ticket chart",
                },
            ],
        },
    ],
    "4PS": [
        {
            "id": "4ps-listen-repeat",
            "title": "Session 1: I Sing & Have Fun / I Listen & Repeat",
            "short_title": "I Sing & Listen/Repeat",
            "occurrence": "Session 1 of every Year 4 Section (60 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 50, 54, 20-23, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: I Sing and Have Fun (Warmer)",
                    "procedure": (
                        "Introduce the topic song with visuals; learners listen to rhythm and pitch, then sing "
                        "together with TPR actions while teacher circulates."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral Comprehension | Song audio, flashcards",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: I Listen and Repeat — Listening & Visuals (Install Resources)",
                    "procedure": (
                        "Present new expressions/chunks using pictures, realia, and mimes without written text. "
                        "Ask short oral comprehension questions to check understanding."
                    ),
                    "interaction": "T-Ls / Ls-T",
                    "competency_materials": "Oral Comprehension | Visual flashcards, realia (NO written text)",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Drilling & Phonemic Awareness (Install Resources)",
                    "procedure": (
                        "Conduct choral then individual drilling of formulaic chunks, plus oral sound isolation "
                        "and blending through lively classroom echo practice."
                    ),
                    "interaction": "Whole class / Individual",
                    "competency_materials": "Oral Production | Picture flashcards, puppets",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Formative check: learners answer one short oral prompt from a picture flashcard and show "
                        "a smiley/confidence card."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket prompt, stickers",
                },
            ],
        },
        {
            "id": "4ps-read-discover",
            "title": "Session 2: I Read & Discover",
            "short_title": "I Read & Discover",
            "occurrence": "Session 2 of every Year 4 Section (60 mn)",
            "domains": ["Written Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 51, 54, 23-25, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: Warm-up / Phonemic Awareness (Warmer)",
                    "procedure": (
                        "Activate target Year 4 vowels/consonants with rhythm clapping and quick oral diagnostic check."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Written Comprehension | Phonics sound cards",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: Decoding & Short Text Discovery (Install Resources)",
                    "procedure": (
                        "Guide learners to decode a short level-appropriate text (~30-40 words) via segmentation, "
                        "blending, and chunking (NO sight-word drills)."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Written Comprehension | Short reading poster (~30-40 words)",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Meaning Check & Word/Sentence Cards (Install Resources)",
                    "procedure": (
                        "Confirm meaning via visuals/miming; pairs match sentence strips to pictures with "
                        "supportive teacher and peer feedback for accurate decoding."
                    ),
                    "interaction": "T-Ls / Pair",
                    "competency_materials": "Written Comprehension | Sentence strips, visual cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Ticket to leave: decode one target phrase from the reading text and show emoji self-check."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Word cards, emoji cards",
                },
            ],
        },
        {
            "id": "4ps-read-enjoy",
            "title": "Session 3: I Read & Enjoy",
            "short_title": "I Read & Enjoy",
            "occurrence": "Session 3 of every Year 4 Section (60 mn)",
            "domains": ["Written Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 55-56, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 10,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Quick flashcard flash-and-say energizer reviewing section vocabulary and phonics."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral / Written Comprehension | Topic flashcards",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 2: Game Setup & Rule Demonstration (Install Resources)",
                    "procedure": (
                        "Introduce the structured reading game (e.g., Board Race, Word Jumble Race, Pictionary). "
                        "Explain rules clearly and demonstrate one full round with volunteers."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Comprehension | Game cards, board markers",
                },
                {
                    "minutes": 30,
                    "stage": "Stage 3: Structured Inclusive Reading Games & Review (Install Resources / Practice)",
                    "procedure": (
                        "Run inclusive team reading games engaging EVERY learner in reading, spelling, and "
                        "pronunciation with immediate supportive teacher feedback."
                    ),
                    "interaction": "Group / Whole class",
                    "competency_materials": "Written Comprehension | Word cards, flashcards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Ticket to leave: each learner reads one word/phrase from the game and places a star "
                        "on their favourite activity."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket star board",
                },
            ],
        },
        {
            "id": "4ps-read-write",
            "title": "Session 4: I Read & Write",
            "short_title": "I Read & Write",
            "occurrence": "Session 4 of every Year 4 Section (60 mn)",
            "domains": ["Written Comprehension", "Written Production"],
            "guide_pages": "KS1 pp. 51, 56-57, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 10,
                    "stage": "Stage 1: Warm-up / Cursive Handwriting Habit Modelling (Warmer)",
                    "procedure": (
                        "Warm up writing posture and model connected/joined (cursive) letter joins, sizing, "
                        "spacing, and tall/short/descender alignment on board lines."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Lined whiteboard, cursive chart",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 2: Session 2 Text Review (Install Resources)",
                    "procedure": (
                        "Refer back to the Session 2 ('I Read & Discover') short text; learners read it aloud "
                        "and identify key words needed for writing."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Written Comprehension | Session 2 text poster",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 3: Topic-Related Form Introduction (Install Resources)",
                    "procedure": (
                        "Display a topic-related form (e.g., ID card, family tree, facility card, health form) "
                        "and check learners' understanding of each form field orally."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Model form poster, sample cards",
                },
                {
                    "minutes": 25,
                    "stage": "Stage 4: Form Completion in Connected/Joined (Cursive) Handwriting (Assessment)",
                    "procedure": (
                        "Learners select appropriate words/expressions from the section to complete the form "
                        "using connected/joined (cursive) handwriting (NOT free essay writing) while teacher monitors."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Written Production | Printed/slate forms, copybooks",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Ticket to leave: learners present one neatly joined word from their completed form "
                        "and earn a Handwriting Star."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket, stickers",
                },
            ],
        },
        {
            "id": "4ps-play-roles",
            "title": "Session 5: I Play Roles",
            "short_title": "I Play Roles",
            "occurrence": "Session 5 of every Year 4 Section (60 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS1 pp. 50, 57, 27, 78",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 15,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Lively oral warm-up song or quick charades activating section chunks and expressions."
                    ),
                    "interaction": "T-Ls / Whole class",
                    "competency_materials": "Oral Production | Flashcards, props",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 2: Dialogue Modelling & Preparation (Install Resources)",
                    "procedure": (
                        "Model a short communicative dialogue from the section's listened/read material; guide "
                        "pairs/small groups in rehearsing expressions and gestures."
                    ),
                    "interaction": "T-Ls / Pair / Small Group",
                    "competency_materials": "Oral Production | Role-play cue cards, props",
                },
                {
                    "minutes": 20,
                    "stage": "Stage 3: Role-Play Performance & Supportive Feedback (Assessment)",
                    "procedure": (
                        "Pairs/groups act out the dialogue authentically; peers express appreciation with "
                        "thumbs-up cards and supportive applause."
                    ),
                    "interaction": "Pair / Whole class",
                    "competency_materials": "Oral Production | Props, puppets, thumbs-up cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Ticket to leave: learners share one expression they enjoyed using and pick an emoji card."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Emoji Exit Ticket cards",
                },
            ],
        },
    ],
    "5PS": [
        {
            "id": "5ps-get-ready",
            "title": "I Get Ready",
            "short_title": "I Get Ready",
            "occurrence": "Beginning of Sequence (Section 1, Session 1 — 45 mn)",
            "domains": ["Oral Comprehension", "Written Comprehension", "Written Production"],
            "guide_pages": "KS3 pp. 29-30, 52, 70-79",
            "requires_exit_ticket": False,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Objective Sharing & Motivation (Warmer)",
                    "procedure": (
                        "Share the sequence discovery goal in a welcoming tone and activate learners' prior "
                        "representations using sequence visuals."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "All Domains | Sequence visuals, portfolio folders",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 2: Listening Initial Task (Diagnostic)",
                    "procedure": (
                        "Introduce listening context, read the short initial listening script aloud, and guide "
                        "learners through picture-matching / overall-idea tasks on portfolio sheets."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Oral Comprehension | Listening script, worksheets",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 3: Reading Initial Tasks (Diagnostic)",
                    "procedure": (
                        "Learners read the short text silently (familiarization) then aloud (decoding check), "
                        "then complete one overall-idea task and one detail-finding task."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Written Comprehension | Initial reading text, portfolio sheets",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 4: Form-to-Paragraph Task & Portfolio Storage (Diagnostic)",
                    "procedure": (
                        "Learners read a form/chart and write a short corresponding message, then store answer "
                        "sheets safely in personal portfolios for 'I Check My Progress'."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Written Production | Form prompt, personal portfolios",
                },
            ],
        },
        {
            "id": "5ps-listen-interact",
            "title": "I Listen and Interact",
            "short_title": "I Listen & Interact",
            "occurrence": "Section 1 Session 2 / Section 2 Session 1 (45 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS3 pp. 31-33, 53, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Run a lively phonemic awareness game (blending, rhyming, adding/deleting sounds) "
                        "and display visual aids to activate key vocabulary."
                    ),
                    "interaction": "T-Ls / Ls-Ls",
                    "competency_materials": "Oral Comprehension | Flashcards, realia",
                },
                {
                    "minutes": 7,
                    "stage": "Stage 2: Anticipation / Prediction (Pre-listening)",
                    "procedure": (
                        "Display topic pictures and ask simple descriptive questions; learners make an initial "
                        "guess individually then share via Think-Pair-Share (TPS)."
                    ),
                    "interaction": "T-Ls / Pair (TPS)",
                    "competency_materials": "Oral Production | Topic pictures, TPS cue",
                },
                {
                    "minutes": 8,
                    "stage": "Stage 3: Checking Initial Guesses (While-listening)",
                    "procedure": (
                        "Read/play the listening script clearly so learners check their initial guesses via "
                        "self-assessment and whole-class confirmation."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Oral Comprehension | Audio / teacher script",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 4: Listening for Overall Idea (While-listening)",
                    "procedure": (
                        "Set ONE unambiguous task (Yes/No, True/False, or 3-option MCQ). Allow multiple listenings "
                        "(listening once is never enough), use mimes/gestures, and encourage self-correction."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Oral Comprehension | Audio/script, board task",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 5: Follow-up / Real-life Assessment (Post-listening)",
                    "procedure": (
                        "Personalize content to learners' real lives through pair role-plays or info-gap "
                        "exchanges with supportive teacher feedback."
                    ),
                    "interaction": "Pair / Group",
                    "competency_materials": "Oral Production | Role-play prompts, cue cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 6: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket ('Ticket to leave'): learners share one thing they learned, enjoyed, "
                        "and found challenging."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket slips/cards",
                },
            ],
        },
        {
            "id": "5ps-listen-discover",
            "title": "I Listen and Discover",
            "short_title": "I Listen & Discover",
            "occurrence": "Section 1 Session 3 / Section 2 Session 2 (45 mn)",
            "domains": ["Oral Comprehension", "Oral Production"],
            "guide_pages": "KS3 pp. 33-34, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Lively phonemic awareness game sounding topical words (segmenting, blending, syllable division)."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Oral Production | Word/sound cards",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 2: Presentation / Discovery (Install Resources)",
                    "procedure": (
                        "Review the listening passage from 'I Listen and Interact'; ask oral leading questions "
                        "so learners notice target word order and patterns IMPLICITLY (no grammar terminology)."
                    ),
                    "interaction": "T-Ls / Ls-T",
                    "competency_materials": "Oral Comprehension | Listening script, flashcards",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 3: Mechanical Practice — Controlled & Guided (Install Resources)",
                    "procedure": (
                        "Phase 1 Controlled: varied drilling using fingers for word boundaries and hand gestures "
                        "for intonation with immediate accuracy feedback. Phase 2 Guided: substitution drills in pairs."
                    ),
                    "interaction": "T-Ls / Pair",
                    "competency_materials": "Oral Production | Visual prompts, puppets, finger/hand cues",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 4: Communicative Practice / Assessment (Assessment)",
                    "procedure": (
                        "Personalized real-life pair role-plays using the target structure creatively with "
                        "immediate supportive teacher feedback."
                    ),
                    "interaction": "Pair / Group",
                    "competency_materials": "Oral Production | Cue cards, visuals",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners demonstrate one target oral question/answer and reflect on learning."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket cards",
                },
            ],
        },
        {
            "id": "5ps-read-understand",
            "title": "I Read and Understand",
            "short_title": "I Read & Understand",
            "occurrence": "Section 1 Session 4 / Section 2 Session 3 (45 mn)",
            "domains": ["Written Comprehension", "Oral Production"],
            "guide_pages": "KS3 pp. 35-37, 53, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Quick vocabulary/phonics game activating prior knowledge and target consonant/vowel sounds."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Comprehension | Phonics cards, flashcards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 2: Anticipation / Picture Guessing (Pre-reading)",
                    "procedure": (
                        "Show topic visuals; encourage learners to describe what they see and share initial "
                        "guesses about the text topic with peers."
                    ),
                    "interaction": "T-Ls / Ls-Ls",
                    "competency_materials": "Oral Production | Topic illustrations",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 3: Checking Initial Guesses (While-reading)",
                    "procedure": (
                        "Learners read the short text silently (~20-40 words) to verify their initial guesses, "
                        "followed by whole-class cross-checking."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Written Comprehension | Short reading text (~20-40w)",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 4: Reading — Decoding/Chunking & Comprehension (While-reading)",
                    "procedure": (
                        "Phase 1 Decoding: teacher models aloud while learners follow silently, then individual "
                        "aloud reading in meaningful chunks (never rushing speed). Phase 2 Comprehension: ONE "
                        "overall-idea task + ONE detail-finding task (form/chart), checking HOW learners found answers."
                    ),
                    "interaction": "T-Ls / Individual / Pair",
                    "competency_materials": "Written Comprehension | Text sheet, comprehension grid",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 5: Follow-up / Real-life Assessment (Post-reading)",
                    "procedure": (
                        "Pair/group oral exchange connecting the text topic to learners' own lives with "
                        "positive peer encouragement and verbal praise."
                    ),
                    "interaction": "Pair / Group",
                    "competency_materials": "Oral Production | Real-life prompt cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 6: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners note what helped them locate an answer and rate confidence."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket cards",
                },
            ],
        },
        {
            "id": "5ps-read-discover",
            "title": "I Read and Discover",
            "short_title": "I Read & Discover",
            "occurrence": "Section 1 Session 5 / Section 2 Session 4 (45 mn)",
            "domains": ["Written Comprehension", "Oral Production"],
            "guide_pages": "KS3 pp. 38-40, 44, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Lively fun game sounding topical words containing the section's target phonics."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Phonics / Written Comp. | Topical word cards",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 2: Presentation / Discovery (Install Resources)",
                    "procedure": (
                        "Briefly review the 'I Read and Understand' text; use leading questions and question cards "
                        "(who/what/where/when) so learners notice word boundaries, word order, subject-action word matching, "
                        "and punctuation IMPLICITLY (no grammar labels)."
                    ),
                    "interaction": "T-Ls / Ls-T",
                    "competency_materials": "Written Comprehension | Reading text, question cards",
                },
                {
                    "minutes": 15,
                    "stage": "Stage 3: Mechanical Practice — Controlled & Guided (Install Resources)",
                    "procedure": (
                        "Phase 1 Controlled: picture-prompt drilling for form. Phase 2 Guided: substitution, "
                        "gap-fill, and sentence anagram tasks in pairs/groups."
                    ),
                    "interaction": "Individual / Pair / Group",
                    "competency_materials": "Written / Oral Practice | Anagram cards, gap-fill board",
                },
                {
                    "minutes": 10,
                    "stage": "Stage 4: Communicative Practice / Assessment (Assessment)",
                    "procedure": (
                        "Personalized tasks (sentence completion, role-play, info-gap) with immediate feedback "
                        "to prevent fossilization."
                    ),
                    "interaction": "Pair / Group",
                    "competency_materials": "Oral / Written Practice | Info-gap cards, prompt sheets",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners unscramble or complete one short sentence on their slate."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Slates, Exit Ticket",
                },
            ],
        },
        {
            "id": "5ps-learn-enjoy",
            "title": "I Learn and Enjoy",
            "short_title": "I Learn & Enjoy",
            "occurrence": "Section 1 Session 6 / Section 2 Session 5 (45 mn)",
            "domains": ["Oral Production", "Written Comprehension", "Written Production"],
            "guide_pages": "KS3 pp. 40-48, 53, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 10,
                    "stage": "Stage 1: Warm-up / Lacuna Activation (Warmer)",
                    "procedure": (
                        "Energetic starter game activating prior vocabulary/phonics and diagnosing observed "
                        "learning gaps (lacunas)."
                    ),
                    "interaction": "T-Ls / Group",
                    "competency_materials": "All Domains | Flashcards, slates",
                },
                {
                    "minutes": 30,
                    "stage": "Stage 2: Graded Reinforcement Games (Install Resources / Practice)",
                    "procedure": (
                        "Run a graded sequence (easy to challenging) of section-aligned classroom games: "
                        "Got it!, Snap!, Dictation Race, Slap the Board, Sentence Anagram, and Sound/Rhyme "
                        "challenges focusing on British English spelling with immediate supportive feedback."
                    ),
                    "interaction": "Pair / Group / Team",
                    "competency_materials": "All Domains | Game cards, board markers, slates",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 3: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners write one newly mastered British-English word and choose a "
                        "smiley reflecting their progress."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Slates, Exit Ticket chart",
                },
            ],
        },
        {
            "id": "5ps-learn-to-write",
            "title": "I Learn to Write",
            "short_title": "I Learn to Write",
            "occurrence": "Section 1 Session 7 / Section 2 Session 6 (45 mn)",
            "domains": ["Written Comprehension", "Written Production"],
            "guide_pages": "KS3 pp. 18-19, 49-50, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Quick punctuation and capitalization Slap-the-Board game reminding learners of "
                        "writing mechanics."
                    ),
                    "interaction": "T-Ls / Team",
                    "competency_materials": "Written Production | Mechanics cards, board",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 2: Pre-write (Install Resources)",
                    "procedure": (
                        "Present a completed model form alongside its corresponding short message (~10/15/20 words) "
                        "and clarify the cooperative group task."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Model form & message poster",
                },
                {
                    "minutes": 22,
                    "stage": "Stage 3: Write — Modelling, Cooperative Drafting & Editing (Install Resources)",
                    "procedure": (
                        "Phase 1 Modelling for Imitation: use a second form, elicit note-to-sentence answers "
                        "orally, and check capitalization/punctuation/word order. Phase 2 Drafting: pair Q&A "
                        "then small-group drafting (writing for reinforcement) with gradual fading and linking. "
                        "Phase 3 Reviewing & Editing: group proofreading of mechanics."
                    ),
                    "interaction": "T-Ls / Pair / Small Group",
                    "competency_materials": "Written Production | Cue forms, group draft sheets",
                },
                {
                    "minutes": 8,
                    "stage": "Stage 4: Post-write — Publishing & Gallery Walk (Assessment)",
                    "procedure": (
                        "Small groups post their messages for a classroom Gallery Walk and read them aloud to peers "
                        "with supportive peer feedback."
                    ),
                    "interaction": "Group / Whole class",
                    "competency_materials": "Written & Oral Prod. | Display wall, smiley cards",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners record one mechanics rule they checked and any area needing help."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket slips",
                },
            ],
        },
        {
            "id": "5ps-write",
            "title": "I Write",
            "short_title": "I Write",
            "occurrence": "Section 1 Session 8 / Section 2 Session 7 (45 mn)",
            "domains": ["Written Production"],
            "guide_pages": "KS3 pp. 18-19, 51-52, 87",
            "requires_exit_ticket": True,
            "stages": [
                {
                    "minutes": 5,
                    "stage": "Stage 1: Warm-up (Warmer)",
                    "procedure": (
                        "Quick spot-the-mistake mechanics game motivating learners on capitalization, "
                        "full stops, and word order."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Sentence strips, board",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 2: Pre-write (Diagnostic)",
                    "procedure": (
                        "Present the individual form prompt, check comprehension of every form field, and "
                        "interactively recall the steps practiced in 'I Learn to Write'."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Written Production | Individual form prompt",
                },
                {
                    "minutes": 22,
                    "stage": "Stage 3: Write — Individual Drafting, Proofreading & Editing (Assessment)",
                    "procedure": (
                        "1) Individual drafting transforming form notes into a short message (~10/15/20 words) "
                        "while teacher monitors and collects anonymous error samples. 2) Silent self-proofreading. "
                        "3) Whole-class peer assessment on board sample sentences. 4) Final individual editing."
                    ),
                    "interaction": "Individual / T-Ls / Whole class",
                    "competency_materials": "Written Production | Copybooks, board error samples",
                },
                {
                    "minutes": 8,
                    "stage": "Stage 4: Post-write — Presentation & Peer Appreciation (Assessment)",
                    "procedure": (
                        "Selected learners read their final message aloud; peers show appreciation via "
                        "smiley/thumbs-up/traffic cards and earn stickers."
                    ),
                    "interaction": "Individual / Whole class",
                    "competency_materials": "Written & Oral Prod. | Smiley/traffic cards, stickers",
                },
                {
                    "minutes": 5,
                    "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                    "procedure": (
                        "Exit Ticket: learners verbalize what they wrote, HOW they checked it, and what they enjoyed."
                    ),
                    "interaction": "Individual / T-Ls",
                    "competency_materials": "Formative Assessment | Exit Ticket cards",
                },
            ],
        },
        {
            "id": "5ps-check-progress",
            "title": "I Check My Progress",
            "short_title": "I Check My Progress",
            "occurrence": "End of Sequence (Section 2, Session 8 — 45 mn)",
            "domains": ["Oral Comprehension", "Written Comprehension", "Written Production"],
            "guide_pages": "KS3 pp. 28-29, 52, 70-71",
            "requires_exit_ticket": False,
            "stages": [
                {
                    "minutes": 12,
                    "stage": "Stage 1: Portfolio Retrieval & Listening Evaluation (Assessment)",
                    "procedure": (
                        "Learners retrieve their 'I Get Ready' answer sheets from personal portfolios; "
                        "teacher reads the listening script and administers the same listening tasks."
                    ),
                    "interaction": "T-Ls / Individual",
                    "competency_materials": "Oral Comprehension | Portfolio sheets, listening script",
                },
                {
                    "minutes": 13,
                    "stage": "Stage 2: Reading Evaluation (Assessment)",
                    "procedure": (
                        "Learners read the sequence evaluation text silently then aloud and complete the "
                        "overall-idea and detail-finding comprehension tasks."
                    ),
                    "interaction": "Individual",
                    "competency_materials": "Written Comprehension | Portfolio evaluation sheets",
                },
                {
                    "minutes": 13,
                    "stage": "Stage 3: Written Production Evaluation (Assessment)",
                    "procedure": (
                        "Learners read the form/chart and write the corresponding short message (~10/15/20 words) "
                        "demonstrating writing-mechanics progress."
                    ),
                    "interaction": "Individual",
                    "competency_materials": "Written Production | Portfolio evaluation sheets",
                },
                {
                    "minutes": 7,
                    "stage": "Stage 4: Sample Collection & Pause Remediation Prep (Assessment)",
                    "procedure": (
                        "Teacher collects portfolio sheets, selects samples across fast/average/slow learners, "
                        "and categorizes gaps for the upcoming 2-hour Pause remediation; praise effort with stickers."
                    ),
                    "interaction": "T-Ls",
                    "competency_materials": "Summative/Diagnostic | Learner portfolios, Pause checklist",
                },
            ],
        },
    ],
}

# ---------------------------------------------------------------------------
# 6. ACCESSOR HELPERS
# ---------------------------------------------------------------------------


def normalize_grade(grade: str) -> str:
    cleaned = (grade or "").strip().upper()
    aliases = {
        "3PS": "3PS",
        "YEAR 3": "3PS",
        "YEAR-3": "3PS",
        "3AP": "3PS",
        "4PS": "4PS",
        "YEAR 4": "4PS",
        "YEAR-4": "4PS",
        "4AP": "4PS",
        "5PS": "5PS",
        "YEAR 5": "5PS",
        "YEAR-5": "5PS",
        "5AP": "5PS",
    }
    if cleaned not in aliases:
        raise ValueError(f"Unsupported grade level: {grade!r}. Expected 3PS, 4PS, or 5PS.")
    return aliases[cleaned]


def get_grade_meta(grade: str) -> Dict[str, Any]:
    return copy.deepcopy(GRADE_META[normalize_grade(grade)])


def get_sequences(grade: str) -> List[Dict[str, Any]]:
    g = normalize_grade(grade)
    return copy.deepcopy(CURRICULUM_TREE[g]["sequences"])


def get_sequence_by_id(grade: str, sequence_id: str) -> Dict[str, Any]:
    for seq in get_sequences(grade):
        if seq["id"] == sequence_id or str(seq["number"]) == str(sequence_id):
            return seq
    raise ValueError(f"Sequence {sequence_id!r} not found for grade {grade!r}.")


def get_sections(grade: str, sequence_id: str) -> List[Dict[str, Any]]:
    seq = get_sequence_by_id(grade, sequence_id)
    return copy.deepcopy(seq["sections"])


def get_section_by_id(grade: str, sequence_id: str, section_id: str) -> Dict[str, Any]:
    for sec in get_sections(grade, sequence_id):
        if sec["id"] == section_id or str(sec["number"]) == str(section_id):
            return sec
    raise ValueError(
        f"Section {section_id!r} not found in sequence {sequence_id!r} for grade {grade!r}."
    )


def get_sessions(grade: str) -> List[Dict[str, Any]]:
    g = normalize_grade(grade)
    return copy.deepcopy(SESSION_BLUEPRINTS[g])


def get_session_blueprint(grade: str, session_id: str) -> Dict[str, Any]:
    for bp in get_sessions(grade):
        if bp["id"] == session_id or bp["title"].lower() == session_id.strip().lower():
            return bp
    raise ValueError(f"Session blueprint {session_id!r} not found for grade {grade!r}.")


# ---------------------------------------------------------------------------
# 7. SANITIZATION & PROMPT BUILDERS
# ---------------------------------------------------------------------------


def sanitize_non_monetary_gamification(text: str) -> str:
    """Replace any monetary reward references with child-safe classroom rewards."""
    result = text or ""
    for pattern, replacement in FORBIDDEN_MONETARY_REPLACEMENTS:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def scrub_learner_meta_terms(text: str) -> str:
    """Remove prohibited learner-facing didactic meta-terms (skim/scan/gist/prediction)."""
    result = text or ""
    for pattern, replacement in META_TERM_REPLACEMENTS:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def ensure_objective_formula(objective: str, fallback_action: str) -> str:
    """Ensure objective follows 'By the end of the session, learners will be able to ...'."""
    cleaned = (objective or "").strip()
    if not cleaned:
        return f"{OBJECTIVE_FORMULA_PREFIX} {fallback_action}"
    if cleaned.lower().startswith(OBJECTIVE_FORMULA_PREFIX.lower()):
        return OBJECTIVE_FORMULA_PREFIX + cleaned[len(OBJECTIVE_FORMULA_PREFIX):]
    cleaned_body = re.sub(
        r"^(?:learners\s+will\s+be\s+able\s+to|students\s+will\s+be\s+able\s+to|pupils\s+will\s+be\s+able\s+to|by\s+the\s+end\s+of\s+the\s+lesson,?\s*learners\s+will\s+be\s+able\s+to)\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    if not cleaned_body:
        cleaned_body = fallback_action or "participate actively in session tasks."
    if cleaned_body and cleaned_body[0].isupper() and not cleaned_body.startswith(("I ",)):
        cleaned_body = cleaned_body[0].lower() + cleaned_body[1:]
    return f"{OBJECTIVE_FORMULA_PREFIX} {cleaned_body}"


def _coerce_text_field(val: Any) -> str:
    """Safely convert string, list, or dict LLM outputs into clean newline-delimited text."""
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, list):
        parts: List[str] = []
        for item in val:
            coerced = _coerce_text_field(item)
            if coerced:
                parts.append(coerced)
        return "\n".join(parts)
    if isinstance(val, dict):
        parts = [_coerce_text_field(v) for v in val.values()]
        return "\n".join(p for p in parts if p)
    return str(val).strip()


def _parse_minutes(time_value: Any, default_minutes: int) -> int:
    if isinstance(time_value, int) and time_value > 0:
        return time_value
    if isinstance(time_value, str):
        m = re.search(r"(\d+)", time_value)
        if m:
            val = int(m.group(1))
            if val > 0:
                return val
    return default_minutes


_CONCRETE_MATERIAL_PREFIXES: Tuple[str, ...] = (
    "Song / Chant:",
    "Listening Script:",
    "Reading Text:",
    "Question Cards:",
    "Card 1",
    "Card 2",
    "Card 3",
    "Model Form:",
    "Practice Form:",
    "Form #2:",
    "Form #3:",
    "Word Bank:",
    "Model Message:",
    "Task 1",
    "Task 2",
    "Jumbled Words:",
    "Board Samples:",
    "Pause Rubric:",
    "Game Rules:",
    "Answer Key:",
    "Sample Prompt Material",
    "Target Lexis & Chunks:",
)


_ACTIVITY_HEADER_RE = re.compile(r"^(?:[•\-]\s*)?Activity\s+(\d+)\b", re.IGNORECASE)


def get_didactic_stage_activity_spec(stage_spec: Dict[str, Any]) -> Tuple[int, int, str]:
    """
    Derive the authentic Algerian Didactic Guide activity count range (min, max, note)
    for a given stage based on its official duration, stage type, and Guide procedure.
    Prevents padding short/single-task stages to a rigid 3-activity template.
    """
    mins = int(stage_spec.get("minutes", 10) or 10)
    st_low = str(stage_spec.get("stage", "")).lower()
    proc_low = str(stage_spec.get("procedure", "")).lower()

    if "exit ticket" in st_low or mins <= 5:
        return (1, 1, "1 concise 5-minute activity matching the Didactic Guide step (never pad to 2-3)")

    if (
        "listening for overall idea" in st_low
        or "set one unambiguous task" in proc_low
        or "checking initial guesses" in st_low
        or "anticipation" in st_low
    ):
        return (1, 1, "1 focused Didactic Guide task (multiple passes or Think-Pair-Share as prescribed)")

    if all(tok in proc_low for tok in ("1)", "2)", "3)", "4)")):
        return (3, 4, "3-4 sequential Didactic Guide steps (Drafting -> Self-Proofreading -> Peer Check -> Final Editing)")

    if (
        ("phase 1" in proc_low and "phase 2" in proc_low and "phase 3" in proc_low)
        or ("one overall-idea task" in proc_low and "one detail-finding task" in proc_low)
        or "graded sequence" in proc_low
    ):
        return (3, 3, "3 sequential Didactic Guide phases/tasks as prescribed")

    if "phase 1" in proc_low and "phase 2" in proc_low:
        return (2, 2, "2 Didactic Guide phases (Phase 1 Controlled -> Phase 2 Guided)")

    if mins <= 12:
        return (1, 2, "1-2 focused activities matching this 8-12 mn Didactic Guide stage")

    return (2, 3, "2-3 progressive activities paced to this 15-30 mn Didactic Guide stage")


def _trim_excess_activities(proc_text: str, max_activities: int) -> str:
    """Trim padded 'Activity N' blocks beyond `max_activities` while keeping concrete materials."""
    if max_activities <= 0 or not proc_text:
        return proc_text
    kept: List[str] = []
    activity_count = 0
    dropping = False
    for raw_line in proc_text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        if _ACTIVITY_HEADER_RE.match(stripped):
            activity_count += 1
            if activity_count > max_activities:
                dropping = True
                continue
            dropping = False
            kept.append(stripped)
            continue
        if dropping:
            # Preserve standalone concrete material lines if they appear after trimmed activities
            if any(stripped.lower().startswith(p.lower()) for p in _CONCRETE_MATERIAL_PREFIXES):
                kept.append(stripped)
            continue
        kept.append(stripped)
    return "\n".join(kept) if kept else proc_text


def _is_stub_stage_procedure(proc: str) -> bool:
    """Detect generic 1-sentence fallback stubs from older MCP Worker versions."""
    low = (proc or "").strip().lower()
    if not low:
        return True
    if low.startswith("guide learners through "):
        return True
    if len(low) < 70 and "activity 1" not in low and "t:" not in low:
        return True
    return False


def _has_rich_classroom_content(text: str) -> bool:
    """Return True if an LLM stage already contains concrete scripts, tasks, quotes & dialogue."""
    cleaned = (text or "").strip()
    if len(cleaned) < 200:
        return False
    low = cleaned.lower()
    has_quotes = ('"' in cleaned) or ("'" in cleaned)
    has_concrete_interaction = any(
        marker in low
        for marker in ("t:", "ls:", "amine:", "lina:", "yacine:", "meriem:", "answer key", "1)", "card 1")
    )
    return has_quotes and has_concrete_interaction


def _enrich_stage_procedure(
    proc_clean: str,
    bp_proc: str,
    mins: int,
    is_warmer: bool = False,
    max_activities: Optional[int] = None,
) -> str:
    """
    Ensure LLM-generated stage procedures match the Didactic Guide activity budget,
    contain concrete classroom materials (scripts, reading texts, question cards,
    forms, tasks, answer keys, and T:/Ls: micro-interactions), and keep short stages realistic.
    """
    if _is_stub_stage_procedure(proc_clean):
        return bp_proc
    low = proc_clean.lower()
    if is_warmer and mins <= 5 and "scavenger hunt" in low:
        return bp_proc

    if max_activities is not None and max_activities > 0:
        proc_clean = _trim_excess_activities(proc_clean, max_activities)
        low = proc_clean.lower()

    # Do not append duplicate fallback scripts when the LLM already wrote rich verbatim material
    if _has_rich_classroom_content(proc_clean):
        return proc_clean

    missing_lines: List[str] = []
    for bp_line in bp_proc.splitlines():
        stripped = bp_line.strip()
        if not stripped:
            continue
        for prefix in _CONCRETE_MATERIAL_PREFIXES:
            if stripped.lower().startswith(prefix.lower()):
                check_token = prefix.lower()
                if check_token not in low:
                    missing_lines.append(stripped)
                break

    has_dialogue = ("t:" in low and "ls:" in low) or ('t: "' in low)
    if not has_dialogue:
        for bp_line in bp_proc.splitlines():
            stripped = bp_line.strip()
            if (stripped.startswith("T:") or stripped.startswith("Ls:") or 'T: "' in stripped) and stripped not in missing_lines:
                missing_lines.append(stripped)

    if not missing_lines:
        return proc_clean
    return proc_clean.rstrip() + "\n" + "\n".join(missing_lines)


def _reconcile_stage_timings(
    stages: List[Dict[str, Any]],
    blueprint_stages: List[Dict[str, Any]],
    target_total: int = 45,
    guide_stages: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Ensure stage minutes are positive integers that sum strictly to target_total minutes."""
    if not stages:
        stages = copy.deepcopy(blueprint_stages)

    minutes_list: List[int] = []
    for idx, st in enumerate(stages):
        fallback_min = (
            blueprint_stages[idx]["minutes"]
            if idx < len(blueprint_stages)
            else 5
        )
        raw_min = st.get("minutes", st.get("time", fallback_min))
        minutes_list.append(_parse_minutes(raw_min, fallback_min))

    current_total = sum(minutes_list)
    if current_total != target_total:
        if len(stages) == len(blueprint_stages):
            minutes_list = [bp["minutes"] for bp in blueprint_stages]
        elif current_total > 0:
            scaled = [max(1, round(m * target_total / current_total)) for m in minutes_list]
            diff = target_total - sum(scaled)
            # Adjust largest stage to hit exact target_total minutes
            max_idx = max(range(len(scaled)), key=lambda i: scaled[i])
            scaled[max_idx] = max(1, scaled[max_idx] + diff)
            minutes_list = scaled
        else:
            minutes_list = [target_total // len(stages)] * len(stages)
            minutes_list[0] += target_total - sum(minutes_list)

    normalized: List[Dict[str, Any]] = []
    aligned_guide = bool(guide_stages and len(stages) == len(guide_stages))
    for idx, st in enumerate(stages):
        mins = minutes_list[idx]
        bp_st = blueprint_stages[idx] if idx < len(blueprint_stages) else blueprint_stages[-1]
        stage_name = _coerce_text_field(st.get("stage")) or bp_st["stage"]
        raw_proc = st.get("procedure") if st.get("procedure") is not None else st.get("procedure_tasks")
        proc_raw = _coerce_text_field(raw_proc) or bp_st["procedure"]
        guide_st = (
            {**guide_stages[idx], "minutes": mins}
            if aligned_guide and guide_stages is not None
            else {"stage": stage_name, "minutes": mins, "procedure": proc_raw}
        )
        _, max_acts, _ = get_didactic_stage_activity_spec(guide_st)
        proc_clean = sanitize_non_monetary_gamification(scrub_learner_meta_terms(proc_raw))
        is_warmer = idx == 0 or "warm" in stage_name.lower() or "warmer" in stage_name.lower()
        proc_enriched = _enrich_stage_procedure(
            proc_clean,
            bp_st["procedure"],
            mins=mins,
            is_warmer=is_warmer,
            max_activities=max_acts,
        )
        interaction = _coerce_text_field(st.get("interaction")) or bp_st["interaction"]
        comp_raw = _coerce_text_field(st.get("competency_materials"))
        bp_comp = bp_st["competency_materials"]
        is_generic_comp = (
            not comp_raw
            or " | " not in comp_raw
            or comp_raw.lower() == "flashcards, realia, whiteboard, slates"
            or (
                "no written text" in bp_comp.lower()
                and any(w in comp_raw.lower() for w in ("slate", "whiteboard", "copybook"))
            )
        )
        comp_mat = sanitize_non_monetary_gamification(bp_comp if is_generic_comp else comp_raw)
        normalized.append(
            {
                "minutes": mins,
                "time": f"{mins} mn",
                "stage": stage_name,
                "procedure": proc_enriched,
                "interaction": interaction,
                "competency_materials": comp_mat,
            }
        )
    return normalized


def _oral_phonics_only(phonics_target: str, strip_spelling: bool = True) -> str:
    """Strip handwriting-only clauses (Print/Cursive) and optional grapheme spelling notation."""
    raw = (phonics_target or "").strip()
    if not raw:
        return "Target section sounds (oral isolation, blending & pronunciation)"
    oral_parts = [
        part.strip()
        for part in raw.split(";")
        if part.strip()
        and not re.search(r"\b(?:print|cursive|connected|joined|uppercase|lowercase|handwriting|capitalize)\b", part, re.IGNORECASE)
    ]
    if oral_parts:
        joined = "; ".join(oral_parts)
        if strip_spelling:
            joined = re.sub(r"\s+spelt\s+'[^']+'", "", joined, flags=re.IGNORECASE)
            joined = re.sub(r"\s{2,}", " ", joined).strip()
        return joined
    letters_match = re.search(r":\s*([a-zA-Z,\s]+)", raw)
    if letters_match:
        letters = ", ".join(ch.strip().lower() for ch in letters_match.group(1).split(",") if ch.strip())
        return f"Oral target sounds ({letters}) — listen, isolate & blend orally (NO writing)"
    return "Target section sounds — listen, isolate & blend orally (NO writing)"


SECTION_CONTENT_PACKS: Dict[str, Dict[str, Any]] = {
    # ==================== 3PS (12 Sections) ====================
    "3ps-s1-1": {
        "cards": ["father", "mother", "brother", "sister", "grandfather", "grandmother"],
        "chant": '"Hello, father! Hello, mother! / Hello, sister! Hello, brother! / Grandfather, grandmother, come and play! / I love my family every day!"',
        "dialogue": 'Amine: "Hello, Lina! Who is this?" | Lina: "This is my father, Karim, and this is my mother, Nadia." | Amine: "Who is this boy?" | Lina: "He is my brother, Sami!"',
        "drills": [
            'Card 1 (father): T: "Who is this?" -> Ls: "This is my father!"',
            'Card 2 (mother): T: "Who is this?" -> Ls: "This is my mother!"',
            'Card 3 (sister): T: "Is this your sister?" -> Ls: "Yes, she is my sister!"',
        ],
        "reading": "Hello! I am Amine. This is my family. This is my father and my mother. Sami is my brother. Meriem is my sister. I love my grandfather and grandmother!",
        "chunks": ["This is my father.", "This is my mother.", "I love my family."],
    },
    "3ps-s1-2": {
        "cards": ["friend", "hello", "goodbye", "six", "seven", "ten"],
        "chant": '"Hello, hello! What is your name? / I am Amine — let\'s play a game! / One, two, three, four, five, six, seven, / Eight, nine, ten — goodbye, my friend!"',
        "dialogue": 'Amine: "Hello! What is your name?" | Lina: "Hi! My name is Lina. I am eight. I live in Algiers." | Amine: "Nice to meet you, Lina! I speak Arabic and English." | Lina: "Goodbye, Amine!"',
        "drills": [
            'Card 1 (Greeting): T: "Hello! What is your name?" -> Ls: "Hi! My name is Amine."',
            'Card 2 (Age — 8): T: "How old are you?" -> Ls: "I am eight."',
            'Card 3 (Home — Oran): T: "Where do you live?" -> Ls: "I live in Oran."',
        ],
        "reading": "Hello! My name is Lina. I am eight. I live in Algiers. I speak Arabic and English. Amine is my friend. He is nine. Goodbye, friends!",
        "chunks": ["Hello! I am Lina.", "I am eight.", "I live in Algiers."],
    },
    "3ps-s2-1": {
        "cards": ["bag", "book", "pencil", "pen", "chair", "table"],
        "chant": '"Point to the bag, point to the book! / Open your pencil case and look! / Red pen, blue chair, yellow crayon too, / Classroom objects — green and blue!"',
        "dialogue": 'Amine: "Hello, Lina! What is this?" | Lina: "It is a blue pencil." | Amine: "Where is my red book?" | Lina: "It is on the table, next to your bag!"',
        "drills": [
            'Card 1 (blue pencil): T: "What is this?" -> Ls: "It is a blue pencil!"',
            'Card 2 (red book): T: "What colour is the book?" -> Ls: "It is red!"',
            'Card 3 (bag on chair): T: "Where is the bag?" -> Ls: "It is on the chair!"',
        ],
        "reading": "Hello! I am Amine. This is my school bag. I have a red book, a blue pen, and a yellow pencil. My green eraser is on the table!",
        "chunks": ["It is a blue pen.", "My book is red.", "The bag is on the chair."],
    },
    "3ps-s2-2": {
        "cards": ["Arabic", "English", "maths", "science", "music", "art"],
        "chant": '"Sunday, Monday, Tuesday, Wednesday, / Thursday, Friday, Saturday! / Arabic, English, maths, and science, / School is fun! Hip, hip, hooray!"',
        "dialogue": 'Amine: "Hello, Lina! When do we have Arabic?" | Lina: "On Sunday! And we have English on Monday." | Amine: "Great! When do we have maths?" | Lina: "On Tuesday! I like Arabic, English, and maths!"',
        "drills": [
            'Card 1 (Arabic + Sunday): T: "When do we have Arabic?" -> Ls: "On Sunday!"',
            'Card 2 (English + Monday): T: "When do we have English?" -> Ls: "On Monday!"',
            'Card 3 (maths + Tuesday): T: "When do we have maths?" -> Ls: "On Tuesday!"',
        ],
        "reading": "Hello! I am Amine. I love my school subjects. I have Arabic on Sunday and English on Monday. On Tuesday, I have maths and science. On Thursday, I have art!",
        "chunks": ["I have Arabic on Sunday.", "We have English on Monday.", "I like maths and art."],
    },
    "3ps-s3-1": {
        "cards": ["house", "bedroom", "kitchen", "living room", "dining room", "bathroom"],
        "chant": '"Welcome to my house! Come inside and see! / Bedroom, kitchen, living room with me! / Dining room and bathroom, tidy, clean, and bright, / My sweet home is lovely day and night!"',
        "dialogue": 'Amine: "Welcome to my house, Lina!" | Lina: "Wow! How many rooms are there?" | Amine: "There are two bedrooms, a kitchen, and a big living room." | Lina: "Your house is very nice!"',
        "drills": [
            'Card 1 (bedroom): T: "What room is this?" -> Ls: "It is a bedroom!"',
            'Card 2 (kitchen): T: "Is this the kitchen?" -> Ls: "Yes, it is the kitchen!"',
            'Card 3 (living room): T: "Show me the living room!" -> Ls: "Here is the living room!"',
        ],
        "reading": "Hello! I am Lina. I live in a nice house. There are two bedrooms, a kitchen, a living room, a dining room, and a bathroom. I love my home!",
        "chunks": ["This is my house.", "It is the kitchen.", "I love my bedroom."],
    },
    "3ps-s3-2": {
        "cards": ["bedroom", "kitchen", "living room", "bathroom", "next to", "opposite"],
        "chant": '"Where is mother? In the kitchen! / Where is father? In the living room! / Next to the bedroom, opposite the hall, / We can find each room in our home for all!"',
        "dialogue": 'Amine: "Hi, Lina! Where is your mother?" | Lina: "She is in the kitchen." | Amine: "And where is your bedroom?" | Lina: "My bedroom is next to the bathroom and opposite the living room!"',
        "drills": [
            'Card 1 (mother in kitchen): T: "Where is mother?" -> Ls: "She is in the kitchen!"',
            'Card 2 (bedroom next to bathroom): T: "Where is the bedroom?" -> Ls: "Next to the bathroom!"',
            'Card 3 (living room opposite kitchen): T: "Where is the living room?" -> Ls: "Opposite the kitchen!"',
        ],
        "reading": "Hello! I am Amine. Today my family is at home. Mother is in the kitchen. Father is in the living room. My bedroom is next to the bathroom!",
        "chunks": ["Mother is in the kitchen.", "My bedroom is next to it.", "Father is in the living room."],
    },
    "3ps-s4-1": {
        "cards": ["ball", "bike", "car", "doll", "kite", "robot"],
        "chant": '"Bounce the ball and ride the bike! / Fly the kite up in the sky! / Doll and robot, train and car, / Playing with our toys is fun by far!"',
        "dialogue": 'Amine: "Look at my toy box, Lina!" | Lina: "Wow! Have you got a robot?" | Amine: "Yes, I have got a robot and a red car!" | Lina: "I have got a doll and a blue ball!"',
        "drills": [
            'Card 1 (ball): T: "What toy is this?" -> Ls: "It is a ball!"',
            'Card 2 (robot): T: "Have you got a robot?" -> Ls: "Yes, I have!"',
            'Card 3 (kite): T: "Is this a kite?" -> Ls: "Yes, it is a kite!"',
        ],
        "reading": "Hello! I am Amine. Look at my toys! I have a ball, a bike, a car, and a robot. My sister Lina has a doll and a big kite!",
        "chunks": ["It is a red ball.", "I have a robot.", "Lina has a doll."],
    },
    "3ps-s4-2": {
        "cards": ["ball", "doll", "kite", "bike", "red", "blue"],
        "chant": '"What is your favourite toy today? / My red bike! Come out and play! / Blue kite flying, yellow ball, / Favourite toys are best of all!"',
        "dialogue": 'Amine: "Hi, Lina! What is your favourite toy?" | Lina: "My favourite toy is my pink doll. What about you?" | Amine: "My favourite toy is my red bike!" | Lina: "It is cool!"',
        "drills": [
            'Card 1 (red bike): T: "What is your favourite toy?" -> Ls: "My red bike!"',
            'Card 2 (blue kite): T: "What colour is your kite?" -> Ls: "It is blue!"',
            'Card 3 (pink doll): T: "Is the doll your favourite toy?" -> Ls: "Yes, it is!"',
        ],
        "reading": "Hello! I am Lina. I have many toys at home. My favourite toy is my pink doll. My brother Amine loves his red bike and his blue kite!",
        "chunks": ["My favourite toy is a bike.", "My kite is blue.", "I like my red ball."],
    },
    "3ps-s5-1": {
        "cards": ["cat", "dog", "canary", "chick", "lamb", "goldfish"],
        "chant": '"Cat says meow and dog says woof! / Chick says cheep beneath the roof! / Yellow canary, goldfish bright, / Pets make every home delight!"',
        "dialogue": 'Amine: "Hi, Lina! Have you got a pet?" | Lina: "Yes, I have a small cat. Its name is Mimi." | Amine: "Have you got a goldfish too?" | Lina: "No, I have a yellow canary!"',
        "drills": [
            'Card 1 (cat): T: "Have you got a pet?" -> Ls: "Yes, I have a cat!"',
            'Card 2 (dog): T: "What pet is this?" -> Ls: "It is a dog!"',
            'Card 3 (goldfish): T: "Is this a goldfish?" -> Ls: "Yes, it is a goldfish!"',
        ],
        "reading": "Hello! I am Amine. I love pets! I have a cute cat. Its name is Mimi. My friend Lina has a yellow canary and a small orange goldfish.",
        "chunks": ["I have a cat.", "Its name is Mimi.", "Lina has a goldfish."],
    },
    "3ps-s5-2": {
        "cards": ["tail", "bill", "feather", "fin", "long", "small"],
        "chant": '"Long tail wagging, small black nose! / Soft white feathers, tiny toes! / Orange fin and little bill, / Describe your pet — it\'s quite a thrill!"',
        "dialogue": 'Amine: "Look at my cat, Lina! It has a long tail and soft hair." | Lina: "My canary has yellow feathers and a small bill!" | Amine: "And what about your goldfish?" | Lina: "It has a short orange fin!"',
        "drills": [
            'Card 1 (long tail): T: "What has the cat got?" -> Ls: "It has a long tail!"',
            'Card 2 (small bill): T: "Has the canary got a small bill?" -> Ls: "Yes, it has!"',
            'Card 3 (short fin): T: "Has the goldfish got a fin?" -> Ls: "Yes, a short fin!"',
        ],
        "reading": "Hello! This is my pet canary, Coco. It is small and yellow. It has soft feathers and a short bill. My cat Mimi has white hair and a long tail!",
        "chunks": ["My cat has a long tail.", "It has a small bill.", "The fish has a short fin."],
    },
    "3ps-s6-1": {
        "cards": ["birthday", "party", "invitation", "guests", "cake", "Saturday"],
        "chant": '"Happy birthday! Come and play! / You are invited on Saturday! / Red balloons and friends so sweet, / Birthday party — what a treat!"',
        "dialogue": 'Amine: "Hello, Lina! You are invited to my birthday party!" | Lina: "Thank you, Amine! When is your party?" | Amine: "On Saturday at three o\'clock!" | Lina: "Great! I am happy to come!"',
        "drills": [
            'Card 1 (Invitation): T: "You are invited to my party!" -> Ls: "Thank you! When is it?"',
            'Card 2 (Saturday): T: "When is the birthday party?" -> Ls: "On Saturday!"',
            'Card 3 (Guests): T: "Who comes to the party?" -> Ls: "My friends and guests!"',
        ],
        "reading": "Dear Lina, you are invited to my birthday party on Saturday! All our friends are guests. There are red and blue balloons. Please come and have fun! Amine.",
        "chunks": ["You are invited to my party.", "The party is on Saturday.", "Thank you, Amine!"],
    },
    "3ps-s6-2": {
        "cards": ["cake", "candles", "juice", "sweets", "eyes", "mouth"],
        "chant": '"Touch your eyes, your nose, your ears! / Smile with your mouth and give three cheers! / Candles, cake, and juice so sweet, / Happy birthday — let us eat!"',
        "dialogue": 'Amine: "Happy birthday, Lina! Look at the big cake and eight candles!" | Lina: "Thank you! Have some juice and sweets!" | Amine: "Look at my funny face: big eyes and red cheeks!" | Lina: "I am so happy!"',
        "drills": [
            'Card 1 (cake & candles): T: "What is on the table?" -> Ls: "A cake and candles!"',
            'Card 2 (eyes & nose): T: "Touch your eyes and nose!" -> Ls: "Here are my eyes and nose!"',
            'Card 3 (happy): T: "How do you feel today?" -> Ls: "I am happy and excited!"',
        ],
        "reading": "Today is Lina's birthday celebration! On the table, there is a big cake, eight candles, juice, and sweets. We paint funny eyes, noses, and cheeks. Everyone is happy!",
        "chunks": ["There is a big cake.", "Touch your eyes and nose.", "I am very happy!"],
    },
    # ==================== 4PS (10 Sections) ====================
    "4ps-s1-1": {
        "cards": ["uncle", "aunt", "cousin", "teacher", "doctor", "farmer"],
        "chant": '"Meet my uncle, meet my aunt! / Meet my cousin — yes, you can! / Teacher, doctor, farmer too, / Extended family, kind and true!"',
        "dialogue": 'Meriem: "Hello, Yacine! Who is that man in the photo?" | Yacine: "He is my uncle, Omar. He is thirty and he is a doctor." | Meriem: "And who is she?" | Yacine: "She is my aunt, Amina. She is a teacher in Oran."',
        "drills": [
            'Card 1 (uncle — doctor): T: "What is your uncle\'s job?" -> Ls: "He is a doctor!"',
            'Card 2 (aunt — teacher): T: "Who is she?" -> Ls: "She is my aunt. She is a teacher!"',
            'Card 3 (cousin — 12): T: "How old is your cousin?" -> Ls: "He is twelve!"',
        ],
        "reading": "Hello! My name is Yacine. I have a big family in Oran. My uncle Omar is thirty; he is a doctor. My aunt Amina is a teacher. My cousin Karim is twelve.",
        "chunks": ["My uncle is a doctor.", "My aunt is a teacher.", "My cousin lives in Oran."],
        "form1": "[ Name: Yacine | Relative: Uncle Omar | Age: 30 | Job: doctor ]",
        "form2": "[ Name: Meriem | Relative: Aunt Amina | Age: 28 | Job: teacher ]",
    },
    "4ps-s1-2": {
        "cards": ["Algeria", "Algerian", "English", "Arabic", "French", "friend"],
        "chant": '"From Algeria to the world so wide, / Friends and e-pals side by side! / Arabic, English, French we say, / Count to thirty every day!"',
        "dialogue": 'Meriem: "Hi, Yacine! Who is your new e-pal?" | Yacine: "His name is Jack. He is ten and he is British." | Meriem: "Where does he live?" | Yacine: "He lives in London and he speaks English!"',
        "drills": [
            'Card 1 (Algeria / Algerian): T: "What is your nationality?" -> Ls: "I am Algerian!"',
            'Card 2 (London / English): T: "What language does Jack speak?" -> Ls: "He speaks English!"',
            'Card 3 (Age — 10): T: "How old is your friend?" -> Ls: "He is ten!"',
        ],
        "reading": "Hello! My name is Meriem. I am nine and I am Algerian. I live in Algiers and I speak Arabic and English. My e-pal Jack is British. He lives in London.",
        "chunks": ["I am Algerian.", "I live in Algiers.", "My friend speaks English."],
        "form1": "[ Name: Meriem | Age: 9 | Nationality: Algerian | Language: Arabic, English ]",
        "form2": "[ Name: Jack | Age: 10 | Nationality: British | Language: English ]",
    },
    "4ps-s2-1": {
        "cards": ["classroom", "library", "canteen", "schoolyard", "staffroom", "trees"],
        "chant": '"Welcome to our lovely school! / Big classrooms and a library cool! / Clean canteen and schoolyard bright, / Green trees waving in the light!"',
        "dialogue": 'Meriem: "Hello, Yacine! Tell me about your school!" | Yacine: "My school is big and clean. There are twelve classrooms and a quiet library." | Meriem: "Is there a canteen?" | Yacine: "Yes, there is a nice canteen and a big schoolyard with green trees!"',
        "drills": [
            'Card 1 (library): T: "Is there a library in your school?" -> Ls: "Yes, there is a quiet library!"',
            'Card 2 (canteen): T: "What is the canteen like?" -> Ls: "It is clean and nice!"',
            'Card 3 (schoolyard): T: "What is in the schoolyard?" -> Ls: "There are green trees!"',
        ],
        "reading": "Hello! My name is Lina. My school in Blida is big and clean. There are twelve classrooms, a library, a canteen, and a staffroom. In the schoolyard, there are green trees and flowers.",
        "chunks": ["There is a quiet library.", "The canteen is clean.", "There are trees in the schoolyard."],
        "form1": "[ School: El-Amel Primary | Facility 1: library | Facility 2: canteen | Description: big and clean ]",
        "form2": "[ School: En-Najah Primary | Facility 1: classroom | Facility 2: schoolyard | Description: nice with trees ]",
    },
    "4ps-s2-2": {
        "cards": ["library", "canteen", "staffroom", "on the left", "on the right", "opposite"],
        "chant": '"On the left, the library door! / On the right, the classroom floor! / Opposite the green schoolyard, / Finding places is not hard!"',
        "dialogue": 'Meriem: "Excuse me, Yacine! Where is the library?" | Yacine: "It is on the left, next to the staffroom." | Meriem: "And where is the canteen?" | Yacine: "The canteen is on the right, opposite the schoolyard!"',
        "drills": [
            'Card 1 (library — on the left): T: "Where is the library?" -> Ls: "It is on the left!"',
            'Card 2 (canteen — opposite schoolyard): T: "Where is the canteen?" -> Ls: "Opposite the schoolyard!"',
            'Card 3 (staffroom — next to library): T: "Where is the staffroom?" -> Ls: "Next to the library!"',
        ],
        "reading": "Welcome to our school map! The library is on the left, next to the staffroom. Our classroom is in front of the schoolyard. The clean canteen is on the right, opposite the classrooms.",
        "chunks": ["The library is on the left.", "The canteen is on the right.", "It is opposite the schoolyard."],
        "form1": "[ School Map: Lina's School | Library: on the left | Canteen: on the right | Staffroom: next to library ]",
        "form2": "[ School Map: Amine's School | Classroom: in front of yard | Canteen: opposite classroom | Library: next to staffroom ]",
    },
    "4ps-s3-1": {
        "cards": ["football", "swimming", "drawing", "summer", "winter", "weekend"],
        "chant": '"Fun time, fun time on the weekend! / Playing sports with every friend! / Swimming in summer, drawing at home, / Happy and excited wherever we roam!"',
        "dialogue": 'Meriem: "Hi, Yacine! What is your favourite fun-time activity?" | Yacine: "I love playing football outdoors at the weekend!" | Meriem: "Do you like swimming in summer?" | Yacine: "Yes, I am very happy when I swim in summer!"',
        "drills": [
            'Card 1 (football): T: "What sport do you like?" -> Ls: "I like playing football!"',
            'Card 2 (swimming / summer): T: "When do you go swimming?" -> Ls: "In summer!"',
            'Card 3 (weekend): T: "How do you feel at the weekend?" -> Ls: "I feel happy and excited!"',
        ],
        "reading": "Hello! I am Yacine. At the weekend, I love outdoor fun-time activities with my friends. In summer, I enjoy swimming at the beach. In spring and autumn, I play team football in the park. I always feel happy!",
        "chunks": ["I love playing football.", "I enjoy swimming in summer.", "We play at the weekend."],
        "form1": "[ Name: Yacine | Activity: football | Season: spring | Feeling: happy ]",
        "form2": "[ Name: Meriem | Activity: swimming | Season: summer | Feeling: excited ]",
    },
    "4ps-s3-2": {
        "cards": ["board games", "card games", "cord skipping", "hide and seek", "chess", "tag"],
        "chant": '"Hide and seek around the tree! / Cord skipping — jump with me! / Board games, card games on the floor, / Playing together makes us laugh more!"',
        "dialogue": 'Meriem: "Hi, Yacine! Let\'s play a game in the schoolyard!" | Yacine: "Great idea! What is your favourite game?" | Meriem: "I love cord skipping and hide and seek. What about you?" | Yacine: "I prefer board games and card games with my cousins!"',
        "drills": [
            'Card 1 (hide and seek): T: "What is your favourite game?" -> Ls: "My favourite game is hide and seek!"',
            'Card 2 (cord skipping): T: "Do you like cord skipping?" -> Ls: "Yes, I love cord skipping!"',
            'Card 3 (board games): T: "Where do you play board games?" -> Ls: "At home with my family!"',
        ],
        "reading": "Hello! I am Meriem. During break time in the schoolyard, my friends and I play fun games. I love cord skipping and hide and seek. At home, my brother Yacine prefers playing board games and card games with our cousins.",
        "chunks": ["I love hide and seek.", "She likes cord skipping.", "We play board games."],
        "form1": "[ Name: Meriem | Outdoor Game: hide and seek | Indoor Game: board games | Partner: friends ]",
        "form2": "[ Name: Yacine | Outdoor Game: cord skipping | Indoor Game: card games | Partner: cousins ]",
    },
    "4ps-s4-1": {
        "cards": ["bread", "apple", "banana", "tomato", "milk", "water"],
        "chant": '"Apples, bananas, fresh and sweet! / Vegetables and fish to eat! / Drink clean water, milk each day, / Healthy food keeps us strong at play!"',
        "dialogue": 'Meriem: "Hi, Yacine! What is in your healthy lunchbox?" | Yacine: "I have bread, chicken, a red apple, and fresh water." | Meriem: "Do you like vegetables?" | Yacine: "Yes! I eat tomatoes and potatoes, and I drink milk every morning!"',
        "drills": [
            'Card 1 (apple): T: "Do you eat healthy fruit?" -> Ls: "Yes, I eat an apple!"',
            'Card 2 (milk / water): T: "What healthy drink do you like?" -> Ls: "I drink milk and water!"',
            'Card 3 (vegetables): T: "Is tomato a healthy vegetable?" -> Ls: "Yes, it is healthy!"',
        ],
        "reading": "Hello! I am Lina. Every day I eat healthy food to stay strong. For breakfast, I have bread, cereals, and a glass of milk. For lunch, I eat fish, vegetables, an orange, and a banana. I always drink fresh water.",
        "chunks": ["I eat healthy fruit.", "I drink fresh water.", "Apples and bananas are healthy."],
        "form1": "[ Name: Lina | Breakfast: bread and milk | Fruit: apple, banana | Drink: water ]",
        "form2": "[ Name: Amine | Breakfast: cereals and milk | Fruit: orange | Drink: fresh juice ]",
    },
    "4ps-s4-2": {
        "cards": ["head", "shoulders", "knees", "toes", "toothache", "flu"],
        "chant": '"Head, shoulders, knees, and toes! / Wash your hands and wipe your nose! / Brush your teeth and eat good food, / Stay healthy, strong, and in a great mood!"',
        "dialogue": 'Meriem: "What is the matter, Yacine? You look tired." | Yacine: "I have a bad toothache!" | Meriem: "Oh no! Brush your teeth every day and do not eat too many sweets." | Yacine: "Thank you! I will visit the dentist today."',
        "drills": [
            'Card 1 (toothache): T: "What is the matter?" -> Ls: "I have a toothache!"',
            'Card 2 (Advice — brush teeth): T: "Give health advice!" -> Ls: "Brush your teeth! Do not eat many sweets!"',
            'Card 3 (flu): T: "He has the flu. What advice?" -> Ls: "Drink warm water and rest!"',
        ],
        "reading": "Hello! I am Yacine. Yesterday my friend Amine had a stomachache and a headache. The doctor gave him simple health advice: Wash your hands before meals, eat healthy fruit, drink clean water, and do not eat junk food!",
        "chunks": ["I have a toothache.", "Wash your hands.", "Do not eat junk food."],
        "form1": "[ Name: Amine | Health Problem: toothache | Do: brush your teeth | Do Not: eat too many sweets ]",
        "form2": "[ Name: Lina | Health Problem: flu | Do: drink warm water | Do Not: go out in the cold ]",
    },
    "4ps-s5-1": {
        "cards": ["cow", "sheep", "goat", "chicken", "horse", "duck"],
        "chant": '"On the farm, what do we see? / Cow and sheep and goat with me! / Horse and duck and little chick, / Eating grass and grains so quick!"',
        "dialogue": 'Meriem: "Welcome to my grandfather\'s farm, Yacine!" | Yacine: "Look at the big cow and the white sheep! What does the cow eat?" | Meriem: "The cow eats green grass. It has horns and a long tail." | Yacine: "And the chickens eat seeds and grains!"',
        "drills": [
            'Card 1 (cow / grass): T: "What does the cow eat?" -> Ls: "The cow eats grass!"',
            'Card 2 (chicken / grains): T: "What does the chicken eat?" -> Ls: "It eats seeds and grains!"',
            'Card 3 (duck / beak): T: "What has the duck got?" -> Ls: "It has feathers and a beak!"',
        ],
        "reading": "Hello! I am Yacine. Today I visit my uncle's farm in the countryside. On the farm, there is a big cow, a white sheep, a goat, a fast horse, and many chickens. The cow and sheep eat green grass, while the chickens and ducks eat seeds and grains.",
        "chunks": ["The cow eats grass.", "Chickens eat seeds and grains.", "The goat has two horns."],
        "form1": "[ Farm Animal: Cow | Body Parts: horns, long tail | Food: grass | Place: farm ]",
        "form2": "[ Farm Animal: Chicken | Body Parts: feathers, beak | Food: seeds and grains | Place: farm ]",
    },
    "4ps-s5-2": {
        "cards": ["lion", "giraffe", "elephant", "zebra", "panda", "tiger"],
        "chant": '"At the zoo, come take a look! / Just like pictures in a book! / Tall giraffe and lion strong, / Elephant trunk so big and long!"',
        "dialogue": 'Meriem: "Look at the zoo animals, Yacine! That giraffe is so tall!" | Yacine: "Yes, it eats green leaves and grass. Look at the lion over there!" | Meriem: "The lion is big and fast. What does it eat?" | Yacine: "It eats meat, and the cute panda eats bamboo!"',
        "drills": [
            'Card 1 (giraffe — tall): T: "Describe the giraffe!" -> Ls: "The giraffe is very tall!"',
            'Card 2 (lion — meat): T: "What does the lion eat?" -> Ls: "The lion eats meat!"',
            'Card 3 (elephant — big): T: "Describe the elephant!" -> Ls: "The elephant is big and strong!"',
        ],
        "reading": "Hello! Last Saturday, my class visited the Ben Aknoun Zoo in Algiers. We saw a big lion, a fast tiger, a striped zebra, a tall giraffe, and a huge elephant. Lions and tigers eat meat, while giraffes, zebras, and elephants eat grass and leaves.",
        "chunks": ["The giraffe is tall.", "The lion eats meat.", "The elephant is very big."],
        "form1": "[ Zoo Animal: Lion | Feature: big and fast | Food: meat | Habitat: savannah / zoo ]",
        "form2": "[ Zoo Animal: Giraffe | Feature: very tall | Food: grass and leaves | Habitat: savannah / zoo ]",
    },
    # ==================== 5PS (6 Sections) ====================
    "5ps-s1-1": {
        "cards": ["farmer", "teacher", "doctor", "dentist", "hospital", "school"],
        "dialogue": 'Amine: "Hi, Meriem! What is your father\'s job?" | Meriem: "He is a doctor. He works in a hospital." | Amine: "Nice! And what about your mother?" | Meriem: "She is a teacher. She works at a primary school!"',
        "drills": [
            'Card 1 (doctor / hospital): T: "Where does a doctor work?" -> Ls: "A doctor works in a hospital!"',
            'Card 2 (teacher / school): T: "What is her job?" -> Ls: "She is a teacher at a school!"',
            'Card 3 (farmer / farm): T: "Where does a farmer work?" -> Ls: "A farmer works on a farm!"',
        ],
        "reading": "Hello! I am Yacine. My father is a doctor in a hospital. My mother is a teacher at school.",
        "chunks": ["My father is a doctor.", "He works in a hospital.", "My mother is a teacher."],
        "form1": "[ Name: Amine | Relative: Father | Job: doctor | Workplace: hospital ]",
        "form2": "[ Name: Lina | Relative: Mother | Job: teacher | Workplace: school ]",
        "form3": "[ Name: Yacine | Relative: Uncle | Job: farmer | Workplace: farm ]",
        "model_message": "My father is a doctor. He works in a hospital.",
        "tf_items": "1) Meriem's father is a doctor. (T/F)  2) He works on a farm. (T/F)  3) Meriem's mother is a teacher. (T/F)",
        "tf_key": "1) True  2) False (he works in a hospital)  3) True",
        "detail_key": "Name: Yacine; Father: doctor (hospital); Mother: teacher (school)",
    },
    "5ps-s1-2": {
        "cards": ["playing football", "riding a bike", "painting", "swimming", "playing chess", "taking pictures"],
        "dialogue": 'Amine: "Hi, Meriem! What is your favourite hobby?" | Meriem: "I love painting and swimming on Saturday! What about you?" | Amine: "I enjoy playing football in the park and riding a bike." | Meriem: "Do you like playing chess?" | Amine: "Yes, I do!"',
        "drills": [
            'Card 1 (painting): T: "What is your favourite hobby?" -> Ls: "I love painting!"',
            'Card 2 (playing football): T: "Do you enjoy playing football?" -> Ls: "Yes, I enjoy playing football!"',
            'Card 3 (riding a bike): T: "When do you ride a bike?" -> Ls: "On Saturday in the park!"',
        ],
        "reading": "Hello! I am Yacine. I love playing football on Saturday. My sister Lina enjoys painting and swimming at the weekend.",
        "chunks": ["I love playing football.", "Lina enjoys painting.", "We swim at the weekend."],
        "form1": "[ Name: Amine | Favourite Hobby: playing football | Second Hobby: riding a bike | Day: Saturday ]",
        "form2": "[ Name: Lina | Favourite Hobby: painting | Second Hobby: swimming | Day: Friday ]",
        "form3": "[ Name: Yacine | Favourite Hobby: playing chess | Second Hobby: taking pictures | Day: weekend ]",
        "model_message": "I am Amine. I love playing football on Saturday.",
        "tf_items": "1) Meriem loves painting and swimming. (T/F)  2) Amine dislikes playing football. (T/F)  3) Amine likes playing chess. (T/F)",
        "tf_key": "1) True  2) False (he enjoys playing football)  3) True",
        "detail_key": "Name: Yacine & Lina; Hobbies: playing football, painting, swimming",
    },
    "5ps-s2-1": {
        "cards": ["hospital", "school", "park", "post office", "the baker's", "restaurant"],
        "dialogue": 'Amine: "Hi, Meriem! Tell me about your hometown." | Meriem: "In my town, there is a big park and a modern hospital." | Amine: "Where is the post office?" | Meriem: "It is opposite the baker\'s and next to our school!"',
        "drills": [
            'Card 1 (post office / opposite baker\'s): T: "Where is the post office?" -> Ls: "It is opposite the baker\'s!"',
            'Card 2 (park / big): T: "Is there a park in your town?" -> Ls: "Yes, there is a big park!"',
            'Card 3 (hospital / next to school): T: "Where is the hospital?" -> Ls: "It is next to the school!"',
        ],
        "reading": "Hello! I live in Blida. In my hometown, there is a big park, a hospital, a post office, and a nice restaurant. My school is next to the baker's.",
        "chunks": ["There is a big park.", "The post office is opposite the baker's.", "My school is next to the hospital."],
        "form1": "[ Name: Amine | Town: Blida | Amenity 1: big park | Location: next to the hospital ]",
        "form2": "[ Name: Meriem | Town: Oran | Amenity 1: post office | Location: opposite the baker's ]",
        "form3": "[ Name: Yacine | Town: Setif | Amenity 1: restaurant | Location: near the school ]",
        "model_message": "Hello! I live in Blida. There is a big park next to the hospital.",
        "tf_items": "1) There is a big park in Meriem's town. (T/F)  2) There is no hospital. (T/F)  3) The post office is next to the school. (T/F)",
        "tf_key": "1) True  2) False (there is a modern hospital)  3) True",
        "detail_key": "Town: Blida; Amenities: park, hospital, post office, restaurant, school, the baker's",
    },
    "5ps-s2-2": {
        "cards": ["traffic lights", "signs", "bridge", "pedestrian crossing", "corner", "sidewalk"],
        "dialogue": 'Amine: "Excuse me, Meriem! How do I get to the post office?" | Meriem: "Go straight ahead past the traffic lights and cross at the pedestrian crossing." | Amine: "Then do I turn left or right?" | Meriem: "Turn right at the corner. It is opposite the park!"',
        "drills": [
            'Card 1 (Go straight): T: "How do I get to the park?" -> Ls: "Go straight ahead past the traffic lights!"',
            'Card 2 (Turn right): T: "Where do I turn?" -> Ls: "Turn right at the corner!"',
            'Card 3 (Cross safely): T: "Where do we cross the street?" -> Ls: "At the pedestrian crossing!"',
        ],
        "reading": "Hello! Here is the way to my school. Walk on the sidewalk and go straight past the traffic lights. Cross at the pedestrian crossing, then turn left at the corner.",
        "chunks": ["Go straight past the traffic lights.", "Turn right at the corner.", "Cross at the pedestrian crossing."],
        "form1": "[ Place: Post Office | Step 1: go straight | Step 2: cross at pedestrian crossing | Step 3: turn right at the corner ]",
        "form2": "[ Place: Library | Step 1: walk on the sidewalk | Step 2: pass the bridge | Step 3: turn left at traffic lights ]",
        "form3": "[ Place: Park | Step 1: go straight | Step 2: follow the signs | Step 3: stop opposite the baker's ]",
        "model_message": "To reach the post office, go straight, cross at the pedestrian crossing, and turn right.",
        "tf_items": "1) Amine asks the way to the post office. (T/F)  2) Meriem tells him to turn left. (T/F)  3) He crosses at the pedestrian crossing. (T/F)",
        "tf_key": "1) True  2) False (she says turn right at the corner)  3) True",
        "detail_key": "Place: school; Steps: sidewalk, traffic lights, pedestrian crossing, turn left at the corner",
    },
    "5ps-s3-1": {
        "cards": ["beach", "mountain", "seaside", "camping", "forest", "summer"],
        "dialogue": 'Amine: "Hi, Meriem! Where are you going for the summer holidays?" | Meriem: "I am going to the seaside in Bejaia with my family!" | Amine: "What will you do at the beach?" | Meriem: "We will swim, build sandcastles, and visit the green forest!"',
        "drills": [
            'Card 1 (beach / summer): T: "Where do you go in summer?" -> Ls: "I go to the beach!"',
            'Card 2 (mountain / winter): T: "Where do you go in winter?" -> Ls: "We go to the mountain!"',
            'Card 3 (camping / forest): T: "Do you like camping?" -> Ls: "Yes, we go camping in the forest!"',
        ],
        "reading": "Hello! I am Yacine from Blida. Every summer holiday, my family visits the seaside in Bejaia. We stay at a nice hotel near the beach. In the morning, we swim and build sandcastles. In spring, we love camping in the green mountain forest.",
        "chunks": ["We visit the seaside in summer.", "We build sandcastles on the beach.", "My family loves camping in the forest."],
        "form1": "[ Name: Amine | Season: summer | Destination: Bejaia beach | Activities: swimming, building sandcastles ]",
        "form2": "[ Name: Meriem | Season: spring | Destination: Chrea mountain | Activities: camping, walking in the forest ]",
        "form3": "[ Name: Yacine | Season: winter | Destination: Tikjda | Activities: staying at a hotel, playing in snow ]",
        "model_message": "Hello! I am Amine. In summer, my family visits the beach in Bejaia. We love swimming and building sandcastles.",
        "tf_items": "1) Meriem goes to the seaside in Bejaia. (T/F)  2) She goes alone without her family. (T/F)  3) They will swim and build sandcastles. (T/F)",
        "tf_key": "1) True  2) False (she goes with her family)  3) True",
        "detail_key": "Name: Yacine; Summer: seaside in Bejaia (hotel, swim, sandcastles); Spring: camping in mountain forest",
    },
    "5ps-s3-2": {
        "cards": ["car", "plane", "train", "bus", "boat", "metro"],
        "dialogue": 'Amine: "Hi, Meriem! How do you travel to Constantine?" | Meriem: "We travel by train! It is fast and comfortable." | Amine: "Do you like travelling by plane?" | Meriem: "Yes, I love travelling by plane and buying souvenirs at the market!"',
        "drills": [
            'Card 1 (by train): T: "How do you travel to Oran?" -> Ls: "I travel by train!"',
            'Card 2 (by plane): T: "What is your favourite way of travelling?" -> Ls: "I love travelling by plane!"',
            'Card 3 (by car / countryside): T: "How do you visit the countryside?" -> Ls: "We go by car!"',
        ],
        "reading": "Hello! I am Lina. I love travelling across Algeria with my parents. We go to the countryside by car and visit Oran by comfortable train. In Algiers, we ride the clean metro. My favourite way of travelling is by plane because it is fast!",
        "chunks": ["We travel to Oran by train.", "I love travelling by plane.", "We visit the countryside by car."],
        "form1": "[ Name: Amine | Destination: Oran | Transport: train | Reason: fast and comfortable ]",
        "form2": "[ Name: Lina | Destination: countryside | Transport: car | Activity: visiting the market ]",
        "form3": "[ Name: Yacine | Destination: Tamanrasset | Transport: plane | Activity: buying souvenirs ]",
        "model_message": "Hello! I am Amine. I love travelling to Oran by train with my family because it is fast and comfortable.",
        "tf_items": "1) Meriem travels to Constantine by train. (T/F)  2) She thinks the train is slow. (T/F)  3) She loves travelling by plane. (T/F)",
        "tf_key": "1) True  2) False (she says it is fast and comfortable)  3) True",
        "detail_key": "Name: Lina; Transport: car (countryside), train (Oran), metro (Algiers), plane (favourite)",
    },
}


# ---------------------------------------------------------------------------
# 6C. OFFICIAL 5PS SEQUENCE-WIDE INITIAL SITUATION / PROGRESS EVALUATION PACKS
#     (KS3 2024 Appendices, pp. 73-79)
# ---------------------------------------------------------------------------
# Per KS3 pp. 30, 52 & 73-79, 'I Get Ready' (beginning of sequence) and
# 'I Check My Progress' (end of sequence) MUST use the EXACT SAME sequence-wide
# listening script, reading text, comprehension tasks, and writing form/map/chart
# covering BOTH sections of the sequence.

OFFICIAL_5PS_SEQUENCE_EVAL_PACKS: Dict[str, Dict[str, Any]] = {
    "5ps-seq-1": {
        "guide_pages": "KS3 pp. 73-74",
        "sequence_title": "Jobs, Occupations and Hobbies",
        "cards": ["surgeon", "hospital", "manager", "sport club", "swimming", "pottery"],
        "listening_context": "Djamila introduces her father Djaouad, his job, and his favourite hobbies.",
        "listening_script": (
            'Djamila: "This is my father Djaouad. He is a surgeon at the hospital. '
            'His favourite hobbies are practising sports and making pottery in his garage."'
        ),
        "listening_task1": (
            "Task 1 (Overall Idea): Tick the right answer — Djamila is talking about her father's: "
            "[ ] friends   [ ] hobbies   [ ] job and hobbies."
        ),
        "listening_task2": (
            "Task 2 (Picture Matching): Find Djamila's father — point to / circle the picture matching "
            "a surgeon who practises sports and makes pottery in his garage."
        ),
        "listening_key": "Task 1: job and hobbies | Task 2: Picture of the surgeon / pottery & sports",
        "reading_text": (
            "Uncle Sofiane is a manager in a sport club. He likes swimming and reading stories. "
            "He loves his job so much."
        ),
        "reading_task1": (
            'Task 1 (Overall Idea): Read the text and write True or False — '
            '"The text is about Sofiane\'s family."'
        ),
        "reading_task2": (
            "Task 2 (Specific Details): Read the text and complete the form: "
            "[ Name: Sofiane | Job: ______ | Place of work: ______ | Hobbies: 1) ______ , 2) ______ ]"
        ),
        "reading_key": (
            "Task 1: False (it is about Sofiane's job and hobbies) | "
            "Task 2: Job: manager; Place of work: sport club; Hobbies: swimming, reading stories"
        ),
        "writing_form": "[ Name: Sophia | Job: journalist | Place of work: TV station | Hobbies: reading ]",
        "writing_prompt": (
            'Use the information in the form to write a short ~10-word message about Sophia: '
            '"Sophia is a ________________________________."'
        ),
        "model_message": "Sophia is a journalist at a TV station. She likes reading.",
        "reading_word_target": 20,
        "writing_word_target": 10,
    },
    "5ps-seq-2": {
        "guide_pages": "KS3 pp. 75-77",
        "sequence_title": "Hometown / City / Village: Amenities, Directions & Signs",
        "cards": ["hotel", "park", "town hall", "bookshop", "primary school", "toy shop"],
        "listening_context": "Akram asks Razane if there is a hotel in town and asks her to show the way.",
        "listening_script": (
            'Akram: "Excuse me! Is there a hotel in this town?" | '
            'Razane: "Sure! My hometown is large. There are all amenities you need." | '
            'Akram: "Where is it? Can you show me the way, please?" | '
            'Razane: "Go straight ahead, take the first turn on the right. It is next to the park." | '
            'Akram: "Thanks!" | Razane: "Welcome!"'
        ),
        "listening_task1": (
            'Task 1 (Overall Idea): Listen and write True or False — '
            '"Razane shows the way to Akram."'
        ),
        "listening_task2": (
            "Task 2 (Map Location): Listen and locate the hotel on the town map "
            "(landmarks: Buildings, Police station, Town hall, School, Mall, Park)."
        ),
        "listening_key": "Task 1: True | Task 2: Hotel is next to the park (go straight ahead, first turn on the right)",
        "reading_text": (
            'Mohamed: "Excuse me! Is there a bookshop nearby?" | '
            'Ania: "Sure!" | '
            'Mohamed: "Where is it? Can you show me the way, please?" | '
            'Ania: "Go along the main road; the bookshop is between the primary school and the cybercafé." | '
            'Mohamed: "Thanks!" | Ania: "Welcome!"'
        ),
        "reading_task1": (
            'Task 1 (Overall Idea): Read the conversation and answer: '
            '"Is Ania giving Mohamed directions to the bookshop?"'
        ),
        "reading_task2": (
            'Task 2 (Specific Details): Read the conversation and answer: '
            '"Where is the bookshop?"'
        ),
        "reading_key": (
            "Task 1: Yes, she is. | "
            "Task 2: Along the main road, between the primary school and the cybercafé."
        ),
        "writing_form": (
            "[ Town Map — Main Street | Top row: Mosque — Library — Toy shop | "
            "Bottom row (across Main Street): Garden — Shops ]"
        ),
        "writing_prompt": (
            'Use the map to complete the ~15-word conversation: '
            'Meriem: "Excuse me! ______ ______ to the toy shop, please?" | '
            'Nazim: "Sure! ______ straight ahead. It\'s ______, ______." | '
            'Meriem: "______!" | Nazim: "Welcome!"'
        ),
        "model_message": (
            'Meriem: "Excuse me! Can you show me the way to the toy shop, please?" | '
            'Nazim: "Sure! Go straight ahead. It\'s next to the library, opposite the shops." | '
            'Meriem: "Thanks!" | Nazim: "Welcome!"'
        ),
        "reading_word_target": 30,
        "writing_word_target": 15,
    },
    "5ps-seq-3": {
        "guide_pages": "KS3 pp. 78-79",
        "sequence_title": "Holidays and Travelling",
        "cards": ["summer", "Oran", "car", "plane", "Djurdjura Mountains", "bus"],
        "listening_context": "Sami and Asma talk about their summer holiday destination and how they like travelling.",
        "listening_script": (
            'Sami: "It\'s summer!" | Asma: "Where are you going for holidays?" | '
            'Sami: "I\'m going to Oran." | Asma: "How do you like travelling?" | '
            'Sami: "I like travelling by car. I like taking photos of mountains. What about you?" | '
            'Asma: "I prefer travelling by plane."'
        ),
        "listening_task1": (
            "Task 1 (Overall Idea): Tick the right answer — The text is about: "
            "[ ] Hobbies   [ ] Holidays and travelling   [ ] Means of transport."
        ),
        "listening_task2": (
            "Task 2 (Specific Details): Listen and circle the means of transport mentioned in the text "
            "(car / bike / plane / train / bus)."
        ),
        "listening_key": "Task 1: Holidays and travelling | Task 2: car, plane",
        "reading_text": (
            "It is winter. We are on holidays. It's cold and snowy. A travel agency organizes a trip "
            "to The Djurdjura Mountains. We are travelling by bus. It's cool! We want to play with snow, "
            "take photos and share them with friends."
        ),
        "reading_task1": (
            'Task 1 (Overall Idea): Read the text and answer: '
            '"Is the text about a trip to Theniet El Had National Park?"'
        ),
        "reading_task2": (
            "Task 2 (Specific Details): Read the text and complete the chart: "
            "[ Season: ____ | Weather: ____ | Destination: ____ | Means of transport: ____ | Activity: ____ ]"
        ),
        "reading_key": (
            "Task 1: No (it is about a trip to The Djurdjura Mountains). | "
            "Task 2: Winter | Cold and snowy | The Djurdjura Mountains | Bus | Play with snow, take photos and share them with friends"
        ),
        "writing_form": (
            "[ Season: Autumn | Weather: Windy | Destination: The leisure park | "
            "Means of transport: Bike | Activity: Fly my kite ]"
        ),
        "writing_prompt": (
            'Use the information in the chart to write a short ~20-word message: '
            '"It is autumn ________________________________."'
        ),
        "model_message": (
            "It is autumn and it is windy. I am going to the leisure park by bike. "
            "I want to fly my kite."
        ),
        "reading_word_target": 40,
        "writing_word_target": 20,
    },
}


def get_official_5ps_sequence_eval_pack(sequence_id: str) -> Optional[Dict[str, Any]]:
    """Return the shared official KS3 pp. 73-79 Initial Situation / Check My Progress pack."""
    return OFFICIAL_5PS_SEQUENCE_EVAL_PACKS.get(str(sequence_id or "").strip())


def _clean_vocab_token(raw: str) -> str:
    """Clean a raw curriculum vocabulary token into a single natural flashcard phrase."""
    txt = str(raw or "").strip()
    if not txt:
        return ""
    # Strip parenthetical morphological suffix lists like "(-sh, -ch, -an)" or "(-er, -or, -ist)"
    txt = re.sub(r"\s*\([^)]*[-,][^)]*\)", "", txt).strip()
    # Normalize optional plural markers like "sign(s)" -> "signs"
    txt = re.sub(r"\(s\)", "s", txt, flags=re.IGNORECASE)
    # Collapse slash-packed alternatives cleanly ("father/dad" -> "father", "playing football/basketball/tennis" -> "playing football")
    if "/" in txt:
        txt = txt.split("/")[0].strip()
    return txt


def _split_vocab_top_level(entry: str) -> List[str]:
    """Split a vocabulary entry on commas ONLY outside parentheses."""
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in str(entry):
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return parts


def _extract_vocab_items(sec: Dict[str, Any], clean_topic: str) -> List[str]:
    """Return clean, natural, single-concept flashcard items for the section."""
    sec_id = str(sec.get("id", ""))
    pack = SECTION_CONTENT_PACKS.get(sec_id)
    items: List[str] = list(pack["cards"]) if pack and pack.get("cards") else []
    if not items:
        for entry in sec.get("key_vocabulary", []):
            for part in _split_vocab_top_level(str(entry)):
                cleaned = _clean_vocab_token(part)
                if cleaned and cleaned not in items:
                    items.append(cleaned)
    # Prioritize vocabulary items explicitly mentioned in a custom teacher topic,
    # without ever inserting a category title like "School Subjects" as a flashcard item.
    if clean_topic and items:
        topic_low = clean_topic.lower()
        prioritized = [w for w in items if w.lower() in topic_low]
        rest = [w for w in items if w not in prioritized]
        items = prioritized + rest
    return items[:8] or [clean_topic or "target vocabulary"]


def _format_communicative_objectives(objectives: List[str]) -> str:
    """Join section communicative objectives cleanly with zero '.; ' punctuation glitches."""
    parts: List[str] = []
    for raw in objectives:
        cleaned = str(raw or "").strip().rstrip(".;")
        if not cleaned:
            continue
        if parts and len(cleaned) > 1 and not cleaned.startswith("I "):
            cleaned = cleaned[0].lower() + cleaned[1:]
        parts.append(cleaned)
    return "; ".join(parts)


# ---------------------------------------------------------------------------
# 6B. EXACT OFFICIAL PER-SESSION OBJECTIVES (KS1 2023 & KS3 2024)
# ---------------------------------------------------------------------------
# Mapped by (section_id, session_id) across all 146 official scheduled sessions
# (3PS: 48, 4PS: 50, 5PS: 48) plus 6 sequence-level fallbacks for cross-section
# 5PS Get Ready / Check My Progress slots (152 total combinations).

OFFICIAL_SESSION_OBJECTIVES: Dict[Tuple[str, str], str] = {
    # ===================== YEAR 3 PRIMARY (3PS — KS1 2023, pp. 33-44) =====================
    # Seq 1 Sec 1: Family (KS1 p. 33)
    ("3ps-s1-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to introduce family members "
        "(family relationship and name), ask and answer simple oral questions about family members "
        "(Who is it? It's my father/mother... What's his/her name? His/her name is...), and recognize "
        "simple family words in a familiar oral context using phonemic awareness."
    ),
    ("3ps-s1-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to family, "
        "identify and sound letters of the alphabet in simple family words, and discover the "
        "grapheme-phoneme relationship using decoding strategies."
    ),
    ("3ps-s1-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 1 "
        "('l' family: i, j, l, t, u) accurately, applying the features of print handwriting "
        "(shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s1-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral scene introducing "
        "family members and asking and answering questions about their relationships and names "
        "(Who is it? / What's his/her name?)."
    ),
    # Seq 1 Sec 2: Friends (KS1 p. 34)
    ("3ps-s1-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to greet people and take leave, introduce "
        "themselves (name, age, language, place of residence) and a friend (name, age), ask and answer "
        "questions about a friend's name and age (What's your name? How old are you?), count from 0 to 10, "
        "and recognize simple words using phonemic awareness."
    ),
    ("3ps-s1-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to friends and "
        "numbers (0-10), identify words containing the vowel sound /i/ spelt 'i' (in, six, live), and "
        "discover the grapheme-phoneme relationship."
    ),
    ("3ps-s1-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 1 "
        "('l' family: I, J, L, T, U) accurately (remembering that the word 'I' is always uppercase), "
        "applying shaping, sizing, spacing, and alignment."
    ),
    ("3ps-s1-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue greeting a "
        "friend, introducing themselves (name, age, residence, language) and a friend, asking and "
        "answering about name and age, and taking leave."
    ),
    # Seq 2 Sec 1: School Objects (KS1 p. 35)
    ("3ps-s2-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name, identify, and locate classroom "
        "objects and colours, ask and answer simple oral questions about them (What's this? It's a... "
        "Where's...? It's in/on/under... What colour is...? It's...), and recognize simple words "
        "using phonemic awareness."
    ),
    ("3ps-s2-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to school "
        "objects and colours, identify and sound letters of the alphabet in simple topic words, and "
        "discover the grapheme-phoneme relationship."
    ),
    ("3ps-s2-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 2 "
        "('r' family: b, h, k, m) accurately, applying shaping, sizing, spacing, and alignment."
    ),
    ("3ps-s2-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short classroom dialogue "
        "asking and answering questions about school objects, their colours, and their locations "
        "(What's this? / Where's...? / What colour is...?)."
    ),
    # Seq 2 Sec 2: School Subjects (KS1 p. 36)
    ("3ps-s2-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify school subjects and "
        "days of the week, ask and answer simple oral questions about when subjects take place "
        "(When do you have Maths? I have Maths on Monday), and recognize simple words using "
        "phonemic awareness."
    ),
    ("3ps-s2-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to school "
        "subjects and days of the week, identify words containing the vowel sound /ʌ/ spelt 'u' "
        "(under, number, Sunday), and discover the grapheme-phoneme relationship."
    ),
    ("3ps-s2-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 2 "
        "('r' family: B, H, K, M) accurately, capitalize the first letter of days of the week, and "
        "practise print handwriting at letter and very short word levels (shaping, sizing, spacing, alignment)."
    ),
    ("3ps-s2-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue asking "
        "and answering questions about school subjects and the days of the week (When do you have...? / On...)."
    ),
    # Seq 3 Sec 1: Describing a House (KS1 p. 37)
    ("3ps-s3-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify rooms in a flat or house, "
        "ask and answer simple oral questions describing a house (In my house/flat, there is a kitchen / "
        "there are two bedrooms. Is there a...? Yes, there is / No, there isn't.), and recognize simple "
        "words using phonemic awareness."
    ),
    ("3ps-s3-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to rooms in a "
        "flat or house, identify and sound letters of the alphabet in simple topic words, and discover "
        "the grapheme-phoneme relationship."
    ),
    ("3ps-s3-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 2 "
        "('r' family: n, p, r) accurately and practise print handwriting at letter and very short word "
        "levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s3-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral scene describing "
        "rooms in a flat or house and asking and answering 'Is there a...?' questions."
    ),
    # Seq 3 Sec 2: Locating Rooms in a House (KS1 p. 38)
    ("3ps-s3-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to locate people and rooms in a flat or house, "
        "ask and answer simple oral questions about where people and rooms are (Where is Ali? He is in "
        "the kitchen. Where's the kitchen? It's next to / opposite the dining room.), and recognize "
        "simple words using phonemic awareness."
    ),
    ("3ps-s3-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to rooms in a "
        "flat or house, identify and discriminate consonant sounds /p/ (spelt 'p') vs. /b/ (spelt 'b') "
        "(pen / Ben), and discover the grapheme-phoneme relationship."
    ),
    ("3ps-s3-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 2 "
        "('r' family: N, P, R) accurately and practise print handwriting at letter and short word "
        "levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s3-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue asking and "
        "answering where family members and rooms are located in a house (Where is...? / It's next to / opposite...)."
    ),
    # Seq 4 Sec 1: Toys (KS1 p. 39)
    ("3ps-s4-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify common toys, ask and "
        "answer simple oral questions about toys (What's this toy? It's a doll. Have you got toys? "
        "Yes, I've got a/an...), and recognize simple words using phonemic awareness."
    ),
    ("3ps-s4-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to toys, "
        "identify and sound letters of the alphabet in simple toy words, and discover the "
        "grapheme-phoneme relationship."
    ),
    ("3ps-s4-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 3 "
        "('c' family: c, a, d, e, g) accurately and practise print handwriting at letter and short word "
        "levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s4-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue naming toys "
        "and asking and answering 'What's this toy?' and 'Have you got...?'."
    ),
    # Seq 4 Sec 2: Favourite Toy (KS1 p. 40)
    ("3ps-s4-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify favourite toys and their "
        "colours, ask and answer simple oral questions about someone's favourite toy and its colour "
        "(What's your favourite toy? My favourite toy's a doll. What's its colour? It's...), and "
        "recognize simple words using phonemic awareness."
    ),
    ("3ps-s4-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to toys and "
        "colours, identify words containing the vowel sound /æ/ spelt 'a' (black, bag), and discover "
        "the grapheme-phoneme relationship."
    ),
    ("3ps-s4-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 3 "
        "('c' family: C, A, D, E, G) accurately and practise print handwriting at letter and short word "
        "levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s4-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue asking and "
        "answering about someone's favourite toy and its colour."
    ),
    # Seq 5 Sec 1: Pets (KS1 p. 41)
    ("3ps-s5-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify common pets, ask and "
        "answer simple oral questions about having a pet and its name (Have you got a pet? Yes, I have. "
        "What is it? It's a cat. What is its name? Its name is...), and recognize simple words using "
        "phonemic awareness."
    ),
    ("3ps-s5-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to pets, "
        "identify and sound letters of the alphabet in simple pet words, and discover the "
        "grapheme-phoneme relationship."
    ),
    ("3ps-s5-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 3 "
        "('c' family: o, q, f, s) accurately and practise print handwriting at letter, word, and simple "
        "sentence levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s5-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue asking and "
        "answering about pets and their names."
    ),
    # Seq 5 Sec 2: Pet's Body Parts (KS1 p. 42)
    ("3ps-s5-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name and identify pets' body parts "
        "(hair, tail, bill, feather, fin with big/small, long/short), ask and answer simple oral "
        "questions about pets' body parts (Have you got a pet? It has got a long tail.), and "
        "recognize simple words using phonemic awareness."
    ),
    ("3ps-s5-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to pets and "
        "their body parts, identify words containing the vowel sound /ɒ/ spelt 'o' (on, dog), and "
        "discover the grapheme-phoneme relationship."
    ),
    ("3ps-s5-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 3 "
        "('c' family: O, Q, F, S) accurately and practise print handwriting at letter, word, and simple "
        "sentence levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s5-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue asking "
        "about a pet and describing its body parts."
    ),
    # Seq 6 Sec 1: Party Invitation (KS1 p. 43)
    ("3ps-s6-1", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to express offers and birthday party "
        "invitations, express and respond to thanks, ask and answer questions about party time "
        "(My birthday is on Saturday. What time is the party? It's at two. Ok, thank you. / My pleasure.), "
        "and recognize simple words using phonemic awareness."
    ),
    ("3ps-s6-1", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to a party "
        "invitation, identify and sound letters of the alphabet in topic words including the vowel "
        "sound /e/ spelt 'e' (ten), and discover the grapheme-phoneme relationship."
    ),
    ("3ps-s6-1", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print lowercase Family 4 "
        "(v, w, x, y, z) accurately and practise print handwriting at letter, word, and simple "
        "sentence levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s6-1", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a short oral dialogue inviting "
        "friends to a fancy birthday party, asking the party time, and expressing/responding to thanks."
    ),
    # Seq 6 Sec 2: Party Celebration (KS1 p. 44)
    ("3ps-s6-2", "3ps-listen-repeat"): (
        "By the end of the session, learners will be able to name party objects, foods, tableware, "
        "and fancy-face parts (eyes, nose, ears, mouth, lips, cheeks), express wishes, feelings, and "
        "emotions (Happy birthday! Please, help yourself / Have a drink, please. Thanks. / My pleasure.), "
        "and recognize simple words using phonemic awareness."
    ),
    ("3ps-s6-2", "3ps-read-discover"): (
        "By the end of the session, learners will be able to read simple words related to a birthday "
        "celebration, identify and discriminate consonant sounds /f/ (spelt 'f') vs. /v/ (spelt 'v') "
        "(fan / van), and discover the grapheme-phoneme relationship."
    ),
    ("3ps-s6-2", "3ps-read-write"): (
        "By the end of the session, learners will be able to write Print UPPERCASE Family 4 "
        "(V, W, X, Y, Z) accurately and practise print handwriting at letter, word, and simple "
        "sentence levels (shaping, sizing, spacing, and alignment)."
    ),
    ("3ps-s6-2", "3ps-play-roles"): (
        "By the end of the session, learners will be able to act out a birthday celebration scene "
        "expressing wishes and feelings, offering food and drinks politely, and thanking guests."
    ),

    # ===================== YEAR 4 PRIMARY (4PS — KS1 2023, pp. 63-72) =====================
    # Seq 1 Sec 1: Family (KS1 p. 63)
    ("4ps-s1-1", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to introduce extended family members "
        "(relationship, name, age 11-30, occupation, residence), ask and answer oral questions about "
        "family members' name, age, occupation, and residence, and recognize simple words using "
        "phonemic awareness."
    ),
    ("4ps-s1-1", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 30 words "
        "related to extended family using decoding strategies, and read and identify words containing "
        "the vowel sounds /i/ vs. /i:/."
    ),
    ("4ps-s1-1", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce extended-family and "
        "jobs vocabulary, spelling, and /i/ vs. /i:/ pronunciation through structured, inclusive "
        "reading games (Board Race, Word Jumble Race, Pictionary)."
    ),
    ("4ps-s1-1", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy family words and sentences using "
        "connected (cursive) handwriting and complete a family member / family tree form appropriately, "
        "applying correct handwriting features, capitalization, and punctuation."
    ),
    ("4ps-s1-1", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out an oral dialogue introducing an "
        "extended family member and asking/answering about age, job, and residence (Who is it? It's my "
        "cousin, Ahmed. How old is he? Is he a teacher? Does he live in Algiers?)."
    ),
    # Seq 1 Sec 2: Friends (KS1 p. 64)
    ("4ps-s1-2", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to introduce friends and e-pals (name, age "
        "01-30, occupation, nationality, residence, language), name countries and nationalities, ask "
        "and answer questions about friends/e-pals, and recognize simple words using phonemic awareness."
    ),
    ("4ps-s1-2", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 30 words "
        "related to friends and e-pals using decoding strategies, and read and identify words containing "
        "the sounds /ʃ/ vs. /ʧ/ (English / French)."
    ),
    ("4ps-s1-2", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce countries, nationalities, "
        "languages, and numbers vocabulary, spelling, and /ʃ/ vs. /ʧ/ pronunciation through structured "
        "reading games."
    ),
    ("4ps-s1-2", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy friend/e-pal words and sentences in "
        "connected (cursive) handwriting and complete a friend / e-pal ID card form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s1-2", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out an oral dialogue introducing an "
        "e-pal and asking/answering about name, nationality, country, and age (This is my e-pal... "
        "Is he French? No, he is English. He lives in England. How old is he?)."
    ),
    # Seq 2 Sec 1: Facilities (KS1 p. 65)
    ("4ps-s2-1", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name school facilities (classrooms, "
        "library, canteen, schoolyard, staffroom, toilets, trees, flowers), ask and answer oral "
        "questions about school facilities (Is this your school? Is there a library? There are large "
        "classrooms...), and recognize simple words using phonemic awareness."
    ),
    ("4ps-s2-1", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 30 words "
        "related to school facilities using decoding strategies, and read and identify words containing "
        "the sounds /ʊ/ vs. /u:/ (book / school)."
    ),
    ("4ps-s2-1", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce school facilities and "
        "descriptive words, spelling, and /ʊ/ vs. /u:/ pronunciation through structured reading games."
    ),
    ("4ps-s2-1", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy school-facilities words and sentences "
        "in connected (cursive) handwriting and complete a school profile / facilities form appropriately "
        "with correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s2-1", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a dialogue greeting a friend and "
        "asking/answering about their school and its facilities (Is this your school? Is there a library? "
        "There are large classrooms...)."
    ),
    # Seq 2 Sec 2: Mapping (KS1 p. 66)
    ("4ps-s2-2", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to locate school facilities using place words "
        "(in, next to, opposite, on the left/right, behind, in front of), ask and answer questions about "
        "school facility locations (Where is the staffroom please? It's in front of the library, on the "
        "right.), and recognize simple words using phonemic awareness."
    ),
    ("4ps-s2-2", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 30 words "
        "related to school mapping using decoding strategies, and read and identify words containing "
        "the sound /ð/."
    ),
    ("4ps-s2-2", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce school facilities and "
        "location vocabulary, spelling, and /ð/ pronunciation through structured reading games."
    ),
    ("4ps-s2-2", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy school-location words and sentences "
        "in connected (cursive) handwriting and complete a school map / directory form appropriately "
        "with correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s2-2", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a dialogue asking politely where "
        "a school facility is and giving its location (Where is the staffroom please? It's in front of "
        "the library, on the right/left. Thank you.)."
    ),
    # Seq 3 Sec 1: Fun Time (KS1 p. 67)
    ("4ps-s3-1", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name fun-time activities (indoor/outdoor, "
        "individual/team sports, seasons, weekend), ask and answer questions about favourite fun-time "
        "activities (Do you like playing hide and seek? No, I prefer to play cord skipping.), and "
        "recognize simple words using phonemic awareness."
    ),
    ("4ps-s3-1", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 35 words "
        "related to fun-time activities using decoding strategies, and read and identify words "
        "containing the sound /ɔ:/."
    ),
    ("4ps-s3-1", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce fun-time activities, "
        "sports, and seasons vocabulary, spelling, and /ɔ:/ pronunciation through structured reading games."
    ),
    ("4ps-s3-1", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy fun-time words and sentences in "
        "connected (cursive) handwriting and complete a fun-time activity form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s3-1", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a break-time dialogue asking and "
        "answering about favourite fun-time activities (It's the break. Let's have fun! Do you like "
        "playing...? No, I prefer to play...)."
    ),
    # Seq 3 Sec 2: Games (KS1 p. 68)
    ("4ps-s3-2", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name common games (individual, team, "
        "physical, mental, digital: board games, card games, cord skipping, hide and seek, water "
        "balloon fight), ask and answer questions about favourite games, and recognize simple words "
        "using phonemic awareness."
    ),
    ("4ps-s3-2", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 35 words "
        "related to games using decoding strategies, and read and identify words containing the sound /ɑ:/."
    ),
    ("4ps-s3-2", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce games vocabulary, "
        "spelling, and /ɑ:/ pronunciation through structured reading games."
    ),
    ("4ps-s3-2", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy games words and sentences in "
        "connected (cursive) handwriting and complete a favourite games form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s3-2", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a weekend dialogue asking and "
        "answering about favourite games and suggesting playing together (On weekends, I play... Do "
        "you like to play...? My favourite game is... Me too. We can play after school.)."
    ),
    # Seq 4 Sec 1: Healthy Food (KS1 p. 69)
    ("4ps-s4-1", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name healthy foods (bread, cereals, "
        "vegetables, fruit, meat, drinks, dairy, fish), ask and answer oral questions about healthy "
        "meals (What's for lunch/dinner? We are having soup, fish and fresh orange juice. It's not "
        "healthy!), and recognize simple words using phonemic awareness."
    ),
    ("4ps-s4-1", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 35 words "
        "related to healthy food using decoding strategies, and read and identify words containing the "
        "sounds /ə/ vs. /ɜ:/."
    ),
    ("4ps-s4-1", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce healthy-food vocabulary, "
        "spelling, and /ə/ vs. /ɜ:/ pronunciation through structured reading games."
    ),
    ("4ps-s4-1", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy healthy-food words and sentences in "
        "connected (cursive) handwriting and complete a healthy meal / menu form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s4-1", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a family mealtime dialogue asking "
        "what is for lunch or dinner and comparing healthy vs. unhealthy food choices."
    ),
    # Seq 4 Sec 2: Health (KS1 p. 70)
    ("4ps-s4-2", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name body parts (head, shoulders, knees, "
        "toes, legs, arms), ask and answer questions about common health problems (headache, toothache, "
        "flu, stomachache), give simple health advice (Brush your teeth... / Stop eating sweets...), "
        "and recognize simple words using phonemic awareness."
    ),
    ("4ps-s4-2", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 35 words "
        "related to health and body parts using decoding strategies, and read and identify words "
        "containing the sound /θ/."
    ),
    ("4ps-s4-2", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce body parts and common "
        "illnesses vocabulary, spelling, and /θ/ pronunciation through structured reading games."
    ),
    ("4ps-s4-2", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy health words and sentences in "
        "connected (cursive) handwriting and complete a health check / advice form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s4-2", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a dialogue expressing a common "
        "health problem and giving/receiving simple health advice (Oops, I have a terrible toothache. "
        "Brush your teeth after each meal and stop eating sweets.)."
    ),
    # Seq 5 Sec 1: Farm Animals (KS1 p. 71)
    ("4ps-s5-1", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name farm animals (cow, sheep, goat, "
        "chicken, chick, horse, duck, donkey, mouse), ask and answer questions about their name, food, "
        "body parts, size, and colour (What is your favourite one? Do they eat grass? No, they eat "
        "grains.), and recognize simple words using phonemic awareness."
    ),
    ("4ps-s5-1", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 40 words "
        "related to farm animals using decoding strategies, and read and identify words containing the "
        "sounds studied in previous sequences."
    ),
    ("4ps-s5-1", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce farm-animal names, "
        "body parts, food vocabulary, spelling, and reviewed target sounds through structured reading games."
    ),
    ("4ps-s5-1", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy farm-animal words and sentences in "
        "connected (cursive) handwriting and complete a farm animal fact form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s5-1", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a farm-visit dialogue talking "
        "about favourite farm animals, their features, and what they eat."
    ),
    # Seq 5 Sec 2: Zoo Animals (KS1 p. 72)
    ("4ps-s5-2", "4ps-listen-repeat"): (
        "By the end of the session, learners will be able to name zoo animals (lion, zebra, elephant, "
        "panda, giraffe, tiger, snake, deer), ask and answer questions about their name, food, body "
        "parts, colour, size, and habitat, and recognize simple words using phonemic awareness."
    ),
    ("4ps-s5-2", "4ps-read-discover"): (
        "By the end of the session, learners will be able to read a very short text of about 40 words "
        "related to zoo animals using decoding strategies, and read and identify words containing the "
        "sounds studied in previous sequences."
    ),
    ("4ps-s5-2", "4ps-read-enjoy"): (
        "By the end of the session, learners will be able to read and reinforce zoo-animal names, body "
        "parts, food, habitat vocabulary, spelling, and reviewed target sounds through structured reading games."
    ),
    ("4ps-s5-2", "4ps-read-write"): (
        "By the end of the session, learners will be able to copy zoo-animal words and sentences in "
        "connected (cursive) handwriting and complete a zoo animal profile form appropriately with "
        "correct handwriting features, capitals, and punctuation."
    ),
    ("4ps-s5-2", "4ps-play-roles"): (
        "By the end of the session, learners will be able to act out a zoo-visit dialogue talking about "
        "favourite zoo animals, their colours, sizes, and features (What's your favourite? I love the "
        "lion, it's big... My favourite is the zebra, it is fast.)."
    ),

    # ===================== YEAR 5 PRIMARY (5PS — KS3 2024, pp. 30-52, 58-69, 73-85) =====================
    # Seq 1 Sec 1: Jobs and Occupations (Read ~20w | Write ~10w — KS3 pp. 58-59, 73-74, 80)
    ("5ps-s1-1", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 1's initial problem "
        "situation (Jobs, Occupations and Hobbies) across oral comprehension, short reading (~20 words), "
        "and form-to-message writing (~10 words), expressing initial representations and filing dated "
        "baseline sheets in their portfolios."
    ),
    ("5ps-s1-1", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, name and identify common jobs and places of work, and interact "
        "orally asking and answering about family members' and friends' jobs."
    ),
    ("5ps-s1-1", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structure (What's your father's job? / He is a gendarme.), word "
        "order, subject-action word matching, word boundaries, and intonation in personalized oral exchanges."
    ),
    ("5ps-s1-1", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 20 words about jobs and occupations fluently in meaningful chunks applying the target "
        "sounds /ʒ/ vs. /dʒ/, and identify its overall idea and specific information."
    ),
    ("5ps-s1-1", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structure (She is a teacher in a primary school.) from the previously read text—noticing word "
        "order, word boundaries, subject-action word matching, and punctuation—and manipulate it in "
        "controlled and communicative practice."
    ),
    ("5ps-s1-1", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "jobs vocabulary, British-English spelling (-er, -or, -ist, -ian), punctuation, word order, "
        "subject-action word matching, and /ʒ/ vs. /dʒ/ phonemic awareness through graded language games."
    ),
    ("5ps-s1-1", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups "
        "(modelling, drafting, proofreading, publishing) to transform form notes about a person's job "
        "and workplace into a short accurate message of about 10 words in joined handwriting applying "
        "writing mechanics."
    ),
    ("5ps-s1-1", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform form notes about "
        "a person's job and workplace into a short accurate written message of about 10 words in joined "
        "handwriting applying writing mechanics, then self-proofread, peer-review, edit, and read aloud."
    ),
    ("5ps-s1-1", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 1 (Jobs, Occupations and Hobbies) by re-completing the I Get Ready listening, "
        "reading (~20 words), and form-to-message writing (~10 words) tasks to measure progress and "
        "identify remediation needs for Pause 1."
    ),
    # Seq 1 Sec 2: Hobbies (Read ~20w | Write ~10w — KS3 pp. 60-61, 81)
    ("5ps-s1-2", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 1's initial problem "
        "situation (Jobs, Occupations and Hobbies) across oral comprehension, short reading (~20 words), "
        "and form-to-message writing (~10 words), expressing initial representations and filing dated "
        "baseline sheets in their portfolios."
    ),
    ("5ps-s1-2", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, identify and name different hobbies and days/weekend routines, and "
        "interact orally asking and answering about favourite hobbies."
    ),
    ("5ps-s1-2", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structure (Do you like reading books? / Yes, I enjoy reading "
        "stories and tales.), word order, subject-action word matching, word boundaries, and intonation "
        "in personalized exchanges."
    ),
    ("5ps-s1-2", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 20 words about hobbies fluently in meaningful chunks applying the target sound /ŋ/ "
        "(playing, riding, swimming), and identify its overall idea and specific information."
    ),
    ("5ps-s1-2", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structures (He likes indoor hobbies. / He prefers playing chess.) from the previously read "
        "text—noticing word order, word boundaries, subject-action word matching, and punctuation—and "
        "manipulate them in controlled and communicative practice."
    ),
    ("5ps-s1-2", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "hobbies vocabulary, British-English spelling (-ing forms), punctuation, word order, "
        "subject-action word matching, and /ŋ/ phonemic awareness through graded language games."
    ),
    ("5ps-s1-2", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups to "
        "transform form notes about someone's favourite hobbies into a short accurate message of about "
        "10 words in joined handwriting applying writing mechanics."
    ),
    ("5ps-s1-2", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform form notes about "
        "someone's favourite hobbies into a short accurate written message of about 10 words in joined "
        "handwriting applying writing mechanics, then self-proofread, peer-review, edit, and present aloud."
    ),
    ("5ps-s1-2", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 1 (Jobs, Occupations and Hobbies) by re-completing the I Get Ready listening, "
        "reading (~20 words), and form-to-message writing (~10 words) tasks to measure progress and "
        "identify remediation needs for Pause 1."
    ),
    # Seq 2 Sec 1: Amenities (Read ~30w | Write ~15w — KS3 pp. 62-63, 75-77, 82)
    ("5ps-s2-1", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 2's initial problem "
        "situation (Amenities, Directions & Signs) across oral comprehension, short reading (~30 words), "
        "and map/form-to-message writing (~15 words), expressing initial representations and filing "
        "dated baseline sheets in their portfolios."
    ),
    ("5ps-s2-1", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, name and identify different hometown/city/village amenities, and "
        "interact orally asking and answering about amenities and their locations."
    ),
    ("5ps-s2-1", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structure (Is there a florist's? / Yes, there is. / Where is it? / "
        "It's on... between... and...), word order, subject-action word matching, word boundaries, and "
        "rising/falling intonation."
    ),
    ("5ps-s2-1", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 30 words about hometown/city amenities fluently in meaningful chunks applying the "
        "target sounds /j/ vs. /w/ (yes, young vs. when, what, water), and identify its overall idea "
        "and specific information."
    ),
    ("5ps-s2-1", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structures (My house is not far from the Roman ruins. / It is between the post office and the "
        "bank.) from the previously read text—noticing word order, word boundaries, subject-action word "
        "matching, and punctuation—and manipulate them in controlled and communicative practice."
    ),
    ("5ps-s2-1", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "amenities and location vocabulary, British-English spelling (including 's shop names), "
        "punctuation, word order, subject-action word matching, and /j/ vs. /w/ phonemic awareness "
        "through graded language games."
    ),
    ("5ps-s2-1", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups to "
        "transform map/form notes about hometown amenities and their locations into a short accurate "
        "message of about 15 words in joined handwriting applying writing mechanics."
    ),
    ("5ps-s2-1", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform map/form notes about "
        "hometown amenities and their locations into a short accurate written message of about 15 words "
        "in joined handwriting applying writing mechanics, then self-proofread, peer-review, edit, and present aloud."
    ),
    ("5ps-s2-1", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 2 (Amenities, Directions & Signs) by re-completing the I Get Ready listening, "
        "reading (~30 words), and map/form-to-message writing (~15 words) tasks to measure progress "
        "and identify remediation needs for Pause 2."
    ),
    # Seq 2 Sec 2: Directions and Signs (Read ~30w | Write ~15w — KS3 pp. 64-65, 83)
    ("5ps-s2-2", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 2's initial problem "
        "situation (Amenities, Directions & Signs) across oral comprehension, short reading (~30 words), "
        "and map/form-to-message writing (~15 words), expressing initial representations and filing "
        "dated baseline sheets in their portfolios."
    ),
    ("5ps-s2-2", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, recognize street/road signs and directions vocabulary, and interact "
        "orally asking for and showing the way to different amenities."
    ),
    ("5ps-s2-2", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structures for polite requests and directions (Excuse me Sir/Madam, "
        "can you help me, please? / Can you show the way, please? / Well, go... Take the first turn on "
        "the left.), word order, word boundaries, and intonation in requests and instructions."
    ),
    ("5ps-s2-2", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 30 words about directions and road signs fluently in meaningful chunks applying "
        "reviewed target sounds, and identify its overall idea and specific information."
    ),
    ("5ps-s2-2", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structures for requests and instructions (Excuse me Madam, can you show the way to...? / Go... "
        "Cross at the pedestrian crossing. It is at the corner of...) from the previously read text—"
        "noticing word order, word boundaries, and punctuation—and manipulate them in controlled and "
        "communicative practice."
    ),
    ("5ps-s2-2", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "directions, ordinals, and road-signs vocabulary, British-English spelling, punctuation, word "
        "order in requests and instructions, and reviewed target phonics through graded language games."
    ),
    ("5ps-s2-2", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups to "
        "transform street-map/form notes into a short accurate directions message of about 15 words "
        "in joined handwriting applying writing mechanics."
    ),
    ("5ps-s2-2", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform street-map/form "
        "notes into a short accurate directions message of about 15 words in joined handwriting "
        "applying writing mechanics, then self-proofread, peer-review, edit, and present aloud."
    ),
    ("5ps-s2-2", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 2 (Amenities, Directions & Signs) by re-completing the I Get Ready listening, "
        "reading (~30 words), and map/form-to-message writing (~15 words) tasks to measure progress "
        "and identify remediation needs for Pause 2."
    ),
    # Seq 3 Sec 1: Holidays (Read ~40w | Write ~20w — KS3 pp. 66-67, 78-79, 84)
    ("5ps-s3-1", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 3's initial problem "
        "situation (Holidays and Travelling) across oral comprehension, short reading (~40 words), and "
        "chart/form-to-message writing (~20 words), expressing initial representations and filing dated "
        "baseline sheets in their portfolios."
    ),
    ("5ps-s3-1", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, name common holiday places/destinations and seasons, and interact "
        "orally asking and answering about holiday destinations."
    ),
    ("5ps-s3-1", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structure (Where are we going for holidays? / We are going to the "
        "beach. / Let's enjoy our holidays!), word order, subject-action word matching, word boundaries, "
        "and intonation in questions and exclamations."
    ),
    ("5ps-s3-1", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 40 words about holidays fluently in meaningful chunks applying reviewed target sounds, "
        "and identify its overall idea and specific information."
    ),
    ("5ps-s3-1", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structures (We are staying in a nice hotel. / I am spending my holidays in El Kala.) from the "
        "previously read text—noticing word order, word boundaries, subject-action word matching, and "
        "punctuation—and manipulate them in controlled and communicative practice."
    ),
    ("5ps-s3-1", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "holidays and seasons vocabulary, British-English spelling (full and contracted -ing forms), "
        "punctuation, word order, subject-action word matching, and reviewed phonics through graded "
        "language games."
    ),
    ("5ps-s3-1", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups to "
        "transform holiday-plan form notes into a short accurate message of about 20 words in joined "
        "handwriting applying writing mechanics."
    ),
    ("5ps-s3-1", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform holiday-plan form "
        "notes into a short accurate written message of about 20 words in joined handwriting applying "
        "writing mechanics, then self-proofread, peer-review, edit, and present aloud."
    ),
    ("5ps-s3-1", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 3 (Holidays and Travelling) by re-completing the I Get Ready listening, reading "
        "(~40 words), and form-to-message writing (~20 words) tasks to measure progress and identify "
        "remediation needs for Pause 3."
    ),
    # Seq 3 Sec 2: Travelling (Read ~40w | Write ~20w — KS3 pp. 68-69, 85)
    ("5ps-s3-2", "5ps-get-ready"): (
        "By the end of the session, learners will be able to engage with Sequence 3's initial problem "
        "situation (Holidays and Travelling) across oral comprehension, short reading (~40 words), and "
        "chart/form-to-message writing (~20 words), expressing initial representations and filing dated "
        "baseline sheets in their portfolios."
    ),
    ("5ps-s3-2", "5ps-listen-interact"): (
        "By the end of the session, learners will be able to listen to a very short oral passage to "
        "identify its overall idea, name and identify different means of transportation, and interact "
        "orally asking and answering about favourite ways of travelling."
    ),
    ("5ps-s3-2", "5ps-listen-discover"): (
        "By the end of the session, learners will be able to retain oral chunks and implicitly discover "
        "and practise the target oral structure (Do you like travelling by train? / I prefer travelling "
        "by plane.), word order, subject-action word matching, word boundaries, and intonation in "
        "questions and exclamations."
    ),
    ("5ps-s3-2", "5ps-read-understand"): (
        "By the end of the session, learners will be able to decode and read aloud a short simple text "
        "of about 40 words about travelling fluently in meaningful chunks applying reviewed target "
        "sounds, and identify its overall idea and specific information."
    ),
    ("5ps-s3-2", "5ps-read-discover"): (
        "By the end of the session, learners will be able to implicitly discover the target written "
        "structure (We are travelling by bus. / I like travelling by car. / How do you like travelling?) "
        "from the previously read text—noticing word order, word boundaries, subject-action word "
        "matching, and punctuation—and manipulate it in controlled and communicative practice."
    ),
    ("5ps-s3-2", "5ps-learn-enjoy"): (
        "By the end of the session, learners will be able to practise and reinforce targeted gaps in "
        "means-of-transportation vocabulary, British-English spelling (travelling with double 'l'), "
        "punctuation, word order, subject-action word matching, and reviewed phonics through graded "
        "language games."
    ),
    ("5ps-s3-2", "5ps-learn-to-write"): (
        "By the end of the session, learners will be able to work cooperatively in small groups to "
        "transform travel-plan form notes into a short accurate message of about 20 words in joined "
        "handwriting applying writing mechanics."
    ),
    ("5ps-s3-2", "5ps-write"): (
        "By the end of the session, learners will be able to individually transform travel-plan form "
        "notes into a short accurate written message of about 20 words in joined handwriting applying "
        "writing mechanics, then self-proofread, peer-review, edit, and present aloud."
    ),
    ("5ps-s3-2", "5ps-check-progress"): (
        "By the end of the session, learners will be able to demonstrate global competence across "
        "Sequence 3 (Holidays and Travelling) by re-completing the I Get Ready listening, reading "
        "(~40 words), and form-to-message writing (~20 words) tasks to measure progress and identify "
        "remediation needs for Pause 3."
    ),
}


def get_official_session_objective(section_id: str, session_id: str) -> Optional[str]:
    """Return the exact official Ministry Didactic Guide objective for (section_id, session_id)."""
    return OFFICIAL_SESSION_OBJECTIVES.get((str(section_id or "").strip(), str(session_id or "").strip()))


def _build_session_objective(
    grade: str,
    bp: Dict[str, Any],
    sec: Dict[str, Any],
    clean_topic: str,
) -> str:
    """Return the exact official Ministry Didactic Guide objective for the section & session."""
    sec_id = str(sec.get("id", "")).strip()
    bp_id = str(bp.get("id", "")).strip()
    official = get_official_session_objective(sec_id, bp_id)
    if official:
        return ensure_objective_formula(official, official)

    # Generic fallback only for unknown/custom section IDs
    comm = _format_communicative_objectives(sec.get("communicative_objectives", []))
    comm_lc = (comm[0].lower() + comm[1:]) if comm and not comm.startswith("I ") else comm
    body = f"{comm_lc} in the context of {clean_topic}."
    return ensure_objective_formula(body, f"identify and use key language related to {clean_topic}.")


def _scramble_word(word: str) -> str:
    """Deterministically scramble a single word or short phrase for classroom Word Jumble games."""
    tokens = str(word or "").strip().split()
    scrambled_tokens: List[str] = []
    for tok in tokens:
        if len(tok) <= 2:
            scrambled_tokens.append(tok)
        elif len(tok) == 3:
            scrambled_tokens.append(tok[1] + tok[2] + tok[0])
        else:
            mid = tok[1:-1][::-1]
            candidate = tok[0] + mid + tok[-1]
            if candidate == tok:
                candidate = tok[-1] + tok[1:-1] + tok[0]
            scrambled_tokens.append(candidate)
    return " ".join(scrambled_tokens)


def _scramble_sentence(sentence: str) -> str:
    """Deterministically turn a short sentence into a slash-separated classroom word anagram."""
    raw = str(sentence or "").strip()
    punct = ""
    if raw and raw[-1] in ".!?":
        punct = raw[-1]
        raw = raw[:-1].strip()
    words = raw.split()
    if len(words) <= 2:
        pieces = list(reversed(words))
    else:
        pieces = [words[-1], words[0]] + words[2:-1] + [words[1]]
    if punct:
        pieces.append(punct)
    return " / ".join(pieces)


def _build_listening_script(
    grade: str,
    sec: Dict[str, Any],
    clean_topic: str,
    items: List[str],
) -> str:
    pack = SECTION_CONTENT_PACKS.get(str(sec.get("id", "")))
    if pack and pack.get("dialogue"):
        return pack["dialogue"]
    w1 = items[0]
    w2 = items[1] if len(items) > 1 else items[0]
    w3 = items[2] if len(items) > 2 else w1
    if grade == "3PS":
        return (
            f'Amine: "Hello, Lina! Look at my pictures!" | '
            f'Lina: "Hi, Amine! What is this?" | '
            f'Amine: "Look here: {w1} and {w2}." | '
            f'Lina: "Nice! And here is {w3}!"'
        )
    if grade == "4PS":
        return (
            f'Meriem: "Hello, Yacine! Tell me about {clean_topic}." | '
            f'Yacine: "Look! We have {w1} and {w2}." | '
            f'Meriem: "Nice! What about {w3}?" | '
            f'Yacine: "I really like {w3}!"'
        )
    return (
        f'Amine: "Hi, Meriem! Today we are talking about {clean_topic}." | '
        f'Meriem: "Really? I know {w1} and {w2}!" | '
        f'Amine: "What about {w3}?" | '
        f'Meriem: "Yes, I know {w3} too!"'
    )


def _build_reading_passage(
    grade: str,
    sec: Dict[str, Any],
    clean_topic: str,
    items: List[str],
) -> str:
    pack = SECTION_CONTENT_PACKS.get(str(sec.get("id", "")))
    if pack and pack.get("reading"):
        return pack["reading"]
    w1 = items[0]
    w2 = items[1] if len(items) > 1 else items[0]
    w3 = items[2] if len(items) > 2 else w2
    w4 = items[3] if len(items) > 3 else w1
    if grade == "3PS":
        return (
            f"Hello! I am Amine. Today we talk about {clean_topic}. "
            f"Look at {w1}, {w2}, and {w3}. I like learning new words!"
        )
    if grade == "4PS":
        return (
            f"Hello! My name is Lina. I live in Algeria. Today our class talks about {clean_topic}. "
            f"We learn {w1}, {w2}, and {w3}. My friend Amine likes {w4} very much."
        )
    target_words = int(sec.get("reading_word_target", 30) or 30)
    base = (
        f"Hello! I am Yacine from Blida. Today I share notes about {clean_topic}. "
        f"Look at {w1}, {w2}, and {w3}. My friend Lina talks about {w4}."
    )
    if target_words >= 35:
        base += f" Together we ask and answer questions about {clean_topic} every day."
    return base


def _build_rich_stage_procedure(
    grade: str,
    seq: Dict[str, Any],
    sec: Dict[str, Any],
    bp: Dict[str, Any],
    stage_idx: int,
    stage_spec: Dict[str, Any],
    clean_topic: str,
) -> str:
    """
    Generate detailed, classroom-ready, multi-activity procedure text for every stage,
    aligned to each section's curated content pack and official Didactic Guide activity budgets
    (numbered activities, scripts, texts, forms, drills, answer keys, and T:/Ls: micro-interactions).
    """
    stage_name = stage_spec["stage"]
    stage_lower = stage_name.lower()
    bp_id = bp["id"]
    sec_id = str(sec.get("id", ""))
    pack = SECTION_CONTENT_PACKS.get(sec_id, {})
    items = _extract_vocab_items(sec, clean_topic)
    w1 = items[0]
    w2 = items[1] if len(items) > 1 else w1
    w3 = items[2] if len(items) > 2 else w2
    w4 = items[3] if len(items) > 3 else w1
    vocab_preview = ", ".join(items[:6])
    is_oral_only = bp_id.endswith("listen-repeat") or bp_id.endswith("play-roles")
    is_reading_only_3ps = bp_id == "3ps-read-discover"
    raw_phonics = sec.get("phonics_target", "target sounds")
    phonics_target = (
        _oral_phonics_only(raw_phonics, strip_spelling=is_oral_only)
        if (is_oral_only or is_reading_only_3ps)
        else raw_phonics
    )
    script = _build_listening_script(grade, sec, clean_topic, items)
    passage = _build_reading_passage(grade, sec, clean_topic, items)
    chunks: List[str] = list(pack.get("chunks") or [f"Look at {w1}.", f"I like {w2}.", f"Here is {w3}."])
    c1 = chunks[0]
    c2 = chunks[1] if len(chunks) > 1 else c1
    c3 = chunks[2] if len(chunks) > 2 else c2
    drills: List[str] = list(
        pack.get("drills")
        or [
            f'Card 1 ({w1}): T: "What is this?" -> Ls: "{c1}"',
            f'Card 2 ({w2}): T: "Look at this picture!" -> Ls: "{c2}"',
            f'Card 3 ({w3}): T: "Tell me about it!" -> Ls: "{c3}"',
        ]
    )
    drill_lines = "\n".join(drills)
    chant = pack.get("chant") or (
        f'"Hello, hello! Come and see! / Look at {w1} and {w2} with me! / '
        f'Clap for {w3}, point to {w4}, / Learning English — let\'s say more!"'
    )
    form1 = pack.get("form1") or f"[ Name: Amine | Topic: {clean_topic} | Key Item: {w1} | Detail: {w2} ]"
    form2 = pack.get("form2") or f"[ Name: Lina | Topic: {clean_topic} | Key Item: {w3} | Detail: {w4} ]"
    form3 = pack.get("form3") or f"[ Name: Yacine | Topic: {clean_topic} | Key Item: {w1} | Detail: {w3} ]"
    model_message = pack.get("model_message") or f"Hello! I am Amine. {c1} {c2}"
    tf_items = pack.get("tf_items") or (
        f"1) The speakers talk about {clean_topic}. (T/F)  2) They mention {w1}. (T/F)  3) They forget {w2}. (T/F)"
    )
    tf_key = pack.get("tf_key") or "1) True  2) True  3) False"
    detail_key = pack.get("detail_key") or f"Key items: {w1}, {w2}, {w3}"
    r_words = int(sec.get("reading_word_target", 30) or 30)
    w_words = int(sec.get("writing_word_target", 10) or 10)

    # 1. EXIT TICKET / FINAL FEEDBACK (5 mn -> 1 concise formative activity)
    if "exit ticket" in stage_lower:
        return (
            f"Activity 1 (Formative Check & Closure): Show 3 quick flashcards ({w1}, {w2}, {w3}) at the desks/door and praise every learner's effort.\n"
            f'T: "Before we finish, name one word or phrase you learnt today and show your smiley card!"\n'
            f'Ls: Each pupil produces one target item/chunk for "{clean_topic}" and holds up a green/amber/red smiley card.'
        )

    # 2. WARMER STAGES (Stage 1 of most sessions)
    if "i sing and have fun" in stage_lower:
        return (
            f"Activity 1 (Visual Flashcard Hook — NO written words): Greet pupils ('Good morning, class!') and pin picture flashcards ({vocab_preview}) on the board.\n"
            f"Activity 2 (Active Song Listening & TPR): Sing/play the rhythm chant twice while pointing to each picture card and clapping:\n"
            f"Song / Chant: {chant}\n"
            f"Activity 3 (Whole-Class Sing-Along & Mimes): Pupils stand, clap the beat, mime {w1}/{w2}/{w3}, and sing the chorus together.\n"
            f'T: "Stand up, clap on {w1} and {w2}, and sing with me!" | Ls: Sing aloud with gestures and receive warm verbal praise.'
        )
    if bp_id == "3ps-read-write" and stage_lower.startswith("stage 1"):
        return (
            f"Activity 1 (Finger Gym & Air Stroke Rhythm): Lead 1-minute finger stretches, then trace rhythmic vertical lines, horizontal lines, and circles in the air to a slow clap rhythm.\n"
            f'T: "Fingers up! Trace down-down, round-and-round with me: one, two, three!" | Ls: Trace large strokes in the air and on desks.\n'
            f"Activity 2 (Slate Pattern Warm-up & Vocab Recall): Learners draw 1 row of rhythmic strokes on lined slates and name 3 topic flashcards ({w1}, {w2}, {w3}) aloud."
        )
    if bp_id == "4ps-read-write" and stage_lower.startswith("stage 1"):
        return (
            f"Activity 1 (Posture, Grip & Paper-Tilt Check): Model upright sitting, relaxed tripod pencil grip, and slightly tilted copybook/slate positioning.\n"
            f'T: "Back straight, hold your marker gently, and tilt your slate! Show me ready hands!" | Ls: Adjust posture and grip.\n'
            f"Activity 2 (Pre-Cursive Wave & Loop Warm-up): Learners trace continuous connected loops (uuuu / llll) smoothly across their slates to warm up cursive joins."
        )
    if bp_id == "5ps-get-ready" and stage_lower.startswith("stage 1"):
        eval_pack = get_official_5ps_sequence_eval_pack(seq.get("id", ""))
        seq_lbl = eval_pack["sequence_title"] if eval_pack else clean_topic
        seq_cards = ", ".join((eval_pack["cards"][:4] if eval_pack else [w1, w2, w3, w4]))
        return (
            f"Activity 1 (Sequence Roadmap & Portfolio Check — 5 mn): Display 4 sequence-wide visuals ({seq_cards}) covering the whole sequence '{seq_lbl}', share the initial situation clearly, and have learners open their personal portfolios.\n"
            f'T: "Look at these pictures for {seq_lbl}! Today is \'I Get Ready\' — no marks, just show what you already know and keep your dated sheets in your portfolio so we can compare at the end of the sequence!"\n'
            f'Ls: Name familiar pictures aloud and take out their portfolio sheets.'
        )
    if "(warmer)" in stage_lower or stage_lower.startswith("stage 1: warm-up"):
        stage_mins = int(stage_spec.get("minutes", 10) or 10)
        if stage_mins <= 5:
            return (
                f"Activity 1 (Diagnostic Flashcard & Phonics Hook): Hold up 4 cards ({w1}, {w2}, {w3}, {w4}) for 2 seconds each for quick oral recall.\n"
                f'T: "Look closely! What is this? Sound it out together!"\n'
                f'Ls: Name each card chorally and clap syllables/target sounds ({phonics_target}) to activate prior knowledge for "{clean_topic}".'
            )
        return (
            f"Activity 1 (Diagnostic Flashcard Game — 'Quick Flash'): Hold up 4 cards ({w1}, {w2}, {w3}, {w4}) for 2 seconds each.\n"
            f'T: "Look closely! What is this? Sound it out together!"\n'
            f'Ls: Name each card chorally and clap syllables/target sounds ({phonics_target}).\n'
            f"Activity 2 (Oral Recall Check): Invite 3 volunteers to point to a card and name it aloud to activate prior knowledge for '{clean_topic}'."
        )

    # 3. 3PS & 4PS SESSION 1 — I LISTEN & REPEAT (STRICTLY ORAL)
    if "listen-repeat" in bp_id:
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Visual Context — STRICTLY NO WRITTEN TEXT): Introduce '{clean_topic}' using picture flashcards ({w1}, {w2}, {w3}, {w4}), realia, and mimes only.\n"
                f"Activity 2 (Listening Script — 2 Clear Passes): Read/play the dialogue with expressive gestures:\n"
                f"Listening Script: {script}\n"
                f"Activity 3 (Oral Meaning Check): Ask 3 short yes/no and wh- questions using visuals:\n"
                f'T: "Point to {w1}! Is this {w2}? Show me {w3}!" | Ls: Point to flashcards, mime, and reply orally ("Yes!" / "No!").'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Choral -> Group -> Pair Flashcard Drilling): Hold up picture pairs and drill target chunks with puppets (Team A asks, Team B answers, then swap):\n"
                f"{drill_lines}\n"
                f"Activity 2 (Oral Phonemic Awareness — {phonics_target}, NO written text): Pronounce cue words slowly tapping fingers per sound; pupils stand & clap ONLY when they hear the target sound (distractors: pen, bag).\n"
                f"Activity 3 (Echo Pronunciation Practice): Teacher whispers or mimes a chunk ({w1}, {w2}, {w3}); teams echo cleanly with supportive teacher praise."
            )

    # 4. 3PS & 4PS SESSION 2 — I READ & DISCOVER
    if "read-discover" in bp_id and grade in ("3PS", "4PS"):
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Left-to-Right Finger Tracking & Phonics): Display word cards ({w1}, {w2}, {w3}) and track left-to-right "
                f"focusing strictly on letter sounds ({phonics_target}), NOT letter names and NO sight words.\n"
                f"Activity 2 (Segmentation & Blending Drill): Model breaking target words sound-by-sound on board ({w1}, {w2}, {w3}), then blend aloud with pupils.\n"
                f"Activity 3 (Short Text Discovery — ~{r_words} words): Guide decoding of the reading card:\n"
                f'Reading Text: "{passage}"\n'
                f'T: "Put your finger under the first word. Sound it out together!" | Ls: Track and decode in pairs.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (VAKT Meaning Confirmation): Match decoded words ({w1}, {w2}, {w3}, {w4}) to pictures and actions without translation.\n"
                f"Activity 2 (Word & Sentence Strip Matching): Pairs match 4 word/sentence strips to pictures in 4 minutes:\n"
                f"Task 1: Match Strips A-D to Pictures 1-4: A) {w1}  B) {w2}  C) {c1}  D) {c2}\n"
                f"Answer Key: A -> Picture 1 ({w1}) | B -> Picture 2 ({w2}) | C -> Picture 3 ({c1}) | D -> Picture 4 ({c2})\n"
                f"Activity 3 (Peer Reading Check): Pairs read 2 matched strips aloud with supportive peer and teacher feedback.\n"
                f'T: "Point to Strip C and read it aloud to your partner!" | Ls: Track left-to-right and read "{c1}" aloud.'
            )

    # 5. 4PS SESSION 3 — I READ & ENJOY (STRUCTURED GAMES)
    if bp_id == "4ps-read-enjoy":
        j1, j2, j3, j4 = _scramble_word(w1), _scramble_word(w2), _scramble_word(w3), _scramble_word(w4)
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Game Selection & Clear Rules): Introduce two inclusive reading games: 'Board Race' and 'Word Jumble Race'.\n"
                f"Game Rules: Teams line up calmly; 1 runner per turn reads a cue card, races to circle/build the word, and passes the marker.\n"
                f"Activity 2 (Volunteer Demonstration): Run 1 slow practice round with 2 pupils so every learner understands turn-taking and safety.\n"
                f'T: "Watch Amine and Lina! Read the card first, walk fast — no running — circle the word, and pass the marker! Ready?" | Ls: "Yes, teacher!"'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Game 1 — Board Race Reading): Teacher calls out picture clues for {w1}, {w2}, {w3}, and {w4}; runners find and read the matching board card aloud.\n"
                f"Activity 2 (Game 2 — Word Jumble Race): Teams unscramble 4 jumbled topic words on desks in 6 minutes:\n"
                f"Jumbled Words: 1) {j1}   2) {j2}   3) {j3}   4) {j4}\n"
                f"Answer Key: 1) {w1}   2) {w2}   3) {w3}   4) {w4}\n"
                f"Activity 3 (Game 3 — Mini-Pictionary & Pronunciation Check): Volunteers draw {w1} or {w2} while teams read & pronounce the matching card aloud with peer applause.\n"
                f'T: "Team A, read your unscrambled word aloud clearly!" | Ls: Read "{w1}" and "{w2}" aloud together.'
            )

    # 6. 3PS SESSION 3 — I READ & WRITE (PRINT ONLY)
    if bp_id == "3ps-read-write":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Board Line Zones — Sky, Grass, Earth): Draw 4 handwriting lines on the center board and introduce "
                f"PRINT/script letter formation ({phonics_target}) — lowercase first, then UPPERCASE (NO cursive).\n"
                f"Activity 2 (Step-by-Step Stroke Modelling): Teacher traces large print letters slowly while counting strokes aloud.\n"
                f"Activity 3 (Air & Desk Tracing): Ls trace the shapes in the air and on desks with fingers before touching markers.\n"
                f'T: "Start at the top line, go straight down to the grass line — one, two! Trace it in the air with me!" | Ls: Count strokes and trace in the air.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Guided Slate Practice): Learners write target print letters and 3 short words ({w1}, {w2}, {w3}) on lined slates; "
                f"teacher circulates checking sizing, spacing, and alignment.\n"
                f"Activity 2 (Independent Copybook Print Task): Pupils trace and copy 2 target words ({w1}, {w2}) and 1 short print sentence "
                f"('{c1}') checking capital letters and English '?' / '.' orientation (no free essay writing).\n"
                f"Activity 3 (Neatness Showcase): Learners hold up neatly aligned slates for supportive peer thumbs-up feedback.\n"
                f'T: "Hold up your slates! Check your capital letter and finger space between words!" | Ls: Show slates and self-check alignment.'
            )

    # 7. 4PS SESSION 4 — I READ & WRITE (FORM COMPLETION IN CURSIVE)
    if bp_id == "4ps-read-write":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Session 2 Text Aloud Review): Re-display the Session 2 reading poster:\n"
                f'Reading Text: "{passage}"\n'
                f"Activity 2 (Word Bank Extraction): Learners read aloud in chunks and circle key words ({vocab_preview}) on the board for their form.\n"
                f'T: "Read line 2 together and circle the key words we need for our form!" | Ls: Read aloud and point to {w1}, {w2}, and {w3}.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Topic Form Presentation): Display a large 'My {clean_topic} Card' model form on the center board:\n"
                f"Model Form: {form1}\n"
                f"Word Bank: {vocab_preview}\n"
                f'Activity 2 (Field Comprehension Check): T: "Look at each box! What do we write in the first box? Where do we put {w1}?" | Ls: Point to each field and answer orally.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Cursive Join Demo): Model connected/joined (cursive) strokes for 3 Word Bank items ({w1}, {w2}, {w3}) on board lines (tall, short, and descender alignment).\n"
                f"Activity 2 (Individual Form Completion in Cursive): Learners select words from the Word Bank to complete their own 4-field form "
                f"in joined cursive handwriting (NOT free paragraph composition) while teacher monitors posture and joins.\n"
                f"Activity 3 (Partner Alignment Check): Pairs compare spacing and neatness and give supportive thumbs-up feedback.\n"
                f'T: "Keep your letters joined smoothly on the base line — check your partner\'s capital letters!" | Ls: Compare forms and give thumbs-up feedback.'
            )

    # 8. 3PS & 4PS PLAY ROLES (STRICTLY ORAL)
    if "play-roles" in bp_id:
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Model Dialogue with Puppets/Props — STRICTLY ORAL): Act out the 4-line communicative scene:\n"
                f"Listening Script: {script}\n"
                f"Activity 2 (Scaffolded Rehearsal): Pair learners as Speaker A & Speaker B using picture cue cards and props "
                f"(focus on natural chunks and intonation, zero explicit grammar correction).\n"
                f'T: "Speaker A, hold your picture card and start with a smile! Speaker B, answer clearly!" | Ls: Rehearse in pairs and swap roles.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Classroom Mini-Stage): 4–5 volunteer pairs perform the dialogue with props and gestures.\n"
                f"Activity 2 (Active Audience Task): Listening pupils hold up thumbs-up cards whenever they hear {w1} or {w2}.\n"
                f"Activity 3 (Supportive Peer Feedback): Performers and attentive listeners receive warm applause and thumbs-up feedback.\n"
                f'T: "Bravo, Amine and Lina! Audience, what words did you hear?" | Ls: Raise thumbs-up cards and say "{w1}" and "{w2}!"'
            )

    # 9. 5PS — I GET READY (INITIAL PORTFOLIO DIAGNOSTIC — SHARED KS3 PP. 73-79 SEQUENCE PACK)
    if bp_id == "5ps-get-ready":
        eval_pack = get_official_5ps_sequence_eval_pack(seq.get("id", ""))
        ev_script = eval_pack["listening_script"] if eval_pack else script
        ev_ctx = eval_pack["listening_context"] if eval_pack else f"Context for {clean_topic}."
        ev_lt1 = eval_pack["listening_task1"] if eval_pack else f"Task 1: Listen and circle True or False: {tf_items}"
        ev_lt2 = eval_pack["listening_task2"] if eval_pack else "Task 2: Match the spoken clues to the correct picture."
        ev_lkey = eval_pack["listening_key"] if eval_pack else tf_key
        ev_reading = eval_pack["reading_text"] if eval_pack else passage
        ev_rt1 = eval_pack["reading_task1"] if eval_pack else f"Task 1: Choose the best title for {clean_topic}."
        ev_rt2 = eval_pack["reading_task2"] if eval_pack else "Task 2: Complete the details table from the text."
        ev_rkey = eval_pack["reading_key"] if eval_pack else detail_key
        ev_form = eval_pack["writing_form"] if eval_pack else form1
        ev_wprompt = eval_pack["writing_prompt"] if eval_pack else f"Write a short ~{w_words}-word message from the form."
        ev_wmodel = eval_pack["model_message"] if eval_pack else model_message
        ev_rw = int(eval_pack["reading_word_target"]) if eval_pack else r_words
        ev_ww = int(eval_pack["writing_word_target"]) if eval_pack else w_words

        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Initial Listening Script — 2 Clear Passes, {eval_pack['guide_pages'] if eval_pack else 'KS3'}): Introduce the context ({ev_ctx}) and read the official sequence listening script twice clearly:\n"
                f"Listening Script: {ev_script}\n"
                f"Activity 2 (Initial Listening Tasks — Ungraded Portfolio Baseline): Learners complete the official listening tasks independently on their portfolio sheets:\n"
                f"{ev_lt1}\n"
                f"{ev_lt2}\n"
                f"Answer Key (Teacher Diagnostic Reference): {ev_lkey}\n"
                f'T: "Listen carefully twice and complete Tasks 1 and 2 on your own — remember, no marks today!" | Ls: Listen and record their initial answers on portfolio sheets.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Initial Silent & Aloud Reading — ~{ev_rw} words): Learners read the official sequence text silently for familiarization, then 2 volunteers read aloud to check initial decoding:\n"
                f'Reading Text: "{ev_reading}"\n'
                f"Activity 2 (Overall-Idea Check): Learners complete the official overall-idea task on their portfolio sheet:\n"
                f"{ev_rt1}\n"
                f"Activity 3 (Specific-Details Check): Learners complete the official detail-finding task on their portfolio sheet:\n"
                f"{ev_rt2}\n"
                f"Answer Key (Teacher Diagnostic Reference): {ev_rkey}\n"
                f'T: "Read silently first, then do Tasks 1 and 2 on your portfolio sheet!" | Ls: Read and record initial answers.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Form-to-Message Prompt Check): Display the official sequence writing form/map/chart and clarify the prompt orally:\n"
                f"Model Form: {ev_form}\n"
                f"Task 1: {ev_wprompt}\n"
                f"Activity 2 (Initial ~{ev_ww}-Word Message Drafting): Learners individually read the form/chart and write a short initial ~{ev_ww}-word message on their portfolio sheet (no marks):\n"
                f'Model Message (Teacher Reference): "{ev_wmodel}"\n'
                f"Activity 3 (Portfolio Filing & Encouragement): Learners sign, date, and file all 3 answer sheets safely in personal portfolios to compare against the exact same tasks in 'I Check My Progress'.\n"
                f'T: "Place your dated sheets safely in your portfolio — at the end of the sequence you will re-do these exact tasks and see how much you learned!" | Ls: File sheets neatly in portfolios.'
            )

    # 10. 5PS — I LISTEN AND INTERACT
    if bp_id == "5ps-listen-interact":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Picture Walk & Think-Pair-Share): Display 3 visuals showing {w1}, {w2}, and {w3}; "
                f"pupils think silently for 30 seconds, share their initial guess with a partner, then share with the class.\n"
                f'T: "Look at the picture! Who do you see? What are they talking about?" | Ls: Describe visuals and share initial guesses.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (First Listening Pass & Guess Check): Read/play the script once clearly while pupils verify their initial guesses with green/red self-check cards:\n"
                f"Listening Script: {script}\n"
                f'T: "Did your initial guess match? Show your green or red card!" | Ls: Raise self-check cards and confirm orally.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Multi-Pass Listening & Single Overall-Idea Task — KS3 p. 32): Play/read the script twice more with clear mimes (multiple listenings mandatory) and run ONE unambiguous True/False task:\n"
                f"Task 1: Listen and circle True or False: {tf_items}\n"
                f"Answer Key: {tf_key} (encourage self-correction before confirming).\n"
                f'T: "Listen one more time to verify item 2! Hold up True or False!" | Ls: Check answers and justify orally.'
            )
        if "stage 5" in stage_lower:
            return (
                f"Activity 1 (Personalized Pair Info-Gap): Pupils ask their partner 2 real-life questions modelled on the dialogue ({drills[0].split('T: ')[-1].split(' ->')[0]}) and note answers.\n"
                f'T: "Ask your partner about {w1} and {w2}! Listen carefully and take turns!" | Ls: Interview each other in pairs.\n'
                f"Activity 2 (Mini-Report & Peer Feedback): 3 pairs present their partner's answer aloud with supportive teacher praise."
            )

    # 11. 5PS — I LISTEN AND DISCOVER
    if bp_id == "5ps-listen-discover":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Listening Script Recall): Re-read 2 key lines from the familiar dialogue:\n"
                f"Listening Script: {script}\n"
                f"Activity 2 (Oral Leading Questions — Implicit Discovery, ZERO grammar labels): Guide pupils to notice word order and natural chunks through oral Q&A:\n"
                f'Question Cards: 1) Who is speaking? -> "Amine and Meriem." | 2) What key words do they use? -> "{w1} and {w2}." | 3) Listen to the chunk: "{c1}" — which word comes first?\n'
                f'T: "Listen to my voice! Does it go up or down on the question? Repeat the chunk!" | Ls: Notice word order & intonation orally.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Phase 1 Controlled — Finger Word Boundaries & Hand Intonation): Model 3 concrete target chunks counting each word on fingers and sweeping hand up/down for intonation:\n"
                f'Card 1: "{c1}" | Card 2: "{c2}" | Card 3: "{c3}"\n'
                f"Activity 2 (Phase 2 Guided Substitution Drill): Hold up picture cue cards ({w1}, {w2}, {w3}); pairs substitute new words into the frame exchange:\n"
                f"{drill_lines}"
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Personalized Real-Life Role-Play): Pairs invent a 3-turn exchange about their own lives in the context of {clean_topic}.\n"
                f'T: "Act out your own 3-turn exchange with your partner!" | Ls: Perform short personalized exchanges.\n'
                f"Activity 2 (Supportive Feedback): Teacher gives gentle immediate recasts against fossilization and praises clear exchanges."
            )

    # 12. 5PS — I READ AND UNDERSTAND
    if bp_id == "5ps-read-understand":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Topic Illustrations & Peer Guessing — 5 mn): Display pictures of {w1} and {w2}; pairs describe colours/people/actions and share a 1-sentence initial guess.\n"
                f'T: "Look at the picture! What can you see? Who is this?" | Ls: Share a brief initial guess with their partner.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Silent Reading Verification & Cross-Check — 5 mn): Learners read the ~{r_words}-word text silently for 2 minutes, then cross-check their guesses with the class:\n"
                f'Reading Text: "{passage}"\n'
                f'T: "Did your initial guess match the text?" | Ls: Confirm orally in pairs and whole class.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Phase 1 Decoding & Meaningful Chunking): Teacher reads '{passage}' aloud with natural phrasing; pupils follow silently, "
                f"then 4 learners read aloud in meaningful chunks (focus on comprehension & phonics '{phonics_target}', NOT reading speed).\n"
                f"Activity 2 (Phase 2 Overall-Idea Task — 1 Activity): Circle the best title: A) My School Bag  B) {clean_topic}  C) Numbers 1–20.\n"
                f"Activity 3 (Phase 2 Specific-Details Task — 1 Activity + Process Check): Complete the table [ Who/Where: ____ | Key Details: ____ , ____ ].\n"
                f'T: "How did you find {w1}? Show me the exact line!" | Answer Key: Title B; {detail_key}.'
            )
        if "stage 5" in stage_lower:
            return (
                f"Activity 1 (Real-Life Oral Connection): Pairs ask each other 1 personalized question using the model drill ({drills[0].split('T: ')[-1].split(' ->')[0]}) and share 1 sentence with their group.\n"
                f'T: "Tell your group about your partner!" | Ls: Share 1 real-life sentence aloud.\n'
                f"Activity 2 (Peer Encouragement): Teacher praises clear chunked reading and respectful pair cooperation."
            )

    # 13. 5PS — I READ AND DISCOVER
    if bp_id == "5ps-read-discover":
        g1_sent = re.sub(re.escape(w1), "________", c1, count=1, flags=re.IGNORECASE)
        if "________" not in g1_sent:
            g1_sent = f"________ ({c1.split()[0]} ...)"
            g1_ans = c1.split()[0]
        else:
            g1_ans = w1
        g2_sent = re.sub(re.escape(w2), "________", c2, count=1, flags=re.IGNORECASE)
        if "________" not in g2_sent:
            last_word = c2.rstrip(".!?").split()[-1]
            g2_sent = c2.replace(last_word, "________", 1)
            g2_ans = last_word
        else:
            g2_ans = w2
        anag1 = _scramble_sentence(c1)
        anag2 = _scramble_sentence(c2)
        word_bank_items = list(dict.fromkeys([g2_ans, w3, g1_ans, w4, w2]))[:4]
        word_bank_str = ", ".join(word_bank_items)
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Reading Text Recall): Display the short text on the center board:\n"
                f'Reading Text: "{passage}"\n'
                f"Activity 2 (Question Cards — Implicit Discovery, ZERO grammar labels): Use Question Cards to highlight word boundaries, capital letters, punctuation, and natural chunks:\n"
                f'Question Cards: 1) Who is in the text? -> Check the first sentence. | 2) What key words appear? -> "{w1}, {w2}, {w3}." | 3) Notice "{c1}" — where is the capital letter and full stop?\n'
                f'T: "Look at Card 1 and Card 3! Which word comes first? Point to the full stop!" | Ls: Point to board chunks and answer orally.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Phase 1 Controlled — Picture-Prompt Drilling): Show flashcards ({w1}, {w2}, {w3}); teams produce accurate full-sentence responses.\n"
                f'T: "Look at the card! Say the full sentence together!" | Ls: "{c1} {c2}"\n'
                f"Activity 2 (Phase 2 Guided — Gap-Fill & Sentence Anagrams): Groups complete 2 gap-fill sentences using the Word Bank and unscramble 2 sentence anagrams:\n"
                f"Word Bank: {word_bank_str}\n"
                f"Task 1 (Gap-Fill): 1) {g1_sent}   2) {g2_sent}\n"
                f"Task 2 (Anagrams): 1) {anag1}   2) {anag2}\n"
                f"Answer Key: Gap-Fill: 1) {g1_ans}  2) {g2_ans} | Anagrams: 1) {c1}  2) {c2}"
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Info-Gap & Role-Play): Pairs complete missing details on two split cue cards using target questions:\n"
                f"Model Form: Card A {form1} <-> Card B {form2}\n"
                f'T: "Ask your partner to find the missing details on Card B!" | Ls: Exchange questions and answers in pairs.\n'
                f"Activity 2 (Immediate Feedback Against Fossilization): Teacher circulates with gentle recasts and encouraging verbal feedback."
            )

    # 14. 5PS — I LEARN AND ENJOY
    if bp_id == "5ps-learn-enjoy":
        anag1 = _scramble_sentence(c1)
        anag2 = _scramble_sentence(c2)
        return (
            f"Activity 1 (Easy — 'Snap! & Slap the Board' British Spelling): Teams race to slap correct British-English spelling cards ({w1}, {w2}, {w3}, {w4}).\n"
            f"Activity 2 (Medium — 'Sentence Anagram Relay'): Groups reorder 2 cut-up sentence strips in 6 minutes:\n"
            f"Task 1 (Anagrams): 1) {anag1}   2) {anag2}\n"
            f"Answer Key: 1) {c1}   2) {c2}\n"
            f"Activity 3 (Challenge — 'Dictation Race & Phonics Hunt'): Teacher models pronunciation clearly before learners write 3 dictated items ({w1}, {w2}, {w3}) on slates with immediate supportive feedback.\n"
            f'T: "Listen twice before writing on your slate: 1) {w1}, 2) {w2}, 3) {w3}! Show slates on three!" | Ls: Write neatly and hold up slates for immediate feedback.'
        )

    # 15. 5PS — I LEARN TO WRITE (COOPERATIVE)
    if bp_id == "5ps-learn-to-write":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Model Form, Model Message & Goal Check — 5 mn): Display a completed sample form alongside its ~{w_words}-word message and clarify how each note becomes a simple linked sentence:\n"
                f"Model Form: {form1}\n"
                f'Model Message: "{model_message}"\n'
                f'T: "Look at how each box in the form turns into one clear sentence!" | Ls: Match each form note to its sentence.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Phase 1 Modelling for Imitation): Display Form #2 on the board and elicit each sentence orally before writing it together:\n"
                f"Form #2: {form2}\n"
                f'T: "Look at box 1 of Form #2! How do we start our first sentence with a capital letter?" | Ls: Dictate each sentence to the teacher on the board.\n'
                f"Activity 2 (Phase 2 Small-Group Cooperative Drafting & Linking): Pairs run Q&A on Form #3, then groups of 4 draft a ~{w_words}-word message (writing for reinforcement) with capital letters and full stops while teacher fades support:\n"
                f"Form #3: {form3}\n"
                f"Activity 3 (Phase 3 Group Proofreading & Editing): Groups self-check capitalization, full stops, British spelling, and word order before copying neatly."
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Classroom Gallery Walk): Groups post their finished messages on the wall; teams rotate to read peers' work.\n"
                f'T: "Read your classmates\' posters and find one neat sentence!" | Ls: Circulate and give peer feedback.\n'
                f"Activity 2 (Aloud Showcase): 3 groups read their edited messages aloud to the class with warm peer applause."
            )

    # 16. 5PS — I WRITE (INDIVIDUAL)
    if bp_id == "5ps-write":
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Diagnostic Recall & Individual Form Prompt Check — 5 mn): Recall the 3 writing steps from 'I Learn to Write' and verify every field of the target form orally:\n"
                f"Model Form: {form1}\n"
                f'T: "What information goes in box 1? Remember capital letters and full stops!" | Ls: Identify each field aloud.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Individual Drafting): Each pupil transforms the form notes into a short ~{w_words}-word message in their copybook while teacher monitors and collects 3 anonymous sample mistakes on sticky notes.\n"
                f"Activity 2 (Silent Self-Proofreading): Learners re-read their own draft checking 4 points: capital letters, full stops, spelling of {w1}/{w2}, and word order.\n"
                f"Activity 3 (Board Peer Assessment & Final Editing): Write 3 anonymous board samples; class spots and fixes errors together, then pupils edit their final copy:\n"
                f'Board Samples: 1) "i am amine" (capital I & Name) | 2) missing full stop at end of sentence | 3) spelling check on "{w1}"\n'
                f'Model Message: "{model_message}"\n'
                f'T: "Spot the missing capital letter in Sample 1! Now check and polish your own message!" | Ls: Correct board samples orally and edit final copy.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Aloud Presentation): 4 learners read their final edited message clearly.\n"
                f'T: "Listen to your classmate! Show green or smiley cards if the message is clear!" | Ls: Read aloud and listen respectfully.\n'
                f"Activity 2 (Peer Appreciation): Peers raise smiley, thumbs-up, or traffic-light cards to appreciate clear messages."
            )

    # 17. 5PS — I CHECK MY PROGRESS (PORTFOLIO EVALUATION & PAUSE PREP — IDENTICAL KS3 PP. 73-79 SEQUENCE PACK)
    if bp_id == "5ps-check-progress":
        eval_pack = get_official_5ps_sequence_eval_pack(seq.get("id", ""))
        ev_script = eval_pack["listening_script"] if eval_pack else script
        ev_ctx = eval_pack["listening_context"] if eval_pack else f"Context for {clean_topic}."
        ev_lt1 = eval_pack["listening_task1"] if eval_pack else f"Task 1: Listen and circle True or False: {tf_items}"
        ev_lt2 = eval_pack["listening_task2"] if eval_pack else "Task 2: Match the spoken clues to the correct picture."
        ev_lkey = eval_pack["listening_key"] if eval_pack else tf_key
        ev_reading = eval_pack["reading_text"] if eval_pack else passage
        ev_rt1 = eval_pack["reading_task1"] if eval_pack else f"Task 1: Choose the best title for {clean_topic}."
        ev_rt2 = eval_pack["reading_task2"] if eval_pack else "Task 2: Complete the details table from the text."
        ev_rkey = eval_pack["reading_key"] if eval_pack else detail_key
        ev_form = eval_pack["writing_form"] if eval_pack else form1
        ev_wprompt = eval_pack["writing_prompt"] if eval_pack else f"Write a short ~{w_words}-word message from the form."
        ev_wmodel = eval_pack["model_message"] if eval_pack else model_message
        ev_rw = int(eval_pack["reading_word_target"]) if eval_pack else r_words
        ev_ww = int(eval_pack["writing_word_target"]) if eval_pack else w_words

        if "stage 1" in stage_lower:
            return (
                f"Activity 1 (Portfolio Retrieval & Same 'I Get Ready' Listening Script — 2 Passes, {eval_pack['guide_pages'] if eval_pack else 'KS3'}): Learners retrieve their 'I Get Ready' sheets from personal portfolios; teacher re-introduces the exact same listening context ({ev_ctx}) and reads the exact same sequence script twice:\n"
                f"Listening Script: {ev_script}\n"
                f"Activity 2 (Same Listening Evaluation Tasks): Learners re-complete the exact same listening tasks independently to measure sequence progress:\n"
                f"{ev_lt1}\n"
                f"{ev_lt2}\n"
                f"Answer Key: {ev_lkey}\n"
                f'T: "Listen calmly twice and re-do the exact same Tasks 1 and 2 from \'I Get Ready\' — show everything you learnt during this sequence!" | Ls: Complete Tasks 1 and 2 independently.'
            )
        if "stage 2" in stage_lower:
            return (
                f"Activity 1 (Same 'I Get Ready' Reading Text — ~{ev_rw} words): Learners read the exact same sequence evaluation text silently, then 3 volunteers read aloud to assess decoding progress:\n"
                f'Reading Text: "{ev_reading}"\n'
                f"Activity 2 (Same Overall-Idea & Detail-Finding Tasks): Learners re-complete the exact same two reading comprehension tasks independently:\n"
                f"{ev_rt1}\n"
                f"{ev_rt2}\n"
                f"Answer Key: {ev_rkey}\n"
                f'T: "Read carefully and underline the exact words in the text that prove your answers!" | Ls: Complete Tasks 1 and 2 independently.'
            )
        if "stage 3" in stage_lower:
            return (
                f"Activity 1 (Same 'I Get Ready' Form / Map / Chart Prompt): Re-display the exact same sequence writing form/map/chart and verify the prompt briefly:\n"
                f"Model Form: {ev_form}\n"
                f"Task 1: {ev_wprompt}\n"
                f"Activity 2 (Independent ~{ev_ww}-Word Message Production): Learners apply all sequence resources (capitalization, punctuation, spelling, word order, joined handwriting) to produce their final ~{ev_ww}-word message:\n"
                f'Model Message: "{ev_wmodel}"\n'
                f'T: "Write clear, accurate sentences from the form — check capital letters, full stops, and spelling!" | Ls: Draft and self-check their final short message.'
            )
        if "stage 4" in stage_lower:
            return (
                f"Activity 1 (Portfolio Comparison vs. 'I Get Ready' & Sample Collection): Teacher collects sheets, compares each learner's final work against their dated 'I Get Ready' baseline, and sorts samples into 3 groups for the upcoming 2-hour Pause remediation:\n"
                f"Pause Rubric: Fast (accurate decoding & full ~{ev_ww}-word message -> enrichment) | Average (minor spelling/punctuation -> guided practice) | Slow (word-order/decoding gaps -> targeted phonics & scaffolding).\n"
                f"Activity 2 (Supportive Progress Feedback): Celebrate learners' visible growth across the whole sequence from 'I Get Ready' to 'I Check My Progress'.\n"
                f'T: "Compare today\'s sheet with your \'I Get Ready\' sheet — look how much you learnt in this sequence! Well done, everyone!" | Ls: File work in portfolios and show smiley confidence cards.'
            )

    # Fallback enriched procedure for any unmatched stage
    return (
        f"Activity 1 (Guided Presentation — '{clean_topic}'): {stage_spec['procedure']}\n"
        f"Target Lexis & Chunks: {vocab_preview} | {c1}\n"
        f'T: "Let\'s practice together!" | Ls: Work in {stage_spec["interaction"]} using flashcards and slates with supportive teacher feedback.'
    )


def build_system_prompt(
    grade: str,
    sequence_id: str,
    section_id: str,
    session_id: str,
    topic: str,
) -> Tuple[str, str]:
    """
    Build the authoritative system prompt and user prompt encoding the extracted
    Algerian Didactic Guide rules and strict JSON output schema.
    """
    g = normalize_grade(grade)
    meta = get_grade_meta(g)
    duration_minutes = int(meta["session_duration_minutes"])
    seq = get_sequence_by_id(g, sequence_id)
    sec = get_section_by_id(g, sequence_id, section_id)
    bp = get_session_blueprint(g, session_id)
    clean_topic = (topic or "").strip() or sec["title"]

    constraints = PEDAGOGICAL_CONSTRAINTS["COMMON"] + PEDAGOGICAL_CONSTRAINTS[g]
    is_oral_only = bp["id"].endswith("listen-repeat") or bp["id"].endswith("play-roles")
    is_reading_only_3ps = bp["id"] == "3ps-read-discover"
    session_phonics = (
        _oral_phonics_only(sec["phonics_target"], strip_spelling=is_oral_only)
        if (is_oral_only or is_reading_only_3ps)
        else sec["phonics_target"]
    )
    session_objective_line = _build_session_objective(g, bp, sec, clean_topic)
    clean_vocab_list = _extract_vocab_items(sec, clean_topic)

    stage_lines: List[str] = []
    for i, s in enumerate(bp["stages"]):
        min_a, max_a, act_note = get_didactic_stage_activity_spec(s)
        count_lbl = f"{min_a}" if min_a == max_a else f"{min_a}-{max_a}"
        stage_lines.append(
            f"  {i + 1}. {s['stage']} ({s['minutes']} mn) | Didactic Guide Activities: {count_lbl} ({act_note}) | "
            f"Interaction: {s['interaction']} | Materials/Competency: {s['competency_materials']}\n"
            f"     Didactic Objective & Method (DO NOT PARAPHRASE — expand into real verbatim classroom content): {s['procedure']}"
        )
    stages_guide = "\n".join(stage_lines)

    system_prompt = (
        f"You are a senior Algerian Ministry of National Education (CNP) Primary School English "
        f"Inspector & Master Teacher designing an inspector-approved, walk-into-class {duration_minutes}-minute lesson plan.\n"
        f"Grounded strictly in:\n"
        f"- {meta['guide_title']} ({meta['guide_year']}) | Level: {meta['label']}\n"
        f"- Project: {meta['project_title']}\n"
        f"- Handwriting & Writing Rule: {meta['handwriting_style']}\n\n"
        f"OBJECTIVE-FIRST BACKWARD DESIGN (LOCKED PRIMARY RULE):\n"
        f"- The exact official Ministry Session Objective provided in the user prompt is LOCKED. Keep `header.session_objectives` faithful to it, and conceive EVERY stage (Warmer -> Install Resources -> Assessment) specifically so learners demonstrably achieve and get assessed on THAT exact Session Objective.\n\n"
        f"MANDATORY DIDACTIC CONSTRAINTS (KS1 2023 & KS3 2024):\n"
        + "\n".join(f"- {c}" for c in constraints)
        + "\n"
        + (
            "- YEAR 3 (3PS — KS1 2023) IRON LAWS: Strictly oral Session 1 & Session 4 (ZERO written text on board, ZERO slates, ZERO handwriting); "
            "Session 2 ('I Read & Discover') uses decoding strategies only (segmentation, blending, chunking, meaning — NO sight words, NO letter names); "
            "Session 3 ('I Read & Write') uses PRINT/script handwriting ONLY by official letter-formation families preceded by rhythmic stroke patterns (NO cursive, NO free essays).\n"
            if g == "3PS"
            else (
                "- YEAR 4 (4PS — KS1 2023) IRON LAWS: Strictly oral Session 1 & Session 5 (ZERO written text on board, ZERO slates); "
                "Session 2 ('I Read & Discover') decodes ~30w (Seq 1-2) / ~35w (Seq 3-4) / ~40w (Seq 5) texts + target sounds (NO sight words); "
                "Session 3 ('I Read & Enjoy') runs structured inclusive reading games (Board Race, Word Jumble Race, Pictionary) with rules explained and demonstrated beforehand; "
                "Session 4 ('I Read & Write') reviews Session 2 text and completes a topic-related form in connected (cursive) handwriting (NOT free essays).\n"
                if g == "4PS"
                else "- YEAR 5 (5PS — KS3 2024) IRON LAWS: Strictly 45 minutes total; 'I Listen & Interact' requires visual anticipation, multiple listenings, ONE unambiguous overall-idea task, and personalized oral follow-up; "
                "'I Listen & Discover' & 'I Read & Discover' teach structures implicitly in context (finger word boundaries, hand intonation, Question Cards, Picture Prompt / Substitution / Gap-Fill / Sentence Anagram — ZERO grammar metalanguage); "
                "'I Read & Understand' decodes ~20w/30w/40w texts fluently in meaningful chunks (comprehension, NOT speed) with 1 overall-idea task + 1 specific-details task + process check ('How did you find it?'); "
                "'I Learn & Enjoy' targets British-English spelling, punctuation, word order, and phonemic awareness (adding/deleting sounds & syllables) via graded games; "
                "'I Learn to Write' (small-group cooperative) & 'I Write' (individual + self-proofread + anonymous board peer-assessment + edit) are writing for reinforcement (form notes -> ~10w/15w/20w message in joined handwriting — NOT free essays); "
                "'I Get Ready' & 'I Check My Progress' file dated portfolio sheets for 2-hour Pause remediation.\n"
            )
        )
        + "\nDIDACTIC-GUIDE-DRIVEN ACTIVITY DESIGN & OBJECTIVE COHERENCE (CRITICAL):\n"
        "- EVERY SINGLE STAGE must directly build learners toward achieving the Session Objective using the section's exact Target Vocabulary, Target Language Chunks, and Target Phonics.\n"
        "- STRICT ANTI-PARAPHRASE RULE: NEVER write vague meta-descriptions or reworded Didactic Guide steps (e.g., FORBIDDEN: 'T introduces vocabulary with flashcards', 'Play/sing the song', 'T asks comprehension questions', 'Learners complete gap-fill sentences', 'Learners unscramble sentences'). A teacher must be able to walk straight into class and teach EVERY word, task, and answer directly from your lesson plan without inventing anything.\n"
        "- QUALITY CONTRAST EXAMPLE:\n"
        "  * BAD (REJECTED): 'Activity 1: T shows pictures of school subjects and drills vocabulary. Activity 2: Learners ask and answer questions.'\n"
        '  * GOOD (REQUIRED): \'Activity 1 (Listening Dialogue — 2 Passes with Puppets): Hold up Amine & Lina puppets and picture timetable (NO written text).\\nListening Script: Amine: "Hello, Lina! When do we have Arabic?" | Lina: "On Sunday! And we have English on Monday." | Amine: "When do we have Maths?" | Lina: "On Tuesday!"\\nActivity 2 (Oral Check & Flashcard Drilling):\\n1) Card (Arabic + Sunday): T: "When do we have Arabic?" | Ls: "On Sunday!"\\n2) Card (English + Monday): T: "When do we have English?" | Ls: "On Monday!"\'\n'
        "- DO NOT force a fixed number of activities (such as 3 activities) in every stage! Automatically match the exact number of numbered activities ('Activity 1 (...): ...', etc.) to each stage's Didactic Guide budget and duration listed in the user prompt:\n"
        "  * 5-minute stages (Warm-up, Exit Ticket, Pre-reading, Checking Guesses, Pre-write) and single-task stages (e.g., Listening for Overall Idea): strictly 1 focused classroom activity.\n"
        "  * 8-12 minute stages (Presentation/Discovery, Communicative Practice, Follow-up, Post-write): 1 to 2 focused activities.\n"
        "  * 15-30 minute multi-phase core stages (Install Resources, Mechanical Practice, Reading Decoding+Comprehension, Cooperative/Individual Writing, Graded Games): 2 to 3 (or 4 when prescribed by the Guide) progressive activities matching the Guide's exact phases.\n"
        "- REQUIRED VERBATIM CLASSROOM CONTENT PER STAGE TYPE:\n"
        "  * Song / Chant stages ('I Sing & Have Fun'): write the actual 4-6 line child-friendly song/chant lyrics using target words + exact TPR mimes, AND include a final pass where learners sing independently while the teacher walks around listening to individual pitches (KS1 p. 21).\n"
        "  * Listening stages: write a natural 4-6 turn dialogue with Algerian pupil names (Amine, Lina, Yacine, Meriem) directly modeling the Session Objective + exact oral comprehension Q&A (T: / Ls:) + numbered cue-card drills + concrete oral phonics words & distractors (in 3PS, include oral VC/CVC isolating, blending, and segmenting such as /ʌ/-/p/ -> up, /s/-/ʌ/-/n/ -> sun).\n"
        "  * Reading stages: write the complete level-calibrated Reading Text (~20-40 words) + phonics decoding words + exact numbered Question Cards (Who/What/Where/When) + exact numbered Gap-Fill / True-False / Anagram items (1, 2, 3) + complete Answer Key.\n"
        "  * Writing stages: write exact Print letter families (3PS) or Cursive join model words (4PS) + concrete 4-field Model Form + Word Bank + Model Message + proofreading checklist.\n"
        "  * Role-Play / Game stages: write exact Speaker A / Speaker B cue cards or explicit Game Rules + 4 concrete game items + Answer Key.\n"
        "  * Exit Ticket (5 mn): write the exact single concrete prompt/question/flashcard check + expected learner response.\n"
        "- BRITISH ENGLISH (RP) PHONETIC ACCURACY RULE (CRITICAL — ALL LEVELS, ALL SESSIONS): Verify EVERY target word and EVERY distractor in phonics/phonemic-awareness games by actual British English (RP) pronunciation, NEVER by spelling! Common traps to NEVER commit:\n"
        "  * /ʌ/ appears in Sunday (/ˈsʌndeɪ/), Monday (/ˈmʌndeɪ/), under, number, mother, brother, son, come, love, colour — NEVER put 'Monday' or 'mother' as a 'no /ʌ/' distractor! Good distractors lacking /ʌ/ are Arabic, English, Art, Maths, pen, book.\n"
        "  * /i/ (six, live, in) vs /i:/ (green, teacher, three); /ʊ/ (book, good, foot) vs /u:/ (school, blue, two); /ʃ/ (English, she, shop) vs /ʧ/ (French, chair, teacher); /ð/ (the, this, mother) vs /θ/ (three, toothache, mouth, health); /ʒ/ (pleasure, television) vs /dʒ/ (gendarme, judge, age); /j/ (yes, young) vs /w/ (when, what, water).\n"
        "- GRADE- & SECTION-APPROPRIATE LANGUAGE RULE (CRITICAL — ALL LEVELS, ALL SESSIONS): EVERY teacher question, listening script, reading text, drill, and comprehension check MUST stay strictly within the current grade, sequence, and section's introduced vocabulary and target chunks! NEVER introduce higher-grade structures prematurely (e.g., NEVER ask 'Does Lina like maths?' or use 'Do/Does... like + -ing?' in 3PS; NEVER use 'Have you got...?' before 3PS Seq 4; NEVER use past tense or complex clauses in KS1/KS3). Check comprehension using ONLY the section's exact target chunks and simple level-appropriate questions (e.g., 'Is this maths? Yes/No!', 'When do we have Arabic? On Sunday!').\n"
        "- STRICT DIDACTIC GUIDE FIDELITY: Do NOT invent non-Guide extras such as gamification quests, Explorer Badges, Team Points, Gold Star charts, Whiteboard Layout Boxes, or money/coin rewards. Use only authentic Algerian Didactic Guide praise, peer applause, and smiley/thumbs-up/traffic cards.\n"
        "- NEVER include classroom scavenger hunts or multi-step crafts inside a 5-minute Warm-up.\n"
        "- NEVER use explicit grammar metalanguage ('present simple', 'present continuous', 'prepositions', 'SV agreement', 'imperatives') or learner-facing meta-terms ('skim', 'scan', 'gist', 'prediction') in objectives or procedures; teach target chunks implicitly.\n"
        "- In 'self_reflection', always output '[To be completed by teacher after session]' (never invent past-tense reflections before teaching).\n\n"
        "REQUIRED OUTPUT FORMAT:\n"
        "Return ONLY a single valid JSON object (no markdown fences, no commentary, escape newlines inside strings as \\n) matching this exact structure:\n"
        "{\n"
        '  "header": {\n'
        '    "class_profile": "string",\n'
        '    "level": "string",\n'
        '    "number_of_learners": "[To be completed by teacher]",\n'
        f'    "duration": "{duration_minutes} mn",\n'
        '    "sequence": "string",\n'
        '    "section": "string",\n'
        '    "session": "string",\n'
        '    "domains": "string",\n'
        '    "target_competence": "string",\n'
        '    "session_objectives": "By the end of the session, learners will be able to ...",\n'
        '    "subsidiary_objectives": "string",\n'
        '    "phonics_focus": "string",\n'
        '    "core_values": "string",\n'
        '    "cross_curricular_competencies": "string",\n'
        '    "teaching_materials": "string",\n'
        '    "anticipated_problems": "string",\n'
        '    "solutions_plan_b": "string"\n'
        "  },\n"
        '  "stages": [\n'
        "    {\n"
        '      "minutes": 15,\n'
        '      "time": "15 mn",\n'
        '      "stage": "exact official stage name",\n'
        '      "procedure": "Walk-into-class verbatim activities sized strictly to this stage\'s Didactic Guide activity count and minutes, containing real song lyrics / dialogue / reading text / numbered tasks / Answer Key and exact T: / Ls: script",\n'
        '      "interaction": "T-Ls / Pair / Individual / etc.",\n'
        '      "competency_materials": "Domain/Competency | Materials"\n'
        "    }\n"
        "  ],\n"
        '  "exit_ticket": "Concrete end-of-session prompt and expected learner response",\n'
        '  "self_reflection": {\n'
        '    "what_worked": "[To be completed by teacher after session]",\n'
        '    "what_hindered": "[To be completed by teacher after session]",\n'
        '    "action_plan": "[To be completed by teacher after session]"\n'
        "  }\n"
        "}"
    )

    if g == "4PS":
        writing_target_desc = "Form completion in cursive"
    elif g == "3PS":
        writing_target_desc = "Print letters/words only"
    else:
        writing_target_desc = f"~{sec['writing_word_target']} words from form notes"

    oral_only_banner = (
        "\n- CRITICAL SESSION RULE: This is a STRICTLY ORAL session (KS1 pp. 20-23) — ZERO written text on the board, ZERO slates, ZERO handwriting/Print letter tasks!"
        if is_oral_only
        else ""
    )

    pack = SECTION_CONTENT_PACKS.get(str(sec.get("id", "")), {})
    model_chunks_hint = ""
    if pack.get("chunks"):
        model_chunks_hint = f"\n- Official Model Chunks / Target Sentences: {' | '.join(pack['chunks'])}"

    eval_pack = (
        get_official_5ps_sequence_eval_pack(seq["id"])
        if bp["id"] in ("5ps-get-ready", "5ps-check-progress")
        else None
    )
    eval_lock_block = ""
    if eval_pack:
        role_desc = (
            "INITIAL SITUATION (pre-test at the START of the sequence: ungraded diagnostic baseline; learners file dated sheets in personal portfolios)"
            if bp["id"] == "5ps-get-ready"
            else "END-OF-SEQUENCE EVALUATION (post-test at the END of the sequence: learners retrieve 'I Get Ready' portfolio sheets, re-take the EXACT SAME tasks to show everything learned across the WHOLE sequence, and teacher groups Fast/Average/Slow gaps for the 2-hour Pause)"
        )
        eval_lock_block = (
            f"\n\nMANDATORY MATCHED KS3 SEQUENCE EVALUATION PACK ({eval_pack['guide_pages']} — LOCKED VERBATIM):\n"
            f"- CRITICAL PRE-TEST / POST-TEST RULE: 'I Get Ready' and 'I Check My Progress' MUST share the EXACT SAME sequence-wide Listening Script, Reading Text, Comprehension Tasks, and Writing Form/Map/Chart covering the ENTIRE sequence ({eval_pack['sequence_title']}). DO NOT invent a different dialogue, text, or form!\n"
            f"- Session Role: {role_desc}\n"
            f"- MANDATORY ASSESSMENT-HYGIENE RULES (KS3 pp. 30 & 52):\n"
            f"  * NEVER write the Model Expected Message on the board during 'I Get Ready' or 'I Check My Progress' — it is STRICTLY a Teacher Reference Rubric! Writing the answer sentence on the board turns an evaluation into blind copying.\n"
            f"  * During 'I Get Ready' (initial ungraded baseline): DO NOT teach new resources, DO NOT run phonics drills (e.g., never drill /ʒ/ vs /dʒ/ here), and DO NOT announce or correct answers aloud — let learners record initial representations independently and file dated sheets in their portfolios.\n"
            f"  * During 'I Check My Progress' (end-of-sequence evaluation): Reading aloud MUST be individual volunteers (NEVER choral unison with the teacher) to assess individual decoding; learners complete listening, reading, and writing tasks independently without model answers on the board.\n"
            f"- Locked Listening Context: {eval_pack['listening_context']}\n"
            f"- Locked Listening Script (COPY VERBATIM): {eval_pack['listening_script']}\n"
            f"- Locked Listening Tasks (COPY VERBATIM):\n"
            f"    {eval_pack['listening_task1']}\n"
            f"    {eval_pack['listening_task2']}\n"
            f"    Answer Key (Teacher Reference ONLY): {eval_pack['listening_key']}\n"
            f"- Locked Reading Text (COPY VERBATIM): {eval_pack['reading_text']}\n"
            f"- Locked Reading Tasks (COPY VERBATIM):\n"
            f"    {eval_pack['reading_task1']}\n"
            f"    {eval_pack['reading_task2']}\n"
            f"    Answer Key (Teacher Reference ONLY): {eval_pack['reading_key']}\n"
            f"- Locked Writing Form / Map / Chart (COPY VERBATIM): {eval_pack['writing_form']}\n"
            f"- Locked Writing Prompt (COPY VERBATIM): {eval_pack['writing_prompt']}\n"
            f"- Teacher Reference Rubric ONLY (NEVER write on board for learners): {eval_pack['model_message']}"
        )

    official_target_comp = get_official_target_competence(g, bp["id"])
    user_prompt = (
        f"Design a real, classroom-ready {duration_minutes}-minute Algerian Primary English lesson plan directly achieving the locked Official Session Objective below:\n"
        f"- Grade: {g} ({meta['label']})\n"
        f"- Sequence {seq['number']}: {seq['title']} ({seq['guide_pages']})\n"
        f"- Section {sec['number']}: {sec['title']} ({sec['guide_pages']})\n"
        f"- Session: {bp['title']} ({bp['guide_pages']})\n"
        f"- Official Target Competence (LOCKED — copy verbatim into header.target_competence): {official_target_comp}\n"
        f"- Session Objective (EVERY stage must build directly toward this): {session_objective_line}\n"
        f"- Teacher's Specific Lesson Topic / Focus: {clean_topic}\n"
        f"- Target Vocabulary (use these concrete words in scripts, songs, drills & tasks): {', '.join(clean_vocab_list)}\n"
        f"- Target Language Chunks (teach implicitly — zero grammar labels): {scrub_learner_meta_terms('; '.join(sec['implicit_grammar']))}{model_chunks_hint}\n"
        f"- Session Phonics / Mechanics Focus: {session_phonics}\n"
        f"- Reading Word Target: ~{sec['reading_word_target']} words | Writing Target: {writing_target_desc}{oral_only_banner}{eval_lock_block}\n\n"
        f"MANDATORY ORDERED STAGES (MUST SUM TO {duration_minutes} MINUTES — MATCH EACH STAGE'S DIDACTIC GUIDE ACTIVITY COUNT & PHASES AUTOMATICALLY):\n{stages_guide}\n"
    )

    return system_prompt, user_prompt


def build_default_lesson_plan(
    grade: str,
    sequence_id: str,
    section_id: str,
    session_id: str,
    topic: str = "",
) -> Dict[str, Any]:
    """
    Build a 100% Didactic-Guide-compliant deterministic lesson plan directly from
    the official Algerian curriculum tree and session blueprint.
    """
    g = normalize_grade(grade)
    meta = get_grade_meta(g)
    seq = get_sequence_by_id(g, sequence_id)
    sec = get_section_by_id(g, sequence_id, section_id)
    bp = get_session_blueprint(g, session_id)
    clean_topic = (topic or "").strip() or sec["title"].replace(f"Section {sec['number']}: ", "")

    target_comp = get_official_target_competence(g, bp["id"])
    grammar_str = scrub_learner_meta_terms("; ".join(sec["implicit_grammar"]))
    is_oral_only = bp["id"].endswith("listen-repeat") or bp["id"].endswith("play-roles")
    is_reading_only_3ps = bp["id"] == "3ps-read-discover"
    session_phonics = (
        _oral_phonics_only(sec["phonics_target"], strip_spelling=is_oral_only)
        if (is_oral_only or is_reading_only_3ps)
        else sec["phonics_target"]
    )
    session_objective_line = _build_session_objective(g, bp, sec, clean_topic)

    if is_oral_only:
        subsidiary_obj = (
            f"Recognize and pronounce target sounds ({session_phonics}) orally through songs, "
            f"gestures, and games (strictly oral — listening, speaking, and phonics only)."
        )
        anticipated = "Shyness during individual oral repetition or confusing similar target sounds."
        plan_b = "Start with choral drilling, puppets, and gestures before inviting individual turns."
    elif is_reading_only_3ps:
        subsidiary_obj = (
            f"Decode target letter sounds ({session_phonics}) left-to-right and match words "
            f"to visuals without explicit grammar rules or handwriting tasks."
        )
        anticipated = "Confusing letter names with letter sounds or skipping left-to-right finger tracking."
        plan_b = "Model sound-by-sound blending slowly with word cards and pair finger-tracking."
    elif g == "3PS":
        subsidiary_obj = (
            f"Practice target phonics ({session_phonics}) and print/script mechanics "
            f"without explicit grammar rules."
        )
        anticipated = "Shyness during individual repetition; mixing print stroke direction or confusing similar sounds."
        plan_b = "Start with choral drilling and puppets before individual turns; model air-tracing step by step."
    elif g == "4PS":
        subsidiary_obj = (
            f"Recognize target sounds ({session_phonics}) and apply connected/joined "
            f"(cursive) alignment where writing is involved."
        )
        anticipated = "Hesitation in oral interaction or mixing print and cursive letter joins on forms."
        plan_b = "Use Think-Pair-Share and flashcard prompts; demonstrate cursive joins on board lines first."
    else:
        subsidiary_obj = (
            f"Notice word order and chunk patterns implicitly ({grammar_str}) "
            f"and reinforce target sounds ({session_phonics})."
        )
        anticipated = "Difficulty finding details in text or ordering words when transforming form notes into sentences."
        plan_b = "Model one example interactively on the board, use finger word-boundaries, and scaffold in pairs."

    stages: List[Dict[str, Any]] = []
    for st_idx, st in enumerate(bp["stages"]):
        rich_proc = _build_rich_stage_procedure(
            grade=g,
            seq=seq,
            sec=sec,
            bp=bp,
            stage_idx=st_idx,
            stage_spec=st,
            clean_topic=clean_topic,
        )
        stages.append(
            {
                "minutes": st["minutes"],
                "time": f"{st['minutes']} mn",
                "stage": st["stage"],
                "procedure": sanitize_non_monetary_gamification(scrub_learner_meta_terms(rich_proc)),
                "interaction": st["interaction"],
                "competency_materials": st["competency_materials"],
            }
        )

    exit_ticket = (
        "Formative Check: Each learner shows a smiley/traffic card and shares one key word or phrase "
        f"about '{clean_topic}' with supportive teacher feedback."
        if bp["requires_exit_ticket"]
        else "Portfolio Check: Learners date and file their answer sheets safely in personal portfolios for sequence progress tracking."
    )

    duration_minutes = int(meta["session_duration_minutes"])

    wb_items = _extract_vocab_items(sec, clean_topic)
    wb_lexis = ", ".join(wb_items[:6])
    wb_passage = _build_reading_passage(grade=g, sec=sec, clean_topic=clean_topic, items=wb_items)

    if is_oral_only:
        cross_curricular_str = (
            "Intellectual & Methodological: Discover the relationship between the context, paralinguistic features, "
            "and the meaning of spoken words and expressions; use visual and auditory cues to comprehend oral messages. | "
            "Communicative & Social: React to verbal and non-verbal messages, collaborate respectfully with peers "
            "in pair/group oral tasks, and participate positively in classroom routines."
        )
    else:
        cross_curricular_str = (
            f"Intellectual & Methodological: {CROSS_CURRICULAR_COMPETENCIES['Intellectual']} | "
            f"Communicative & Social: {CROSS_CURRICULAR_COMPETENCIES['Personal and Social']}"
        )

    return {
        "meta": {
            "grade": g,
            "duration_minutes": duration_minutes,
            "sequence_id": seq["id"],
            "sequence_number": seq["number"],
            "sequence_title": seq["title"],
            "section_id": sec["id"],
            "section_number": sec["number"],
            "section_title": sec["title"],
            "session_id": bp["id"],
            "session_title": bp["title"],
            "topic": clean_topic,
            "guide_pages": f"{sec['guide_pages']} | {bp['guide_pages']}",
            "project_title": meta["project_title"],
        },
        "header": {
            "class_profile": f"{g} Primary Class",
            "level": meta["label"],
            "number_of_learners": "[To be completed by teacher]",
            "duration": f"{duration_minutes} mn",
            "sequence": f"Sequence {seq['number']}: {seq['title']}",
            "section": sec["title"],
            "session": f"{bp['title']} ({bp['occurrence']})",
            "domains": " / ".join(bp["domains"]),
            "target_competence": target_comp,
            "session_objectives": session_objective_line,
            "subsidiary_objectives": subsidiary_obj,
            "phonics_focus": f"{session_phonics} | Implicit focus: {grammar_str}",
            "core_values": (
                f"Citizenship & Openness to the World: {CORE_VALUES['Citizenship']} "
                f"{CORE_VALUES['Openness to the World']}"
            ),
            "cross_curricular_competencies": cross_curricular_str,
            "teaching_materials": (
                f"Picture flashcards ({clean_topic}), realia, puppets, audio/song track, "
                "smiley/confidence cards (NO written text / NO slates)."
                if is_oral_only
                else f"Flashcards ({clean_topic}), realia, audio/song track, whiteboard, "
                "learners' slates, copybooks."
            ),
            "anticipated_problems": anticipated,
            "solutions_plan_b": plan_b,
        },
        "stages": stages,
        "gamification": {
            "title": "Supportive Classroom Reinforcement",
            "rewards": ["Verbal Praise", "Peer Applause", "Smiley / Thumbs-up Cards"],
            "description": (
                f"Use warm verbal praise, peer applause, and smiley/thumbs-up cards to encourage "
                f"active participation and respectful turn-taking during '{clean_topic}' tasks."
            ),
        },
        "exit_ticket": exit_ticket,
        "whiteboard_layout": (
            {
                "left_panel": (
                    f"Visual Picture Flashcards ONLY (NO written text — KS1 pp. 20-23):\n"
                    f"Seq {seq['number']}: {seq['title']} | {sec['title']}\n"
                    f"Picture Cards: {wb_lexis}"
                ),
                "center_panel": (
                    f"Session: {bp['short_title']} (STRICTLY ORAL)\n"
                    "NO written words, letters, or reading text on the board!\n"
                    f"Oral Focus: {session_phonics}"
                ),
                "right_panel": (
                    "Formative Self-Check:\n"
                    "- Oral participation & puppets\n"
                    "- Smiley / thumbs-up cards (NO slates)"
                ),
            }
            if is_oral_only
            else {
                "left_panel": (
                    f"Date: [Day, Date]\n"
                    f"Seq {seq['number']}: {seq['title']} | {sec['title']}\n"
                    f"Topic: {clean_topic}\n"
                    f"Flashcards & Lexis:\n{wb_lexis}"
                ),
                "center_panel": (
                    f"Session: {bp['short_title']}\n"
                    f"Model Chunks / Prompts:\n{grammar_str}\n"
                    f"Phonics / Mechanics:\n{session_phonics}\n"
                    f"Model Text / Task:\n{wb_passage}"
                ),
                "right_panel": (
                    f"Learner Practice:\nTry: {wb_items[0]} | {wb_items[1] if len(wb_items) > 1 else clean_topic}\n"
                    "[Teacher models & smiley confidence check]"
                ),
            }
        ),
        "self_reflection": {
            "what_worked": "[To be completed by teacher after session]",
            "what_hindered": "[To be completed by teacher after session]",
            "action_plan": "[To be completed by teacher after session]",
        },
    }


_PINNED_HEADER_KEYS: Tuple[str, ...] = (
    "class_profile",
    "level",
    "number_of_learners",
    "duration",
    "sequence",
    "section",
    "session",
    "domains",
    "target_competence",
    "phonics_focus",
    "core_values",
    "cross_curricular_competencies",
)

_WHITEBOARD_PLACEHOLDER_SNIPPETS: Tuple[str, ...] = (
    "date, sequence/section/session",
    "visual flashcards & target vocabulary",
    "core model chunks / text / form",
    "classroom star & team points tracker + learner slate practice",
    "concrete date, sequence/section",
    "concrete model sentences/chunks",
    "team a/b star board + concrete learner slate",
)


def _is_generic_whiteboard_panel(text: str) -> bool:
    cleaned = (text or "").strip().lower()
    if len(cleaned) < 20:
        return True
    return any(snippet in cleaned for snippet in _WHITEBOARD_PLACEHOLDER_SNIPPETS)


_STUB_HEADER_SNIPPETS: Tuple[str, ...] = (
    "comprehend and interact using simple language related to",
    "identify and use key language related to",
    "and handwriting mechanics implicitly",
    "shyness during oral turns or l1 interference",
    "use choral drilling, visual prompts, and think-pair-share",
)


def _is_stub_header_value(key: str, val: str, is_oral_only: bool = False) -> bool:
    low = (val or "").strip().lower()
    if any(sn in low for sn in _STUB_HEADER_SNIPPETS):
        return True
    if is_oral_only and key in ("subsidiary_objectives", "teaching_materials"):
        if any(w in low for w in ("handwriting", "print uppercase", "print lowercase", "cursive", "slates")):
            return True
    return False


def validate_and_normalize_lesson_plan(
    raw_data: Optional[Dict[str, Any]],
    grade: str,
    sequence_id: str,
    section_id: str,
    session_id: str,
    topic: str = "",
) -> Dict[str, Any]:
    """
    Validate an LLM/MCP JSON response against the Algerian Didactic Guide rules,
    pinning canonical Ministry header fields, enforcing the grade's official session
    duration (60 mn for 3PS/4PS, 45 mn for 5PS), scrubbing learner-facing
    meta-terms and explicit grammar labels, ensuring concrete classroom stage
    materials, and enforcing non-monetary classroom gamification.
    """
    baseline = build_default_lesson_plan(grade, sequence_id, section_id, session_id, topic)
    duration_minutes = int(baseline["meta"]["duration_minutes"])
    if not isinstance(raw_data, dict):
        return baseline

    g = normalize_grade(grade)
    bp = get_session_blueprint(g, session_id)
    is_oral_only = bp["id"].endswith("listen-repeat") or bp["id"].endswith("play-roles")

    result = copy.deepcopy(baseline)
    raw_header = raw_data.get("header") if isinstance(raw_data.get("header"), dict) else {}

    for key in baseline["header"]:
        if key in _PINNED_HEADER_KEYS:
            continue
        val = raw_header.get(key)
        if isinstance(val, str) and val.strip() and not _is_stub_header_value(key, val, is_oral_only=is_oral_only):
            cleaned = sanitize_non_monetary_gamification(
                scrub_learner_meta_terms(val.strip())
            )
            if key == "session_objectives":
                cleaned = ensure_objective_formula(cleaned, baseline["header"]["session_objectives"])
            result["header"][key] = cleaned

    # Always pin objective formula & official level duration
    result["header"]["duration"] = f"{duration_minutes} mn"
    result["header"]["session_objectives"] = ensure_objective_formula(
        scrub_learner_meta_terms(result["header"]["session_objectives"]),
        f"interact and practice language related to {result['meta']['topic']}.",
    )

    raw_stages = raw_data.get("stages")
    if isinstance(raw_stages, list) and len(raw_stages) > 0:
        valid_stages = [s for s in raw_stages if isinstance(s, dict)]
        if valid_stages:
            result["stages"] = _reconcile_stage_timings(
                valid_stages,
                baseline["stages"],
                target_total=duration_minutes,
                guide_stages=bp["stages"],
            )

    # Guarantee 5PS 'I Get Ready' and 'I Check My Progress' ALWAYS share the exact same
    # official KS3 pp. 73-79 sequence-wide script, reading text, and writing form/chart.
    if bp["id"] in ("5ps-get-ready", "5ps-check-progress"):
        eval_pack = get_official_5ps_sequence_eval_pack(baseline["meta"]["sequence_id"])
        if eval_pack:
            all_stage_text = "\n".join(s.get("procedure", "") for s in result["stages"]).lower()
            listen_anchor = eval_pack["listening_script"][:35].lower()
            read_anchor = eval_pack["reading_text"][:35].lower()
            form_anchor = eval_pack["writing_form"][:28].lower()
            if not (listen_anchor in all_stage_text and read_anchor in all_stage_text and form_anchor in all_stage_text):
                result["stages"] = copy.deepcopy(baseline["stages"])

    # Gamification sanitization
    raw_gam = raw_data.get("gamification")
    if isinstance(raw_gam, dict):
        title = sanitize_non_monetary_gamification(str(raw_gam.get("title") or result["gamification"]["title"]))
        desc = sanitize_non_monetary_gamification(
            str(raw_gam.get("description") or result["gamification"]["description"])
        )
        rewards = raw_gam.get("rewards")
        if isinstance(rewards, list) and rewards:
            clean_rewards = [sanitize_non_monetary_gamification(str(r).strip()) for r in rewards if str(r).strip()]
        else:
            clean_rewards = list(ALLOWED_GAMIFICATION_REWARDS)
        result["gamification"] = {
            "title": title,
            "rewards": clean_rewards or list(ALLOWED_GAMIFICATION_REWARDS),
            "description": desc,
        }

    # Exit Ticket
    raw_exit = raw_data.get("exit_ticket")
    if isinstance(raw_exit, str) and raw_exit.strip():
        result["exit_ticket"] = sanitize_non_monetary_gamification(
            scrub_learner_meta_terms(raw_exit.strip())
        )

    # Whiteboard layout — strictly pin no-text visual board for oral-only 3PS/4PS sessions
    # (listen-repeat & play-roles); otherwise reject echoed placeholders and keep concrete topic board.
    if not is_oral_only:
        raw_wb = raw_data.get("whiteboard_layout")
        if isinstance(raw_wb, dict):
            for panel in ("left_panel", "center_panel", "right_panel"):
                val = raw_wb.get(panel)
                if isinstance(val, str) and val.strip() and not _is_generic_whiteboard_panel(val):
                    result["whiteboard_layout"][panel] = sanitize_non_monetary_gamification(
                        scrub_learner_meta_terms(val.strip())
                    )

    # Self reflection is always kept as post-lesson teacher placeholders
    result["self_reflection"] = copy.deepcopy(baseline["self_reflection"])

    return result
