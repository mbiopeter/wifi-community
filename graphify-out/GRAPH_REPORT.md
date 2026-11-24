# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 47 files · ~26,277 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 192 files seen (70%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 379 nodes · 936 edges · 26 communities (12 shown, 14 thin omitted)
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
- devDependencies
- test_core.py
- scripts
- frontend/AGENTS.md

## God Nodes (most connected - your core abstractions)
1. `connect()` - 55 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `SystemSubscriptionCard()` - 18 edges
5. `login_required()` - 18 edges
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
- `_system_subscription_status()` --calls--> `refresh_system_subscription_config()`  [EXTRACTED]
  routes/admin.py → config.py
- `api_system_subscription()` --calls--> `refresh_system_subscription_config()`  [EXTRACTED]
  routes/admin.py → config.py

## Import Cycles
- None detected.

## Communities (26 total, 14 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.07
Nodes (16): create_app(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db(), run() (+8 more)

### Community 1 - "connect"
Cohesion: 0.13
Nodes (42): expire_subscriptions(), connect(), api_action(), api_admin_required(), wrapped(), api_list(), api_mark_system_notifications_read(), api_payment_report() (+34 more)

### Community 2 - "AdminApp.jsx"
Cohesion: 0.07
Nodes (55): AdminLayout(), AdminApp(), action(), login(), logout(), markNotificationRead(), save(), date() (+47 more)

### Community 3 - "DashboardAnalytics.jsx"
Cohesion: 0.17
Nodes (19): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, Card(), ChartContainer() (+11 more)

### Community 4 - "customer.py"
Cohesion: 0.10
Nodes (24): refresh_system_subscription_config(), claim_payment(), initiate_payment(), landing(), new_payment_reference(), normalize_phone(), packages(), parse_mpesa_message() (+16 more)

### Community 5 - "package.json"
Cohesion: 0.10
Nodes (20): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+12 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.07
Nodes (26): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+18 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 18 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

### Community 19 - "test_core.py"
Cohesion: 0.20
Nodes (6): MockNetwork, test_code_is_eight_digits_and_unique(), test_expiry_supports_months_and_weeks(), test_mock_network_authorize_block_revoke(), test_normalizes_kenyan_numbers(), test_rejects_invalid_phone()

### Community 22 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `test_core.py`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07215541165587419 - nodes in this community are weakly interconnected._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.1279220779220779 - nodes in this community are weakly interconnected._
- **Should `AdminApp.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06993828974434323 - nodes in this community are weakly interconnected._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1048780487804878 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._