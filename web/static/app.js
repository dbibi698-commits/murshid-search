/* Murshid Search — client side.
   Stored in this browser ONLY (localStorage): theme, language, search
   settings, and the AppLock credential id. Searches are never stored
   anywhere: no history list, no localStorage history. The search box
   is cleared when the page is left or refreshed.
   The fingerprint itself never leaves the phone: WebAuthn checks it
   on this device; only the credential id (not biometric data) is kept
   in this browser, and nothing is ever sent to the server. */

(function () {
  "use strict";

  /* ================= i18n (built-in dictionary, no external API) ================= */
  var I18N = {
    en: {
      nav_admin: "Admin", nav_settings: "Settings", nav_policy: "Policy",
      footer: "Murshid Search — your own small search engine. It searches only the sites you added.",
      search_ph: "Search your sites…", listening: "Listening…",
      tagline_a: "Searches only the sites you added.", tagline_b: "",
      privacy_line: "No history is saved — your searches are never stored anywhere.",
      ai_only: "— only from the indexed sites",
      ai_answer: "AI Answer",
      ai_general_label: "— Index-e kichu paini — AI bolche:",
      no_results_index: "No results in your index.",
      type_to_search: "Type something to search — even a few letters are enough.",
      looks_through: "Murshid Search looks through the sites you added, nothing else.",
      results_for: "results for", from_image: "— searched with your image",
      no_results: "No results found for", try_fewer: "Try fewer words.",
      results_for_q: "These are results for", search_instead: "Search instead for",
      tab_all: "All", tab_sites: "Sites", tab_pages: "Pages", tab_web: "Web",
      web_not_setup: "Google Web search is not set up yet — add the Programmable Search Engine ID on the server to turn it on.",
      try_index_instead: "Meanwhile, the All tab searches your own index.",
      admin_intro_a: "Murshid Search searches", admin_intro_only: "only",
      admin_intro_b: "the sites listed here — no other website is in the index. Paste any public URL (even one copied from Google), give it a name, and it becomes searchable.",
      admin_intro_c: "There is", admin_intro_nolimit: "no limit",
      admin_intro_d: "on how many URLs you can add. Each site is crawled up to 50 pages on its own domain. If the server ever runs out of storage, that will be said here plainly — nothing is silently capped.",
      add_site: "Add a site", name_label: "Name (the main search word for this site)",
      add_crawl: "Add & crawl", your_sites: "Your sites", pages_indexed: "pages indexed",
      added: "added", recrawl: "Recrawl", delete: "Delete", no_sites: "No sites yet — add one above.",
      bulk_add: "Bulk add — many URLs at once",
      bulk_add_note: "Paste one URL per line. Each one is added and crawled; the name comes from the page title (or the domain if there is none).",
      bulk_added: "URLs added:", bulk_add_btn: "Add all & crawl",
      settings_note: "Your theme choice is saved only in your own browser. Nothing about you is sent to the server.",
      theme: "Theme", light: "☀️ Light", dark: "🌙 Dark", language: "Language",
      about: "About",
      about_a: "Murshid Search is your own small search engine. It searches only the sites you added.",
      about_b: " No sign-in is needed — search works fully without any account, and sign-in is never forced.",
      policy_title: "Privacy Policy",
      policy_intro_a: "Murshid Search is a small personal search engine. It is built on one simple rule:",
      policy_intro_b: "your searches are yours, and yours alone.",
      pol_not_save: "What we do NOT save", pol_stored: "What IS stored on the server",
      pol_browser: "What is stored in your browser", pol_nologin: "No sign-in",
      pol_ai: "AI features (optional)",
      home: "Home", search_nav: "Search", you: "You", activity: "Activity",
      loading: "Loading…", ai_mode: "AI Mode", from_sites: "From your sites",
      your_index: "Your index", today: "Today", add_site_short: "Add a site",
      no_pages_yet: "No pages yet — your sites are being crawled.",
      sites_word: "sites", pages_word: "pages",
      voice_needs_chrome: "Voice search needs Chrome on Android/PC.",
      voice_denied: "Microphone permission denied — allow mic and try again.",
      voice_nothing: "Voice search did not hear anything — try again.",
      search_section: "Search", results_per_page: "Results per page",
      sites_to_search: "Sites to search",
      sites_note: "Off means that site's pages are excluded from results.",
      sort_label: "Sort results", sort_relevance: "Relevance", sort_newest: "Newest first",
      ai_box_label: "AI answer box", suggestions_label: "Live suggestions while typing",
      newtab_label: "Open results in new tab", on: "On", off: "Off",
      all_sites: "all sites", now_label: "Now: ", per_page_short: "per page",
      excluding: "excluding",
      applock_title: "AppLock — Fingerprint only",
      applock_note: "Your fingerprint never leaves your phone. It is checked by your phone itself — nothing biometric is sent to any server. This is a lock on this device only, not a login.",
      applock_black: "When you leave the app, the screen turns black in the app switcher — nothing is visible until your fingerprint unlocks it again.",
      applock_no_sensor: "Your phone/browser has no fingerprint sensor available",
      applock_sensor_unsure: "Sensor check says unavailable — try anyway, your phone may still have a fingerprint sensor.",
      applock_scope: "Lock applies to", applock_admin_only: "Admin panel only",
      applock_whole: "Whole app", applock_remove: "Remove fingerprint lock",
      applock_state_off: "AppLock: off", applock_state_on_admin: "AppLock: on — Admin panel only",
      applock_state_on_whole: "AppLock: on — Whole app",
      applock_cleared_note: "If you clear this browser's data, the lock is removed too.",
      applock_removed: "Fingerprint lock removed.",
      applock_register_failed: "Could not register the fingerprint — try again.",
      lock_title: "Touch the fingerprint sensor",
      lock_note: "Only the registered finger unlocks this area.",
      lock_btn: "Use fingerprint",
      lock_failed: "Fingerprint did not match — try again.",
      lock_cancelled: "Fingerprint check was cancelled.",
      open_new_tab: "Open in new tab",
      viewer_hint: "If the page stays blank, the site does not allow framing — use “Open in new tab”."
    },
    bn: {
      nav_admin: "অ্যাডমিন", nav_settings: "সেটিংস", nav_policy: "নীতিমালা",
      footer: "Murshid Search — তোমার নিজের ছোট সার্চ ইঞ্জিন। এটি শুধু তোমার যোগ করা সাইটগুলোই খোঁজে।",
      search_ph: "তোমার সাইটগুলো খুঁজুন…", listening: "শুনছি…",
      tagline_a: "শুধু তোমার যোগ করা সাইটগুলোই খোঁজে।", tagline_b: "",
      privacy_line: "কোনো ইতিহাস সংরক্ষণ করা হয় না — তোমার খোঁজ কখনও কোথাও সংরক্ষিত হয় না।",
      ai_only: "— শুধু ইনডেক্স করা সাইটগুলো থেকে",
      ai_answer: "AI উত্তর",
      ai_general_label: "— ইনডেক্সে কিছু পাইনি — AI বলছে:",
      no_results_index: "তোমার ইনডেক্সে কোনো ফলাফল নেই।",
      type_to_search: "খুঁজতে কিছু লেখো — কয়েকটা অক্ষরই যথেষ্ট।",
      looks_through: "Murshid Search শুধু তোমার যোগ করা সাইটগুলোই দেখে, আর কিছু নয়।",
      results_for: "টি ফলাফল", from_image: "— তোমার ছবি দিয়ে খোঁজা হয়েছে",
      no_results: "কোনো ফলাফল পাওয়া যায়নি", try_fewer: "কম শব্দে চেষ্টা করো",
      results_for_q: "এর ফলাফল দেখানো হচ্ছে", search_instead: "এর বদলে খোঁজো",
      tab_all: "সব", tab_sites: "সাইট", tab_pages: "পেজ", tab_web: "ওয়েব",
      web_not_setup: "Google Web search এখনো চালু হয়নি — সার্ভারে Programmable Search Engine ID দিলে চালু হবে।",
      try_index_instead: "আপাতত All ট্যাব তোমার নিজের ইনডেক্স খোঁজে।",
      admin_intro_a: "Murshid Search খোঁজে", admin_intro_only: "শুধু",
      admin_intro_b: "এখানে তালিকাভুক্ত সাইটগুলো — ইনডেক্সে অন্য কোনো ওয়েবসাইট নেই। যেকোনো পাবলিক URL পেস্ট করো (Google থেকে কপি করা হলেও চলবে), একটি নাম দাও, আর তা খোঁজার যোগ্য হয়ে যাবে।",
      admin_intro_c: "কতগুলো URL যোগ করতে পারবে তার", admin_intro_nolimit: "কোনো সীমা নেই",
      admin_intro_d: "। প্রতিটি সাইট তার নিজের ডোমেইনে সর্বোচ্চ ৫০টি পেজ পর্যন্ত ক্রল করা হয়। সার্ভারের স্টোরেজ কখনও শেষ হয়ে গেলে তা এখানে স্পষ্টভাবে বলা হবে — কিছুই চুপচাপ সীমাবদ্ধ করা হয় না।",
      add_site: "একটি সাইট যোগ করুন", name_label: "নাম (এই সাইটের প্রধান খোঁজার শব্দ)",
      add_crawl: "যোগ করুন ও ক্রল করুন", your_sites: "তোমার সাইটগুলো", pages_indexed: "পেজ ইনডেক্স করা হয়েছে",
      added: "যোগ করা হয়েছে", recrawl: "আবার ক্রল করুন", delete: "মুছুন", no_sites: "এখনও কোনো সাইট নেই — উপরে যোগ করো।",
      bulk_add: "বাল্ক অ্যাড — একসাথে অনেক URL",
      bulk_add_note: "প্রতি লাইনে একটি URL পেস্ট করো। প্রতিটি যোগ করে ক্রল করা হবে; নাম আসবে পেজের শিরোনাম থেকে (না থাকলে ডোমেইন থেকে)।",
      bulk_added: "URL যোগ করা হয়েছে:", bulk_add_btn: "সব যোগ করো ও ক্রল করো",
      settings_note: "তোমার থিমের পছন্দ শুধু তোমার নিজের ব্রাউজারে সংরক্ষিত হয়। তোমার সম্পর্কে কিছুই সার্ভারে পাঠানো হয় না।",
      theme: "থিম", light: "☀️ হালকা", dark: "🌙 গাঢ়", language: "ভাষা",
      about: "সম্পর্কে",
      about_a: "Murshid Search তোমার নিজের ছোট সার্চ ইঞ্জিন। এটি শুধু তোমার যোগ করা সাইটগুলোই খোঁজে।",
      about_b: " কোনো সাইন-ইন দরকার নেই — কোনো অ্যাকাউন্ট ছাড়াই খোঁজ পুরোপুরি চলে, আর সাইন-ইন কখনও জোর করে চাপানো হয় না।",
      policy_title: "গোপনীয়তা নীতি",
      policy_intro_a: "Murshid Search একটি ছোট ব্যক্তিগত সার্চ ইঞ্জিন। এটি একটি সহজ নিয়মে চলে:",
      policy_intro_b: "তোমার খোঁজ শুধু তোমারই, আর কারও নয়।",
      pol_not_save: "আমরা যা সংরক্ষণ করি না", pol_stored: "সার্ভারে যা সংরক্ষিত হয়",
      pol_browser: "তোমার ব্রাউজারে যা সংরক্ষিত হয়", pol_nologin: "সাইন-ইন নেই",
      pol_ai: "AI বৈশিষ্ট্য (ঐচ্ছিক)",
      home: "হোম", search_nav: "খোঁজ", you: "তুমি", activity: "কার্যকলাপ",
      loading: "লোড হচ্ছে…", ai_mode: "AI মোড", from_sites: "তোমার সাইটগুলো থেকে",
      your_index: "তোমার ইনডেক্স", today: "আজ", add_site_short: "সাইট যোগ করো",
      no_pages_yet: "এখনও কোনো পেজ নেই — তোমার সাইটগুলো ক্রল হচ্ছে।",
      sites_word: "সাইট", pages_word: "পেজ",
      voice_needs_chrome: "ভয়েস সার্চের জন্য Android/PC-তে Chrome দরকার।",
      voice_denied: "মাইক্রোফোনের অনুমতি দেওয়া হয়নি — mic চালু করে আবার চেষ্টা করো।",
      voice_nothing: "ভয়েস সার্চ কিছু শুনতে পায়নি — আবার চেষ্টা করো।",
      search_section: "খোঁজ", results_per_page: "প্রতি পেজে ফলাফল",
      sites_to_search: "কোন সাইটগুলো খুঁজবে",
      sites_note: "বন্ধ মানে সেই সাইটের পেজগুলো ফলাফলে আসবে না।",
      sort_label: "ফলাফল সাজানো", sort_relevance: "প্রাসঙ্গিকতা", sort_newest: "নতুন আগে",
      ai_box_label: "AI উত্তরের বাক্স", suggestions_label: "টাইপ করার সময় লাইভ সাজেশন",
      newtab_label: "ফলাফল নতুন ট্যাবে খুলবে", on: "চালু", off: "বন্ধ",
      all_sites: "সব সাইট", now_label: "এখন: ", per_page_short: "প্রতি পেজে",
      excluding: "বাদে",
      applock_title: "অ্যাপলক — শুধু ফিঙ্গারপ্রিন্ট",
      applock_note: "তোমার ফিঙ্গারপ্রিন্ট কখনও ফোন ছাড়ে না। এটি তোমার ফোনই যাচাই করে — কোনো বায়োমেট্রিক তথ্য কোনো সার্ভারে পাঠানো হয় না। এটি শুধু এই ডিভাইসের লক, লগইন নয়।",
      applock_black: "অ্যাপ ছেড়ে গেলে অ্যাপ সুইচারে স্ক্রিন কালো হয়ে যায় — ফিঙ্গারপ্রিন্ট না দেওয়া পর্যন্ত কিছুই দেখা যায় না।",
      applock_no_sensor: "তোমার ফোন/ব্রাউজারে কোনো ফিঙ্গারপ্রিন্ট সেন্সর নেই",
      applock_sensor_unsure: "সেন্সর চেক বলছে পাওয়া যাচ্ছে না — তবু চেষ্টা করো, তোমার ফোনে ফিঙ্গারপ্রিন্ট সেন্সর থাকতে পারে।",
      applock_scope: "লক প্রযোজ্য হবে", applock_admin_only: "শুধু অ্যাডমিন প্যানেল",
      applock_whole: "পুরো অ্যাপ", applock_remove: "ফিঙ্গারপ্রিন্ট লক সরান",
      applock_state_off: "অ্যাপলক: বন্ধ", applock_state_on_admin: "অ্যাপলক: চালু — শুধু অ্যাডমিন প্যানেল",
      applock_state_on_whole: "অ্যাপলক: চালু — পুরো অ্যাপ",
      applock_cleared_note: "এই ব্রাউজারের ডেটা মুছে ফেললে লকটিও মুছে যাবে।",
      applock_removed: "ফিঙ্গারপ্রিন্ট লক সরানো হয়েছে।",
      applock_register_failed: "ফিঙ্গারপ্রিন্ট নিবন্ধন করা যায়নি — আবার চেষ্টা করো।",
      lock_title: "ফিঙ্গারপ্রিন্ট সেন্সরে স্পর্শ করো",
      lock_note: "শুধু নিবন্ধিত আঙুলই এই জায়গাটি খুলতে পারে।",
      lock_btn: "ফিঙ্গারপ্রিন্ট ব্যবহার করো",
      lock_failed: "ফিঙ্গারপ্রিন্ট মেলেনি — আবার চেষ্টা করো।",
      lock_cancelled: "ফিঙ্গারপ্রিন্ট যাচাই বাতিল হয়েছে।",
      open_new_tab: "নতুন ট্যাবে খুলুন",
      viewer_hint: "পেজ ফাঁকা থাকলে সাইটটি ফ্রেমিং করতে দেয় না — “নতুন ট্যাবে খুলুন” ব্যবহার করো।"
    },
    hi: {
      nav_admin: "एडमिन", nav_settings: "सेटिंग्स", nav_policy: "नीति",
      footer: "Murshid Search — आपका अपना छोटा सर्च इंजन। यह सिर्फ़ आपकी जोड़ी गई साइट्स खोजता है।",
      search_ph: "अपनी साइट्स खोजें…", listening: "सुन रहा हूँ…",
      tagline_a: "सिर्फ़ आपकी जोड़ी गई साइट्स खोजता है।", tagline_b: "",
      privacy_line: "कोई इतिहास सहेजा नहीं जाता — आपकी खोजें कहीं भी संग्रहीत नहीं होतीं।",
      ai_only: "— सिर्फ़ इंडेक्स की गई साइट्स से",
      ai_answer: "AI उत्तर",
      ai_general_label: "— इंडेक्स में कुछ नहीं मिला — AI बोल रहा है:",
      no_results_index: "आपके इंडेक्स में कोई परिणाम नहीं।",
      type_to_search: "खोजने के लिए कुछ लिखें — कुछ अक्षर ही काफ़ी हैं।",
      looks_through: "Murshid Search सिर्फ़ आपकी जोड़ी गई साइट्स देखता है, और कुछ नहीं।",
      results_for: "परिणाम", from_image: "— आपकी तस्वीर से खोजा गया",
      no_results: "कोई परिणाम नहीं मिला", try_fewer: "कम शब्दों से कोशिश करें",
      results_for_q: "के परिणाम दिखाए जा रहे हैं", search_instead: "इसके बजाय खोजें",
      tab_all: "सभी", tab_sites: "साइट्स", tab_pages: "पेज", tab_web: "वेब",
      web_not_setup: "Google Web search अभी सेट नहीं है — सर्वर पर Programmable Search Engine ID डालने से चालू होगा।",
      try_index_instead: "इस बीच, All टैब आपकी अपनी इंडेक्स खोजता है।",
      admin_intro_a: "Murshid Search खोजता है", admin_intro_only: "सिर्फ़",
      admin_intro_b: "यहाँ सूचीबद्ध साइट्स — इंडेक्स में कोई और वेबसाइट नहीं है। कोई भी सार्वजनिक URL पेस्ट करें (Google से कॉपी किया हुआ भी चलेगा), एक नाम दें, और वह खोजने योग्य हो जाएगा।",
      admin_intro_c: "कितने URL जोड़ सकते हैं, इसकी", admin_intro_nolimit: "कोई सीमा नहीं है",
      admin_intro_d: "। हर साइट अपने डोमेन में ज़्यादा से ज़्यादा 50 पेज तक क्रॉल की जाती है। सर्वर का स्टोरेज कभी खत्म हुआ, तो यहाँ साफ़-साफ़ कहा जाएगा — कुछ भी चुपचाप सीमित नहीं किया जाता।",
      add_site: "साइट जोड़ें", name_label: "नाम (इस साइट का मुख्य खोज शब्द)",
      add_crawl: "जोड़ें और क्रॉल करें", your_sites: "आपकी साइट्स", pages_indexed: "पेज इंडेक्स किए गए",
      added: "जोड़ा गया", recrawl: "फिर से क्रॉल करें", delete: "हटाएँ", no_sites: "अभी कोई साइट नहीं — ऊपर से जोड़ें।",
      bulk_add: "बल्क ऐड — एक साथ कई URL",
      bulk_add_note: "हर लाइन में एक URL पेस्ट करें। हर एक जोड़ा और क्रॉल किया जाएगा; नाम पेज के शीर्षक से आएगा (न हो तो डोमेन से)।",
      bulk_added: "URL जोड़े गए:", bulk_add_btn: "सभी जोड़ें और क्रॉल करें",
      settings_note: "आपकी थीम की पसंद सिर्फ़ आपके अपने ब्राउज़र में सहेजी जाती है। आपके बारे में कुछ भी सर्वर पर नहीं भेजा जाता।",
      theme: "थीम", light: "☀️ हल्का", dark: "🌙 गहरा", language: "भाषा",
      about: "बारे में",
      about_a: "Murshid Search आपका अपना छोटा सर्च इंजन है। यह सिर्फ़ आपकी जोड़ी गई साइट्स खोजता है।",
      about_b: " साइन-इन की ज़रूरत नहीं — बिना किसी खाते के खोज पूरी तरह चलती है, और साइन-इन कभी ज़बरदस्ती नहीं थोपा जाता।",
      policy_title: "गोपनीयता नीति",
      policy_intro_a: "Murshid Search एक छोटा व्यक्तिगत सर्च इंजन है। यह एक साधारण नियम पर चलता है:",
      policy_intro_b: "आपकी खोजें सिर्फ़ आपकी हैं, और किसी की नहीं।",
      pol_not_save: "हम क्या सहेजते नहीं", pol_stored: "सर्वर पर क्या सहेजा जाता है",
      pol_browser: "आपके ब्राउज़र में क्या सहेजा जाता है", pol_nologin: "साइन-इन नहीं",
      pol_ai: "AI सुविधाएँ (वैकल्पिक)",
      home: "होम", search_nav: "खोज", you: "आप", activity: "गतिविधि",
      loading: "लोड हो रहा है…", ai_mode: "AI मोड", from_sites: "आपकी साइट्स से",
      your_index: "आपका इंडेक्स", today: "आज", add_site_short: "साइट जोड़ें",
      no_pages_yet: "अभी कोई पेज नहीं — आपकी साइट्स क्रॉल हो रही हैं।",
      sites_word: "साइट्स", pages_word: "पेज",
      voice_needs_chrome: "वॉयस सर्च के लिए Android/PC पर Chrome चाहिए।",
      voice_denied: "माइक्रोफ़ोन की अनुमति नहीं मिली — माइक चालू करके फिर से कोशिश करें।",
      voice_nothing: "वॉयस सर्च कुछ सुन नहीं पाया — फिर से कोशिश करें।",
      search_section: "खोज", results_per_page: "प्रति पेज परिणाम",
      sites_to_search: "कौन सी साइट्स खोजें",
      sites_note: "बंद का मतलब है उस साइट के पेज परिणामों में नहीं आएँगे।",
      sort_label: "परिणाम क्रम", sort_relevance: "प्रासंगिकता", sort_newest: "नए पहले",
      ai_box_label: "AI उत्तर बॉक्स", suggestions_label: "टाइप करते समय लाइव सुझाव",
      newtab_label: "परिणाम नए टैब में खोलें", on: "चालू", off: "बंद",
      all_sites: "सभी साइट्स", now_label: "अभी: ", per_page_short: "प्रति पेज",
      excluding: "छोड़कर",
      applock_title: "ऐपलॉक — सिर्फ़ फ़िंगरप्रिंट",
      applock_note: "आपका फ़िंगरप्रिंट कभी फ़ोन नहीं छोड़ता। इसे आपका फ़ोन ही जाँचता है — कोई बायोमेट्रिक जानकारी किसी सर्वर पर नहीं भेजी जाती। यह सिर्फ़ इस डिवाइस का लॉक है, लॉगिन नहीं।",
      applock_black: "ऐप छोड़ने पर ऐप स्विचर में स्क्रीन काली हो जाती है — फ़िंगरप्रिंट दिए बिना कुछ भी दिखाई नहीं देता।",
      applock_no_sensor: "आपके फ़ोन/ब्राउज़र में कोई फ़िंगरप्रिंट सेंसर उपलब्ध नहीं है",
      applock_sensor_unsure: "सेंसर जाँच में उपलब्ध नहीं दिख रहा — फिर भी कोशिश करें, आपके फ़ोन में फ़िंगरप्रिंट सेंसर हो सकता है।",
      applock_scope: "लॉक लागू होगा", applock_admin_only: "सिर्फ़ एडमिन पैनल",
      applock_whole: "पूरा ऐप", applock_remove: "फ़िंगरप्रिंट लॉक हटाएँ",
      applock_state_off: "ऐपलॉक: बंद", applock_state_on_admin: "ऐपलॉक: चालू — सिर्फ़ एडमिन पैनल",
      applock_state_on_whole: "ऐपलॉक: चालू — पूरा ऐप",
      applock_cleared_note: "अगर आप इस ब्राउज़र का डेटा मिटाते हैं, तो लॉक भी हट जाएगा।",
      applock_removed: "फ़िंगरप्रिंट लॉक हटा दिया गया।",
      applock_register_failed: "फ़िंगरप्रिंट पंजीकृत नहीं हो सका — फिर से कोशिश करें।",
      lock_title: "फ़िंगरप्रिंट सेंसर को छुएँ",
      lock_note: "सिर्फ़ पंजीकृत उँगली ही इस जगह को खोल सकती है।",
      lock_btn: "फ़िंगरप्रिंट इस्तेमाल करें",
      lock_failed: "फ़िंगरप्रिंट मेल नहीं खाया — फिर से कोशिश करें।",
      lock_cancelled: "फ़िंगरप्रिंट जाँच रद्द कर दी गई।",
      open_new_tab: "नए टैब में खोलें",
      viewer_hint: "अगर पेज खाली रहता है, तो साइट फ्रेमिंग की अनुमति नहीं देती — “नए टैब में खोलें” इस्तेमाल करें।"
    }
  };

  var LANG_KEY = "murshid-search-lang";
  var lang = "en";
  try {
    var savedLang = localStorage.getItem(LANG_KEY);
    if (savedLang && I18N[savedLang]) lang = savedLang;
  } catch (e) {}

  function t(key) {
    return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
  }

  function applyLang(next) {
    if (next && I18N[next]) lang = next;
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) {}
    document.documentElement.setAttribute("lang", lang);
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var v = t(el.getAttribute("data-i18n"));
      if (v !== undefined) el.textContent = v;
    });
    document.querySelectorAll("[data-i18n-ph]").forEach(function (el) {
      el.setAttribute("placeholder", t(el.getAttribute("data-i18n-ph")));
    });
    /* No language selector anywhere in the UI any more: the interface
       keeps the language already stored in this browser, and search +
       AI answer auto-detect the language from what is typed. */
    updateSearchSummary();
    updateAppLockState();
    updateAiState();
  }
  window.setLang = applyLang;

  /* ================= theme ================= */
  var THEME_KEY = "murshid-search-theme";
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    var btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = theme === "dark" ? "☀️" : "🌙";
    document.querySelectorAll('input[name="theme"]').forEach(function (r) {
      r.checked = (r.value === theme);
      var card = r.closest(".radio-card");
      if (card) card.classList.toggle("sel", r.checked);
    });
  }
  var savedTheme = null;
  try { savedTheme = localStorage.getItem(THEME_KEY); } catch (e) {}
  applyTheme(savedTheme === "dark" ? "dark" : "light");
  window.setTheme = function (theme) {
    try { localStorage.setItem(THEME_KEY, theme); } catch (e) {}
    applyTheme(theme);
  };
  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var cur = document.documentElement.getAttribute("data-theme");
      setTheme(cur === "dark" ? "light" : "dark");
    });
  }
  document.querySelectorAll('input[name="theme"]').forEach(function (r) {
    r.addEventListener("change", function () { setTheme(r.value); });
  });

  /* ================= search settings (own browser only) ================= */
  var SETTINGS_KEY = "murshid-search-settings";
  var SETTINGS_DEFAULTS = {
    perPage: 20, excludedSites: [], sort: "relevance",
    aiBox: true, suggestions: true, newTab: true
  };
  function loadSettings() {
    var s = {};
    try { s = JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}") || {}; } catch (e) {}
    var out = {};
    Object.keys(SETTINGS_DEFAULTS).forEach(function (k) {
      out[k] = (s[k] === undefined) ? SETTINGS_DEFAULTS[k] : s[k];
    });
    if (out.perPage !== 10 && out.perPage !== 20 && out.perPage !== 50) out.perPage = 20;
    if (out.sort !== "relevance" && out.sort !== "newest") out.sort = "relevance";
    if (!Array.isArray(out.excludedSites)) out.excludedSites = [];
    return out;
  }
  function saveSettings(s) {
    try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(s)); } catch (e) {}
  }
  var settings = loadSettings();
  window.murshidSettings = settings;

  function updateSearchSummary() {
    var el = document.getElementById("settings-summary");
    if (!el) return;
    var sitesPart = t("all_sites");
    if (settings.excludedSites.length) {
      var names = (window._siteNames || []).filter(function (s) {
        return settings.excludedSites.indexOf(s.id) !== -1;
      }).map(function (s) { return s.name; });
      sitesPart = t("excluding") + ": " + (names.join(", ") || settings.excludedSites.length);
    }
    el.textContent = t("now_label") + settings.perPage + " " + t("per_page_short") +
      " · " + sitesPart + " · " +
      (settings.sort === "newest" ? t("sort_newest") : t("sort_relevance")) +
      " · " + t("ai_box_label") + ": " + (settings.aiBox ? t("on") : t("off")) +
      " · " + t("suggestions_label") + ": " + (settings.suggestions ? t("on") : t("off")) +
      " · " + t("newtab_label") + ": " + (settings.newTab ? t("on") : t("off"));
  }

  function updateAiState() {
    var el = document.getElementById("ai-state");
    if (el) el.textContent = settings.aiBox ? t("on") : t("off");
    var pill = document.getElementById("ai-mode-pill");
    if (pill) pill.classList.toggle("active", !!settings.aiBox);
  }

  /* ================= AppLock — fingerprint only (WebAuthn, local) ================= */
  var LOCK_KEY = "murshid-search-applock";
  var unlocked = false; /* in-memory only: never persisted, never remembered */
  function loadLock() {
    try { return JSON.parse(localStorage.getItem(LOCK_KEY) || "null"); } catch (e) { return null; }
  }
  function saveLock(lock) {
    if (!lock) { try { localStorage.removeItem(LOCK_KEY); } catch (e) {} return; }
    try { localStorage.setItem(LOCK_KEY, JSON.stringify(lock)); } catch (e) {}
  }
  function lockConfigured() {
    var l = loadLock();
    return !!(l && l.enabled && l.credId);
  }
  function lockAppliesToPage() {
    var l = loadLock();
    if (!l || !l.enabled || !l.credId) return false;
    if (l.scope === "whole") return true;
    return location.pathname.indexOf("/admin") === 0;
  }
  function showBlack() {
    var b = document.getElementById("black-cover");
    if (b) b.style.display = "block";
  }
  function hideBlack() {
    var b = document.getElementById("black-cover");
    if (b) b.style.display = "none";
  }
  function showLock() {
    /* Black behind the lock card: nothing of the app is visible. */
    showBlack();
    var o = document.getElementById("lock-overlay");
    if (o) o.style.display = "flex";
    var err = document.getElementById("lock-error");
    if (err) err.style.display = "none";
    unlocked = false;
  }
  function hideLock() {
    var o = document.getElementById("lock-overlay");
    if (o) o.style.display = "none";
    hideBlack();
    unlocked = true;
  }
  function bufToB64url(buf) {
    var bytes = new Uint8Array(buf), s = "";
    for (var i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function b64urlToBuf(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/");
    while (s.length % 4) s += "=";
    var bin = atob(s), bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return bytes.buffer;
  }
  async function registerFingerprint() {
    var challenge = crypto.getRandomValues(new Uint8Array(32));
    var userId = crypto.getRandomValues(new Uint8Array(16));
    var cred = await navigator.credentials.create({
      publicKey: {
        challenge: challenge,
        rp: { name: "Murshid Search", id: location.hostname },
        user: { id: userId, name: "owner", displayName: "Owner" },
        pubKeyCredParams: [
          { type: "public-key", alg: -7 },
          { type: "public-key", alg: -257 }
        ],
        authenticatorSelection: {
          authenticatorAttachment: "platform",
          userVerification: "required",
          residentKey: "preferred"
        },
        timeout: 60000,
        attestation: "none"
      }
    });
    return cred.id;
  }
  async function verifyFingerprint(credId) {
    var challenge = crypto.getRandomValues(new Uint8Array(32));
    var assertion = await navigator.credentials.get({
      publicKey: {
        challenge: challenge,
        rpId: location.hostname,
        allowCredentials: [{ id: b64urlToBuf(credId), type: "public-key" }],
        userVerification: "required",
        timeout: 60000
      }
    });
    return !!assertion;
  }
  async function applockAvailable() {
    try {
      if (!window.PublicKeyCredential || !window.crypto || !window.crypto.getRandomValues) return false;
      if (!PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable) return false;
      return await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable();
    } catch (e) { return false; }
  }
  function updateAppLockState() {
    var el = document.getElementById("applock-state");
    if (!el) return;
    var l = loadLock();
    if (!l || !l.enabled || !l.credId) el.textContent = t("applock_state_off");
    else if (l.scope === "whole") el.textContent = t("applock_state_on_whole");
    else el.textContent = t("applock_state_on_admin");
  }
  function applockMsg(text, show) {
    var m = document.getElementById("applock-msg");
    if (!m) return;
    m.textContent = text || "";
    m.style.display = show ? "block" : "none";
  }

  /* lock on every page load (when the scope applies) */
  if (lockAppliesToPage()) showLock();

  /* lock IMMEDIATELY on background/close: solid black at once, and the
     in-memory unlocked state is gone. On return, the fingerprint is
     asked again — in both lock scopes. */
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) {
      if (lockConfigured()) {
        /* Black only: the app-switcher snapshot must be solid black,
           not even the lock screen. */
        var o = document.getElementById("lock-overlay");
        if (o) o.style.display = "none";
        showBlack();
        unlocked = false;
      }
    } else {
      if (lockConfigured()) {
        /* Came back: black stays until the fingerprint unlock succeeds. */
        showLock();
      }
    }
  });
  window.addEventListener("pagehide", function () {
    if (lockConfigured()) showBlack();
  });

  var lockBtn = document.getElementById("lock-unlock-btn");
  if (lockBtn) {
    lockBtn.addEventListener("click", async function () {
      var l = loadLock();
      var err = document.getElementById("lock-error");
      if (!l || !l.credId) return;
      try {
        if (await verifyFingerprint(l.credId)) {
          hideLock();
        } else if (err) {
          err.textContent = t("lock_failed");
          err.style.display = "block";
        }
      } catch (e) {
        if (err) {
          err.textContent = (e && e.name === "NotAllowedError")
            ? t("lock_cancelled") : t("lock_failed");
          err.style.display = "block";
        }
      }
    });
  }

  /* Inside the Murshid Search APK the WebView cannot do WebAuthn at all
     (NotSupportedError: Error connecting to Web Authentication service),
     so the web AppLock toggle is dead there. The APK has its own native
     BiometricPrompt lock on the top-bar 🔒 button — hide the web card
     and point at that instead. Normal browsers keep the web AppLock. */
  var inMurshidApp = false;
  try { inMurshidApp = navigator.userAgent.indexOf("MurshidSearchApp") !== -1; } catch (e) {}
  if (inMurshidApp) {
    var apPanel = document.getElementById("applock-panel");
    if (apPanel) apPanel.style.display = "none";
    var apNote = document.getElementById("applock-native-note");
    if (apNote) apNote.style.display = "block";
  }

  /* AppLock controls (Settings page) */
  var apSwitch = document.getElementById("applock-switch");
  if (apSwitch) {
    applockAvailable().then(function (ok) {
      if (!ok) {
        /* Do NOT hard-disable the switch: in an Android WebView this
           check often returns false even when the phone HAS a
           fingerprint sensor, which left the switch dead with the
           "no sensor" message and the user could never even try.
           Leave the switch usable and let the user attempt the
           fingerprint; a real failure shows its real error below. */
        applockMsg(t("applock_sensor_unsure"), true);
      }
      var l = loadLock();
      if (l && l.enabled && l.credId) {
        apSwitch.checked = true;
        var opts = document.getElementById("applock-options");
        if (opts) opts.style.display = "block";
        document.querySelectorAll('input[name="applock_scope"]').forEach(function (r) {
          r.checked = (r.value === (l.scope || "admin"));
          var card = r.closest(".radio-card");
          if (card) card.classList.toggle("sel", r.checked);
        });
      }
      updateAppLockState();
    });
    apSwitch.addEventListener("change", async function () {
      if (apSwitch.checked) {
        var l = loadLock();
        if (l && l.credId) {
          l.enabled = true;
          if (!l.scope) l.scope = "admin";
          saveLock(l);
          var o1 = document.getElementById("applock-options");
          if (o1) o1.style.display = "block";
          applockMsg("", false);
          updateAppLockState();
          return;
        }
        try {
          var credId = await registerFingerprint();
          saveLock({ enabled: true, scope: "admin", credId: credId });
          var o2 = document.getElementById("applock-options");
          if (o2) o2.style.display = "block";
          document.querySelectorAll('input[name="applock_scope"]').forEach(function (r) {
            r.checked = (r.value === "admin");
            var card = r.closest(".radio-card");
            if (card) card.classList.toggle("sel", r.checked);
          });
          applockMsg("", false);
          updateAppLockState();
        } catch (e) {
          apSwitch.checked = false;
          /* Show the REAL error (name + message) so the failure is
             diagnosable, not only the generic "Could not register" text. */
          var detail = (e && e.name)
            ? " (" + e.name + (e.message ? ": " + e.message : "") + ")"
            : "";
          applockMsg(t("applock_register_failed") + detail, true);
        }
      } else {
        /* Turning the lock off also needs the fingerprint. */
        var l2 = loadLock();
        if (!l2 || !l2.credId) {
          saveLock(null);
          var o3 = document.getElementById("applock-options");
          if (o3) o3.style.display = "none";
          updateAppLockState();
          return;
        }
        try {
          if (await verifyFingerprint(l2.credId)) {
            l2.enabled = false;
            saveLock(l2);
            var o4 = document.getElementById("applock-options");
            if (o4) o4.style.display = "none";
            applockMsg("", false);
            updateAppLockState();
          } else {
            apSwitch.checked = true;
            applockMsg(t("lock_failed"), true);
          }
        } catch (e) {
          apSwitch.checked = true;
          applockMsg((e && e.name === "NotAllowedError") ? t("lock_cancelled") : t("lock_failed"), true);
        }
      }
    });
    document.querySelectorAll('input[name="applock_scope"]').forEach(function (r) {
      r.addEventListener("change", function () {
        var l = loadLock();
        if (l) {
          l.scope = r.value;
          saveLock(l);
          updateAppLockState();
          document.querySelectorAll('input[name="applock_scope"]').forEach(function (x) {
            var card = x.closest(".radio-card");
            if (card) card.classList.toggle("sel", x.checked);
          });
        }
      });
    });
    var rmBtn = document.getElementById("applock-remove");
    if (rmBtn) {
      rmBtn.addEventListener("click", async function () {
        var l = loadLock();
        if (!l || !l.credId) { saveLock(null); updateAppLockState(); return; }
        try {
          if (await verifyFingerprint(l.credId)) {
            saveLock(null);
            apSwitch.checked = false;
            var o = document.getElementById("applock-options");
            if (o) o.style.display = "none";
            updateAppLockState();
            applockMsg(t("applock_removed"), true);
          } else {
            applockMsg(t("lock_failed"), true);
          }
        } catch (e) {
          applockMsg((e && e.name === "NotAllowedError") ? t("lock_cancelled") : t("lock_failed"), true);
        }
      });
    }
  }

  /* ================= no history: clear the box on leave / refresh ================= */
  function clearBoxes() {
    document.querySelectorAll('input[name="q"]').forEach(function (i) { i.value = ""; });
  }
  window.addEventListener("beforeunload", clearBoxes);
  window.addEventListener("pageshow", function (e) { if (e.persisted) clearBoxes(); });

  /* ================= instant search: type → results, no Enter needed =================
     Typing in the box searches immediately (~300ms debounce) and shows
     live results in the full-screen view below the box; the keyboard
     Search/Enter key still submits the search directly (one tap — the
     form handler below navigates to the full results page). The AI box
     is fetched separately (/api/ai) so a slow AI call never holds the
     results back. Suggestions hide while live results are showing. */
  var searchBox = document.querySelector(".search-box input[name='q']");
  var liveBox = document.getElementById("live-results");
  var homeMain = document.getElementById("home-main");
  var clearBtn = document.getElementById("clear-btn");
  var onHome = !!(liveBox && homeMain);
  var onResults = !!(liveBox && !homeMain &&
    location.pathname.indexOf("/search") === 0);
  var liveTimer = null, liveSeq = 0, liveActive = false, livePending = false;
  /* Results page: keep the server-rendered HTML so clearing the box
     restores the original results exactly as they were. */
  var resultsOriginalHtml = (onResults && liveBox) ? liveBox.innerHTML : null;

  /* Favicon-tile colours, hashed from the site name — one glance tells
     the results apart. Shared by the server-rendered and live cards. */
  var ICON_GRADIENTS = [
    "linear-gradient(135deg, #2563eb, #7c3aed)",
    "linear-gradient(135deg, #0891b2, #059669)",
    "linear-gradient(135deg, #ea580c, #dc2626)",
    "linear-gradient(135deg, #db2777, #9333ea)",
    "linear-gradient(135deg, #4f46e5, #0284c7)",
    "linear-gradient(135deg, #16a34a, #65a30d)"
  ];
  function iconColor(name) {
    var h = 0;
    for (var i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
    return ICON_GRADIENTS[h % ICON_GRADIENTS.length];
  }
  function colorIcons() {
    document.querySelectorAll(".g-icon").forEach(function (el) {
      el.style.background = iconColor(el.getAttribute("data-site") || "");
    });
  }
  function applyAiBoxSetting() {
    if (settings.aiBox) return;
    var ab = document.getElementById("ai-box");
    var an = document.getElementById("ai-note");
    if (ab) ab.style.display = "none";
    if (an) an.style.display = "none";
  }

  function currentTab() {
    try {
      var f = new URLSearchParams(location.search).get("filter");
      return (f === "site" || f === "page" || f === "web") ? f : "all";
    } catch (e) { return "all"; }
  }
  function liveQueryString(q) {
    var s = "q=" + encodeURIComponent(q) +
      "&limit=" + settings.perPage + "&sort=" + settings.sort +
      "&filter=" + currentTab();
    if (settings.excludedSites.length) {
      s += "&exclude=" + settings.excludedSites.join(",");
    }
    return s;
  }
  function cleanUrl(u) {
    return u.replace(/^https?:\/\//, "").replace(/^www\./, "");
  }
  function resultCard(r, idx) {
    var art = document.createElement("article");
    art.className = "g-result";
    art.style.animationDelay = (idx * 60) + "ms";
    var site = document.createElement("div");
    site.className = "g-site";
    var ic = document.createElement("span");
    ic.className = "g-icon";
    ic.style.background = iconColor(r.title || "?");
    ic.textContent = (r.title || "?").trim().charAt(0).toUpperCase();
    var st = document.createElement("span");
    st.className = "g-site-text";
    var sn = document.createElement("span");
    sn.className = "g-site-name"; sn.textContent = r.title;
    var u = document.createElement("span");
    u.className = "g-url"; u.textContent = cleanUrl(r.url);
    st.appendChild(sn); st.appendChild(u);
    site.appendChild(ic); site.appendChild(st);
    var tt = document.createElement("div");
    tt.className = "g-title";
    var a = document.createElement("a");
    a.href = r.url;
    a.textContent = r.title;
    if (settings.newTab) { a.target = "_blank"; a.rel = "noopener"; }
    tt.appendChild(a);
    art.appendChild(site); art.appendChild(tt);
    if (r.snippet) {
      var sp = document.createElement("div");
      sp.className = "g-snippet";
      sp.innerHTML = r.snippet; /* server-generated highlight markup */
      art.appendChild(sp);
    }
    return art;
  }
  function renderLive(data) {
    if (!liveBox) return;
    liveBox.innerHTML = "";
    if (data.corrected_query) {
      var corr = document.createElement("div");
      corr.className = "correction";
      var s1 = document.createElement("span");
      s1.textContent = t("results_for_q") + " ";
      var it = document.createElement("i");
      var ca = document.createElement("a");
      ca.href = "/search?q=" + encodeURIComponent(data.corrected_query);
      ca.textContent = data.corrected_query;
      it.appendChild(ca);
      var br = document.createElement("br");
      var s2 = document.createElement("span");
      s2.textContent = t("search_instead") + " ";
      var qb = document.createElement("a");
      qb.href = "/search?q=" + encodeURIComponent(data.query);
      qb.textContent = data.query;
      corr.appendChild(s1); corr.appendChild(it); corr.appendChild(br);
      corr.appendChild(s2); corr.appendChild(qb);
      liveBox.appendChild(corr);
    }
    /* AI slot: filled when /api/ai answers (see renderLiveAi). */
    var aiSlot = document.createElement("div");
    aiSlot.id = "live-ai-slot";
    liveBox.appendChild(aiSlot);
    if (data.web_fallback) {
      /* Web tab + JSON API unusable: the live panel does not try to
         re-render the cse.js widget (it reads the URL once) — it
         points at the full Web tab page, where the widget renders. */
      var wp = document.createElement("section");
      wp.className = "web-widget glass";
      var p = document.createElement("p");
      p.className = "result-count";
      p.textContent = "Web results from Google.";
      var b = document.createElement("button");
      b.className = "btn";
      b.type = "button";
      b.textContent = "🌐 " + t("tab_web");
      b.addEventListener("click", function () {
        location.assign(data.web_url ||
          ("/search?q=" + encodeURIComponent(data.query) + "&filter=web"));
      });
      wp.appendChild(p); wp.appendChild(b);
      liveBox.appendChild(wp);
      return;
    }
    if (!data.results || !data.results.length) {
      var em = document.createElement("div");
      em.className = "empty-msg";
      var b1 = document.createElement("b");
      b1.textContent = "“" + data.query + "”";
      em.appendChild(document.createTextNode(t("no_results") + " "));
      em.appendChild(b1);
      em.appendChild(document.createElement("br"));
      var s3 = document.createElement("span");
      s3.textContent = t("try_fewer");
      em.appendChild(s3);
      liveBox.appendChild(em);
      return;
    }
    var cnt = document.createElement("p");
    cnt.className = "result-count";
    cnt.textContent = data.results.length + " " + t("results_for") + " “" +
      (data.corrected_query || data.query) + "”";
    liveBox.appendChild(cnt);
    data.results.forEach(function (r, idx) {
      liveBox.appendChild(resultCard(r, idx));
    });
  }
  function renderLiveAi(ai) {
    var slot = document.getElementById("live-ai-slot");
    if (!slot) return;
    slot.innerHTML = "";
    if (!ai) return;
    if (ai.ai_text) {
      var sec = document.createElement("section");
      sec.className = "ai-box glass";
      sec.id = "ai-box";
      var h = document.createElement("h3");
      h.textContent = "✨ " + t("ai_answer") + " " +
        (ai.ai_general ? t("ai_general_label") : t("ai_only"));
      var p = document.createElement("p");
      p.textContent = ai.ai_text;
      sec.appendChild(h); sec.appendChild(p);
      slot.appendChild(sec);
    } else if (ai.ai_note) {
      var n = document.createElement("p");
      n.className = "ai-note";
      n.id = "ai-note";
      n.textContent = ai.ai_note;
      slot.appendChild(n);
    }
  }
  function hideLive() {
    liveActive = false;
    livePending = false;
    if (onHome) {
      /* Home: the box stays on top (it lives inside #home-main, so
         the page is NOT hidden — CSS hides only the feed/pills/logo
         below the box while body.live-searching is set). */
      if (liveBox) liveBox.hidden = true;
    } else if (onResults && liveBox && resultsOriginalHtml !== null) {
      /* Restore the server-rendered results, with their colours and
         the AI-box setting re-applied. */
      liveBox.innerHTML = resultsOriginalHtml;
      colorIcons();
      applyAiBoxSetting();
    }
    document.body.classList.remove("live-searching");
  }
  function showLive() {
    liveActive = true;
    if (onHome && liveBox) liveBox.hidden = false;
    document.body.classList.add("live-searching");
  }
  function runLiveSearch(q) {
    var mySeq = ++liveSeq;
    fetch("/api/search?" + liveQueryString(q))
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (mySeq !== liveSeq || !liveActive) return;
        renderLive(data);
      })
      .catch(function () {});
    if (settings.aiBox && currentTab() !== "web") {
      fetch("/api/ai?" + liveQueryString(q))
        .then(function (r) { return r.json(); })
        .then(function (ai) {
          if (mySeq !== liveSeq || !liveActive) return;
          renderLiveAi(ai);
        })
        .catch(function () {});
    }
  }
  function scheduleLiveSearch() {
    clearTimeout(liveTimer);
    var q = (searchBox.value || "").trim();
    if (clearBtn) clearBtn.style.display = q ? "" : "none";
    if (!q || q.length < 2) { livePending = false; hideLive(); return; }
    livePending = true;
    liveTimer = setTimeout(function () {
      livePending = false;
      showLive();
      runLiveSearch(q);
    }, 300);
  }
  if (searchBox) {
    searchBox.addEventListener("input", scheduleLiveSearch);
    searchBox.addEventListener("keydown", function (e) {
      if (e.key === "Escape") hideLive();
    });
  }
  if (clearBtn && searchBox) {
    clearBtn.addEventListener("click", function () {
      searchBox.value = "";
      clearBtn.style.display = "none";
      hideLive();
      searchBox.focus();
    });
  }

  /* ================= search form: keyboard Search / Enter submits directly =================
     One tap on the keyboard's Search (Enter) key navigates straight to
     the full results page — nothing to select first. */
  document.querySelectorAll('form[action="/search"]').forEach(function (form) {
    form.addEventListener("submit", function (ev) {
      var q = (form.querySelector('input[name="q"]') || {}).value || "";
      if (!q.trim()) return; /* let the empty search page handle it */
      ev.preventDefault();
      var url = "/search?q=" + encodeURIComponent(q.trim()) +
        "&limit=" + settings.perPage + "&sort=" + settings.sort;
      if (settings.excludedSites.length) {
        url += "&exclude=" + settings.excludedSites.join(",");
      }
      location.assign(url);
    });
  });

  /* ================= live suggestions ================= */
  var wrap = document.querySelector(".search-wrap");
  if (searchBox && wrap) {
    var drop = document.createElement("div");
    drop.className = "suggest";
    drop.id = "suggest";
    wrap.appendChild(drop);
    var timer = null;
    function hideDrop() { drop.classList.remove("on"); drop.innerHTML = ""; }
    searchBox.addEventListener("input", function () {
      clearTimeout(timer);
      if (!settings.suggestions) { hideDrop(); return; }
      /* Live results are showing (or about to) — they replace the
         suggestions dropdown; never show both at once. */
      if (liveActive || livePending) { hideDrop(); return; }
      var q = searchBox.value.trim();
      if (q.length < 2) { hideDrop(); return; }
      timer = setTimeout(function () {
        var url = "/api/suggest?q=" + encodeURIComponent(q);
        if (settings.excludedSites.length) {
          url += "&exclude=" + settings.excludedSites.join(",");
        }
        fetch(url).then(function (r) { return r.json(); })
          .then(function (items) {
            if (!items || !items.length) { hideDrop(); return; }
            drop.innerHTML = "";
            items.forEach(function (it) {
              var a = document.createElement("a");
              a.className = "suggest-item";
              a.href = it.url;
              if (settings.newTab) { a.target = "_blank"; a.rel = "noopener"; }
              var tEl = document.createElement("div");
              tEl.className = "s-title"; tEl.textContent = it.title;
              var u = document.createElement("div");
              u.className = "s-url"; u.textContent = it.url;
              a.appendChild(tEl); a.appendChild(u);
              drop.appendChild(a);
            });
            drop.classList.add("on");
          })
          .catch(function () { hideDrop(); });
      }, 200);
    });
    searchBox.addEventListener("keydown", function (e) {
      if (e.key === "Escape") hideDrop();
    });
    document.addEventListener("click", function (e) {
      if (!wrap.contains(e.target)) hideDrop();
    });
  }

  /* ================= voice search (Web Speech API) ================= */
  var mic = document.getElementById("mic-btn");
  var listenText = document.getElementById("listening-text");
  var voiceNote = document.getElementById("voice-note");
  function triggerVoice() {
    if (mic) mic.click();
  }
  if (mic && searchBox) {
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    mic.addEventListener("click", function () {
      if (!SR) {
        if (voiceNote) voiceNote.textContent = t("voice_needs_chrome");
        return;
      }
      var rec = new SR();
      /* No language selector: the recogniser uses the device's own
         language (Bengali / Hindi / English on the user's phone). */
      rec.lang = (navigator.language || "bn-IN");
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      mic.classList.add("listening");
      if (listenText) listenText.classList.add("on");
      rec.onresult = function (ev) {
        searchBox.value = ev.results[0][0].transcript;
        var form = searchBox.closest("form");
        if (form) {
          if (form.requestSubmit) form.requestSubmit();
          else form.submit();
        }
      };
      rec.onerror = function (ev) {
        if (voiceNote) {
          voiceNote.textContent = ev.error === "not-allowed"
            ? t("voice_denied") : t("voice_nothing");
        }
      };
      rec.onend = function () {
        mic.classList.remove("listening");
        if (listenText) listenText.classList.remove("on");
      };
      try { rec.start(); } catch (e) {}
    });
  }

  /* ================= image search: submit when a photo is picked ================= */
  var imgInput = document.getElementById("image-input");
  var imgForm = document.getElementById("image-form");
  if (imgInput && imgForm) {
    imgInput.addEventListener("change", function () {
      if (imgInput.files && imgInput.files.length) imgForm.submit();
    });
  }

  /* ================= opened-page viewer (branded in-app feel) =================
     When "Open results in new tab" is OFF, tapping a result opens the
     page full-screen inside Murshid Search — no search box, just the
     page plus a × close button on top. × (or the phone Back key) closes
     the view and returns to the results. When the setting is ON, links
     open in a new tab as before. Pages that refuse framing show a hint
     with the "Open in new tab" escape hatch. */
  var viewer = document.getElementById("page-viewer");
  var viewerFrame = document.getElementById("viewer-frame");
  var viewerTitle = document.getElementById("viewer-title");
  var viewerOpen = document.getElementById("viewer-open");
  var viewerClose = document.getElementById("viewer-close");
  var viewerPushed = false;
  function openViewer(url, title) {
    if (!viewer || !viewerFrame) return false;
    viewerTitle.textContent = title || url;
    if (viewerOpen) viewerOpen.href = url;
    viewerFrame.src = url;
    viewer.hidden = false;
    document.body.classList.add("viewing-page");
    try { history.pushState({ viewer: true }, "", location.href); viewerPushed = true; }
    catch (e) { viewerPushed = false; }
    return true;
  }
  function closeViewer() {
    if (!viewer) return;
    viewer.hidden = true;
    if (viewerFrame) viewerFrame.src = "about:blank";
    document.body.classList.remove("viewing-page");
  }
  if (viewerClose) {
    viewerClose.addEventListener("click", function () {
      closeViewer();
      if (viewerPushed) {
        viewerPushed = false;
        try { history.back(); } catch (e) {}
      }
    });
  }
  window.addEventListener("popstate", function () {
    if (viewer && !viewer.hidden) closeViewer();
  });
  document.addEventListener("click", function (e) {
    if (settings.newTab) return;
    var a = (e.target && e.target.closest)
      ? e.target.closest(".g-title a, .feed-card a, .suggest-item")
      : null;
    if (!a || !a.href || a.href.indexOf("http") !== 0) return;
    e.preventDefault();
    openViewer(a.href, (a.textContent || "").trim() || a.href);
  });

  /* ================= results page: respect settings ================= */
  colorIcons();
  applyAiBoxSetting();
  if (!settings.newTab) {
    document.querySelectorAll(".g-title a, .suggest-item").forEach(function (a) {
      a.removeAttribute("target");
      a.removeAttribute("rel");
    });
  }
  var tabAi = document.getElementById("tab-ai-mode");
  if (tabAi) {
    tabAi.addEventListener("click", function () {
      settings.aiBox = true;
      saveSettings(settings);
      updateAiState();
      var box = document.getElementById("ai-box");
      var note = document.getElementById("ai-note");
      if (box) {
        box.style.display = "";
        box.scrollIntoView({ behavior: "smooth", block: "start" });
      } else if (note) {
        note.style.display = "";
        note.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  }

  /* ================= menu / bell dropdowns ================= */
  var menuBtn = document.getElementById("menu-btn");
  var menuDrop = document.getElementById("menu-drop");
  var bellBtn = document.getElementById("bell-btn");
  var bellDrop = document.getElementById("bell-drop");
  function closeDrops() {
    if (menuDrop) menuDrop.classList.remove("on");
    if (bellDrop) bellDrop.classList.remove("on");
  }
  if (menuBtn && menuDrop) {
    menuBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      var wasOn = menuDrop.classList.contains("on");
      closeDrops();
      if (!wasOn) menuDrop.classList.add("on");
    });
  }
  function renderActivity(sites) {
    var list = document.getElementById("activity-list");
    if (!list) return;
    list.innerHTML = "";
    if (!sites || !sites.length) {
      list.textContent = t("no_sites");
      return;
    }
    sites.slice(0, 5).forEach(function (s) {
      var d = document.createElement("div");
      d.className = "activity-item";
      var n = document.createElement("div");
      n.className = "a-name"; n.textContent = s.name;
      var m = document.createElement("div");
      m.className = "a-meta";
      m.textContent = s.status + " · " + s.page_count + " " + t("pages_word");
      d.appendChild(n); d.appendChild(m);
      list.appendChild(d);
    });
  }
  function refreshBellBadge(sites) {
    var badge = document.getElementById("bell-badge");
    if (!badge) return;
    var n = (sites || []).filter(function (s) { return s.status === "crawling"; }).length;
    badge.textContent = n;
    badge.style.display = n ? "block" : "none";
  }
  if (bellBtn && bellDrop) {
    bellBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      var wasOn = bellDrop.classList.contains("on");
      closeDrops();
      if (!wasOn) {
        bellDrop.classList.add("on");
        fetch("/api/sites").then(function (r) { return r.json(); })
          .then(function (sites) { renderActivity(sites); refreshBellBadge(sites); })
          .catch(function () {});
      }
    });
  }
  document.addEventListener("click", function (e) {
    if (menuDrop && !menuDrop.contains(e.target) && e.target !== menuBtn) closeDrops();
    if (bellDrop && !bellDrop.contains(e.target) && e.target !== bellBtn) closeDrops();
  });
  fetch("/api/sites").then(function (r) { return r.json(); })
    .then(function (sites) { refreshBellBadge(sites); })
    .catch(function () {});

  /* theme control only — the language selector was removed entirely;
     search and AI answer auto-detect the typed language. */

  /* ================= home pills ================= */
  var aiPill = document.getElementById("ai-mode-pill");
  if (aiPill) {
    aiPill.addEventListener("click", function () {
      settings.aiBox = !settings.aiBox;
      saveSettings(settings);
      updateAiState();
    });
  }
  var voicePill = document.getElementById("voice-pill");
  if (voicePill) voicePill.addEventListener("click", triggerVoice);
  var lensPill = document.getElementById("lens-pill");
  if (lensPill) {
    lensPill.addEventListener("click", function () {
      if (imgInput) imgInput.click();
    });
  }

  /* ================= home info cards ================= */
  fetch("/api/stats").then(function (r) { return r.json(); })
    .then(function (st) {
      var s1 = document.getElementById("stat-sites");
      var s2 = document.getElementById("stat-pages");
      if (s1) s1.textContent = st.total_sites;
      if (s2) s2.textContent = st.total_pages;
    })
    .catch(function () {});
  var todayEl = document.getElementById("today-date");
  if (todayEl) {
    try {
      todayEl.textContent = new Date().toLocaleDateString(undefined, {
        weekday: "short", day: "numeric", month: "short", year: "numeric"
      });
    } catch (e) { todayEl.textContent = new Date().toDateString(); }
  }
  updateAiState();

  /* ================= home feed (latest indexed pages) ================= */
  var feedList = document.getElementById("feed-list");
  if (feedList) {
    fetch("/api/feed").then(function (r) { return r.json(); })
      .then(function (items) {
        feedList.innerHTML = "";
        if (!items || !items.length) {
          var p = document.createElement("p");
          p.className = "plain";
          p.style.color = "var(--muted)";
          p.textContent = t("no_pages_yet");
          feedList.appendChild(p);
          return;
        }
        var GRADIENTS = [
          "linear-gradient(135deg,#2563eb,#7c3aed)",
          "linear-gradient(135deg,#db2777,#f59e0b)",
          "linear-gradient(135deg,#059669,#0ea5e9)",
          "linear-gradient(135deg,#ea580c,#dc2626)",
          "linear-gradient(135deg,#4f46e5,#06b6d4)"
        ];
        function hashStr(s) {
          var h = 0;
          for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
          return h;
        }
        items.forEach(function (it, idx) {
          var card = document.createElement("article");
          card.className = "feed-card glass";
          card.style.animationDelay = (idx * 60) + "ms";
          var thumb = document.createElement("div");
          thumb.className = "feed-thumb";
          thumb.style.background = GRADIENTS[hashStr(it.site || it.url) % GRADIENTS.length];
          thumb.textContent = (it.title || "?").trim().charAt(0).toUpperCase();
          var thumbLink = document.createElement("a");
          thumbLink.href = it.url;
          thumbLink.target = "_blank"; thumbLink.rel = "noopener";
          thumbLink.appendChild(thumb);
          var body = document.createElement("div");
          body.className = "feed-body";
          var titleEl = document.createElement("div");
          titleEl.className = "f-title";
          var titleLink = document.createElement("a");
          titleLink.href = it.url;
          titleLink.target = "_blank"; titleLink.rel = "noopener";
          titleLink.textContent = it.title;
          titleEl.appendChild(titleLink);
          var snip = document.createElement("div");
          snip.className = "f-snippet";
          snip.textContent = it.snippet || "";
          var meta = document.createElement("div");
          meta.className = "f-meta";
          meta.textContent = (it.site || it.url) + (it.crawled_at ? " · " + it.crawled_at : "");
          body.appendChild(titleEl);
          if (it.snippet) body.appendChild(snip);
          body.appendChild(meta);
          card.appendChild(thumbLink);
          card.appendChild(body);
          feedList.appendChild(card);
        });
      })
      .catch(function () {});
  }

  /* ================= bottom nav ================= */
  var path = location.pathname;
  document.querySelectorAll(".bottom-nav .bn-item").forEach(function (item) {
    var href = item.getAttribute("href") || "";
    if ((path === "/" || path === "") && href === "/") item.classList.add("active");
    else if (path.indexOf("/search") === 0 && item.id === "bn-search") item.classList.add("active");
    else if ((path.indexOf("/settings") === 0 || path.indexOf("/policy") === 0) && href === "/settings") item.classList.add("active");
  });
  var bnSearch = document.getElementById("bn-search");
  if (bnSearch) {
    bnSearch.addEventListener("click", function (e) {
      if ((location.pathname === "/" || location.pathname === "") && searchBox) {
        e.preventDefault();
        searchBox.focus();
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
    });
  }
  if ((location.pathname === "/" || location.pathname === "") &&
      location.hash === "#search" && searchBox) {
    searchBox.focus();
  }

  /* ================= Settings page: search settings UI ================= */
  var summaryEl = document.getElementById("settings-summary");
  if (summaryEl) {
    document.querySelectorAll('input[name="perpage"]').forEach(function (r) {
      r.checked = (String(settings.perPage) === r.value);
      var card = r.closest(".radio-card");
      if (card) card.classList.toggle("sel", r.checked);
      r.addEventListener("change", function () {
        settings.perPage = parseInt(r.value, 10) || 20;
        saveSettings(settings);
        updateSearchSummary();
        document.querySelectorAll('input[name="perpage"]').forEach(function (x) {
          var c = x.closest(".radio-card");
          if (c) c.classList.toggle("sel", x.checked);
        });
      });
    });
    document.querySelectorAll('input[name="sort"]').forEach(function (r) {
      r.checked = (settings.sort === r.value);
      var card = r.closest(".radio-card");
      if (card) card.classList.toggle("sel", r.checked);
      r.addEventListener("change", function () {
        settings.sort = r.value;
        saveSettings(settings);
        updateSearchSummary();
        document.querySelectorAll('input[name="sort"]').forEach(function (x) {
          var c = x.closest(".radio-card");
          if (c) c.classList.toggle("sel", x.checked);
        });
      });
    });
    [["aibox", "aiBox"], ["suggest", "suggestions"], ["newtab", "newTab"]].forEach(function (pair) {
      var name = pair[0], key = pair[1];
      document.querySelectorAll('input[name="' + name + '"]').forEach(function (r) {
        r.checked = ((settings[key] ? "on" : "off") === r.value);
        var card = r.closest(".radio-card");
        if (card) card.classList.toggle("sel", r.checked);
        r.addEventListener("change", function () {
          settings[key] = (r.value === "on");
          saveSettings(settings);
          updateSearchSummary();
          updateAiState();
          document.querySelectorAll('input[name="' + name + '"]').forEach(function (x) {
            var c = x.closest(".radio-card");
            if (c) c.classList.toggle("sel", x.checked);
          });
        });
      });
    });
    var togglesWrap = document.getElementById("site-toggles");
    if (togglesWrap) {
      fetch("/api/sites").then(function (r) { return r.json(); })
        .then(function (sites) {
          window._siteNames = sites || [];
          togglesWrap.innerHTML = "";
          if (!sites || !sites.length) {
            togglesWrap.innerHTML = "<p class=\"plain\">" + t("no_sites") + "</p>";
            return;
          }
          sites.forEach(function (s) {
            var row = document.createElement("label");
            row.className = "toggle-row";
            var main = document.createElement("span");
            main.className = "t-main";
            var nm = document.createElement("span");
            nm.className = "t-name"; nm.textContent = s.name;
            var u = document.createElement("span");
            u.className = "t-url"; u.textContent = s.url;
            main.appendChild(nm);
            main.appendChild(document.createElement("br"));
            main.appendChild(u);
            var cb = document.createElement("input");
            cb.type = "checkbox";
            cb.checked = settings.excludedSites.indexOf(s.id) === -1;
            cb.addEventListener("change", function () {
              var i = settings.excludedSites.indexOf(s.id);
              if (cb.checked && i !== -1) settings.excludedSites.splice(i, 1);
              if (!cb.checked && i === -1) settings.excludedSites.push(s.id);
              saveSettings(settings);
              updateSearchSummary();
            });
            row.appendChild(main);
            row.appendChild(cb);
            togglesWrap.appendChild(row);
          });
          updateSearchSummary();
        })
        .catch(function () {});
    }
    updateSearchSummary();
  }

  /* init language last (it refreshes the dynamic summaries) */
  applyLang(lang);
})();
