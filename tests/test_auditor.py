"""Unit tests for EU Anti-Greenwashing (EmpCo / ECGT) Website Compliance Auditor."""

from __future__ import annotations

import json
import unittest

from src.auditor import audit_html, discover_sustainability_links, normalize_url


class TestEmpCoGreenwashingAuditor(unittest.TestCase):
    def test_clean_non_green_site_scores_100(self) -> None:
        html = """
        <html><body>
          <h1>Nordic Coffee Roasters</h1>
          <p>Freshly roasted Arabica beans shipped every Monday from Copenhagen. 250g whole bean bags.</p>
        </body></html>
        """
        report = audit_html("https://coffee.example.dk", html)
        self.assertEqual(report["compliance_score"], 100)
        self.assertEqual(report["grade"], "A")
        self.assertEqual(report["findings_count"], 0)
        self.assertFalse(report["offset_neutrality_risk"])

    def test_offset_based_carbon_neutral_claim_is_critical(self) -> None:
        html = """
        <html><body>
          <h1>100% Carbon Neutral Delivery</h1>
          <p>Every order is climate neutral because we offset 100% of emissions through tree planting and verified carbon credits.</p>
          <p>Shop our eco-friendly fashion collection today.</p>
        </body></html>
        """
        report = audit_html("https://shop.example.eu", html, compact_output=False)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("EMPCO_4C_OFFSET_CARBON_NEUTRAL_BAN", codes)
        self.assertIn("EMPCO_4A_GENERIC_GREEN_CLAIM_UNSUBSTANTIATED", codes)
        self.assertTrue(report["offset_neutrality_risk"])
        self.assertEqual(report["compliance_score"], 30)
        self.assertEqual(report["grade"], "F")
        self.assertIn("details", report)

    def test_german_generic_claim_with_recognized_certification_on_linked_page(self) -> None:
        html = """
        <html><body>
          <h1>Unsere umweltfreundliche Baumwolljacke</h1>
          <p>Entdecken Sie nachhaltige Mode für jeden Tag.</p>
          <a href="/nachhaltigkeit">Nachhaltigkeit & Zertifikate</a>
        </body></html>
        """
        esg_html = """
        <html><body>
          <h1>Zertifizierungen</h1>
          <p>Alle Textilien tragen das EU Ecolabel und sind GOTS certified sowie OEKO-TEX Standard 100 geprüft.</p>
        </body></html>
        """
        links = discover_sustainability_links("https://mode.example.de", html)
        self.assertEqual(links, ["https://mode.example.de/nachhaltigkeit"])

        report = audit_html(
            "https://mode.example.de",
            html,
            sustainability_pages=[{"url": "https://mode.example.de/nachhaltigkeit", "html": esg_html}],
        )
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("EMPCO_4A_GENERIC_CLAIM_VERIFY_SCOPE", codes)
        self.assertNotIn("EMPCO_4A_GENERIC_GREEN_CLAIM_UNSUBSTANTIATED", codes)
        self.assertIn("EU Ecolabel", report["recognized_certifications_found"])
        self.assertEqual(report["compliance_score"], 90)
        self.assertEqual(report["grade"], "A")

    def test_unverified_self_created_eco_badge_flagged(self) -> None:
        html = """
        <html><body>
          <h1>Organic Soap Bar</h1>
          <img src="/assets/our-green-seal.png" alt="Our In-House Eco Badge Certified" />
          <p>Gentle daily cleansing bar made in France.</p>
        </body></html>
        """
        report = audit_html("https://soap.example.fr", html)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("EMPCO_2A_UNVERIFIED_SUSTAINABILITY_LABEL", codes)
        self.assertEqual(report["suspect_eco_badges_count"], 1)
        self.assertEqual(report["compliance_score"], 80)

    def test_future_net_zero_pledge_without_substantiation(self) -> None:
        html = """
        <html><body>
          <h1>Our Mission</h1>
          <p>We pledge to become Net Zero by 2035 across all European operations.</p>
        </body></html>
        """
        report = audit_html("https://corp.example.eu", html)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("EMPCO_6_2D_UNVERIFIED_FUTURE_PLEDGE", codes)
        self.assertTrue(report["future_pledges_found"])
        self.assertEqual(report["compliance_score"], 85)

    def test_future_pledge_with_sbti_verification_passes(self) -> None:
        html = """
        <html><body>
          <h1>Climate Transition Plan</h1>
          <p>We commit to Net Zero by 2040 with interim targets validated by the Science Based Targets initiative (SBTi) and independent third-party assurance.</p>
        </body></html>
        """
        report = audit_html("https://verified.example.eu", html)
        codes = {f["code"] for f in report["findings"]}
        self.assertNotIn("EMPCO_6_2D_UNVERIFIED_FUTURE_PLEDGE", codes)
        self.assertEqual(report["compliance_score"], 100)

    def test_legal_baseline_presented_as_feature(self) -> None:
        html = """
        <html><body>
          <h1>Luxury Face Cream</h1>
          <p>Proudly CFC-free and not tested on animals — choose our caring brand.</p>
        </body></html>
        """
        report = audit_html("https://beauty.example.eu", html)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("EMPCO_10A_LEGAL_BASELINE_AS_FEATURE", codes)
        self.assertEqual(report["compliance_score"], 90)

    def test_compact_output_stays_low_token_and_normalize_url(self) -> None:
        html = '<html><body><div id="root"></div><script src="/app.js"></script></body></html>'
        report = audit_html("https://spa.example.eu", html, compact_output=True)
        self.assertLess(len(json.dumps(report)), 2000)
        self.assertEqual(normalize_url("example.eu"), "https://example.eu")


if __name__ == "__main__":
    unittest.main()
