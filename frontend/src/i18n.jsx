import { createContext, useContext, useState } from "react";
const D = {
  en: { h1a: "Check before you", h1b: "click, reply or pay", sub: "Paste a link, message or UPI request — or scan a QR. You get a clear verdict and plain-English reasons.",
    ph: "Paste a link, message or UPI string here…", paste: "Paste", qr: "Scan QR", scan: "Check now", scanning: "Checking…", trust: "We never open your links. QR images are read on your device.", try: "Try:",
    Safe: "Looks safe", Suspicious: "Be careful", "High Risk": "Danger — don't trust this",
    i_Safe: "No major red flags found. Still, never share OTPs, PINs or passwords with anyone.",
    i_Suspicious: "Don't click or pay until you confirm via the official app or website.",
    i_High: "Don't click, reply, pay or share any code. Block the sender and report it on 1930 / cybercrime.gov.in.",
    why: "Why we think so", looked: "What we checked", tech: "Technical details", more: "Show all signals", report: "Report to community", none: "No red flags were triggered.",
    c_feed: "Community threat feed", c_none: "No verified alerts yet.", c_report: "Report a scam", c_submit: "Submit report", c_mine: "Your reports", c_thanks: "Thanks! Your report is pending moderator review.", c_signin1: "Sign in", c_signin2: " to submit reports and upvote alerts.", c_ph1: "The link, UPI ID or message", c_ph2: "What happened? (optional)",
    h_title: "Your scan history", h_empty: "Nothing here yet — your scans will appear here once you're signed in.", h_when: "When",
    f1: "Explains every flag", f2: "Rules + ML hybrid", f3: "Private by design", s_title: "Scams we catch", NoSigns: "No warning signs found", i_NoSigns: "We can't confirm this site is genuine. Make sure the address matches the organisation's real website before entering any details.", scan_n: "Check", comm: "Community", hist: "History", signin: "Sign in", out: "Logout", stats: "Stats", admin: "Admin" },
  hi: { h1a: "क्लिक, जवाब या भुगतान", h1b: "करने से पहले जाँचें", sub: "लिंक, संदेश या UPI अनुरोध पेस्ट करें — या QR स्कैन करें। आपको साफ़ नतीजा और सरल भाषा में कारण मिलेंगे।",
    ph: "यहाँ लिंक, संदेश या UPI स्ट्रिंग पेस्ट करें…", paste: "पेस्ट", qr: "QR स्कैन", scan: "अभी जाँचें", scanning: "जाँच हो रही है…", trust: "हम आपके लिंक कभी नहीं खोलते। QR इमेज आपके डिवाइस पर ही पढ़ी जाती है।", try: "उदाहरण:",
    Safe: "सुरक्षित लगता है", Suspicious: "सावधान रहें", "High Risk": "खतरा — भरोसा न करें",
    i_Safe: "कोई बड़ा खतरा नहीं मिला। फिर भी OTP, PIN या पासवर्ड किसी को न बताएं।",
    i_Suspicious: "आधिकारिक ऐप या वेबसाइट से पुष्टि किए बिना क्लिक या भुगतान न करें।",
    i_High: "क्लिक न करें, जवाब न दें, भुगतान न करें, कोई कोड साझा न करें। भेजने वाले को ब्लॉक करें और 1930 / cybercrime.gov.in पर रिपोर्ट करें।",
    why: "हमें ऐसा क्यों लगता है", looked: "हमने क्या जाँचा", tech: "तकनीकी विवरण", more: "सभी संकेत देखें", report: "समुदाय को रिपोर्ट करें", none: "कोई खतरे का संकेत नहीं मिला।",
    c_feed: "समुदाय की स्कैम चेतावनियाँ", c_none: "अभी कोई सत्यापित चेतावनी नहीं।", c_report: "स्कैम की रिपोर्ट करें", c_submit: "रिपोर्ट भेजें", c_mine: "आपकी रिपोर्ट", c_thanks: "धन्यवाद! आपकी रिपोर्ट मॉडरेटर की समीक्षा के लिए लंबित है।", c_signin1: "साइन इन करें", c_signin2: " रिपोर्ट भेजने और चेतावनियों को अपवोट करने के लिए।", c_ph1: "लिंक, UPI ID या संदेश", c_ph2: "क्या हुआ? (वैकल्पिक)",
    h_title: "आपकी जाँच का इतिहास", h_empty: "अभी यहाँ कुछ नहीं — साइन इन करने के बाद आपकी जाँचें यहाँ दिखेंगी।", h_when: "समय",
    f1: "हर संकेत की व्याख्या", f2: "नियम + ML हाइब्रिड", f3: "डिज़ाइन से निजी", s_title: "ऐसे स्कैम जो हम पकड़ते हैं", NoSigns: "कोई चेतावनी संकेत नहीं मिला", i_NoSigns: "हम पुष्टि नहीं कर सकते कि यह साइट असली है। कोई जानकारी डालने से पहले जाँच लें कि पता संस्था की असली वेबसाइट से मेल खाता है।", scan_n: "जाँच", comm: "समुदाय", hist: "इतिहास", signin: "साइन इन", out: "लॉगआउट", stats: "आँकड़े", admin: "एडमिन" },
};
const Ctx = createContext(null);
export function I18nProvider({ children }) {
  const [lang, setLang] = useState(localStorage.getItem("ss_lang") || "en");
  const set = (l) => { localStorage.setItem("ss_lang", l); setLang(l); };
  return <Ctx.Provider value={{ lang, setLang: set, t: (k) => D[lang][k] ?? D.en[k] ?? k }}>{children}</Ctx.Provider>;
}
export const useT = () => useContext(Ctx);
