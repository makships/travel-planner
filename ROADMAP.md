# Roadmap

MVP is the prompt pack, deterministic cost and route helpers, and the 5-tab export packet. The modules below are **Phase 2**. They are not implemented in the current CLI. Do not block a trip packet on them.

Each module should stay BYO-key, write formula-friendly outputs, and avoid storing personal emails, booking confirmation IDs, or API keys in the repo.

---

## 1. Multi-site hotel fare and room-split comparison

**Purpose:** Choose lodging by true all-in cost, not the headline nightly rate.

**Inputs:**

- Party size and room-split options (example: 1 suite vs 2 rooms)
- Dates, neighborhood or hotel cluster, parking need, breakfast need
- Candidate properties from more than one booking site
- Nightly rate, taxes and fees, free-breakfast flag, overnight-parking cost

**Target output:**

- A comparison table: property, site, room split, room cost, breakfast value, parking cost, **all-in stay cost**
- A recommended split with the reason (example: two rooms beat one suite after parking and breakfast)
- The winning all-in lodging total, ready to drop into the locked-base budget

---

## 2. Vehicle / rental / rideshare comparison

**Purpose:** Decide how the party should move before the itinerary assumes a minivan.

**Inputs:**

- Party size, luggage, child seats, accessibility needs
- Own-car MPG or EV efficiency, rental class and daily rate, rideshare estimates
- Total trip miles, parking days, toll plan, one-way vs round trip

**Target output:**

- Side-by-side cost and practicality: own car vs rental vs rideshare
- Notes on luggage, car seats, and garage clearance
- The chosen mode and its cost line for fuel or fares, parking, and tolls

---

## 3. Airfare search and drive-vs-fly breakeven

**Purpose:** Compare flying with driving on money and door-to-door time.

**Inputs:**

- Origin and destination airports or cities, dates, party ages
- Flight fare, baggage fees, airport parking, ground transfers
- Drive miles, fuel, tolls, lodging nights caused by the drive, and realistic drive hours

**Target output:**

- Flight total = tickets + baggage + airport parking + ground transfers
- Drive total and door-to-door time for the same party
- A breakeven note: when flying wins on cost, time, or both
- No stored confirmation numbers or passenger emails

---

## 4. Cheapest gas / EV fill-up stops along the route

**Purpose:** Turn the fuel table into exact fill-up pins on the recommended route.

**Inputs:**

- Route corridor and state sequence
- Live or same-day station prices
- State fuel-tax border dips (example: OH → IN → IL)
- Membership discounts such as AAA at Shell or Love's
- Vehicle range, MPG or EV efficiency, and fast-charger needs

**Target output:**

- Recommended fill-up stops with station name, state, price, and why that stop beats the next one
- EV fast-charger alternatives with a realistic charge window
- Updated fuel cost if the chosen stops change the locked estimate
- Pins that can feed the Drive & GPS Stops tab and the inline route Markdown

---

## Out of scope for Phase 2 unless requested

- Automatic booking or payment
- Storing traveler identity documents
- Replacing the 5-tab packet or the inline one-tap route delivery
