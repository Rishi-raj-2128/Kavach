"""Synthetic training-data generators for ScamShield.

IMPORTANT: no public labelled dataset is bundled. These generators encode *known scam patterns*
(fake KYC, courier/customs fees, electricity threats, OTP/refund traps, impersonation, prize, job scams, UPI collect)
plus realistic benign traffic. Replace/augment with real data (PhishTank, UCI SMS Spam, Mendeley SMS-phishing sets)
before drawing conclusions about real-world accuracy.
"""
import random
import string

R = random.Random(42)
BRANDS = ["google", "microsoft", "apple", "amazon", "facebook", "instagram", "whatsapp", "paypal", "netflix", "flipkart", "paytm",
          "phonepe", "sbi", "hdfc", "icici", "axis", "kotak", "irctc", "incometax", "uidai", "dhl", "fedex", "bluedart", "delhivery",
          "jio", "airtel", "linkedin", "swiggy", "zomato", "razorpay"]
KW = ["login", "verify", "secure", "account", "update", "kyc", "confirm", "wallet", "refund", "claim", "unlock", "support", "bonus", "reward", "suspend", "otp"]
WORDS = "green leaf blue river tech solutions bakery studio travel fitness garden books music photo design code labs cloud finance home kitchen pet clinic yoga farm coffee tea cycle craft print news daily city metro pixel nova urban smart sky ocean stone wood".split()
PATHW = "about contact products blog news team careers pricing docs help faq shop cart search category item post article gallery events".split()
TLD_SAFE = ["com", "in", "org", "net", "io", "co.in", "edu", "dev"]
TLD_RISKY = ["xyz", "top", "click", "online", "site", "icu", "buzz", "live", "shop", "info", "work", "support"]
ALLOW = ["google.com", "amazon.in", "github.com", "wikipedia.org", "hdfcbank.com", "sbi.co.in", "irctc.co.in", "flipkart.com", "paytm.com", "microsoft.com",
         "apple.com", "linkedin.com", "netflix.com", "icicibank.com", "incometax.gov.in", "youtube.com", "zomato.com", "swiggy.com", "paypal.com", "dhl.com"]


def rid(n=6):
    return "".join(R.choices(string.ascii_lowercase + string.digits, k=n))


def homoglyph(b):
    m = {"o": "0", "l": "1", "i": "1", "e": "3", "a": "4", "s": "5"}
    idx = [i for i, c in enumerate(b) if c in m]
    if idx and R.random() < 0.6:
        i = R.choice(idx); return b[:i] + m[b[i]] + b[i + 1:]
    i = R.randrange(len(b))
    return R.choice([b[:i] + b[i] + b[i:], b[:i] + b[i + 1:], b[:i] + R.choice(string.ascii_lowercase) + b[i + 1:]])


AGENCY_W = ["centralexcise", "incometax", "customs", "gst", "passport", "parivahan", "pmkisan", "epfo", "cbic", "incometaxrefund", "indiapost", "scholarship"]
GOV_REAL = ["cbic", "incometax", "passport", "uidai", "epfindia", "parivahan", "pmkisan", "india", "mha", "meity", "gst"]
# URLs reported by users as fraud (added verbatim, repeated so the model weighs them)
KNOWN_FRAUD = ["http://centralexcisegov.in/aboutus.php"]


def benign_url():
    r = R.random()
    path = "/" + "/".join(R.choices(PATHW, k=R.randint(0, 3)))
    if R.random() < .12: path = "/" + R.choice(["about", "contact", "services", "index"]) + ".php"
    if R.random() < .15: path += f"?id={R.randint(1, 9999)}&ref={R.choice(PATHW)}"
    if r < .45:
        d = R.choice(ALLOW); sub = R.choice(["www.", "", "accounts.", "mail.", "support.", "docs.", "m."])
        if R.random() < .15: path = R.choice(["/login", "/signin", "/account/security", "/verify-email", "/help/refund"])
        return f"https://{sub}{d}{path}"
    if r < .52:
        return f"https://{R.choice(['www.', ''])}{R.choice(GOV_REAL)}.{R.choice(['gov.in', 'gov.in', 'nic.in'])}{path}"
    if r < .58:
        return f"https://www.{R.choice(['cleartax', 'taxguru', 'bankbazaar', 'policybazaar', 'moneycontrol'])}.com/{R.choice(['gst', 'income-tax', 'passport-guide', 'customs-duty'])}{path}"
    if r < .93:
        d = "".join(R.choices(WORDS, k=R.randint(1, 2))) + R.choice(["", "-" + R.choice(WORDS)]) + "." + (R.choice(TLD_RISKY) if R.random() < .08 else R.choice(TLD_SAFE))
        sch = "https" if R.random() < .85 else "http"
        return f"{sch}://{R.choice(['www.', '', 'blog.', 'shop.'])}{d}{path}"
    return f"https://{R.choice(['bit.ly', 'tinyurl.com', 't.co', 'rb.gy'])}/{rid(R.randint(5, 8))}"


def phishing_url():
    b, k1, k2 = R.choice(BRANDS), R.choice(KW), R.choice(KW)
    tld = R.choice(TLD_RISKY) if R.random() < .6 else R.choice(["com", "net", "in", "org"])
    sch = "http" if R.random() < .75 else "https"
    path = R.choice(["", "/login", "/verify", f"/{k1}", f"/{k1}.php", f"/{k1}/{rid(8)}", f"/?{k2}={rid(10)}", f"/{k1}-{k2}.html"])
    t = R.randrange(10)
    if t == 0: host = f"{b}-{k1}-{k2}.{tld}"
    elif t == 1: host = f"{homoglyph(b)}.{R.choice(['com', 'net', 'in', 'xyz', 'co'])}"
    elif t == 2: host = f"{homoglyph(b)}-{k1}.{tld}"
    elif t == 3: host = f"{b}.com.{k1}-{k2}.{tld}"
    elif t == 4: host = f"{k1}.{b}.{rid(5)}-{k2}.{tld}"
    elif t == 5: host = ".".join(str(R.randint(1, 254)) for _ in range(4)); path = path or f"/{b}/{k1}.php"
    elif t == 6: return f"{sch}://{b}.com@{rid(7)}-{k1}.{tld}{path}"
    elif t == 8:
        host = f"{R.choice(AGENCY_W)}{R.choice(['gov', '-gov', 'govt', '-gov-in'])}.{R.choice(['in', 'com', 'org', 'co.in', 'info'])}"
        path = R.choice(["/aboutus.php", "/index.php", "/login.php", "/", "/refund.php", "/notice.html"])
    elif t == 9: host = f"{R.choice(['incometax', 'cbic', 'passport', 'uidai'])}.gov.in.{rid(5)}-{k1}.{tld}"
    else: host = f"{k1}-{k2}-{rid(4)}.{tld}"; path = path or f"/claim?id={rid(12)}"
    return f"{sch}://{host}{path}"


def url_dataset(n=4000):
    extra = KNOWN_FRAUD * 25
    X = [benign_url() for _ in range(n)] + [phishing_url() for _ in range(n)] + extra
    y = [0] * n + [1] * n + [1] * len(extra)
    return X, y


# ----------------------------------------------------------------------------------------- SMS
BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak", "PNB", "Bank of Baroda", "Paytm Payments Bank"]
CARRIERS = ["Delhivery", "BlueDart", "India Post", "DHL", "FedEx", "Amazon", "Ecom Express"]
NAMES = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anita", "Rohan", "Pooja"]


def link(bad=True):
    if bad:
        return R.choice([f"http://{R.choice(BANKS).split()[0].lower()}-{R.choice(KW)}.{R.choice(TLD_RISKY)}/{rid(5)}",
                         f"https://bit.ly/{rid(7)}", f"http://{rid(6)}.{R.choice(TLD_RISKY)}/{rid(4)}", f"www.{R.choice(CARRIERS).lower().replace(' ', '')}-{R.choice(KW)}.{R.choice(TLD_RISKY)}"])
    return R.choice(["https://www.hdfcbank.com", "https://www.amazon.in/orders", "https://onlinesbi.sbi", "https://www.irctc.co.in", "https://www.swiggy.com/track"])


def phone(): return "+91" + "".join(R.choices("6789", k=1)) + "".join(R.choices(string.digits, k=9))


SCAM = {
    "kyc": ["Dear customer your {b} account will be blocked today. Complete KYC update immediately: {l}",
            "{b} ALERT: Your PAN card is not linked, account will be suspended. Update now {l}",
            "Your {b} KYC has expired. Verify within 24 hours to avoid account closure. Click {l}",
            "Urgent: {b} netbanking blocked due to pending KYC verification. Login {l} to reactivate",
            "Dear user, aadhaar verification pending for your {b} account. Act now {l} or services will be deactivated",
            "{b}: Your account has been frozen. Update your KYC details at {l}"],
    "courier": ["{c}: Your parcel is on hold, unable to deliver due to incomplete address. Pay Rs {a} redelivery fee {l}",
                "Customs duty of Rs {a} pending for your package. Pay immediately to release shipment {l}",
                "{c} - We tried to deliver your package. Reschedule and pay small delivery charge {l}",
                "Your shipment is held at customs. Clear charges Rs {a} within 48 hours: {l}"],
    "elec": ["Dear consumer your electricity power will be disconnected tonight 9:30 PM as previous month bill is unpaid. Call {p} immediately",
             "Electricity bill overdue! Connection will be cut today. Update your bill now {l}",
             "Your bijli connection will be disconnected tonight, last date today. Contact officer {p}"],
    "otp": ["Your {b} refund of Rs {a} is pending. Share the OTP you received to receive money",
            "To claim cashback of Rs {a} click {l} and enter your UPI PIN to verify",
            "{b}: Reply with OTP to cancel the unauthorised transaction of Rs {a}",
            "Refund approved Rs {a}. Scan the QR code to receive the amount in your account {l}",
            "Please send your card number and CVV to confirm refund of Rs {a}",
            "Your reward points worth Rs {a} will expire today. Redeem now {l}"],
    "imp": ["Hi mom this is my new number, lost my phone. Need urgent money transfer please, will explain later",
            "Hello dad my phone is broken, using friend's phone. Save this number. Please send Rs {a} urgently",
            "This is your manager. I am in a meeting, need you to buy gift cards urgently and send the codes",
            "Hi it's {n}, this is my new number save it. Can you transfer Rs {a} right now, will return tonight"],
    "prize": ["Congratulations! You have won a lucky draw of Rs {a} lakh. Claim your prize now {l}",
              "You've won an iPhone 15 in our lottery! Pay processing fee Rs {a} to claim your reward {l}",
              "Dear winner, you are selected for Rs {a} cashback reward. Claim your gift {l}"],
    "job": ["Part time job offer: earn Rs {a} per day working from home. Just like and subscribe videos. WhatsApp {p}",
            "Work from home! Daily income Rs {a}, guaranteed returns, no experience needed. Join {l}",
            "Invest Rs 5000 and double your money in 7 days, guaranteed profit. Contact {p}",
            "Hiring online task workers, complete simple tasks and earn commission daily. Message {p}"],
    "auth": ["This is Income Tax department. Legal action will be initiated and arrest warrant issued unless you pay penalty Rs {a} {l}",
             "Your SIM will be blocked within 2 hours as per TRAI. Call {p} immediately to avoid disconnection",
             "Cyber crime police notice: illegal parcel in your name. Contact {p} or face arrest",
             "Your Aadhaar number has been suspended due to illegal activity. Call {p} now"],
}
HAM = ["Your OTP for {b} login is {o}. Do not share it with anyone. Valid for 10 minutes.",
       "{o} is your verification code. Never share this code with anyone. -{b}",
       "Rs {a} debited from your {b} a/c XX{o2} on 12-Jan. If not you, call the number on the back of your card.",
       "Rs {a} credited to your account XX{o2} via UPI. Available balance Rs {a}00.",
       "Your {c} order has been shipped and will arrive tomorrow. Track at {gl}",
       "Out for delivery: your package from {c} arrives today between 2 and 6 PM. Track: {gl}",
       "Hi {n}, are we still meeting for lunch at 1? Let me know.",
       "Reminder: your appointment with Dr. Mehta is tomorrow at 11:30 AM. Reply YES to confirm.",
       "Hey, can you send me the notes from yesterday's class when you get a chance?",
       "Your electricity bill of Rs {a} for January has been paid successfully. Thank you.",
       "Your {b} KYC has been successfully updated. No further action is required.",
       "Mom: dinner is ready, come home early today. Bring some milk please.",
       "Thanks for shopping with us! Your order #{o2}{o} is confirmed. Invoice at {gl}",
       "Your recharge of Rs {a} was successful. Validity 28 days. Enjoy unlimited calls.",
       "Your IRCTC ticket PNR {o2}{o} is confirmed. Train departs 06:15. Have a safe journey.",
       "Meeting moved to 4 PM in the conference room. Please update your calendar.",
       "{n}, happy birthday! Hope you have a wonderful day, let's catch up this weekend.",
       "Your {b} credit card statement of Rs {a} is generated. Due date 25-Jan. Pay via the official app.",
       "We have received your refund request for order #{o2}. It will reflect in 5-7 working days.",
       "{b} never asks for your PIN, OTP or password. Beware of fraud calls.",
       "Can you transfer the Rs {a} for the cab share when free? Paid you last time, thanks!",
       "Package delivered to your doorstep. Rate your experience in the {c} app."]


def fill(t):
    return t.format(b=R.choice(BANKS), c=R.choice(CARRIERS), a=R.choice([49, 99, 150, 499, 1250, 4999, 25000, 5, 2, 10]), l=link(True), gl=link(False),
                    p=phone(), n=R.choice(NAMES), o=R.randint(100000, 999999), o2=R.randint(1000, 9999))



HAM += ["Your Swiggy order is on the way. Delivery partner {n} will reach in 15 minutes.",
 "Class 10 parents meeting is scheduled on Saturday at 10 AM. Attendance is mandatory.",
 "Please find the invoice attached for last month. Let me know if anything is unclear.",
 "Don't forget to bring your ID card tomorrow for the office visit.",
 "Your gym membership renews on the 1st. Reply STOP to opt out of reminders.",
 "Server maintenance tonight from 1 AM to 3 AM. Expect brief downtime.",
 "Flight 6E {o2} is on time. Boarding starts at 18:40 from gate 12.",
 "Hey did you watch the match last night? What a finish!",
 "Your library book is due on Friday. Renew online or at the desk.",
 "Rs {a} has been paid to {n} via UPI. Ref no {o}{o2}. Check the app for details.",
 "Your Amazon return is picked up. Refund will be issued to your original payment method once received.",
 "Doctor says the reports are normal. Will tell you more when I reach home.",
 "Please submit the assignment before Sunday midnight. Late submissions lose marks.",
 "Your cab is arriving in 3 minutes. Driver {n}, vehicle DL 4C {o2}. OTP to start the ride is {o2}.",
 "Water supply will be interrupted tomorrow from 10 AM to 2 PM due to maintenance work.",
 "Thank you for visiting our store! Show this message to get 10% off on your next purchase.",
 "Your mobile number is successfully ported. Welcome to the network.",
 "Bhai kal ka plan kya hai? Movie dekhne chalein shaam ko?",
 "Aapka bill Rs {a} generate ho gaya hai. Due date 20 tarikh. App se pay kar sakte hain.",
 "Your password was changed successfully. If this wasn't you, contact support via the official website.",
 "Congratulations on your promotion {n}! Well deserved, team is proud of you.",
 "Your account statement for the month is ready. Log in to the official app to view it.",
 "Parcel from {c} delivered. Signed by {n}. Thank you for choosing us.",
 "Interview scheduled for Monday 11 AM at our Bangalore office. Please carry your resume.",
 "Reminder: society maintenance of Rs {a} is due this month. Pay at the office counter.",
 "Your cylinder booking is confirmed. Delivery within 2 days. Booking ID {o}.",
 "Use code {o2} to get 20% off on your next order. Valid till Sunday. T&C apply.",
 "Happy Diwali from all of us! Wishing you and your family joy and prosperity.",
 "Final reminder: the assignment submission deadline is today 5 PM. Please upload on the portal.",
 "Your {b} fixed deposit of Rs {a} matures on 15-Mar. Visit your branch or use the app to renew.",
 "Urgent: server is down, please check the logs and restart the service when you can.",
 "Your OTP is {o}. Use it to complete your payment of Rs {a}. Do not share this OTP with anyone including bank staff."]

PRE_S = ["", "", "ALERT: ", "Dear customer, ", "Urgent: ", "Notice: ", "Hello, "]
SUF_S = ["", "", " Act now.", " Do not ignore this message.", " Call {p}", " Thank you."]
PRE_H = ["", "", "", "Hi {n}, ", "Hey, ", "Hello, ", "FYI: "]
SUF_H = ["", "", " Thanks!", " Regards.", " See you soon.", " Reply if any issue."]


def sms_dataset(n_per_template=60):
    rows, tid = [], 0
    for ts in SCAM.values():
        for t in ts:
            rows += [(fill(R.choice(PRE_S) + t + R.choice(SUF_S)), 1, tid) for _ in range(n_per_template)]; tid += 1
    for t in HAM:
        rows += [(fill(R.choice(PRE_H) + t + R.choice(SUF_H)), 0, tid) for _ in range(int(n_per_template * .9))]; tid += 1
    R.shuffle(rows)
    return rows
