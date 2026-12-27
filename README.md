# MXMOINFF AI ATO BET (Wingo 30S)

Telegram panel দিয়ে চলা Wingo 30S অটো-বেট বট।
নতুন Termux-এ নিচের ধাপগুলো একটা একটা করে করলেই সম্পূর্ণ বট চালু হবে।

## ধাপ ১: প্যাকেজ ইনস্টল

```bash
pkg update && pkg upgrade -y
pkg install python git firefox geckodriver tmux termux-api curl -y
pip install pyTelegramBotAPI requests urllib3 psutil seleniumbase selenium
```

## ধাপ ২: GitHub থেকে code নামান

```bash
cd ~
git clone https://github.com/moinmashourrohmanmoin-tech/moin-ai.git
cd moin-ai
```

এতে `moin-ai` নামে ফোল্ডার তৈরি হবে, তার ভিতরে বটের সব code থাকবে।

## ধাপ ৩: বট চালু করুন (২৪ ঘণ্টা মোড)

```bash
./setup24.sh
```

`BOT_TOKEN:` আসলে নিজের Telegram bot token লিখে Enter দিন (লেখা দেখা যাবে না)।
Token `.env` ফাইলে থাকবে, GitHub-এ উঠবে না। কাউকে token পাঠাবেন না।

বট চালু হলে বের হতে: Ctrl+B, তারপর D।
আবার দেখতে: `tmux attach -t bot`
পুরোপুরি বন্ধ করতে: `tmux kill-session -t bot` তারপর `termux-wake-unlock`

সাধারণভাবে চালাতে চাইলে:

```bash
python run_bot.py
```

বন্ধ করতে Ctrl+C।

## ধাপ ৪: Telegram থেকে START

Telegram বটে login করুন, তারপর:

- **TARGET**: কত টাকায় পৌঁছালে বট নিজে বন্ধ হবে
- **STEPS**: কয়টা step, ২ থেকে ১০টা
- **PLAN EDIT**: নিজের মতো step amount, যেমন `2,1,1,1,1,2,5,4` (অটো plan চাইলে লিখুন `auto`)
- শেষে **START** চাপুন

## ২৪ ঘণ্টা চলার শর্ত

- ফোন চালু রাখুন, charger লাগিয়ে রাখুন, internet চালু রাখুন
- Settings → Apps → Termux → Battery → **Unrestricted**
- Recent apps-এ Termux lock করে রাখুন
- **Termux:Boot** app ইনস্টল করে একবার খুলুন, তাহলে ফোন restart হলেও বট নিজে চালু হবে
- বট crash করলে বা নেট গিয়ে ফিরলে নিজে আবার চালু হবে
- ফোন বন্ধ থাকলে বা নেট না থাকলে ওই সময় বেট হবে না

## পরে code update করতে

```bash
cd ~/moin-ai
git pull
./setup24.sh
```

## ফাইল

- `ab.py` — Telegram manager / panel
- `abc.py` — worker, বেট করে
- `run_bot.py` — এক command-এ সব চালু করে
- `wingo_panel_dragon_api.py` — panel API
- `setup24.sh` — ২৪ ঘণ্টা মোড setup করে চালু করে
- `run24.sh` — বটকে ২৪ ঘণ্টা চালিয়ে রাখে, বন্ধ হলে আবার চালু করে

## সাবধানতা

Signal মানেই জেতার গ্যারান্টি না। Step plan-এ পরপর হারলে
বড় টাকা শেষ হয়ে যেতে পারে। ছোট amount দিয়ে শুরু করুন।
