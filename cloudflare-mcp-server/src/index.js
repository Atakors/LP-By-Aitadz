/**
 * src/index.js
 * ============
 * Cloudflare Worker MCP Server (Streamable HTTP JSON-RPC 2.0) for the
 * AITADZ Primary School English Teacher Assistant (aitadz.pro).
 *
 * Exposes:
 *   GET  /health  -> Health status JSON
 *   POST /mcp     -> MCP JSON-RPC 2.0 endpoint (initialize, tools/list, tools/call)
 *
 * AI Backends (in priority order):
 *   1. Optional external OpenAI-compatible gateway (env.LLM_BASE_URL + env.LLM_API_KEY)
 *   2. Native Cloudflare Workers AI binding (env.AI.run)
 *   3. Deterministic Algerian Didactic Guide fallback synthesizer
 */

const PROTOCOL_VERSION = "2024-11-05";
const DEFAULT_WORKERS_AI_MODEL = "@cf/google/gemma-4-26b-a4b-it";
const FALLBACK_VISION_MODEL = "@cf/mistralai/mistral-small-3.1-24b-instruct";
const DEFAULT_GEMINI_MODEL = "gemini-3.8-flash";
const GEMINI_FALLBACK_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"];
const OBJECTIVE_PREFIX = "By the end of the session, learners will be able to";

const LEVEL_GUIDELINES = {
  "3PS": {
    level: "3PS - Year 3 Primary (Key Stage 1)",
    guide: "Didactic Guide of English - Key Stage 1 Primary Education (2023)",
    duration_minutes: 60,
    duration_label: "60 mn",
    project: "My Pictionary",
    handwriting:
      "Print/script handwriting ONLY by letter formation families (lowercase then UPPERCASE). No cursive and no free paragraph writing.",
    rules: [
      "Every session totals exactly 60 minutes across its ordered stages.",
      "No written text on the board during Session 1 (I Sing & Have Fun / I Listen & Repeat) or Session 4 (I Play Roles).",
      "Phonemic awareness covers isolating, blending, and segmenting VC/CVC sounds only; NO sight words.",
      "Grammar is taught implicitly via formulaic chunks — never explicit grammar lectures.",
      "Strictly follow the official Algerian Ministry Didactic Guide (praise, peer applause, smiley/thumbs-up/traffic cards — no invented gamification quests or monetary rewards).",
    ],
  },
  "4PS": {
    level: "4PS - Year 4 Primary (Key Stage 1)",
    guide: "Didactic Guide of English - Key Stage 1 Primary Education (2023)",
    duration_minutes: 60,
    duration_label: "60 mn",
    project: "Mini Dictionary",
    handwriting:
      "Connected/joined (cursive) handwriting used to complete topic-related forms (ID cards, family trees, health forms) rather than free essays.",
    rules: [
      "Every session totals exactly 60 minutes across its ordered stages.",
      "Session 3 (I Read & Enjoy) runs structured, inclusive reading games with rules demonstrated first.",
      "Session 4 (I Read & Write) focuses on completing a topic-related form in cursive after reviewing Session 2 text.",
      "Short texts scale from ~30 to ~40 words; NO sight-word memorization drills.",
      "Strictly follow the official Algerian Ministry Didactic Guide (praise, peer applause, smiley/thumbs-up/traffic cards — no invented gamification quests or monetary rewards).",
    ],
  },
  "5PS": {
    level: "5PS - Year 5 Primary (Key Stage 3)",
    guide: "Didactic Guide of English - Key Stage 3 Primary Education (2024)",
    duration_minutes: 45,
    duration_label: "45 mn",
    project: "My Booklet",
    handwriting:
      "Joined handwriting transforming notes from a form into simple accurate sentences (~10/15/20 words) linked into a short message (writing for reinforcement).",
    rules: [
      "Every session totals exactly 45 minutes across its ordered stages.",
      "Writing is 'writing for reinforcement' (form notes to short sentences), NOT free essay writing.",
      "Never use learner-facing meta-terms ('skim', 'scan', 'gist', 'prediction') when addressing learners.",
      "Grammar is discovered inductively and implicitly in context — never explicit rules or metalanguage.",
      "Strictly follow the official Algerian Ministry Didactic Guide (praise, peer applause, smiley/thumbs-up/traffic cards — no invented gamification quests or monetary rewards).",
    ],
  },
};

const TOOLS = [
  {
    name: "generate_lesson_plan",
    description:
      "Generate a structured, Algerian Didactic-Guide-compliant primary school English lesson plan (60 mn for 3PS/4PS; 45 mn for 5PS) ready for DOCX export.",
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: false,
      openWorldHint: true,
    },
    inputSchema: {
      type: "object",
      properties: {
        grade: {
          type: "string",
          enum: ["3PS", "4PS", "5PS"],
          description: "Algerian primary grade level: 3PS, 4PS, or 5PS.",
        },
        sequence: { type: "string", description: "Official sequence label." },
        sequence_id: { type: "string", description: "Canonical sequence ID." },
        section: { type: "string", description: "Official section label." },
        section_id: { type: "string", description: "Canonical section ID." },
        session: { type: "string", description: "Official session title." },
        session_id: { type: "string", description: "Canonical session ID." },
        topic: {
          type: "string",
          description: "Specific lesson topic, vocabulary, or target chunk.",
        },
        duration_minutes: {
          type: "integer",
          description: "60 for 3PS/4PS, 45 for 5PS.",
        },
        system_prompt: {
          type: "string",
          description: "Didactic Guide system instructions supplied by the client.",
        },
        user_prompt: {
          type: "string",
          description: "Lesson parameters & stage template supplied by the client.",
        },
        didactic_schema: {
          type: "object",
          description: "Structured schema constraints (word targets, phonics, stages).",
        },
      },
      required: ["grade", "topic"],
    },
  },
  {
    name: "get_didactic_guidelines",
    description:
      "Retrieve official Algerian Primary School English Didactic Guide constraints, session timings (60 mn for 3PS/4PS, 45 mn for 5PS), handwriting rules, and non-monetary gamification rules.",
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    inputSchema: {
      type: "object",
      properties: {
        grade: {
          type: "string",
          enum: ["3PS", "4PS", "5PS"],
          description: "Target primary school grade level.",
        },
      },
      required: ["grade"],
    },
  },
  {
    name: "extract_document_from_image",
    description:
      "Extract structured editable document content (headings, paragraphs, lists, and tables in English, French, or Arabic) from a PNG/JPEG image using Gemma 4 Vision for clean A4 DOCX conversion.",
    annotations: {
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: false,
      openWorldHint: true,
    },
    inputSchema: {
      type: "object",
      properties: {
        image_data_uri: {
          type: "string",
          description: "Base64 data URI of the image (e.g., data:image/png;base64,...).",
        },
        filename: {
          type: "string",
          description: "Optional original filename hint.",
        },
      },
      required: ["image_data_uri"],
    },
  },
];

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers":
      "Content-Type, Accept, CF-Access-Client-Id, CF-Access-Client-Secret, Mcp-Session-Id",
  };
}

function jsonResponse(payload, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(),
      ...extraHeaders,
    },
  });
}

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string") return false;
  const enc = new TextEncoder();
  const bufA = enc.encode(a);
  const bufB = enc.encode(b);
  if (bufA.length !== bufB.length) return false;
  let diff = 0;
  for (let i = 0; i < bufA.length; i++) {
    diff |= bufA[i] ^ bufB[i];
  }
  return diff === 0;
}

/**
 * Verify Cloudflare Access Service Token headers when configured in Worker secrets.
 * If neither CF_ACCESS_CLIENT_ID nor CF_ACCESS_CLIENT_SECRET is bound on the Worker,
 * authentication is assumed to be enforced upstream by Cloudflare Access / MCP Portal.
 */
export function verifyAccessHeaders(request, env = {}) {
  const expectedId = (env.CF_ACCESS_CLIENT_ID || "").trim();
  const expectedSecret = (env.CF_ACCESS_CLIENT_SECRET || "").trim();
  if (!expectedId && !expectedSecret) {
    return true;
  }
  const providedId = (request.headers.get("CF-Access-Client-Id") || "").trim();
  const providedSecret = (request.headers.get("CF-Access-Client-Secret") || "").trim();
  if (!expectedId || !expectedSecret) {
    return false;
  }
  return timingSafeEqual(providedId, expectedId) && timingSafeEqual(providedSecret, expectedSecret);
}

export function normalizeGrade(rawGrade) {
  const g = String(rawGrade || "3PS").trim().toUpperCase();
  if (g.includes("5")) return "5PS";
  if (g.includes("4")) return "4PS";
  return "3PS";
}

function repairJsonString(raw) {
  let out = "";
  let inString = false;
  let escaped = false;
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i];
    if (inString) {
      if (escaped) {
        out += ch;
        escaped = false;
      } else if (ch === "\\") {
        out += ch;
        escaped = true;
      } else if (ch === '"') {
        out += ch;
        inString = false;
      } else if (ch === "\n") {
        out += "\\n";
      } else if (ch === "\r") {
        continue;
      } else if (ch === "\t") {
        out += "\\t";
      } else {
        out += ch;
      }
    } else {
      if (ch === '"') inString = true;
      out += ch;
    }
  }
  return out.replace(/,\s*([}\]])/g, "$1");
}

function tryParseJsonObject(candidate) {
  for (const text of [candidate, repairJsonString(candidate)]) {
    try {
      const parsed = JSON.parse(text);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed;
      }
    } catch {
      // try repaired variant or slice fallback
    }
  }
  return null;
}

export function extractJsonObject(rawInput) {
  if (!rawInput) return null;
  if (typeof rawInput === "object" && !Array.isArray(rawInput)) {
    if (
      rawInput.header ||
      rawInput.stages ||
      rawInput.whiteboard_layout ||
      Array.isArray(rawInput.blocks) ||
      typeof rawInput.markdown === "string"
    ) {
      return rawInput;
    }
    if (rawInput.result && typeof rawInput.result === "object") {
      const parsed = extractJsonObject(rawInput.result);
      if (parsed) return parsed;
    }
    if (typeof rawInput.response === "string") {
      return extractJsonObject(rawInput.response);
    }
    if (typeof rawInput.response === "object" && rawInput.response !== null) {
      return extractJsonObject(rawInput.response);
    }
    if (Array.isArray(rawInput.choices) && rawInput.choices[0]?.message) {
      const msg = rawInput.choices[0].message;
      if (msg.content) {
        const parsed = extractJsonObject(msg.content);
        if (parsed) return parsed;
      }
      if (msg.reasoning_content) {
        const parsed = extractJsonObject(msg.reasoning_content);
        if (parsed) return parsed;
      }
    }
    if (Array.isArray(rawInput.output)) {
      for (const item of rawInput.output) {
        if (typeof item?.text === "string") {
          const parsed = extractJsonObject(item.text);
          if (parsed) return parsed;
        }
        if (Array.isArray(item?.content)) {
          for (const part of item.content) {
            if (typeof part?.text === "string") {
              const parsed = extractJsonObject(part.text);
              if (parsed) return parsed;
            }
          }
        }
      }
    }
    return null;
  }

  if (typeof rawInput !== "string") return null;
  let text = rawInput
    .replace(/<(?:think|thought)>[\s\S]*?<\/(?:think|thought)>/gi, "")
    .replace(/<\|thought\|>[\s\S]*?<\|thought\|>/gi, "")
    .replace(/<unused94>thought[\s\S]*?<unused95>/gi, "")
    .trim();
  if (!text) return null;

  const fence = text.match(/```(?:json)?\s*([\s\S]*?)\s*```/i);
  if (fence) {
    text = fence[1].trim();
  }

  const direct = tryParseJsonObject(text);
  if (direct) return direct;

  const start = text.indexOf("{");
  const end = text.lastIndexOf("}");
  if (start !== -1 && end > start) {
    return tryParseJsonObject(text.slice(start, end + 1));
  }
  return null;
}

function scrubMetaTerms(text) {
  return String(text || "")
    .replace(/\bskimming\b/gi, "reading quickly for the main idea")
    .replace(/\bskim\b/gi, "read quickly for the main idea")
    .replace(/\bscanning\b/gi, "looking carefully for specific details")
    .replace(/\bscan\b/gi, "look carefully for specific details")
    .replace(/\bgist\b/gi, "overall idea")
    .replace(/\bpredictions\b/gi, "initial guesses")
    .replace(/\bprediction\b/gi, "initial guess")
    .replace(/\bSV\s+agreement\b/gi, "subject-action word matching")
    .replace(/\bsubject[-\s]+verb\s+agreement\b/gi, "subject-action word matching")
    .replace(/\bsubject[-\s]+verb\s+patterns?\b/gi, "chunk and word-order patterns")
    .replace(/\bpresent\s+simple(?:\s+tense)?\b/gi, "target action chunks")
    .replace(/\bsimple\s+present(?:\s+tense)?\b/gi, "target action chunks")
    .replace(/\bpresent\s+continuous(?:\s+tense)?\b/gi, "ongoing action chunks (-ing)")
    .replace(/\bpresent\s+progressive(?:\s+tense)?\b/gi, "ongoing action chunks (-ing)")
    .replace(/\bprepositions?(?:\s+of\s+(?:place|location|time|movement))?\b/gi, "location and time words (in, on, at)")
    .replace(/\bpossessive\s+adjectives?\b/gi, "ownership words (my, your, his, her)")
    .replace(/\b(?:personal|subject)\s+pronouns?\b/gi, "person words (I, you, he, she)")
    .replace(/\bimperatives?\b/gi, "action instructions");
}

function sanitizeNonMonetary(text) {
  return String(text || "")
    .replace(/\bprize\s+money\b/gi, "gold stars and explorer badges")
    .replace(/\bcrypto(?:currency)?\b/gi, "explorer badges")
    .replace(/\bdollar(?:s)?\b/gi, "team points")
    .replace(/\bdinar(?:s)?\b/gi, "team points")
    .replace(/\beuro(?:s)?\b/gi, "team points")
    .replace(/\bcoin(?:s)?\b/gi, "gold stars")
    .replace(/\bbanknote(?:s)?\b/gi, "stickers")
    .replace(/\bcash\b/gi, "team points")
    .replace(/\bmoney\b/gi, "team points")
    .replace(/\btoken(?:s)?\b/gi, "explorer badges");
}

function ensureObjectiveFormula(rawObjective, topic) {
  const cleaned = String(rawObjective || "").trim();
  if (!cleaned) {
    return `${OBJECTIVE_PREFIX} identify and use key language related to ${topic}.`;
  }
  if (cleaned.toLowerCase().startsWith(OBJECTIVE_PREFIX.toLowerCase())) {
    return OBJECTIVE_PREFIX + cleaned.slice(OBJECTIVE_PREFIX.length);
  }
  return `${OBJECTIVE_PREFIX} ${cleaned.charAt(0).toLowerCase()}${cleaned.slice(1)}`;
}

function getDidacticMaxActivities(stageName, minutes) {
  const m = Number(minutes) || 10;
  const low = String(stageName || "").toLowerCase();
  if (low.includes("exit ticket") || m <= 5) return 1;
  if (
    low.includes("listening for overall idea") ||
    low.includes("checking initial guesses") ||
    low.includes("anticipation")
  ) {
    return 1;
  }
  if (low.includes("mechanical practice") || m <= 12) return 2;
  if (low.includes("individual drafting")) return 4;
  return 3;
}

function trimExcessActivities(procText, maxActivities) {
  if (!procText || maxActivities <= 0) return procText;
  const kept = [];
  let count = 0;
  let dropping = false;
  const concreteRe = /^(?:Song\s*\/\s*Chant:|Card\s+\d+|Listening Script:|Reading Text:|Question Cards:|Model Form:|Practice Form:|Form #\d+:|Word Bank:|Model Message:|Task 1|Task 2|Jumbled Words:|Board Samples:|Pause Rubric:|Game Rules:|Answer Key:)/i;
  for (const rawLine of String(procText).split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    if (/^(?:[•\-]\s*)?Activity\s+\d+\b/i.test(line)) {
      count += 1;
      if (count > maxActivities) {
        dropping = true;
        continue;
      }
      dropping = false;
      kept.push(line);
      continue;
    }
    if (dropping) {
      if (concreteRe.test(line)) kept.push(line);
      continue;
    }
    kept.push(line);
  }
  return kept.length > 0 ? kept.join("\n") : procText;
}

function buildRichFallbackProcedure(stageName, topic, interaction, minutes = 15) {
  const lower = String(stageName || "").toLowerCase();
  const mins = Number(minutes) || 15;
  if (lower.includes("exit ticket") || lower.includes("feedback")) {
    return (
      `Activity 1 (Ticket to Leave): Show 3 flashcards for "${topic}" and prompt each pupil individually.\n` +
      `T: "Share one word or phrase you learnt today and show your confidence card!"\n` +
      `Ls: Produce one target item aloud and raise a green/amber/red smiley card to earn a Gold Star Sticker.`
    );
  }
  if (lower.includes("warmer") || lower.includes("warm-up") || lower.includes("sing")) {
    return (
      `Activity 1 (VAKT Energizer): Display topic visuals for "${topic}" and run a brisk song/flashcard chant.\n` +
      `T: "Look, listen, and clap when you hear the key words!"\n` +
      `Ls: Sing/chant together in ${interaction || "Whole class"} with gestures to earn Team Points.`
    );
  }
  if (mins <= 5 || lower.includes("anticipation") || lower.includes("checking initial guesses")) {
    return (
      `Activity 1 (Focused Didactic Step): Display visuals/prompt for "${topic}" and run a concise ${mins}-minute check in ${interaction || "T-Ls"}.\n` +
      `T: "Look closely and share your answer!" | Ls: Respond orally and check together.`
    );
  }
  if (mins <= 12) {
    return (
      `Activity 1 (Context & Guided Model): Present "${topic}" using flashcards, realia, and a short model exchange (no explicit grammar lectures).\n` +
      `Listening / Reading Model: Amine: "Look at ${topic}!" | Lina: "Is it nice?" | Amine: "Yes, it is great!"\n` +
      `Activity 2 (Focused Pair Check): Pairs practice in ${interaction || "T-Ls / Pair"} with immediate supportive feedback and Team Points.\n` +
      `T: "Great teamwork! Check your answers together." | Ls: Verify answers and report aloud.`
    );
  }
  return (
    `Activity 1 (Visual Context & Model): Present "${topic}" using flashcards, realia, and mimes (no explicit grammar lectures).\n` +
    `Listening / Reading Model: Amine: "Look at ${topic}!" | Lina: "Is it nice?" | Amine: "Yes, it is great!"\n` +
    `Activity 2 (Guided Practice & Scaffolding): Lead choral then pair practice in ${interaction || "T-Ls / Pair"} checking pronunciation, word boundaries, and meaning.\n` +
    `Activity 3 (Interactive Classroom Task & Star Challenge): Pairs/teams complete 4 target card prompts and earn Gold Stars & Explorer Badges.\n` +
    `T: "Great teamwork! Check your answers together." | Ls: Verify answers and report aloud.`
  );
}

function buildBaselineStages(args, targetMinutes) {
  const schemaStages = args?.didactic_schema?.stages;
  const topic = String(args?.topic || "the lesson topic").trim();

  if (Array.isArray(schemaStages) && schemaStages.length > 0) {
    const mins = schemaStages.map((s) => Number(s.minutes) || 5);
    const total = mins.reduce((acc, v) => acc + v, 0);
    if (total !== targetMinutes && total > 0) {
      const scaled = mins.map((m) => Math.max(1, Math.round((m * targetMinutes) / total)));
      const diff = targetMinutes - scaled.reduce((a, b) => a + b, 0);
      const maxIdx = scaled.indexOf(Math.max(...scaled));
      scaled[maxIdx] = Math.max(1, scaled[maxIdx] + diff);
      for (let i = 0; i < scaled.length; i++) mins[i] = scaled[i];
    }
    return schemaStages.map((s, idx) => ({
      minutes: mins[idx],
      time: `${mins[idx]} mn`,
      stage: String(s.stage || `Stage ${idx + 1}`),
      procedure: buildRichFallbackProcedure(s.stage, topic, s.interaction, mins[idx]),
      interaction: String(s.interaction || "T-Ls"),
      competency_materials: "Flashcards, realia, whiteboard, slates",
    }));
  }

  if (targetMinutes === 60) {
    return [
      {
        minutes: 15,
        time: "15 mn",
        stage: "Stage 1: Warm-up (Warmer)",
        procedure:
          `Activity 1 (Visual Song / Chant): Pin flashcards for "${topic}" and lead a 2-pass rhythm chant.\n` +
          `T: "Clap and point when you hear our new topic words!" | Ls: Sing/chant with mimes to win Team Points.`,
        interaction: "T-Ls / Whole class",
        competency_materials: "Flashcards, song audio",
      },
      {
        minutes: 20,
        time: "20 mn",
        stage: "Stage 2: Presentation & Discovery (Install Resources)",
        procedure:
          `Activity 1 (Visual Context & Input): Introduce "${topic}" through flashcards, realia, and a short 4-line dialogue.\n` +
          `Listening Script: Amine: "Hello, Lina! Look at ${topic}!" | Lina: "Wow, I like it!"\n` +
          `Activity 2 (Choral -> Group -> Individual Drilling): Model chunks and target sounds; pupils repeat chorally and individually.\n` +
          `T: "Repeat after me with gestures!" | Ls: Echo chunks cleanly.`,
        interaction: "T-Ls / Ls-T",
        competency_materials: "Flashcards, puppets, board",
      },
      {
        minutes: 20,
        time: "20 mn",
        stage: "Stage 3: Guided Practice & Classroom Game (Install Resources)",
        procedure:
          `Activity 1 (Pair Card Matching): Pairs match 4 visual cue cards to target chunks for "${topic}".\n` +
          `Activity 2 (Friendly Star Challenge — Board Race): Teams race in turns to identify/read cards and earn Gold Stars & Explorer Badges.\n` +
          `T: "Ready, set, point and say!" | Ls: Collaborate respectfully and pronounce items clearly.`,
        interaction: "Pair / Group",
        competency_materials: "Word/picture cards, Star Tracker",
      },
      {
        minutes: 5,
        time: "5 mn",
        stage: "Stage 4: Feedback / Exit Ticket (Assessment)",
        procedure:
          `Activity 1 (Ticket to Leave): Each pupil produces one target chunk for "${topic}" and holds up a green/amber/red smiley card.\n` +
          `Activity 2 (Positive Closure): Award final Star Stickers on the team chart.`,
        interaction: "Individual / T-Ls",
        competency_materials: "Exit Ticket cards, stickers",
      },
    ];
  }

  return [
    {
      minutes: 5,
      time: "5 mn",
      stage: "Stage 1: Warm-up (Warmer)",
      procedure:
        `Activity 1 (Phonemic Flash Game): Flash 4 cards for "${topic}" and guide sound blending/segmenting.\n` +
        `T: "Sound it out together!" | Ls: Blend sounds orally for Team Points.`,
      interaction: "T-Ls",
      competency_materials: "Flashcards",
    },
    {
      minutes: 15,
      time: "15 mn",
      stage: "Stage 2: Discovery & Modelling (Install Resources)",
      procedure:
        `Activity 1 (Visual Anticipation via Think-Pair-Share): Show 3 pictures for "${topic}" and gather initial guesses.\n` +
        `Activity 2 (Implicit Noticing): Present the short text/script and use Who/What/Where leading questions (zero grammar labels).\n` +
        `Listening / Reading Model: Amine: "Today we explore ${topic}." | Meriem: "Let's look closely!"`,
      interaction: "T-Ls / Pair (TPS)",
      competency_materials: "Text/audio prompt, flashcards",
    },
    {
      minutes: 20,
      time: "20 mn",
      stage: "Stage 3: Practice & Communicative Use (Install Resources / Assessment)",
      procedure:
        `Activity 1 (Controlled Substitution Drill): Model chunks with finger word boundaries and hand intonation; pairs substitute prompts.\n` +
        `Activity 2 (Guided Gap-Fill / Anagram Task): Pairs complete 3 short items with immediate feedback.\n` +
        `Activity 3 (Personalized Role-Play): Pairs act out a real-life mini-dialogue on "${topic}" to earn Gold Stars & Explorer Badges.`,
      interaction: "Pair / Group",
      competency_materials: "Cue cards, slates, Star Chart",
    },
    {
      minutes: 5,
      time: "5 mn",
      stage: "Stage 4: Feedback / Exit Ticket (Assessment)",
      procedure:
        `Activity 1 (Ticket to Leave): Learners share one thing they learnt and one challenge on an Exit Ticket card.\n` +
        `T: "Great effort today!" | Ls: Hand in exit cards and collect Star Stickers.`,
      interaction: "Individual / T-Ls",
      competency_materials: "Exit Ticket slips, stickers",
    },
  ];
}

function resolveOfficialDomains(sessionText, rawDomains) {
  const cleaned = String(rawDomains || "").trim();
  if (/comprehension|production/i.test(cleaned)) {
    return cleaned;
  }
  const s = String(sessionText || "").toLowerCase();
  if (s.includes("write")) return "Written Comprehension / Written Production";
  if (s.includes("read")) return "Written Comprehension / Oral Production";
  return "Oral Comprehension / Oral Production";
}

function isGenericWhiteboardPanel(text) {
  const low = String(text || "").trim().toLowerCase();
  if (low.length < 20) return true;
  return (
    low.includes("date, sequence/section/session") ||
    low.includes("visual flashcards & target vocabulary") ||
    low.includes("core model chunks / text / form") ||
    low.includes("classroom star & team points tracker + learner slate practice")
  );
}

export function normalizePlan(rawPlan, args = {}, targetMinutes = null) {
  const grade = normalizeGrade(args.grade);
  const guide = LEVEL_GUIDELINES[grade];
  const expectedMinutes = Number(targetMinutes || guide.duration_minutes);
  const topic = String(args.topic || args.section || "Primary English").trim();
  const baselineStages = buildBaselineStages(args, expectedMinutes);

  const rawHeader = rawPlan?.header && typeof rawPlan.header === "object" ? rawPlan.header : {};
  const sessionLabel = String(args.session || rawHeader.session || "Lesson Session");
  const header = {
    class_profile: `${grade} Primary Class`,
    level: guide.level,
    number_of_learners: "[To be completed by teacher]",
    duration: `${expectedMinutes} mn`,
    sequence: String(args.sequence || rawHeader.sequence || "Sequence 1"),
    section: String(args.section || rawHeader.section || "Section 1"),
    session: sessionLabel,
    domains: resolveOfficialDomains(sessionLabel, rawHeader.domains),
    target_competence: scrubMetaTerms(
      String(
        args?.didactic_schema?.target_competence ||
          rawHeader.target_competence ||
          `Comprehend and interact using simple language related to ${topic}.`
      )
    ),
    session_objectives: scrubMetaTerms(
      ensureObjectiveFormula(
        rawHeader.session_objectives || args?.didactic_schema?.session_objective,
        topic
      )
    ),
    subsidiary_objectives: scrubMetaTerms(
      String(
        rawHeader.subsidiary_objectives ||
          `Practice target phonics (${args?.didactic_schema?.phonics_target || "level phonics"}) and handwriting mechanics implicitly.`
      )
    ),
    phonics_focus: scrubMetaTerms(
      String(
        args?.didactic_schema?.phonics_target || rawHeader.phonics_focus || "Level phonics target"
      )
    ),
    core_values:
      "Citizenship & Openness to the World: S/he demonstrates respect towards others and communicates respectfully with peers.",
    cross_curricular_competencies:
      "Intellectual, Methodological, Communicative, Personal and Social",
    teaching_materials: sanitizeNonMonetary(
      String(
        rawHeader.teaching_materials ||
          `Flashcards (${topic}), realia, audio/song, whiteboard, slates, copybooks`
      )
    ),
    anticipated_problems: scrubMetaTerms(
      String(
        rawHeader.anticipated_problems || "Shyness during oral turns or L1 interference."
      )
    ),
    solutions_plan_b: scrubMetaTerms(
      String(
        rawHeader.solutions_plan_b || "Use choral drilling, visual prompts, and Think-Pair-Share."
      )
    ),
  };

  let stages = Array.isArray(rawPlan?.stages) && rawPlan.stages.length > 0
    ? rawPlan.stages
    : baselineStages;

  // Enforce strict expectedMinutes total
  let mins = stages.map((st, i) => {
    const fallback = baselineStages[i]?.minutes || 5;
    const m = Number(st.minutes || String(st.time || "").match(/\d+/)?.[0] || fallback);
    return Number.isFinite(m) && m > 0 ? Math.round(m) : fallback;
  });
  if (mins.reduce((a, b) => a + b, 0) !== expectedMinutes) {
    if (stages.length === baselineStages.length) {
      mins = baselineStages.map((s) => s.minutes);
    } else {
      const sum = mins.reduce((a, b) => a + b, 0) || 1;
      mins = mins.map((m) => Math.max(1, Math.round((m * expectedMinutes) / sum)));
      const diff = expectedMinutes - mins.reduce((a, b) => a + b, 0);
      const maxIdx = mins.indexOf(Math.max(...mins));
      mins[maxIdx] = Math.max(1, mins[maxIdx] + diff);
    }
  }

  stages = stages.map((st, i) => {
    const stageTitle = String(st.stage || baselineStages[i]?.stage || `Stage ${i + 1}`);
    const bpProc = baselineStages[i]?.procedure || "";
    let proc = sanitizeNonMonetary(
      scrubMetaTerms(st.procedure || st.procedure_tasks || bpProc)
    );
    if (i === 0 && mins[i] <= 5 && /scavenger hunt/i.test(proc) && bpProc) {
      proc = bpProc;
    }
    proc = trimExcessActivities(proc, getDidacticMaxActivities(stageTitle, mins[i]));
    return {
      minutes: mins[i],
      time: `${mins[i]} mn`,
      stage: stageTitle,
      procedure: proc,
      interaction: String(st.interaction || baselineStages[i]?.interaction || "T-Ls"),
      competency_materials: sanitizeNonMonetary(
        String(st.competency_materials || baselineStages[i]?.competency_materials || "Flashcards")
      ),
    };
  });

  const rawGam = rawPlan?.gamification && typeof rawPlan.gamification === "object"
    ? rawPlan.gamification
    : {};
  const gamification = {
    title: sanitizeNonMonetary(String(rawGam.title || "AITADZ Non-Monetary Star & Explorer Quest")),
    rewards: Array.isArray(rawGam.rewards) && rawGam.rewards.length > 0
      ? rawGam.rewards.map((r) => sanitizeNonMonetary(String(r)))
      : ["Gold Stars", "Explorer Badges", "Team Points", "Stickers"],
    description: sanitizeNonMonetary(
      String(
        rawGam.description ||
          `Learners earn Gold Stars, Explorer Badges, and Team Points for active participation during "${topic}".`
      )
    ),
  };

  const rawWb = rawPlan?.whiteboard_layout && typeof rawPlan.whiteboard_layout === "object"
    ? rawPlan.whiteboard_layout
    : {};
  const defaultLeft = `Date: [Day, Date]\n${header.sequence} | ${header.section}\nTopic: ${topic}\nFlashcards & Vocabulary`;
  const defaultCenter = `Session: ${header.session}\nPhonics & Chunks: ${header.phonics_focus}`;
  const defaultRight = "Classroom Star Board:\nTeam A ★ ★ ★ | Team B ★ ★ ★\nLearner Slate Practice Zone";
  const whiteboard_layout = {
    left_panel: sanitizeNonMonetary(
      scrubMetaTerms(
        !isGenericWhiteboardPanel(rawWb.left_panel) ? rawWb.left_panel : defaultLeft
      )
    ),
    center_panel: sanitizeNonMonetary(
      scrubMetaTerms(
        !isGenericWhiteboardPanel(rawWb.center_panel) ? rawWb.center_panel : defaultCenter
      )
    ),
    right_panel: sanitizeNonMonetary(
      scrubMetaTerms(
        !isGenericWhiteboardPanel(rawWb.right_panel) ? rawWb.right_panel : defaultRight
      )
    ),
  };

  const exit_ticket = sanitizeNonMonetary(
    scrubMetaTerms(
      rawPlan?.exit_ticket ||
        `Ticket to Leave: Learners demonstrate one target word/phrase for "${topic}" and pick an emoji card.`
    )
  );

  const self_reflection = {
    what_worked: "[To be completed by teacher after session]",
    what_hindered: "[To be completed by teacher after session]",
    action_plan: "[To be completed by teacher after session]",
  };

  return {
    header,
    stages,
    gamification,
    exit_ticket,
    whiteboard_layout,
    self_reflection,
  };
}

function buildFallbackPrompts(args, expectedMinutes) {
  const grade = normalizeGrade(args.grade);
  const guide = LEVEL_GUIDELINES[grade];
  const topic = String(args.topic || "Primary English").trim();
  const lockedObjective = String(args?.didactic_schema?.session_objective || "").trim();
  const sysPrompt =
    args.system_prompt ||
    `You are an Algerian Ministry of National Education (CNP) Primary English Inspector & Master Teacher. Return ONLY valid JSON for a ${expectedMinutes}-minute ${grade} (${guide.guide}) lesson plan. OBJECTIVE-FIRST RULE: Conceive every stage (Warmer -> Install Resources -> Assessment) specifically so learners achieve the exact official Session Objective. PHONETICS & LEVEL RULES: Verify every phonics target and distractor by actual British English (RP) pronunciation (never spelling — e.g. Monday /ˈmʌndeɪ/ contains /ʌ/, never use it as a 'no /ʌ/' distractor); keep EVERY question, dialogue, and task strictly within the current grade/section's introduced chunks (never introduce higher-grade structures like 'Does... like...?' in 3PS). Handwriting rule: ${guide.handwriting} Automatically match the number of activities in each stage to the Algerian Didactic Guide and stage duration (1 focused activity for 5-mn warm-ups, exit tickets, or single-task stages; 1-2 for 8-12 mn stages; 2-3+ only for 15-30 mn multi-phase stages — NEVER force a fixed 3 activities in every step). Include verbatim Listening Script / Reading Text / Model Form + Answer Key and explicit 'T:' / 'Ls:' micro-interactions. Stick strictly to the official Algerian Ministry Didactic Guide: NO explicit grammar lectures, NO learner meta-terms (skim/scan/gist/prediction), NO invented gamification quests/badges/stars/whiteboard boxes/money rewards.`;
  const objectiveLine = lockedObjective ? ` Locked Official Session Objective: "${lockedObjective}".` : "";
  const userPrompt =
    args.user_prompt ||
    `Create a deeply detailed ${expectedMinutes}-minute ${grade} lesson plan for Sequence "${args.sequence || ""}", Section "${args.section || ""}", Session "${args.session || ""}", Topic "${topic}".${objectiveLine} Return valid JSON with keys: header, stages, exit_ticket, self_reflection.`;
  return { sysPrompt, userPrompt };
}

function isWorkersAiQuotaError(errText) {
  const s = String(errText || "").toLowerCase();
  return s.includes("4006") || s.includes("daily free allocation") || s.includes("neurons");
}

function parseDataUri(dataUri) {
  const m = String(dataUri || "").match(/^data:(image\/[a-zA-Z0-9.+-]+);base64,([\s\S]+)$/);
  if (!m) return null;
  return { mimeType: m[1].toLowerCase(), data: m[2].trim() };
}

async function callGeminiApi({
  apiKey,
  model = DEFAULT_GEMINI_MODEL,
  systemPrompt = "",
  userText = "",
  imageDataUri = "",
  jsonMode = false,
  temperature = 0.2,
  maxOutputTokens = 4096,
}) {
  const trimmedKey = String(apiKey || "").trim();
  const modelsToTry =
    model === DEFAULT_GEMINI_MODEL ? GEMINI_FALLBACK_MODELS : [model, ...GEMINI_FALLBACK_MODELS];

  const parts = [];
  if (userText) {
    parts.push({ text: userText });
  }
  if (imageDataUri) {
    const parsedImg = parseDataUri(imageDataUri);
    if (!parsedImg) {
      throw new Error("Invalid base64 image_data_uri for Gemini Vision.");
    }
    parts.push({
      inlineData: {
        mimeType: parsedImg.mimeType,
        data: parsedImg.data,
      },
    });
  }

  const buildBody = (thinkingLevel) => {
    const generationConfig = {
      temperature,
      maxOutputTokens,
    };
    if (thinkingLevel) {
      generationConfig.thinkingConfig = { thinkingLevel };
    }
    if (jsonMode) {
      generationConfig.responseMimeType = "application/json";
    }
    const reqBody = {
      contents: [{ role: "user", parts }],
      generationConfig,
    };
    if (systemPrompt) {
      reqBody.systemInstruction = { parts: [{ text: systemPrompt }] };
    }
    return reqBody;
  };

  const endpointErrors = [];
  for (const candidateModel of modelsToTry) {
    const encodedModel = encodeURIComponent(candidateModel);
    // Always try free-tier Google AI Studio endpoint first (no billing card required)
    const devEndpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodedModel}:generateContent`;
    const thinkingLevels = ["minimal", "low"];

    let shouldTryNextModel = false;
    for (const tLevel of thinkingLevels) {
      let resp;
      try {
        const fetchOpts = {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-goog-api-key": trimmedKey,
          },
          body: JSON.stringify(buildBody(tLevel)),
        };
        if (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function") {
          fetchOpts.signal = AbortSignal.timeout(42_000);
        }
        resp = await fetch(devEndpoint, fetchOpts);
      } catch (fetchErr) {
        endpointErrors.push(`${candidateModel}: ${String(fetchErr?.message || fetchErr).slice(0, 120)}`);
        shouldTryNextModel = true;
        break;
      }

      if (resp.ok) {
        const data = await resp.json();
        const respParts = data?.candidates?.[0]?.content?.parts;
        if (!Array.isArray(respParts)) {
          return { text: "", model: candidateModel };
        }
        const text = respParts
          .filter((p) => typeof p?.text === "string" && !p.thought)
          .map((p) => p.text)
          .join("")
          .trim();
        return { text, model: candidateModel };
      }

      let cleanErr = "";
      try {
        const rawTxt = await resp.text();
        try {
          const parsedErr = JSON.parse(rawTxt);
          cleanErr = String(parsedErr?.error?.message || rawTxt).replace(/\s+/g, " ").slice(0, 140);
        } catch {
          cleanErr = rawTxt.replace(/\s+/g, " ").slice(0, 140);
        }
      } catch {
        cleanErr = "";
      }

      // If this model rejects "minimal", retry with "low"
      if (resp.status === 400 && tLevel === "minimal" && /thinking/i.test(cleanErr)) {
        continue;
      }

      endpointErrors.push(`${candidateModel} HTTP ${resp.status}: ${cleanErr}`);
      shouldTryNextModel = resp.status === 429 || resp.status === 404 || resp.status >= 500;
      break;
    }

    if (!shouldTryNextModel) {
      break;
    }
  }

  throw new Error(endpointErrors.join(" | "));
}

async function runLessonGeneration(args, env = {}) {
  const grade = normalizeGrade(args.grade);
  const expectedMinutes = LEVEL_GUIDELINES[grade].duration_minutes;
  const { sysPrompt, userPrompt } = buildFallbackPrompts(args, expectedMinutes);
  let rawModelOutput = null;
  let activeModel = env.DEFAULT_AI_MODEL || DEFAULT_WORKERS_AI_MODEL;
  let sourceTag = "workers_ai";
  let aiError = "";
  const preferGemini = String(env.PREFER_GEMINI || "").toLowerCase() === "true";

  // 1. Optional external OpenAI-compatible gateway / provider
  if (env.LLM_BASE_URL && env.LLM_API_KEY) {
    const endpoint = `${String(env.LLM_BASE_URL).replace(/\/+$/, "")}/chat/completions`;
    const modelId = env.LLM_MODEL || "gpt-4o-mini";
    activeModel = modelId;
    sourceTag = "external_llm";
    const resp = await fetch(endpoint, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.LLM_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: modelId,
        messages: [
          { role: "system", content: sysPrompt },
          { role: "user", content: userPrompt },
        ],
        temperature: 0.2,
        response_format: { type: "json_object" },
      }),
    });
    if (!resp.ok) {
      throw new Error(`Upstream LLM HTTP ${resp.status}`);
    }
    rawModelOutput = await resp.json();
  } else {
    const errors = [];
    if (!preferGemini && env.AI && typeof env.AI.run === "function") {
      // 2. Native Cloudflare Workers AI binding
      const model = env.DEFAULT_AI_MODEL || DEFAULT_WORKERS_AI_MODEL;
      activeModel = model;
      const basePayload = {
        messages: [
          { role: "system", content: sysPrompt },
          { role: "user", content: userPrompt },
        ],
        temperature: 0.4,
        max_tokens: 4096,
      };
      const attempts = [
        { ...basePayload, reasoning_effort: "none" },
        basePayload,
      ];
      for (const payload of attempts) {
        try {
          const candidate = await env.AI.run(model, payload);
          rawModelOutput = candidate;
          if (extractJsonObject(candidate)) {
            sourceTag = "workers_ai";
            break;
          }
          const rawPreview =
            typeof candidate === "string"
              ? candidate.slice(0, 140)
              : JSON.stringify(candidate || {}).slice(0, 140);
          errors.push(`unparseable(${rawPreview})`);
        } catch (err) {
          const msg = String(err?.message || err);
          if (isWorkersAiQuotaError(msg)) {
            errors.push("workers_ai:4006_daily_quota");
            break;
          }
          errors.push(msg);
        }
      }
    } else if (!preferGemini) {
      errors.push("AI binding unavailable");
    }

    // 3. Automatic failover to Google Gemini API (e.g. when Workers AI hits daily 4006 neuron cap)
    if (!extractJsonObject(rawModelOutput) && env.GEMINI_API_KEY) {
      const geminiModel = env.GEMINI_MODEL || DEFAULT_GEMINI_MODEL;
      activeModel = geminiModel;
      try {
        const { text: geminiText, model: usedModel } = await callGeminiApi({
          apiKey: env.GEMINI_API_KEY,
          model: geminiModel,
          systemPrompt: sysPrompt,
          userText: userPrompt,
          jsonMode: true,
          temperature: 0.3,
          maxOutputTokens: 8192,
        });
        activeModel = usedModel || geminiModel;
        if (extractJsonObject(geminiText)) {
          rawModelOutput = geminiText;
          sourceTag = "gemini_api";
        } else {
          errors.unshift(`${activeModel}: unparseable(${geminiText.slice(0, 140)})`);
        }
      } catch (err) {
        errors.unshift(`${geminiModel}: ${String(err?.message || err)}`);
      }
    }

    if (!extractJsonObject(rawModelOutput) && errors.length > 0) {
      aiError = errors.join(" | ");
    }
  }

  const extracted = extractJsonObject(rawModelOutput);
  const normalized = normalizePlan(extracted, args, expectedMinutes);
  normalized._source = extracted ? sourceTag : "fallback";
  normalized._model = activeModel;
  if (!extracted) {
    const snippet =
      typeof rawModelOutput === "string"
        ? rawModelOutput.slice(0, 180)
        : rawModelOutput
          ? JSON.stringify(rawModelOutput).slice(0, 180)
          : "null";
    normalized._ai_error = aiError || `JSON extraction failed; raw=${snippet}`;
  }
  console.log(
    `[aitadz-mcp] grade=${grade} model=${activeModel} source=${normalized._source}` +
      (normalized._ai_error ? ` err=${normalized._ai_error.slice(0, 200)}` : "")
  );
  return normalized;
}

export function extractMarkdownText(rawInput) {
  if (!rawInput) return "";
  if (typeof rawInput === "object" && !Array.isArray(rawInput)) {
    if (typeof rawInput.markdown === "string") {
      return extractMarkdownText(rawInput.markdown);
    }
    if (rawInput.result && typeof rawInput.result === "object") {
      const nested = extractMarkdownText(rawInput.result);
      if (nested) return nested;
    }
    if (typeof rawInput.response === "string") {
      return extractMarkdownText(rawInput.response);
    }
    if (Array.isArray(rawInput.choices) && rawInput.choices[0]?.message) {
      const msg = rawInput.choices[0].message;
      if (typeof msg.content === "string" && msg.content.trim()) {
        return extractMarkdownText(msg.content);
      }
    }
    if (Array.isArray(rawInput.output)) {
      for (const item of rawInput.output) {
        if (typeof item?.text === "string" && item.text.trim()) {
          return extractMarkdownText(item.text);
        }
        if (Array.isArray(item?.content)) {
          for (const part of item.content) {
            if (typeof part?.text === "string" && part.text.trim()) {
              return extractMarkdownText(part.text);
            }
          }
        }
      }
    }
    return "";
  }
  if (typeof rawInput !== "string") return "";

  let text = rawInput
    .replace(/<(?:think|thought)>[\s\S]*?<\/(?:think|thought)>/gi, "")
    .replace(/<\|thought\|>[\s\S]*?<\|thought\|>/gi, "")
    .replace(/<unused94>thought[\s\S]*?<unused95>/gi, "")
    .trim();
  if (!text) return "";

  const fence = text.match(/^```(?:markdown|md)?\s*\r?\n([\s\S]*?)\r?\n```\s*$/i);
  if (fence) {
    text = fence[1].trim();
  }
  return text;
}

export function normalizeMarkdownDocument(rawMarkdown, args = {}) {
  const markdown = String(rawMarkdown || "").trim();
  const titleMatch = markdown.match(/^#{1,2}\s+(.+)$/m);
  const title = titleMatch ? titleMatch[1].replace(/\*\*/g, "").trim() : "";
  const imgMatches = markdown.match(/\[\[IMG:\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+[^\]]*\]\]/gi) || [];
  const arabicChars = (markdown.match(/[\u0600-\u06FF]/g) || []).length;
  const latinChars = (markdown.match(/[A-Za-z]/g) || []).length;
  const direction = arabicChars > latinChars && arabicChars > 10 ? "rtl" : "ltr";

  return {
    format: "markdown",
    title,
    markdown,
    direction,
    illustration_count: imgMatches.length,
    filename: String(args.filename || "image.png"),
  };
}

async function runImageToDocumentExtraction(args, env = {}) {
  const imageDataUri = String(args.image_data_uri || "").trim();
  if (!imageDataUri.startsWith("data:image/")) {
    throw new Error("image_data_uri must be a valid base64 data:image/... URI.");
  }

  const visionSystemPrompt =
    "You are an expert OCR & illustrated-worksheet reconstruction engine converting a PNG/JPG worksheet image into clean, fully editable Markdown for Microsoft Word (.docx).\n" +
    "STRICT RULES:\n" +
    "1. Transcribe EVERY visible word, title, instruction, exercise number, fill-in-the-blank (______), checkbox ([ ]), word bank, and table cell faithfully in its ORIGINAL language (English, French, Arabic, or mixed). NEVER summarize, translate, or skip lines.\n" +
    "2. Use clean standard Markdown:\n" +
    "   - `# Title` for the main title, `## Section` / `### Activity` for headings.\n" +
    "   - `**bold**` and `*italic*` where emphasized.\n" +
    "   - `- item` or `1. item` for lists.\n" +
    "   - `> Word Bank: ...` for boxed word banks or tip boxes.\n" +
    "   - Standard `| Col 1 | Col 2 |` Markdown tables with `| --- | --- |` separator rows for grids, matching tables, or forms.\n" +
    "3. ILLUSTRATION & DRAWING CROPS (CRITICAL FOR ILLUSTRATED WORKSHEETS):\n" +
    "   - Whenever a drawing, clipart, cartoon, photo, icon, or map appears on the worksheet, insert an inline tag at its exact reading position (or directly inside its table cell!) using normalized 0-1000 coordinates `[ymin, xmin, ymax, xmax]`:\n" +
    "     `[[IMG: ymin, xmin, ymax, xmax | short label]]`\n" +
    "   - Example standalone row of 3 pictures: `[[IMG: 210, 60, 390, 300 | cat]] [[IMG: 210, 360, 390, 600 | dog]] [[IMG: 210, 660, 390, 900 | bird]]`\n" +
    "   - Example matching table cell: `| [[IMG: 420, 70, 560, 240 | pencil]] | ________ |`\n" +
    "   - Crop ONLY each individual illustration/drawing tightly (NEVER box the whole worksheet page or plain text blocks!).\n" +
    "4. Output ONLY the clean reconstructed Markdown — NO preamble, NO commentary, NO outer ```markdown fences.";

  const visionUserText =
    "Convert this illustrated worksheet image into complete, faithful editable Markdown, marking every drawing/illustration with [[IMG: ymin, xmin, ymax, xmax | label]] so it can be cropped and embedded directly into Word.";

  const visionMessages = [
    { role: "system", content: visionSystemPrompt },
    {
      role: "user",
      content: [
        {
          type: "text",
          text: visionUserText,
        },
        {
          type: "image_url",
          image_url: { url: imageDataUri },
        },
      ],
    },
  ];

  let rawModelOutput = null;
  let extractedMd = "";
  let activeModel = env.DEFAULT_AI_MODEL || DEFAULT_WORKERS_AI_MODEL;
  let sourceTag = "workers_ai";
  let aiError = "";
  const preferGemini = String(env.PREFER_GEMINI || "").toLowerCase() === "true";

  if (env.LLM_BASE_URL && env.LLM_API_KEY) {
    const endpoint = `${String(env.LLM_BASE_URL).replace(/\/+$/, "")}/chat/completions`;
    const modelId = env.LLM_MODEL || "gpt-4o-mini";
    activeModel = modelId;
    sourceTag = "external_llm";
    const resp = await fetch(endpoint, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.LLM_API_KEY}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        model: modelId,
        messages: visionMessages,
        temperature: 0.1,
        max_tokens: 4096,
      }),
    });
    if (!resp.ok) {
      throw new Error(`Upstream Vision LLM HTTP ${resp.status}`);
    }
    rawModelOutput = await resp.json();
    extractedMd = extractMarkdownText(rawModelOutput);
  } else {
    const errors = [];
    if (!preferGemini && env.AI && typeof env.AI.run === "function") {
      const primaryModel = env.DEFAULT_AI_MODEL || DEFAULT_WORKERS_AI_MODEL;
      const fallbackModel = env.FALLBACK_VISION_MODEL || FALLBACK_VISION_MODEL;
      const basePayload = {
        messages: visionMessages,
        temperature: 0.1,
        max_tokens: 4096,
      };
      const attempts = [
        { model: primaryModel, payload: { ...basePayload, chat_template_kwargs: { enable_thinking: false } } },
        { model: primaryModel, payload: { ...basePayload, reasoning_effort: "none" } },
        { model: fallbackModel, payload: basePayload },
      ];
      for (const attempt of attempts) {
        activeModel = attempt.model;
        try {
          const candidate = await env.AI.run(attempt.model, attempt.payload);
          rawModelOutput = candidate;
          const md = extractMarkdownText(candidate);
          if (md && md.length >= 8) {
            extractedMd = md;
            sourceTag = "workers_ai";
            break;
          }
          const rawPreview =
            typeof candidate === "string"
              ? candidate.slice(0, 120)
              : JSON.stringify(candidate || {}).slice(0, 120);
          errors.push(`${attempt.model}: empty(${rawPreview})`);
        } catch (err) {
          const msg = String(err?.message || err);
          if (isWorkersAiQuotaError(msg)) {
            errors.push(`${attempt.model}:4006_daily_quota`);
            break;
          }
          errors.push(`${attempt.model}: ${msg}`);
        }
      }
    } else if (!preferGemini) {
      errors.push("AI binding unavailable");
    }

    // Automatic failover to Google Gemini Vision API (e.g. when Workers AI hits daily 4006 neuron cap)
    if (!extractedMd && env.GEMINI_API_KEY) {
      const geminiModel = env.GEMINI_VISION_MODEL || env.GEMINI_MODEL || DEFAULT_GEMINI_MODEL;
      activeModel = geminiModel;
      try {
        const { text: geminiText, model: usedModel } = await callGeminiApi({
          apiKey: env.GEMINI_API_KEY,
          model: geminiModel,
          systemPrompt: visionSystemPrompt,
          userText: visionUserText,
          imageDataUri,
          jsonMode: false,
          temperature: 0.1,
          maxOutputTokens: 8192,
        });
        activeModel = usedModel || geminiModel;
        rawModelOutput = geminiText;
        const md = extractMarkdownText(geminiText);
        if (md && md.length >= 8) {
          extractedMd = md;
          sourceTag = "gemini_api";
        } else {
          errors.unshift(`${activeModel}: empty(${geminiText.slice(0, 120)})`);
        }
      } catch (err) {
        errors.unshift(`${geminiModel}: ${String(err?.message || err)}`);
      }
    }

    if (!extractedMd && errors.length > 0) {
      aiError = errors.join(" | ");
    }
  }

  const normalized = normalizeMarkdownDocument(extractedMd, args);
  normalized._source = extractedMd ? sourceTag : "fallback";
  normalized._model = activeModel;
  if (normalized._source === "fallback") {
    const snippet =
      typeof rawModelOutput === "string"
        ? rawModelOutput.slice(0, 180)
        : rawModelOutput
          ? JSON.stringify(rawModelOutput).slice(0, 180)
          : "null";
    normalized._ai_error = aiError || `Vision Markdown extraction failed; raw=${snippet}`;
  }
  console.log(
    `[aitadz-mcp] tool=extract_document_from_image model=${activeModel} source=${normalized._source} chars=${normalized.markdown.length} imgs=${normalized.illustration_count}` +
      (normalized._ai_error ? ` err=${normalized._ai_error.slice(0, 200)}` : "")
  );
  return normalized;
}

export async function handleJsonRpc(rpcBody, env = {}) {
  const id = rpcBody?.id ?? null;
  const method = rpcBody?.method;
  const params = rpcBody?.params || {};

  // JSON-RPC notifications (no id) require no response payload
  if (method === "notifications/initialized" && id === null) {
    return { status: 202, body: null };
  }

  if (method === "initialize") {
    return {
      status: 200,
      body: {
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: PROTOCOL_VERSION,
          capabilities: {
            tools: { listChanged: false },
          },
          serverInfo: {
            name: env.SERVICE_NAME || "aitadz-mcp-server",
            version: "1.0.0",
          },
        },
      },
    };
  }

  if (method === "ping") {
    return { status: 200, body: { jsonrpc: "2.0", id, result: {} } };
  }

  if (method === "tools/list") {
    return {
      status: 200,
      body: {
        jsonrpc: "2.0",
        id,
        result: { tools: TOOLS },
      },
    };
  }

  if (method === "tools/call") {
    const toolName = params.name;
    const args = params.arguments || {};

    if (toolName === "get_didactic_guidelines") {
      const grade = normalizeGrade(args.grade);
      const guidelines = { grade, ...LEVEL_GUIDELINES[grade] };
      return {
        status: 200,
        body: {
          jsonrpc: "2.0",
          id,
          result: {
            content: [{ type: "text", text: JSON.stringify(guidelines, null, 2) }],
            structuredContent: guidelines,
            isError: false,
          },
        },
      };
    }

    if (toolName === "generate_lesson_plan") {
      try {
        const plan = await runLessonGeneration(args, env);
        return {
          status: 200,
          body: {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify(plan) }],
              structuredContent: plan,
              isError: false,
            },
          },
        };
      } catch (err) {
        return {
          status: 200,
          body: {
            jsonrpc: "2.0",
            id,
            result: {
              content: [
                {
                  type: "text",
                  text: `Lesson generation error: ${err?.message || String(err)}`,
                },
              ],
              isError: true,
            },
          },
        };
      }
    }

    if (toolName === "extract_document_from_image") {
      try {
        const doc = await runImageToDocumentExtraction(args, env);
        return {
          status: 200,
          body: {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify(doc) }],
              structuredContent: doc,
              isError: false,
            },
          },
        };
      } catch (err) {
        return {
          status: 200,
          body: {
            jsonrpc: "2.0",
            id,
            result: {
              content: [
                {
                  type: "text",
                  text: `Image extraction error: ${err?.message || String(err)}`,
                },
              ],
              isError: true,
            },
          },
        };
      }
    }

    return {
      status: 200,
      body: {
        jsonrpc: "2.0",
        id,
        error: {
          code: -32601,
          message: `Unknown MCP tool: ${toolName}`,
        },
      },
    };
  }

  return {
    status: 200,
    body: {
      jsonrpc: "2.0",
      id,
      error: {
        code: -32601,
        message: `Unsupported MCP method: ${method}`,
      },
    },
  };
}

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }

    if (request.method === "GET" && (url.pathname === "/health" || url.pathname === "/")) {
      return jsonResponse({
        status: "ok",
        service: env.SERVICE_NAME || "aitadz-cloudflare-mcp-server",
        protocol: `mcp/${PROTOCOL_VERSION}`,
      });
    }

    if (request.method === "POST" && (url.pathname === "/mcp" || url.pathname === "/")) {
      if (!verifyAccessHeaders(request, env)) {
        return jsonResponse(
          {
            jsonrpc: "2.0",
            id: null,
            error: {
              code: -32001,
              message: "Unauthorized: invalid CF-Access-Client-Id or CF-Access-Client-Secret.",
            },
          },
          401
        );
      }

      let rpcBody;
      try {
        rpcBody = await request.json();
      } catch {
        return jsonResponse(
          {
            jsonrpc: "2.0",
            id: null,
            error: { code: -32700, message: "Parse error: invalid JSON body." },
          },
          400
        );
      }

      const { status, body } = await handleJsonRpc(rpcBody, env);
      if (body === null) {
        return new Response(null, { status, headers: corsHeaders() });
      }
      return jsonResponse(body, status);
    }

    return jsonResponse({ error: "Not found" }, 404);
  },
};
