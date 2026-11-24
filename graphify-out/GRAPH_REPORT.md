# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 47 files · ~26,355 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 192 files seen (70%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 380 nodes · 943 edges · 24 communities (10 shown, 14 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- customer.py
- connect
- AdminApp.jsx
- DashboardAnalytics.jsx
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
- test_core.py
- frontend/AGENTS.md

## God Nodes (most connected - your core abstractions)
1. `connect()` - 55 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `login_required()` - 18 edges
5. `SystemSubscriptionCard()` - 18 edges
6. `Button()` - 17 edges
7. `now()` - 17 edges
8. `AdminApp()` - 15 edges
9. `react` - 15 edges
10. `Wi-Fi Subscription and Hotspot Management` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `test_expiry_supports_months_and_weeks()` --calls--> `expiry()`  [EXTRACTED]
  tests/test_core.py → services/subscription.py
- `_system_subscription_status()` --calls--> `local_time()`  [EXTRACTED]
  routes/admin.py → services/system_subscription.py
- `api_system_subscription_payment()` --calls--> `verify_payment()`  [EXTRACTED]
  routes/admin.py → services/system_subscription.py

## Import Cycles
- None detected.

## Communities (24 total, 14 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.06
Nodes (22): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db() (+14 more)

### Community 1 - "connect"
Cohesion: 0.16
Nodes (31): connect(), api_action(), api_admin_required(), wrapped(), api_list(), api_mark_system_notifications_read(), api_payment_report(), api_save() (+23 more)

### Community 2 - "AdminApp.jsx"
Cohesion: 0.07
Nodes (58): AdminLayout(), AdminApp(), action(), login(), logout(), markNotificationRead(), save(), date() (+50 more)

### Community 3 - "DashboardAnalytics.jsx"
Cohesion: 0.20
Nodes (15): chartConfig, DashboardAnalytics(), money(), week, ChartContainer(), ChartContext, ChartLegendContent(), ChartStyle() (+7 more)

### Community 4 - "customer.py"
Cohesion: 0.10
Nodes (34): refresh_system_subscription_config(), api_system_subscription(), api_system_subscription_charge(), api_system_subscription_reconcile(), claim_payment(), initiate_payment(), landing(), new_payment_reference() (+26 more)

### Community 5 - "package.json"
Cohesion: 0.08
Nodes (31): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, lucide-react@^0.577.0, next@^16.0.0, react@^19.2.0, react-dom@^19.2.0, react-is@^19.2.0 (+23 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.09
Nodes (22): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Contents, Customer payment and recovery flow, Customer Wi-Fi payments (+14 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 19 - "test_core.py"
Cohesion: 0.19
Nodes (6): Captive portal and router, Deployment and network integration, Paystack webhook, MockNetwork, RouterOSNetwork, test_mock_network_authorize_block_revoke()

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Deployment and network integration` connect `test_core.py` to `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06312098188194039 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `test_core.py`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Should `AdminApp.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06867305061559507 - nodes in this community are weakly interconnected._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09853249475890985 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.08266129032258064 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._