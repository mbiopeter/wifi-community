# Graph Report - WI-FI  (2026-11-26)

## Corpus Check
- 52 files · ~34,840 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 134 file(s) not represented in the graph (top: (none) 65, .body 61, .css 5)
- WARNING: 134 of 198 files seen (68%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 512 nodes · 1349 edges · 34 communities (15 shown, 19 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 39 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a017ef81`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- customer.py
- connect
- Model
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
- TenantScopedRepository
- AdminApp.jsx
- test_models_repository.py
- test_core.py
- frontend/AGENTS.md
- RouterOSNetwork
- repositories.py
- SQLiteRepository
- devDependencies
- scripts

## God Nodes (most connected - your core abstractions)
1. `connect()` - 73 edges
2. `Model` - 29 edges
3. `stamp()` - 28 edges
4. `Portal()` - 24 edges
5. `Button()` - 24 edges
6. `login_required()` - 18 edges
7. `RouterOSNetwork` - 18 edges
8. `api_admin_required()` - 17 edges
9. `get_network()` - 17 edges
10. `renderSection()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Captive portal and router` --references--> `RouterOSNetwork`  [INFERRED]
  README.md → services/network.py
- `Captive portal and router` --references--> `MockNetwork`  [INFERRED]
  README.md → services/network.py
- `Database, backups, and resets` --references--> `transaction()`  [INFERRED]
  README.md → database.py
- `api_action()` --uses--> `Package`  [INFERRED]
  routes/admin.py → models.py
- `api_list()` --uses--> `Package`  [INFERRED]
  routes/admin.py → models.py

## Import Cycles
- None detected.

## Communities (34 total, 19 thin omitted)

### Community 0 - "customer.py"
Cohesion: 0.07
Nodes (22): create_app(), expire_subscriptions(), shared_template_values(), rate_limit_sensitive_routes(), Config, setting(), run(), main() (+14 more)

### Community 1 - "connect"
Cohesion: 0.11
Nodes (52): connect(), active_tenant_membership(), api_admin_required(), wrapped(), api_expense_report(), api_list(), api_mark_system_notifications_read(), api_payment_report() (+44 more)

### Community 2 - "Model"
Cohesion: 0.16
Nodes (17): Admin, AuditLog, Customer, Device, Expense, Model, NetworkSession, Payment (+9 more)

### Community 4 - "customer.py"
Cohesion: 0.15
Nodes (15): refresh_system_subscription_config(), charge(), list_transactions(), PaystackError, request(), validate_successful_transaction(), validate_transaction_reference(), verify() (+7 more)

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

### Community 19 - "TenantScopedRepository"
Cohesion: 0.15
Nodes (4): Database, backups, and resets, Preparing a MySQL provider, Repository, TenantScopedRepository

### Community 20 - "AdminApp.jsx"
Cohesion: 0.05
Nodes (88): AdminApp(), action(), login(), logout(), markNotificationRead(), save(), analyticsChartConfig, AnalyticsSection() (+80 more)

### Community 22 - "test_models_repository.py"
Cohesion: 0.21
Nodes (15): close_db(), init_db(), transaction(), Package, Tenant, admin_client(), repository(), test_database_rejects_cross_tenant_subscription_relationship() (+7 more)

### Community 23 - "test_core.py"
Cohesion: 0.29
Nodes (7): activate(), expiry(), new_code(), test_code_is_eight_digits_and_unique(), test_expiry_supports_months_and_weeks(), test_normalizes_kenyan_numbers(), test_rejects_invalid_phone()

### Community 26 - "repositories.py"
Cohesion: 0.22
Nodes (3): get_repository(), register_repository_provider(), api_action()

### Community 32 - "devDependencies"
Cohesion: 0.40
Nodes (5): devDependencies, shadcn@^4.8.3, @tailwindcss/postcss@^4.1.14, shadcn, @tailwindcss/postcss

### Community 33 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, start, ui:add

## Knowledge Gaps
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `connect()` connect `connect` to `customer.py`, `Model`, `customer.py`, `test_models_repository.py`, `repositories.py`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `Model` (e.g. with `Repository` and `SQLiteRepository`) actually correct?**
  _`Model` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06557377049180328 - nodes in this community are weakly interconnected._
- **Why does `Wi-Fi Subscription and Hotspot Management` connect `Wi-Fi Subscription and Hotspot Management` to `TenantScopedRepository`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Should `connect` be split into smaller, more focused modules?**
  _Cohesion score 0.10582750582750583 - nodes in this community are weakly interconnected._
- **Why does `Database, backups, and resets` connect `TenantScopedRepository` to `test_models_repository.py`, `Wi-Fi Subscription and Hotspot Management`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Should `customer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1455026455026455 - nodes in this community are weakly interconnected._