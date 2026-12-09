---
id: R-3
title: The admin is the system provider, and staff see only the businesses they belong to
status: agreed
decided: 2026-12-05
applies_to: [remy_api]
implemented_in:
  remy_api: { paths: [], commit: }   # empty paths = not implemented yet
---

## Rule

There are two roles, `admin` and `staff`. The `admin` is Remy's provider and belongs to no business. Only the admin creates businesses, and the admin creates each business's first user, who is `staff`. The business adds its other staff itself, and only its first user can do that. A `staff` user belongs to one or more businesses, with one account, and sees only those, one at a time: they pick one at each sign-in. The admin can open any business's dashboard and change its order statuses. There is no public sign-up.

**Amended (Diego, 2026-12-06):** a person may work at several businesses. This replaces "a `staff` user belongs to exactly one business".

## Why

Remy is a service provided to businesses, so the provider onboards each one, and the business then manages its own people.

## Examples

- The admin creates a business and its first `staff` user.
- A staff user of that business adds a colleague: the colleague is `staff` of the same business.
- A staff user cannot add a user to another business, create a business or create an admin.
- A staff user cannot exist without a business.
- The admin adds an email that already has an account to a second business: no new account, the name and password stay, and that person now chooses between the two when they sign in.
- A visitor cannot register an account.

## Implementation notes

Users live in Better Auth (Diego, 2026-12-06, replacing Clerk), in the `auth` schema of remy_api's Postgres; remy_api owns the tables and checks nothing. The system role is `auth.user.role` (`admin` or `staff`). A business is an `auth.organization` whose `metadata` holds `remyBusinessId`; a membership is an `auth.member` row with role `member`. `auth.member` has no unique index on `userId` on purpose. Public sign-up is disabled and no confirmation email is sent: the admin sets the password.

The webapp enforces which business a user sees (`src/lib/access.ts`, `src/lib/access.server.ts`). The admin opens any one from `/admin` (`/dashboard?business=N`), following the same status flow as staff (R-4); staff asking for a business that is not theirs never get it. The admin creates restaurants and users at `/admin`. A business adding its own staff is not built, and nothing marks which user was first.

**Development exception (Diego, 2026-12-05):** the admin account stays a member of Burger MTY for testing.

remy_api does not check callers yet.

**Not decided:** whether staff can remove or edit other staff; what else each role may do; whether a user can be removed from a business; what happens to staff when a business is deleted.
