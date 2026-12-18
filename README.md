# CPS-5301 Final Project: Keanu's Candy Store

Kean University, CPS-5301 Advanced Software Engineering, Fall 2026.

> **Finished.** This is the team's final `main` branch, presented on
> December 15, 2026.

## What this project is

An online store for Keanu's Candy, built in **Python with Django** by a team of
four over two Scrum sprints. Customers can register, browse candies, fill a
cart, check out with a simulated payment, and see their orders. Staff can
manage the inventory.

## Why it was built this way

- **Scrum:** we had user stories with acceptance criteria, two sprints, a task
  board, and a meeting note in the wiki after every team meeting. I was the
  team's **Scrum Master**.
- **Every change goes through review:** one task, one branch
  (`feature/<user>-<issue>`), one merge request, reviewed and approved by a
  teammate before merging.
- **CI on every push:** `ruff format --check`, `manage.py check`,
  `makemigrations --check`, and the full `pytest` suite (264 tests at the end).
- **Design patterns where they solve a real problem:**
  - **Decorator** for cart pricing: a `BundleDeal` wraps a line price and
    takes off one unit for every three bundle candies.
  - **Strategy** for payment methods at checkout.
  - **Observer** for notifying customers when an order's status changes.

## My part

- **US-02 and US-03, the shopping cart:**
  - the `Cart` and `CartItem` models, with a test that a candy in a cart
    can't be deleted;
  - the add-to-cart form with stock checks;
  - the `Cart (n)` count in the navigation;
  - the cart page with line totals and the cart total;
  - updating and removing cart lines (only by the cart's owner);
  - the **Decorator** pricing in `cart/pricing.py`.
- **US-06, placing an order:**
  - the `Order` and `OrderItem` models;
  - `place_order` in `orders/services.py`, which turns the cart into an order
    in one transaction, keeps the prices paid, reduces stock, empties the cart,
    and refuses an empty cart or a quantity that's out of stock.
- **Polish from a full test of the store** before the feature freeze:
  readable staff buttons, the state in the order's shipping address, styled
  checkout and inventory pages, and success messages after adding or editing
  a candy.
- **Fixed a login redirect bug** so that signing in from "Add to cart" goes
  back to the candy page instead of an error page.
- **Scrum Master:**
  - set up the milestones and the wiki;
  - wrote team guides and the demo script;
  - checked that issues and merge requests followed the rules;
  - reviewed teammates' merge requests with line comments;
  - built the final presentation and a full store test guide.

## What I learned

- **A clean merge can still break the code.** Git merged two branches with no
  conflict, but one had removed an import the other still used, and 52 tests
  failed. Running the tests after every merge caught it before it was pushed.
  The same thing happens with Django migrations: two branches can each add a
  different `0003` migration, and they only clash after both are merged.
- How to keep a four-person team moving: small tasks, clear reviewers, dates,
  and meeting notes.

The issues, merge requests, reviews and wiki live on the course's GitLab.

---

## Original course README

The starter code for the CPS-5301 final project: the online store for Keanu's Candy, in
Python with Django. The starter has the catalog and the login; your team builds the rest.

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open http://127.0.0.1:8000/. The store owner's account is `admin`, password
`cps5301`; it also opens the Django admin at `/admin/`. The database is `db.sqlite3` in
the project folder, ignored by git, so every clone starts from the migrations.

## Files

| File | What it holds |
| --- | --- |
| `store/models.py` | `Candy`: name, description, price, stock, bundle-eligible flag |
| `store/views.py` | the home page that lists every candy, and the detail page |
| `store/migrations/0002_seed_candies.py` | the eight candies the catalog starts with |
| `accounts/views.py` | login, logout, and a registration form that validates and saves nothing |
| `accounts/migrations/0001_seed_admin.py` | the `admin` account |
| `templates/` | `base.html` with the navigation, and one template per page |
| `static/css/style.css` | the stylesheet |
| `tests/` | pytest tests for the catalog pages and the login |
| `.gitlab/` | the merge request template and the issue templates for stories and tasks |

## Checks

The pipeline in `.gitlab-ci.yml` runs two jobs on every push, and a merge request
cannot be merged until both pass. The `format` job runs `ruff format --check .`. The
`test` job runs `python manage.py check`, `python manage.py makemigrations --check
--dry-run` (fails when a model change has no migration) and `pytest`. To run the same
checks locally:

```
ruff format --check .                        # reports files the formatter would change
ruff format .                                # formats them
python manage.py makemigrations --check      # reports model changes without a migration
pytest                                       # runs every test under tests/
```

Python 3.10 or newer. Packages are pinned in `requirements.txt`.
