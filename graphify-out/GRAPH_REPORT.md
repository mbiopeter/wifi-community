# Graph Report - WI-FI  (2026-11-25)

## Corpus Check
- 52 files · ~32,849 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 198 files seen (68%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 479 nodes · 1240 edges · 30 communities (15 shown, 15 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 27 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `beba2dfa`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_payment_flow.py
- connect
- Model
- renderSection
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
- scripts
- SystemSubscriptionCard.jsx
- SystemSubscriptionCard
- package.json
- frontend/AGENTS.md
- RouterOSNetwork
- Portal.jsx
- DashboardAnalytics.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 65 edges
2. `stamp()` - 27 edges
3. `Model` - 24 edges
4. `Button()` - 24 edges
5. `Portal()` - 24 edges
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
- `api_list()` --uses--> `Subscription`  [INFERRED]
  routes/admin.py → models.py

## Import Cycles
- None detected.

## Communities (30 total, 15 thin omitted)

### Community 0 - "test_payment_flow.py"
Cohesion: 0.18
Nodes (9): Config, setting(), main(), add_package(), configured_app(), test_admin_login_and_dashboard_package_creation(), test_payment_verification_activates_one_snapshot_subscription(), test_unverified_payment_and_bad_signature_do_not_activate() (+1 more)

### Community 1 - "connect"
Cohesion: 0.13
Nodes (39): connect(), AuditLog, PrivateOffer, Setting, get_repository(), api_action(), api_admin_required(), wrapped() (+31 more)

### Community 2 - "Model"
Cohesion: 0.06
Nodes (24): Admin, Customer, Device, Expense, Model, NetworkSession, Package, Payment (+16 more)

### Community 3 - "renderSection"
Cohesion: 0.22
Nodes (16): analyticsChartConfig, AnalyticsSection(), date(), ExpensesSection(), money(), MonitoringSection(), NAV, NAV_GROUPS (+8 more)

### Community 4 - "customer.py"
Cohesion: 0.06
Nodes (48): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), refresh_system_subscription_config(), close_db(), init_db(), run() (+40 more)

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

### Community 19 - "scripts"
Cohesion: 0.18
Nodes (10): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, scripts, build, dev, start, ui:add (+2 more)

### Community 20 - "SystemSubscriptionCard.jsx"
Cohesion: 0.17
Nodes (22): firstOfMonth, localDate(), ReportExportDialog(), today, SETTINGS_TABS, TABLES, dateTime(), money() (+14 more)

### Community 22 - "SystemSubscriptionCard"
Cohesion: 0.21
Nodes (11): AdminApp(), action(), markNotificationRead(), save(), Login(), SettingsPanel(), dateTime(), SystemSubscriptionCard() (+3 more)

### Community 23 - "package.json"
Cohesion: 0.27
Nodes (6): badgeVariants, name, private, class-variance-authority, cn, radix-ui

### Community 26 - "Portal.jsx"
Cohesion: 0.16
Nodes (14): login(), logout(), Portal(), claimPayment(), reconnectNow(), startPayment(), poll(), CardContent() (+6 more)

### Community 27 - "DashboardAnalytics.jsx"
Cohesion: 0.17
Nodes (19): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, Card(), ChartContainer() (+11 more)

## Knowledge Gaps
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `test_payment_flow.py`, `Model`, `customer.py`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.12705882352941175 - nodes in this community are weakly interconnected._
- **Why does `Repository` connect `Model` to `connect`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Should `Model` be split into smaller, more focused modules?**
  _Cohesion score 0.06397306397306397 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `Model`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.055991041433370664 - nodes in this community are weakly interconnected._