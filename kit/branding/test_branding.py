"""Regression checks for localized application branding."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/install_branding.py'


class BrandingTextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('branding', SCRIPT)
        cls.branding = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.branding)

    def test_localized_names(self):
        src = '''<resources>
        <string name="app_name">Firefox Fenix</string>
        <string name="onboarding_welcome_to_firefox">歡迎使用Firefox</string>
        <string name="onboarding_preferences_dialog_title">Pomóż nam ulepszać Firefoksa</string>
        <string name="firefox_labs_title">Firefox Labs</string>
        <string name="default_browser_experiment_card_text">Open in Firefox.</string>
        <string name="nova_onboarding_tou_body_line_1_link_text">Firefox Terms of Use</string>
        <string name="sign_in_instructions">Open Firefox at firefox.com/pair</string>
        <string name="firefox_suggest_header">Firefox Suggest</string>
        <string name="preferences_marketing_data_description_4">Share Firefox usage with Mozilla</string>
        </resources>'''
        out = self.branding.rebrand_strings(src)
        self.assertIn('歡迎使用Цифролис', out)
        self.assertIn('Pomóż nam ulepszać Цифролис', out)
        self.assertIn('Цифролис Labs', out)
        self.assertIn('Open in Цифролис.', out)
        self.assertIn('Firefox Terms of Use', out)
        self.assertIn('Open Firefox at firefox.com/pair', out)
        self.assertIn('Firefox Suggest', out)
        self.assertIn('Share Firefox usage with Mozilla', out)
        self.assertNotIn('Firefox Fenix', out)
        self.assertEqual(list(self.branding.audit_strings(out)), [])

    def test_unknown_brand_is_reported(self):
        src = '<resources><string name="future_feature">Firefox</string></resources>'
        self.assertEqual(list(self.branding.audit_strings(src)), [('future_feature', 'Firefox')])
