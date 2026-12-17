---
title: Navigation
description: Connect host-owned routes and back stacks to Kit's immediate page renderer.
permalink: /guides/navigation/
section: Foundations
---
## Floating navigation

Use `AndroidKitFloatingNavigation` from `net.mamby.androidkit:compose` as the single
app-level chrome around the page display. Hosts supply typed
`AndroidKitFloatingNavigationItem` data (key, label, icon, badge), the selected key
and the selection callback; shape, arrangement, overflow, flyouts, badges and the
selection highlight remain Kit-owned.

Badges are shared `AndroidKitBadge` content: a dot when the badge carries neither a
label nor an icon, one short host-formatted label such as a count, or one icon. Dot
and icon badges need a `contentDescription`, because the destination merges it into
its own announcement. Every badge carries an `Attention` or `Informative` tone, and
`AndroidKitFloatingNavigationColors.badgeColors` sets both tones' container and
content colors. Anchoring, placement and size stay Kit-owned, so the dot renders at
one size in the bar, the rail, the drawer rows and the More button.

Each item lays out its icon, label and badge in one pass, so a badge is placed before the
item first draws and follows label, font and window changes without a settling frame. The
badge floats past its icon's top-end corner by as much as the item's own bounds allow: an
item whose shape leaves little room above the icon keeps the badge inside that shape instead
of covering the neighbouring destination, which matters most in the vertical bar where
destinations stack.

In the vertical bar every destination takes the bar's full content width, so the selection
pill and its ripple span the item rather than hugging the width of its own label.

The floating navigation picks one of two orientations from the current window:

- Landscape windows, regardless of dp width, and portrait windows at least
  840 dp wide render a vertical floating bar pinned to the start edge. In RTL the
  start edge is the right edge: placement and content insets are mirrored through
  `placeRelative`, direction-aware `WindowInsets` and start/end alignment.
- All other windows render the horizontal floating bar at the bottom edge.

The bar's own corner radius follows the cells stacked inside it: the cell radius plus
the content padding, never more than half the bar's shorter side. A vertical bar is
narrower than it is tall, so a width-derived pill would round its ends more than the
padded cells can follow and crowd the first and last destinations' corners against the
container edge. Keep the relationship when changing cell metrics or content padding:
the selection highlight stays evenly inset only while the container's radius sits that
far out. The horizontal bar's height is already the cell plus the padding, so its pill
ends satisfy the same rule unchanged.

Page content clears the bar through the internal floating-navigation window inset
(`androidKitContentWindowInsets`); hosts apply the page content padding as usual and
must not add their own navigation clearance. Host overlays rendered inside the
navigation content, such as snackbars, clear the bar with the same
`androidKitContentWindowInsets()`.

In horizontal mode only, while a list selection is active or a floating search field
is showing, the bottom bar hides — it shares space with the page floating-action and
selection chrome — and a circular menu button appears in that chrome, opening the full
destination flyout. Pages without that chrome get a fallback flyout plus a bottom-edge
swipe-up zone. The vertical side bar in landscape and wide windows never hides for
this: it occupies the start edge, not the shared bottom chrome, so it stays visible
during selection and search and keeps navigating directly, with no menu button or
start-edge swipe zone. Navigating closes the flyout, ends selection and clears an
active search query.

Overflow destinations collapse into a More item whose flyout lists the remaining
items; in vertical mode that flyout opens from the More item instead of from the
whole bar.

A page that opts into `immersiveChrome` also hides the navigation bar, in either
orientation: the vertical bar slides past the start edge and the horizontal bar past the
bottom edge, and each inset collapses with it so the body grows into the space instead of
keeping an empty gutter. In a multi-pane layout the bar stays hidden while any composed
page requests immersion. Showing chrome or leaving a pane releases its request. If the
title and actions disappear while hidden, an unconsumed tap or the accessibility action
can still restore the controls. Immersion is a separate input from selection and
search, so it never shows the menu button or the bottom-edge swipe zone.

Hiding chrome releases the clearance it occupied rather than reserving empty space: the
page drops the bottom inset with the bar and its floating action, and the title bar's own
slot animates shut. A scrolling body keeps its scroll offset, because padding changes
without moving the scroll position.

## Page display

Use `AndroidKitNavDisplay` from `net.mamby.androidkit:navigation3` for Kit pages.
It owns a sealed, immediate page transition policy: no fade, slide, scale, flip,
or predictive-back page preview. The current page stays in place during a Back
gesture; completing it changes the page, and cancelling it keeps the current page.

Hosts own routes, back stacks, Back callbacks, entry state decorators and adaptive
scene selection. Entry or scene transition metadata cannot override the Kit page
policy. Dialogs, sheets and animations inside page bodies retain their component
behavior. The navigation-button selection highlight is independent of page changes.

The `entries` overload accepts entries already decorated by the host. For multiple
roots, keep one `rememberDecoratedNavEntries` call and saved-state decorator per
root, even while another root is visible. `MultiBackStackNavigationState.backStackFor`
provides each retained stack. The `backStack` overload provides the standard cached
entry decoration and supports host-provided decorators.

The demo and Personal Health Vault use this renderer. Local Events currently uses
Navigation 2 and sets its NavHost enter, exit and pop transitions to `None`.
Its predictive Back uses no entering motion and keeps the current page until the
gesture finishes, matching the Kit page policy.

## Upgrading from 0.1.85

Recompile every module that calls the changed APIs, including precompiled libraries.
The navigation item constructor now takes `AndroidKitBadge`, including when the badge
argument is omitted. Replace `AndroidKitNavigationBadge(label, description)` with
`AndroidKitBadge(label = label, contentDescription = description)`. The second positional
argument now takes an icon. Choose the tone on `AndroidKitBadge`.
Move `drawerSelectedBadgeColor` and `drawerUnselectedBadgeColor` overrides to
`AndroidKitFloatingNavigationColors.badgeColors`. The new colors apply by tone
across both selection states.

Rename the `AndroidKitPage` argument `titleBarImmersiveMode` to `immersiveChrome`.
It also hides floating navigation and ordinary floating actions. Search and selection
controls remain available.
