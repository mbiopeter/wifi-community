# Graph Report - WI-FI  (2026-11-26)

## Corpus Check
- 55 files · ~36,196 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 135 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 135 of 202 files seen (67%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 544 nodes · 1425 edges · 32 communities (16 shown, 16 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3e98fbc3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- customer.py
- connect
- SystemSubscriptionCard.jsx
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
- Model
- AdminApp.jsx
- Portal
- Portal.jsx
- frontend/AGENTS.md
- RouterOSNetwork
- DashboardAnalytics.jsx
- devDependencies
- scripts

## God Nodes (most connected - your core abstractions)
1. `connect()` - 73 edges
2. `Model` - 29 edges
3. `stamp()` - 28 edges
4. `Portal()` - 24 edges
5. `Button()` - 24 edges
6. `RouterOSNetwork` - 23 edges
7. `login_required()` - 20 edges
8. `get_network()` - 20 edges
9. `api_admin_required()` - 19 edges
10. `now()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `health()` --calls--> `get_network()`  [EXTRACTED]
  app.py → services/network.py
- `Database, backups, and resets` --references--> `transaction()`  [INFERRED]
  README.md → database.py
- `Preparing a MySQL provider` --references--> `Repository`  [INFERRED]
  README.md → repositories.py
- `create_app()` --calls--> `get_network()`  [EXTRACTED]
  app.py → services/network.py

## Import Cycles
- None detected.

## Communities (32 total, 16 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.06
Nodes (31): create_app(), health(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db() (+23 more)

### Community 1 - "connect"
Cohesion: 0.08
Nodes (71): expire_subscriptions(), refresh_system_subscription_config(), connect(), AuditLog, get_repository(), active_tenant_membership(), api_action(), api_admin_required() (+63 more)

### Community 2 - "SystemSubscriptionCard.jsx"
Cohesion: 0.15
Nodes (25): firstOfMonth, localDate(), ReportExportDialog(), today, SETTINGS_TABS, SettingsPanel(), TABLES, dateTime() (+17 more)

### Community 4 - "customer.py"
Cohesion: 0.19
Nodes (8): charge(), list_transactions(), PaystackError, request(), validate_successful_transaction(), validate_transaction_reference(), verify(), test_paystack_success_validation_rejects_reference_amount_and_currency_mismatch()

### Community 5 - "package.json"
Cohesion: 0.10
Nodes (26): badgeVariants, dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1 (+18 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.06
Nodes (27): Access from another device, Admin dashboard, Administrator roles, API routes, Application and database, Architecture, Captive portal and router, Contents (+19 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 19 - "Model"
Cohesion: 0.06
Nodes (31): Admin, Customer, Device, Expense, Model, NetworkSession, Package, Payment (+23 more)

### Community 20 - "AdminApp.jsx"
Cohesion: 0.22
Nodes (18): analyticsChartConfig, AnalyticsSection(), date(), ExpensesSection(), Login(), money(), MonitoringSection(), NAV (+10 more)

### Community 22 - "Portal"
Cohesion: 0.21
Nodes (14): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), reconfirmPayment(), sendPrompt() (+6 more)

### Community 23 - "Portal.jsx"
Cohesion: 0.26
Nodes (7): Portal(), CardContent(), CardDescription(), CardFooter(), CardHeader(), CardTitle(), Label()

### Community 25 - "RouterOSNetwork"
Cohesion: 0.11
Nodes (12): decrypt_router_secret(), encrypt_router_secret(), _fernet(), RouterOSNetwork, app(), FakeResponse, FakeSession, test_router_secret_fails_closed_with_wrong_key() (+4 more)

### Community 26 - "DashboardAnalytics.jsx"
Cohesion: 0.17
Nodes (18): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, ChartContainer(), ChartContext (+10 more)

### Community 32 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

### Community 33 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

## Knowledge Gaps
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `customer.py`, `Model`, `customer.py`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05555555555555555 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `Model`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.07511045655375552 - nodes in this community are weakly interconnected._
- **Why does `Database, backups, and resets` connect `Model` to `customer.py`, `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Should `SystemSubscriptionCard.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.14509246088193456 - nodes in this community are weakly interconnected._