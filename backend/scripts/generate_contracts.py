"""Generate synthetic, fictional contract PDFs for the demo.

All companies, people and terms are invented. Terms are deliberately varied
across contracts (liability caps, notice periods, governing law, ...) so that
comparison questions have interesting, checkable answers.

Run:  uv run python scripts/generate_contracts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import settings  # noqa: E402

# Each contract: metadata + list of sections; each section is
# (title, [(clause_title, clause_text), ...]).
CONTRACTS: list[dict] = [
    {
        "file": "MSA-001_Helios_Brightwater.pdf",
        "title": "MASTER SERVICES AGREEMENT",
        "ref": "MSA-001",
        "date": "March 1, 2025",
        "preamble": (
            "This Master Services Agreement (the \"Agreement\") is entered into as of March 1, 2025 "
            "(the \"Effective Date\") by and between Helios Data Systems, Inc., a Delaware corporation "
            "(\"Provider\"), and Brightwater Retail Group LLC, a New York limited liability company "
            "(\"Customer\")."
        ),
        "sections": [
            ("DEFINITIONS", [
                ("Services", "\"Services\" means the data engineering, analytics and managed reporting services described in each Statement of Work executed under this Agreement."),
                ("Statement of Work", "\"Statement of Work\" or \"SOW\" means a document signed by both parties that describes specific Services, deliverables, timelines and Fees."),
                ("Fees", "\"Fees\" means the amounts payable by Customer for the Services as set out in the applicable SOW."),
            ]),
            ("TERM AND TERMINATION", [
                ("Term", "This Agreement commences on the Effective Date and continues for an initial term of three (3) years. Thereafter it renews automatically for successive one (1) year renewal terms unless either party gives written notice of non-renewal at least sixty (60) days before the end of the then-current term."),
                ("Termination for Convenience", "Customer may terminate this Agreement or any SOW for convenience upon ninety (90) days' prior written notice to Provider. Customer shall pay for all Services performed up to the effective date of termination."),
                ("Termination for Cause", "Either party may terminate this Agreement upon written notice if the other party materially breaches this Agreement and fails to cure such breach within thirty (30) days after receiving written notice describing the breach."),
                ("Effect of Termination", "Upon termination, Provider shall deliver all completed and in-progress deliverables to Customer and return or destroy Customer Confidential Information within thirty (30) days."),
            ]),
            ("FEES AND PAYMENT", [
                ("Invoicing", "Provider shall invoice Customer monthly in arrears for Services performed during the preceding month."),
                ("Payment Terms", "Customer shall pay each undisputed invoice within thirty (30) days of receipt (net 30)."),
                ("Late Payment", "Undisputed amounts not paid when due accrue interest at the rate of one and one-half percent (1.5%) per month or the maximum rate permitted by law, whichever is lower."),
                ("Price Adjustments", "Provider may increase its rates no more than once per contract year, by no more than five percent (5%), upon sixty (60) days' written notice."),
            ]),
            ("CONFIDENTIALITY", [
                ("Obligations", "Each party shall hold the other party's Confidential Information in strict confidence, use it solely to perform or receive the Services, and disclose it only to employees and contractors with a need to know who are bound by written obligations at least as protective as this Section."),
                ("Duration", "The obligations in this Section survive for five (5) years after termination of this Agreement, except that obligations regarding trade secrets survive for so long as the information remains a trade secret."),
            ]),
            ("INTELLECTUAL PROPERTY", [
                ("Deliverables", "Upon full payment of the applicable Fees, all deliverables created specifically for Customer under an SOW are owned by Customer."),
                ("Provider Materials", "Provider retains all rights in its pre-existing tools, libraries and know-how (\"Provider Materials\") and grants Customer a perpetual, non-exclusive, royalty-free license to use any Provider Materials incorporated into the deliverables."),
            ]),
            ("INDEMNIFICATION", [
                ("Provider Indemnity", "Provider shall defend and indemnify Customer against any third-party claim alleging that the deliverables infringe any United States patent, copyright or trademark, or misappropriate any trade secret."),
                ("Customer Indemnity", "Customer shall defend and indemnify Provider against any third-party claim arising from data or materials supplied by Customer."),
            ]),
            ("LIMITATION OF LIABILITY", [
                ("Cap on Liability", "Except for the excluded claims listed below, each party's total aggregate liability arising out of this Agreement shall not exceed the total Fees paid or payable by Customer in the twelve (12) months preceding the event giving rise to the claim."),
                ("Exclusion of Damages", "Neither party shall be liable for any indirect, incidental, special, consequential or punitive damages, or for lost profits or revenue, even if advised of their possibility."),
                ("Excluded Claims", "The cap on liability does not apply to a party's indemnification obligations, breach of confidentiality, or gross negligence or wilful misconduct."),
            ]),
            ("GOVERNING LAW AND DISPUTES", [
                ("Governing Law", "This Agreement is governed by the laws of the State of New York, without regard to its conflict of laws principles."),
                ("Venue", "The state and federal courts located in New York County, New York have exclusive jurisdiction over any dispute arising out of this Agreement."),
            ]),
        ],
    },
    {
        "file": "MSA-002_Kestrel_Helios.pdf",
        "title": "MASTER SERVICES AGREEMENT",
        "ref": "MSA-002",
        "date": "June 15, 2025",
        "preamble": (
            "This Master Services Agreement (the \"Agreement\") is made on June 15, 2025 between "
            "Kestrel Logistics Ltd., a company incorporated in England and Wales (\"Client\"), and "
            "Helios Data Systems, Inc., a Delaware corporation (\"Supplier\")."
        ),
        "sections": [
            ("DEFINITIONS", [
                ("Services", "\"Services\" means the route-optimisation software implementation and support services described in the Order Forms."),
                ("Order Form", "\"Order Form\" means an ordering document signed by both parties that references this Agreement."),
            ]),
            ("TERM AND TERMINATION", [
                ("Term", "This Agreement begins on the date above and continues for two (2) years. It does not renew automatically; any extension must be agreed in writing."),
                ("Termination for Convenience", "Either party may terminate this Agreement for convenience by giving the other party thirty (30) days' written notice."),
                ("Termination for Cause", "Either party may terminate immediately by written notice if the other party commits a material breach that is not remedied within fifteen (15) days of written notice, or becomes insolvent."),
                ("Transition Assistance", "For up to ninety (90) days after termination, Supplier shall provide reasonable transition assistance at its then-current rates."),
            ]),
            ("FEES AND PAYMENT", [
                ("Payment Terms", "Client shall pay invoices within forty-five (45) days of the invoice date (net 45)."),
                ("Late Payment", "Late payments bear interest at four percent (4%) per annum above the Bank of England base rate."),
                ("Currency", "All Fees are stated and payable in pounds sterling (GBP) and are exclusive of VAT."),
            ]),
            ("SERVICE LEVELS", [
                ("Response Times", "Supplier shall respond to Severity 1 incidents within one (1) hour and Severity 2 incidents within four (4) business hours."),
                ("Service Credits", "If Supplier misses the Severity 1 response time more than twice in a calendar month, Client is entitled to a service credit of five percent (5%) of that month's support Fees."),
            ]),
            ("CONFIDENTIALITY", [
                ("Obligations", "Each party shall keep the other party's Confidential Information confidential and shall not use it except to perform its obligations under this Agreement."),
                ("Duration", "These obligations continue for three (3) years after the end of this Agreement."),
            ]),
            ("DATA PROTECTION", [
                ("Processing", "To the extent Supplier processes personal data on behalf of Client, it shall do so only on Client's documented instructions and in accordance with the UK GDPR and the Data Protection Act 2018."),
                ("Breach Notification", "Supplier shall notify Client without undue delay, and in any event within forty-eight (48) hours, after becoming aware of a personal data breach."),
            ]),
            ("LIMITATION OF LIABILITY", [
                ("Cap on Liability", "Each party's total liability under or in connection with this Agreement, whether in contract, tort or otherwise, shall not exceed one million US dollars (USD 1,000,000) in aggregate."),
                ("Exclusions", "Neither party shall be liable for loss of profits, loss of business, or any indirect or consequential loss."),
                ("Unlimited Liability", "Nothing in this Agreement limits liability for death or personal injury caused by negligence, fraud, or breach of the Data Protection clause."),
            ]),
            ("GOVERNING LAW AND DISPUTES", [
                ("Governing Law", "This Agreement and any non-contractual obligations arising out of it are governed by the laws of England and Wales."),
                ("Arbitration", "Any dispute shall be finally resolved by arbitration under the LCIA Rules. The seat of arbitration is London and the language is English."),
            ]),
        ],
    },
    {
        "file": "NDA-001_Brightwater_Orion.pdf",
        "title": "MUTUAL NON-DISCLOSURE AGREEMENT",
        "ref": "NDA-001",
        "date": "January 10, 2025",
        "preamble": (
            "This Mutual Non-Disclosure Agreement (the \"Agreement\") is entered into as of January 10, 2025 "
            "between Brightwater Retail Group LLC (\"Brightwater\") and Orion Health Partners, Inc. "
            "(\"Orion\"), each a \"Party\", in connection with evaluating a potential loyalty-programme partnership "
            "(the \"Purpose\")."
        ),
        "sections": [
            ("CONFIDENTIAL INFORMATION", [
                ("Definition", "\"Confidential Information\" means any non-public business, technical or financial information disclosed by one Party to the other, whether orally or in writing, that is marked confidential or would reasonably be understood to be confidential."),
                ("Exclusions", "Confidential Information does not include information that is or becomes public through no fault of the receiving Party, was known to the receiving Party before disclosure, or is independently developed without use of the disclosing Party's information."),
            ]),
            ("OBLIGATIONS", [
                ("Use and Disclosure", "The receiving Party shall use Confidential Information solely for the Purpose and shall not disclose it to any third party other than its advisers who are bound by confidentiality duties."),
                ("Standard of Care", "The receiving Party shall protect Confidential Information using at least the same degree of care it uses for its own confidential information, and no less than reasonable care."),
                ("Compelled Disclosure", "If required by law to disclose Confidential Information, the receiving Party shall give the disclosing Party prompt written notice, where legally permitted, so that it may seek a protective order."),
            ]),
            ("TERM", [
                ("Term", "This Agreement remains in effect for two (2) years from the Effective Date. Either Party may terminate it earlier on thirty (30) days' written notice."),
                ("Survival", "The confidentiality obligations survive for three (3) years after expiry or termination of this Agreement."),
            ]),
            ("RETURN OF MATERIALS", [
                ("Return or Destruction", "Within fifteen (15) days of a written request, the receiving Party shall return or destroy all Confidential Information and certify the destruction in writing."),
            ]),
            ("REMEDIES", [
                ("Injunctive Relief", "Each Party acknowledges that a breach may cause irreparable harm for which monetary damages would be inadequate, and that the disclosing Party may seek injunctive relief without posting a bond."),
            ]),
            ("GOVERNING LAW", [
                ("Governing Law", "This Agreement is governed by the laws of the State of Delaware. The courts of Wilmington, Delaware have exclusive jurisdiction."),
            ]),
        ],
    },
    {
        "file": "NDA-002_LumenPay_Helios.pdf",
        "title": "ONE-WAY NON-DISCLOSURE AGREEMENT",
        "ref": "NDA-002",
        "date": "September 2, 2025",
        "preamble": (
            "This One-Way Non-Disclosure Agreement is made as of September 2, 2025 by Lumen Pay Technologies, Inc. "
            "(\"Discloser\") and Helios Data Systems, Inc. (\"Recipient\") so that Recipient may assess a "
            "fraud-analytics integration project (the \"Project\")."
        ),
        "sections": [
            ("CONFIDENTIAL INFORMATION", [
                ("Definition", "\"Confidential Information\" means all information disclosed by Discloser to Recipient relating to the Project, including source code, fraud-scoring models, transaction data samples and pricing."),
            ]),
            ("RECIPIENT OBLIGATIONS", [
                ("Non-Use", "Recipient shall use Confidential Information only to evaluate the Project and for no other purpose."),
                ("Security", "Recipient shall store transaction data samples only in encrypted form on systems that meet PCI DSS requirements and shall not attempt to re-identify any individual."),
                ("No Reverse Engineering", "Recipient shall not reverse engineer, decompile or disassemble any software or models provided by Discloser."),
            ]),
            ("TERM AND SURVIVAL", [
                ("Term", "This Agreement continues for one (1) year from its effective date."),
                ("Survival", "Recipient's obligations survive for five (5) years after the end of the term, and with respect to trade secrets, for as long as the information remains a trade secret under applicable law."),
            ]),
            ("NON-SOLICITATION", [
                ("Employees", "For twelve (12) months after the effective date, Recipient shall not directly solicit for employment any employee of Discloser with whom it had contact in connection with the Project, provided that general advertisements are not a breach."),
            ]),
            ("REMEDIES", [
                ("Liquidated Damages", "If Recipient discloses transaction data samples in breach of this Agreement, Recipient shall pay Discloser liquidated damages of two hundred fifty thousand US dollars (USD 250,000) per incident, which the parties agree is a reasonable pre-estimate of loss."),
                ("Injunctive Relief", "Discloser is entitled to seek injunctive relief in addition to any other remedy."),
            ]),
            ("GOVERNING LAW", [
                ("Governing Law", "This Agreement is governed by the laws of the State of California. Any action shall be brought in the courts of San Francisco County, California."),
            ]),
        ],
    },
    {
        "file": "SAAS-001_Helios_Orion.pdf",
        "title": "SAAS SUBSCRIPTION AGREEMENT",
        "ref": "SAAS-001",
        "date": "April 20, 2025",
        "preamble": (
            "This SaaS Subscription Agreement (the \"Agreement\") is entered into as of April 20, 2025 between "
            "Helios Data Systems, Inc. (\"Helios\") and Orion Health Partners, Inc. (\"Subscriber\") for access "
            "to the Helios Insight analytics platform (the \"Platform\")."
        ),
        "sections": [
            ("SUBSCRIPTION", [
                ("Access Rights", "Helios grants Subscriber a non-exclusive, non-transferable right to access and use the Platform during the Subscription Term for its internal business purposes, for up to two hundred (200) named users."),
                ("Restrictions", "Subscriber shall not resell the Platform, use it to build a competing product, or exceed the licensed number of users."),
            ]),
            ("TERM AND TERMINATION", [
                ("Subscription Term", "The initial Subscription Term is twelve (12) months and renews automatically for successive twelve (12) month periods unless either party gives notice of non-renewal at least thirty (30) days before renewal."),
                ("Termination for Convenience", "After the initial Subscription Term, Subscriber may terminate for convenience on sixty (60) days' written notice. Prepaid Fees for the remaining period are not refundable."),
                ("Termination for Cause", "Either party may terminate on written notice if the other party materially breaches this Agreement and does not cure the breach within thirty (30) days."),
                ("Data Return", "For thirty (30) days after termination, Helios shall make Subscriber Data available for export in CSV format, after which Helios shall delete it."),
            ]),
            ("FEES", [
                ("Subscription Fees", "Subscriber shall pay annual subscription Fees of one hundred eighty thousand US dollars (USD 180,000), invoiced annually in advance."),
                ("Payment Terms", "Invoices are payable within thirty (30) days (net 30)."),
                ("Renewal Pricing", "Fees for any renewal term may increase by no more than seven percent (7%) over the prior term."),
            ]),
            ("SERVICE LEVEL AGREEMENT", [
                ("Availability", "Helios shall make the Platform available at least ninety-nine point nine percent (99.9%) of the time in each calendar month, excluding scheduled maintenance announced at least forty-eight (48) hours in advance."),
                ("Service Credits", "If monthly availability falls below 99.9%, Subscriber receives a credit of five percent (5%) of the monthly Fees; below 99.0%, ten percent (10%); and below 95.0%, twenty-five percent (25%). Service credits are Subscriber's sole remedy for availability failures."),
            ]),
            ("DATA PROTECTION AND SECURITY", [
                ("Protected Health Information", "Because Subscriber Data may include protected health information, the parties shall execute a Business Associate Agreement compliant with HIPAA, which is incorporated into this Agreement."),
                ("Security Measures", "Helios shall maintain SOC 2 Type II certification and encrypt Subscriber Data at rest using AES-256 and in transit using TLS 1.2 or higher."),
                ("Breach Notification", "Helios shall notify Subscriber of any security incident affecting Subscriber Data within seventy-two (72) hours of discovery."),
            ]),
            ("LIMITATION OF LIABILITY", [
                ("Cap on Liability", "Each party's aggregate liability under this Agreement shall not exceed two (2) times the Fees paid by Subscriber in the twelve (12) months preceding the claim."),
                ("Data Breach Super-Cap", "For claims arising from a breach of the Data Protection and Security section, Helios' aggregate liability shall not exceed five million US dollars (USD 5,000,000)."),
                ("Exclusion of Damages", "Neither party is liable for indirect, consequential or punitive damages or lost profits."),
            ]),
            ("GOVERNING LAW", [
                ("Governing Law", "This Agreement is governed by the laws of the State of Delaware, and the parties submit to the exclusive jurisdiction of the state and federal courts in Delaware."),
            ]),
        ],
    },
    {
        "file": "SUP-001_Cedar_Vantage.pdf",
        "title": "SUPPLY AGREEMENT",
        "ref": "SUP-001",
        "date": "February 3, 2025",
        "preamble": (
            "This Supply Agreement (the \"Agreement\") is entered into as of February 3, 2025 between Cedar "
            "Manufacturing Co., an Ohio corporation (\"Supplier\"), and Vantage Components GmbH, a company "
            "organised under the laws of Germany (\"Buyer\")."
        ),
        "sections": [
            ("SUPPLY OF PRODUCTS", [
                ("Products", "Supplier shall manufacture and supply precision aluminium housings (the \"Products\") in accordance with the specifications in Schedule A."),
                ("Forecasts", "Buyer shall provide a rolling six (6) month non-binding forecast each month. Purchase orders for the first two (2) months of each forecast are binding."),
                ("Minimum Purchase", "Buyer shall purchase at least ten thousand (10,000) units per calendar quarter."),
            ]),
            ("DELIVERY", [
                ("Delivery Terms", "Products are delivered DDP (Incoterms 2020) to Buyer's facility in Stuttgart, Germany. Title and risk pass to Buyer upon delivery."),
                ("Late Delivery", "If Supplier delivers late, Buyer is entitled to liquidated damages of one half of one percent (0.5%) of the price of the late Products for each full week of delay, up to a maximum of five percent (5%) of the price of those Products."),
            ]),
            ("PRICE AND PAYMENT", [
                ("Prices", "Prices are set out in Schedule B and are fixed for the first twelve (12) months. Thereafter prices may be adjusted annually in line with the published aluminium price index."),
                ("Payment Terms", "Buyer shall pay each invoice within sixty (60) days of delivery (net 60)."),
            ]),
            ("WARRANTY", [
                ("Product Warranty", "Supplier warrants that the Products will conform to the specifications and be free from defects in material and workmanship for twenty-four (24) months from delivery."),
                ("Remedies", "For non-conforming Products, Supplier shall, at Buyer's option, repair, replace or refund the price of the Products, and shall bear the costs of return shipping."),
            ]),
            ("FORCE MAJEURE", [
                ("Force Majeure Events", "Neither party is liable for delay or failure to perform caused by events beyond its reasonable control, including natural disasters, war, epidemics, or government action, provided it notifies the other party within five (5) business days."),
                ("Extended Force Majeure", "If a force majeure event continues for more than ninety (90) days, either party may terminate this Agreement on written notice."),
            ]),
            ("TERM AND TERMINATION", [
                ("Term", "This Agreement has an initial term of five (5) years and renews for successive two (2) year terms unless either party gives twelve (12) months' notice of non-renewal."),
                ("Termination for Cause", "Either party may terminate on written notice if the other party materially breaches this Agreement and fails to cure within forty-five (45) days."),
            ]),
            ("LIMITATION OF LIABILITY", [
                ("Cap on Liability", "Supplier's total liability under this Agreement shall not exceed one hundred percent (100%) of the amounts paid by Buyer for Products in the twelve (12) months preceding the claim."),
                ("Product Recall", "The cap does not apply to Supplier's obligation to reimburse Buyer's reasonable costs of a product recall caused by defective Products."),
            ]),
            ("GOVERNING LAW", [
                ("Governing Law", "This Agreement is governed by the laws of the Federal Republic of Germany. The United Nations Convention on Contracts for the International Sale of Goods (CISG) is excluded."),
                ("Jurisdiction", "The courts of Stuttgart, Germany have exclusive jurisdiction."),
            ]),
        ],
    },
]


def _footer(ref: str):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(inch, 0.6 * inch, f"{ref} - Synthetic demo contract - not a real agreement")
        canvas.drawRightString(LETTER[0] - inch, 0.6 * inch, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def build_pdf(contract: dict, out_dir: Path) -> Path:
    styles = getSampleStyleSheet()
    title = ParagraphStyle("t", parent=styles["Title"], fontSize=16, alignment=TA_CENTER)
    sub = ParagraphStyle("s", parent=styles["Normal"], alignment=TA_CENTER, fontSize=9)
    head = ParagraphStyle("h", parent=styles["Heading2"], fontSize=11, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("b", parent=styles["Normal"], fontSize=10, leading=14,
                          alignment=TA_JUSTIFY, spaceAfter=6)

    story = [
        Paragraph(contract["title"], title),
        Paragraph(f"Reference: {contract['ref']} &nbsp;|&nbsp; Effective Date: {contract['date']}", sub),
        Spacer(1, 12),
        Paragraph(contract["preamble"], body),
    ]
    for i, (sec_title, clauses) in enumerate(contract["sections"], start=1):
        story.append(Paragraph(f"{i}. {sec_title}", head))
        for j, (c_title, c_text) in enumerate(clauses, start=1):
            story.append(Paragraph(f"<b>{i}.{j} {c_title}.</b> {c_text}", body))

    story += [
        Spacer(1, 24),
        Paragraph("IN WITNESS WHEREOF, the parties have executed this Agreement as of the Effective Date.", body),
    ]

    path = out_dir / contract["file"]
    doc = SimpleDocTemplate(str(path), pagesize=LETTER, title=f"{contract['ref']} {contract['title']}",
                            leftMargin=inch, rightMargin=inch, topMargin=inch, bottomMargin=inch)
    doc.build(story, onFirstPage=_footer(contract["ref"]), onLaterPages=_footer(contract["ref"]))
    return path


def main() -> None:
    out = settings.contracts_dir
    out.mkdir(parents=True, exist_ok=True)
    for c in CONTRACTS:
        print("wrote", build_pdf(c, out).name)


if __name__ == "__main__":
    main()
