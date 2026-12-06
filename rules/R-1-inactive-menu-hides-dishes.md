---
id: R-1
title: Dishes of an inactive menu are not offered
status: agreed
decided: 2026-11-29
applies_to: [remy_api, remy_ai]
implemented_in:
  remy_api: { paths: [], commit: }   # empty paths = not implemented yet
  remy_ai: { paths: [], commit: }
---

## Rule

The agent never shows or sells a dish whose menu is inactive. Menu and dish data must always be up to date: when a menu is deactivated, its dishes are deactivated with it (cascade). Both tables keep a boolean that says whether the row is in use (`menus.is_active`, `dishes.is_available`).

## Why

A menu switched off (a seasonal menu, a closed kitchen) must not leak through its dishes. Offering something the restaurant has withdrawn leads to orders it cannot serve.

## Examples

- The "Brunch" menu is deactivated at 14:00. A customer asking "¿qué tienen de comer?" at 14:05 does not see any Brunch dish.
- A customer tries to order a dish from the deactivated menu by name: the agent says it is not available now, and no order item is created.

## Implementation notes

**Cascade design (Diego, 2026-11-29): write the flag.** Deactivating a menu sets `is_available=false` on its dishes. Reactivating a menu does **not** bring them back: the restaurant re-enables dishes, or creates new ones, from the webapp dashboard (webapp slice `BRAIN-4.8`, `docs/backlog.md`).

Not implemented yet. Both booleans already exist (`menus.is_active`, `dishes.is_available`, remy_api `f6f3b6b`), so no new columns are expected. What is missing: today `GET /dishes?business_id=&is_available=true` ignores `menus.is_active`, and order creation checks neither flag. The cascade design (write the flag on the dishes, or derive availability from the menu) is an open design question for remy_api's plan: see `docs/brain-3/plan.md`, decision D1.
