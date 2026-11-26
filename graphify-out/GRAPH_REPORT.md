# Graph Report - WI-FI  (2026-11-26)

## Corpus Check
- 52 files · ~33,116 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 198 files seen (68%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 483 nodes · 1250 edges · 32 communities (16 shown, 16 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 27 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `814b98c7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.py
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
- devDependencies
- SystemSubscriptionCard.jsx
- SystemSubscriptionCard
- package.json
- frontend/AGENTS.md
- RouterOSNetwork
- Portal.jsx
- DashboardAnalytics.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 66 edges
2. `stamp()` - 27 edges
3. `Model` - 24 edges
4. `Button()` - 24 edges
5. `Portal()` - 24 edges
6. `RouterOSNetwork` - 18 edges
7. `login_required()` - 18 edges
8. `api_admin_required()` - 17 edges
9. `renderSection()` - 17 edges
10. `get_network()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `Preparing a MySQL provider` --references--> `Repository`  [INFERRED]
  README.md → repositories.py
- `api_list()` --uses--> `Setting`  [INFERRED]
  routes/admin.py → models.py
- `api_save()` --uses--> `Setting`  [INFERRED]
  routes/admin.py → models.py

## Import Cycles
- None detected.

## Communities (32 total, 16 thin omitted)

### Community 0 - "app.py"
Cohesion: 0.09
Nodes (13): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), setting(), run(), csrf_check(), add_package() (+5 more)

### Community 1 - "connect"
Cohesion: 0.14
Nodes (40): connect(), AuditLog, PrivateOffer, get_repository(), api_action(), api_admin_required(), wrapped(), api_expense_report() (+32 more)

### Community 2 - "Model"
Cohesion: 0.05
Nodes (31): Config, close_db(), init_db(), transaction(), Admin, Customer, Device, Expense (+23 more)

### Community 3 - "renderSection"
Cohesion: 0.22
Nodes (16): analyticsChartConfig, AnalyticsSection(), date(), ExpensesSection(), money(), MonitoringSection(), NAV, NAV_GROUPS (+8 more)

### Community 4 - "customer.py"
Cohesion: 0.07
Nodes (38): refresh_system_subscription_config(), api_system_subscription(), api_system_subscription_charge(), claim_payment(), initiate_payment(), landing(), new_payment_reference(), normalize_phone() (+30 more)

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

### Community 18 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

### Community 19 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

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
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `app.py`, `Model`, `customer.py`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0907258064516129 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `Model`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.14122448979591837 - nodes in this community are weakly interconnected._
- **Why does `Database, backups, and resets` connect `Model` to `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Should `Model` be split into smaller, more focused modules?**
  _Cohesion score 0.05454545454545454 - nodes in this community are weakly interconnected._