---
title: Filters
description: Edit choices and ranges in a sheet opened from any host control.
permalink: /guides/filters/
section: Components
---
`AndroidKitFilters` presents a bottom sheet for any number of criteria. The
host owns the trigger, applied values and record matching. Opening the sheet
never installs a menu entry or changes the list. In the catalog, open
**List → More → Filter**. A standalone button can set the same visibility
flag without changing the sheet.

## Contacts example

Keep the sheet in the screen composition so dismissing a transient flyout
doesn't remove the sheet. Use localized resources for the example's domain
labels in a host app.

```kotlin
var open by rememberSaveable { mutableStateOf(false) }
var applied by rememberSaveable(stateSaver = AndroidKitFilterValues.Saver) {
    mutableStateOf(AndroidKitFilterValues())
}
val fields = listOf(
    AndroidKitFilterField.Choices(
        id = "details",
        label = "Show contacts with",
        options = listOf(
            AndroidKitFilterOption("phone", "Phone", contentDescription = "Has a phone number"),
            AndroidKitFilterOption("email", "Email", contentDescription = "Has an email address"),
            AndroidKitFilterOption("address", "Address", contentDescription = "Has an address"),
        ),
    ),
)
fun matches(contact: Contact, values: AndroidKitFilterValues): Boolean =
    values.choices["details"].orEmpty().all { it in contact.availableDetails }

val active = applied.normalized(fields)
val visibleContacts = contacts.filter { matches(it, active) }
val summary = AndroidKitListSummary(
    matchingCount = visibleContacts.size,
    totalCount = contacts.size,
    activeFilters = active.summaryFilters(fields),
)
val filterAction = AndroidKitTextAction("Filter", { open = true })
// Include filterAction in the page actions, or open from any other control.
AndroidKitFilters(
    visible = open,
    fields = fields,
    applied = active,
    onApply = { values ->
        applied = values
        open = false
    },
    onDismiss = { open = false },
    previewCount = { draft -> contacts.count { matches(it, draft) } },
)
```

Here `availableDetails` contains IDs for nonempty contact fields. The host
requires every selected detail. A different host can match any selected category.
Use the same predicate for preview and results. Pass the filtered IDs to list
selection and the summary to the list. Each selected option contributes one
label in declaration order. Each active range contributes one label.

## State and editing

- Use unique stable field IDs and unique option IDs within each field.
  Treat collections as snapshots. Normalize restored values before matching
  if the catalog changes. Missing options and fields are removed and numeric
  bounds are intersected. An empty intersection clears that criterion.
- Choices default to independent checkboxes. A single option covers a boolean.
  Set `multiple = false` for radio choices including All. Set `searchable = true`
  to search option labels while keeping hidden selections.
- Number ranges use inclusive integer endpoints. The full range is unrestricted.
  Date ranges use inclusive `LocalDate` endpoints. Confirming the date dialog
  updates the sheet draft only.
- Clear all edits the draft. Back, close and swipe dismiss without applying.
  Replacing the applied values starts a fresh draft. The optional saver keeps
  IDs and ranges across recreation. Hosts own durable storage.
- Apply delivers one normalized snapshot. Set visibility to false in both
  callbacks. The optional preview is a synchronous read during composition.
  Keep it inexpensive and side-effect free. Omit it or return null when unknown.
  Supply `itemCountResource` for domain plurals with one localized string
  argument, as in [list summaries]({{ site.baseurl }}{% link guides/list.md %}).
- Existing list, menu and summary APIs remain available. No migration is required.
