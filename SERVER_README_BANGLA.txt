SERVER VERSION - ভিডিওর মতো বট server-এ চলবে, ফোন/PC থেকে screen দেখা যাবে
====================================================================

এটা কী:
- বট চলবে server (VPS) এর ভিতরে, Firefox চোখে দেখা যাবে
- noVNC দিয়ে ফোন/PC browser-এ server-এর screen দেখা ও control করা যাবে
- Game page-এর ওপরে WINZY WINGO panel থাকবে, ভিডিওর মতো
- ফোন বন্ধ থাকলেও বট চলবে (server-এর নিজের নেট আছে)

------------------------------------------------------------
ক) Oracle / VPS (Ubuntu) এ চালানো
------------------------------------------------------------
1. Server-এ SSH দিয়ে ঢুকে Docker বসাও:
   curl -fsSL https://get.docker.com | sh
2. এই zip server-এ তুলে খোলো:
   unzip moin-ai-server.zip
   cd moin-ai-server
3. .env ফাইল বানাও (নিজের token আর strong password দাও, কাউকে দিও না):
   cp .env.example .env
   nano .env
   BOT_TOKEN=তোমার_telegram_bot_token
   VNC_PASSWORD=শক্ত_একটা_password
4. চালু করো:
   docker compose up -d --build
5. ফোন/PC browser-এ খোলো:
   http://SERVER_IP:6080/vnc.html
   Connect চেপে VNC password দাও। Server-এর screen দেখবে।
6. Telegram-এ বটে login করে TARGET/STEPS ঠিক করে START দাও।
   noVNC screen-এ Firefox-এ game page + WINZY WINGO panel দেখবে।

বন্ধ করতে: docker compose down
Log দেখতে: docker compose logs -f

Oracle free server হলে: Oracle console-এ 6080 port খুলতে হবে
(VCN > Security List > Ingress Rule: TCP 6080), আর server-এর
firewall-এও: sudo iptables -I INPUT -p tcp --dport 6080 -j ACCEPT

------------------------------------------------------------
খ) Railway তে চালানো
------------------------------------------------------------
- Railway free না, card/paid plan লাগে।
- GitHub repo থেকে deploy করে Dockerfile বেছে নাও।
- Variables-এ BOT_TOKEN আর VNC_PASSWORD বসাও।
- Networking-এ port 6080 expose করে public domain নাও,
  তারপর https://তোমার-domain/vnc.html খোলো।

------------------------------------------------------------
সাবধানতা (খুব জরুরি)
------------------------------------------------------------
- VNC password শক্ত দাও, কাউকে দিও না। Password যার কাছে,
  সে server screen control করে বট আর game login সব নিতে পারবে।
- BOT_TOKEN কাউকে পাঠিও না, .env ফাইল GitHub-এ তুলো না।
- Game site মাঝে মাঝে server (datacenter) IP block করে।
  প্রথমে ছোট amount-এ test করো, login/bet হয় কিনা দেখো।
- Signal আর step plan জেতার guarantee দেয় না।
  পরপর হারলে balance শেষ হতে পারে।
