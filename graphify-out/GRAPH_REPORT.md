# Graph Report - WI-FI  (2026-11-24)

## Corpus Check
- 49 files · ~28,135 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 195 files seen (69%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 401 nodes · 1043 edges · 30 communities (15 shown, 15 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- customer.py
- connect
- SystemSubscriptionCard.jsx
- test_core.py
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
- renderSection
- AdminApp
- Portal.jsx
- frontend/AGENTS.md
- devDependencies
- AdminApp.jsx
- scripts
- SettingsPanel

## God Nodes (most connected - your core abstractions)
1. `connect()` - 59 edges
2. `stamp()` - 27 edges
3. `Portal()` - 24 edges
4. `Button()` - 23 edges
5. `login_required()` - 18 edges
6. `renderSection()` - 17 edges
7. `api_admin_required()` - 17 edges
8. `SystemSubscriptionCard()` - 17 edges
9. `now()` - 17 edges
10. `AdminApp()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `test_expiry_supports_months_and_weeks()` --calls--> `expiry()`  [EXTRACTED]
  tests/test_core.py → services/subscription.py
- `claim_payment()` --calls--> `connect()`  [EXTRACTED]
  routes/customer.py → database.py
- `initiate_payment()` --calls--> `connect()`  [EXTRACTED]
  routes/customer.py → database.py

## Import Cycles
- None detected.

## Communities (30 total, 15 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.07
Nodes (19): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), close_db(), init_db() (+11 more)

### Community 1 - "connect"
Cohesion: 0.13
Nodes (44): connect(), api_action(), api_admin_required(), wrapped(), api_expense_report(), api_list(), api_mark_system_notifications_read(), api_payment_report() (+36 more)

### Community 2 - "SystemSubscriptionCard.jsx"
Cohesion: 0.23
Nodes (12): firstOfMonth, localDate(), ReportExportDialog(), today, Dialog(), DialogContent(), DialogDescription(), DialogFooter() (+4 more)

### Community 3 - "test_core.py"
Cohesion: 0.21
Nodes (6): MockNetwork, test_code_is_eight_digits_and_unique(), test_expiry_supports_months_and_weeks(), test_mock_network_authorize_block_revoke(), test_normalizes_kenyan_numbers(), test_rejects_invalid_phone()

### Community 4 - "customer.py"
Cohesion: 0.11
Nodes (26): refresh_system_subscription_config(), claim_payment(), initiate_payment(), landing(), new_payment_reference(), normalize_phone(), packages(), parse_mpesa_message() (+18 more)

### Community 5 - "package.json"
Cohesion: 0.10
Nodes (25): dependencies, class-variance-authority@^0.7.1, clsx@^2.1.1, cn@^0.5.2, lucide-react@^0.577.0, next@^16.0.0, radix-ui@^1.8.1, react@^19.2.0 (+17 more)

### Community 6 - "components.json"
Cohesion: 0.11
Nodes (17): aliases, components, hooks, lib, ui, utils, iconLibrary, rsc (+9 more)

### Community 7 - "Wi-Fi Subscription and Hotspot Management"
Cohesion: 0.08
Nodes (25): Access from another device, Admin dashboard, API routes, Application and database, Architecture, Captive portal and router, Contents, Customer payment and recovery flow (+17 more)

### Community 8 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 19 - "renderSection"
Cohesion: 0.11
Nodes (34): AnalyticsSection(), date(), ExpensesSection(), money(), MonitoringSection(), PackagesSection(), renderSection(), SubscriptionActions() (+26 more)

### Community 21 - "AdminApp"
Cohesion: 0.16
Nodes (17): AdminLayout(), AdminApp(), action(), login(), logout(), markNotificationRead(), save(), dateTime() (+9 more)

### Community 22 - "Portal.jsx"
Cohesion: 0.26
Nodes (7): Portal(), CardContent(), CardDescription(), CardFooter(), CardHeader(), CardTitle(), Label()

### Community 25 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

### Community 26 - "AdminApp.jsx"
Cohesion: 0.32
Nodes (10): Login(), NAV, NAV_GROUPS, UNITS, TABLES, Button(), buttonVariants, Input() (+2 more)

### Community 27 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

## Knowledge Gaps
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Captive portal and router` connect `Wi-Fi Subscription and Hotspot Management` to `customer.py`, `test_core.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06748911465892599 - nodes in this community are weakly interconnected._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.12825166364186327 - nodes in this community are weakly interconnected._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10741971207087486 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.10052910052910052 - nodes in this community are weakly interconnected._
- **Should `components.json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Should `Wi-Fi Subscription and Hotspot Management` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._