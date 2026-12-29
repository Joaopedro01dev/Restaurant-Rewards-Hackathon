<h1 align="center">Restaurant Rewards</h1>

<p align="center"><b>A restaurant loyalty program that uses machine learning to suggest the reward each customer is most likely to redeem.</b></p>

<p align="center">🏆 <b>1st place</b> at the iFood-sponsored hackathon of the Behring Academy Camp 2026</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&amp;logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-000000?logo=flask&amp;logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&amp;logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/Vue_3-4FC08D?logo=vuedotjs&amp;logoColor=white" alt="Vue">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&amp;logoColor=white" alt="SQLite">
</p>

<p align="center">
  <img src="docs/images/home.png" alt="Home page, with the restaurant mascot holding a pizza" width="850">
</p>

## Overview

Restaurant Rewards is a loyalty program for restaurants, shown here with a fictional Italian restaurant called Rosso. Customers earn points on every order and trade them for discounts, free items or free delivery. The restaurant manages its rewards and sees who its most loyal customers are.

A plain points program shows everyone the same catalog. Ours looks at each customer's order history and ranks the rewards for that person, so the ones they are most likely to want come first.

<h2 align="center">The hackathon</h2>

<p align="center">
  <img src="docs/images/camp-2026.png" alt="Behring Academy Camp 2026" width="190">
  &nbsp;&nbsp;
  <img src="docs/images/ifood.png" alt="iFood" width="190">
</p>

<p align="center"><sub>Behring Academy Camp 2026 · Hackathon sponsored by iFood</sub></p>

[Behring Academy](https://behring.academy) is a free technology program for Brazilian students, run by Fundação Behring. Once a year its students meet in person for a week-long camp. In 2026 the camp included a hackathon sponsored by iFood, with three challenges to choose from.

We chose **Challenge 3: Points and Rewards Program** and built the project from July 7 to 9, 2026.

The code in this repository is kept as it was built during the event.

### What the challenge asked for

| Requirement | Status | How we did it |
| --- | :---: | --- |
| Customers sign up, log in and redeem rewards | ✅ | JWT authentication, with separate customer and admin roles |
| The restaurant registers rewards with a name, description and cost | ✅ | Admin panel to create, edit and disable rewards |
| Each order adds points automatically | ✅ | 1 point per R$ 1.00, and 1.25× on combos |
| Customers see their current balance | ✅ | Shown on the home, menu, coupons and profile pages |
| Redeeming a reward deducts points | ✅ | Balance and duplicate checks happen on the server |
| An AI model that adds value to the product | ✅ | Personalized reward ranking |
| Passwords are stored encrypted | ✅ | Salted hashes, never plain text |
| *Optional:* top 5 customers ranking | ✅ | Ranking page for the restaurant |
| *Optional:* full history of points earned and spent | 🟡 | Orders with points earned and active coupons are listed; used coupons are not |

## Team

| | Role | GitHub |
| --- | --- | --- |
| **João Pedro Campos** | Backend | [@Joaopedro01dev](https://github.com/Joaopedro01dev) |
| **Arthur Milander** | AI modeling | [@Square-cpu](https://github.com/Square-cpu) |
| **Aryane Bueno** | Frontend | |

During the event we all pushed from one shared account, [`hackathon8ba`](https://github.com/hackathon8ba), so the commit history does not show who wrote each part.

## Screenshots

The interface is in Portuguese.

**AI recommendations.** Each card shows the cost in points and the probability given by the model.

<img src="docs/images/coupons.png" alt="Coupons page with three rewards recommended by the model" width="850">

| Menu | New order |
| :---: | :---: |
| <img src="docs/images/menu.png" alt="Menu with dishes filtered by category"> | <img src="docs/images/order.png" alt="Order form with quantity, payment and coupon"> |
| **Customer profile** | **Admin panel** |
| <img src="docs/images/profile.png" alt="Profile with points, orders and active coupons"> | <img src="docs/images/admin.png" alt="Admin panel with the reward catalog and top customers"> |
| **Ranking** | **On a phone** |
| <img src="docs/images/ranking.png" alt="Ranking of the five customers with the most points"> | <img src="docs/images/mobile-coupons.png" alt="Coupons page on a phone" width="230"> |

## Architecture

```mermaid
flowchart TD
    U([Customer / Restaurant]) --> F[Frontend<br/>Vue 3 + Vite]
    F -->|REST + JWT| B[Backend<br/>Flask API]
    B --> L[Loyalty service<br/>points and redemptions]
    B --> R[Recommender service<br/>customer features]
    L --> D[(SQLite)]
    R --> D
    R --> M[[Random Forest<br/>scikit-learn]]
```

- **Frontend:** a single-page app with separate areas for customers and the restaurant.
- **Backend:** controllers handle requests, services hold the business rules and models describe the database.
- **AI:** trained in a notebook, exported to a file and loaded by the backend, so recommendations use the customer's current orders.

### From order to reward

1. The customer places an order. The server calculates the total and adds the points.
2. The order is saved with its price, discount and balance at that moment, so later menu changes don't rewrite history.
3. When the coupons page opens, the backend summarizes that customer's orders into a profile and asks the model for a ranking.
4. The customer redeems a reward and the points are deducted.
5. The coupon can be used in one order, then it is marked as used.

## The AI model

**The question:** given everything a customer has ordered, which of the 8 rewards will they redeem next?

### Data

The organizers provided fictional data from a single restaurant: an order history and the reward each customer redeemed afterwards. The training set has 22,427 rows of orders from 900 customers, spread almost evenly across the 8 rewards.

### Approach

The raw data has one row per order, but the prediction is about a customer. The main step was turning many orders into **one profile per customer**, with 35 features such as:

- how much and how often they order;
- how often they use coupons, and how much they save;
- the delivery fees they usually pay;
- their favorite category and time of day;
- their ratings and points balance.

These profiles train a **Random Forest** with 300 trees. We chose it because it works well with tabular data, captures non-linear patterns, needs little tuning and gives a probability for each reward, which is what makes a ranking possible.

### Results

| Evaluation | Customers | Accuracy | Macro F1 | Top-3 accuracy |
| --- | :---: | :---: | :---: | :---: |
| Hold-out split | 180 | 96.7% | 0.967 | 100% |
| Separate test set | 300 | **95.3%** | **0.954** | **100%** |

With 8 balanced rewards, a random guess would be right about 12.5% of the time. In 10-fold cross-validation, the average macro F1 was 0.963 (± 0.021).

Top-3 accuracy matters most here because the app shows three recommendations: in both tests, the right reward was always among them. The hardest reward to predict was the 5% discount, with an F1 of 0.86 on the test set.

The data is fictional, so these numbers show how well the model learned its patterns. Real customers would likely be harder to predict.

### What the data showed

- Coupon discounts and delivery fees were among the strongest signals.
- Customers who chose free delivery paid about twice the average delivery fee of the others.
- Customers who chose the 25% discount used coupons in roughly 80% of their orders.

The full process is in [`Promotion_recommender_model.ipynb`](Promotion_recommender_model.ipynb).

## AI usage

Besides the model we trained, we used **OpenAI Codex** as a coding assistant during the hackathon. It supported development in every area of the project: backend, frontend and AI.

We barely used it on the first day. As the event went on it became a bigger part of our work, and it was important for finishing the project in time. We were careful with our prompts and saved each important step on GitHub, so a bad change could always be undone.

## Running locally

You need **Python 3.12+** and **Node.js 22.18+ or 24.12+**. The commands below are for PowerShell.

### 1. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create the `.env` file with two random keys:

```powershell
python -c "import secrets; open('.env', 'w').write(f'SECRET_KEY={secrets.token_hex(32)}\nJWT_SECRET_KEY={secrets.token_hex(32)}\n')"
```

Start the API:

```powershell
python main.py
```

It runs at `http://localhost:5000`, with interactive documentation at `http://localhost:5000/docs/swagger/`. The repository already includes a database with demo data.

### 2. Frontend

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the address shown by Vite, usually `http://localhost:5173`.

### 3. Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Restaurant | `admin@hackathon.local` | `admin123` |
| Customer | `cust0002@demo.local` | `demo123` |

These accounts exist only in the demo database. New customers get recommendations after their first order.

<details>
<summary><b>Rebuild the demo database</b></summary>

Delete `backend/app.db`, then run these inside `backend`:

```powershell
python -m flask --app main db upgrade
python populate_database.py
```

</details>

<details>
<summary><b>Evaluate the model again</b></summary>

Inside `backend`:

```powershell
python scripts/evaluate_model_on_test_answer_key.py --orders orders_test.csv --answers reward_targets_test_answer_key.csv --model ml/reward_recommender_bundle.pkl
```

</details>

## Main API routes

| Method | Route | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/auth/register` | Public | Create a customer account |
| `POST` | `/auth/login` | Public | Log in and receive a token |
| `GET` | `/users/me` | Logged in | Current user and points |
| `GET` | `/users/ranking` | Admin | Top 5 customers |
| `GET` | `/dishes/` | Logged in | Menu, with an optional category filter |
| `POST` | `/orders/` | Customer | Place an order and earn points |
| `GET` | `/orders/me` | Customer | Order history |
| `GET` | `/recommendations/me` | Logged in | Rewards ranked by the model |
| `GET` | `/coupons/available` | Customer | Rewards the customer can afford |
| `POST` | `/coupons/{id}/redeem` | Customer | Trade points for a reward |
| `POST` `PUT` `DELETE` | `/coupons/` | Admin | Manage the reward catalog |

## Project structure

```text
├── Promotion_recommender_model.ipynb   Model training and evaluation
├── backend/
│   ├── controllers/                    API routes
│   ├── services/                       Loyalty rules and recommendations
│   ├── models/                         Database tables
│   ├── migrations/                     Database versions
│   ├── ml/                             Trained model
│   ├── scripts/                        Model evaluation
│   └── populate_database.py            Demo data
├── frontend/
│   ├── src/views/                      Pages
│   ├── src/services/                   API calls and session
│   └── comidas/                        Dish photos
└── frontend-original/                  Starter template
```

## License

The code is available under the [MIT License](LICENSE). The Behring Academy Camp and iFood logos belong to their owners and are shown only to identify the event and its sponsor. They and the other images are not covered by the license.

---

<p align="center">Built by students at the Behring Academy Camp 2026. This is an educational project, not an official iFood product.</p>
