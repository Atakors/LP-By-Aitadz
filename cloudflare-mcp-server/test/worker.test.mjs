import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

const TEST_ENV = {
  CF_ACCESS_CLIENT_ID: "cf-id-test.access",
  CF_ACCESS_CLIENT_SECRET: "cf-secret-test",
  DEFAULT_AI_MODEL: "@cf/google/gemma-4-26b-a4b-it",
  SERVICE_NAME: "aitadz-cloudflare-mcp-server",
};

function makeMcpRequest(payload, headers = {}) {
  return new Request("https://mcp.aitadz.pro/mcp", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...headers,
    },
    body: JSON.stringify(payload),
  });
}

test("GET /health returns 200 OK", async () => {
  const req = new Request("https://mcp.aitadz.pro/health", { method: "GET" });
  const res = await worker.fetch(req, TEST_ENV);
  assert.equal(res.status, 200);
  const data = await res.json();
  assert.equal(data.status, "ok");
  assert.equal(data.protocol, "mcp/2024-11-05");
});

test("POST /mcp enforces CF-Access-Client-Id and CF-Access-Client-Secret when configured", async () => {
  const reqMissing = makeMcpRequest({ jsonrpc: "2.0", id: 1, method: "tools/list" });
  const resMissing = await worker.fetch(reqMissing, TEST_ENV);
  assert.equal(resMissing.status, 401);

  const reqWrong = makeMcpRequest(
    { jsonrpc: "2.0", id: 1, method: "tools/list" },
    {
      "CF-Access-Client-Id": "cf-id-test.access",
      "CF-Access-Client-Secret": "wrong-secret",
    }
  );
  const resWrong = await worker.fetch(reqWrong, TEST_ENV);
  assert.equal(resWrong.status, 401);
});

test("POST /mcp handles initialize and tools/list", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };

  const initRes = await worker.fetch(
    makeMcpRequest({ jsonrpc: "2.0", id: 1, method: "initialize" }, authHeaders),
    TEST_ENV
  );
  assert.equal(initRes.status, 200);
  const initJson = await initRes.json();
  assert.equal(initJson.result.protocolVersion, "2024-11-05");

  const listRes = await worker.fetch(
    makeMcpRequest({ jsonrpc: "2.0", id: 2, method: "tools/list" }, authHeaders),
    TEST_ENV
  );
  assert.equal(listRes.status, 200);
  const listJson = await listRes.json();
  const toolNames = listJson.result.tools.map((t) => t.name);
  assert.deepEqual(toolNames, [
    "generate_lesson_plan",
    "get_didactic_guidelines",
    "extract_document_from_image",
  ]);
});

test("tools/call get_didactic_guidelines returns 60 mn for 3PS/4PS and 45 mn for 5PS", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };

  for (const [grade, expectedMinutes] of [
    ["3PS", 60],
    ["4PS", 60],
    ["5PS", 45],
  ]) {
    const res = await worker.fetch(
      makeMcpRequest(
        {
          jsonrpc: "2.0",
          id: `guideline-${grade}`,
          method: "tools/call",
          params: {
            name: "get_didactic_guidelines",
            arguments: { grade },
          },
        },
        authHeaders
      ),
      TEST_ENV
    );
    assert.equal(res.status, 200);
    const body = await res.json();
    assert.equal(body.result.isError, false);
    assert.equal(body.result.structuredContent.duration_minutes, expectedMinutes);
    assert.equal(body.result.structuredContent.duration_label, `${expectedMinutes} mn`);
  }
});

test("tools/call generate_lesson_plan invokes Workers AI, scrubs meta/monetary terms, and enforces 60/45 mn", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };

  let aiCalls = 0;
  const mockEnv = {
    ...TEST_ENV,
    AI: {
      async run(model, input) {
        aiCalls += 1;
        assert.equal(model, TEST_ENV.DEFAULT_AI_MODEL);
        assert.equal(input.messages.length, 2);
        assert.equal(input.max_tokens, 4096);
        assert.equal(input.reasoning_effort, "none");
        return {
          response:
            "```json\n" +
            JSON.stringify({
              header: {
                session_objectives: "name school facilities and describe them.",
              },
              stages: [
                {
                  minutes: 10,
                  stage: "Stage 1: Warm-up",
                  procedure: "Warm up with flashcards and earn coins or money.",
                  interaction: "T-Ls",
                  competency_materials: "Flashcards",
                },
                {
                  minutes: 10,
                  stage: "Stage 2: Practice",
                  procedure: "Ask pupils to skim and scan for gist and make a prediction.",
                  interaction: "Pair",
                  competency_materials: "Word cards",
                },
              ],
            }) +
            "\n```",
        };
      },
    },
  };

  // Test 4PS -> must enforce 60 mn
  const res4 = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "gen-4ps",
        method: "tools/call",
        params: {
          name: "generate_lesson_plan",
          arguments: {
            grade: "4PS",
            sequence: "Sequence 2: School",
            section: "Section 1: Facilities",
            session: "Session 3: I Read & Enjoy",
            topic: "Library & Canteen",
          },
        },
      },
      authHeaders
    ),
    mockEnv
  );
  assert.equal(res4.status, 200);
  const body4 = await res4.json();
  assert.equal(aiCalls, 1);
  assert.equal(body4.result.isError, false);

  const plan4 = JSON.parse(body4.result.content[0].text);
  assert.equal(plan4.header.duration, "60 mn");
  assert.ok(plan4.header.session_objectives.startsWith("By the end of the session, learners will be able to"));
  const total4 = plan4.stages.reduce((acc, s) => acc + s.minutes, 0);
  assert.equal(total4, 60);

  const serialized4 = JSON.stringify(plan4).toLowerCase();
  for (const banned of ["coins", "money", "skim", "scan", "gist", "prediction"]) {
    assert.ok(!serialized4.includes(banned), `Found banned term ${banned}`);
  }

  // Test 5PS -> must enforce 45 mn
  const res5 = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "gen-5ps",
        method: "tools/call",
        params: {
          name: "generate_lesson_plan",
          arguments: {
            grade: "5PS",
            sequence: "Sequence 1: Jobs, Occupations and Hobbies",
            section: "Section 1: Jobs and Occupations",
            session: "I Listen and Interact",
            topic: "Jobs in Algeria",
          },
        },
      },
      authHeaders
    ),
    mockEnv
  );
  const body5 = await res5.json();
  const plan5 = body5.result.structuredContent;
  assert.equal(plan5.header.duration, "45 mn");
  assert.equal(
    plan5.stages.reduce((acc, s) => acc + s.minutes, 0),
    45
  );
});

test("tools/call generate_lesson_plan produces rich multi-activity fallback when AI binding is absent", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };

  const res = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "fallback-4ps",
        method: "tools/call",
        params: {
          name: "generate_lesson_plan",
          arguments: {
            grade: "4PS",
            sequence: "Sequence 2: School",
            section: "Section 1: Facilities",
            session: "Session 2: I Read & Discover",
            topic: "Library & Canteen",
          },
        },
      },
      authHeaders
    ),
    TEST_ENV
  );
  assert.equal(res.status, 200);
  const body = await res.json();
  const plan = body.result.structuredContent;
  assert.equal(plan.header.duration, "60 mn");
  const installStages = plan.stages.filter((s) => s.stage.includes("Install Resources"));
  assert.ok(installStages.length >= 2);
  for (const st of installStages) {
    assert.ok(st.procedure.includes("Activity 1"), "Missing Activity 1 in fallback stage");
    assert.ok(st.procedure.includes("Activity 2"), "Missing Activity 2 in fallback stage");
  }
});

test("extractJsonObject repairs unescaped newlines inside LLM JSON strings", async () => {
  const { extractJsonObject } = await import("../src/index.js");
  const messyJson =
    '{\n' +
    '  "header": {"session_objectives": "name school subjects."},\n' +
    '  "stages": [\n' +
    '    {"minutes": 15, "stage": "Stage 1", "procedure": "Activity 1 (Song):\nSunday, Monday!\nArabic and English!"},\n' +
    '  ]\n' +
    '}';
  const parsed = extractJsonObject(messyJson);
  assert.ok(parsed);
  assert.ok(parsed.stages[0].procedure.includes("Sunday, Monday!"));
});

test("tools/call generate_lesson_plan preserves didactic_schema.session_objective in prompt and fallback", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };
  const lockedObj =
    "By the end of the session, learners will be able to write Print lowercase Family 1 ('l' family: i, j, l, t, u) accurately.";

  let capturedUserPrompt = "";
  const mockEnv = {
    ...TEST_ENV,
    AI: {
      async run(_model, input) {
        capturedUserPrompt = input.messages[1].content;
        return { response: '{"stages": []}' };
      },
    },
  };

  const res = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "locked-obj-3ps",
        method: "tools/call",
        params: {
          name: "generate_lesson_plan",
          arguments: {
            grade: "3PS",
            sequence: "Sequence 1: Family & Friends",
            section: "Section 1: Family",
            session: "Session 3: I Read & Write",
            topic: "Family",
            didactic_schema: {
              session_objective: lockedObj,
              phonics_target: "Print lowercase Family 1: i, j, l, t, u",
            },
          },
        },
      },
      authHeaders
    ),
    mockEnv
  );
  assert.equal(res.status, 200);
  assert.ok(capturedUserPrompt.includes(lockedObj));
  const body = await res.json();
  assert.equal(body.result.structuredContent.header.session_objectives, lockedObj);
});

test("extractJsonObject strips Gemma 4 native thought tokens and retries unparseable attempt", async () => {
  const { extractJsonObject } = await import("../src/index.js");
  const withGemma4Thoughts =
    '<unused94>thought\nLet me plan {"draft": true}\n<unused95>{"header":{"session_objectives":"read words"},"stages":[]}';
  const parsed = extractJsonObject(withGemma4Thoughts);
  assert.ok(parsed);
  assert.equal(parsed.header.session_objectives, "read words");

  const withPipeThoughts =
    '<|thought|>thinking {bad json<|thought|>{"header":{"session_objectives":"write print letters"},"stages":[]}';
  const parsed2 = extractJsonObject(withPipeThoughts);
  assert.ok(parsed2);
  assert.equal(parsed2.header.session_objectives, "write print letters");
});

test("tools/call extract_document_from_image invokes Gemma 4 Vision and extracts Markdown with illustration crops", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };
  let capturedInput = null;
  const mockEnv = {
    ...TEST_ENV,
    AI: {
      async run(model, input) {
        assert.equal(model, TEST_ENV.DEFAULT_AI_MODEL);
        capturedInput = input;
        return {
          response:
            "<unused94>thought\nScanning worksheet layout...\n<unused95>```markdown\n" +
            "# Year 4 English Worksheet\n\n" +
            "## Task 1: Look and Match\n\n" +
            "> Word Bank: library - canteen - classroom\n\n" +
            "| Picture | Room |\n" +
            "| --- | --- |\n" +
            "| [[IMG: 220, 80, 390, 320 | school library]] | Library |\n" +
            "| [[IMG: 420, 80, 590, 320 | school canteen]] | Canteen |\n" +
            "```",
        };
      },
    },
  };

  const tinyPngDataUri =
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

  const res = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "vision-png-1",
        method: "tools/call",
        params: {
          name: "extract_document_from_image",
          arguments: {
            image_data_uri: tinyPngDataUri,
            filename: "worksheet.png",
          },
        },
      },
      authHeaders
    ),
    mockEnv
  );
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.result.isError, false);
  assert.equal(capturedInput.chat_template_kwargs.enable_thinking, false);
  assert.equal(capturedInput.messages[1].content[1].type, "image_url");
  assert.equal(capturedInput.messages[1].content[1].image_url.url, tinyPngDataUri);

  const doc = body.result.structuredContent;
  assert.equal(doc._source, "workers_ai");
  assert.equal(doc.format, "markdown");
  assert.equal(doc.title, "Year 4 English Worksheet");
  assert.equal(doc.illustration_count, 2);
  assert.ok(doc.markdown.includes("[[IMG: 220, 80, 390, 320 | school library]]"));
  assert.ok(!doc.markdown.includes("<unused94>"));
});

test("tools/call extract_document_from_image falls back to Mistral Small Vision when Gemma 4 fails", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };
  const calledModels = [];
  const mockEnv = {
    ...TEST_ENV,
    AI: {
      async run(model) {
        calledModels.push(model);
        if (model === TEST_ENV.DEFAULT_AI_MODEL) {
          return { response: "" };
        }
        return {
          choices: [
            {
              message: {
                content:
                  "# Illustrated Reading Worksheet\n\n1. Read the text and tick [ ] the right answer.\n\n[[IMG: 150, 120, 420, 480 | smiling boy]]",
              },
            },
          ],
        };
      },
    },
  };

  const tinyPngDataUri =
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

  const res = await worker.fetch(
    makeMcpRequest(
      {
        jsonrpc: "2.0",
        id: "vision-png-fallback",
        method: "tools/call",
        params: {
          name: "extract_document_from_image",
          arguments: {
            image_data_uri: tinyPngDataUri,
            filename: "illustrated_sheet.png",
          },
        },
      },
      authHeaders
    ),
    mockEnv
  );
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.result.isError, false);
  assert.deepEqual(calledModels, [
    "@cf/google/gemma-4-26b-a4b-it",
    "@cf/google/gemma-4-26b-a4b-it",
    "@cf/mistralai/mistral-small-3.1-24b-instruct",
  ]);
  const doc = body.result.structuredContent;
  assert.equal(doc._source, "workers_ai");
  assert.equal(doc._model, "@cf/mistralai/mistral-small-3.1-24b-instruct");
  assert.equal(doc.title, "Illustrated Reading Worksheet");
  assert.equal(doc.illustration_count, 1);
});

test("tools/call extract_document_from_image short-circuits on Cloudflare 4006 quota and fails over to Gemini Vision", async () => {
  const authHeaders = {
    "CF-Access-Client-Id": TEST_ENV.CF_ACCESS_CLIENT_ID,
    "CF-Access-Client-Secret": TEST_ENV.CF_ACCESS_CLIENT_SECRET,
  };
  let workersAiCalls = 0;
  let capturedGeminiUrl = "";
  let capturedGeminiHeaders = null;
  let capturedGeminiBody = null;

  const originalFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    capturedGeminiUrl = String(url);
    capturedGeminiHeaders = init?.headers || {};
    capturedGeminiBody = JSON.parse(init?.body || "{}");
    return new Response(
      JSON.stringify({
        candidates: [
          {
            content: {
              parts: [
                {
                  text:
                    "# My Illustrated School Worksheet\n\n" +
                    "| Picture | Word |\n" +
                    "| --- | --- |\n" +
                    "| [[IMG: 200, 100, 380, 340 | red pen]] | Pen |",
                },
              ],
            },
          },
        ],
      }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  };

  try {
    const mockEnv = {
      ...TEST_ENV,
      GEMINI_API_KEY: "AIza-test-secret-key",
      AI: {
        async run() {
          workersAiCalls += 1;
          throw new Error(
            "4006: you have used up your daily free allocation of 10,000 neurons, please upgrade to Cloudflare's Workers Paid plan"
          );
        },
      },
    };

    const tinyPngDataUri =
      "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

    const res = await worker.fetch(
      makeMcpRequest(
        {
          jsonrpc: "2.0",
          id: "vision-4006-gemini",
          method: "tools/call",
          params: {
            name: "extract_document_from_image",
            arguments: {
              image_data_uri: tinyPngDataUri,
              filename: "worksheet2.png",
            },
          },
        },
        authHeaders
      ),
      mockEnv
    );
    assert.equal(res.status, 200);
    const body = await res.json();
    assert.equal(body.result.isError, false);
    assert.equal(workersAiCalls, 1, "Should short-circuit immediately on Cloudflare 4006 quota error");
    assert.ok(capturedGeminiUrl.includes("/models/gemini-3.8-flash:generateContent"));
    assert.equal(capturedGeminiHeaders["x-goog-api-key"], "AIza-test-secret-key");
    assert.equal(capturedGeminiBody.generationConfig.thinkingConfig.thinkingLevel, "minimal");
    assert.equal(capturedGeminiBody.contents[0].parts[1].inlineData.mimeType, "image/png");

    const doc = body.result.structuredContent;
    assert.equal(doc._source, "gemini_api");
    assert.equal(doc._model, "gemini-3.8-flash");
    assert.equal(doc.title, "My Illustrated School Worksheet");
    assert.equal(doc.illustration_count, 1);

    // Also verify AQ.* Google AI Studio keys call free-tier generativelanguage.googleapis.com and fall back on 429
    const calledGeminiUrls = [];
    globalThis.fetch = async (url) => {
      calledGeminiUrls.push(String(url));
      if (calledGeminiUrls.length === 1) {
        return new Response(
          JSON.stringify({ error: { code: 429, message: "Resource exhausted" } }),
          { status: 429, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          candidates: [
            {
              content: {
                parts: [
                  { text: "internal reasoning...", thought: true },
                  { text: "# Free Tier Worksheet\n\n1. Tick the box." },
                ],
              },
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    };
    const resAq = await worker.fetch(
      makeMcpRequest(
        {
          jsonrpc: "2.0",
          id: "vision-aq-free-tier",
          method: "tools/call",
          params: {
            name: "extract_document_from_image",
            arguments: { image_data_uri: tinyPngDataUri, filename: "aq.png" },
          },
        },
        authHeaders
      ),
      { ...mockEnv, GEMINI_API_KEY: "AQ.Ab8RN6-test-aistudio-key" }
    );
    assert.equal(resAq.status, 200);
    assert.ok(calledGeminiUrls[0].includes("generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"));
    assert.ok(calledGeminiUrls[1].includes("generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent"));
    const bodyAq = await resAq.json();
    assert.equal(bodyAq.result.structuredContent._source, "gemini_api");
    assert.equal(bodyAq.result.structuredContent._model, "gemini-3.5-flash");
    assert.equal(bodyAq.result.structuredContent.title, "Free Tier Worksheet");
  } finally {
    globalThis.fetch = originalFetch;
  }
});
