"""Bot-level translations: English (en) and Amharic (am).

Every piece of interface text lives here as (key, English, Amharic).
Use t("key", lang, name=value) to get text; a missing Amharic string falls
back to English. Item names and descriptions come from the API (it receives
the user's language), so they are not in this file.

NOTE: have a native Amharic speaker review the "am" column before launch.
"""
import re

import storage

LANGS = ("en", "am")
DEFAULT = "en"
LANG_LABELS = {"en": "🇬🇧 English", "am": "🇪🇹 አማርኛ"}
MENU_KEYS = ("btn_profile", "btn_my_bids", "btn_new_bids", "btn_draws", "btn_how", "btn_language", "btn_offers")

_T = [
    # ---- bottom menu buttons ----
    ("btn_register", "📝 Register", "📝 ተመዝገብ"),
    ("btn_profile", "👤 Profile", "👤 መገለጫ"),
    ("btn_my_bids", "🎯 My Bids", "🎯 የእኔ ጨረታዎች"),
    ("btn_new_bids", "🆕 New Bids Available", "🆕 አዲስ ጨረታዎች"),
    ("btn_draws", "🏆 Draws", "🏆 ዕጣዎች"),
    ("btn_how", "ℹ️ How it works", "ℹ️ እንዴት ይሰራል"),
    ("btn_language", "🌐 Language", "🌐 ቋንቋ"),
    ("btn_offers", "🎁 Buy it for less", "🎁 በቅናሽ ይግዙ"),
    ("btn_share", "📱 Share my contact", "📱 ስልኬን አጋራ"),
    ("menu_title", "📋 Menu", "📋 ምናሌ"),
    # ---- inline buttons ----
    ("b_orders", "📦 View orders", "📦 ትዕዛዞችን ይመልከቱ"),
    ("b_history", "📜 View auction history", "📜 የጨረታ ታሪክ ይመልከቱ"),
    ("b_settings", "⚙️ Manage account settings", "⚙️ የመለያ ቅንብሮች"),
    ("b_deposit", "💰 Deposit", "💰 ገንዘብ ያስገቡ"),
    ("b_back_profile", "⬅️ Back to profile", "⬅️ ወደ መገለጫ ተመለስ"),
    ("b_cancel_bid", "✖️ Cancel · back to bid items", "✖️ ሰርዝ · ወደ ጨረታዎች ተመለስ"),
    ("b_back_items", "⬅️ Back to bid items", "⬅️ ወደ ጨረታዎች ተመለስ"),
    ("b_past", "📜 Past draws", "📜 ያለፉ ዕጣዎች"),
    ("b_upcoming", "⏳ Upcoming draws", "⏳ መጪ ዕጣዎች"),
    ("b_place_bid", "🎯 Place a bid", "🎯 ተጫረት"),
    ("b_back_draws", "🏆 Back to draws", "🏆 ወደ ዕጣዎች ተመለስ"),
    ("b_prev", "⬅️ Prev", "⬅️ ያለፈ"),
    ("b_next", "Next ➡️", "ቀጣይ ➡️"),
    ("b_refresh", "🔄 Refresh", "🔄 አድስ"),
    ("b_retry", "🔄 Try again", "🔄 እንደገና ሞክር"),
    ("b_terms", "📄 Terms & Conditions", "📄 ደንቦች እና ሁኔታዎች"),
    ("b_privacy", "🔒 Privacy Policy", "🔒 የግላዊነት ፖሊሲ"),
    ("b_start_bidding", "🆕 Start bidding", "🆕 መጫረት ጀምር"),
    ("b_view_my_bids", "🎯 View my bids", "🎯 ጨረታዎቼን ይመልከቱ"),
    ("b_demo_funds", "🧪 Add 500 ETB test funds", "🧪 500 ብር የሙከራ ገንዘብ ጨምር"),
    # ---- start / general ----
    ("lang_pick", "🌐 Choose your language\nቋንቋዎን ይምረጡ", "🌐 Choose your language\nቋንቋዎን ይምረጡ"),
    ("lang_set", "✅ Language set to English.", "✅ ቋንቋ ወደ አማርኛ ተቀይሯል።"),
    ("greet_name", "Hello {name}, welcome to AdisBeauty! 👋\n\n", "ሰላም {name}፣ ወደ AdisBeauty እንኳን በደህና መጡ! 👋\n\n"),
    ("greet_reg", "Choose an option from the menu below.", "ከታች ካለው ምናሌ አማራጭ ይምረጡ።"),
    ("greet_unreg", "To get started, please register using the button below.", "ለመጀመር እባክዎ ከታች ያለውን ቁልፍ ተጠቅመው ይመዝገቡ።"),
    ("help", "Use the menu buttons, or /start to show the menu again.", "የምናሌውን ቁልፎች ይጠቀሙ፣ ወይም ምናሌውን እንደገና ለማሳየት /start ይላኩ።"),
    ("unknown", "Please use the menu buttons below. 👇", "እባክዎ ከታች ያሉትን የምናሌ ቁልፎች ይጠቀሙ። 👇"),
    ("need_register", "Please register first.", "እባክዎ መጀመሪያ ይመዝገቡ።"),
    # ---- registration ----
    ("reg_already", "You're already registered ✅", "አስቀድመው ተመዝግበዋል ✅"),
    ("reg_prompt", "To register, tap the button below to share your contact.\n(Send /cancel to stop.)",
     "ለመመዝገብ ከታች ያለውን ቁልፍ ተጭነው ስልክ ቁጥርዎን ያጋሩ።\n(ለማቆም /cancel ይላኩ።)"),
    ("reg_own", "Please share your own contact using the button.", "እባክዎ ቁልፉን ተጠቅመው የራስዎን ስልክ ቁጥር ያጋሩ።"),
    ("reg_welcome", "Welcome, {name}! 🎉 You're registered.", "እንኳን ደህና መጡ፣ {name}! 🎉 ተመዝግበዋል።"),
    ("reg_not_contact", "Please tap the “{button}” button to register.", "ለመመዝገብ “{button}” የሚለውን ቁልፍ ይጫኑ።"),
    ("reg_phone_taken", "This phone number is already registered with another Telegram account. Please contact support.",
     "ይህ ስልክ ቁጥር በሌላ የቴሌግራም መለያ አስቀድሞ ተመዝግቧል። እባክዎ ድጋፍ ሰጪን ያነጋግሩ።"),
    ("reg_blocked", "Your account has been blocked. Please contact support.", "መለያዎ ታግዷል። እባክዎ ድጋፍ ሰጪን ያነጋግሩ።"),
    ("reg_unavailable", "Registration is temporarily unavailable. Please try again in a moment.",
     "ምዝገባ ለጊዜው አይገኝም። እባክዎ ከትንሽ ቆይታ በኋላ እንደገና ይሞክሩ።"),
    ("reg_cancelled", "Registration cancelled.", "ምዝገባ ተሰርዟል።"),
    # ---- profile & sub-pages ----
    ("prof_text", "👤 Your profile\n\nName: {name}\nPhone: {phone}\nTelegram: {username}\nMember since: {since}\nBalance: {balance} ETB\nTotal bids: {bids}",
     "👤 የእርስዎ መገለጫ\n\nስም: {name}\nስልክ: {phone}\nቴሌግራም: {username}\nአባል የሆኑበት: {since}\nቀሪ ሂሳብ: {balance} ብር\nጠቅላላ ጨረታዎች: {bids}"),
    ("prof_not_set", "not set", "አልተዘጋጀም"),
    ("ord_head", "📦 Your orders", "📦 የእርስዎ ትዕዛዞች"),
    ("ord_empty", "You have no orders yet. Prizes you win will appear here.", "እስካሁን ምንም ትዕዛዝ የለዎትም። ያሸነፉዋቸው ሽልማቶች እዚህ ይታያሉ።"),
    ("ord_line", "• {item}: {status}", "• {item}: {status}"),
    ("ord_pending", "• {item}: pay {amount} ETB (awaiting payment)", "• {item}: {amount} ብር ይክፈሉ (ክፍያ በመጠባበቅ ላይ)"),
    ("ord_paid", "• {item}: {amount} ETB, paid ✅", "• {item}: {amount} ብር፣ ተከፍሏል ✅"),
    ("ord_cancelled", "• {item}: cancelled", "• {item}: ተሰርዟል"),
    # ---- notifications pushed by the backend ----
    ("n_closed", "🔒 <b>Bidding is closed</b> on <b>{title}</b>.\n\nNobody can bid any more. {count} people took part. The result is announced at {date}. The list of bidders is attached; bid amounts stay hidden until then.",
     "🔒 <b>{title}</b> ጨረታ ተዘግቷል።\n\nከዚህ በኋላ ማንም መጫረት አይችልም። {count} ሰዎች ተሳትፈዋል። ውጤቱ በ{date} ይታወጃል። የተጫራቾች ዝርዝር ተያይዟል፤ የጨረታ መጠኖች እስከዚያ ድረስ ተደብቀው ይቆያሉ።"),
    ("n_pdf_locked", "📄 Bidders list · {title}", "📄 የተጫራቾች ዝርዝር · {title}"),
    ("n_pdf_result", "📄 Full ranking · {title}", "📄 ሙሉ ደረጃ · {title}"),
    ("n_won", "🏆 <b>Congratulations!</b>\n\nYour bid of <b>{amount} ETB</b> was the lowest unique bid on <b>{title}</b>. You won!\n\nYou pay exactly {amount} ETB to get your prize. See the details in 👤 Profile → 📦 View orders.",
     "🏆 <b>እንኳን ደስ አለዎት!</b>\n\nበ<b>{title}</b> ላይ ያስገቡት <b>{amount} ብር</b> ዝቅተኛው ልዩ ጨረታ ሆኗል። አሸንፈዋል!\n\nሽልማትዎን ለመቀበል ልክ {amount} ብር ይከፍላሉ። ዝርዝሩን በ👤 መገለጫ → 📦 ትዕዛዞች ውስጥ ይመልከቱ።"),
    ("n_lost", "📢 The result for <b>{title}</b> has been announced.\nWinning bid: <b>{winning} ETB</b>. Your bid(s): {yours} ETB.\nBetter luck next time!",
     "📢 የ<b>{title}</b> ውጤት ታውጇል።\nአሸናፊ ጨረታ፦ <b>{winning} ብር</b>። የእርስዎ ጨረታ፦ {yours} ብር።\nበሚቀጥለው ይሞክሩ!"),
    ("n_extended", "⏳ Nobody has a unique bid yet on <b>{title}</b>, so the draw is extended to <b>{date}</b>.\nYour bid(s) of {yours} ETB stay in, and others can still join!",
     "⏳ በ<b>{title}</b> ላይ እስካሁን ልዩ ጨረታ የለም፤ ስለዚህ ዕጣው እስከ <b>{date}</b> ተራዝሟል።\nየእርስዎ {yours} ብር ጨረታ እንደተጠበቀ ነው፤ ሌሎችም አሁንም መጫረት ይችላሉ!"),
    ("his_head", "📜 Auction history", "📜 የጨረታ ታሪክ"),
    ("his_empty", "No auction history yet. Your past bids will be listed here.", "እስካሁን የጨረታ ታሪክ የለም። ያለፉ ጨረታዎችዎ እዚህ ይዘረዘራሉ።"),
    ("his_line", "• {draw}: {amount} ETB", "• {draw}: {amount} ብር"),
    ("set_text", "⚙️ Account settings\n\nName: {name}\nPhone: {phone}\nLanguage: {language}\n\nMore options are coming soon.",
     "⚙️ የመለያ ቅንብሮች\n\nስም: {name}\nስልክ: {phone}\nቋንቋ: {language}\n\nተጨማሪ አማራጮች በቅርቡ ይመጣሉ።"),
    ("dep_text", "💰 Deposit\n\nCurrent balance: {balance} ETB\n\nPayment methods will be available here soon.",
     "💰 ገንዘብ ማስገባት\n\nአሁን ያለዎት ቀሪ ሂሳብ: {balance} ብር\n\nየክፍያ አማራጮች በቅርቡ እዚህ ይገኛሉ።"),
    ("dep_demo", "\n\n🧪 Demo mode: you can add test funds below.", "\n\n🧪 የሙከራ ሁነታ፦ ከታች የሙከራ ገንዘብ መጨመር ይችላሉ።"),
    ("dep_off", "Demo funds are turned off.", "የሙከራ ገንዘብ ጠፍቷል።"),
    ("draws_ask", "Which draws would you like to see?", "የትኞቹን ዕጣዎች ማየት ይፈልጋሉ?"),
    # ---- lists: headers, loading, empty ----
    ("hdr_new", "🆕 New bids", "🆕 አዲስ ጨረታዎች"),
    ("hdr_mine", "🎯 My bids", "🎯 የእኔ ጨረታዎች"),
    ("hdr_past", "📜 Past draws", "📜 ያለፉ ዕጣዎች"),
    ("hdr_up", "⏳ Upcoming draws", "⏳ መጪ ዕጣዎች"),
    ("hdr_bid", "🎯 Place a bid", "🎯 ተጫረት"),
    ("ld_new", "Fetching available bids", "ያሉ ጨረታዎችን በማምጣት ላይ"),
    ("ld_mine", "Loading your bids", "ጨረታዎችዎን በመጫን ላይ"),
    ("ld_past", "Loading past draws", "ያለፉ ዕጣዎችን በመጫን ላይ"),
    ("ld_up", "Loading upcoming draws", "መጪ ዕጣዎችን በመጫን ላይ"),
    ("em_new", "😕 No bids are available right now. Check back soon!", "😕 አሁን ምንም ጨረታ የለም። በቅርቡ እንደገና ይመልከቱ!"),
    ("em_mine", "🎯 You haven't placed any bids yet.\nTap “{button}” to place your first one.",
     "🎯 እስካሁን ምንም ጨረታ አላስገቡም።\nየመጀመሪያ ጨረታዎን ለማስገባት “{button}” ይጫኑ።"),
    ("em_past", "No completed draws yet.", "እስካሁን የተጠናቀቀ ዕጣ የለም።"),
    ("em_up", "😕 No upcoming draws right now. Check back soon!", "😕 አሁን መጪ ዕጣዎች የሉም። በቅርቡ እንደገና ይመልከቱ!"),
    # ---- errors & notices ----
    ("err_wrap", "⚠️ {error}\nPlease try again.", "⚠️ {error}\nእባክዎ እንደገና ይሞክሩ።"),
    ("err_generic", "⚠️ Something went wrong on our side. Please try again.", "⚠️ በእኛ በኩል ችግር ተፈጥሯል። እባክዎ እንደገና ይሞክሩ።"),
    ("err_service", "The service is temporarily unavailable. Please try again in a moment.",
     "አገልግሎቱ ለጊዜው አይገኝም። እባክዎ ከትንሽ ቆይታ በኋላ እንደገና ይሞክሩ።"),
    ("api_timeout", "The server took too long to respond.", "አገልጋዩ ለመመለስ በጣም ዘግይቷል።"),
    ("api_http", "The server returned an error ({status}).", "አገልጋዩ ስህተት መልሷል ({status})።"),
    ("api_network", "Couldn't reach the server.", "አገልጋዩን ማግኘት አልተቻለም።"),
    ("api_format", "The server sent data in an unexpected format.", "አገልጋዩ ያልተጠበቀ ቅርጸት ያለው መረጃ ልኳል።"),
    ("tst_expired", "This list has expired. Reloading…", "ይህ ዝርዝር ጊዜው አልፎበታል። እንደገና በመጫን ላይ…"),
    ("tst_invalid", "⚠️ That page isn't valid.", "⚠️ ይህ ገጽ ትክክል አይደለም።"),
    ("tst_first", "⛔ You're already on the first item.", "⛔ አስቀድመው የመጀመሪያው ንጥል ላይ ነዎት።"),
    ("tst_last", "⛔ That's the last item. There are only {total}.", "⛔ ይህ የመጨረሻው ንጥል ነው። በጠቅላላው {total} ብቻ ናቸው።"),
    ("tst_unknown", "⚠️ Unknown list.", "⚠️ ያልታወቀ ዝርዝር።"),
    ("tst_loading", "Loading…", "በመጫን ላይ…"),
    # ---- item cards ----
    ("u_d", "d", " ቀን"), ("u_h", "h", " ሰዓት"), ("u_m", "m", " ደቂቃ"),
    ("c_id", "🆔 Item ID: <code>#{id}</code>", "🆔 የንጥል መለያ: <code>#{id}</code>"),
    ("c_date", "🗓 Draw date: <b>{when}</b>", "🗓 የዕጣ ቀን: <b>{when}</b>"),
    ("c_date_plain", "🗓 Draw date: {when}", "🗓 የዕጣ ቀን: {when}"),
    ("c_closes", "⏳ Closes in: {left}", "⏳ የሚዘጋው በ: {left}"),
    ("c_closed", "🔒 Bidding closed", "🔒 ጨረታው ተዘግቷል"),
    ("c_fee", "💰 Bid fee: {fee} ETB", "💰 የጨረታ ክፍያ: {fee} ብር"),
    ("c_range", "🎯 Bid range: 0.01 – {max} ETB", "🎯 የጨረታ ክልል: 0.01 – {max} ብር"),
    ("c_nonref", "<i>ⓘ Bid fee is non-refundable.</i>", "<i>ⓘ የጨረታ ክፍያ አይመለስም።</i>"),
    ("c_mini_fee", "💰 {fee} ETB fee · non-refundable", "💰 የ{fee} ብር ክፍያ · አይመለስም"),
    ("c_winner", "🏆 <b>WINNER · {winner}</b>", "🏆 <b>አሸናፊ · {winner}</b>"),
    ("c_winbid", "🎯 Winning bid: <b>{bid} ETB</b>", "🎯 አሸናፊ ጨረታ: <b>{bid} ብር</b>"),
    ("c_announced", "📢 Announced: {when}", "📢 የታወጀው: {when}"),
    ("c_total", "👥 Total bids: {n}", "👥 ጠቅላላ ጨረታዎች: {n}"),
    ("c_yourbids", "💵 Your bids ({count}):", "💵 የእርስዎ ጨረታዎች ({count})፦"),
    ("c_bid_row", "{n}. <b>{amount} ETB</b> · {when}", "{n}. <b>{amount} ብር</b> · {when}"),
    ("c_won", "🏆 <b>You won!</b>", "🏆 <b>አሸንፈዋል!</b>"),
    ("c_done", "✅ Draw completed · winning bid {bid} ETB", "✅ ዕጣው ተጠናቋል · አሸናፊ ጨረታ {bid} ብር"),
    ("c_active", "⏳ <b>Active</b> · closes in {left}", "⏳ <b>ንቁ</b> · የሚዘጋው በ {left}"),
    ("c_await", "🔒 Closed · awaiting results", "🔒 ተዘግቷል · ውጤት በመጠበቅ ላይ"),
    ("c_na", "ℹ️ Draw details unavailable", "ℹ️ የዕጣ ዝርዝር አልተገኘም"),
    # ---- bid flow ----
    ("bid_prompt", "🎯 <b>{title}</b> (ID #{id})\n\nType a bid amount in ETB, like 5, 12.5 or 0.33.\n\n• Between {min} and {max} ETB\n• Up to 2 decimal places\n• You can place {left} more bid(s), each with a different amount\n\n💰 Bid fee: {fee} ETB for <b>each</b> bid (non-refundable)\nYour balance: {balance} ETB\n\n<i>Nothing is charged until you tap Pay.</i>{mine}",
     "🎯 <b>{title}</b> (ID #{id})\n\nየጨረታ መጠን በብር ይጻፉ፤ ለምሳሌ 5፣ 12.5 ወይም 0.33።\n\n• ከ{min} እስከ {max} ብር\n• ቢበዛ 2 የአስርዮሽ ቦታዎች\n• ተጨማሪ {left} ጨረታ ማስገባት ይችላሉ፤ እያንዳንዱ የተለየ መጠን\n\n💰 የጨረታ ክፍያ፦ ለ<b>እያንዳንዱ</b> ጨረታ {fee} ብር (አይመለስም)\nቀሪ ሂሳብዎ፦ {balance} ብር\n\n<i>ክፈል እስኪጫኑ ድረስ ምንም አይቆረጥም።</i>{mine}"),
    ("bid_try", "❌ {error}\n\nPlease try again, for example 5, 12.5 or 0.33.", "❌ {error}\n\nእባክዎ እንደገና ይሞክሩ፤ ለምሳሌ 5፣ 12.5 ወይም 0.33።"),
    ("err_nan", "That doesn't look like a valid amount. Type a number like 5, 12.5 or 0.33.", "ይህ ትክክለኛ መጠን አይመስልም። እንደ 5፣ 12.5 ወይም 0.33 ያለ ቁጥር ይጻፉ።"),
    ("err_dec", "Please use at most 2 decimal places (like 1.25, not 1.222).", "እባክዎ ቢበዛ 2 የአስርዮሽ ቦታዎችን ይጠቀሙ (ለምሳሌ 1.25፣ 1.222 አይሆንም)።"),
    ("err_min", "The bid must be at least {min} ETB.", "ጨረታው ቢያንስ {min} ብር መሆን አለበት።"),
    ("err_max", "The highest bid allowed for this item is {max} ETB.", "ለዚህ ንጥል የሚፈቀደው ከፍተኛ ጨረታ {max} ብር ነው።"),
    ("bid_low", "💰 <b>Not enough balance</b>\n\nThe bid fee for <b>{title}</b> is {fee} ETB, but your balance is {balance} ETB.\nPlease deposit at least {need} ETB to place this bid.",
     "💰 <b>ቀሪ ሂሳብዎ በቂ አይደለም</b>\n\nለ<b>{title}</b> የጨረታ ክፍያ {fee} ብር ነው፤ ቀሪ ሂሳብዎ ግን {balance} ብር ነው።\nይህን ጨረታ ለማስገባት ቢያንስ {need} ብር ያስገቡ።"),
    ("bid_ok", "✅ <b>Paid!</b> {count} bid(s) placed on {title} (#{id}):\n{amounts} ETB\n\n💰 Bid fees charged: {total} ETB · New balance: {balance} ETB\nYou can see them anytime in 🎯 My Bids.",
     "✅ <b>ተከፍሏል!</b> በ{title} (#{id}) ላይ {count} ጨረታ ገብቷል፦\n{amounts} ብር\n\n💰 የተቆረጠ የጨረታ ክፍያ፦ {total} ብር · አዲስ ቀሪ ሂሳብ፦ {balance} ብር\nበማንኛውም ጊዜ በ🎯 የእኔ ጨረታዎች ውስጥ ማየት ይችላሉ።"),
    ("bid_mine", "\n\n✅ Already paid on this item: {amounts} ETB",
     "\n\n✅ በዚህ ንጥል የከፈሉባቸው፦ {amounts} ብር"),
    ("cart_text", "🧾 <b>Your bids on {title}</b> (ID #{id})\n\n{rows}{mine}\n\n💰 Bid fee: {count} × {fee} = <b>{total} ETB</b>\nYour balance: {balance} ETB\n\n<i>Not paid yet. Remove any bid below, add another, or pay.</i>{note}",
     "🧾 <b>በ{title} ላይ ያሉ ጨረታዎችዎ</b> (ID #{id})\n\n{rows}{mine}\n\n💰 የጨረታ ክፍያ፦ {count} × {fee} = <b>{total} ብር</b>\nቀሪ ሂሳብዎ፦ {balance} ብር\n\n<i>ገና አልተከፈለም። ከታች ማንኛውንም ጨረታ ማስወገድ፣ ሌላ መጨመር ወይም መክፈል ይችላሉ።</i>{note}"),
    ("cart_row", "{n}. <b>{amount} ETB</b>",
     "{n}. <b>{amount} ብር</b>"),
    ("cart_dup", "You already have a bid of {amount} ETB on this item. Choose a different amount.",
     "በዚህ ንጥል ላይ የ{amount} ብር ጨረታ አስቀድመው አለዎት። የተለየ መጠን ይምረጡ።"),
    ("cart_full", "You have reached {max} bids on this item.",
     "በዚህ ንጥል ላይ {max} ጨረታዎች ላይ ደርሰዋል።"),
    ("cart_nofunds", "Your balance does not cover another bid. Pay for the bids above, or deposit first.",
     "ቀሪ ሂሳብዎ ለተጨማሪ ጨረታ አይበቃም። ከላይ ያሉትን ይክፈሉ ወይም መጀመሪያ ገንዘብ ያስገቡ።"),
    ("cart_cancelled", "All bids cancelled. Nothing was charged.",
     "ሁሉም ጨረታዎች ተሰርዘዋል። ምንም አልተቆረጠም።"),
    ("bid_max", "⚠️ <b>You've placed all {max} bids on {title}</b>\n\nYour bids: {amounts} ETB\n\nYou can check them in 🎯 My Bids, or choose another item.",
     "⚠️ <b>በ{title} ላይ {max}ቱንም ጨረታዎች አስገብተዋል</b>\n\nጨረታዎችዎ፦ {amounts} ብር\n\nበ🎯 የእኔ ጨረታዎች ውስጥ ማየት ወይም ሌላ ንጥል መምረጥ ይችላሉ።"),
    ("b_cart_add", "➕ Add another bid ({left} left)",
     "➕ ሌላ ጨረታ ጨምር ({left} ቀርቷል)"),
    ("b_cart_rm", "✖️ Remove {amount}",
     "✖️ {amount} አስወግድ"),
    ("b_cart_back", "⬅️ Back to my list", "⬅️ ወደ ዝርዝሬ ተመለስ"),
    ("b_cart_clear", "🗑 Cancel all",
     "🗑 ሁሉንም ሰርዝ"),
    ("b_cart_pay", "✅ Pay {total} ETB",
     "✅ {total} ብር ክፈል"),
    ("b_bid_more", "➕ Bid more on this item ({left} left)",
     "➕ በዚህ ንጥል ላይ ተጨማሪ ተጫረት ({left} ቀርቷል)"),
    ("al_expired", "This list has expired. Please open the bid items again.", "ይህ ዝርዝር ጊዜው አልፎበታል። እባክዎ የጨረታዎቹን ዝርዝር እንደገና ይክፈቱ።"),
    ("al_closed", "Bidding on this item has closed.", "በዚህ ንጥል ላይ ጨረታው ተዘግቷል።"),
    ("bid_wrong", "Something went wrong. Please try again.", "ችግር ተፈጥሯል። እባክዎ እንደገና ይሞክሩ።"),
    # ---- how it works ----
    ("how_text",
     "<b>HOW BIDDING WORKS</b>\n\n1️⃣ <b>Choose your bid amount</b>\nEnter the amount you want to bid. Nobody can see what others entered.\n\n2️⃣ <b>Pay the bid fee</b>\nEach bid costs a small flat fee. You can place up to 5 bids on an item, each a different amount. Paying confirms your entries.\n\n3️⃣ <b>Lowest unique wins</b>\nAfter settlement, the lowest amount entered by only one bidder wins. The winner then pays that exact amount.\n\n💡 <b>Example</b>\nBid amounts of 2, 2, 4, 5, 5 → <b>4 wins</b>. It is the lowest amount entered by only one bidder.\n\n<pre>2  ✖ entered twice\n4  ✔ lowest unique → WINS\n5  ✖ entered twice</pre>\n<i>18+ only. Bid fees are non-refundable. Please bid responsibly.\n© 2026 AdisBeauty · Lowest unique bid wins</i>",
     "<b>ጨረታ እንዴት ይሰራል</b>\n\n1️⃣ <b>የጨረታ መጠንዎን ይምረጡ</b>\nመጫረት የሚፈልጉትን መጠን ያስገቡ። ሌሎች ያስገቡትን ማንም ማየት አይችልም።\n\n2️⃣ <b>የጨረታ ክፍያውን ይክፈሉ</b>\nእያንዳንዱ ጨረታ አነስተኛ ቋሚ ክፍያ አለው። በአንድ ንጥል ላይ እስከ 5 የተለያዩ መጠኖችን መጫረት ይችላሉ። መክፈልዎ ተሳትፎዎን ያረጋግጣል።\n\n3️⃣ <b>ዝቅተኛው ልዩ ጨረታ ያሸንፋል</b>\nከመዝጊያ በኋላ፣ በአንድ ተጫራች ብቻ የገባው ዝቅተኛው መጠን ያሸንፋል። አሸናፊው ከዚያ ልክ ያንኑ መጠን ይከፍላል።\n\n💡 <b>ምሳሌ</b>\nየጨረታ መጠኖች 2፣ 2፣ 4፣ 5፣ 5 ቢሆኑ → <b>4 ያሸንፋል</b>። በአንድ ተጫራች ብቻ የገባው ዝቅተኛው መጠን ነው።\n\n<pre>2  ✖ ሁለት ጊዜ ገብቷል\n4  ✔ ዝቅተኛው ልዩ → ያሸንፋል\n5  ✖ ሁለት ጊዜ ገብቷል</pre>\n<i>ከ18 ዓመት በላይ ብቻ። የጨረታ ክፍያ አይመለስም። እባክዎ በኃላፊነት ይጫረቱ።\n© 2026 AdisBeauty · ዝቅተኛው ልዩ ጨረታ ያሸንፋል</i>"),
    # ---- Telebirr deposit (receipt) ----
    ("dep_text2", "💰 <b>Deposit</b>\n\nCurrent balance: <b>{balance} ETB</b>\n\n1️⃣ Send the money with Telebirr to:\n📱 <code>{number}</code>\n👤 {holder}{note}\n\n2️⃣ Tap <b>I sent the money</b>, enter the amount and send a photo of the receipt.\n3️⃣ We check it and add the money to your wallet. You will get a message.{pending}",
     "💰 <b>ገንዘብ ማስገባት</b>\n\nአሁን ያለዎት ቀሪ ሂሳብ፦ <b>{balance} ብር</b>\n\n1️⃣ በቴሌብር ገንዘቡን ወደዚህ ይላኩ፦\n📱 <code>{number}</code>\n👤 {holder}{note}\n\n2️⃣ <b>ገንዘብ ልኬያለሁ</b> የሚለውን ይጫኑ፣ መጠኑን ያስገቡ እና የደረሰኙን ፎቶ ይላኩ።\n3️⃣ ደረሰኙን አረጋግጠን ገንዘቡን ወደ ቦርሳዎ እንጨምራለን። መልዕክት ይደርስዎታል።{pending}"),
    ("dep_note", "\n\nℹ️ {note}", "\n\nℹ️ {note}"),
    ("dep_pending", "\n\n⏳ Waiting for approval: {count} deposit(s), {total} ETB.", "\n\n⏳ ማረጋገጫ በመጠበቅ ላይ፦ {count} ገንዘብ ማስገባት፣ {total} ብር።"),
    ("dep_nonum", "💰 Deposits are not available right now: the payment number is not set up yet. Please try again later.",
     "💰 ገንዘብ ማስገባት አሁን አይገኝም፤ የክፍያ ቁጥሩ እስካሁን አልተዘጋጀም። እባክዎ ቆይተው ይሞክሩ።"),
    ("b_dep_sent", "📤 I sent the money", "📤 ገንዘብ ልኬያለሁ"),
    ("b_dep_cancel", "✖️ Cancel", "✖️ ተው"),
    ("dep_ask_amount", "💵 How much did you send (ETB)? Type the amount, for example 500.",
     "💵 ምን ያህል ብር ላኩ? መጠኑን ይጻፉ፤ ለምሳሌ 500።"),
    ("dep_bad_amount", "❌ That is not a valid amount. Type a number between 1 and 100000, for example 500.",
     "❌ መጠኑ ትክክል አይደለም። ከ1 እስከ 100000 ያለ ቁጥር ይጻፉ፤ ለምሳሌ 500።"),
    ("dep_ask_photo", "📸 Now send a <b>photo of the Telebirr receipt</b> for {amount} ETB (as a photo, not a file).",
     "📸 አሁን የ{amount} ብር <b>የቴሌብር ደረሰኝ ፎቶ</b> ይላኩ (እንደ ፎቶ እንጂ እንደ ፋይል አይደለም)።"),
    ("dep_need_photo", "❌ Please send the receipt as a photo.", "❌ እባክዎ ደረሰኙን እንደ ፎቶ ይላኩ።"),
    ("dep_sent", "✅ <b>Received!</b>\n\nYour deposit of <b>{amount} ETB</b> is waiting for approval. We will message you as soon as it is added to your wallet.",
     "✅ <b>ደርሶናል!</b>\n\nየ<b>{amount} ብር</b> ገንዘብ ማስገባትዎ ማረጋገጫ በመጠበቅ ላይ ነው። ወደ ቦርሳዎ እንደተጨመረ መልዕክት እንልካለን።"),
    ("dep_many", "⏳ You already have several deposits waiting for approval. Please wait until they are checked.",
     "⏳ ማረጋገጫ የሚጠብቁ ብዙ ገንዘብ ማስገባቶች አሉዎት። እስኪረጋገጡ ድረስ ይጠብቁ።"),
    ("dep_cancelled", "Deposit cancelled.", "ገንዘብ ማስገባት ተሰርዟል።"),
    ("n_dep_ok", "✅ <b>Deposit approved</b>\n\n<b>{amount} ETB</b> was added to your wallet. New balance: <b>{balance} ETB</b>. Good luck with your bids!",
     "✅ <b>ገንዘብ ማስገባት ጸድቋል</b>\n\n<b>{amount} ብር</b> ወደ ቦርሳዎ ተጨምሯል። አዲስ ቀሪ ሂሳብ፦ <b>{balance} ብር</b>። መልካም ጨረታ!"),
    ("n_dep_no", "❌ <b>Deposit not approved</b>\n\nWe could not approve your deposit of {amount} ETB.{reason}\n\nPlease check the receipt and try again, or contact us.",
     "❌ <b>ገንዘብ ማስገባት አልጸደቀም</b>\n\nየ{amount} ብር ገንዘብ ማስገባትዎን ማጽደቅ አልቻልንም።{reason}\n\nእባክዎ ደረሰኙን ያረጋግጡ እና እንደገና ይሞክሩ፣ ወይም ያግኙን።"),
    ("n_dep_reason", "\nReason: {reason}", "\nምክንያት፦ {reason}"),
    # ---- second chance (buy at a discount) ----
    ("b_offers", "🎁 Buy it for less", "🎁 በቅናሽ ይግዙ"),
    ("b_buy", "🛒 Buy for {price} ETB", "🛒 በ{price} ብር ግዛ"),
    ("b_buy_yes", "✅ Yes, buy now", "✅ አዎ፣ አሁን ግዛ"),
    ("b_back_offers", "⬅️ Back to Buy it for less", "⬅️ ወደ በቅናሽ ይግዙ ተመለስ"),
    ("n_lost_offer", "\n\n🎁 <b>Buy it for less:</b> get it from us for <b>{price} ETB</b> instead of {list_price} ETB (<b>{discount}% off</b>). Offer valid until {date}.",
     "\n\n🎁 <b>በቅናሽ ይግዙ፦</b> ከ{list_price} ብር ይልቅ በ<b>{price} ብር</b> ከእኛ ይግዙ (<b>{discount}% ቅናሽ</b>)። ቅናሹ እስከ {date} ድረስ ይሰራል።"),
    ("off_head", "🎁 <b>Buy it for less</b>\n\nDidn't win? Buy the item from us at {discount}% off, within one week of the result. You can buy each item once; the price is taken from your wallet.",
     "🎁 <b>በቅናሽ ይግዙ</b>\n\nአላሸነፉም? ውጤቱ ከወጣ በኋላ በአንድ ሳምንት ውስጥ እቃውን ከእኛ በ{discount}% ቅናሽ ይግዙ። እያንዳንዱን እቃ አንድ ጊዜ መግዛት ይችላሉ፤ ዋጋው ከቦርሳዎ ይቀነሳል።"),
    ("off_empty", "Nothing to buy for less right now. When you bid on an item and do not win, you can buy it here at a discount for one week.",
     "አሁን በቅናሽ የሚገዙት ምንም የለም። ጨርተው ካላሸነፉ እቃውን እዚህ ለአንድ ሳምንት በቅናሽ መግዛት ይችላሉ።"),
    ("off_line_open", "🛍 <b>{title}</b>\n<s>{list_price}</s> → <b>{price} ETB</b> ({discount}% off) · until {date}",
     "🛍 <b>{title}</b>\n<s>{list_price}</s> → <b>{price} ብር</b> ({discount}% ቅናሽ) · እስከ {date}"),
    ("off_line_bought", "✅ <b>{title}</b> · {price} ETB · bought, we will deliver it",
     "✅ <b>{title}</b> · {price} ብር · ተገዝቷል፣ እናደርሰዋለን"),
    ("off_line_delivered", "📦 <b>{title}</b> · {price} ETB · delivered", "📦 <b>{title}</b> · {price} ብር · ደርሷል"),
    ("off_confirm", "🛒 Buy <b>{title}</b> for <b>{price} ETB</b> ({discount}% off {list_price} ETB)?\n\nYour balance: {balance} ETB. The price is taken from your wallet now.",
     "🛒 <b>{title}</b>ን በ<b>{price} ብር</b> ({discount}% ቅናሽ፣ ከ{list_price} ብር) መግዛት ይፈልጋሉ?\n\nቀሪ ሂሳብዎ፦ {balance} ብር። ዋጋው አሁን ከቦርሳዎ ይቀነሳል።"),
    ("off_bought", "✅ <b>Bought!</b>\n\n<b>{title}</b> is yours for {price} ETB. We will contact you to deliver it. New balance: {balance} ETB.",
     "✅ <b>ተገዝቷል!</b>\n\n<b>{title}</b> በ{price} ብር የእርስዎ ሆኗል። ለማድረስ እናገኝዎታለን። አዲስ ቀሪ ሂሳብ፦ {balance} ብር።"),
    ("off_low", "💰 <b>Not enough balance</b>\n\nThe price is {required} ETB but your balance is {balance} ETB. Deposit at least {need} ETB, then come back to this offer.",
     "💰 <b>ቀሪ ሂሳብ በቂ አይደለም</b>\n\nዋጋው {required} ብር ነው፤ ቀሪ ሂሳብዎ {balance} ብር ነው። ቢያንስ {need} ብር ያስገቡ፣ ከዚያ ወደዚህ ቅናሽ ይመለሱ።"),
    ("off_gone", "This offer is no longer available (expired or already bought).", "ይህ ቅናሽ አይገኝም (ጊዜው አልፏል ወይም ተገዝቷል)።"),
]

STRINGS = {"en": {k: e for k, e, a in _T}, "am": {k: a for k, e, a in _T}}


def t(key: str, lang: str = DEFAULT, **kw) -> str:
    """Translated text. Falls back to English if the language lacks the key."""
    text = STRINGS.get(lang, {}).get(key) or STRINGS[DEFAULT][key]
    return text.format(**kw) if kw else text


def lang_of(update) -> str:
    """The language this user picked (English until they choose)."""
    return storage.get_lang(update.effective_user.id)


def pattern(key: str) -> str:
    """Regex matching a button's label in ANY language (for MessageHandler)."""
    return "^(" + "|".join(re.escape(STRINGS[l][key]) for l in LANGS) + ")$"


def menu_pattern() -> str:
    return "^(" + "|".join(re.escape(STRINGS[l][k]) for l in LANGS for k in MENU_KEYS) + ")$"


def key_for(text: str) -> str | None:
    """Which menu button a label belongs to, in any language."""
    for k in MENU_KEYS + ("btn_register",):
        if any(STRINGS[l][k] == text for l in LANGS):
            return k
    return None
