# Graph Report - WI-FI  (2026-11-25)

## Corpus Check
- 49 files · ~30,725 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 195 files seen (69%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 421 nodes · 1100 edges · 28 communities (13 shown, 15 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0accc4e0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- customer.py
- connect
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
- SystemSubscriptionCard.jsx
- AdminApp
- Button
- frontend/AGENTS.md
- RouterOSNetwork
- Portal.jsx
- chart.jsx

## God Nodes (most connected - your core abstractions)
1. `connect()` - 63 edges
2. `stamp()` - 27 edges
3. `Button()` - 24 edges
4. `Portal()` - 24 edges
5. `RouterOSNetwork` - 18 edges
6. `login_required()` - 18 edges
7. `get_network()` - 17 edges
8. `api_admin_required()` - 17 edges
9. `renderSection()` - 17 edges
10. `now()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `api_system_subscription()` --calls--> `connect()`  [EXTRACTED]
  routes/admin.py → database.py
- `api_system_subscription_charge()` --calls--> `connect()`  [EXTRACTED]
  routes/admin.py → database.py
- `claim_payment()` --calls--> `connect()`  [EXTRACTED]
  routes/customer.py → database.py

## Import Cycles
- None detected.

## Communities (28 total, 15 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.06
Nodes (26): create_app(), expire_subscriptions(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db(), run() (+18 more)

### Community 1 - "connect"
Cohesion: 0.12
Nodes (40): shared_template_values(), connect(), api_action(), api_admin_required(), wrapped(), api_expense_report(), api_list(), api_mark_system_notifications_read() (+32 more)

### Community 3 - "renderSection"
Cohesion: 0.17
Nodes (25): analyticsChartConfig, AnalyticsSection(), date(), ExpensesSection(), money(), MonitoringSection(), NAV, NAV_GROUPS (+17 more)

### Community 4 - "customer.py"
Cohesion: 0.13
Nodes (26): refresh_system_subscription_config(), api_system_subscription(), api_system_subscription_charge(), claim_payment(), initiate_payment(), normalize_phone(), reconnect(), _save_gateway_receipt() (+18 more)

### Community 5 - "package.json"
Cohesion: 0.07
Nodes (34): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+26 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.07
Nodes (27): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+19 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 20 - "SystemSubscriptionCard.jsx"
Cohesion: 0.24
Nodes (15): firstOfMonth, localDate(), ReportExportDialog(), today, dateTime(), SystemSubscriptionCard(), Dialog(), DialogContent() (+7 more)

### Community 22 - "AdminApp"
Cohesion: 0.19
Nodes (15): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), Login(), reconfirmPayment() (+7 more)

### Community 23 - "Button"
Cohesion: 0.20
Nodes (9): SETTINGS_TABS, SettingsPanel(), TABLES, dateTime(), money(), SystemPayments(), Button(), buttonVariants (+1 more)

### Community 26 - "Portal.jsx"
Cohesion: 0.16
Nodes (12): Portal(), badgeVariants, CardContent(), CardDescription(), CardFooter(), CardHeader(), CardTitle(), Label() (+4 more)

### Community 27 - "chart.jsx"
Cohesion: 0.33
Nodes (8): ChartContext, ChartLegendContent(), ChartStyle(), ChartTooltipContent(), getPayloadConfigFromPayload(), INITIAL_DIMENSION, THEMES, useChart()

## Knowledge Gaps
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `RouterOSNetwork` connect `RouterOSNetwork` to `customer.py`, `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06223358908780904 - nodes in this community are weakly interconnected._
- **Why does `connect()` connect `connect` to `customer.py`, `customer.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.12141779788838612 - nodes in this community are weakly interconnected._
- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `RouterOSNetwork`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13076923076923078 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.07394957983193277 - nodes in this community are weakly interconnected._