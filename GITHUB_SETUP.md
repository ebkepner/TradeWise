# How to Put TradeWise on GitHub

Follow these steps to host TradeWise on GitHub so anyone can install it with one command.

---

## Step 1 — Create a GitHub Account

1. Go to **github.com**
2. Click **Sign Up**
3. Choose a username — this will be in your install URL
   - Example username: `elisakepner` or `tradewise-app`
4. Verify your email

---

## Step 2 — Create a New Repository

1. Click the **+** in the top right → **New repository**
2. Repository name: `tradewise`
3. Description: `TradeWise — Intelligent Daily Trading System`
4. Set to **Public** (required for the one-line install to work)
5. Check **Add a README file**
6. Click **Create repository**

---

## Step 3 — Upload the Files

### Option A — GitHub Web Interface (easiest)

1. In your new repo, click **Add file → Upload files**
2. Upload these files one at a time:
   - `install_tradewise.sh` → root of repo
   - `frontend/index.html` → create folder `frontend/`
   - `backend/bot.py` → create folder `backend/`
   - `docs/SETUP_GUIDE.md` → create folder `docs/`
   - `docs/TRADEWISE_SETUP_PROMPT.md` → same `docs/` folder
   - `README.md` → root of repo

### Option B — Git Command Line

```bash
git clone https://github.com/YOUR_USERNAME/tradewise.git
cd tradewise
# Copy all the TradeWise files here
git add .
git commit -m "Initial TradeWise release"
git push origin main
```

---

## Step 4 — Update the Install URL

Once uploaded, your install command will be:

```bash
curl -o install_tradewise.sh https://raw.githubusercontent.com/YOUR_USERNAME/tradewise/main/install_tradewise.sh && bash install_tradewise.sh
```

Replace `YOUR_USERNAME` with your actual GitHub username.

Also update the URL in `docs/TRADEWISE_SETUP_PROMPT.md` — find the line that says:
```
curl -o install_tradewise.sh https://raw.githubusercontent.com/tradewise-app/tradewise/main/install_tradewise.sh
```
And change `tradewise-app` to your username.

---

## Step 5 — Share with Friends

Send your friend two things:

1. **The setup prompt** — contents of `docs/TRADEWISE_SETUP_PROMPT.md`
   - They paste this into claude.ai
   - Claude walks them through everything

2. **The install command** (they'll need it in Step 7 of setup):
   ```
   curl -o install_tradewise.sh https://raw.githubusercontent.com/YOUR_USERNAME/tradewise/main/install_tradewise.sh && bash install_tradewise.sh
   ```

That's it. They open Claude, paste the prompt, and Claude does the rest.

---

## Optional — Make It Look Professional

**Add a website to your repo:**
1. Go to repo Settings → Pages
2. Source: Deploy from branch → main
3. Your README will be at: `https://YOUR_USERNAME.github.io/tradewise`

**Pin the repo to your GitHub profile:**
1. Go to your GitHub profile
2. Click "Customize your profile" → Pin a repository
3. Select tradewise

---

## Keeping It Updated

When you make improvements to TradeWise:
1. Update the files in your GitHub repo
2. All new users who install will automatically get the latest version
3. Existing users need to re-run the installer to update

---

*Questions? Ask Claude.*
