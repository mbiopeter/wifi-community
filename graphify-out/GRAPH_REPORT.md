# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 49 files · ~28,957 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 195 files seen (69%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 403 nodes · 1047 edges · 24 communities (10 shown, 14 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cd5e3dfa`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- customer.py
- connect
- test_core.py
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
- frontend/AGENTS.md
- Portal.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 61 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `Button()` - 23 edges
5. `login_required()` - 18 edges
6. `api_admin_required()` - 17 edges
7. `renderSection()` - 17 edges
8. `now()` - 17 edges
9. `SystemSubscriptionCard()` - 16 edges
10. `Card()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `configured_app()` --uses--> `Config`  [INFERRED]
  tests/test_payment_flow.py → config.py
- `test_expiry_supports_months_and_weeks()` --calls--> `expiry()`  [EXTRACTED]
  tests/test_core.py → services/subscription.py
- `_system_subscription_status()` --calls--> `refresh_system_subscription_config()`  [EXTRACTED]
  routes/admin.py → config.py

## Import Cycles
- None detected.

## Communities (24 total, 14 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.08
Nodes (16): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), setting(), close_db(), init_db(), run() (+8 more)

### Community 1 - "connect"
Cohesion: 0.14
Nodes (37): connect(), api_action(), api_admin_required(), wrapped(), api_expense_report(), api_list(), api_mark_system_notifications_read(), api_payment_report() (+29 more)

### Community 2 - "test_core.py"
Cohesion: 0.14
Nodes (9): Config, main(), MockNetwork, new_code(), test_code_is_eight_digits_and_unique(), test_expiry_supports_months_and_weeks(), test_mock_network_authorize_block_revoke(), test_normalizes_kenyan_numbers() (+1 more)

### Community 3 - "DashboardAnalytics.jsx"
Cohesion: 0.20
Nodes (15): chartConfig, DashboardAnalytics(), money(), week, ChartContainer(), ChartContext, ChartLegendContent(), ChartStyle() (+7 more)

### Community 4 - "customer.py"
Cohesion: 0.10
Nodes (33): refresh_system_subscription_config(), api_system_subscription(), api_system_subscription_charge(), claim_payment(), initiate_payment(), landing(), new_payment_reference(), normalize_phone() (+25 more)

### Community 5 - "package.json"
Cohesion: 0.08
Nodes (32): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+24 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.08
Nodes (25): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+17 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 26 - "Portal.jsx"
Cohesion: 0.06
Nodes (70): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), analyticsChartConfig, AnalyticsSection() (+62 more)

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `customer.py`, `test_core.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07781649245063879 - nodes in this community are weakly interconnected._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.14338575393154487 - nodes in this community are weakly interconnected._
- **Should `test_core.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14130434782608695 - nodes in this community are weakly interconnected._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0955837870538415 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.07765151515151515 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._