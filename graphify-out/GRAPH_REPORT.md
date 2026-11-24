# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 47 files · ~26,276 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 192 files seen (70%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 379 nodes · 934 edges · 29 communities (15 shown, 14 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- customer.py
- connect
- Portal.jsx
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
- AdminApp.jsx
- test_core.py
- Button
- AdminApp
- scripts
- frontend/AGENTS.md
- SystemSubscriptionCard.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 55 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `login_required()` - 18 edges
5. `Button()` - 17 edges
6. `now()` - 17 edges
7. `SystemSubscriptionCard()` - 16 edges
8. `AdminApp()` - 15 edges
9. `react` - 15 edges
10. `Wi-Fi Subscription and Hotspot Management` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `test_expiry_supports_months_and_weeks()` --calls--> `expiry()`  [EXTRACTED]
  tests/test_core.py → services/subscription.py
- `api_system_subscription()` --calls--> `verify_payment()`  [EXTRACTED]
  routes/admin.py → services/system_subscription.py
- `api_system_subscription_payment()` --calls--> `verify_payment()`  [EXTRACTED]
  routes/admin.py → services/system_subscription.py

## Import Cycles
- None detected.

## Communities (29 total, 14 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.07
Nodes (20): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db() (+12 more)

### Community 1 - "connect"
Cohesion: 0.16
Nodes (32): connect(), api_action(), api_admin_required(), wrapped(), api_list(), api_mark_system_notifications_read(), api_payment_report(), api_save() (+24 more)

### Community 2 - "Portal.jsx"
Cohesion: 0.18
Nodes (13): Portal(), CardContent(), CardDescription(), CardFooter(), CardHeader(), CardTitle(), Dialog(), DialogContent() (+5 more)

### Community 3 - "DashboardAnalytics.jsx"
Cohesion: 0.17
Nodes (19): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, Card(), ChartContainer() (+11 more)

### Community 4 - "customer.py"
Cohesion: 0.09
Nodes (32): refresh_system_subscription_config(), api_system_subscription_charge(), claim_payment(), initiate_payment(), landing(), new_payment_reference(), normalize_phone(), packages() (+24 more)

### Community 5 - "package.json"
Cohesion: 0.09
Nodes (28): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+20 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.08
Nodes (25): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+17 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 18 - "AdminApp.jsx"
Cohesion: 0.25
Nodes (10): Login(), NAV, UNITS, TABLES, Input(), Label(), class-variance-authority, cn (+2 more)

### Community 19 - "test_core.py"
Cohesion: 0.23
Nodes (5): MockNetwork, test_expiry_supports_months_and_weeks(), test_mock_network_authorize_block_revoke(), test_normalizes_kenyan_numbers(), test_rejects_invalid_phone()

### Community 20 - "Button"
Cohesion: 0.19
Nodes (10): date(), money(), PackagesSection(), renderSection(), SubscriptionActions(), DataTable(), SettingsPanel(), Button() (+2 more)

### Community 21 - "AdminApp"
Cohesion: 0.22
Nodes (11): AdminLayout(), AdminApp(), action(), login(), logout(), save(), claimPayment(), reconnectNow() (+3 more)

### Community 22 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

### Community 25 - "SystemSubscriptionCard.jsx"
Cohesion: 0.33
Nodes (8): markNotificationRead(), dateTime(), SystemSubscriptionCard(), reconfirmPayment(), sendPrompt(), Badge(), badgeVariants, adminApi()

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `customer.py`, `test_core.py`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06901960784313725 - nodes in this community are weakly interconnected._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09398496240601503 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.09359605911330049 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Should `Wi-Fi Subscription and Hotspot Management` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._