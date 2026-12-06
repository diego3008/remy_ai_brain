---
id: R-3
title: The admin is the system provider, and staff belong to exactly one business
status: agreed
decided: 2026-12-05
applies_to: [remy_api]
implemented_in:
  remy_api: { paths: [], commit: }   # empty paths = not implemented yet
---

## Rule

There are two roles, `admin` and `staff`. The `admin` is Remy's provider and belongs to no business. Only the admin creates businesses, and the admin creates each business's first user, who is `staff`. The business adds its other staff itself, and only its first user can do that. A `staff` user belongs to exactly one business and sees only that one. The admin can open any business's dashboard and change its order statuses. There is no public sign-up.

## Why

Remy is a service provided to businesses, so the provider onboards each one, and the business then manages its own people.

## Examples

- The admin creates a business and its first `staff` user.
- A staff user of that business adds a colleague: the colleague is `staff` of the same business.
- A staff user cannot add a user to another business, create a business or create an admin.
- A staff user cannot exist without a business, or belong to two.
- A visitor cannot register an account.

## Implementation notes

Users live in Clerk (decided 2026-12-05), not in remy_api. A business is a Clerk organization whose public metadata holds `remyBusinessId`; the admin has `role: admin` in their user metadata; a business's first user is the organization's `org:admin` (can invite) and the others are `org:member`. All of them are `staff`. Public sign-up is restricted in the development instance.

The webapp enforces which business a user sees (`src/lib/access.ts`): the admin picks one from `/admin` (`/dashboard?business=N`), following the same status flow as staff (R-4). `REMY_BUSINESS_ID` is no longer used (2026-12-05). During development the admin account stays a member of Burger MTY for testing (Diego, 2026-12-05). remy_api does not check callers yet. Creating businesses and inviting staff from the webapp is not built.

**Not decided:** whether staff can remove or edit other staff; what else each role may do; whether a user can be moved to another business; what happens to staff when a business is deleted.
