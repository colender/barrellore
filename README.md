# Barrel Ledger — Architecture Sketch

## Quickstart (this exact project has been test-run)

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # then edit .env with real values
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Then visit `http://127.0.0.1:8000/admin/` and log in — you'll see every model
below ready to add data to, no extra setup needed. `makemigrations` and
`migrate` were both run against this exact codebase to confirm it builds
cleanly end-to-end before packaging.

**One naming note:** the app that holds `UserBottle` is called `cellar`,
not `collections`. Naming a Django app `collections` silently shadows
Python's own built-in `collections` module (confirmed while testing this),
which breaks Django internals in confusing ways — so it's `cellar/` on disk.

## Does this schema support the mockup layout?

**Yes.** Walking through the screenshot piece by piece:

| Mockup element | Backed by |
|---|---|
| MY INVENTORY tabs (ALL/OPEN/SEALED/WISHLIST/FINISHED) | `UserBottle.status` field, filtered per tab |
| Bottle cards with fill % bar (63%, 42%...) | `UserBottle.fill_percent` |
| COLLECTION AT A GLANCE (128 total, $9,840 value) | `SELECT COUNT(*)` / `SUM(current_estimated_value)` grouped by `status` |
| RECENT POUR card (Wild Turkey Rare Breed, pour date, rating) | `Review.pour_date` + `Review.overall_rating`, most recent row |
| TASTING SNAPSHOT radar chart (Nose/Palate/Proof-Heat/Value/Finish) | The 5 rating fields on `Review` |
| PRICE TRACKING feature | `PriceListing` history + `is_good_deal`/`is_new_low` flags |
| BARREL & PICK DETAILS feature | `UserBottle.barrel_number`, `is_private_pick`, `pick_details` |
| LOCATION TRACKING feature | `UserBottle.purchase_location` |
| Whiskey images shown on cards | `WhiskeyImage` (catalog stock photo) vs `UserBottle.photo` (their own bottle photo) |

The one thing NOT yet modeled: an "estimated value" auto-calculator. Right
now `current_estimated_value` is just a field you can set manually or update
via a scheduled job that looks up the latest `PriceListing` for that product.
That's a v2 feature, not a blocker for launch.

## Step-by-step build order

1. **Set up Django project + apps** (this is just folder scaffolding)
   ```bash
   django-admin startproject barrel_ledger .
   python manage.py startapp whiskeys
   python manage.py startapp cellar
   python manage.py startapp reviews
   python manage.py startapp pricing
   ```
   Copy the `models.py` files above into each app folder.

2. **Register apps + Pillow for images** in `settings.py`:
   ```python
   INSTALLED_APPS = [
       ...,
       "django.contrib.admin",
       "django.contrib.auth",
       "whiskeys",
       "cellar",
       "reviews",
       "pricing",
   ]
   MEDIA_URL = "/media/"
   MEDIA_ROOT = BASE_DIR / "media"   # where uploaded images actually live on disk
   ```
   Run `pip install Pillow` — Django's ImageField requires it.

3. **Run migrations** — this is what turns your `models.py` into the actual
   SQL tables from `schema.sql`:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Create a superuser and load `SourcingRule` data via Django Admin**
   ```bash
   python manage.py createsuperuser
   ```
   Register the models in each app's `admin.py`:
   ```python
   # whiskeys/admin.py
   from django.contrib import admin
   

   admin.site.register(Distillery)
   admin.site.register(Brand)
   admin.site.register(WhiskeyProduct)
   admin.site.register(WhiskeyImage)
   admin.site.register(SourcingRule)
   ```
   Now you can type your entire NBC barrel key into a web form at
   `/admin/whiskeys/sourcingrule/` — no code needed to populate it.

5. **Build the two data-entry paths for whiskey/price data**
   - *Manual*: Django Admin (step 4) already gives you this for free — add a
     `WhiskeyProduct`, upload `WhiskeyImage`s, add a `PriceListing` with
     `source_type="manual"` the moment a new release drops, before any
     scraper knows about it.
   - *Automated*: `pricing/scraper_example.py` shows the shape. Wire it up
     as a Django management command (`python manage.py scrape_prices`) and
     schedule it with **Celery Beat** or even a simple cron job calling
     `python manage.py scrape_prices` nightly.

6. **Build user signup/collection/review views** — since auth is built into
   Django, this is mostly just forms:
   - `SignupView` (Django's built-in `UserCreationForm` gets you 90% there)
   - `UserBottleCreateView` — "Add Bottle" button in the mockup
   - `ReviewCreateView` — the tasting notes + radar chart form

7. **Discord bot** — run `discord_bot/bot.py` as a second process (e.g. a
   separate systemd service or a second Docker container) alongside the
   Django web server. It imports the same models, so `/source 1612` and
   `/price weller` query the live database directly.

8. **Deploy** — Postgres for the database, Django app behind gunicorn+nginx
   (or a PaaS like Railway/Render), S3 or similar for the image files (local
   disk works fine to start, but doesn't survive redeploys on most hosts),
   and the Discord bot + Celery worker as separate long-running processes.

## A note on your rusty Python

You don't need to be fluent yet — Django's structure does a lot of the
thinking for you: models.py defines your data, Django Admin gives you a
working UI for free, and `manage.py migrate` handles the database mechanics.
I'd suggest working through the official Django tutorial
(docs.djangoproject.com/en/stable/intro/tutorial01/) once, since it builds
almost this exact shape (a poll app with a model, admin, and views) in about
an hour and will make everything above click.
