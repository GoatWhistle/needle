---
name: "Needle"
description: "Burgundy and graphite software commerce with editable search conditions"
---

# Needle design system

The partner reference is Softline Store. Its burgundy purchase actions, cool greys, upright software covers, publisher names and quote-based offers inform this catalogue. Needle keeps its hedgehog and draws a visible distinction between verified matches and conditions the buyer should check.

Values live in `src/shared/styles/tokens/`. This document defines roles, not duplicate values.
Local Onest is the interface typeface; JetBrains Mono is reserved for actual code.
The buyer header uses the Needle hedgehog and wordmark on desktop and the standalone hedgehog on phones. Each version uses the transparent artwork drawn for the active theme. The same Needle lockup signs the worked examples and the staff workspace.

The [layout and interaction specification](../docs/design-system.md) maps viewport sizes, result states, motion and media to working specimens. The catalogue token index exports CSS and scoped JSON from the same sources.

## Surface and colour

| Role | Tokens | Use |
|---|---|---|
| Canvas | `--surface-base` | White or carbon page, full-width work areas |
| Content | `--surface-raised`, `--surface-overlay` | Product, field and overlay surfaces |
| Recess | `--surface-sunken` | Tracks and comparison wells |
| Selection | `--surface-selected`, `--text-on-selected` | Selected segment and condition |
| Photography | `--surface-photo`, `--text-on-photo` | Stable white image bed in both themes |
| Inverse | `--surface-inverse`, `--text-inverse` | Intentionally inverted content |
| Action | `--action-primary`, `--action-primary-text` | The main action |
| Material | `--surface-material`, `--text-on-material` | Neutral studio plates and dark annotations in either theme |
| Brand | `--brand-accent` | Identity, primary actions and selected controls |
| Status | `--status-*`, `--status-*-soft`, `--text-*` | Icon and explanation, never colour alone |
| Boundaries | `--border-subtle`, `--border-control`, `--focus-ring` | Grouping, controls and keyboard focus |

Dark mode has its own surface and text roles. Burgundy actions pair with white text.
Components do not inspect the theme. Both themes share the same hierarchy and behaviour.
Global browser treatments cover selection, caret, focus, underlines and scrollbars.

## Type, space and shape

`--font-size-display` is for a meaningful primary statement; the heading and subheading scale
organises working screens. Supporting labels remain readable. Numerals in comparison use tabular figures.
`--space-*` supplies the spacing scale; page, section, card and element aliases express grouping.
Use small radii for compact controls, medium for inputs, larger for product surfaces and overlays.
Pills express compact choices; they are not the default shape for every container.
Pages fill available width. Cap prose and individual fields, not the entire workspace.

## Components and states

Buttons preserve labels and dimensions while pending. Fields connect labels, hints and errors.
Checkbox and Switch keep native input behaviour. Dialog and Sheet use native modal containment,
focus the heading, close on Escape and return focus to the trigger. StatusBadge and Banner combine
an icon with words; live announcements are opt-in. SectionHeader groups unboxed content without
adding an unnecessary card. Card remains the raised content container.

The catalogue at `/design-system` renders the production components, computed token values, live
scroll regions, motion, and downloadable media. In Vite dev, the search chapter embeds the specimen
from `work/design/` and inherits the catalogue language and theme. The specimen reads seven sourced software products. It parses the query locally, checks category, audience, platform and starting price, and explains unconfirmed requirements. Details and purchase actions point to the supplier’s product pages. The specimen has its own local interactions. The buyer search and staff workspace use the live catalogue API.

The application opens the buyer search at `/search`. A buyer can type a query or compare the first result from BM25 and Needle on a keyboard-layout mistake, an ambiguous term or a licence edition. The evaluation endpoint uses the current buyer profile with the language model off and leaves the search log untouched. The catalogue shelf lives at `/search?view=catalog`. The header link opens the staff workspace, with its query log, synonym review and published runs. The independent specimen is available at `/demo` in development and the explicit demo build. For the default office software query for businesses using Linux, R7 and AlterOffice match, while MyOffice Standard requires a platform check. Removing the platform criterion recomputes the groups. Favourites, filters, sorting and product details work in both languages and themes.

The header uses two quiet 44 px targets for the alternate language and theme. Display type reaches 42 px at most. The chapter index begins beside the material study on desktop. Starting at 75 rem, the gallery groups exact matches and substitutes on the same row.

## Search and selection

The production catalogue gives the cover, publisher and family name priority. Each family links to its supplier. Search results are rows: cover, name with the selected catalogue position, the reason and confirmed facts, then price and supplier actions. Clarification rows name the missing condition and open when fewer than four exact matches are available. Complements form a horizontal strip. At phone widths the price and actions sit under the name.

With the demo layer on, "Compare with BM25" splits the current results page: Needle on the left and BM25 on the right at both widths. Needle includes clarification rows from the current response. BM25 comes from the evaluation endpoint.

On the buyer home the search field sits under the headline at full width in its large size; on the catalogue and results it lives in the header. It is one field that moves between the two places, so its text and focus survive. Under it a ledger shows four real queries in three columns: what the buyer types, how Needle reads it and what it finds first, with the price. Each row runs that search; its data comes from the evaluation endpoint with the language model off. Categories and the catalogue shelf follow. The home page carries no campaign banners. The header links to the store workspace. Language and theme are two icon buttons in the header; only the phone storefront folds them into a menu together with the catalogue and workspace links. Product rows, tiles and comparison entries open the supplier page from anywhere on the surface. The demo control in the header opens the buyer profile and the comparison controls. The backend controls the model mode.

Use additional desktop width for more product columns. Each tile stacks the upright supplier image, publisher, family and price. The home shelf draws up to sixteen distinct families from the current catalogue response, prioritising recommendations for personalised buyers. Phones show two columns. [Storefront reference](https://store.softline.ru/)

The operating-system field, catalogue sorting and comparison use the same select control. A check identifies the current value. Licence choices show the publisher and cover. Keyboard navigation previews choices before Enter commits one. Escape dismisses the list inside the comparison dialog.

## Motion

Use existing shared motion primitives and tokenised durations, curves and keyframes.
Motion explains entering, leaving and changing state. No card tilt, bounce, autoplay decoration
or animated colour changes. Keyboard actions remain immediate; reduced motion neutralises movement.
Dialogs leave before unmounting. A new interaction can interrupt an earlier transition.
Pointer activation reveals the new theme from the switch. A language change crossfades the content.
The same controls work on the catalogue and on the local storefront. Keyboard and reduced-motion activation applies the preference immediately.
Page navigation keeps the header fixed and follows the direction of browser history. Chapter links place the reader at the destination immediately. Product details connect the chosen photograph to the enlarged view.

On the buyer home the first catalogue response reveals upright covers with a capped stagger. Returning to a cached shelf keeps it settled. Suggestions and store settings open from their trigger in 160 ms and close in 110 ms. Closing immediately removes their controls from keyboard navigation. Clearing a query keeps the cursor in the field.

Home, catalogue and results share the same route. Leaving the home page morphs the search field into the header. A slow search shows the submitted words and an indeterminate bar. Result rows and comparison columns rise with a capped stagger.
The guide cover demonstrates Needle’s identity printed on an optical installation disc. The local canvas renderer draws on input, resize and assembly changes. A still photograph occupies the same space if rendering is unavailable.
The shape chapter lets the reader change the crop radius against a real field and card.

## External formats

Browser/PWA icons and social cards are regenerated from frontend tokens and local Onest.
Social formats cover landscape, square and story, both languages and themes.
The original optical-disc illustration supplies the catalogue material study. The README, share cards and staff header use the approved artwork in docs/brand/mascot. Browser tabs use its optical 16 px version. The buyer shelf displays the supplier image from each catalogue record.
