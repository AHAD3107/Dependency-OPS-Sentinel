# DOS Dashboard & Service Onboarding Design

## Goal
Design a polished, professional monitoring dashboard that makes it easy to onboard a service and immediately understand system health.

This is a UI plan, not an implementation. It is intended to guide the next frontend pass for `src/dos_sentinel/web/dashboard.html` / `/` and the service onboarding flow.

## Current state
- The current dashboard is a single page with a purple gradient background, service cards, an incident banner, and a log pane.
- Onboarding is currently implicit: the page shows instructions to run terminals and start a simulation.
- There is no dedicated first-time onboarding experience, no service registration flow, and no professional dashboard hierarchy.

## Design principles
- App UI first: calm data surfaces, clear hierarchy, minimal chrome.
- Onboarding is a feature: it should feel like a structured task, not a footnote.
- Professional trust comes from clarity: readable headings, compact status chips, and a consistent dashboard layout.
- Responsive behavior is intentional: desktop shows side panels, mobile collapses to tabs.
- Every state is defined: loading, empty, disconnected, no services, alert active, incident detail.

## User personas
- Operator monitoring a live system.
- Developer onboarding a new service or simulation quickly.
- Incident responder checking health and active alerts.

## Scope
- Primary screen: dashboard overview with service health and incident summary.
- Secondary screen: service onboarding / quick connect flow.
- Supporting states: empty service catalog, disconnected websocket, no active alerts, incident details, onboarding success.

## Screen structure

### 1. Top bar
- Brand: `Dependency OPS Sentinel`
- Breadcrumb / current view: `Dashboard`
- Quick action button: `Add service`
- Global status chips: `Connected`, `Healthy services`, `Active incidents`
- Optional user/account menu placeholder for future settings.

### 2. Overview strip
A horizontal summary row with 4 cards:
- `Service health` (healthy / degraded / critical counts)
- `Active incidents`
- `Average latency`
- `Error rate`

These cards are data-first and should use compact color-coded badges.

### 3. Primary content area
A two-column layout on desktop:
- Left column (main): service list / service onboarding panel.
- Right column (context): incident feed, recent actions, and logs.

### 4. Service onboarding panel
When no services are onboarded, replace the row with a dedicated onboarding hero:
- Heading: `Onboard your first service`
- Subhead: `Define a service, connect metrics, and start live monitoring in minutes.`
- Primary CTA: `Add service`
- Secondary action: `Import config`
- Supporting bullets:
  - `Service name`
  - `Monitoring source`
  - `Incident alert settings`

When services exist, keep a persistent `Add service` card in the left column.

### 5. Service list / table
Replace the existing unstructured card grid with a service health table or compact list.
Columns should include:
- Service name
- Status chip (`Healthy / Degraded / Critical`)
- CPU
- Memory
- Latency
- Error rate
- Last seen / updated
- Actions: `View`, `Edit`, `Retest`

For smaller screens, collapse this to a stacked list with the same data grouped in a card.

### 6. Incident & alerts panel
A right-hand panel with:
- active alert banner(s)
- incident timeline
- quick filters: `All`, `Critical`, `Warning`, `Resolved`
- a compact list of recent incident events

### 7. Logs / activity feed
A narrow panel below or to the right with recent activity.
- Keep the log format readable and scannable.
- Use distinct colors for `Info`, `Warning`, `Incident`.

## Onboarding flow

### Step 0: start screen
If no service is configured, show a full-viewport onboarding card instead of the service grid.

### Step 1: service definition
Collect minimal fields:
- `Service name`
- `Type` or category (API, worker, database, cache)
- `Source` (simulation, agent, custom endpoint)
- `Expected threshold` presets or default alert levels

### Step 2: connect metrics
Offer two modes:
- `Simulated service` — quick start with default metrics.
- `Real service` — paste an endpoint or select a data source.

### Step 3: review and finish
Show a summary:
- service name
- status: `Connected`
- `Health checks enabled`
- `Alerts configured`

Then take the user to the dashboard with the new service highlighted.

## State coverage
Define these UI states explicitly:
- `Loading` — dashboard is waiting for WebSocket / metrics.
- `Disconnected` — WebSocket disconnected, with `Retry` button.
- `Empty services` — first-time onboarding hero.
- `No active incidents` — friendly empty state with explanation.
- `No logs yet` — show a clean placeholder and next action.
- `Service offline` / no data from a service.
- `Incident detail` open state when a user clicks an alert.

## Visual system
Use a professional, calm palette rather than the current strong purple hero.
- Background: soft charcoal / slate.
- Surfaces: off-black / deep gray cards with subtle borders.
- Accent: blue for primary status, amber for degraded, red for critical.
- Typography:
  - Heading: 24-32px, strong weight
  - Body: 16px minimum, 18px for cards
  - Labels: 14px semi-bold
- Buttons:
  - Primary: solid blue
  - Secondary: subtle outline
  - Status chips: rounded pills with accessible contrast

## Responsive behavior
Desktop:
- top bar + summary row
- two-column layout with service list left, context panel right
- service detail slide-over / modal

Tablet:
- summary row collapses to 2 columns
- service list becomes a denser table
- incident panel below main content if needed

Mobile:
- use tabbed sections: `Overview`, `Services`, `Incidents`, `Logs`
- compact cards and larger tap targets
- keep `Add service` pinned at the top

## Recommendations for implementation
1. Create a dedicated onboarding component or hero state for first-run users.
2. Replace the free-form service grid with a structured service table.
3. Add a persistent `Add service` CTA and a `Service status` summary strip.
4. Introduce a right-side incident feed with filters and active incident cards.
5. Define empty states for no services, no logs, and disconnected WebSocket.
6. Adjust the visual palette to a professional app-style dashboard palette and stronger data hierarchy.

## What this improves
- Makes service setup a clear, guided task instead of a terminal exercise.
- Makes the dashboard easier to scan at a glance.
- Reduces the feeling that this is a demo page and not a real operations workspace.
- Creates a stronger professional first impression for new users.

## Implementation tasks
- [ ] Define the onboarding hero state for zero services.
- [ ] Add `Add service` / `Import config` actions to the dashboard header.
- [ ] Replace the current service card grid with a service list/table and status chips.
- [ ] Add summary metrics cards above the main dashboard.
- [ ] Add an incident feed with active alert banners and a filter.
- [ ] Add explicit state handling for `Disconnected`, `No services`, and `No logs`.
- [ ] Update the dashboard color/tip system to a calmer, data-centric palette.

## Notes
- No `DESIGN.md` currently exists in this repo, so the design plan uses universal app UI principles.
- The current implementation is a good starting point, but it needs a stronger task hierarchy and onboarding flow.
- The next step is a fixed sketch or wireframe for the new `Dashboard + Onboarding` page.
