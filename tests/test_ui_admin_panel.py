from threading import Thread

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.db import get_session
from app.models import Role, User, UserRole
from tests.migration_utils import upgrade_database_to_head
from tests.image_fixtures import png_bytes


playwright_sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture()
def ui_server(tmp_path):
    db_path = tmp_path / "ui_smoke.db"

    class UITestConfig:
        APP_ENV = "test"
        SECRET_KEY = "ui-test-secret-0123456789abcdefghij"
        TESTING = True
        DATABASE_URL = f"sqlite+pysqlite:///{db_path.as_posix()}"
        LOG_LEVEL = "INFO"
        CANONICAL_HOST = "localhost"
        CANONICAL_HOST_ENFORCEMENT = "off"
        TRUSTED_PROXY_CIDRS = []
        TRUSTED_PROXY_HOPS = None
        SESSION_COOKIE_SECURE = False
        REMEMBER_COOKIE_SECURE = False
        PREFERRED_URL_SCHEME = "http"

    app = create_app(UITestConfig)
    upgrade_database_to_head(UITestConfig.DATABASE_URL)

    with app.app_context():
        db_session = get_session()
        admin_role = db_session.query(Role).filter_by(name="administrator").one()

        admin_user = User(email="admin@example.com", display_name="Admin User", is_active=True)
        admin_user.set_password("AdminPassword123!")
        db_session.add(admin_user)
        db_session.flush()

        db_session.add(UserRole(user_id=admin_user.id, role_id=admin_role.id))
        db_session.commit()

    # Threaded like real deployments: a single-threaded server serves one connection at a time, so a
    # browser's idle pre-opened connection could stall every other request (flaky UI timeouts in CI).
    server = make_server("127.0.0.1", 0, app, threaded=True)
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        yield base_url
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


@pytest.fixture()
def ui_server_stfd_only(tmp_path):
    db_path = tmp_path / "ui_stfd_only.db"

    class UITestStfdOnlyConfig:
        APP_ENV = "test"
        SECRET_KEY = "ui-test-secret-0123456789abcdefghij"
        TESTING = True
        DATABASE_URL = f"sqlite+pysqlite:///{db_path.as_posix()}"
        LOG_LEVEL = "INFO"
        CANONICAL_HOST = "localhost"
        CANONICAL_HOST_ENFORCEMENT = "off"
        TRUSTED_PROXY_CIDRS = []
        TRUSTED_PROXY_HOPS = None
        SESSION_COOKIE_SECURE = False
        REMEMBER_COOKIE_SECURE = False
        PREFERRED_URL_SCHEME = "http"
        STFD_ENABLED = True
        STFD_ALLOW_LOCAL_LOGIN = False
        STFD_APP_UNI = "jigsaurium-test-app-uni"
        STFD_SHARED_KEY = "test-shared-key-0123456789abcdef0123456789abcdef"
        STFD_ASSERT_BASE_URL = "https://stfd.example.test/stfd/assert"
        STFD_REDIRECT_URI = "http://127.0.0.1/"
        STFD_ROLE_UNI_ADMINISTRATOR = "role-uni-admin"
        STFD_ROLE_UNI_MEMBER = "role-uni-member"
        STFD_ROLE_UNI_BORROWER = "role-uni-borrower"

    app = create_app(UITestStfdOnlyConfig)
    upgrade_database_to_head(UITestStfdOnlyConfig.DATABASE_URL)

    # Threaded like real deployments: a single-threaded server serves one connection at a time, so a
    # browser's idle pre-opened connection could stall every other request (flaky UI timeouts in CI).
    server = make_server("127.0.0.1", 0, app, threaded=True)
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        yield base_url
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


@pytest.mark.functional
@pytest.mark.ui
def test_admin_ui_login_and_create_jigsaw(ui_server):
    with playwright_sync_api.sync_playwright() as playwright:
        browser = None
        try:
            browser = playwright.chromium.launch(headless=True)
        except Exception as error:  # pragma: no cover
            pytest.skip(f"Playwright browser unavailable: {error}")

        page = browser.new_page()
        page.goto(ui_server, wait_until="networkidle")

        assert page.locator("#jigsaws-section").is_visible()
        assert page.locator("#users-section").is_hidden()
        assert page.locator("#sign-in-header-controls").is_visible()
        assert page.locator("#sign-out-controls").is_hidden()
        assert page.locator("#auth-dialog-backdrop").is_hidden()

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")
        page.click("#auth-dialog-close")
        page.wait_for_selector("#auth-dialog-backdrop", state="hidden")

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")
        page.locator("#auth-dialog-backdrop").click(position={"x": 5, "y": 5})
        page.wait_for_selector("#auth-dialog-backdrop", state="hidden")

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")
        page.keyboard.press("Escape")
        page.wait_for_selector("#auth-dialog-backdrop", state="hidden")

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")
        page.fill("#login-email", "admin@example.com")
        page.fill("#login-password", "AdminPassword123!")
        page.click("#login-form button[type='submit']")

        page.wait_for_selector("text=Signed in successfully.")
        assert page.locator("#admin-sections").is_visible()
        assert page.locator("#sign-in-header-controls").is_hidden()
        assert page.locator("#sign-out-controls").is_visible()
        assert page.locator("#auth-dialog-backdrop").is_hidden()

        page.reload(wait_until="networkidle")
        page.wait_for_selector("#sign-out-controls:not([hidden])")
        assert "Signed in as admin@example.com" in (page.locator("#session-summary").text_content() or "")
        assert page.locator("#admin-sections").is_visible()
        page.click("#account-nav-button")
        page.wait_for_selector("#account-section:not([hidden])")

        page.fill("#account-username", "Admin Renamed")
        page.click("#account-form button[type='submit']")
        page.wait_for_selector("text=Account updated.")

        page.fill("#account-current-password", "AdminPassword123!")
        page.fill("#account-new-password", "AdminPassword456!")
        page.fill("#account-confirm-password", "AdminPassword456!")
        page.click("#account-form button[type='submit']")
        page.wait_for_selector("text=Account updated.")

        page.click("#workspace-tab-admin")
        page.wait_for_selector("#users-section:not([hidden])")

        admin_tab_order = page.evaluate(
            """() => Array.from(document.querySelectorAll('#admin-subtabs [data-admin-tab]')).map((node) => node.dataset.adminTab)"""
        )
        ip_blocks_index = admin_tab_order.index("ip-blocks")
        sessions_index = admin_tab_order.index("sessions")
        backups_index = admin_tab_order.index("backups")
        assert ip_blocks_index >= 0
        assert sessions_index == ip_blocks_index + 1
        assert backups_index == sessions_index + 1
        assert "health" in admin_tab_order

        page.click("#admin-tab-health")
        page.wait_for_selector("#service-health-section:not([hidden])")
        # AI and embeddings are disabled in the test config, so both probes report "Disabled".
        page.wait_for_selector("[data-health-probe='ai'] [data-health-field='status']:has-text('Disabled')")
        assert page.locator("[data-health-probe='image_embeddings'] [data-health-field='status']").text_content() == "Disabled"
        # This test server has no trusted proxy configured, so the visitor address check reports a
        # problem and the overall status follows it.
        page.wait_for_selector("#proxy-diagnostics-verdict:has-text('Problem')")
        assert page.locator("#service-health-overall").text_content() == "Problem"
        assert "Direct connections to the app are allowed" in page.locator("#proxy-diagnostics-problems").text_content()
        assert page.locator("#proxy-diagnostics-report").text_content().startswith("Jigsaurium reverse proxy check")

        page.click("#admin-tab-sessions")
        page.wait_for_selector("#sessions-section:not([hidden])")
        page.wait_for_selector("#sessions-table-body tr")
        assert page.locator("#sessions-table-body button[data-user-session-terminate]").count() >= 1
        assert page.locator("#sessions-table-body tr.app-current-session-row").count() >= 1

        page.click("#admin-tab-users")
        page.wait_for_selector("#users-section:not([hidden])")

        long_email = f"{'a' * 250}@example.com"
        page.fill("#user-email", long_email)
        page.fill("#user-display-name", "Too Long Email")
        page.fill("#user-password", "TooLongEmailPass123!")
        page.click("#user-create-form button[type='submit']")
        page.wait_for_selector("text=Invalid request payload. email: must be 255 characters or fewer")

        page.fill("#user-email", "ui.user@example.com")
        page.fill("#user-display-name", "UI User")
        page.fill("#user-password", "UiUserPassword123!")
        page.check("#user-role-administrator")
        with page.expect_response("**/api/v1/users") as create_user_response_info:
            page.click("#user-create-form button[type='submit']")

        create_user_response = create_user_response_info.value
        assert create_user_response.status == 201, create_user_response.text()

        page.wait_for_selector("text=User created.")
        page.wait_for_selector("text=ui.user@example.com")
        user_row = page.locator("#users-table-body tr", has_text="ui.user@example.com")
        assert user_row.count() >= 1
        assert "administrator" in (user_row.first.inner_text() or "")

        page.locator("#users-table-body tr", has_text="ui.user@example.com").locator("button[data-user-edit]").click()
        assert page.locator("#user-edit-form").is_visible()
        page.click("#user-edit-cancel")
        assert page.locator("#user-edit-form").is_hidden()

        page.locator("#users-table-body tr", has_text="ui.user@example.com").locator("button[data-user-edit]").click()
        page.fill("#edit-user-display-name", "UI User Edited")
        page.fill("#edit-user-password", "UiUserPassword456!")
        page.click("#user-edit-form button[type='submit']")
        page.wait_for_selector("text=User updated.")
        page.wait_for_selector("text=UI User Edited")
        user_row = page.locator("#users-table-body tr", has_text="ui.user@example.com")
        assert user_row.count() >= 1
        assert "administrator" in (user_row.first.inner_text() or "")

        page.click("#workspace-tab-collection")
        page.wait_for_selector("#jigsaws-section:not([hidden])")
        page.click("#collection-tab-quick-create")
        page.wait_for_selector("#collection-quick-create-panel:not([hidden])")

        page.fill("#jigsaw-title", "UI Smoke Puzzle")
        page.evaluate("() => { document.querySelector('#jigsaw-title').value = 'T'.repeat(256); }")
        page.fill("#jigsaw-piece-count", "500")
        page.click("#jigsaw-create-form button[type='submit']")
        page.wait_for_selector("text=Invalid request payload. title: must be 255 characters or fewer")

        page.fill("#jigsaw-title", "UI Smoke Puzzle")
        page.click("#jigsaw-create-form button[type='submit']")

        page.wait_for_selector("text=Jigsaw created.")

        page.click("#collection-tab-jigsaws")
        page.wait_for_selector("#collection-jigsaws-panel:not([hidden])")

        page.fill("#jigsaw-search-input", "ui smoke")
        page.wait_for_selector("#jigsaws-table-body tr:has-text('UI Smoke Puzzle')")
        page.fill("#jigsaw-search-input", "definitely-not-present")
        page.wait_for_selector("#jigsaws-table-body td:has-text('No matching jigsaws found.')")
        page.fill("#jigsaw-search-input", "")
        page.wait_for_selector("#jigsaws-table-body tr:has-text('UI Smoke Puzzle')")

        page.click("#workspace-tab-loans")
        page.wait_for_selector("#loans-section:not([hidden])")

        borrower_options = page.locator("#loan-borrower-user-id option")
        assert borrower_options.filter(has_text="admin@example.com").count() >= 1

        borrower_option_value = borrower_options.filter(has_text="admin@example.com").first.get_attribute("value")
        jigsaw_option_value = page.locator("#loan-jigsaw-id option").nth(1).get_attribute("value")
        assert borrower_option_value
        assert jigsaw_option_value

        page.select_option("#loan-borrower-user-id", borrower_option_value)
        page.select_option("#loan-jigsaw-id", jigsaw_option_value)
        page.click("#loan-create-form button[type='submit']")

        page.wait_for_selector("text=Loan created.")
        page.wait_for_selector("#loans-table-body tr button[data-loan-return]")

        page.locator("#loans-table-body tr", has_text="active").locator("button[data-loan-return]").first.click()
        page.wait_for_selector("text=Loan returned.")

        page.click("#workspace-tab-collection")
        page.wait_for_selector("#jigsaws-section:not([hidden])")
        page.click("#collection-tab-images")
        page.wait_for_selector("#collection-images-panel:not([hidden])")

        # The jigsaw is chosen from a live-search picker rather than a dropdown.
        page.click("#jigsaw-image-form button[type='submit']")
        page.wait_for_selector("text=Select a jigsaw before uploading an image.")
        page.fill("#jigsaw-image-search", "definitely-not-present")
        page.wait_for_selector("#jigsaw-image-picker-list >> text=No matching jigsaws found.")
        page.fill("#jigsaw-image-search", "ui smoke")
        page.click(f"#jigsaw-image-picker-list [data-jigsaw-image-pick='{jigsaw_option_value}']")
        page.wait_for_selector("#jigsaw-image-selected:not([hidden])")
        assert page.locator("#jigsaw-image-picker-wrap").is_hidden()
        assert page.input_value("#jigsaw-image-jigsaw-id") == jigsaw_option_value

        # "Change" reopens the picker; choosing again restores the selection.
        page.click("#jigsaw-image-change")
        page.wait_for_selector("#jigsaw-image-picker-wrap:not([hidden])")
        assert page.input_value("#jigsaw-image-jigsaw-id") == ""
        page.click(f"#jigsaw-image-picker-list [data-jigsaw-image-pick='{jigsaw_option_value}']")
        page.wait_for_selector("#jigsaw-image-selected:not([hidden])")

        # Tags are a constrained list of the standard image tags.
        tag_options = page.locator("#jigsaw-image-tag option").all_inner_texts()
        assert tag_options == ["untagged", "Box", "Box front", "Box side", "Box back", "Reference", "Completed", "In progress"]

        page.click("#jigsaw-image-form button[type='submit']")
        page.wait_for_selector("text=Choose a file, drop one in, or take a photo before uploading.")

        page.select_option("#jigsaw-image-tag", "Completed")
        page.set_input_files(
            "#jigsaw-image-file",
            {
                "name": "notes.txt",
                "mimeType": "text/plain",
                "buffer": b"this-is-not-an-image",
            },
        )
        page.click("#jigsaw-image-form button[type='submit']")
        page.wait_for_selector("text=Invalid request payload. image: must be a supported raster image type")

        page.select_option("#jigsaw-image-tag", "untagged")
        page.set_input_files(
            "#jigsaw-image-file",
            {
                "name": "completed.png",
                "mimeType": "image/png",
                "buffer": png_bytes(b"\x89PNG\r\n\x1a\n") + (b"x" * 120_000),
            },
        )
        page.wait_for_selector("#jigsaw-image-file-preview:not([hidden])")
        assert page.inner_text("#jigsaw-image-file-name") == "completed.png"
        page.click("#jigsaw-image-form button[type='submit']")
        page.wait_for_selector("text=Jigsaw image uploaded.")
        page.wait_for_selector("#jigsaw-images-table-body tr")
        assert page.locator("#jigsaw-image-file-preview").is_hidden()

        # Dropping a file onto the dropzone selects it for upload too.
        page.evaluate(
            """() => {
                const transfer = new DataTransfer();
                transfer.items.add(new File([new Uint8Array([1, 2, 3])], "dropped.png", { type: "image/png" }));
                const zone = document.querySelector("#jigsaw-image-dropzone");
                zone.dispatchEvent(new DragEvent("drop", { dataTransfer: transfer, bubbles: true, cancelable: true }));
            }"""
        )
        page.wait_for_selector("#jigsaw-image-file-preview:not([hidden])")
        assert page.inner_text("#jigsaw-image-file-name") == "dropped.png"
        page.click("#jigsaw-image-file-remove")
        assert page.locator("#jigsaw-image-file-preview").is_hidden()
        assert page.locator("#jigsaw-images-table-body tr", has_text="untagged").count() >= 1
        assert page.locator("#jigsaw-images-table-body tr [data-image-edit]").count() >= 1
        assert page.locator("#jigsaw-images-table-body tr a", has_text="Open original").count() >= 1

        page.set_input_files(
            "#image-library-files",
            [
                {
                    "name": "bulk-one.png",
                    "mimeType": "image/png",
                    "buffer": png_bytes(b"\x89PNG\r\n\x1a\n") + (b"a" * 4096),
                },
                {
                    "name": "bulk-two.png",
                    "mimeType": "image/png",
                    "buffer": png_bytes(b"\x89PNG\r\n\x1a\n") + (b"b" * 4096),
                },
            ],
        )
        page.select_option("#image-library-tag", "Completed")
        page.click("#image-library-upload-form button[type='submit']")
        page.wait_for_selector("text=Image library upload complete. Added 2 image(s), skipped 0.")

        completed_filter = page.locator(
            "#image-library-tag-filters .govuk-checkboxes__item", has_text="Completed"
        ).locator("input")
        completed_filter.check()
        page.wait_for_selector("#image-library-table-body tr")
        assert page.locator("#image-library-table-body tr", has_text="bulk-one.png").count() >= 1
        assert page.locator("#image-library-table-body tr", has_text="bulk-two.png").count() >= 1
        assert page.locator("#image-library-table-body tr", has_text="Completed").count() >= 2
        assert page.locator("#image-library-table-body tr [data-image-edit]").count() >= 1
        assert page.locator("#image-library-table-body tr a", has_text="Open original").count() >= 1

        bulk_two_row = page.locator("#image-library-table-body tr", has_text="bulk-two.png")
        bulk_two_row.locator("select[data-image-tag-select]").select_option("Box side")
        bulk_two_row.locator("button[data-image-tag-set]").click()
        page.wait_for_selector("text=Image tagged as Box side.")

        box_side_filter = page.locator(
            "#image-library-tag-filters .govuk-checkboxes__item", has_text="Box side"
        ).locator("input")
        box_side_filter.check()
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-two.png'):has-text('Box side')")

        bulk_one_row = page.locator("#image-library-table-body tr", has_text="bulk-one.png")
        bulk_one_row.locator("select[data-image-assign-select]").select_option(jigsaw_option_value)
        bulk_one_row.locator("button[data-image-assign]").click()
        page.wait_for_selector("text=Image assigned to jigsaw.")
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-one.png'):has-text('UI Smoke Puzzle')")

        page.uncheck("#image-library-filter-assigned")
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-two.png')")
        assert page.locator("#image-library-table-body tr", has_text="bulk-one.png").count() == 0

        page.check("#image-library-filter-assigned")
        page.uncheck("#image-library-filter-unassigned")
        page.evaluate(
            """() => {
                document
                  .querySelectorAll('#image-library-tag-filters input[type="checkbox"]')
                  .forEach((checkbox) => {
                    if (!checkbox.checked) {
                      checkbox.checked = true;
                      checkbox.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                  });
            }"""
        )
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-one.png')")
        assert page.locator("#image-library-table-body tr", has_text="bulk-two.png").count() == 0

        page.check("#image-library-filter-unassigned")
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-one.png')")

        box_side_filter.uncheck()
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-one.png')")
        assert page.locator("#image-library-table-body tr", has_text="bulk-two.png").count() == 0
        box_side_filter.check()
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-two.png')")

        page.click("#collection-tab-jigsaws")
        page.wait_for_selector("#collection-jigsaws-panel:not([hidden])")
        assert page.locator("#jigsaws-table-body tr [data-image-edit]").count() >= 1

        jigsaw_row = page.locator("#jigsaws-table-body tr", has_text="UI Smoke Puzzle")
        jigsaw_row.locator("button[data-jigsaw-images-toggle]").click()
        page.wait_for_selector("#jigsaws-table-body tr.app-jigsaw-images-row button[data-jigsaw-image-detach]")
        page.locator("#jigsaws-table-body tr.app-jigsaw-images-row button[data-jigsaw-image-detach]").first.click()
        page.wait_for_selector("text=Image detached from jigsaw.")

        jigsaw_row.locator("button[data-jigsaw-image-detach]").click()
        page.wait_for_selector("text=Image detached from jigsaw.")
        page.click("#collection-tab-images")
        page.wait_for_selector("#collection-images-panel:not([hidden])")
        page.wait_for_selector("#image-library-table-body tr:has-text('bulk-one.png'):has-text('unassigned')")

        page.evaluate(
            """() => {
                const unassigned = document.querySelector('#image-browser-filter-unassigned');
                if (unassigned) {
                    unassigned.checked = false;
                    unassigned.dispatchEvent(new Event('change', { bubbles: true }));
                }
            }"""
        )

        page.click("#collection-tab-image-browser")
        page.wait_for_selector("#collection-image-browser-panel:not([hidden])")
        page.wait_for_selector("#image-browser-modal:not([hidden])")
        assert page.locator("#image-browser-assign-previous").is_visible()
        assert page.locator("#image-browser-assign-next").is_visible()
        # AI is disabled in this config (Simple Mode), so the AI "Create jigsaw" control stays hidden.
        # It only appeared visible before because the fake image bytes failed to load.
        page.wait_for_selector("#image-browser-status:has-text('bulk-one.png')")
        assert page.locator("#image-browser-create-jigsaw").is_hidden()
        assert page.locator("#image-browser-delete").is_visible()
        assert page.locator("#image-browser-crop-mode").is_visible()
        assert page.locator("#image-browser-ai-accept").count() == 1
        assert page.locator("#image-browser-ai-reject").count() == 1
        assert page.locator("#image-browser-crop-mode option[value='rectangle']").count() == 1
        assert page.locator("#image-browser-crop-mode option[value='perspective']").count() == 1

        page.select_option("#image-browser-crop-mode", "rectangle")
        assert page.locator("#image-browser-crop-mode").input_value() == "rectangle"
        page.click("#image-browser-crop-toggle")
        page.click("#image-browser-crop-toggle")

        page.select_option("#image-browser-crop-mode", "perspective")
        assert page.locator("#image-browser-crop-mode").input_value() == "perspective"
        page.click("#image-browser-crop-toggle")
        page.click("#image-browser-crop-toggle")

        page.once("dialog", lambda dialog: dialog.accept())
        with page.expect_response(
            lambda response: response.request.method == "DELETE"
            and "/api/v1/image-library/images/" in response.url
        ) as delete_response_info:
            page.click("#image-browser-delete")
        assert delete_response_info.value.status == 200
        if page.locator("#image-browser-modal").is_visible():
            page.keyboard.press("Escape")
            page.wait_for_selector("#image-browser-modal", state="hidden")

        page.click("#collection-tab-diary")
        page.wait_for_selector("#collection-diary-panel:not([hidden])")
        # The entry form stays hidden until the composer is opened.
        page.click("#diary-entry-open")
        page.wait_for_selector("#diary-entry-form:not([hidden])")
        page.select_option("#diary-jigsaw-id", jigsaw_option_value)
        calendar_completion_value = page.evaluate(
            """() => {
                const now = new Date();
                const year = String(now.getFullYear());
                const month = String(now.getMonth() + 1).padStart(2, '0');
                return `${year}-${month}-15T12:00`;
            }"""
        )
        page.fill("#diary-completed-at", calendar_completion_value)
        page.select_option("#diary-difficulty", "4")
        page.fill("#diary-notes", "UI diary entry")
        page.click("#diary-entry-form button[type='submit']")
        page.wait_for_selector("text=Diary entry added.")
        page.wait_for_selector("#diary-entries-table-body tr:has-text('UI diary entry')")
        diary_row = page.locator("#diary-entries-table-body tr", has_text="UI diary entry")
        diary_row.locator("button[data-diary-edit]").click()
        page.fill("#diary-notes", "UI diary entry edited")
        page.select_option("#diary-difficulty", "5")
        page.click("#diary-entry-submit")
        page.wait_for_selector("text=Diary entry updated.")
        page.wait_for_selector("#diary-entries-table-body tr:has-text('UI diary entry edited'):has-text('5')")

        page.click("#diary-view-calendar")
        page.wait_for_selector("#diary-calendar-region:not([hidden])")
        assert page.locator("#diary-calendar-grid .app-diary-calendar-day").count() == 42
        assert page.locator("#diary-calendar-grid .app-diary-calendar-day--has-entry").count() >= 1
        day_15_with_entry = page.locator(
            "#diary-calendar-grid .app-diary-calendar-day.app-diary-calendar-day--has-entry:not(.app-diary-calendar-day--outside-month)",
            has=page.locator(".app-diary-calendar-day__number", has_text="15"),
        )
        assert day_15_with_entry.count() >= 1
        assert day_15_with_entry.first.locator(".app-thumbnail-trigger").count() >= 1
        assert day_15_with_entry.first.locator(".app-diary-calendar-day__meta", has_text="UI Smoke Puzzle").count() >= 1
        diary_calendar_summary = (page.locator("#diary-calendar-summary").text_content() or "").strip().lower()
        assert "completion" in diary_calendar_summary
        initial_month_label = (page.locator("#diary-calendar-month-label").text_content() or "").strip()
        page.click("#diary-calendar-next")
        next_month_label = (page.locator("#diary-calendar-month-label").text_content() or "").strip()
        assert next_month_label and next_month_label != initial_month_label
        page.click("#diary-calendar-today")
        assert (page.locator("#diary-calendar-month-label").text_content() or "").strip() == initial_month_label
        page.click("#diary-view-list")
        page.wait_for_selector("#diary-list-region:not([hidden])")

        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#diary-entries-table-body tr", has_text="UI diary entry edited").locator("button[data-diary-delete]").click()
        page.wait_for_selector("text=Diary entry deleted.")
        assert page.locator("#diary-entries-table-body tr", has_text="UI diary entry edited").count() == 0

        page.click("#collection-tab-jigsaws")
        page.wait_for_selector("#collection-jigsaws-panel:not([hidden])")
        last_completed_text = (
            page.locator("#jigsaws-table-body tr", has_text="UI Smoke Puzzle").locator("td").nth(3).inner_text().strip()
        )
        assert last_completed_text != "-"
        assert ":" not in last_completed_text

        page.locator("#jigsaws-table-body tr", has_text="UI Smoke Puzzle").locator("button[data-jigsaw-edit]").click()
        assert page.locator("#jigsaw-edit-form").is_visible()
        page.click("#jigsaw-edit-cancel")
        assert page.locator("#jigsaw-edit-form").is_hidden()

        page.locator("#jigsaws-table-body tr", has_text="UI Smoke Puzzle").locator("button[data-jigsaw-edit]").click()
        page.fill("#edit-jigsaw-title", "UI Smoke Puzzle Updated")
        page.fill("#edit-jigsaw-piece-count", "650")
        page.fill("#edit-jigsaw-condition", "excellent")
        page.select_option("#edit-jigsaw-status", "maintenance")
        page.fill("#edit-jigsaw-tags", "ui,updated")
        page.click("#jigsaw-edit-form button[type='submit']")
        page.wait_for_selector("text=Jigsaw updated.")
        page.wait_for_selector("text=UI Smoke Puzzle Updated")
        page.click("#workspace-tab-activity-log")
        page.wait_for_selector("#audit-section:not([hidden])")
        page.wait_for_selector("#audit-table-body tr")

        page.click("#logout-button")
        page.wait_for_selector("text=Signed out.")
        assert page.locator("#jigsaws-section").is_visible()
        assert page.locator("#users-section").is_hidden()
        assert page.locator("#sign-in-header-controls").is_visible()
        assert page.locator("#sign-out-controls").is_hidden()
        assert page.locator("#auth-dialog-backdrop").is_hidden()

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")
        page.fill("#login-email", "admin@example.com")
        page.fill("#login-password", "AdminPassword456!")
        page.click("#login-form button[type='submit']")
        page.wait_for_selector("text=Signed in successfully.")

        browser.close()


@pytest.mark.functional
@pytest.mark.ui
def test_stfd_only_mode_hides_local_credentials_in_modal(ui_server_stfd_only):
    with playwright_sync_api.sync_playwright() as playwright:
        browser = None
        try:
            browser = playwright.chromium.launch(headless=True)
        except Exception as error:  # pragma: no cover
            pytest.skip(f"Playwright browser unavailable: {error}")

        page = browser.new_page()
        page.goto(ui_server_stfd_only, wait_until="networkidle")

        page.click("#login-open-button")
        page.wait_for_selector("#auth-dialog-backdrop:not([hidden])")

        assert page.locator("#auth-credentials-wrap").is_hidden()
        assert page.locator("#stfd-login-button").is_hidden()
        assert page.locator("#login-form button[type='submit']").inner_text().strip() == "Sign in with STFD"

        browser.close()
