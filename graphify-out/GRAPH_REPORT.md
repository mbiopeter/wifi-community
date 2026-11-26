# Graph Report - WI-FI  (2026-11-26)

## Corpus Check
- 53 files · ~35,260 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 135 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 135 of 200 files seen (68%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 519 nodes · 1362 edges · 33 communities (15 shown, 18 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 32 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0db703b4`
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
6. `login_required()` - 20 edges
7. `api_admin_required()` - 19 edges
8. `RouterOSNetwork` - 18 edges
9. `get_network()` - 17 edges
10. `now()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `Database, backups, and resets` --references--> `transaction()`  [INFERRED]
  README.md → database.py
- `Preparing a MySQL provider` --references--> `Repository`  [INFERRED]
  README.md → repositories.py
- `api_system_subscription_charge()` --calls--> `charge()`  [EXTRACTED]
  routes/admin.py → services/payment.py

## Import Cycles
- None detected.

## Communities (33 total, 18 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.05
Nodes (30): create_app(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db(), transaction() (+22 more)

### Community 1 - "connect"
Cohesion: 0.08
Nodes (69): expire_subscriptions(), refresh_system_subscription_config(), connect(), get_repository(), active_tenant_membership(), api_action(), api_admin_required(), wrapped() (+61 more)

### Community 2 - "SystemSubscriptionCard.jsx"
Cohesion: 0.16
Nodes (18): firstOfMonth, localDate(), ReportExportDialog(), today, SETTINGS_TABS, SettingsPanel(), TABLES, dateTime() (+10 more)

### Community 4 - "customer.py"
Cohesion: 0.19
Nodes (8): charge(), list_transactions(), PaystackError, request(), validate_successful_transaction(), validate_transaction_reference(), verify(), test_paystack_success_validation_rejects_reference_amount_and_currency_mismatch()

### Community 5 - "package.json"
Cohesion: 0.10
Nodes (21): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+13 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.07
Nodes (27): Access from another device, Admin dashboard, Administrator roles, API routes, Application and database, Architecture, Captive portal and router, Contents (+19 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 19 - "Model"
Cohesion: 0.06
Nodes (32): Admin, AuditLog, Customer, Device, Expense, Model, NetworkSession, Package (+24 more)

### Community 20 - "AdminApp.jsx"
Cohesion: 0.17
Nodes (21): analyticsChartConfig, AnalyticsSection(), date(), ExpensesSection(), money(), MonitoringSection(), NAV, NAV_GROUPS (+13 more)

### Community 22 - "Portal"
Cohesion: 0.14
Nodes (18): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), Login(), reconfirmPayment() (+10 more)

### Community 23 - "Portal.jsx"
Cohesion: 0.18
Nodes (13): CardContent(), CardDescription(), CardFooter(), CardHeader(), CardTitle(), Label(), name, private (+5 more)

### Community 26 - "DashboardAnalytics.jsx"
Cohesion: 0.19
Nodes (17): chartConfig, DashboardAnalytics(), money(), SectionSkeleton(), TableSkeleton(), week, Card(), ChartContainer() (+9 more)

### Community 32 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

### Community 33 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

## Knowledge Gaps
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `customer.py`, `Model`, `customer.py`?**
  _High betweenness centrality (0.073) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0532724505327245 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `Model`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.07883538633818589 - nodes in this community are weakly interconnected._
- **Why does `Database, backups, and resets` connect `Model` to `customer.py`, `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.09523809523809523 - nodes in this community are weakly interconnected._