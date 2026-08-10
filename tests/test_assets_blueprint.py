import importlib
import unittest

from flask import Blueprint


ASSET_ROUTE_CONTRACT = {
    ("/assets/template.zip", frozenset({"GET"}), "assets_template_download"),
    ("/assets/list", frozenset({"GET"}), "assets_list"),
    ("/assets/generate-rpg-background", frozenset({"POST"}), "assets_generate_rpg_background"),
    ("/assets/generate-rpg-background/poll", frozenset({"GET"}), "assets_generate_rpg_background_poll"),
    ("/assets/restore-reference-background", frozenset({"POST"}), "assets_restore_reference_background"),
    ("/assets/restore-last-generated-background", frozenset({"POST"}), "assets_restore_last_generated_background"),
    ("/assets/home-favorites/list", frozenset({"GET"}), "assets_home_favorites_list"),
    ("/assets/home-favorites/file/<path:filename>", frozenset({"GET"}), "assets_home_favorites_file"),
    ("/assets/home-favorites/save-current", frozenset({"POST"}), "assets_home_favorites_save_current"),
    ("/assets/home-favorites/delete", frozenset({"POST"}), "assets_home_favorites_delete"),
    ("/assets/home-favorites/apply", frozenset({"POST"}), "assets_home_favorites_apply"),
    ("/assets/auth", frozenset({"POST"}), "assets_auth"),
    ("/assets/auth/status", frozenset({"GET"}), "assets_auth_status"),
    ("/assets/positions", frozenset({"GET"}), "assets_positions_get"),
    ("/assets/positions", frozenset({"POST"}), "assets_positions_set"),
    ("/assets/defaults", frozenset({"GET"}), "assets_defaults_get"),
    ("/assets/defaults", frozenset({"POST"}), "assets_defaults_set"),
    ("/config/gemini", frozenset({"GET"}), "gemini_config_get"),
    ("/config/gemini", frozenset({"POST"}), "gemini_config_set"),
    ("/assets/restore-default", frozenset({"POST"}), "assets_restore_default"),
    ("/assets/restore-prev", frozenset({"POST"}), "assets_restore_prev"),
    ("/assets/upload", frozenset({"POST"}), "assets_upload"),
}


class AssetsBlueprintContractTests(unittest.TestCase):
    def test_exports_assets_blueprint(self):
        module = importlib.import_module("routes.assets")
        self.assertIsInstance(module.assets_blueprint, Blueprint)

    def test_registration_preserves_routes_methods_and_endpoints(self):
        from app import app

        actual = {
            (rule.rule, frozenset(rule.methods - {"HEAD", "OPTIONS"}), rule.endpoint)
            for rule in app.url_map.iter_rules()
            if rule.rule.startswith("/assets/") or rule.rule == "/config/gemini"
        }

        self.assertIn("assets", app.blueprints)
        self.assertEqual(actual, ASSET_ROUTE_CONTRACT)

    def test_unauthenticated_asset_editor_contract(self):
        import routes.assets as assets
        from app import app

        client = app.test_client()
        protected_requests = [
            ("post", "/assets/generate-rpg-background"),
            ("get", "/assets/generate-rpg-background/poll"),
            ("post", "/assets/restore-reference-background"),
            ("post", "/assets/restore-last-generated-background"),
            ("get", "/assets/home-favorites/list"),
            ("get", "/assets/home-favorites/file/missing.webp"),
            ("post", "/assets/home-favorites/save-current"),
            ("post", "/assets/home-favorites/delete"),
            ("post", "/assets/home-favorites/apply"),
            ("get", "/assets/positions"),
            ("post", "/assets/positions"),
            ("get", "/assets/defaults"),
            ("post", "/assets/defaults"),
            ("get", "/config/gemini"),
            ("post", "/config/gemini"),
            ("post", "/assets/restore-default"),
            ("post", "/assets/restore-prev"),
            ("post", "/assets/upload"),
        ]

        expected_json = {
            "ok": False,
            "code": "UNAUTHORIZED",
            "msg": "Asset editor auth required",
        }
        for method, path in protected_requests:
            with self.subTest(method=method, path=path):
                response = getattr(client, method)(path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.get_json(), expected_json)

        auth_status = client.get("/assets/auth/status")
        self.assertEqual(auth_status.status_code, 200)
        self.assertEqual(
            auth_status.get_json(),
            {
                "ok": True,
                "authed": False,
                "drawer_default_pass": assets.ASSET_DRAWER_PASS_DEFAULT == "1234",
            },
        )

    def test_asset_reads_use_the_project_paths(self):
        import routes.assets as assets
        from app import ROOT_DIR, app

        self.assertEqual(assets.ROOT_DIR, ROOT_DIR)

        client = app.test_client()
        listing = client.get("/assets/list")
        self.assertEqual(listing.status_code, 200)
        self.assertTrue(listing.get_json()["ok"])

        with client.session_transaction() as flask_session:
            flask_session["asset_editor_authed"] = True

        for path in ("/assets/positions", "/assets/defaults", "/config/gemini"):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.get_json()["ok"])


if __name__ == "__main__":
    unittest.main()
