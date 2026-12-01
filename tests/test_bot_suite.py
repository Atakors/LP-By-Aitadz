"""
tests/test_bot_suite.py
=======================
Comprehensive pytest verification suite for the AITADZ Primary School English
Teacher Assistant Bot (3PS, 4PS, 5PS).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from docx import Document
import httpx
import pytest

import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import app as app_module  # noqa: E402
import bot as bot_module  # noqa: E402
import didactic_rules  # noqa: E402
import docx_builder  # noqa: E402
from mcp_client import CloudflareMCPClient, extract_json_payload  # noqa: E402


# ---------------------------------------------------------------------------
# 1. DIDACTIC RULES & COMPLIANCE TESTS
# ---------------------------------------------------------------------------


def test_curriculum_counts_and_level_timings():
    assert len(didactic_rules.get_sequences("3PS")) == 6
    assert len(didactic_rules.get_sequences("4PS")) == 5
    assert len(didactic_rules.get_sequences("5PS")) == 3

    assert len(didactic_rules.get_sessions("3PS")) == 4
    assert len(didactic_rules.get_sessions("4PS")) == 5
    assert len(didactic_rules.get_sessions("5PS")) == 9

    expected_minutes = {"3PS": 60, "4PS": 60, "5PS": 45}
    for grade, expected in expected_minutes.items():
        assert didactic_rules.get_grade_meta(grade)["session_duration_minutes"] == expected
        for bp in didactic_rules.get_sessions(grade):
            total = sum(stage["minutes"] for stage in bp["stages"])
            assert total == expected, (
                f"{grade} {bp['id']} summed to {total} mn instead of {expected} mn"
            )


def test_default_lesson_plan_headers_and_objective_formula():
    for grade, seq_id, sec_id, ses_id, expected_min in (
        ("3PS", "3ps-seq-1", "3ps-s1-1", "3ps-listen-repeat", 60),
        ("4PS", "4ps-seq-2", "4ps-s2-1", "4ps-read-write", 60),
        ("5PS", "5ps-seq-1", "5ps-s1-2", "5ps-learn-to-write", 45),
    ):
        plan = didactic_rules.build_default_lesson_plan(grade, seq_id, sec_id, ses_id, "Custom Topic")
        header = plan["header"]
        for req_key in (
            "class_profile",
            "level",
            "number_of_learners",
            "duration",
            "sequence",
            "section",
            "session",
            "domains",
            "target_competence",
            "session_objectives",
            "subsidiary_objectives",
            "phonics_focus",
            "core_values",
            "cross_curricular_competencies",
            "teaching_materials",
            "anticipated_problems",
            "solutions_plan_b",
        ):
            assert header.get(req_key), f"Missing header field {req_key} for {grade}"

        assert header["duration"] == f"{expected_min} mn"
        assert header["session_objectives"].startswith(
            "By the end of the session, learners will be able to"
        )
        assert sum(st["minutes"] for st in plan["stages"]) == expected_min


def test_red_flag_scrubber_removes_meta_terms_and_monetary_rewards():
    dirty_raw = {
        "header": {
            "session_objectives": "teach pupils to describe rooms",
            "teaching_materials": "Flashcards, toy money, coins, and tokens",
        },
        "stages": [
            {
                "minutes": 20,
                "stage": "Stage 1: Warm-up",
                "procedure": "Ask pupils to skim and scan for gist, make a prediction, and win cash, dollars, dinars, coins, and tokens!",
                "interaction": "T-Ls",
                "competency_materials": "Prize money chart",
            },
            {
                "minutes": 10,
                "stage": "Stage 2: Practice",
                "procedure": "Pair work with stickers.",
                "interaction": "Pair",
                "competency_materials": "Flashcards",
            },
        ],
        "gamification": {
            "title": "Classroom Cash & Coin Race",
            "rewards": ["Money", "Coins", "Tokens", "Gold Stars"],
            "description": "Students earn dollars and prize money for fast answers.",
        },
        "exit_ticket": "Share your prediction and gist before getting a coin.",
    }

    cleaned = didactic_rules.validate_and_normalize_lesson_plan(
        dirty_raw,
        grade="5PS",
        sequence_id="5ps-seq-2",
        section_id="5ps-s2-1",
        session_id="5ps-read-understand",
        topic="Town Amenities",
    )

    assert cleaned["header"]["session_objectives"].startswith(
        "By the end of the session, learners will be able to"
    )
    assert sum(st["minutes"] for st in cleaned["stages"]) == 45

    serialized = json.dumps(cleaned).lower()
    for banned_meta in ("skim", "scan", "gist", "prediction"):
        # Check stage procedures, exit_ticket, and whiteboard_layout
        proc_blob = " ".join(s["procedure"].lower() for s in cleaned["stages"])
        assert banned_meta not in proc_blob, f"Meta-term {banned_meta!r} leaked in procedure"
        assert banned_meta not in cleaned["exit_ticket"].lower()

    for banned_money in ("money", "cash", "coin", "token", "dollar", "dinar"):
        assert banned_money not in serialized, f"Monetary term {banned_money!r} leaked in plan"


# ---------------------------------------------------------------------------
# 2. CLOUDFLARE MCP PORTAL CLIENT TESTS
# ---------------------------------------------------------------------------


def test_mcp_client_sends_cf_access_headers_and_parses_response():
    import asyncio
    captured_headers = {}
    captured_payload = {}

    sample_model_json = {
        "header": {
            "session_objectives": "name school facilities and ask where they are.",
        },
        "stages": [
            {
                "minutes": 5,
                "stage": "Stage 1: Warm-up",
                "procedure": "Play a flashcard sound game with Team Points.",
                "interaction": "T-Ls",
                "competency_materials": "Oral Comp. | Flashcards",
            },
            {
                "minutes": 10,
                "stage": "Stage 2: Game Setup",
                "procedure": "Explain and demonstrate Board Race rules clearly.",
                "interaction": "T-Ls",
                "competency_materials": "Written Comp. | Board markers",
            },
            {
                "minutes": 25,
                "stage": "Stage 3: Structured Reading Game",
                "procedure": "All teams read school facility cards and win Gold Stars & Explorer Badges.",
                "interaction": "Group",
                "competency_materials": "Written Comp. | Star Chart",
            },
            {
                "minutes": 5,
                "stage": "Stage 4: Feedback (Exit Ticket)",
                "procedure": "Ticket to leave: decode one facility card.",
                "interaction": "Individual",
                "competency_materials": "Assessment | Stickers",
            },
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_headers, captured_payload
        captured_headers = dict(request.headers)
        captured_payload = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": captured_payload["id"],
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"```json\n{json.dumps(sample_model_json)}\n```",
                        }
                    ]
                },
            },
        )

    transport = httpx.MockTransport(handler)
    client = CloudflareMCPClient(
        portal_url="https://portal.aitadz.pro/mcp",
        cf_client_id="cf-id-123.access",
        cf_client_secret="cf-secret-xyz",
    )

    async def _run():
        async with httpx.AsyncClient(transport=transport) as mock_http:
            return await client.generate_lesson_plan(
                grade="4PS",
                sequence_id="4ps-seq-2",
                section_id="4ps-s2-1",
                session_id="4ps-read-enjoy",
                topic="School Library & Canteen",
                http_client=mock_http,
            )

    plan = asyncio.run(_run())

    assert captured_headers.get("cf-access-client-id") == "cf-id-123.access"
    assert captured_headers.get("cf-access-client-secret") == "cf-secret-xyz"
    assert captured_payload["method"] == "tools/call"
    assert captured_payload["params"]["arguments"]["grade"] == "4PS"
    assert captured_payload["params"]["arguments"]["duration_minutes"] == 60
    assert captured_payload["params"]["arguments"]["topic"] == "School Library & Canteen"

    assert plan["header"]["session_objectives"].startswith(
        "By the end of the session, learners will be able to"
    )
    assert plan["header"]["duration"] == "60 mn"
    assert sum(s["minutes"] for s in plan["stages"]) == 60
    assert "Board Race" in plan["stages"][1]["procedure"]


def test_mcp_client_offline_fallback():
    client = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    assert not client.is_configured()
    plan = client.generate_lesson_plan_sync(
        grade="3PS",
        sequence_id="3ps-seq-4",
        section_id="3ps-s4-1",
        session_id="3ps-read-write",
        topic="My Toys (Car & Kite)",
    )
    assert plan["meta"]["grade"] == "3PS"
    assert plan["header"]["duration"] == "60 mn"
    assert sum(s["minutes"] for s in plan["stages"]) == 60
    assert extract_json_payload('{"header": {"level": "3PS"}}') == {"header": {"level": "3PS"}}


# ---------------------------------------------------------------------------
# 3. BRANDED A4 DOCX BUILDER TESTS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "grade,seq_id,sec_id,ses_id",
    [
        ("3PS", "3ps-seq-1", "3ps-s1-1", "3ps-listen-repeat"),
        ("4PS", "4ps-seq-2", "4ps-s2-1", "4ps-read-enjoy"),
        ("5PS", "5ps-seq-3", "5ps-s3-1", "5ps-learn-to-write"),
    ],
)
def test_docx_a4_geometry_brand_palette_and_sections(tmp_path: Path, grade, seq_id, sec_id, ses_id):
    plan = didactic_rules.build_default_lesson_plan(grade, seq_id, sec_id, ses_id, f"{grade} Demo Topic")
    out_file = tmp_path / docx_builder.generate_clean_filename(grade, 1, "LessonPlan")
    saved_path = docx_builder.build_lesson_plan_docx(plan, output_path=str(out_file))

    assert os.path.exists(saved_path)
    doc = Document(saved_path)
    sec = doc.sections[0]

    # Strict A4 (210mm x 297mm) with 12.7mm (0.5 inch) margins
    assert abs(sec.page_width.mm - 210.0) < 0.2
    assert abs(sec.page_height.mm - 297.0) < 0.2
    assert abs(sec.top_margin.mm - 12.7) < 0.2
    assert abs(sec.bottom_margin.mm - 12.7) < 0.2
    assert abs(sec.left_margin.mm - 12.7) < 0.2
    assert abs(sec.right_margin.mm - 12.7) < 0.2

    # Check tables exist: Banner, Metadata, Procedure, Formative Assessment, Self-Reflection (5 official sections)
    assert len(doc.tables) == 5

    expected_minutes = 60 if grade in ("3PS", "4PS") else 45
    assert f"{expected_minutes} MINUTES" in doc.tables[0].rows[1].cells[1].text
    assert f"{expected_minutes} mn" in doc.tables[2].rows[-1].cells[0].text
    assert f"{expected_minutes} minutes" in doc.tables[2].rows[-1].cells[1].text

    proc_header_texts = [c.text.strip() for c in doc.tables[2].rows[0].cells]
    assert proc_header_texts == [
        "Time",
        "Stage",
        "Procedure / Teacher & Learner Tasks",
        "Interaction",
        "Competency / Materials",
    ]

    # No non-Guide Gamification or Whiteboard Layout Box in official DOCX
    full_docx_text = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(
        c.text for t in doc.tables for r in t.rows for c in r.cells
    )
    assert "Visual Whiteboard Layout Box" not in full_docx_text
    assert "Explorer Badges" not in full_docx_text
    assert "AITADZ Non-Monetary Classroom Star" not in full_docx_text
    assert "Teaching Materials (VAKT)" not in full_docx_text

    assert "Formative Check" in doc.tables[3].rows[0].cells[0].text

    sr_header_texts = [c.text.strip() for c in doc.tables[4].rows[0].cells]
    assert sr_header_texts == ["What worked", "What hindered", "Action plan"]

    # Footer verification
    footer_text = "".join(p.text for p in sec.footer.paragraphs)
    assert "Generated by AITADZ Teacher Assistant (aitadz.pro)" in footer_text
    footer_xml = sec.footer._element.xml
    assert "PAGE" in footer_xml
    assert "NUMPAGES" in footer_xml

    # Brand palette hex verification in document XML
    body_xml = doc.element.body.xml
    for hex_color in (
        docx_builder.HEX_DEEP_NAVY,
        docx_builder.HEX_PRIMARY_BLUE,
        docx_builder.HEX_SKY_BLUE,
        docx_builder.HEX_ACCENT_ORANGE,
        docx_builder.HEX_SOFT_GRAY,
    ):
        assert hex_color in body_xml, f"Missing brand hex color {hex_color}"


# ---------------------------------------------------------------------------
# 4. FLASK WEBHOOK, HEALTH CHECK & TELEGRAM WIZARD TESTS
# ---------------------------------------------------------------------------


def test_inline_keyboards_callback_data_under_64_bytes():
    for kb in [
        bot_module.build_grade_keyboard(),
        bot_module.build_templates_menu_keyboard(),
        bot_module.build_topic_keyboard(),
        bot_module.build_post_generation_keyboard(),
    ]:
        for row in kb.keyboard:
            for btn in row:
                assert len(btn.callback_data.encode("utf-8")) <= 64

    for grade in ("3PS", "4PS", "5PS"):
        for row in bot_module.build_sequence_keyboard(grade).keyboard:
            for btn in row:
                assert len(btn.callback_data.encode("utf-8")) <= 64
        for seq in didactic_rules.get_sequences(grade):
            for row in bot_module.build_section_keyboard(grade, seq["id"]).keyboard:
                for btn in row:
                    assert len(btn.callback_data.encode("utf-8")) <= 64
        for row in bot_module.build_session_keyboard(grade).keyboard:
            for btn in row:
                assert len(btn.callback_data.encode("utf-8")) <= 64


def test_flask_health_and_webhook_secret_validation():
    fake_bot = MagicMock()
    submitted = []

    class ImmediateExecutor:
        def submit(self, fn, *args, **kwargs):
            submitted.append((fn, args, kwargs))
            fn(*args, **kwargs)

    flask_app = app_module.create_app(
        bot_instance=fake_bot,
        webhook_secret="super-secret-token",
        executor=ImmediateExecutor(),
    )
    client = flask_app.test_client()

    # Health check
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok", "service": "aitadz-lesson-bot"}

    # Missing secret -> 403
    bad_res = client.post("/webhook", json={"update_id": 1})
    assert bad_res.status_code == 403

    # Wrong secret -> 403
    wrong_res = client.post(
        "/webhook",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
    )
    assert wrong_res.status_code == 403

    # Valid secret -> 200 and background dispatch
    valid_update = {
        "update_id": 1001,
        "message": {
            "message_id": 10,
            "date": 1700000000,
            "chat": {"id": 999, "type": "private"},
            "from": {"id": 999, "is_bot": False, "first_name": "Amine"},
            "text": "/start",
        },
    }
    ok_res = client.post(
        "/webhook",
        json=valid_update,
        headers={"X-Telegram-Bot-Api-Secret-Token": "super-secret-token"},
    )
    assert ok_res.status_code == 200
    assert ok_res.get_json() == {"ok": True}
    assert len(submitted) == 1
    fake_bot.process_new_updates.assert_called_once()


def test_generation_pipeline_sends_docx_and_cleans_up_temp_file():
    sent_payloads = {}

    fake_bot = MagicMock()

    def capture_send_document(chat_id, document, visible_file_name=None, **kwargs):
        data = document.read()
        sent_payloads["chat_id"] = chat_id
        sent_payloads["filename"] = visible_file_name
        sent_payloads["bytes"] = data
        sent_payloads["path"] = getattr(document, "name", None)
        sent_payloads["caption"] = kwargs.get("caption", "")

    fake_bot.send_document.side_effect = capture_send_document

    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    returned_filename = bot_module.run_generation_pipeline(
        bot_instance=fake_bot,
        chat_id=123456,
        status_message_id=42,
        grade="4PS",
        sequence_id="4ps-seq-2",
        section_id="4ps-s2-1",
        session_id="4ps-read-enjoy",
        topic="School Library",
        mcp_client=offline_mcp,
    )

    assert returned_filename is not None
    assert sent_payloads["chat_id"] == 123456
    assert sent_payloads["filename"].startswith("AITADZ_4PS_Seq2_")
    assert sent_payloads["filename"].endswith(".docx")
    assert sent_payloads["bytes"][:2] == b"PK"  # Valid .docx ZIP container
    assert "AITADZ" in sent_payloads["caption"]
    assert "60 mn" in sent_payloads["caption"]

    # Ensure temporary file and temp folder were immediately cleaned up
    assert sent_payloads["path"] is not None
    assert not os.path.exists(sent_payloads["path"])
    assert not os.path.exists(os.path.dirname(sent_payloads["path"]))
    fake_bot.delete_message.assert_called_once_with(123456, 42)


def test_bot_wizard_full_handler_flow(monkeypatch, tmp_path: Path):
    from database import Database

    sent_messages = []
    edited_messages = []
    sent_docs = []

    test_db = Database(db_path=str(tmp_path / "wizard.db"), default_credits=5)
    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    test_bot = bot_module.create_bot(
        token="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
        mcp_client_factory=lambda: offline_mcp,
        async_dispatch=False,
        db=test_db,
    )

    monkeypatch.setattr(
        test_bot,
        "send_message",
        lambda chat_id, text, **kwargs: (
            sent_messages.append((chat_id, text, kwargs)),
            SimpleNamespace(message_id=len(sent_messages)),
        )[1],
    )
    monkeypatch.setattr(
        test_bot,
        "edit_message_text",
        lambda text, chat_id, msg_id, **kwargs: edited_messages.append((chat_id, msg_id, text, kwargs)),
    )
    monkeypatch.setattr(
        test_bot,
        "answer_callback_query",
        lambda cb_id, text=None: True,
    )
    monkeypatch.setattr(
        test_bot,
        "delete_message",
        lambda chat_id, msg_id: True,
    )
    monkeypatch.setattr(
        test_bot,
        "send_document",
        lambda chat_id, document, visible_file_name=None, **kwargs: sent_docs.append(
            (chat_id, visible_file_name, document.read()[:2])
        ),
    )

    chat_id = 777001
    # Step 1: /start
    start_update = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "date": 1700000000,
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": chat_id, "is_bot": False, "first_name": "Teacher"},
                "text": "/start",
            },
        }
    )
    test_bot.process_new_updates([start_update])
    assert "Step 1" in sent_messages[-1][1]

    # Step 2: Select Grade -> Sequence -> Section -> Session
    for uid, cb_data in enumerate(
        ["grade:5PS", "seq:5ps-seq-1", "sec:5ps-s1-1", "ses:5ps-listen-interact"], start=2
    ):
        cb_update = bot_module.telebot.types.Update.de_json(
            {
                "update_id": uid,
                "callback_query": {
                    "id": f"cb-{uid}",
                    "from": {"id": chat_id, "is_bot": False, "first_name": "Teacher"},
                    "message": {
                        "message_id": 1,
                        "date": 1700000001,
                        "chat": {"id": chat_id, "type": "private"},
                        "text": "menu",
                    },
                    "chat_instance": "inst",
                    "data": cb_data,
                },
            }
        )
        test_bot.process_new_updates([cb_update])

    assert bot_module.get_session_state(chat_id)["awaiting_topic"] is True

    # Step 3 & 4: Enter Lesson Topic via text reply
    topic_update = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 6,
            "message": {
                "message_id": 2,
                "date": 1700000010,
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": chat_id, "is_bot": False, "first_name": "Teacher"},
                "text": "Jobs in Algeria: Doctor, Teacher & Farmer",
            },
        }
    )
    test_bot.process_new_updates([topic_update])

    assert any("Generating your Didactic-compliant DOCX" in msg[1] for msg in sent_messages)
    assert len(sent_docs) == 1
    assert sent_docs[0][0] == chat_id
    assert sent_docs[0][1].startswith("AITADZ_5PS_Seq1_")
    assert sent_docs[0][2] == b"PK"


def test_resilient_env_token_and_webhook_url_resolution(monkeypatch):
    # Malformed token in env should fall back cleanly without crashing create_bot()
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "bad-token-without-colon")
    safe_bot = bot_module.create_bot()
    assert safe_bot.token == bot_module._DUMMY_TOKEN

    # Quotes / spaces around valid token are stripped cleanly
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", '  "123456:ABCDEF_valid"  ')
    valid_bot = bot_module.create_bot()
    assert valid_bot.token == "123456:ABCDEF_valid"

    # Webhook base URL resolves from RENDER_EXTERNAL_URL and strips /webhook suffix
    monkeypatch.delenv("WEBHOOK_BASE_URL", raising=False)
    monkeypatch.delenv("WEBHOOK_URL", raising=False)
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://aitadz-lesson-bot.onrender.com/")
    assert app_module.resolve_webhook_base_url() == "https://aitadz-lesson-bot.onrender.com"

    monkeypatch.setenv("WEBHOOK_BASE_URL", '"https://custom.aitadz.pro/webhook/"')
    assert app_module.resolve_webhook_base_url() == "https://custom.aitadz.pro"


def test_database_credits_and_stats(tmp_path: Path):
    from database import Database

    db = Database(db_path=str(tmp_path / "stats.db"), default_credits=2)
    u1 = db.upsert_user(user_id=101, chat_id=101, username="teacher1", first_name="Nadia")
    assert u1["credits"] == 2

    ok, rem = db.consume_credit(101, 1)
    assert ok is True and rem == 1
    db.record_generation(101, "3PS", "3ps-seq-1", "3ps-s1-1", "3ps-listen-repeat", "Family")

    ok2, rem2 = db.consume_credit(101, 1)
    assert ok2 is True and rem2 == 0

    ok3, rem3 = db.consume_credit(101, 1)
    assert ok3 is False and rem3 == 0

    # Admin grant restores credits
    new_bal = db.add_credits(101, 5, reason="admin_grant", admin_id=999)
    assert new_bal == 5

    # Admin user bypasses deduction
    db.upsert_user(user_id=999, chat_id=999, username="sadek", first_name="Sadek", is_admin=True)
    ok_adm, _ = db.consume_credit(999, 1)
    assert ok_adm is True

    stats = db.get_stats()
    assert stats["total_users"] == 2
    assert stats["total_generations"] == 1
    assert stats["by_grade"]["3PS"] == 1
    assert "teacher1" in db.export_users_csv()
    db.close()


def test_admin_stats_and_credit_enforcement_in_bot(monkeypatch, tmp_path: Path):
    from database import Database

    monkeypatch.setenv("ADMIN_ID", "888888")
    test_db = Database(db_path=str(tmp_path / "bot_admin.db"), default_credits=1)
    sent_messages = []

    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    test_bot = bot_module.create_bot(
        token="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
        mcp_client_factory=lambda: offline_mcp,
        async_dispatch=False,
        db=test_db,
    )
    monkeypatch.setattr(
        test_bot,
        "send_message",
        lambda chat_id, text, **kwargs: (
            sent_messages.append((chat_id, text)),
            SimpleNamespace(message_id=len(sent_messages)),
        )[1],
    )

    # Non-admin tries /stats -> denied
    non_admin_stats = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 10,
            "message": {
                "message_id": 10,
                "date": 1700000000,
                "chat": {"id": 555, "type": "private"},
                "from": {"id": 555, "is_bot": False, "first_name": "Ali", "username": "ali"},
                "text": "/stats",
            },
        }
    )
    test_bot.process_new_updates([non_admin_stats])
    assert "Admin access only" in sent_messages[-1][1]

    # Admin runs /stats and /addcredits 555 4
    admin_stats = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 11,
            "message": {
                "message_id": 11,
                "date": 1700000001,
                "chat": {"id": 888888, "type": "private"},
                "from": {"id": 888888, "is_bot": False, "first_name": "Sadek"},
                "text": "/stats",
            },
        }
    )
    test_bot.process_new_updates([admin_stats])
    assert "AITADZ Bot Statistics" in sent_messages[-1][1]

    admin_give = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 12,
            "message": {
                "message_id": 12,
                "date": 1700000002,
                "chat": {"id": 888888, "type": "private"},
                "from": {"id": 888888, "is_bot": False, "first_name": "Sadek"},
                "text": "/addcredits 555 4",
            },
        }
    )
    test_bot.process_new_updates([admin_give])
    assert test_db.get_credits(555) == 5
    test_db.close()


def test_install_resources_stages_have_detailed_activities(tmp_path: Path):
    import re

    test_cases = [
        ("3PS", "3ps-seq-2", "3ps-s2-1", "3ps-listen-repeat", "School Bag & Pen"),
        ("3PS", "3ps-seq-4", "3ps-s4-1", "3ps-read-write", "My Toys"),
        ("4PS", "4ps-seq-2", "4ps-s2-1", "4ps-read-enjoy", "School Facilities"),
        ("4PS", "4ps-seq-4", "4ps-s4-2", "4ps-read-write", "Health Advice"),
        ("5PS", "5ps-seq-1", "5ps-s1-1", "5ps-read-understand", "Doctor & Teacher"),
        ("5PS", "5ps-seq-3", "5ps-s3-1", "5ps-learn-to-write", "Summer Holidays"),
    ]

    for grade, seq_id, sec_id, ses_id, topic in test_cases:
        sys_p, usr_p = didactic_rules.build_system_prompt(grade, seq_id, sec_id, ses_id, topic)
        assert "DIDACTIC-GUIDE-DRIVEN ACTIVITY DESIGN" in sys_p
        assert "DO NOT force a fixed number of activities" in sys_p
        assert "MATCH EACH STAGE'S DIDACTIC GUIDE ACTIVITY COUNT" in usr_p
        assert "Didactic Guide Activities:" in usr_p

        plan = didactic_rules.build_default_lesson_plan(grade, seq_id, sec_id, ses_id, topic)
        bp = didactic_rules.get_session_blueprint(grade, ses_id)
        for st, guide_st in zip(plan["stages"], bp["stages"]):
            proc = st["procedure"]
            min_a, max_a, _ = didactic_rules.get_didactic_stage_activity_spec(guide_st)
            act_matches = re.findall(r"(?im)^(?:[•\-]\s*)?Activity\s+\d+\b", proc)
            assert min_a <= len(act_matches) <= max_a, (
                f"{grade} {ses_id} {st['stage']} ({st['minutes']} mn): "
                f"expected {min_a}-{max_a} activities, got {len(act_matches)}"
            )
            assert len(proc.splitlines()) >= 2
            proc_lower = proc.lower()
            for banned_meta in ("skim", "scan", "gist", "prediction"):
                assert banned_meta not in proc_lower, f"Meta-term {banned_meta} leaked in {grade} {ses_id}"
            for banned_money in ("money", "cash", "coin", "token", "dollar", "dinar"):
                assert banned_money not in proc_lower, f"Monetary term {banned_money} leaked in {grade} {ses_id}"

        core_stages = [s for s in plan["stages"] if s["minutes"] >= 15]
        assert core_stages, f"No >=15mn core stages found for {grade} {ses_id}"
        for st in core_stages:
            assert "Activity 1" in st["procedure"]
            assert "Activity 2" in st["procedure"]

        out_path = tmp_path / f"{grade}_{ses_id}.docx"
        saved = docx_builder.build_lesson_plan_docx(plan, output_path=str(out_path))
        doc = Document(saved)
        assert len(doc.tables) == 5
        proc_cells = [row.cells[2].text for row in doc.tables[2].rows[1:-1]]
        assert any("Activity 1" in txt and "Activity 2" in txt for txt in proc_cells)


# ---------------------------------------------------------------------------
# 6. LESSON PLAN TEMPLATE SELECTOR & VISUAL PREVIEWS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "grade,seq_id,sec_id,ses_id,topic,expected_total,expected_banner",
    [
        ("3PS", "3ps-seq-1", "3ps-s1-1", "3ps-listen-repeat", "Family Greetings", 60, "PRIMARY SCHOOL LESSON PLAN — 3 PS"),
        ("4PS", "4ps-seq-2", "4ps-s2-1", "4ps-read-enjoy", "School Library", 60, "PRIMARY SCHOOL LESSON PLAN — 4 PS"),
        ("5PS", "5ps-seq-1", "5ps-s1-1", "5ps-listen-interact", "Jobs & Occupations", 45, "PRIMARY SCHOOL LESSON PLAN — 5 PS"),
    ],
)
def test_modern_executive_template_docx_structure_and_timings(
    tmp_path: Path,
    grade: str,
    seq_id: str,
    sec_id: str,
    ses_id: str,
    topic: str,
    expected_total: int,
    expected_banner: str,
):
    import re

    plan = didactic_rules.build_default_lesson_plan(grade, seq_id, sec_id, ses_id, topic)
    out_path = tmp_path / f"modern_{grade}_{ses_id}.docx"
    saved = docx_builder.build_lesson_plan_docx(plan, output_path=str(out_path), template_id="modern")
    assert Path(saved).exists()

    doc = Document(saved)
    sec = doc.sections[0]
    assert sec.page_width.mm == pytest.approx(210.0, abs=1.0)
    assert sec.page_height.mm == pytest.approx(297.0, abs=1.0)
    assert sec.top_margin.mm == pytest.approx(12.7, abs=0.6)
    assert sec.left_margin.mm == pytest.approx(12.7, abs=0.6)

    assert len(doc.tables) == 6
    all_text = "\n".join(p.text for p in doc.paragraphs)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                all_text += "\n" + cell.text

    assert expected_banner in all_text
    for heading in (
        "SESSION OBJECTIVES",
        "SUBSIDIARY OBJECTIVES",
        "ANTICIPATED PROBLEMS",
        "SOLUTIONS",
        "COMMUNICATION",
        "COLLABORATION",
        "CRITICAL THINKING",
        "CREATIVITY",
        "Presentation",
        "Practice",
        "Production",
        "Time / VARK",
        "What Worked Well?",
        "What Hindered? / Action Points",
    ):
        assert heading in all_text

    # Vertically merged "Installing resources" across Presentation, Practice, Production
    exec_tbl = doc.tables[4]
    assert len(exec_tbl.rows) == 6
    assert exec_tbl.rows[2].cells[0]._tc is exec_tbl.rows[3].cells[0]._tc
    assert exec_tbl.rows[3].cells[0]._tc is exec_tbl.rows[4].cells[0]._tc
    assert "Installing" in exec_tbl.rows[2].cells[0].text

    # Stage timing sum equals 60 mn (3PS/4PS) or 45 mn (5PS) and includes VARK letters
    total_mn = 0
    for row in exec_tbl.rows[1:]:
        tv_txt = row.cells[4].text
        m = re.search(r"(\d+)\s*mn", tv_txt)
        assert m, f"Missing duration in Time / VARK cell: {tv_txt!r}"
        total_mn += int(m.group(1))
        assert any(tag in tv_txt for tag in ("V", "A", "R", "K"))
    assert total_mn == expected_total

    # Dashed borders in Objectives divider and Reflection boxes
    assert 'w:val="dashed"' in doc.tables[2]._tbl.xml
    assert 'w:val="dashed"' in doc.tables[5]._tbl.xml

    # 3-part footer with PAGE / NUMPAGES fields
    footer_para = sec.footer.paragraphs[0]
    assert "Primary Education Standard Document" in footer_para.text
    assert "Lesson Plan Template" in footer_para.text
    footer_xml = sec.footer._element.xml
    assert "PAGE" in footer_xml and "NUMPAGES" in footer_xml


def test_template_previews_generate_valid_pngs():
    from PIL import Image
    import template_previews

    template_previews.ensure_preview_assets(force=True)
    assert set(template_previews.PREVIEW_PATHS.keys()) == {"classic", "modern", "both"}

    for kind in ("classic", "modern", "both"):
        p = Path(template_previews.get_preview_image_path(kind))
        assert p.exists()
        raw = p.read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        with Image.open(p) as im:
            w, h = im.size
            assert w >= (1200 if kind == "both" else 600)
            assert h >= 800


def test_database_template_preference_and_migration(tmp_path: Path):
    import sqlite3
    from database import Database

    # Legacy schema without preferred_template / template_id must migrate cleanly
    legacy_db_path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(legacy_db_path)
    conn.execute(
        """
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT '',
            last_name TEXT DEFAULT '',
            language_code TEXT DEFAULT '',
            credits INTEGER NOT NULL DEFAULT 5,
            total_generated INTEGER NOT NULL DEFAULT 0,
            is_admin INTEGER NOT NULL DEFAULT 0,
            is_banned INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            last_active_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            grade TEXT NOT NULL,
            sequence_id TEXT NOT NULL,
            section_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            credits_used INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()

    migrated = Database(db_path=legacy_db_path, default_credits=5)
    migrated.upsert_user(user_id=1001, chat_id=1001, first_name="Teacher")
    assert migrated.get_preferred_template(1001) == "classic"
    assert migrated.set_preferred_template(1001, "modern") == "modern"
    assert migrated.get_preferred_template(1001) == "modern"

    migrated.record_generation(
        user_id=1001,
        grade="5PS",
        sequence_id="5ps-seq-1",
        section_id="5ps-s1-1",
        session_id="5ps-listen-interact",
        topic="Jobs",
        credits_used=1,
        template_id="modern",
    )
    migrated.record_generation(
        user_id=1001,
        grade="3PS",
        sequence_id="3ps-seq-1",
        section_id="3ps-s1-1",
        session_id="3ps-listen-repeat",
        topic="Family",
        credits_used=1,
        template_id="classic",
    )
    stats = migrated.get_stats()
    assert stats["by_template"] == {"classic": 1, "modern": 1}
    migrated.close()


def test_bot_template_selector_preview_and_modern_generation(monkeypatch, tmp_path: Path):
    import io
    from database import Database

    bot_module._PREVIEW_FILE_IDS.clear()
    test_token = "999888:ABC-DEF1234ghIkl-zyx57W2v1u123ew99"
    test_db = Database(db_path=str(tmp_path / "tpl_bot.db"), default_credits=5)
    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    test_bot = bot_module.create_bot(
        token=test_token,
        mcp_client_factory=lambda: offline_mcp,
        async_dispatch=False,
        db=test_db,
    )

    sent_messages = []
    edited_messages = []
    sent_photos = []
    sent_docs = []

    monkeypatch.setattr(
        test_bot,
        "send_message",
        lambda chat_id, text, **kwargs: (
            sent_messages.append((chat_id, text, kwargs)),
            SimpleNamespace(message_id=len(sent_messages)),
        )[1],
    )
    monkeypatch.setattr(
        test_bot,
        "edit_message_text",
        lambda text, chat_id, msg_id, **kwargs: edited_messages.append((chat_id, msg_id, text, kwargs)),
    )
    monkeypatch.setattr(test_bot, "answer_callback_query", lambda cb_id, text=None: True)
    monkeypatch.setattr(test_bot, "delete_message", lambda chat_id, msg_id: True)

    def capture_photo(chat_id, photo, **kwargs):
        if isinstance(photo, str):
            sent_photos.append(("file_id", photo, kwargs))
        else:
            sent_photos.append(("bytes", photo.read()[:8], kwargs))
        return SimpleNamespace(
            message_id=200 + len(sent_photos),
            photo=[SimpleNamespace(file_id="cached-preview-both")],
        )

    monkeypatch.setattr(test_bot, "send_photo", capture_photo)
    monkeypatch.setattr(
        test_bot,
        "send_document",
        lambda chat_id, document, visible_file_name=None, **kwargs: sent_docs.append(
            (chat_id, visible_file_name, document.read(), kwargs.get("caption", ""))
        ),
    )

    chat_id = 888002
    # 1. /templates command opens template menu
    test_bot.process_new_updates([
        bot_module.telebot.types.Update.de_json(
            {
                "update_id": 100,
                "message": {
                    "message_id": 1,
                    "date": 1700000000,
                    "chat": {"id": chat_id, "type": "private"},
                    "from": {"id": chat_id, "is_bot": False, "first_name": "Nadia"},
                    "text": "/templates",
                },
            }
        )
    ])
    assert "Template Selector" in sent_messages[-1][1]

    # 2. Preview comparison sends PNG first, then reuses cached file_id
    def make_cb(uid_num: int, data: str):
        return bot_module.telebot.types.Update.de_json(
            {
                "update_id": uid_num,
                "callback_query": {
                    "id": f"cb-{uid_num}",
                    "from": {"id": chat_id, "is_bot": False, "first_name": "Nadia"},
                    "message": {
                        "message_id": 1,
                        "date": 1700000001,
                        "chat": {"id": chat_id, "type": "private"},
                        "text": "menu",
                    },
                    "chat_instance": "inst",
                    "data": data,
                },
            }
        )

    test_bot.process_new_updates([make_cb(101, "preview:both")])
    assert sent_photos[0][0] == "bytes"
    assert sent_photos[0][1] == b"\x89PNG\r\n\x1a\n"

    test_bot.process_new_updates([make_cb(102, "preview:both")])
    assert sent_photos[1][0] == "file_id"
    assert sent_photos[1][1] == "cached-preview-both"

    # 3. Select modern template and verify DB persistence across /start reset
    test_bot.process_new_updates([make_cb(103, "tpl:modern")])
    assert test_db.get_preferred_template(chat_id) == "modern"

    test_bot.process_new_updates([
        bot_module.telebot.types.Update.de_json(
            {
                "update_id": 104,
                "message": {
                    "message_id": 2,
                    "date": 1700000002,
                    "chat": {"id": chat_id, "type": "private"},
                    "from": {"id": chat_id, "is_bot": False, "first_name": "Nadia"},
                    "text": "/start",
                },
            }
        )
    ])
    assert "Executive Standard (4Cs &amp; VARK)" in sent_messages[-1][1]

    # 4. Run wizard to generate DOCX with the selected modern template
    for uid_num, cb in enumerate(
        ["grade:5PS", "seq:5ps-seq-1", "sec:5ps-s1-1", "ses:5ps-listen-interact", "topic:default"],
        start=105,
    ):
        test_bot.process_new_updates([make_cb(uid_num, cb)])

    assert len(sent_docs) == 1
    doc_bytes = sent_docs[0][2]
    caption = sent_docs[0][3]
    assert doc_bytes[:2] == b"PK"
    assert "Executive Standard (4Cs &amp; VARK)" in caption

    generated_doc = Document(io.BytesIO(doc_bytes))
    assert "PRIMARY SCHOOL LESSON PLAN — 5 PS" in generated_doc.tables[0].rows[0].cells[0].text
    assert test_db.get_stats()["by_template"]["modern"] == 1

    bot_module._PREVIEW_FILE_IDS.clear()
    test_db.close()


def test_webhook_registration_retries_on_502_bad_gateway():
    err_502 = bot_module.telebot.apihelper.ApiTelegramException(
        "setWebhook",
        SimpleNamespace(status_code=502, reason="Bad Gateway", text="Bad Gateway"),
        {"ok": False, "error_code": 502, "description": "Bad Gateway"},
    )
    fake_bot = MagicMock()
    fake_bot.set_webhook.side_effect = [err_502, err_502, True]

    ok = app_module.register_webhook_with_retry(
        bot_instance=fake_bot,
        base_url="https://aitadz-lesson-bot.onrender.com",
        secret="webhook-secret-xyz",
        initial_delay=0.0,
        retry_delays=(0.01, 0.01, 0.01),
        sleep_fn=lambda _: None,
    )
    assert ok is True
    assert fake_bot.set_webhook.call_count == 3

    err_401 = bot_module.telebot.apihelper.ApiTelegramException(
        "setWebhook",
        SimpleNamespace(status_code=401, reason="Unauthorized", text="Unauthorized"),
        {"ok": False, "error_code": 401, "description": "Unauthorized"},
    )
    fake_bot_401 = MagicMock()
    fake_bot_401.set_webhook.side_effect = err_401

    ok_401 = app_module.register_webhook_with_retry(
        bot_instance=fake_bot_401,
        base_url="https://aitadz-lesson-bot.onrender.com",
        secret="webhook-secret-xyz",
        initial_delay=0.0,
        retry_delays=(0.01, 0.01, 0.01),
        sleep_fn=lambda _: None,
    )
    assert ok_401 is False
    assert fake_bot_401.set_webhook.call_count == 1


def test_generation_pipeline_retries_send_document_on_502_and_preserves_bytes(monkeypatch):
    monkeypatch.setattr(bot_module.time, "sleep", lambda _: None)
    bot_module.RECENT_ERRORS.clear()

    err_502 = bot_module.telebot.apihelper.ApiTelegramException(
        "sendDocument",
        SimpleNamespace(status_code=502, reason="Bad Gateway", text="Bad Gateway"),
        {"ok": False, "error_code": 502, "description": "Bad Gateway"},
    )

    attempts = []
    fake_bot = MagicMock()

    def flaky_send_document(chat_id, document, visible_file_name=None, **kwargs):
        data = document.read()
        attempts.append((chat_id, visible_file_name, data))
        if len(attempts) < 3:
            raise err_502
        return SimpleNamespace(message_id=99)

    fake_bot.send_document.side_effect = flaky_send_document

    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    returned = bot_module.run_generation_pipeline(
        bot_instance=fake_bot,
        chat_id=123456,
        status_message_id=42,
        grade="4PS",
        sequence_id="4ps-seq-2",
        section_id="4ps-s2-1",
        session_id="4ps-read-enjoy",
        topic="School Library",
        mcp_client=offline_mcp,
    )
    assert returned is not None
    assert fake_bot.send_document.call_count == 3
    assert attempts[-1][2][:2] == b"PK"
    assert len(attempts[-1][2]) > 1000

    # When retries exhaust for an admin, sanitized Admin Diagnostic is reported
    fake_bot_fail = MagicMock()
    fake_bot_fail.send_document.side_effect = err_502
    res_fail = bot_module.run_generation_pipeline(
        bot_instance=fake_bot_fail,
        chat_id=123456,
        status_message_id=43,
        grade="4PS",
        sequence_id="4ps-seq-2",
        section_id="4ps-s2-1",
        session_id="4ps-read-enjoy",
        topic="School Library",
        mcp_client=offline_mcp,
        is_admin=True,
    )
    assert res_fail is None
    assert fake_bot_fail.edit_message_text.called
    diag_msg = fake_bot_fail.edit_message_text.call_args[0][0]
    assert "Admin Diagnostic (telegram_send_document)" in diag_msg
    assert "502" in diag_msg
    assert any("telegram_send_document" in entry for entry in bot_module.RECENT_ERRORS)
    bot_module.RECENT_ERRORS.clear()


def test_docx_builder_strips_xml_control_chars_and_normalizer_accepts_list_procedures(tmp_path: Path):
    raw_mcp_payload = {
        "header": {
            "session_objectives": "Learners will be able to name jobs\x00 in town.",
        },
        "stages": [
            {
                "stage": "Stage 1: Warm-up",
                "minutes": 5,
                "procedure": ["Activity 1 (Song):\x0b Sing job song.", {"task": "T points; Ls echo."}],
                "interaction": ["T-Ls"],
                "competency_materials": ["Flashcards\x1f"],
            },
            {
                "stage": "Stage 2: Install Resources",
                "minutes": 15,
                "procedure": [
                    "Activity 1 (Context): Present doctor & nurse.",
                    {"line": "Activity 2 (Drill): Choral & pair practice."},
                ],
                "interaction": "T-Ls / Pair",
                "competency_materials": "Realia\x0c",
            },
            {
                "stage": "Stage 3: Practice & Production",
                "minutes": 20,
                "procedure": "Activity 1 (Role-play): Pair Q&A.",
                "interaction": "Pair",
                "competency_materials": "Slate",
            },
            {
                "stage": "Stage 4: Exit Ticket",
                "minutes": 5,
                "procedure": "Activity 1 (Check): Ticket to Leave.",
                "interaction": "Individual",
                "competency_materials": "Stickers",
            },
        ],
        "exit_ticket": "Smile & say one job\x07",
        "whiteboard_layout": {
            "left_panel": "Jobs\x00 & Workplaces",
            "center_panel": "He is a doctor.\x0b",
            "right_panel": "Team A * * *\x1f",
        },
    }

    plan = didactic_rules.validate_and_normalize_lesson_plan(
        raw_mcp_payload,
        grade="5PS",
        sequence_id="5ps-seq-1",
        section_id="5ps-s1-1",
        session_id="5ps-listen-interact",
        topic="Jobs\x0c & Hobbies\x07",
    )
    assert "Activity 1 (Context)" in plan["stages"][1]["procedure"]
    assert "Activity 2 (Drill)" in plan["stages"][1]["procedure"]

    for tpl_id in ("classic", "modern"):
        out = tmp_path / f"ctrl_{tpl_id}.docx"
        saved = docx_builder.build_lesson_plan_docx(plan, output_path=str(out), template_id=tpl_id)
        doc = Document(saved)
        assert len(doc.tables) == (5 if tpl_id == "classic" else 6)


def test_normalizer_fixes_llm_5ps_read_discover_defects():
    llm_raw_output = {
        "header": {
            "level": "5PS",
            "class_profile": "5PS - Year 5 Primary (Key Stage 3)",
            "number_of_learners": "30",
            "domains": "English Language",
            "session_objectives": (
                "By the end of the session, learners will be able to identify and name different hobbies "
                "and family members' favourite hobbies, and ask and answer questions about favourite hobbies"
            ),
            "subsidiary_objectives": (
                "Learners will be able to use present simple sentences to talk about hobbies "
                "and use prepositions to describe when and where they do their hobbies"
            ),
            "core_values": "Respect, Responsibility, and Creativity",
            "cross_curricular_competencies": "Communication, Teamwork, and Problem-solving",
            "anticipated_problems": "Learners may struggle with pronunciation of /ŋ/ sound or using prepositions correctly",
        },
        "stages": [
            {
                "minutes": 5,
                "stage": "Warm-up (Warmer)",
                "procedure": (
                    "Activity 1 (Phonics Fun): T shows learners topical word cards.\n"
                    "Activity 2 (Word Building): Magnetic letters.\n"
                    "Activity 3 (Sound Scavenger Hunt): T hides word cards around the classroom."
                ),
                "interaction": "T-Ls",
                "competency_materials": "Phonics / Written Comp. | Topical word cards",
            },
            {
                "minutes": 10,
                "stage": "Presentation / Discovery (Install Resources)",
                "procedure": (
                    "Activity 1 (Text Review): T briefly reviews the 'I Read and Understand' text.\n"
                    "Activity 2 (Question Cards): T uses question cards (who/what/where/when) to help learners "
                    "notice word boundaries, word order, SV agreement, and punctuation.\n"
                    "Activity 3 (Reading Comprehension): Learners read the text again."
                ),
                "interaction": "T-Ls / Ls-T",
                "competency_materials": "Written Comprehension | Reading text, question cards",
            },
            {
                "minutes": 15,
                "stage": "Mechanical Practice — Controlled & Guided (Install Resources)",
                "procedure": (
                    "Activity 1 (Picture-Prompt Drilling): T shows learners pictures related to hobbies.\n"
                    "Activity 2 (Gap-Fill): Learners complete gap-fill sentences.\n"
                    "Activity 3 (Anagram Sentences): Learners unscramble sentences related to hobbies."
                ),
                "interaction": "Individual / Pair / Group",
                "competency_materials": "Written / Oral Practice | Anagram cards, gap-fill board",
            },
            {
                "minutes": 10,
                "stage": "Communicative Practice / Assessment (Assessment)",
                "procedure": (
                    "Activity 1 (Info-Gap): Learners complete info-gap tasks.\n"
                    "Activity 2 (Role-Play): Learners role-play conversations."
                ),
                "interaction": "Pair / Group",
                "competency_materials": "Oral / Written Practice | Info-gap cards, star chart",
            },
            {
                "minutes": 5,
                "stage": "Feedback / Exit Ticket (Assessment)",
                "procedure": "Activity 1 (Exit Ticket): Learners unscramble one short sentence on their slate.",
                "interaction": "Individual / T-Ls",
                "competency_materials": "Formative Assessment | Slates, Exit Ticket",
            },
        ],
        "whiteboard_layout": {
            "left_panel": "Date, Sequence/Section/Session, Visual Flashcards & Target Vocabulary",
            "center_panel": "Core Model Chunks / Text / Form / Phonics / Line Guides",
            "right_panel": "Classroom Star & Team Points Tracker + Learner Slate Practice",
        },
        "self_reflection": {
            "what_worked": "The phonics fun activity and the info-gap task were particularly effective.",
            "what_hindered": "Some learners struggled with the pronunciation of the /ŋ/ sound.",
            "action_plan": "Provide extra support and practice.",
        },
    }

    normalized = didactic_rules.validate_and_normalize_lesson_plan(
        llm_raw_output,
        grade="5PS",
        sequence_id="5ps-seq-1",
        section_id="5ps-s1-2",
        session_id="5ps-read-discover",
        topic="Hobbies",
    )

    # 1. Canonical Ministry header fields are pinned
    hdr = normalized["header"]
    assert hdr["level"] == "5PS - Year 5 Primary (Key Stage 3)"
    assert hdr["class_profile"] == "5PS Primary Class"
    assert hdr["number_of_learners"] == "[To be completed by teacher]"
    assert hdr["domains"] == "Written Comprehension / Oral Production"
    assert "Citizenship & Openness to the World" in hdr["core_values"]
    assert "Intellectual" in hdr["cross_curricular_competencies"]

    # 2. Explicit grammar metalanguage is scrubbed everywhere
    serialized_lower = json.dumps(normalized).lower()
    for grammar_term in ("present simple", "preposition", "prepositions", "sv agreement"):
        assert grammar_term not in serialized_lower, f"Leaked grammar term {grammar_term!r}"

    # 3. 5-minute Warmer no longer contains a classroom scavenger hunt
    assert "scavenger hunt" not in normalized["stages"][0]["procedure"].lower()

    # 4. Stages 2, 3, and 4 automatically include concrete Reading Text, Question Cards, Tasks & Answer Key
    st2_proc = normalized["stages"][1]["procedure"]
    assert "Reading Text:" in st2_proc
    assert "Question Cards:" in st2_proc
    assert "T:" in st2_proc

    st3_proc = normalized["stages"][2]["procedure"]
    assert "Task 1 (Gap-Fill):" in st3_proc
    assert "Task 2 (Anagrams):" in st3_proc
    assert "Answer Key:" in st3_proc

    st4_proc = normalized["stages"][3]["procedure"]
    assert "Model Form:" in st4_proc
    assert "T:" in st4_proc

    # 5. Whiteboard layout rejects echoed schema placeholders and contains concrete topic content
    wb = normalized["whiteboard_layout"]
    assert "Date, Sequence/Section/Session" not in wb["left_panel"]
    assert "Core Model Chunks / Text / Form" not in wb["center_panel"]
    assert "Hobbies" in wb["left_panel"]

    # 6. Self-reflection is pinned to teacher post-lesson placeholders
    sr = normalized["self_reflection"]
    assert sr["what_worked"] == "[To be completed by teacher after session]"
    assert sr["what_hindered"] == "[To be completed by teacher after session]"
    assert sr["action_plan"] == "[To be completed by teacher after session]"


def test_activity_count_adapts_automatically_per_didactic_guide():
    import re

    def count_acts(text: str) -> int:
        return len(re.findall(r"(?im)^(?:[•\-]\s*)?Activity\s+\d+\b", text))

    # 1. Deterministic 5PS I Read and Understand follows authentic Guide pacing (not fixed 3 everywhere)
    plan_ru = didactic_rules.build_default_lesson_plan(
        "5PS", "5ps-seq-1", "5ps-s1-2", "5ps-read-understand", "Hobbies"
    )
    ru_counts = [count_acts(s["procedure"]) for s in plan_ru["stages"]]
    assert ru_counts == [1, 1, 1, 3, 2, 1], f"Unexpected 5PS Read & Understand counts: {ru_counts}"

    # 2. Deterministic 5PS I Listen and Interact follows KS3 p. 32 single-task listening rule
    plan_li = didactic_rules.build_default_lesson_plan(
        "5PS", "5ps-seq-1", "5ps-s1-1", "5ps-listen-interact", "Jobs"
    )
    li_counts = [count_acts(s["procedure"]) for s in plan_li["stages"]]
    assert li_counts == [1, 1, 1, 1, 2, 1], f"Unexpected 5PS Listen & Interact counts: {li_counts}"

    # 3. If an LLM rigidly outputs 3 activities on EVERY stage, normalizer trims each stage to its Didactic Guide cap
    padded_llm = {
        "stages": [
            {
                "minutes": 5,
                "stage": "Stage 1: Warm-up (Warmer)",
                "procedure": "Activity 1 (Flashcards): Show cards.\nActivity 2 (Extra): Extra game.\nActivity 3 (Padded): Another game.",
            },
            {
                "minutes": 10,
                "stage": "Stage 2: Presentation / Discovery (Install Resources)",
                "procedure": "Activity 1 (Text): Review text.\nActivity 2 (Cards): Question cards.\nActivity 3 (Padded): Extra drill.",
            },
            {
                "minutes": 15,
                "stage": "Stage 3: Mechanical Practice — Controlled & Guided (Install Resources)",
                "procedure": "Activity 1 (Controlled): Picture drill.\nActivity 2 (Guided): Gap-fill & anagrams.\nActivity 3 (Padded): Extra worksheet.",
            },
            {
                "minutes": 10,
                "stage": "Stage 4: Communicative Practice / Assessment (Assessment)",
                "procedure": "Activity 1 (Info-Gap): Pair Q&A.\nActivity 2 (Feedback): Recasts.\nActivity 3 (Padded): Extra quiz.",
            },
            {
                "minutes": 5,
                "stage": "Stage 5: Feedback / Exit Ticket (Assessment)",
                "procedure": "Activity 1 (Ticket): Slate sentence.\nActivity 2 (Self-Assess): Extra.\nActivity 3 (T Feedback): Extra.",
            },
        ]
    }
    normalized = didactic_rules.validate_and_normalize_lesson_plan(
        padded_llm,
        grade="5PS",
        sequence_id="5ps-seq-1",
        section_id="5ps-s1-2",
        session_id="5ps-read-discover",
        topic="Hobbies",
    )
    norm_counts = [count_acts(s["procedure"]) for s in normalized["stages"]]
    assert norm_counts == [1, 2, 2, 2, 1], f"Expected Didactic Guide trimmed counts [1, 2, 2, 2, 1], got {norm_counts}"


def test_normalizer_rejects_old_worker_stubs_and_enforces_3ps_session1_oral_only():
    old_worker_stub = {
        "header": {
            "target_competence": "Comprehend and interact using simple language related to School Subjects.",
            "session_objectives": "By the end of the session, learners will be able to identify and use key language related to School Subjects.",
            "subsidiary_objectives": "Practice target phonics (/ʌ/ spelt 'u' (under, number, Sunday); Print UPPERCASE: B, H, K, M (capitalize days)) and handwriting mechanics implicitly.",
            "teaching_materials": "Flashcards (School Subjects), realia, audio/song, whiteboard, slates, Gold Stars & Explorer Badges",
            "anticipated_problems": "Shyness during oral turns or L1 interference.",
            "solutions_plan_b": "Use choral drilling, visual prompts, and Think-Pair-Share.",
        },
        "stages": [
            {
                "minutes": 15,
                "stage": "Stage 1: I Sing and Have Fun (Warmer)",
                "procedure": 'Guide learners through Stage 1: I Sing and Have Fun (Warmer) focused on "School Subjects" using visuals, modelling, and Team Points / Gold Stars.',
                "interaction": "T-Ls / Whole class",
                "competency_materials": "Flashcards, realia, whiteboard, slates",
            },
            {
                "minutes": 20,
                "stage": "Stage 2: I Listen and Repeat — Listening & Visuals (Install Resources)",
                "procedure": 'Guide learners through Stage 2: I Listen and Repeat — Listening & Visuals (Install Resources) focused on "School Subjects" using visuals, modelling, and Team Points / Gold Stars.',
                "interaction": "T-Ls / Ls-T",
                "competency_materials": "Flashcards, realia, whiteboard, slates",
            },
            {
                "minutes": 20,
                "stage": "Stage 3: Drilling & Phonemic Awareness (Install Resources)",
                "procedure": 'Guide learners through Stage 3: Drilling & Phonemic Awareness (Install Resources) focused on "School Subjects" using visuals, modelling, and Team Points / Gold Stars.',
                "interaction": "Whole class / Individual",
                "competency_materials": "Flashcards, realia, whiteboard, slates",
            },
            {
                "minutes": 5,
                "stage": "Stage 4: Feedback / Exit Ticket (Assessment)",
                "procedure": 'Guide learners through Stage 4: Feedback / Exit Ticket (Assessment) focused on "School Subjects" using visuals, modelling, and Team Points / Gold Stars.',
                "interaction": "Individual / T-Ls",
                "competency_materials": "Flashcards, realia, whiteboard, slates",
            },
        ],
        "whiteboard_layout": {
            "left_panel": "Date: [Day, Date]\nSequence 2: School\nSection 2: School Subjects\nTopic: School Subjects",
            "center_panel": "Session: Session 1: I Sing & Have Fun / I Listen & Repeat\nPhonics: /ʌ/ spelt 'u' (under, number, Sunday); Print UPPERCASE: B, H, K, M (capitalize days)",
            "right_panel": "Classroom Star Board:\nTeam A ★ ★ ★ | Team B ★ ★ ★\nLearner Slate Practice Zone",
        },
    }

    plan = didactic_rules.validate_and_normalize_lesson_plan(
        old_worker_stub,
        grade="3PS",
        sequence_id="3ps-seq-2",
        section_id="3ps-s2-2",
        session_id="3ps-listen-repeat",
        topic="School Subjects",
    )

    # 1. Zero old-Worker stub sentences survive
    all_procs = "\n".join(s["procedure"] for s in plan["stages"])
    assert "Guide learners through" not in all_procs
    assert "Look, School Subjects!" not in all_procs
    assert "Show me School Subjects!" not in all_procs

    # 2. Concrete natural vocabulary & timetable dialogue (Arabic, English, maths, Sunday)
    assert "Arabic" in plan["stages"][1]["procedure"]
    assert "English" in plan["stages"][1]["procedure"]
    assert "Echo Pronunciation Practice" in plan["stages"][2]["procedure"]

    # 3. 3PS Session 1 strictly enforces ORAL ONLY & Guide fidelity (no Print UPPERCASE, no spelt 'u', no decoding/writing, no Star Quest)
    hdr = plan["header"]
    assert "Print UPPERCASE" not in hdr["subsidiary_objectives"]
    assert "Print UPPERCASE" not in hdr["phonics_focus"]
    assert "spelt 'u'" not in hdr["phonics_focus"]
    assert "decoding/writing" not in hdr["cross_curricular_competencies"].lower()
    assert "readings/writings" not in hdr["cross_curricular_competencies"].lower()
    assert hdr["core_values"].startswith("Citizenship & Openness to the World:")
    assert "handwriting mechanics" not in hdr["subsidiary_objectives"].lower()
    assert "Explorer Badge" not in hdr["teaching_materials"]
    assert "NO written text" in hdr["teaching_materials"]
    assert "NO written text" in plan["stages"][1]["competency_materials"]
    assert "Print UPPERCASE" not in plan["whiteboard_layout"]["center_panel"]
    assert "NO written words" in plan["whiteboard_layout"]["center_panel"]
    assert "Learner Slate Practice Zone" not in plan["whiteboard_layout"]["right_panel"]


def test_json_repair_parses_unescaped_newlines_and_preserves_rich_ai_stages():
    # 1. JSON with raw unescaped newlines inside quoted "procedure" string parses cleanly
    raw_with_newlines = (
        '{\n'
        '  "header": {"session_objectives": "name school subjects and days of the week."},\n'
        '  "stages": [\n'
        '    {"minutes": 20, "stage": "Stage 2: I Listen and Repeat", "procedure": "Activity 1 (Dialogue):\n'
        'Amine: \\"When do we have Arabic?\\"\n'
        'Lina: \\"On Sunday!\\"", "interaction": "T-Ls"},\n'
        '  ]\n'
        '}'
    )
    parsed = extract_json_payload(raw_with_newlines)
    assert parsed is not None
    assert "When do we have Arabic?" in parsed["stages"][0]["procedure"]

    # 2. Rich AI stage content is NOT polluted with duplicate fallback Listening Script
    rich_ai_stage = (
        'Activity 1 (Timetable Dialogue — 2 Passes with Puppets): Hold up Amine & Lina puppets.\n'
        'Amine: "Hi Lina! When do we have Arabic?" | Lina: "On Sunday! And English is on Monday!"\n'
        'Activity 2 (Oral Check): T: "When is English?" | Ls: "On Monday!"\n'
        '1) Card (Arabic + Sunday) -> "On Sunday!"'
    )
    normalized = didactic_rules.validate_and_normalize_lesson_plan(
        {
            "stages": [
                {"minutes": 15, "stage": "Stage 1: I Sing and Have Fun (Warmer)", "procedure": rich_ai_stage},
                {"minutes": 20, "stage": "Stage 2: I Listen and Repeat — Listening & Visuals (Install Resources)", "procedure": rich_ai_stage},
                {"minutes": 20, "stage": "Stage 3: Drilling & Phonemic Awareness (Install Resources)", "procedure": rich_ai_stage},
                {"minutes": 5, "stage": "Stage 4: Feedback / Exit Ticket (Assessment)", "procedure": 'Activity 1 (Ticket): T: "When do we have Arabic?" | Ls: "On Sunday!"'},
            ]
        },
        grade="3PS",
        sequence_id="3ps-seq-2",
        section_id="3ps-s2-2",
        session_id="3ps-listen-repeat",
        topic="School Subjects",
    )
    st2_proc = normalized["stages"][1]["procedure"]
    assert "Hi Lina! When do we have Arabic?" in st2_proc
    assert st2_proc.count("When do we have Arabic?") == 1  # No duplicate fallback dialogue appended!

    # 3. Prompt contains explicit Anti-Paraphrase rule & Session Objective alignment
    sys_p, usr_p = didactic_rules.build_system_prompt(
        "3PS", "3ps-seq-2", "3ps-s2-2", "3ps-listen-repeat", "School Subjects"
    )
    assert "STRICT ANTI-PARAPHRASE RULE" in sys_p
    assert "QUALITY CONTRAST EXAMPLE" in sys_p
    assert "Session Objective (EVERY stage must build directly toward this):" in usr_p
    assert "STRICTLY ORAL session" in usr_p


def test_all_152_curriculum_combinations_meet_didactic_quality_standards():
    """Verify every Year (3PS/4PS/5PS) x Sequence x Section x Session combination (152 total)."""
    import re

    forbidden_meta = ("skimming", "scanning", "gist", "prediction", "present simple", "sv agreement")
    forbidden_money = ("prize money", "dollar", "dinar", "banknote", "crypto")
    total_checked = 0

    for grade_key, tree in didactic_rules.CURRICULUM_TREE.items():
        grade = grade_key.upper()
        expected_mins = 45 if grade == "5PS" else 60
        blueprints = didactic_rules.SESSION_BLUEPRINTS[grade]

        for seq in tree["sequences"]:
            for sec in seq["sections"]:
                for bp in blueprints:
                    total_checked += 1
                    sess_id = bp["id"]
                    plan = didactic_rules.build_default_lesson_plan(
                        grade, seq["id"], sec["id"], sess_id
                    )
                    hdr = plan["header"]
                    stages = plan["stages"]
                    wb = plan["whiteboard_layout"]

                    # 1. Exact timing & clean session objective (no '.; ' glitch)
                    assert sum(s["minutes"] for s in stages) == expected_mins
                    assert hdr["session_objectives"].startswith(
                        "By the end of the session, learners will be able to "
                    )
                    assert ".; " not in hdr["session_objectives"]

                    # 2. Clean vocabulary extraction (no broken parentheses or raw slash bundles)
                    vocab_items = didactic_rules._extract_vocab_items(sec, sec["title"])
                    assert vocab_items
                    for item in vocab_items:
                        assert "(-" not in item, f"Broken paren vocab in {sec['id']}: {item}"
                        assert "/" not in item, f"Slash-packed vocab in {sec['id']}: {item}"

                    # 3. Session-specific didactic constraints & strict Guide fidelity
                    is_oral_only = sess_id.endswith("listen-repeat") or sess_id.endswith("play-roles")
                    assert "Explorer Badge" not in hdr["teaching_materials"]
                    assert hdr["core_values"].startswith("Citizenship & Openness to the World:")
                    if is_oral_only:
                        assert "handwriting" not in hdr["subsidiary_objectives"].lower()
                        assert "Print UPPERCASE" not in hdr["phonics_focus"]
                        assert "spelt '" not in hdr["phonics_focus"]
                        assert "decoding/writing" not in hdr["cross_curricular_competencies"].lower()
                        assert "Learner Slate Zone" not in wb["right_panel"]
                        assert "NO written" in wb["center_panel"]
                    if sess_id == "3ps-read-discover":
                        assert "Print UPPERCASE" not in hdr["phonics_focus"]
                        assert "print/script mechanics" not in hdr["subsidiary_objectives"].lower()

                    # 4. Every stage matches Didactic Guide activity budget, has T:/Ls:, no meta/money/backticks
                    assert len(stages) == len(bp["stages"])
                    for st, bp_st in zip(stages, bp["stages"]):
                        proc = st["procedure"]
                        proc_low = proc.lower()
                        min_a, max_a, _ = didactic_rules.get_didactic_stage_activity_spec(bp_st)
                        acts = len(re.findall(r"(?m)^(?:[•\-]\s*)?Activity\s+\d+\b", proc))
                        assert min_a <= acts <= max_a, (
                            f"{grade}/{sec['id']}/{sess_id} {st['stage']}: {acts} acts, expected {min_a}-{max_a}"
                        )
                        assert ("t:" in proc_low and "ls:" in proc_low), (
                            f"{grade}/{sec['id']}/{sess_id} {st['stage']} missing T:/Ls: dialogue"
                        )
                        assert "`T:`" not in proc and "`Ls:`" not in proc
                        assert "Activity 1 (Guided Presentation" not in proc
                        for bad in forbidden_meta:
                            assert bad not in proc_low, f"Meta term '{bad}' in {sess_id}"
                        for bad in forbidden_money:
                            assert bad not in proc_low, f"Monetary term '{bad}' in {sess_id}"

                    # 5. Distinct evaluation stages for 5PS I Get Ready & I Check My Progress
                    if sess_id == "5ps-get-ready":
                        assert "Listening Script:" in stages[1]["procedure"]
                        assert "Reading Text:" not in stages[1]["procedure"]
                        assert "Reading Text:" in stages[2]["procedure"]
                        assert "Listening Script:" not in stages[2]["procedure"]
                        assert "Model Form:" in stages[3]["procedure"]
                    if sess_id == "5ps-check-progress":
                        assert "Listening Script:" in stages[0]["procedure"]
                        assert "Reading Text:" in stages[1]["procedure"]
                        assert "Model Form:" in stages[2]["procedure"]
                        assert "Pause Rubric:" in stages[3]["procedure"]

    assert total_checked == 152


def test_official_session_objectives_catalog_and_gemma4_prompt_injection():
    """Verify all 152 official per-session objectives are distinct, clean, and locked into Gemma 4 prompts."""
    banned_meta = ("skimming", "scanning", "gist", "prediction", "present simple", "sv agreement")
    checked = 0

    for grade_key, tree in didactic_rules.CURRICULUM_TREE.items():
        grade = grade_key.upper()
        blueprints = didactic_rules.SESSION_BLUEPRINTS[grade]
        for seq in tree["sequences"]:
            for sec in seq["sections"]:
                sec_objectives = set()
                for bp in blueprints:
                    checked += 1
                    obj = didactic_rules.get_official_session_objective(sec["id"], bp["id"])
                    assert obj, f"Missing official objective for ({sec['id']}, {bp['id']})"
                    assert obj.startswith("By the end of the session, learners will be able to ")
                    low = obj.lower()
                    for bad in banned_meta:
                        assert bad not in low, f"Banned meta term '{bad}' in ({sec['id']}, {bp['id']}): {obj}"
                    sec_objectives.add(obj)

                # Every session within a section must have its own distinct objective
                assert len(sec_objectives) == len(blueprints), (
                    f"Duplicate session objectives inside section {sec['id']}"
                )

    assert checked == 152

    # Spot-check exact Didactic Guide fidelity across all 3 years
    assert "i, j, l, t, u" in didactic_rules.get_official_session_objective("3ps-s1-1", "3ps-read-write")
    assert "/ʌ/ spelt 'u'" in didactic_rules.get_official_session_objective("3ps-s2-2", "3ps-read-discover")
    assert "about 35 words" in didactic_rules.get_official_session_objective("4ps-s4-2", "4ps-read-discover")
    assert "/θ/" in didactic_rules.get_official_session_objective("4ps-s4-2", "4ps-read-discover")
    assert "connected (cursive) handwriting" in didactic_rules.get_official_session_objective("4ps-s2-1", "4ps-read-write")
    assert "/j/ vs. /w/" in didactic_rules.get_official_session_objective("5ps-s2-1", "5ps-read-understand")
    assert "about 20 words" in didactic_rules.get_official_session_objective("5ps-s3-2", "5ps-write")

    # Verify Gemma 4 Master Prompt embeds locked objective + Iron Laws + clean JSON schema (no gamification/whiteboard bloat)
    sys_p, usr_p = didactic_rules.build_system_prompt(
        "5PS", "5ps-seq-2", "5ps-s2-1", "5ps-read-understand", "Town Amenities"
    )
    assert "OBJECTIVE-FIRST BACKWARD DESIGN" in sys_p
    assert "YEAR 5 (5PS — KS3 2024) IRON LAWS" in sys_p
    assert '"whiteboard_layout":' not in sys_p
    assert '"gamification":' not in sys_p
    expected_obj = didactic_rules.get_official_session_objective("5ps-s2-1", "5ps-read-understand")
    assert expected_obj in usr_p

    # Verify MCP client forwards locked session_objective & target_competence in didactic_schema
    client = CloudflareMCPClient(portal_url="https://example.workers.dev/mcp")
    mcp_args = client._build_mcp_arguments("5PS", "5ps-seq-2", "5ps-s2-1", "5ps-read-understand", "Town Amenities")
    assert mcp_args["didactic_schema"]["session_objective"] == expected_obj
    assert mcp_args["didactic_schema"]["target_competence"] == didactic_rules.get_official_target_competence(
        "5PS", "5ps-read-understand"
    )

    # Verify all 3 guardrails (RP phonetic accuracy, level-appropriate language, pinned Target Competence) across ALL levels
    for lvl, seq_id, sec_id, ses_id, expected_tc_snippet in (
        ("3PS", "3ps-seq-2", "3ps-s2-2", "3ps-listen-repeat", "Comprehend oral messages and identify the meaning of words"),
        ("3PS", "3ps-seq-1", "3ps-s1-1", "3ps-read-write", "Write letters, words and simple sentences"),
        ("4PS", "4ps-seq-2", "4ps-s2-1", "4ps-read-write", "Produce words using correct handwriting to fill in a form"),
        ("4PS", "4ps-seq-4", "4ps-s4-2", "4ps-play-roles", "Interact orally in communicative situations"),
        ("5PS", "5ps-seq-1", "5ps-s1-1", "5ps-get-ready", "Interpret oral messages and interact orally"),
        ("5PS", "5ps-seq-3", "5ps-s3-2", "5ps-write", "Transfer notes into a message of about 20 words"),
    ):
        sp, up = didactic_rules.build_system_prompt(lvl, seq_id, sec_id, ses_id, "")
        assert "BRITISH ENGLISH (RP) PHONETIC ACCURACY RULE" in sp
        assert "GRADE- & SECTION-APPROPRIATE LANGUAGE RULE" in sp
        assert "Official Target Competence (LOCKED" in up
        assert expected_tc_snippet in up

        # Even if LLM tries to paraphrase target_competence, normalizer pins official Ministry wording
        norm = didactic_rules.validate_and_normalize_lesson_plan(
            {"header": {"target_competence": "Paraphrased informal competence"}},
            grade=lvl,
            sequence_id=seq_id,
            section_id=sec_id,
            session_id=ses_id,
        )
        assert expected_tc_snippet in norm["header"]["target_competence"]
        assert "Paraphrased informal competence" not in norm["header"]["target_competence"]


def test_5ps_get_ready_and_check_my_progress_share_exact_ks3_sequence_tasks():
    """Verify 5PS 'I Get Ready' and 'I Check My Progress' share the EXACT same KS3 pp. 73-79 sequence pack."""
    seq_pairs = (
        ("5ps-seq-1", "5ps-s1-1", "5ps-s1-2", "Djaouad", "Uncle Sofiane", "Sophia"),
        ("5ps-seq-2", "5ps-s2-1", "5ps-s2-2", "Akram", "Mohamed", "Toy shop"),
        ("5ps-seq-3", "5ps-s3-1", "5ps-s3-2", "Oran", "Djurdjura Mountains", "Fly my kite"),
    )
    for seq_id, sec1_id, sec2_id, listen_key, read_key, write_key in seq_pairs:
        pack = didactic_rules.get_official_5ps_sequence_eval_pack(seq_id)
        assert pack is not None

        get_ready = didactic_rules.build_default_lesson_plan("5PS", seq_id, sec1_id, "5ps-get-ready")
        check_prog = didactic_rules.build_default_lesson_plan("5PS", seq_id, sec2_id, "5ps-check-progress")

        # Exact same official KS3 script, reading text, and writing form in BOTH sessions
        gr_all = "\n".join(s["procedure"] for s in get_ready["stages"])
        cp_all = "\n".join(s["procedure"] for s in check_prog["stages"])
        for exact_piece in (
            pack["listening_script"],
            pack["listening_task1"],
            pack["listening_task2"],
            pack["reading_text"],
            pack["reading_task1"],
            pack["reading_task2"],
            pack["writing_form"],
            pack["writing_prompt"],
            listen_key,
            read_key,
            write_key,
        ):
            assert exact_piece in gr_all, f"Missing {exact_piece!r} in {seq_id} I Get Ready"
            assert exact_piece in cp_all, f"Missing {exact_piece!r} in {seq_id} I Check My Progress"

        # Prompts for BOTH sessions lock the exact same KS3 pack verbatim
        _, gr_usr = didactic_rules.build_system_prompt("5PS", seq_id, sec1_id, "5ps-get-ready", "")
        _, cp_usr = didactic_rules.build_system_prompt("5PS", seq_id, sec2_id, "5ps-check-progress", "")
        assert "MANDATORY MATCHED KS3 SEQUENCE EVALUATION PACK" in gr_usr
        assert "MANDATORY MATCHED KS3 SEQUENCE EVALUATION PACK" in cp_usr
        assert pack["listening_script"] in gr_usr and pack["listening_script"] in cp_usr
        assert pack["reading_text"] in gr_usr and pack["reading_text"] in cp_usr
        assert pack["writing_form"] in gr_usr and pack["writing_form"] in cp_usr
        assert "NEVER write the Model Expected Message on the board" in gr_usr
        assert "NEVER choral unison with the teacher" in cp_usr

        # Section-aware 5PS Telegram keyboard: Sec 1 has I Get Ready (no I Check My Progress); Sec 2 vice versa
        kb_s1 = [b.callback_data for row in bot_module.build_session_keyboard("5PS", sec1_id).keyboard for b in row]
        kb_s2 = [b.callback_data for row in bot_module.build_session_keyboard("5PS", sec2_id).keyboard for b in row]
        assert "ses:5ps-get-ready" in kb_s1 and "ses:5ps-check-progress" not in kb_s1
        assert "ses:5ps-check-progress" in kb_s2 and "ses:5ps-get-ready" not in kb_s2

        # If an LLM drifts and invents a different dialogue/text, normalizer restores the exact KS3 tasks
        drifting_llm = {
            "stages": [
                {"minutes": 12, "stage": "Stage 1", "procedure": 'Activity 1: Random invented dialogue. T: "Hi!" | Ls: "Hi!"'},
                {"minutes": 13, "stage": "Stage 2", "procedure": 'Activity 1: Random invented text. T: "Read!" | Ls: "Ok!"'},
                {"minutes": 13, "stage": "Stage 3", "procedure": 'Activity 1: Random invented form. T: "Write!" | Ls: "Ok!"'},
                {"minutes": 7, "stage": "Stage 4", "procedure": 'Activity 1: Wrap up. T: "Done!" | Ls: "Done!"'},
            ]
        }
        enforced = didactic_rules.validate_and_normalize_lesson_plan(
            drifting_llm, "5PS", seq_id, sec2_id, "5ps-check-progress"
        )
        enforced_all = "\n".join(s["procedure"] for s in enforced["stages"])
        assert pack["listening_script"] in enforced_all
        assert pack["reading_text"] in enforced_all
        assert pack["writing_form"] in enforced_all


def test_png_to_docx_converter_end_to_end_vision_and_fallback(monkeypatch, tmp_path: Path):
    """Verify illustrated worksheet PNG -> Markdown + Pillow cropped illustrations -> editable A4 DOCX, and zero silent image-paste."""
    import asyncio
    import io
    from PIL import Image, ImageDraw
    from database import Database
    from mcp_client import prepare_image_data_uri

    # 1. Create a realistic multi-illustrated PNG (400x500) with 3 distinct graphic regions
    img = Image.new("RGB", (400, 500), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    # Region A: [120, 60, 280, 420] -> x: 24..168, y: 60..140
    draw.ellipse((35, 70, 155, 130), fill=(220, 50, 50), outline=(80, 0, 0))
    # Region B: [120, 560, 280, 920] -> x: 224..368, y: 60..140
    draw.rectangle((235, 70, 355, 130), fill=(40, 170, 90), outline=(0, 80, 20))
    # Region C: [550, 100, 750, 450] -> x: 40..180, y: 275..375
    draw.rectangle((55, 290, 165, 360), fill=(40, 100, 210), outline=(10, 30, 120))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    data_uri = prepare_image_data_uri(png_bytes, filename="illustrated_worksheet.png")
    assert data_uri.startswith("data:image/png;base64,")

    # 2. Verify CloudflareMCPClient.extract_document_from_image sends CF headers & parses Markdown + [[IMG:...]]
    captured_payload = {}
    sample_markdown = (
        "# 3PS English Illustrated Worksheet\n\n"
        "> **Word Bank:** apple - pear - blue bag\n\n"
        "## Task 1: Look at the Pictures\n\n"
        "[[IMG: 120, 60, 280, 420 | red apple]] [[IMG: 120, 560, 280, 920 | green pear]]\n\n"
        "1. [ ] Tick the **correct** fruit.\n"
        "2. [x] Read and match.\n\n"
        "| Picture | Object | Colour |\n"
        "| --- | --- | --- |\n"
        "| [[IMG: 550, 100, 750, 450 | blue bag]] | Bag | Blue |\n\n"
        "[[IMG: 0, 0, 1000, 1000 | whole page should be ignored]]\n\n"
        "ملاحظة: تمرين للتلاميذ"
    )
    sample_vision_doc = {
        "format": "markdown",
        "title": "3PS English Illustrated Worksheet",
        "language": "mixed",
        "direction": "ltr",
        "markdown": sample_markdown,
        "illustration_count": 3,
        "blocks": [],
        "_source": "workers_ai",
        "_model": "@cf/google/gemma-4-26b-a4b-it",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload
        captured_payload = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": captured_payload["id"],
                "result": {
                    "structuredContent": sample_vision_doc,
                    "content": [{"type": "text", "text": json.dumps(sample_vision_doc)}],
                },
            },
        )

    client = CloudflareMCPClient(
        portal_url="https://portal.aitadz.pro/mcp",
        cf_client_id="cf-id",
        cf_client_secret="cf-secret",
    )

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
            return await client.extract_document_from_image(
                png_bytes, filename="illustrated_worksheet.png", http_client=mock_http
            )

    extracted = asyncio.run(_run())
    assert captured_payload["params"]["name"] == "extract_document_from_image"
    assert captured_payload["params"]["arguments"]["image_data_uri"].startswith("data:image/png;base64,")
    assert extracted["format"] == "markdown"
    assert client.last_diagnostic.startswith("ok (workers_ai")

    # 3. Verify editable A4 DOCX with real Markdown elements + 3 Pillow-cropped illustrations (rejecting whole-page crop)
    src_png = tmp_path / "worksheet_src.png"
    src_png.write_bytes(png_bytes)
    out_docx = tmp_path / docx_builder.generate_converted_docx_filename("illustrated_worksheet.png")
    conv_stats = {}
    saved = docx_builder.build_converted_image_docx(
        extracted,
        output_path=str(out_docx),
        source_image_path=str(src_png),
        allow_image_fallback=False,
        stats_out=conv_stats,
    )
    doc = Document(saved)
    assert abs(doc.sections[0].page_width.mm - 210.0) < 0.2
    assert abs(doc.sections[0].page_height.mm - 297.0) < 0.2
    assert conv_stats["illustrations"] == 3, f"Expected 3 cropped illustrations, got {conv_stats}"
    assert conv_stats["tables"] == 1
    assert len(doc.inline_shapes) == 3  # 2 in side-by-side grid + 1 inside table cell (whole-page crop rejected!)
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "3PS English Illustrated Worksheet" in full_text
    assert "☐ Tick the correct fruit." in full_text
    assert "☑ Read and match." in full_text
    assert "ملاحظة: تمرين للتلاميذ" in full_text
    assert "w:bidi" in doc.element.body.xml
    all_table_text = "\n".join(
        cell.text for t in doc.tables for row in t.rows for cell in row.cells
    )
    assert "Word Bank:" in all_table_text
    assert "Bag" in all_table_text and "Blue" in all_table_text

    # 4. Verify allow_image_fallback=False strictly refuses silent whole-page paste on empty extraction
    try:
        docx_builder.build_converted_image_docx(
            {"markdown": "", "blocks": []},
            output_path=str(tmp_path / "should_fail.docx"),
            source_image_path=str(src_png),
            allow_image_fallback=False,
        )
        assert False, "Expected ValueError when allow_image_fallback=False and no content was extracted"
    except ValueError as err:
        assert "NO_CONTENT_EXTRACTED" in str(err)

    # 5. Verify Telegram /convert + working Vision client delivers editable DOCX with cropped illustrations & deducts 1 credit
    sent_messages = []
    edited_messages = []
    sent_docs = []
    test_db = Database(db_path=str(tmp_path / "png2docx.db"), default_credits=3)

    class _WorkingVisionClient:
        last_diagnostic = "ok (workers_ai: @cf/google/gemma-4-26b-a4b-it)"

        def extract_document_from_image_sync(self, image_bytes, filename="image.png"):
            return sample_vision_doc

    test_bot = bot_module.create_bot(
        token="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
        mcp_client_factory=lambda: _WorkingVisionClient(),
        async_dispatch=False,
        db=test_db,
    )
    monkeypatch.setattr(
        test_bot,
        "send_message",
        lambda chat_id, text, **kwargs: (
            sent_messages.append((chat_id, text, kwargs)),
            SimpleNamespace(message_id=len(sent_messages)),
        )[1],
    )
    monkeypatch.setattr(
        test_bot,
        "edit_message_text",
        lambda text, chat_id, msg_id, **kwargs: edited_messages.append((chat_id, text, kwargs)),
    )
    monkeypatch.setattr(test_bot, "delete_message", lambda chat_id, msg_id: True)
    monkeypatch.setattr(test_bot, "get_file", lambda fid: SimpleNamespace(file_path="photos/scan.png"))
    monkeypatch.setattr(test_bot, "download_file", lambda fp: png_bytes)
    monkeypatch.setattr(
        test_bot,
        "send_document",
        lambda chat_id, document, visible_file_name=None, caption=None, **kwargs: sent_docs.append(
            (chat_id, visible_file_name, document.read()[:2], getattr(document, "name", None), caption or "")
        ),
    )

    chat_id = 888123
    convert_cmd = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 10,
            "message": {
                "message_id": 10,
                "date": 1700000000,
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": chat_id, "is_bot": False, "first_name": "Teacher"},
                "text": "/convert",
            },
        }
    )
    test_bot.process_new_updates([convert_cmd])
    assert "PNG / Image" in sent_messages[-1][1]

    doc_upload = bot_module.telebot.types.Update.de_json(
        {
            "update_id": 11,
            "message": {
                "message_id": 11,
                "date": 1700000010,
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": chat_id, "is_bot": False, "first_name": "Teacher"},
                "document": {
                    "file_id": "file-png-1",
                    "file_unique_id": "u-png-1",
                    "file_name": "my_worksheet.png",
                    "mime_type": "image/png",
                    "file_size": len(png_bytes),
                },
            },
        }
    )
    test_bot.process_new_updates([doc_upload])
    assert len(sent_docs) == 1
    assert sent_docs[0][1] == "AITADZ_Converted_my_worksheet.docx"
    assert sent_docs[0][2] == b"PK"
    assert sent_docs[0][3] and not os.path.exists(sent_docs[0][3])
    assert "3 illustration(s) cropped" in sent_docs[0][4]
    assert test_db.get_credits(chat_id) == 2

    # 6. Verify offline/failed Vision NEVER sends a pasted-image DOCX and refunds the credit cleanly
    offline_mcp = CloudflareMCPClient(portal_url="", cf_client_id="", cf_client_secret="")
    res_fail = bot_module.run_image_conversion_pipeline(
        bot_instance=test_bot,
        chat_id=chat_id,
        status_message_id=1,
        image_bytes=png_bytes,
        source_filename="failed_scan.png",
        mcp_client=offline_mcp,
        user_id=chat_id,
        db_instance=test_db,
        credit_deducted=True,
        is_admin=False,
    )
    assert res_fail is None
    assert len(sent_docs) == 1  # No pasted-image DOCX sent!
    assert "pasted screenshots" in edited_messages[-1][1]
    assert test_db.get_credits(chat_id) == 3  # Credit refunded!
