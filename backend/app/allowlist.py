"""Verified registered domains used to suppress false positives and to protect them from blacklisting."""
ALLOWLIST = set("""
google.com youtube.com gmail.com microsoft.com live.com outlook.com office.com apple.com icloud.com amazon.com amazon.in
facebook.com instagram.com whatsapp.com meta.com twitter.com x.com linkedin.com github.com gitlab.com stackoverflow.com
wikipedia.org reddit.com netflix.com spotify.com paypal.com stripe.com ebay.com flipkart.com myntra.com swiggy.com zomato.com
paytm.com phonepe.com bhimupi.org npci.org.in gpay.app razorpay.com
sbi.co.in onlinesbi.sbi sbicard.com hdfcbank.com icicibank.com axisbank.com kotak.com pnbindia.in bankofbaroda.in canarabank.com
unionbankofindia.co.in yesbank.in indusind.com idfcfirstbank.com rbi.org.in
irctc.co.in incometax.gov.in uidai.gov.in india.gov.in digilocker.gov.in epfindia.gov.in gst.gov.in nic.in gov.in
indiapost.gov.in bsnl.co.in jio.com airtel.in vodafoneidea.com myvi.in
dhl.com fedex.com ups.com bluedart.com delhivery.com
chase.com bankofamerica.com wellsfargo.com citi.com hsbc.com
dropbox.com zoom.us slack.com notion.so adobe.com cloudflare.com mozilla.org python.org npmjs.com anthropic.com openai.com
""".split())

# Brand keywords -> used for typosquat / brand-misuse detection
BRANDS = [
    "google", "microsoft", "apple", "amazon", "facebook", "instagram", "whatsapp", "paypal", "netflix", "flipkart",
    "paytm", "phonepe", "sbi", "hdfc", "icici", "axis", "kotak", "irctc", "incometax", "uidai", "aadhaar",
    "dhl", "fedex", "bluedart", "delhivery", "jio", "airtel", "linkedin", "github", "swiggy", "zomato", "razorpay",
]

SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu", "nic", "res"}


def registered_domain(host: str) -> str:
    host = host.lower().strip(".")
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    if len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def is_allowlisted(host: str) -> bool:
    reg = registered_domain(host)
    return reg in ALLOWLIST or any(reg == d or reg.endswith("." + d) for d in ("gov.in", "nic.in"))
