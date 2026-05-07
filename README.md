# herdr-python-client

A lightweight Python client for herdr's Unix socket API.

`herdr-python-client` gives Python scripts and agents a clean way to control a running [herdr](https://github.com/ogulcancelik/herdr) instance over its newline-delimited JSON Unix socket protocol. It handles socket discovery, request/response envelopes, API errors, and long-lived event subscriptions while staying close to the raw protocol.

## Why this exists

If you want to automate herdr from Python, you should not have to hand-roll:

- Unix socket discovery
- request envelope construction
- JSON response parsing
- API error propagation
- subscription acknowledgement handling
- long-lived event stream reads

This package handles those pieces and gets out of the way.

## Highlights

- zero runtime dependencies
- synchronous client for herdr's Unix domain socket API
- documented socket lookup order matching herdr
- typed exceptions for transport failures and API errors
- convenience methods for common workspace, tab, pane, read, wait, and subscription flows
- raw `request()` access for the full socket method surface
- streaming `events.subscribe` support through a context manager

## Status

Alpha, but already useful.

The package exposes the full raw herdr socket API through `request(method, params)`. The dedicated helper methods focus on the most common flows, and anything not wrapped yet is still available through raw requests.

## Installation

For local development:

```bash
uv venv
. .venv/bin/activate
uv pip install -e '.[dev]'
```

## Quick start

```python
from herdr_client import HerdrClient

client = HerdrClient()
response = client.ping()
print(response)
```

Expected shape:

```python
{"type": "pong", "version": "0.4.11"}
```

## Socket resolution

When you construct `HerdrClient()` without an explicit `socket_path`, the client checks for a socket in this order:

1. `HERDR_SOCKET_PATH`
2. `$XDG_RUNTIME_DIR/herdr.sock`
3. `$XDG_CONFIG_HOME/herdr/herdr.sock`
4. `$HOME/.config/herdr/herdr.sock`
5. `/tmp/herdr.sock`

If no socket is found, construction raises `FileNotFoundError`.

You can also pass a socket path directly:

```python
from herdr_client import HerdrClient

client = HerdrClient(socket_path="/tmp/herdr.sock")
```

## Usage

### Ping herdr

```python
from herdr_client import HerdrClient

client = HerdrClient()
print(client.ping())
```

### List workspaces

```python
from herdr_client import HerdrClient

client = HerdrClient()
print(client.workspace_list())
```

### List tabs and panes

```python
from herdr_client import HerdrClient

client = HerdrClient()
print(client.tab_list())
print(client.pane_list())
```

Filter either call to a single workspace:

```python
client.tab_list(workspace_id="w64e95948145ed1")
client.pane_list(workspace_id="w64e95948145ed1")
```

### Send input to a pane

`pane_send_text()` sends literal text.
`pane_send_keys()` sends key presses.
`pane_send_input()` sends text and keys together in one request.

```python
from herdr_client import HerdrClient

client = HerdrClient()
client.pane_send_input(
    "w64e95948145ed1-1",
    text="pytest -q",
    keys=["Enter"],
)
```

### Read pane output

```python
from herdr_client import HerdrClient

client = HerdrClient()
result = client.pane_read(
    "w64e95948145ed1-1",
    source="recent",
    lines=80,
)
print(result["read"]["text"])
```

### Read a pane region

```python
from herdr_client import HerdrClient

client = HerdrClient()
result = client.pane_targeted_read(
    "w64e95948145ed1-1",
    target={
        "type": "region",
        "left": 0,
        "width": 80,
        "top": 0,
        "bottom": 0,
    },
)
print(result["read"]["text"])
```

For region targets, set `target["type"]` to `"region"` and provide exactly two x-axis fields and exactly two y-axis fields:

- x-axis fields: `left`, `right`, `width`
- y-axis fields: `top`, `bottom`, `height`
- `left` and `right` are column insets from the pane edges
- `width` is a column count
- `top` and `bottom` are row insets from the pane edges
- `height` is a row count
- combine `left` and `width` to read a span from the left edge
- combine `right` and `width` to read a span from the right edge
- combine `top` and `height` to read a span from the top edge
- combine `bottom` and `height` to read a span from the bottom edge

### Wait for output

```python
from herdr_client import HerdrClient

client = HerdrClient()
result = client.pane_wait_for_output(
    "w64e95948145ed1-1",
    match={"type": "substring", "value": "ready"},
    timeout_ms=30_000,
)
print(result["matched_line"])
```

### Subscribe to events

```python
from herdr_client import HerdrClient

client = HerdrClient()

with client.subscribe([{"type": "workspace.created"}]) as subscription:
    print(subscription.ack)
    for event in subscription.events():
        print(event)
```

`subscribe()` returns a context manager. The first message is the subscription acknowledgement. After that, `events()` yields pushed event payloads until the socket closes or the context exits.

### Call any raw socket method

The helper surface is intentionally small. If you want a socket method that does not have a dedicated wrapper yet, call it directly:

```python
from herdr_client import HerdrClient

client = HerdrClient()
workspace = client.request("workspace.get", {"workspace_id": "1"})
print(workspace)
```

## Public API

Top-level exports:

- `HerdrClient`
- `HerdrClientError`
- `HerdrApiError`
- `DEFAULT_SOCKET_CANDIDATES`
- `resolve_socket_path`

Current `HerdrClient` helper methods:

- `ping()`
- `workspace_list()`
- `tab_list(workspace_id=None)`
- `pane_list(workspace_id=None)`
- `pane_send_text(pane_id, text)`
- `pane_send_keys(pane_id, keys)`
- `pane_send_input(pane_id, text="", keys=None)`
- `pane_read(pane_id, source="recent", lines=80, strip_ansi=True)`
- `pane_targeted_read(pane_id, target, source="visible", lines=None, strip_ansi=True, trim=False)`
- `pane_wait_for_output(pane_id, match, source="recent", lines=None, timeout_ms=None, strip_ansi=True)`
- `subscribe(subscriptions)`
- `request(method, params=None)`

## Error handling

The client exposes two exception types:

- `HerdrClientError` for local transport or client-side failures
- `HerdrApiError` for error responses returned by herdr

`HerdrApiError` exposes both `.code` and `.message`.

```python
from herdr_client import HerdrApiError, HerdrClient

client = HerdrClient()

try:
    client.pane_send_text("missing-pane", "hello")
except HerdrApiError as exc:
    print(exc.code)
    print(exc.message)
```

## Development

Run tests with:

```bash
.venv/bin/pytest -q
```

Project layout:

- `src/herdr_client/__init__.py` — public exports
- `src/herdr_client/client.py` — client and subscription implementation
- `src/herdr_client/transport.py` — socket discovery
- `src/herdr_client/exceptions.py` — exception types
- `tests/test_client.py` — request/response and subscription coverage
- `tests/test_transport.py` — socket resolution coverage

## Relationship to herdr

This package is a client for herdr, not a replacement for herdr itself. You still need a running herdr instance exposing its local socket API.

Upstream project and protocol documentation:

- herdr: https://github.com/ogulcancelik/herdr
- socket API docs: https://github.com/ogulcancelik/herdr/blob/master/SOCKET_API.md

## Author

Martin Bukowski

## License

Apache License 2.0
