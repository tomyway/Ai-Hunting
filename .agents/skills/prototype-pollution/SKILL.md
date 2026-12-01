---
id: prototype-pollution
name: Prototype Pollution
phase: exploit
severity: high
aliases: [prototype-pollution, proto-pollution, prototype]
tags: [client-side, javascript, prototype-pollution, injection, node]
---

# Prototype Pollution

## When to use / when not to
Use on JS apps (client and Node) that merge/clone/parse attacker-controlled objects:
query-string parsers, JSON body merges, config/option objects, `extend`/`merge`
utilities. **Do not** chase it where input never reaches an object merge or where
`Object.create(null)`/Map is used and proven safe.

## Attack model
- **Asset:** application logic driven by object properties (gadgets → XSS, auth
  bypass, or RCE in Node).
- **Authority decision:** can attacker keys (`__proto__`, `constructor.prototype`)
  pollute `Object.prototype` and reach a gadget sink?
- **Attacker input:** `__proto__[x]`, `constructor.prototype.x` in query/body/JSON.
- **Expected proof:** a polluted property observably changing behavior (a gadget
  firing) — e.g. an injected config flag, a DOM-XSS gadget, or a Node sink.

## Quick checks (safe, read-only first)
1. Client: append `?__proto__[ppcheck]=PP123` then read `Object.prototype.ppcheck`
   in console — proves pollution without a destructive gadget.
2. JSON body: `{"__proto__":{"ppcheck":"PP123"}}` and re-check.
3. `constructor.prototype` variant: `?constructor[prototype][ppcheck]=PP123`.
4. Only then look for an existing gadget (a config/option read) to show impact.

## Payload / variant families
| Family | Example | Safe? |
|---|---|---|
| Detection flag | `?__proto__[ppcheck]=PP123` | Yes (benign property) |
| JSON merge | `{"__proto__":{"ppcheck":1}}` | Yes |
| constructor path | `constructor[prototype][ppcheck]=1` | Yes |
| Client gadget → DOM XSS | pollute a sink-read option (e.g. template/`srcdoc`) | Caution (own session) |
| Node gadget → RCE | pollute spawn/`shell`/`NODE_OPTIONS` style sinks | **No — detection only** |
| Global state corruption on prod | — | **No** (stability) |

## Bypass ladder (one variable at a time)
1. Key form: `__proto__` → `constructor.prototype` → bracket vs dot notation.
2. Transport: query-string → JSON body → form → nested array params.
3. Parser quirk: single vs double encode, duplicate keys, `__proto__` as string key.
4. Gadget: detection flag → a real client gadget → (Node) report as lead, no weaponize.

## Evidence to capture
- The polluting request + console/response proof that `Object.prototype.<marker>` is set.
- If a gadget fires: before/after behavior (e.g. DOM-XSS execution in your own session).
- Framework/library + version; the merge/parse sink if identifiable.

## False-positive traps
- The marker set on a local object only, not `Object.prototype` (no real pollution).
- A reflected `__proto__` string with no property creation.
- Dev console confusion — verify on a fresh property name each time.
- Pollution with no reachable gadget (lead, not confirmed impact).

## Stop conditions
Stop at proven prototype pollution plus one benign gadget (client) or detection-only
proof (Node). Never run RCE gadgets or corrupt global state on production. Exhaust key
+ transport + parser families before marking safe.

## Chain opportunities
Prototype pollution → DOM XSS gadget → session theft; → auth/authz flag flip; → (Node)
RCE as a lead. See [[dom-xss-sinks]], [[xss]], [[command-injection]].

## References
- PortSwigger Web Security Academy — Prototype pollution (summary + link only).
- OWASP guidance on prototype pollution / mass assignment (CC BY-SA).
- MITRE CWE-1321 (Improperly Controlled Modification of Object Prototype Attributes).
- PayloadsAllTheThings — Prototype Pollution (MIT, keep notice).

## Related skills
- [[dom-xss-sinks]]
- [[xss]]
- [[command-injection]]
