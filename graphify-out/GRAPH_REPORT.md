# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 49 files · ~28,574 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 195 files seen (69%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 403 nodes · 1050 edges · 23 communities (9 shown, 14 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- customer.py
- connect
- DashboardAnalytics.jsx
- payment.py
- package.json
- components.json
- Wi-Fi Subscription and Hotspot Management
- compilerOptions
- app/layout.jsx
- next.config.mjs
- portal.js
- AGENTS.md
- postcss.config.mjs
- frontend/AGENTS.md
- AdminApp.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 59 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `Button()` - 23 edges
5. `login_required()` - 18 edges
6. `renderSection()` - 17 edges
7. `api_admin_required()` - 17 edges
8. `now()` - 17 edges
9. `AdminApp()` - 16 edges
10. `SystemSubscriptionCard()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `test_expiry_supports_months_and_weeks()` --calls--> `expiry()`  [EXTRACTED]
  tests/test_core.py → services/subscription.py
- `configured_app()` --uses--> `Config`  [INFERRED]
  tests/test_payment_flow.py → config.py
- `verify_and_apply()` --calls--> `PaystackError`  [EXTRACTED]
  routes/customer.py → services/payment.py

## Import Cycles
- None detected.

## Communities (23 total, 14 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.05
Nodes (39): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, refresh_system_subscription_config(), setting(), close_db() (+31 more)

### Community 1 - "connect"
Cohesion: 0.12
Nodes (49): connect(), api_action(), api_admin_required(), wrapped(), api_expense_report(), api_list(), api_mark_system_notifications_read(), api_payment_report() (+41 more)

### Community 3 - "DashboardAnalytics.jsx"
Cohesion: 0.17
Nodes (18): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, ChartContainer(), ChartContext (+10 more)

### Community 4 - "payment.py"
Cohesion: 0.31
Nodes (5): charge(), list_transactions(), PaystackError, request(), verify()

### Community 5 - "package.json"
Cohesion: 0.08
Nodes (32): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+24 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.07
Nodes (27): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+19 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 26 - "AdminApp.jsx"
Cohesion: 0.06
Nodes (68): AdminLayout(), AdminApp(), action(), login(), logout(), markNotificationRead(), save(), analyticsChartConfig (+60 more)

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `customer.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05107252298263534 - nodes in this community are weakly interconnected._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.11686938127974617 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.07765151515151515 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Should `Wi-Fi Subscription and Hotspot Management` be split into smaller, more focused modules?**
  _Cohesion score 0.06722689075630252 - nodes in this community are weakly interconnected._
- **Should `AdminApp.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.0645227788084931 - nodes in this community are weakly interconnected._