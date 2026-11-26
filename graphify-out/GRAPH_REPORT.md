# Graph Report - WI-FI  (2026-11-26)

## Corpus Check
- 52 files · ~33,611 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 135 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 135 of 199 files seen (68%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 492 nodes · 1282 edges · 27 communities (9 shown, 18 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 27 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9bd39081`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- customer.py
- connect
- Model
- customer.py
- package.json
- components.json
- Wi-Fi Subscription and Hotspot Management
- compilerOptions
- app/layout.jsx
- next.config.mjs
- portal.js
- AGENTS.md
- postcss.config.mjs
- AdminApp.jsx
- frontend/AGENTS.md
- RouterOSNetwork

## God Nodes (most connected - your core abstractions)
1. `connect()` - 68 edges
2. `stamp()` - 28 edges
3. `Model` - 24 edges
4. `Portal()` - 24 edges
5. `Button()` - 24 edges
6. `RouterOSNetwork` - 18 edges
7. `login_required()` - 18 edges
8. `api_admin_required()` - 17 edges
9. `get_network()` - 17 edges
10. `renderSection()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `api_action()` --uses--> `Package`  [INFERRED]
  routes/admin.py → models.py
- `api_list()` --uses--> `Package`  [INFERRED]
  routes/admin.py → models.py
- `api_list()` --uses--> `Setting`  [INFERRED]
  routes/admin.py → models.py

## Import Cycles
- None detected.

## Communities (27 total, 18 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.05
Nodes (32): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db() (+24 more)

### Community 1 - "connect"
Cohesion: 0.13
Nodes (41): connect(), AuditLog, PrivateOffer, get_repository(), api_action(), api_admin_required(), wrapped(), api_expense_report() (+33 more)

### Community 2 - "Model"
Cohesion: 0.06
Nodes (25): Admin, Customer, Device, Expense, Model, NetworkSession, Package, Payment (+17 more)

### Community 4 - "customer.py"
Cohesion: 0.11
Nodes (30): refresh_system_subscription_config(), api_system_subscription(), api_system_subscription_charge(), claim_payment(), initiate_payment(), new_payment_reference(), normalize_phone(), parse_mpesa_message() (+22 more)

### Community 5 - "package.json"
Cohesion: 0.07
Nodes (33): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+25 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.07
Nodes (26): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+18 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 20 - "AdminApp.jsx"
Cohesion: 0.05
Nodes (85): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), analyticsChartConfig, AnalyticsSection() (+77 more)

## Knowledge Gaps
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `customer.py`, `Model`, `customer.py`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05297297297297297 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `Model`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.13176470588235295 - nodes in this community are weakly interconnected._
- **Why does `Database, backups, and resets` connect `Model` to `customer.py`, `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Should `Model` be split into smaller, more focused modules?**
  _Cohesion score 0.06464646464646465 - nodes in this community are weakly interconnected._