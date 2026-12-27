WINZY WINGO PANEL VERSION (আলাদা copy) — ভিডিওর মতো এক স্ক্রিনে
================================================================
এটা আলাদা copy। Main GitHub repo (moin-ai) একদম পরিবর্তন করা হয়নি,
push-ও করা হয়নি। আসল ~/Ai folder-ও ছোঁয়া হবে না, নতুন folder-এ চালালে।

কী দেখবে (ভিডিওর মতো)
----------------------
ফোনের browser-এ এক স্ক্রিনে:
- পেছনে আসল game page-এর ছবি (screenshot)
- ওপরে ডানদিকে কালো WINZY WINGO panel: LIVE BAL / TARGET, BET,
  STEP, SIGNAL, timer, W/L
- লাল STOP TRADE button — চাপলেই বট পরের bet-এর আগে থেমে যাবে
Signal আগের মতোই: signal.json-এর final signal, NO_FLIP। বদলায়নি।

Termux-এ চালানো (ঠিক command)
------------------------------
আগে পুরোনো বট চলতে থাকলে Ctrl+C দিয়ে বন্ধ করো (দুই বট একসাথে নয়)।

  cd ~/storage/downloads
  unzip -o moin-ai-panel.zip
  cd moin-ai-panel
  ./setup24.sh

খেয়াল করো: unzip-এর সাথে -d দেবে না, zip-এর ভিতরে আগেই
moin-ai-panel folder আছে। -d দিলে folder-এর ভিতরে আরেকটা folder হবে।

BOT_TOKEN: আসলে নিজের token বসিয়ে Enter দাও (লেখা দেখা যাবে না,
কাউকে token পাঠাবে না)। তারপর Telegram বটে login করে
TARGET / STEPS / PLAN EDIT ঠিক করে START দাও।

Panel দেখা
----------
START দেওয়ার পর ফোনের browser-এ খোলো:
  http://127.0.0.1:8899/
Game page আর panel একসাথে দেখা যাবে, ভিডিওর মতো।
প্রথমে "game page loading..." দেখালে একটু অপেক্ষা করো,
trading শুরু হলে game page-এর ছবি আসবে।

সত্যি কথাটা জেনে রাখো
----------------------
Game page-এর ছবিটা screenshot, প্রতি কয়েক সেকেন্ডে নতুন ছবি আসে।
এটা smooth video না, ছবি বদলে বদলে যাবে। Bet-এর সময় যাতে
কোনো round miss না হয়, সেই জন্য bet window-এর বাইরেই ছবি তোলা হয়।
Panel-এর balance/bet/step প্রতি ১ সেকেন্ডে update হয়।

সাবধানতা
--------
Signal/step plan মানেই জেতার গ্যারান্টি না। পরপর হারলে বড় টাকা
শেষ হতে পারে। প্রথম test ছোট amount দিয়ে করো।
পছন্দ না হলে এই folder মুছে ফেললেই শেষ, আসল বট আর GitHub অক্ষত থাকবে।
