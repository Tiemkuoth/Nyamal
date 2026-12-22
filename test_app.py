from app import LoginRequest, RegisterRequest, chat, health, login, register


def test_persistent_personality_survives_provider_and_model_switches(monkeypatch):
    import asyncio
    import json
    import app as app_module

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"choices":[{"message":{"content":"A warm reply"}}]}'

    captured = []

    def fake_urlopen(request, timeout):
        captured.append({
            "url": request.full_url,
            "payload": json.loads(request.data.decode("utf-8")),
            "headers": {key.lower(): value for key, value in request.header_items()},
            "timeout": timeout,
        })
        return FakeResponse()

    monkeypatch.setattr(app_module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(app_module, "OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr(app_module, "OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setattr(app_module, "AI_PROVIDER", "auto")

    new_conversation = [
        {"role": "system", "content": "Preferred dialect/community: unspecified."},
        {"role": "user", "content": "Hi"},
    ]
    returning_conversation = [
        *new_conversation,
        {"role": "assistant", "content": "Hey! How's your day going?"},
        {"role": "user", "content": "Let's keep talking."},
    ]
    configurations = [
        ("openai", "gpt-4o-mini", "openai"),
        ("openrouter", "openai/gpt-4o-mini", "auto"),
        ("openrouter", "anthropic/claude-3.5-sonnet", "auto"),
    ]

    system_messages = []
    for provider, model, override in configurations:
        monkeypatch.setattr(app_module, "AI_PROVIDER", provider)
        monkeypatch.setattr(
            app_module,
            "OPENAI_MODEL" if provider == "openai" else "OPENROUTER_MODEL",
            model,
        )
        for messages in (new_conversation, returning_conversation):
            asyncio.run(app_module.openai_reply(messages, override))
            request = captured[-1]
            assert request["payload"]["model"] == model
            assert request["timeout"] == 45
            assert request["payload"]["messages"][0]["role"] == "system"
            system_messages.append(request["payload"]["messages"][0]["content"])
            if messages is returning_conversation:
                assert request["payload"]["messages"][-2]["role"] == "assistant"

    assert len({message for message in system_messages}) == 1
    persona = system_messages[0]
    assert "mature, confident AI companion" in persona
    assert "Acknowledge compliments without assuming they are flirting" in persona
    assert "never claim to be a real human" in persona
    assert {request["url"] for request in captured} == {
        "https://api.openai.com/v1/chat/completions",
        "https://openrouter.ai/api/v1/chat/completions",
    }
    openrouter_request = next(
        request for request in captured
        if request["url"] == "https://openrouter.ai/api/v1/chat/completions"
    )
    assert openrouter_request["headers"]["authorization"] == "Bearer test-openrouter-key"
    assert openrouter_request["headers"]["http-referer"] == app_module.OPENROUTER_SITE_URL
    assert openrouter_request["headers"]["x-title"] == "Nyamal AI"


def test_health():
    response = health()
    assert response["status"] == "ok"


def test_dashboard_root_page_exists():
    from pathlib import Path
    static_dir = Path(__file__).parent / "static"
    index = static_dir / "index.html"
    dashboard = static_dir / "dashboard.html"
    assert index.is_file()
    assert dashboard.is_file()
    markup = index.read_text(encoding="utf-8")
    assert 'href="/dashboard.html"' in markup
    assert 'id="dashboard"' not in markup
    assert 'href="/styles.css"' in markup
    assert 'src="/app.js"' in markup
    assert 'src="/naath-icon-512.png"' in markup
    assert 'id="loginForm"' in markup
    assert 'id="registerForm"' not in markup
    assert "Create account" not in markup
    dashboard_markup = dashboard.read_text(encoding="utf-8")
    assert "Telegram history" in dashboard_markup
    assert "User management" in dashboard_markup
    assert "/api/admin/users" in dashboard_markup
    assert "/api/admin/telegram/history" in dashboard_markup
    assert "/api/admin/dashboard" in dashboard_markup
    assert "/api/admin/announcements" in dashboard_markup
    assert "/api/admin/integrations" in dashboard_markup
    assert "data-view=\"announcements\"" in dashboard_markup
    assert "data-view=\"integrations\"" in dashboard_markup
    assert "Retained group messages" in dashboard_markup
    assert "Demo dashboard:" not in dashboard_markup
    assert "np2" not in dashboard_markup
    assert "Published now (simulated)" not in dashboard_markup
    assert "simulated controls" in dashboard_markup
    assert "requestedPage" in (static_dir / "app.js").read_text(encoding="utf-8")
    setup_page = Path(__file__).parent / "static" / "first-admin.html"
    assert setup_page.is_file()
    assert "Set up the first administrator" in setup_page.read_text(encoding="utf-8")


def test_root_static_assets_are_available_for_cloudflare_asset_paths():
    from app import app
    from starlette.routing import Mount

    assert any(
        isinstance(route, Mount) and route.path in ("", "/")
        for route in app.routes
    )


def test_registration_and_login(monkeypatch, tmp_path):
    import pytest
    import app as app_module
    import uuid

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "auth.sqlite3")
    app_module.init_db()
    unique_email = f"direct-{uuid.uuid4().hex}@example.invalid"
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {unique_email})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    bootstrap_secret = "test-bootstrap-secret-with-at-least-32-characters"
    monkeypatch.setattr(app_module, "INITIAL_ADMIN_SECRET", bootstrap_secret)
    registered = register(RegisterRequest(
        name="Test User",
        email=unique_email,
        password="test-password-123",
        setup_secret=bootstrap_secret,
    ))
    assert "token" in registered
    with app_module.connect_db() as db:
        password_hash = db.execute("SELECT password_hash FROM users WHERE email = ?", (unique_email,)).fetchone()[0]
    assert password_hash.startswith("pbkdf2-sha256$600000$")
    result = login(LoginRequest(email=unique_email, password="test-password-123"))
    assert "token" in result
    assert result["user"]["role"] == "superadmin"
    with pytest.raises(app_module.HTTPException) as error:
        register(RegisterRequest(
            name="Second User",
            email=unique_email,
            password="another-test-password-123",
            setup_secret=bootstrap_secret,
        ))
    assert error.value.status_code == 409


def test_logout_revokes_the_current_access_token(monkeypatch, tmp_path):
    import pytest
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "revoked-token.sqlite3")
    email = "logout-admin@example.invalid"
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {email})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    app_module.init_db()
    with app_module.connect_db() as db:
        cursor = db.execute(
            "INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'superadmin')",
            ("Logout Admin", email, "unused-test-hash"),
        )
    token = app_module.create_token(cursor.lastrowid, "superadmin")
    authorization = f"Bearer {token}"

    assert app_module.current_user(authorization)["id"] == cursor.lastrowid
    assert app_module.auth_logout(authorization) == {"success": True}
    with pytest.raises(app_module.HTTPException) as error:
        app_module.current_user(authorization)
    assert error.value.status_code == 401


def test_initial_admin_registration_requires_unguessable_bootstrap_secret(monkeypatch, tmp_path):
    import pytest
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "bootstrap-auth.sqlite3")
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {"owner@example.invalid"})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    monkeypatch.setattr(app_module, "INITIAL_ADMIN_SECRET", "test-bootstrap-secret-with-at-least-32-characters")
    app_module.init_db()
    request = RegisterRequest(
        name="Site Owner",
        email="owner@example.invalid",
        password="test-password-123",
        setup_secret="incorrect-bootstrap-secret-that-is-long-enough",
    )

    with pytest.raises(app_module.HTTPException) as error:
        register(request)
    assert error.value.status_code == 403
    with app_module.connect_db() as db:
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_legacy_password_hash_upgrades_on_successful_login(monkeypatch, tmp_path):
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "legacy-auth.sqlite3")
    email = "legacy-owner@example.invalid"
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {email})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    app_module.init_db()
    salt = "legacy-local-salt"
    legacy_hash = f"pbkdf2${salt}${app_module.portable_kdf('legacy-password', salt)}"
    with app_module.connect_db() as db:
        db.execute(
            "INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'superadmin')",
            ("Legacy Owner", email, legacy_hash),
        )

    result = login(LoginRequest(email=email, password="legacy-password"))
    assert "token" in result
    with app_module.connect_db() as db:
        upgraded_hash = db.execute("SELECT password_hash FROM users WHERE email = ?", (email,)).fetchone()[0]
    assert upgraded_hash.startswith("pbkdf2-sha256$600000$")
    assert app_module.verify_password("legacy-password", upgraded_hash)
    worker_legacy_digest = app_module.hashlib.sha256(f"{salt}:legacy-password".encode()).hexdigest()
    assert app_module.verify_password("legacy-password", f"sha256${salt}${worker_legacy_digest}")


def test_login_does_not_promote_a_regular_user_to_superadmin(monkeypatch, tmp_path):
    import pytest
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "regular-user.sqlite3")
    email = "regular-user@example.invalid"
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {email})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    app_module.init_db()
    with app_module.connect_db() as db:
        db.execute(
            "INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,'user')",
            ("Regular User", email, app_module.hash_password("regular-user-password")),
        )

    with pytest.raises(app_module.HTTPException) as error:
        login(LoginRequest(email=email, password="regular-user-password"))
    assert error.value.status_code == 403
    with app_module.connect_db() as db:
        role = db.execute("SELECT role FROM users WHERE email = ?", (email,)).fetchone()[0]
    assert role == "user"


def test_authentication_fails_closed_without_jwt_secret(monkeypatch, tmp_path):
    import app as app_module
    import pytest

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "no-jwt-secret.sqlite3")
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {"owner@example.invalid"})
    monkeypatch.setattr(app_module, "JWT_SECRET", "")
    app_module.init_db()

    with pytest.raises(app_module.HTTPException) as error:
        register(RegisterRequest(
            name="Site Owner",
            email="owner@example.invalid",
            password="test-password-123",
            setup_secret="test-bootstrap-secret-with-at-least-32-characters",
        ))
    assert error.value.status_code == 503


def test_private_api_and_registration_require_allowlisted_admin(monkeypatch, tmp_path):
    import app as app_module
    import asyncio
    import pytest
    from types import SimpleNamespace
    from fastapi.responses import JSONResponse

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "private.sqlite3")
    monkeypatch.setattr(app_module, "ADMIN_EMAILS", {"owner@example.invalid"})
    monkeypatch.setattr(app_module, "JWT_SECRET", "test-jwt-secret-with-adequate-randomness")
    monkeypatch.setattr(app_module, "INITIAL_ADMIN_SECRET", "test-bootstrap-secret-with-at-least-32-characters")
    app_module.init_db()

    with pytest.raises(app_module.HTTPException) as error:
        register(RegisterRequest(
            name="Other User",
            email="other@example.invalid",
            password="test-password-123",
            setup_secret="test-bootstrap-secret-with-at-least-32-characters",
        ))
    assert error.value.status_code == 403

    registered = register(RegisterRequest(
        name="Site Owner",
        email="owner@example.invalid",
        password="test-password-123",
        setup_secret="test-bootstrap-secret-with-at-least-32-characters",
    ))

    async def continue_request(_request):
        return JSONResponse({"ok": True})

    request = SimpleNamespace(
        url=SimpleNamespace(path="/api/nuer"),
        method="GET",
        headers={},
    )
    unauthorized = asyncio.run(app_module.restrict_private_api(request, continue_request))
    assert unauthorized.status_code == 401

    request.headers = {"authorization": f"Bearer {registered['token']}"}
    authorized = asyncio.run(app_module.restrict_private_api(request, continue_request))
    assert authorized.status_code == 200


def test_dialect_and_knowledge_apis():
    from app import list_dialects, list_knowledge
    dialect_names = {dialect["name"] for dialect in list_dialects()}
    assert {"Lou", "Jikany", "Gawaar", "Dok", "Lak"}.issubset(dialect_names)


def test_naath_cultural_migration_adds_cited_unreviewed_sources():
    import sqlite3
    from pathlib import Path

    db = sqlite3.connect(":memory:")
    db.executescript(
        """
        CREATE TABLE research_sources (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          query TEXT NOT NULL,
          title TEXT NOT NULL,
          url TEXT NOT NULL,
          source_type TEXT NOT NULL,
          excerpt TEXT NOT NULL,
          retrieved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          confidence REAL NOT NULL DEFAULT 0,
          verification_status TEXT NOT NULL DEFAULT 'unreviewed',
          UNIQUE(query, url)
        );
        INSERT INTO research_sources(query,title,url,source_type,excerpt,confidence,verification_status)
        VALUES(
          'Naath heritage culture oral history elders',
          'Our Culture Is Our History: Preserving the Identity and Heritage of the Naath People',
          'https://naath.site.je/article/our-culture-is-our-history-preserving-the-identity-and-heritage-of-the-naath-people/news-2026-8b0e66',
          'naath-community',
          'Old summary',
          0.65,
          'unreviewed'
        );
        """
    )
    migration = Path(__file__).parent / "migrations" / "0007_naath_cultural_knowledge.sql"
    db.executescript(migration.read_text(encoding="utf-8"))

    sources = db.execute(
        "SELECT title,url,excerpt,verification_status,publication_date FROM research_sources WHERE source_type='naath-community'"
    ).fetchall()
    assert len(sources) == 3
    assert all(source[3] == "unreviewed" for source in sources)
    culture = next(source for source in sources if source[4] == "2026-11-26")
    assert "generosity toward visitors" in culture[2]
    marriage = next(source for source in sources if "Pride of a Nuer Son" in source[0])
    assert "not an ethnographic study" in marriage[2]
    assert "archive-record-3" in marriage[1]
    sync_state = db.execute("SELECT id FROM naath_heritage_sync_state").fetchone()
    assert sync_state == (1,)
    db.close()


def test_chat_retrieves_and_cites_relevant_naath_heritage_sources(monkeypatch, tmp_path):
    import asyncio
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "naath-chat.sqlite3")
    app_module.init_db()
    captured_messages = []

    async def fake_reply(messages, _provider):
        captured_messages.extend(messages)
        return "The Naath Heritage story describes family involvement in marriage customs."

    async def no_external_research(_query):
        return []

    monkeypatch.setattr(app_module, "openai_reply", fake_reply)
    monkeypatch.setattr(app_module, "research_web", no_external_research)

    class RequestContext:
        headers = {}

    result = asyncio.run(app_module.chat(
        app_module.ChatRequest(
            message="Tell me about traditional Nuer marriage, cattle and bridewealth",
            conversation_id="web:naath-source-test",
            provider="openai",
        ),
        RequestContext(),
    ))

    source_url = "https://naath.site.je/page/cat-ulture-eritage#archive-record-3"
    system_context = "\n".join(
        message["content"] for message in captured_messages if message["role"] == "system"
    )
    assert "not an ethnographic study" in system_context
    assert source_url in system_context
    assert source_url in result["reply"]
    assert "Naath Heritage references:" in result["reply"]


def test_local_heritage_admin_endpoints_curate_review_and_delete_sources(monkeypatch, tmp_path):
    import app as app_module
    import pytest

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "naath-admin.sqlite3")
    app_module.init_db()
    admin = {"id": 1, "role": "admin"}
    payload = {
        "title": "Community interview",
        "url": "https://example.org/interview",
        "source_type": "oral-history",
        "excerpt": "A sourced interview summary with its limitations.",
        "publication_date": "2024-06-15",
    }

    created = app_module.add_research_source(
        app_module.ResearchSourceContribution(**payload), admin
    )
    source_id = created["id"]
    assert created["verification_status"] == "unreviewed"
    listed = app_module.list_research_sources(admin)
    assert any(source["id"] == source_id and source["verification_status"] == "unreviewed"
               for source in listed)

    reviewed = app_module.review_research_source(
        source_id, {"verification_status": "verified"}, admin
    )
    assert reviewed["verification_status"] == "verified"
    assert app_module.delete_research_source(source_id, admin)["deleted"] is True

    feed_status = app_module.naath_heritage_sync_status(admin)
    assert feed_status["configured"] is False
    with pytest.raises(app_module.HTTPException) as error:
        app_module.sync_naath_heritage_feed(admin)
    assert error.value.status_code == 409


def test_thok_naath_dictionary_import_is_idempotent(tmp_path, monkeypatch):
    import app as app_module
    import csv

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "thok.sqlite3")
    app_module.init_db()
    with app_module.connect_db() as db:
        first = app_module.import_thok_naath_dictionary(db)
        second = app_module.import_thok_naath_dictionary(db)
        count = db.execute(
            "SELECT COUNT(*) FROM nuer_entries WHERE source_status='Nuer Lexicon snapshot'"
        ).fetchone()[0]
        sample = db.execute(
            "SELECT nuer,english,notes FROM nuer_entries WHERE source_status='Nuer Lexicon snapshot' ORDER BY id LIMIT 1"
        ).fetchone()
    source_rows = list(csv.DictReader((app_module.BASE_DIR / "data" / "thok_naath_dictionary.csv").open(encoding="utf-8-sig")))
    expected_unique = len({(row["nuer"], row["english"]) for row in source_rows})
    assert first == expected_unique
    assert second == 0
    assert count == expected_unique
    assert sample["nuer"] and sample["english"]
    assert "user-provided" in sample["notes"]


def test_admin_dashboard_reports_operational_metrics(tmp_path, monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "admin-dashboard.sqlite3")
    app_module.init_db()
    result = app_module.admin_dashboard({"id": 1})
    assert set(result["stats"]) == {
        "users", "conversations", "messages", "dictionary_entries",
        "knowledge_pending", "knowledge_verified", "sources_pending", "sources_verified",
    }
    assert result["stats"]["dictionary_entries"] == 0
    assert isinstance(result["recent_activity"], list)


def test_review_endpoint_accepts_worker_compatible_body(tmp_path, monkeypatch):
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "review.sqlite3")
    app_module.init_db()
    with app_module.connect_db() as db:
        cursor = db.execute(
            "INSERT INTO nuer_knowledge(title,category) VALUES('Test word','dictionary')"
        )
        record_id = cursor.lastrowid
    result = app_module.review_knowledge(record_id, {"verification_status": "verified"}, admin={"id": 1})
    assert result["verification_status"] == "verified"


def test_web_chat_route_is_not_blocked_by_admin_api_middleware():
    import asyncio
    import app as app_module
    from types import SimpleNamespace
    from fastapi.responses import JSONResponse

    request = SimpleNamespace(
        url=SimpleNamespace(path="/api/chat"),
        method="POST",
        headers={},
    )

    async def continue_request(_request):
        return JSONResponse({"ok": True})

    response = asyncio.run(app_module.restrict_private_api(request, continue_request))
    assert response.status_code == 200


def test_thok_naath_d1_migration_is_idempotent_and_valid():
    import sqlite3
    from pathlib import Path

    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE nuer_entries (id INTEGER PRIMARY KEY AUTOINCREMENT, entry_type TEXT NOT NULL, nuer TEXT NOT NULL, english TEXT, notes TEXT, source_status TEXT NOT NULL DEFAULT 'community-submitted', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    migration = Path(__file__).parent / "migrations" / "0008_thok_naath_dictionary.sql"
    sql = migration.read_text(encoding="utf-8")
    db.executescript(sql)
    first_count = db.execute("SELECT COUNT(*) FROM nuer_entries WHERE source_status='Nuer Lexicon snapshot'").fetchone()[0]
    db.executescript(sql)
    second_count = db.execute("SELECT COUNT(*) FROM nuer_entries WHERE source_status='Nuer Lexicon snapshot'").fetchone()[0]
    assert first_count == 996
    assert second_count == first_count
    db.close()


def test_personality_instructions_are_kept_in_worker_and_fastapi():
    from pathlib import Path
    import app as app_module

    worker = (Path(__file__).parent / "worker" / "index.js").read_text(encoding="utf-8")
    for phrase in (
        "voice should feel like a naturally expressive young woman chatting comfortably with a friend",
        "contractions, everyday wording, varied sentence rhythm, and genuine reactions",
        "Recognize greetings, compliments, humour, sarcasm",
        "Do not mistake ordinary friendliness for romance",
        "Thok Naath means the Nuer language",
        "never claim to be a real human",
        "Notice emotional cues without claiming certainty",
        "For factual questions, answer clearly and at the requested level of detail",
    ):
        assert phrase in app_module.NYAMAL_SYSTEM_PROMPT
        assert phrase in worker


def test_automatic_research_routing_and_follow_up_context():
    import app as app_module

    assert app_module.should_research_automatically("Who invented the telephone?")
    assert app_module.should_research_automatically("What's the latest technology news today?")
    assert app_module.should_research_automatically("Explain how solar panels work")
    assert not app_module.should_research_automatically("Hey Nyamal 😊")
    assert not app_module.should_research_automatically("Tell me a joke")
    assert not app_module.should_research_automatically("What happened?")
    assert app_module.requires_current_research("What's the latest technology news today?")
    assert not app_module.requires_current_research("Who invented the telephone?")
    assert not app_module.should_research_automatically("What do you think about this?")
    history = [
        {"role": "user", "content": "What is the James Webb Space Telescope?"},
        {"role": "assistant", "content": "It is a space telescope."},
        {"role": "user", "content": "Who built it?"},
    ]
    assert app_module.contextual_research_query("Who built it?", history) == (
        "What is the James Webb Space Telescope?\nFollow-up: Who built it?"
    )


def test_chat_automatically_researches_factual_questions_and_skips_casual_chat(monkeypatch, tmp_path):
    import asyncio
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "auto-research.sqlite3")
    app_module.init_db()
    researched = []
    captured = []

    async def fake_research(query):
        researched.append(query)
        return [{
            "title": "Telephone",
            "url": "https://example.org/telephone",
            "source_type": "encyclopedia",
            "excerpt": "A sourced summary about the telephone.",
            "confidence": 0.6,
        }]

    async def fake_reply(messages, _provider):
        captured.append(messages)
        return "Here is the sourced answer."

    monkeypatch.setattr(app_module, "research_web", fake_research)
    monkeypatch.setattr(app_module, "openai_reply", fake_reply)

    class RequestContext:
        headers = {}

    factual = asyncio.run(app_module.chat(
        app_module.ChatRequest(message="Who invented the telephone?", conversation_id="web:auto-factual"),
        RequestContext(),
    ))
    casual = asyncio.run(app_module.chat(
        app_module.ChatRequest(message="Hey Nyamal 😊", conversation_id="web:auto-casual"),
        RequestContext(),
    ))
    assert researched == ["Who invented the telephone?"]
    assert any("A sourced summary about the telephone." in item["content"] for item in captured[0])
    assert "https://example.org/telephone" in factual["reply"]
    assert "https://example.org/telephone" not in casual["reply"]


def test_chat_uses_approved_research_before_searching_for_stable_facts(monkeypatch, tmp_path):
    import asyncio
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "approved-research.sqlite3")
    app_module.init_db()
    with app_module.connect_db() as db:
        db.execute(
            """INSERT INTO research_sources(query,title,url,source_type,excerpt,confidence,verification_status)
            VALUES('telephone','Telephone history','https://example.org/telephone',
            'academic','An administrator-reviewed source about telephone history.',0.9,'verified')"""
        )
    captured = []

    async def unexpected_search(_query):
        raise AssertionError("Internal approved evidence should avoid an unnecessary search")

    async def fake_reply(messages, _provider):
        captured.extend(messages)
        return "Here is what the reviewed source supports."

    monkeypatch.setattr(app_module, "research_web", unexpected_search)
    monkeypatch.setattr(app_module, "openai_reply", fake_reply)

    class RequestContext:
        headers = {}

    result = asyncio.run(app_module.chat(
        app_module.ChatRequest(message="Who invented the telephone?", conversation_id="web:approved-fact"),
        RequestContext(),
    ))
    assert "administrator-reviewed source" in "\n".join(
        item["content"] for item in captured if item["role"] == "system"
    )
    assert "https://example.org/telephone" in result["reply"]


def test_chat_research_failure_is_transparent_and_does_not_block_reply(monkeypatch, tmp_path):
    import asyncio
    import app as app_module

    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "research-failure.sqlite3")
    app_module.init_db()
    captured = []

    async def failed_research(_query):
        raise RuntimeError("providers unavailable")

    async def fake_reply(messages, _provider):
        captured.extend(messages)
        return "I can share what I know, with some uncertainty."

    monkeypatch.setattr(app_module, "research_web", failed_research)
    monkeypatch.setattr(app_module, "openai_reply", fake_reply)

    class RequestContext:
        headers = {}

    result = asyncio.run(app_module.chat(
        app_module.ChatRequest(message="Who invented the telephone?", conversation_id="web:research-failed"),
        RequestContext(),
    ))
    system_context = "\n".join(item["content"] for item in captured if item["role"] == "system")
    assert "Automatic web research was unavailable" in system_context
    assert result["reply"] == "I can share what I know, with some uncertainty."


def test_research_web_handles_one_provider_failure_and_decodes_sources(monkeypatch):
    import asyncio
    import app as app_module

    def fake_research_json(url):
        if "wikipedia.org" in url:
            return {"query": {"pages": [{
                "title": "Solar power",
                "fullurl": "https://en.wikipedia.org/wiki/Solar_power",
                "extract": "Solar power is energy from sunlight.",
            }]}}
        if "openalex.org" in url:
            raise TimeoutError("OpenAlex timed out")
        raise AssertionError("Unexpected provider URL")

    monkeypatch.setattr(app_module, "_research_json", fake_research_json)
    sources = asyncio.run(app_module.research_web("Explain solar power"))
    assert len(sources) == 1
    assert sources[0]["title"] == "Solar power"
    assert sources[0]["url"] == "https://en.wikipedia.org/wiki/Solar_power"


def test_auto_ai_provider_uses_configured_fallback(monkeypatch):
    import asyncio
    import app as app_module
    import urllib.error

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"choices":[{"message":{"content":"Fallback reply"}}]}'

    attempted = []

    def fake_urlopen(request, timeout):
        attempted.append(request.full_url)
        if "api.openai.com" in request.full_url:
            raise urllib.error.HTTPError(request.full_url, 503, "Unavailable", None, None)
        return FakeResponse()

    monkeypatch.setattr(app_module.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(app_module, "AI_PROVIDER", "auto")
    monkeypatch.setattr(app_module, "OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr(app_module, "OPENROUTER_API_KEY", "test-openrouter-key")
    assert asyncio.run(app_module.openai_reply([{"role": "user", "content": "Hello"}])) == "Fallback reply"
    assert attempted == [
        "https://api.openai.com/v1/chat/completions",
        "https://openrouter.ai/api/v1/chat/completions",
    ]
